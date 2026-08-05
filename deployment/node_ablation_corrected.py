import json
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from sklearn.metrics import f1_score


def find_time_column(df):
    candidates = [
        "timestamp",
        "received_at",
        "event_timestamp",
        "created_at",
        "time",
    ]

    return next(
        (column for column in candidates if column in df.columns),
        None,
    )


def prepare_ordered(df):
    df = df.copy()

    time_column = find_time_column(df)

    if time_column:
        parsed = pd.to_datetime(
            df[time_column],
            errors="coerce",
            utc=True,
        )

        numeric = pd.to_numeric(
            df[time_column],
            errors="coerce",
        )

        if parsed.notna().sum() >= numeric.notna().sum():
            df["_event_order"] = parsed
        else:
            df["_event_order"] = numeric

        df = df.sort_values(
            ["device_id", "_event_order"],
            kind="stable",
        )
    else:
        df["_event_order"] = np.arange(len(df))

    return df


def majority_vote(series):
    values = series.dropna().astype(str)

    if values.empty:
        return np.nan

    counts = values.value_counts()
    maximum = counts.max()
    tied = set(counts[counts == maximum].index)

    if len(tied) == 1:
        return next(iter(tied))

    # Deterministic tie-break:
    # choose the latest prediction among tied labels.
    for value in reversed(values.tolist()):
        if value in tied:
            return value

    return values.iloc[-1]


def node_prediction_table(df, prediction_columns):
    df = prepare_ordered(df)

    required = {
        "device_id",
        "true_label",
        *prediction_columns,
    }

    missing = required.difference(df.columns)

    if missing:
        raise ValueError(
            "Missing columns: " + ", ".join(sorted(missing))
        )

    grouped = df.groupby(
        "device_id",
        sort=False,
    )

    node_df = pd.DataFrame({
        "true_label": grouped["true_label"].agg(majority_vote),
    })

    for column in prediction_columns:
        node_df[column] = grouped[column].agg(majority_vote)

    return node_df.dropna()


def node_macro_f1(df, prediction_column):
    node_df = node_prediction_table(
        df,
        [prediction_column],
    )

    score = f1_score(
        node_df["true_label"],
        node_df[prediction_column],
        average="macro",
        zero_division=0,
    ) * 100.0

    return float(score), int(len(node_df))


def final_honest_decision_rates(df):
    if not {
        "device_id",
        "true_label",
        "decision",
    }.issubset(df.columns):
        return np.nan, np.nan

    ordered = prepare_ordered(df)

    final_rows = (
        ordered
        .groupby("device_id", sort=False)
        .tail(1)
    )

    honest = final_rows[
        final_rows["true_label"]
        .astype(str)
        .eq("honest")
    ]

    if honest.empty:
        return np.nan, np.nan

    decisions = honest["decision"].astype(str)

    false_restriction = decisions.isin(
        ["restrict", "quarantine", "revoke"]
    ).mean() * 100.0

    false_quarantine = decisions.isin(
        ["quarantine", "revoke"]
    ).mean() * 100.0

    return (
        float(false_restriction),
        float(false_quarantine),
    )


# ------------------------------------------------------------
# 1. Ten-seed deployment
# ------------------------------------------------------------

runs = [
    (
        "r42",
        "results_seed_r42.csv",
        "held_out_test_nodes_r42.json",
    ),
    (
        "r47",
        "results_seed_r47.csv",
        "held_out_test_nodes_r47.json",
    ),
    (
        "r48",
        "results_seed_r48.csv",
        "held_out_test_nodes_r48.json",
    ),
    (
        "r49",
        "results_seed_r49.csv",
        "held_out_test_nodes_r49.json",
    ),
    (
        "r50",
        "results_seed_r50.csv",
        "held_out_test_nodes_r50.json",
    ),
    (
        "r51",
        "results_seed_r51.csv",
        "held_out_test_nodes_r51.json",
    ),
    (
        "43",
        "results_seed_43.csv",
        "held_out_test_nodes_43.json",
    ),
    (
        "44",
        "results_seed_44.csv",
        "held_out_test_nodes_44.json",
    ),
    (
        "45",
        "results_seed_45.csv",
        "held_out_test_nodes_45.json",
    ),
    (
        "46",
        "results_seed_46.csv",
        "held_out_test_nodes_46.json",
    ),
]

