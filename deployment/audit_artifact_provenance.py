from __future__ import annotations

import hashlib
import json
from pathlib import Path

import joblib
import sklearn

ROOT = Path("/app")
DATASET = ROOT / "sybil_iiot_dataset_full.csv"

print("=== SOFTWARE ===")
print("scikit-learn:", sklearn.__version__)

print("\n=== DATASET ===")
print("Path:", DATASET)
print("Exists:", DATASET.exists())

if DATASET.exists():
    digest = hashlib.sha256(DATASET.read_bytes()).hexdigest()
    print("SHA256:", digest)

print("\n=== SERIALIZED ARTIFACTS ===")

artifact_names = [
    "scaler.pkl",
    "label_encoder.pkl",
    "encoder.pkl",
    "rf_behavioral_evidence.pkl",
    "behavioral_rf.pkl",
]

for name in artifact_names:
    path = ROOT / name

    if not path.exists():
        continue

    try:
        obj = joblib.load(path)

        print(f"\n{name}")
        print("Class:", type(obj).__module__ + "." + type(obj).__name__)

        for attribute in [
            "classes_",
            "center_",
            "mean_",
            "scale_",
            "n_features_in_",
            "feature_names_in_",
        ]:
            if hasattr(obj, attribute):
                value = getattr(obj, attribute)
                print(f"{attribute}:", value)

    except Exception as exc:
        print(f"\n{name}: LOAD ERROR: {exc}")

print("\n=== RELEVANT FILES ===")

tokens = (
    "manifest",
    "metadata",
    "split",
    "config",
    "test_node",
    "train_node",
    "validation_node",
)

relevant_files = sorted(
    path
    for path in ROOT.rglob("*")
    if path.is_file()
    and any(token in path.name.lower() for token in tokens)
    and ".venv" not in path.parts
    and "evidence" not in path.parts
)

for path in relevant_files:
    print(path.relative_to(ROOT))

print("\n=== JSON PROVENANCE VALUES ===")

key_tokens = (
    "seed",
    "split",
    "train",
    "test",
    "val",
    "node",
    "dataset",
    "sha",
    "scaler",
    "network_size",
    "feature",
)

def walk(value, prefix=""):
    if isinstance(value, dict):
        for key, item in value.items():
            location = f"{prefix}.{key}" if prefix else str(key)

            if isinstance(item, (dict, list)):
                yield from walk(item, location)
            elif any(token in str(key).lower() for token in key_tokens):
                yield location, item

    elif isinstance(value, list):
        if len(value) <= 50:
            yield prefix, value

json_files = [
    path
    for path in relevant_files
    if path.suffix.lower() == ".json"
]

for path in json_files:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))

        values = list(walk(payload))

        if not values:
            continue

        print(f"\n--- {path.relative_to(ROOT)} ---")

        for key, value in values[:100]:
            print(f"{key}: {value}")

    except Exception as exc:
        print(f"\n--- {path.relative_to(ROOT)} ---")
        print("READ ERROR:", exc)
