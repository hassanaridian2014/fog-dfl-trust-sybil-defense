import json
from pathlib import Path

import pandas as pd
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    f1_score,
)

EXPECTED_NODES = {
    f"cooja_node_{number}"
    for number in range(2, 22)
}

raw = pd.read_csv(
    "cooja_raw_events.csv"
)

results = pd.read_csv(
    "results_cooja_20mote.csv"
)

network = pd.read_csv(
    "cooja_network_metrics.csv"
)

for dataframe in (
    raw,
    results,
    network,
):
    dataframe["device_id"] = (
        dataframe["device_id"].astype(str)
    )

raw_nodes = set(
    raw["device_id"].unique()
)

result_nodes = set(
    results["device_id"].unique()
)

network_nodes = set(
    network["device_id"].unique()
)

print("=== COOJA COVERAGE ===")

print(
    f"Raw events: {len(raw)} | "
    f"nodes: {len(raw_nodes)}"
)

print(
    f"Runtime results: {len(results)} | "
    f"nodes: {len(result_nodes)}"
)

print(
    f"Network metrics: {len(network)} | "
    f"nodes: {len(network_nodes)}"
)

print(
    "Missing from raw:",
    sorted(EXPECTED_NODES - raw_nodes),
)

print(
    "Missing from runtime results:",
    sorted(EXPECTED_NODES - result_nodes),
)

print(
    "Missing from network metrics:",
    sorted(EXPECTED_NODES - network_nodes),
)

print("\n=== RESULT ROWS PER NODE ===")

print(
    results.groupby("device_id")
    .size()
    .sort_index()
    .to_string()
)

required_prediction_columns = {
    "true_label",
    "framework_prediction",
}

if required_prediction_columns.issubset(
    results.columns
):
    labels = sorted(
        set(results["true_label"])
        | set(results["framework_prediction"])
    )

    macro_f1 = 100 * f1_score(
        results["true_label"],
        results["framework_prediction"],
        average="macro",
        zero_division=0,
    )

    print(
        f"\nCooja window Macro-F1: "
        f"{macro_f1:.2f}%"
    )

    print(
        classification_report(
            results["true_label"],
            results["framework_prediction"],
            labels=labels,
            digits=3,
            zero_division=0,
        )
    )

    print(
        f"Confusion labels={labels}"
    )

    print(
        confusion_matrix(
            results["true_label"],
            results["framework_prediction"],
            labels=labels,
        )
    )

print("\n=== NETWORK METRICS ===")

for column in (
    "pdr_percent",
    "packet_loss_percent",
    "avg_behavior_latency_ms",
    "avg_energy_feature",
):
    values = pd.to_numeric(
        network[column],
        errors="coerce",
    )

    print(
        f"{column}: "
        f"mean={values.mean():.2f} | "
        f"median={values.median():.2f} | "
        f"min={values.min():.2f} | "
        f"max={values.max():.2f}"
    )

for column in (
    "final_energest_cpu",
    "final_energest_lpm",
    "final_energest_tx",
    "final_energest_rx",
):
    values = pd.to_numeric(
        network[column],
        errors="coerce",
    )

    zero_percent = (
        100 * values.eq(0).mean()
    )

    print(
        f"{column}: "
        f"zero values={zero_percent:.1f}%"
    )

summary = {
    "expected_nodes": 20,
    "raw_event_count": len(raw),
    "raw_node_count": len(raw_nodes),
    "runtime_result_count": len(results),
    "runtime_node_count": len(result_nodes),
    "network_metric_node_count": len(
        network_nodes
    ),
    "missing_from_raw": sorted(
        EXPECTED_NODES - raw_nodes
    ),
    "missing_from_results": sorted(
        EXPECTED_NODES - result_nodes
    ),
    "missing_from_network_metrics": sorted(
        EXPECTED_NODES - network_nodes
    ),
    "pdr_uses_estimated_generated_packets": (
        "generated_packets_estimated"
        in network.columns
    ),
}

Path(
    "cooja_audit_v2_summary.json"
).write_text(
    json.dumps(
        summary,
        indent=2,
    ),
    encoding="utf-8",
)

print(
    "\nSaved: cooja_audit_v2_summary.json"
)