deployment_rows = []

for run_name, csv_name, nodes_json in runs:
    csv_path = Path(csv_name)
    json_path = Path(nodes_json)

    if not csv_path.exists() or not json_path.exists():
        print(f"Skipping missing run: {run_name}")
        continue

    test_nodes = set(
        map(str, json.loads(json_path.read_text()))
    )

    df = pd.read_csv(csv_path)

    df = df[
        df["device_id"]
        .astype(str)
        .isin(test_nodes)
    ].copy()

    raw_f1, raw_nodes = node_macro_f1(
        df,
        "raw_dfl_prediction",
    )

    framework_f1, framework_nodes = node_macro_f1(
        df,
        "framework_prediction",
    )

    false_restrict, false_quarantine = (
        final_honest_decision_rates(df)
    )

    deployment_rows.append({
        "run": run_name,
        "raw_node_macro_f1": raw_f1,
        "framework_node_macro_f1": framework_f1,
        "gain_pp": framework_f1 - raw_f1,
        "evaluated_nodes": framework_nodes,
        "honest_false_restriction_pct": false_restrict,
        "honest_false_quarantine_pct": false_quarantine,
    })


deployment_df = pd.DataFrame(deployment_rows)

if deployment_df.empty:
    raise RuntimeError("No deployment runs were found.")

deployment_df.to_csv(
    "Table_node_ablation_10seed_per_run.csv",
    index=False,
)

raw_deployment_mean = deployment_df[
    "raw_node_macro_f1"
].mean()

raw_deployment_std = deployment_df[
    "raw_node_macro_f1"
].std(ddof=1)

framework_deployment_mean = deployment_df[
    "framework_node_macro_f1"
].mean()

framework_deployment_std = deployment_df[
    "framework_node_macro_f1"
].std(ddof=1)

print("\n=== DEPLOYMENT: NODE LEVEL, TEN SEEDS ===")

print(
    f"Raw Fog-DFL detector: "
    f"{raw_deployment_mean:.2f} ± "
    f"{raw_deployment_std:.2f}"
)

print(
    f"Proposed framework: "
    f"{framework_deployment_mean:.2f} ± "
    f"{framework_deployment_std:.2f}"
)

print(
    f"Trust-fusion gain: "
    f"+{framework_deployment_mean - raw_deployment_mean:.2f} pp"
)


# ------------------------------------------------------------
# 2. Cooja pilot
# ------------------------------------------------------------

cooja_path = Path("results_cooja_20mote_fixed.csv")

if not cooja_path.exists():
    raise FileNotFoundError(cooja_path)

cooja_df = pd.read_csv(cooja_path)

raw_cooja, raw_cooja_nodes = node_macro_f1(
    cooja_df,
    "raw_dfl_prediction",
)

framework_cooja, framework_cooja_nodes = node_macro_f1(
    cooja_df,
    "framework_prediction",
)

cooja_false_restrict, cooja_false_quarantine = (
    final_honest_decision_rates(cooja_df)
)

print("\n=== COOJA PILOT: NODE LEVEL ===")

print(f"Raw Fog-DFL detector: {raw_cooja:.2f}")
print(f"Proposed framework: {framework_cooja:.2f}")
print(f"Trust-fusion gain: +{framework_cooja - raw_cooja:.2f} pp")
print(f"Evaluated nodes: {framework_cooja_nodes}")
print(f"Honest false restriction: {cooja_false_restrict:.2f}%")
print(f"Honest false quarantine: {cooja_false_quarantine:.2f}%")


# ------------------------------------------------------------
# 3. Communication-load sweep
# ------------------------------------------------------------

