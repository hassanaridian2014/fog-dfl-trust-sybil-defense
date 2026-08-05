import json

import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
)

SEEDS = [42, 43, 44, 45, 46]
SUMMARY = []


def load_nodes(seed):
    path = (
        "held_out_test_nodes_seed42.json"
        if seed == 42
        else f"held_out_test_nodes_{seed}.json"
    )

    with open(path, "r", encoding="utf-8") as file:
        obj = json.load(file)

    if isinstance(obj, list):
        return set(map(str, obj))

    for key in (
        "test_nodes",
        "heldout_nodes",
        "held_out_test_nodes",
    ):
        if key in obj and isinstance(obj[key], list):
            return set(map(str, obj[key]))

    raise ValueError(
        f"No test-node list found inside {path}"
    )


def majority_vote(series):
    clean = series.dropna()

    if clean.empty:
        return None

    counts = clean.value_counts()
    winners = set(
        counts[counts.eq(counts.max())].index
    )

    # Latest prediction wins when vote is tied.
    for value in reversed(clean.tolist()):
        if value in winners:
            return value

    return clean.iloc[-1]


for seed in SEEDS:
    result_file = (
        "results_heldout_replay_seed42.csv"
        if seed == 42
        else f"results_seed_{seed}.csv"
    )

    expected_nodes = load_nodes(seed)
    df = pd.read_csv(result_file)

    required = {
        "device_id",
        "true_label",
        "framework_prediction",
        "raw_prediction",
    }

    missing_columns = required - set(df.columns)

    if missing_columns:
        raise RuntimeError(
            f"{result_file} missing columns: "
            f"{sorted(missing_columns)}"
        )

    df["device_id"] = df["device_id"].astype(str)

    heldout = df[
        df["device_id"].isin(expected_nodes)
    ].copy()

    if heldout.empty:
        raise RuntimeError(
            f"Seed {seed}: no held-out results found"
        )

    if "timestamp" in heldout.columns:
        heldout["_timestamp"] = pd.to_datetime(
            heldout["timestamp"],
            errors="coerce",
            utc=True,
        )

        heldout = heldout.sort_values(
            "_timestamp",
            kind="stable",
            na_position="first",
        )

    inconsistent = (
        heldout.groupby("device_id")["true_label"]
        .nunique()
    )

    if int(inconsistent.max()) != 1:
        raise RuntimeError(
            f"Seed {seed}: inconsistent true labels"
        )

    evaluated_nodes = set(
        heldout["device_id"].unique()
    )

    missing_nodes = sorted(
        expected_nodes - evaluated_nodes
    )

    grouped = heldout.groupby(
        "device_id",
        sort=True,
    )

    # Majority prediction across all windows.
    majority_nodes = grouped.agg(
        true_label=("true_label", "first"),
        prediction=(
            "framework_prediction",
            majority_vote,
        ),
        windows=("device_id", "size"),
    ).reset_index()

    # Final deployment state for each node.
    final_nodes = grouped.tail(1)[
        [
            "device_id",
            "true_label",
            "framework_prediction",
        ]
    ].rename(
        columns={
            "framework_prediction": "prediction"
        }
    )

    window_framework_f1 = 100 * f1_score(
        heldout["true_label"],
        heldout["framework_prediction"],
        average="macro",
        zero_division=0,
    )

    window_raw_f1 = 100 * f1_score(
        heldout["true_label"],
        heldout["raw_prediction"],
        average="macro",
        zero_division=0,
    )

    majority_f1 = 100 * f1_score(
        majority_nodes["true_label"],
        majority_nodes["prediction"],
        average="macro",
        zero_division=0,
    )

    majority_accuracy = 100 * accuracy_score(
        majority_nodes["true_label"],
        majority_nodes["prediction"],
    )

    final_f1 = 100 * f1_score(
        final_nodes["true_label"],
        final_nodes["prediction"],
        average="macro",
        zero_division=0,
    )

    final_accuracy = 100 * accuracy_score(
        final_nodes["true_label"],
        final_nodes["prediction"],
    )

    labels = sorted(
        set(majority_nodes["true_label"])
        | set(majority_nodes["prediction"])
    )

    # Count only unique valid blockchain hashes.
    transactions = heldout.copy()

    if "tx_hash" in transactions.columns:
        transactions["_tx_hash"] = (
            transactions["tx_hash"]
            .astype("string")
            .str.strip()
        )

        transactions = transactions[
            transactions["_tx_hash"].str.match(
                r"^0x[a-fA-F0-9]{16,}$",
                na=False,
            )
        ].drop_duplicates("_tx_hash")
    else:
        transactions = transactions.iloc[0:0]

    def numeric_mean(column):
        if column not in heldout.columns:
            return float("nan")

        return pd.to_numeric(
            heldout[column],
            errors="coerce",
        ).mean()

    if (
        not transactions.empty
        and "gas_used" in transactions.columns
    ):
        gas_mean = pd.to_numeric(
            transactions["gas_used"],
            errors="coerce",
        ).mean()
    else:
        gas_mean = float("nan")

    cpu_percent = numeric_mean("cpu_percent")

    print("\n" + "=" * 78)

    print(
        f"SEED {seed} | "
        f"expected={len(expected_nodes)} | "
        f"evaluated={len(evaluated_nodes)} | "
        f"missing={missing_nodes}"
    )

    print(
        "Windows/node: "
        f"min={majority_nodes['windows'].min()} | "
        f"median={majority_nodes['windows'].median():.0f} | "
        f"max={majority_nodes['windows'].max()}"
    )

    print(
        "Window-level: "
        f"framework F1={window_framework_f1:.2f}% | "
        f"raw F1={window_raw_f1:.2f}%"
    )

    print(
        "Node-majority: "
        f"F1={majority_f1:.2f}% | "
        f"accuracy={majority_accuracy:.2f}%"
    )

    print(
        "Node-final-state: "
        f"F1={final_f1:.2f}% | "
        f"accuracy={final_accuracy:.2f}%"
    )

    print(
        f"Confusion matrix labels={labels}"
    )

    print(
        confusion_matrix(
            majority_nodes["true_label"],
            majority_nodes["prediction"],
            labels=labels,
        )
    )

    print(
        "Runtime: "
        f"unique tx={len(transactions)} | "
        f"gas/tx={gas_mean:.0f} | "
        f"blockchain={numeric_mean('blockchain_latency_ms'):.1f} ms | "
        f"inference={numeric_mean('inference_latency_ms'):.1f} ms | "
        f"e2e={numeric_mean('end_to_end_latency_ms'):.1f} ms | "
        f"CPU={cpu_percent / 100:.2f} cores | "
        f"memory={numeric_mean('memory_mb'):.0f} MB"
    )

    SUMMARY.append(
        {
            "seed": seed,
            "expected_nodes": len(expected_nodes),
            "evaluated_nodes": len(evaluated_nodes),
            "missing_nodes": ";".join(missing_nodes),
            "window_framework_f1": window_framework_f1,
            "window_raw_f1": window_raw_f1,
            "node_majority_f1": majority_f1,
            "node_majority_accuracy": majority_accuracy,
            "node_final_f1": final_f1,
            "node_final_accuracy": final_accuracy,
            "unique_transactions": len(transactions),
            "gas_per_unique_transaction": gas_mean,
            "blockchain_latency_ms": numeric_mean(
                "blockchain_latency_ms"
            ),
            "inference_latency_ms": numeric_mean(
                "inference_latency_ms"
            ),
            "end_to_end_latency_ms": numeric_mean(
                "end_to_end_latency_ms"
            ),
            "cpu_cores": cpu_percent / 100,
            "memory_mb": numeric_mean("memory_mb"),
        }
    )


summary = pd.DataFrame(SUMMARY)

summary.to_csv(
    "deployment_audit_v2_summary.csv",
    index=False,
)

print("\n" + "=" * 78)
print("FIVE-SEED MEAN ± STD")

metrics = [
    "window_framework_f1",
    "window_raw_f1",
    "node_majority_f1",
    "node_majority_accuracy",
    "node_final_f1",
    "node_final_accuracy",
    "gas_per_unique_transaction",
    "blockchain_latency_ms",
    "inference_latency_ms",
    "end_to_end_latency_ms",
    "cpu_cores",
    "memory_mb",
]

for metric in metrics:
    values = pd.to_numeric(
        summary[metric],
        errors="coerce",
    ).dropna()

    print(
        f"{metric}: "
        f"{values.mean():.2f} ± "
        f"{values.std(ddof=1):.2f}"
    )

gain = (
    summary["node_majority_f1"].mean()
    - 90.42
)

print(
    "Numerical node-majority gain "
    f"vs base-paper DFL: {gain:.2f} pp"
)

print(
    "Saved: deployment_audit_v2_summary.csv"
)
