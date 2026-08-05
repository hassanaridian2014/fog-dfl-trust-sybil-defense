from __future__ import annotations

import hashlib
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.preprocessing import RobustScaler


ROOT = Path("/app")
DATASET = ROOT / "sybil_iiot_dataset_full.csv"
OUTPUT_CSV = ROOT / "heldout_test_nodes_seed42.csv"
OUTPUT_JSON = ROOT / "verified_node_split_seed42.json"

SEED = 42
TRAIN_SIZE = 0.70
VAL_SIZE = 0.15

FEATURES = [
    "sent_total",
    "received_total",
    "protocol_diversity",
    "message_burstiness",
    "mqtt_ratio",
    "discovery_ratio",
    "protocol_entropy",
    "unique_peers",
    "dominant_protocol_ratio",
    "avg_latency",
    "latency_spike_ratio",
    "avg_msg_size",
    "avg_energy",
    "energy_variance",
    "avg_enr_similarity",
    "peer_overlap_ratio",
]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def safe_node_split(
    dataframe,
    seed=42,
    train_frac=0.70,
    val_frac=0.15,
):
    """
    Exact class-wise node split used by the Kaggle notebook.
    """
    node_label = (
        dataframe.groupby("node_id")["y"]
        .first()
        .reset_index()
    )

    nodes = node_label["node_id"].to_numpy()
    labels = node_label["y"].to_numpy()

    rng = np.random.default_rng(seed)

    train_nodes = []
    val_nodes = []
    test_nodes = []

    for class_id in np.unique(labels):
        class_nodes = nodes[labels == class_id].copy()
        rng.shuffle(class_nodes)

        node_count = len(class_nodes)

        if node_count < 3:
            train_nodes.extend(class_nodes.tolist())
            continue

        test_count = max(
            1,
            int(
                round(
                    node_count
                    * (1.0 - train_frac - val_frac)
                )
            ),
        )

        val_count = max(
            1,
            int(round(node_count * val_frac)),
        )

        if test_count + val_count >= node_count:
            test_count = 1
            val_count = 1

        test_nodes.extend(
            class_nodes[:test_count].tolist()
        )

        val_nodes.extend(
            class_nodes[
                test_count:test_count + val_count
            ].tolist()
        )

        train_nodes.extend(
            class_nodes[
                test_count + val_count:
            ].tolist()
        )

    return (
        np.asarray(train_nodes),
        np.asarray(val_nodes),
        np.asarray(test_nodes),
    )


df = pd.read_csv(DATASET)

required = set(FEATURES) | {"node_id", "label"}
missing = sorted(required - set(df.columns))

if missing:
    raise SystemExit(f"ERROR: Missing columns: {missing}")

# Every node must have exactly one supervised label.
node_label_counts = df.groupby("node_id")["label"].nunique()

if int(node_label_counts.max()) != 1:
    bad = node_label_counts[node_label_counts.ne(1)]
    raise SystemExit(
        "ERROR: Nodes with inconsistent labels:\n"
        + bad.to_string()
    )

encoder = joblib.load(ROOT / "label_encoder.pkl")
saved_scaler = joblib.load(ROOT / "scaler.pkl")

if not isinstance(saved_scaler, RobustScaler):
    raise SystemExit(
        "ERROR: Saved scaler is not RobustScaler: "
        f"{type(saved_scaler).__name__}"
    )

df["label"] = df["label"].astype(str)
df["y"] = encoder.transform(df["label"])

train_nodes, val_nodes, test_nodes = safe_node_split(
    df,
    seed=SEED,
    train_frac=TRAIN_SIZE,
    val_frac=VAL_SIZE,
)

train_set = set(train_nodes)
val_set = set(val_nodes)
test_set = set(test_nodes)

assert train_set.isdisjoint(val_set)
assert train_set.isdisjoint(test_set)
assert val_set.isdisjoint(test_set)
assert train_set | val_set | test_set == set(nodes)

train_mask = df["node_id"].isin(train_set).to_numpy()
val_mask = df["node_id"].isin(val_set).to_numpy()
test_mask = df["node_id"].isin(test_set).to_numpy()

X_raw = df[FEATURES].to_numpy(dtype=np.float32)

reconstructed_scaler = RobustScaler().fit(X_raw[train_mask])

center_difference = np.abs(
    np.asarray(saved_scaler.center_, dtype=float)
    - np.asarray(reconstructed_scaler.center_, dtype=float)
)

scale_difference = np.abs(
    np.asarray(saved_scaler.scale_, dtype=float)
    - np.asarray(reconstructed_scaler.scale_, dtype=float)
)

center_match = np.allclose(
    saved_scaler.center_,
    reconstructed_scaler.center_,
    rtol=1e-6,
    atol=1e-7,
)

scale_match = np.allclose(
    saved_scaler.scale_,
    reconstructed_scaler.scale_,
    rtol=1e-6,
    atol=1e-7,
)

print("Dataset SHA256:", sha256(DATASET))
print("Scaler class:", type(saved_scaler).__name__)
print("Encoder classes:", list(encoder.classes_))
print()
print(
    "Node counts:",
    len(train_nodes),
    len(val_nodes),
    len(test_nodes),
)
print(
    "Window counts:",
    int(train_mask.sum()),
    int(val_mask.sum()),
    int(test_mask.sum()),
)
print()
print("Scaler center match:", center_match)
print("Scaler scale match:", scale_match)
print(
    "Maximum center difference:",
    float(center_difference.max()),
)
print(
    "Maximum scale difference:",
    float(scale_difference.max()),
)

if not center_match or not scale_match:
    raise SystemExit(
        "\nVERIFICATION FAILED: reconstructed split does not "
        "reproduce the exported scaler. No held-out CSV created."
    )

heldout = df.loc[test_mask].drop(columns=["y"]).copy()
heldout.to_csv(OUTPUT_CSV, index=False)

split_record = {
    "dataset_sha256": sha256(DATASET),
    "seed": SEED,
    "method": "stratified node-level 70/15/15 split",
    "scaler": "RobustScaler fitted on training windows only",
    "scaler_center_match": bool(center_match),
    "scaler_scale_match": bool(scale_match),
    "maximum_center_difference": float(center_difference.max()),
    "maximum_scale_difference": float(scale_difference.max()),
    "train_node_count": len(train_nodes),
    "validation_node_count": len(val_nodes),
    "test_node_count": len(test_nodes),
    "train_window_count": int(train_mask.sum()),
    "validation_window_count": int(val_mask.sum()),
    "test_window_count": int(test_mask.sum()),
    "train_nodes": sorted(map(str, train_nodes)),
    "validation_nodes": sorted(map(str, val_nodes)),
    "test_nodes": sorted(map(str, test_nodes)),
    "heldout_csv": OUTPUT_CSV.name,
    "heldout_csv_sha256": sha256(OUTPUT_CSV),
}

OUTPUT_JSON.write_text(
    json.dumps(split_record, indent=2),
    encoding="utf-8",
)

print("\nVERIFICATION PASSED")
print("Held-out CSV:", OUTPUT_CSV)
print("Held-out SHA256:", sha256(OUTPUT_CSV))
print("Split record:", OUTPUT_JSON)

print("\nHeld-out labels:")
print(heldout["label"].value_counts().to_string())

print("\nHeld-out nodes per label:")
print(
    heldout.groupby("label")["node_id"]
    .nunique()
    .to_string()
)