load_rows = []

for level in ["low", "medium", "high"]:
    path = Path(
        f"live_deployment_results_{level}.csv"
    )

    if not path.exists():
        raise FileNotFoundError(path)

    df = pd.read_csv(path)

    raw_f1, raw_nodes = node_macro_f1(
        df,
        "raw_dfl_prediction",
    )

    framework_f1, framework_nodes = node_macro_f1(
        df,
        "framework_prediction",
    )

    false_restrict, false_quarantine = (
        final_honest_decision_rates(df)
    )

    load_rows.append({
        "load": level,
        "coverage_nodes": framework_nodes,
        "raw_node_macro_f1": raw_f1,
        "framework_node_macro_f1": framework_f1,
        "trust_fusion_gain_pp": framework_f1 - raw_f1,
        "honest_false_restriction_pct": false_restrict,
        "honest_false_quarantine_pct": false_quarantine,
    })


load_df = pd.DataFrame(load_rows)

load_df.to_csv(
    "Table_loadsweep_node_level_ablation.csv",
    index=False,
)

print("\n=== LOAD SWEEP: NODE LEVEL ===")
print(load_df.round(2).to_string(index=False))


# ------------------------------------------------------------
# 4. Save consolidated ablation table
# ------------------------------------------------------------

offline_raw = 93.28
offline_framework = 94.21

ablation_df = pd.DataFrame([
    {
        "environment": "Offline",
        "raw_node_macro_f1": offline_raw,
        "framework_node_macro_f1": offline_framework,
        "gain_pp": offline_framework - offline_raw,
    },
    {
        "environment": "Deployment (10 seeds)",
        "raw_node_macro_f1": raw_deployment_mean,
        "framework_node_macro_f1": framework_deployment_mean,
        "gain_pp": (
            framework_deployment_mean
            - raw_deployment_mean
        ),
    },
    {
        "environment": "Cooja packet-level",
        "raw_node_macro_f1": raw_cooja,
        "framework_node_macro_f1": framework_cooja,
        "gain_pp": framework_cooja - raw_cooja,
    },
])

ablation_df.to_csv(
    "Table_node_level_ablation.csv",
    index=False,
)


# ------------------------------------------------------------
# 5. Regenerate node-level ablation figure
# ------------------------------------------------------------

labels = ablation_df["environment"].tolist()
raw_values = ablation_df["raw_node_macro_f1"].to_numpy()
framework_values = ablation_df[
    "framework_node_macro_f1"
].to_numpy()

x = np.arange(len(labels))
width = 0.36

fig, ax = plt.subplots(figsize=(10, 6))

bars_raw = ax.bar(
    x - width / 2,
    raw_values,
    width,
    label="Raw Fog-DFL detector",
)

bars_framework = ax.bar(
    x + width / 2,
    framework_values,
    width,
    label="Proposed framework (+ trust fusion)",
)

ax.set_ylabel("Node-level Macro-F1 (%)")
ax.set_title("Node-Level Trust-Fusion Ablation")
ax.set_xticks(x)
ax.set_xticklabels(labels)
ax.set_ylim(0, 105)
ax.legend()

for bars in [bars_raw, bars_framework]:
    for bar in bars:
        value = bar.get_height()

        ax.text(
            bar.get_x() + bar.get_width() / 2,
            value + 1,
            f"{value:.2f}",
            ha="center",
            va="bottom",
        )

fig.tight_layout()

fig.savefig(
    "Fig3_ablation_node_level.png",
    dpi=300,
    bbox_inches="tight",
)

fig.savefig(
    "Fig3_ablation_node_level.pdf",
    bbox_inches="tight",
)

print("\nSaved:")
print("  Fig3_ablation_node_level.png")
print("  Fig3_ablation_node_level.pdf")
print("  Table_node_level_ablation.csv")
print("  Table_loadsweep_node_level_ablation.csv")
print("  Table_node_ablation_10seed_per_run.csv")
