from __future__ import annotations
import hashlib
import json
import math
import os
from pathlib import Path
from typing import Dict, Iterable, List, Tuple

import joblib
import numpy as np
import torch

from model_definition import SybilCNN

ROOT = Path(__file__).resolve().parent

def load_json(name: str, default=None):
    path = ROOT / name
    if not path.exists():
        if default is not None:
            return default
        raise FileNotFoundError(path)
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)

def save_json_atomic(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    with temp.open("w", encoding="utf-8") as handle:
        json.dump(value, handle, indent=2, sort_keys=True)
    temp.replace(path)

def stable_fog_id(device_id: str, fog_ids: List[str]) -> str:
    if not fog_ids:
        raise ValueError("fog_ids is empty")
    digest = hashlib.sha256(str(device_id).encode("utf-8")).digest()
    return fog_ids[int.from_bytes(digest[:8], "big") % len(fog_ids)]

def entropy_uncertainty(probabilities: Iterable[float]) -> float:
    p = np.asarray(list(probabilities), dtype=float)
    p = np.clip(p, 1e-12, 1.0)
    p = p / p.sum()
    if len(p) <= 1:
        return 0.0
    return float(-(p * np.log(p)).sum() / math.log(len(p)))

def renormalize(probabilities: np.ndarray) -> np.ndarray:
    p = np.asarray(probabilities, dtype=float)
    p = np.clip(p, 1e-12, None)
    return p / p.sum(axis=-1, keepdims=True)

def build_neighbors(fog_ids: List[str], topology: str) -> Dict[str, List[str]]:
    ids = list(fog_ids)
    n = len(ids)
    if n < 2:
        return {fog: [] for fog in ids}
    topology = str(topology).lower()
    if topology in {"fully_connected", "full_mesh", "two_hop"}:
        # With five fogs, two-hop reaches all peers. This is disclosed rather
        # than incorrectly described as sparse.
        return {fog: [peer for peer in ids if peer != fog] for fog in ids}
    if topology == "ring":
        return {
            ids[i]: sorted({ids[(i - 1) % n], ids[(i + 1) % n]})
            for i in range(n)
        }
    raise ValueError(f"Unsupported topology: {topology}")

class FixedFogRouter:
    def __init__(self, fog_ids: List[str], mapping_path: Path | None = None):
        self.fog_ids = list(fog_ids)
        self.mapping_path = mapping_path or ROOT / "device_fog_map.json"
        if self.mapping_path.exists():
            self.mapping = load_json(self.mapping_path.name, {})
        else:
            self.mapping = {}

    def resolve(self, device_id: str, requested: str | None = None) -> str:
        device_id = str(device_id)
        if device_id in self.mapping:
            return self.mapping[device_id]
        if requested in self.fog_ids:
            fog_id = str(requested)
        else:
            fog_id = stable_fog_id(device_id, self.fog_ids)
        self.mapping[device_id] = fog_id
        save_json_atomic(self.mapping_path, self.mapping)
        return fog_id

class ProposedFrameworkPredictor:
    """Fog-DFL detection, behavioural evidence, and the full proposed framework."""

    def __init__(self):
        self.feature_config = load_json("feature_config.json")
        self.fusion_config = load_json("trust_fusion_config.json")
        self.features = list(self.feature_config["features"])
        self.classes = list(self.feature_config["ml_classes"])
        self.input_dim = int(self.feature_config.get("input_dim", len(self.features)))
        self.fog_ids = list(self.feature_config.get("fog_ids", []))
        if not self.fog_ids:
            self.fog_ids = [f"fog_{i:02d}" for i in range(5)]
        self.topology = str(self.feature_config.get("topology", "two_hop"))
        self.local_weight = float(
            self.feature_config.get(
                "dfl_self_weight",
                self.fusion_config.get("dfl_local_weight", 0.40),
            )
        )
        self.neighbors = build_neighbors(self.fog_ids, self.topology)
        self.scaler = joblib.load(ROOT / "scaler.pkl")
        self.encoder = joblib.load(ROOT / "label_encoder.pkl")
        self.rf = joblib.load(ROOT / "trust_fusion_rf.pkl")
        raw_states = torch.load(ROOT / "dfl_client_states.pt", map_location="cpu")
        self.models: Dict[str, SybilCNN] = {}
        for fog_id, state in raw_states.items():
            model = SybilCNN(input_dim=self.input_dim, n_cls=len(self.classes), dropout=0.30)
            model.load_state_dict(state)
            model.eval()
            self.models[str(fog_id)] = model
        missing = [fog for fog in self.fog_ids if fog not in self.models]
        if missing:
            raise RuntimeError(f"Missing DFL model states for fogs: {missing}")
        self.router = FixedFogRouter(self.fog_ids)

    def _vector(self, record: dict) -> np.ndarray:
        missing = [name for name in self.features if name not in record]
        if missing:
            raise ValueError(f"Missing model features: {missing}")
        values = np.asarray([[float(record[name]) for name in self.features]], dtype=float)
        if not np.isfinite(values).all():
            raise ValueError("Feature vector contains NaN/Inf")
        return self.scaler.transform(values)

    def _model_prob(self, fog_id: str, scaled: np.ndarray) -> np.ndarray:
        tensor = torch.tensor(scaled, dtype=torch.float32)
        with torch.no_grad():
            logits = self.models[fog_id](tensor)
            return torch.softmax(logits, dim=1).cpu().numpy()[0]

    def predict(self, record: dict) -> dict:
        device_id = str(record.get("device_id", "unknown_device"))
        fog_id = self.router.resolve(device_id, record.get("fog_id"))
        scaled = self._vector(record)

        own = self._model_prob(fog_id, scaled)
        peers = self.neighbors.get(fog_id, [])
        if peers:
            peer_mean = np.mean([self._model_prob(peer, scaled) for peer in peers], axis=0)
            raw_dfl = renormalize(
                self.local_weight * own + (1.0 - self.local_weight) * peer_mean
            )
        else:
            raw_dfl = renormalize(own)

        rf_raw = self.rf.predict_proba(scaled)[0]
        rf_probs = np.zeros(len(self.classes), dtype=float)
        for idx, class_id in enumerate(self.rf.classes_):
            rf_probs[int(class_id)] = float(rf_raw[idx])
        rf_probs = renormalize(rf_probs)

        dfl_weight = float(self.fusion_config.get("dfl_weight", 0.20))
        rf_weight = float(self.fusion_config.get("rf_weight", 1.0 - dfl_weight))
        framework = renormalize(dfl_weight * raw_dfl + rf_weight * rf_probs)

        boost = float(self.fusion_config.get("sybil_boost", 1.0))
        if boost != 1.0:
            for idx, label in enumerate(self.classes):
                if label != "honest":
                    framework[idx] *= boost
            framework = renormalize(framework)

        raw_idx = int(np.argmax(raw_dfl))
        rf_idx = int(np.argmax(rf_probs))
        framework_idx = int(np.argmax(framework))
        return {
            "device_id": device_id,
            "fog_id": fog_id,
            "raw_dfl_prediction": self.classes[raw_idx],
            "raw_dfl_confidence": float(raw_dfl[raw_idx]),
            "raw_dfl_probabilities": raw_dfl.tolist(),
            "rf_prediction": self.classes[rf_idx],
            "rf_confidence": float(rf_probs[rf_idx]),
            "rf_probabilities": rf_probs.tolist(),
            "framework_prediction": self.classes[framework_idx],
            "framework_confidence": float(framework[framework_idx]),
            "framework_probabilities": framework.tolist(),
            "framework_uncertainty": entropy_uncertainty(framework),
            "dfl_weight": dfl_weight,
            "rf_weight": rf_weight,
            "sybil_boost": boost,
            "classes": self.classes,
        }
