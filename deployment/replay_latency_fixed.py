from __future__ import annotations

import csv
import sys
from pathlib import Path

import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)

from feature_window import WindowFeatureExtractor
from runtime_common import ProposedFrameworkPredictor


NUMERIC_FIELDS = {
    "bridge_timestamp",
    "sequence",
    "payload_size",
    "latency_ms",
    "energy",
    "peer_overlap_ratio",
    "enr_similarity",
    "message_burstiness",
    "energest_cpu",
    "energest_lpm",
    "energest_tx",
    "energest_rx",
}


def convert_event(row: dict) -> dict:
    event = dict(row)

    for field in NUMERIC_FIELDS:
        value = event.get(field)
        if value not in (None, ""):
            try:
                event[field] = float(value)
            except (TypeError, ValueError):
                pass

    return event


def metric_row(
    method: str,
    y_true: list[str],
    y_pred: list[str],
) -> dict:
    return {
        "Method": method,
        "Records": len(y_true),
        "Accuracy_pct": accuracy_score(y_true, y_pred) * 100.0,
        "Macro_Precision_pct": precision_score(
            y_true,
            y_pred,
            average="macro",
            zero_division=0,
        ) * 100.0,
        "Macro_Recall_pct": recall_score(
            y_true,
            y_pred,
            average="macro",
            zero_division=0,
        ) * 100.0,
        "Macro_F1_pct": f1_score(
            y_true,
            y_pred,
            average="macro",
            zero_division=0,
        ) * 100.0,
        "Weighted_F1_pct": f1_score(
            y_true,
            y_pred,
            average="weighted",
            zero_division=0,
        ) * 100.0,
        "Unique_predictions": len(set(y_pred)),
        "Prediction_classes": ", ".join(sorted(set(y_pred))),
    }


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit(
            "Usage: python replay_latency_fixed.py "
            "<cooja_raw_events.csv> <output_directory>"
        )

    source = Path(sys.argv[1]).resolve()
    output_dir = Path(sys.argv[2]).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    if not source.exists():
        raise FileNotFoundError(source)

    extractor = WindowFeatureExtractor(window_events=7)
    predictor = ProposedFrameworkPredictor()

    rows: list[dict] = []

    with source.open(
        "r",
        encoding="utf-8",
        errors="replace",
        newline="",
    ) as handle:
        for raw_event in csv.DictReader(handle):
            event = convert_event(raw_event)
            features = extractor.add(event)

            if features is None:
                continue

            true_label = str(
                features.get(
                    "true_label",
                    event.get("true_label", ""),
                )
            )

            if true_label not in predictor.classes:
                continue

            prediction = predictor.predict(features)

            rows.append(
                {
                    "device_id": prediction["device_id"],
                    "fog_id": prediction["fog_id"],
                    "true_label": true_label,
                    "avg_latency": features["avg_latency"],
                    "message_burstiness": features["message_burstiness"],
                    "protocol_diversity": features["protocol_diversity"],
                    "protocol_entropy": features["protocol_entropy"],
                    "unique_peers": features["unique_peers"],
                    "raw_dfl_prediction":
                        prediction["raw_dfl_prediction"],
                    "rf_prediction":
                        prediction["rf_prediction"],
                    "framework_prediction":
                        prediction["framework_prediction"],
                    "raw_dfl_confidence":
                        prediction["raw_dfl_confidence"],
                    "rf_confidence":
                        prediction["rf_confidence"],
                    "framework_confidence":
                        prediction["framework_confidence"],
                }
            )

    if not rows:
        raise RuntimeError("No valid feature windows were generated.")

    predictions = pd.DataFrame(rows)
    predictions_path = (
        output_dir / "REPLAY_latency_unit_fixed_predictions.csv"
    )
    predictions.to_csv(predictions_path, index=False)

    y_true = predictions["true_label"].astype(str).tolist()

    methods = {
        "Raw DFL Detection":
            predictions["raw_dfl_prediction"].astype(str).tolist(),
        "Behavioral RF Evidence":
            predictions["rf_prediction"].astype(str).tolist(),
        "Full Proposed Framework":
            predictions["framework_prediction"].astype(str).tolist(),
    }

    metrics = pd.DataFrame(
        [
            metric_row(method, y_true, values)
            for method, values in methods.items()
        ]
    )

    metrics_path = (
        output_dir / "REPLAY_latency_unit_fixed_metrics.csv"
    )
    metrics.to_csv(metrics_path, index=False)

    labels = list(predictor.classes)

    for method, values in methods.items():
        safe_name = (
            method.lower()
            .replace(" ", "_")
            .replace("-", "_")
        )

        matrix = confusion_matrix(
            y_true,
            values,
            labels=labels,
        )

        pd.DataFrame(
            matrix,
            index=[f"true_{label}" for label in labels],
            columns=[f"pred_{label}" for label in labels],
        ).to_csv(
            output_dir /
            f"REPLAY_latency_fixed_{safe_name}_confusion_matrix.csv"
        )

    print("\n=== LATENCY-UNIT-FIXED REPLAY ===")
    print(metrics.to_string(index=False))

    print("\nTrue-label distribution:")
    print(
        predictions["true_label"]
        .value_counts()
        .to_string()
    )

    print("\nCorrected avg_latency distribution:")
    print(
        predictions["avg_latency"]
        .describe()
        .to_string()
    )

    print("\nFiles created:")
    print(predictions_path)
    print(metrics_path)


if __name__ == "__main__":
    main()
