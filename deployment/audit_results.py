from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import classification_report, confusion_matrix


SEEDS = [42, 43, 44, 45, 46]

RESULT_CANDIDATES = {
    42: [
        "results_heldout_replay_seed42.csv",
        "results_seed_42.csv",
        "results_seed42.csv",
    ],
}

NODE_FILE_PATTERNS = [
    "held_out_test_nodes_seed{seed}.json",
    "heldout_test_nodes_seed{seed}.json",
    "verified_node_split_seed{seed}.json",
    "verified_node_split_seed42.json",
]


def find_existing(candidates: list[str]) -> Path:
    for candidate in candidates:
        path = Path(candidate)
        if path.exists():
            return path

    raise FileNotFoundError(
        "None of these files exists:\n"
        + "\n".join(candidates)
    )


def result_file(seed: int) -> Path:
    candidates = RESULT_CANDIDATES.get(
        seed,
        [
            f"results_seed_{seed}.csv",
            f"results_seed{seed}.csv",
        ],
    )
    return find_existing(candidates)


def node_file(seed: int) -> Path:
    candidates = [
        pattern.format(seed=seed)
        for pattern in NODE_FILE_PATTERNS
    ]

    # Prevent seed 43–46 from silently using seed 42.
    if seed != 42:
        candidates = [
            path for path in candidates
            if "seed42" not in path
        ]

    return find_existing(candidates)


def extract_test_nodes(path: Path) -> set[str]:
    payload = json.loads(
        path.read_text(encoding="utf-8")
    )

    if isinstance(payload, list):
        return {str(value) for value in payload}

    if isinstance(payload, dict):
        candidate_keys = [
            "test_nodes",
            "heldout_nodes",
            "held_out_test_nodes",
            "nodes",
        ]

        for key in candidate_keys:
            value = payload.get(key)

            if isinstance(value, list):
                return {str(item) for item in value}

    raise ValueError(
        f"Could not extract test-node list from {path}. "
        f"JSON type={type(payload).__name__}"
    )


def first_existing_column(
    dataframe: pd.DataFrame,
    candidates: list[str],
) -> str:
    for candidate in candidates:
        if candidate in dataframe.columns:
            return candidate

    raise KeyError(
        "Missing required column. Expected one of: "
        + ", ".join(candidates)
    )


def majority_value(series: pd.Series):
    clean = series.dropna()

    if clean.empty:
        return np.nan

    counts = clean.value_counts()
    maximum = counts.max()
    tied = set(counts[counts.eq(maximum)].index)

    # In a tie, use the latest value.
    for value in reversed(clean.tolist()):
        if value in tied:
            return value

    return clean.iloc[-1]


def numeric_mean(
    dataframe: pd.DataFrame,
    column: str,
) -> float:
    if column not in dataframe.columns:
        return float("nan")

    values = pd.to_numeric(
        dataframe[column],
        errors="coerce",
    )

    return float(values.mean())


for seed in SEEDS:
    csv_path = result_file(seed)
    json_path = node_file(seed)

    expected_nodes = extract_test_nodes(json_path)
    dataframe = pd.read_csv(csv_path)

    node_column = first_existing_column(
        dataframe,
        ["device_id", "node_id"],
    )
    true_column = first_existing_column(
        dataframe,
        ["true_label", "label"],
    )
    prediction_column = first_existing_column(
        dataframe,
        [
            "framework_prediction",
            "framework_pred",
            "predicted_label",
            "prediction",
        ],
    )

    dataframe[node_column] = (
        dataframe[node_column].astype(str)
    )

    filtered = dataframe[
        dataframe[node_column].isin(expected_nodes)
    ].copy()

    evaluated_nodes = set(
        filtered[node_column].unique()
    )
    missing_nodes = sorted(
        expected_nodes - evaluated_nodes
    )
    unexpected_nodes = sorted(
        evaluated_nodes - expected_nodes
    )

    print("\n" + "=" * 78)
    print(
        f"SEED {seed} | "
        f"results={csv_path} | "
        f"split={json_path}"
    )
    print(
        f"Expected nodes: {len(expected_nodes)} | "
        f"evaluated: {len(evaluated_nodes)}"
    )
    print("Missing nodes:", missing_nodes)
    print("Unexpected nodes:", unexpected_nodes)

    if filtered.empty:
        print("ERROR: No matching held-out rows.")
        continue

    if "timestamp" in filtered.columns:
        filtered = filtered.sort_values("timestamp")

    node_results = (
        filtered.groupby(node_column)
        .agg(
            true_label=(
                true_column,
                majority_value,
            ),
            framework_prediction=(
                prediction_column,
                majority_value,
            ),
            windows=(
                node_column,
                "size",
            ),
        )
        .reset_index()
    )

    labels = sorted(
        set(node_results["true_label"].astype(str))
        | set(
            node_results[
                "framework_prediction"
            ].astype(str)
        )
    )

    print("\nNode-level classification report:")
    print(
        classification_report(
            node_results["true_label"],
            node_results["framework_prediction"],
            labels=labels,
            digits=3,
            zero_division=0,
        )
    )

    print(
        "Confusion matrix "
        f"(rows=true, columns=predicted; labels={labels}):"
    )
    print(
        confusion_matrix(
            node_results["true_label"],
            node_results["framework_prediction"],
            labels=labels,
        )
    )

    windows = node_results["windows"]

    print(
        "\nWindows per node: "
        f"min={int(windows.min())}, "
        f"median={float(windows.median()):.0f}, "
        f"max={int(windows.max())}"
    )

    if "tx_hash" in filtered.columns:
        tx_hashes = (
            filtered["tx_hash"]
            .dropna()
            .astype(str)
            .str.strip()
        )

        valid_hashes = tx_hashes[
            tx_hashes.str.match(
                r"^0x[a-fA-F0-9]{16,}$",
                na=False,
            )
        ]

        unique_transactions = (
            valid_hashes.nunique()
        )
    else:
        unique_transactions = 0

    gas_mean = numeric_mean(
        filtered,
        "gas_used",
    )
    blockchain_latency = numeric_mean(
        filtered,
        "blockchain_latency_ms",
    )
    inference_latency = numeric_mean(
        filtered,
        "inference_latency_ms",
    )
    end_to_end_latency = numeric_mean(
        filtered,
        "end_to_end_latency_ms",
    )
    cpu_mean = numeric_mean(
        filtered,
        "cpu_percent",
    )
    memory_mean = numeric_mean(
        filtered,
        "memory_mb",
    )

    print("\nDeployment metrics:")
    print(
        f"Unique blockchain transactions: "
        f"{unique_transactions}"
    )
    print(f"Mean gas used: {gas_mean:.2f}")
    print(
        "Mean blockchain latency: "
        f"{blockchain_latency:.2f} ms"
    )
    print(
        "Mean inference latency: "
        f"{inference_latency:.2f} ms"
    )
    print(
        "Mean end-to-end latency: "
        f"{end_to_end_latency:.2f} ms"
    )
    print(f"Mean CPU: {cpu_mean:.2f}%")
    print(f"Mean memory: {memory_mean:.2f} MB")

print("\n" + "=" * 78)
print("AUDIT COMPLETED")
