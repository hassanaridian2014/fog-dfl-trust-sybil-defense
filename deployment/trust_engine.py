from __future__ import annotations
from collections import defaultdict, deque
from dataclasses import dataclass
from typing import Dict
import numpy as np

@dataclass
class TrustDecision:
    belief: float
    disbelief: float
    uncertainty: float
    trust_score: float
    trust_state: str
    decision: str
    evidence: Dict[str, float]

class MultiEvidenceTrustEngine:
    """Seven-evidence Subjective-Logic-style trust reasoning.

    The supervised detector remains three-class. `suspicious` and `malicious`
    are trust-layer states only.
    """

    def __init__(self, history_size: int = 20):
        self.history = defaultdict(lambda: deque(maxlen=history_size))
        self.fog_risk = defaultdict(lambda: deque(maxlen=50))

    @staticmethod
    def _clip(value: float) -> float:
        return float(np.clip(value, 0.0, 1.0))

    def evaluate(self, prediction: dict, features: dict) -> TrustDecision:
        device = prediction["device_id"]
        fog = prediction["fog_id"]
        classes = prediction["classes"]
        framework = np.asarray(prediction["framework_probabilities"], dtype=float)
        sybil_risk = float(sum(framework[i] for i, name in enumerate(classes) if name != "honest"))
        confidence = float(prediction["framework_confidence"])
        uncertainty = self._clip(prediction["framework_uncertainty"])

        previous = list(self.history[device])
        historical_risk = float(np.mean(previous)) if previous else sybil_risk
        behavioral_risk = float(
            sum(prediction["rf_probabilities"][i] for i, name in enumerate(classes) if name != "honest")
        )
        latency_risk = self._clip(float(features.get("latency_spike_ratio", 0.0)))
        energy_var = float(features.get("energy_variance", 0.0))
        energy_mean = max(abs(float(features.get("avg_energy", 0.0))), 1e-6)
        energy_risk = self._clip(energy_var / (energy_mean * energy_mean + 1e-6))
        peer_risk = self._clip(1.0 - float(features.get("peer_overlap_ratio", 0.5)))
        neighbour_risk = float(np.mean(self.fog_risk[fog])) if self.fog_risk[fog] else sybil_risk

        evidence = {
            "detection_confidence_risk": self._clip(sybil_risk * confidence),
            "historical_risk": self._clip(historical_risk),
            "behavioral_risk": self._clip(behavioral_risk),
            "latency_risk": latency_risk,
            "energy_risk": energy_risk,
            "peer_overlap_risk": peer_risk,
            "neighbor_fog_risk": self._clip(neighbour_risk),
        }
        weights = {
            "detection_confidence_risk": 0.28,
            "historical_risk": 0.18,
            "behavioral_risk": 0.20,
            "latency_risk": 0.08,
            "energy_risk": 0.07,
            "peer_overlap_risk": 0.09,
            "neighbor_fog_risk": 0.10,
        }
        fused_risk = sum(weights[name] * evidence[name] for name in weights)
        # Uncertainty is explicitly reserved first; belief/disbelief split the
        # remaining mass. The invariant b+d+u=1 is enforced numerically.
        u = self._clip(0.15 + 0.70 * uncertainty)
        d = self._clip(fused_risk) * (1.0 - u)
        b = max(0.0, 1.0 - u - d)
        total = b + d + u
        b, d, u = b / total, d / total, u / total
        if abs((b + d + u) - 1.0) > 1e-9:
            raise AssertionError("Subjective Logic opinion does not sum to 1")

        trust_score = b + 0.5 * u
        predicted = prediction["framework_prediction"]
        if predicted == "high_risk_sybil" and trust_score < 0.35:
            state, decision = "malicious", "revoke"
        elif predicted == "high_risk_sybil":
            state, decision = "high_risk_sybil", "quarantine"
        elif predicted == "low_risk_sybil":
            state, decision = "low_risk_sybil", "restrict"
        elif predicted == "honest" and (trust_score < 0.60 or u > 0.55):
            state, decision = "suspicious", "monitor"
        else:
            state, decision = "trusted", "allow"

        self.history[device].append(fused_risk)
        self.fog_risk[fog].append(fused_risk)
        return TrustDecision(
            belief=float(b), disbelief=float(d), uncertainty=float(u),
            trust_score=float(trust_score), trust_state=state,
            decision=decision, evidence=evidence,
        )
