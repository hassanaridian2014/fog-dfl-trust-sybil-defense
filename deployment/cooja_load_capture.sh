#!/usr/bin/env bash
set -euo pipefail

ROOT="$HOME/fog-dfl-deployment"
cd "$ROOT"

ACTION="${1:-}"
LEVEL="${2:-}"

case "$LEVEL" in
  low|medium|high) ;;
  *)
    echo "Usage:"
    echo "  ./cooja_load_capture.sh start low"
    echo "  ./cooja_load_capture.sh save low"
    exit 1
    ;;
esac

if [ "$ACTION" = "start" ]; then

  echo "Preparing $LEVEL Cooja load run..."

  docker exec -w /app fogdfl-runtime \
    sh -c "rm -f live_deployment_results.csv cooja_network_metrics.csv"

  docker restart fogdfl-runtime >/dev/null

  sleep 8

  echo ""
  echo "Runtime cleared."
  echo "Now:"
  echo "1. Configure the $LEVEL interval in Cooja."
  echo "2. Start Cooja."
  echo "3. Start the same Cooja-to-MQTT bridge used previously."
  echo "4. Run the simulation for the fixed duration."

elif [ "$ACTION" = "save" ]; then

  echo "Waiting for final runtime rows..."
  sleep 20

  docker exec -w /app fogdfl-runtime \
    sh -c "test -s live_deployment_results.csv"

  docker cp \
    fogdfl-runtime:/app/live_deployment_results.csv \
    "$ROOT/live_deployment_results_${LEVEL}.csv"

  # Save Cooja network metrics when available.
  if docker exec -w /app fogdfl-runtime \
       sh -c "test -s cooja_network_metrics.csv" 2>/dev/null; then

    docker cp \
      fogdfl-runtime:/app/cooja_network_metrics.csv \
      "$ROOT/cooja_network_metrics_${LEVEL}.csv"

  elif [ -s "$ROOT/cooja_network_metrics.csv" ]; then

    cp "$ROOT/cooja_network_metrics.csv" \
       "$ROOT/cooja_network_metrics_${LEVEL}.csv"
  fi

  # Add the load-level column and derive throughput
  # when a usable timestamp column exists.
  python3 - "$ROOT/live_deployment_results_${LEVEL}.csv" "$LEVEL" <<'PY'
import sys
from pathlib import Path

import numpy as np
import pandas as pd

csv_path = Path(sys.argv[1])
load_level = sys.argv[2]

df = pd.read_csv(csv_path)

if df.empty:
    raise RuntimeError(f"No rows found in {csv_path}")

df["load_level"] = load_level

if "throughput_msg_s" not in df.columns:
    timestamp_candidates = [
        "timestamp",
        "received_at",
        "event_timestamp",
        "created_at",
        "time",
    ]

    timestamp_column = next(
        (column for column in timestamp_candidates if column in df.columns),
        None,
    )

    if timestamp_column:
        numeric_time = pd.to_numeric(
            df[timestamp_column],
            errors="coerce",
        )

        if numeric_time.notna().sum() >= 2:
            values = numeric_time.dropna().astype(float)

            median_value = float(values.median())

            # Convert epoch nanoseconds, microseconds or milliseconds.
            if median_value > 1e17:
                values = values / 1e9
            elif median_value > 1e14:
                values = values / 1e6
            elif median_value > 1e11:
                values = values / 1e3

            duration = float(values.max() - values.min())

        else:
            datetime_time = pd.to_datetime(
                df[timestamp_column],
                errors="coerce",
                utc=True,
            ).dropna()

            duration = (
                float(
                    (
                        datetime_time.max()
                        - datetime_time.min()
                    ).total_seconds()
                )
                if len(datetime_time) >= 2
                else 0.0
            )

        if duration > 0:
            df["throughput_msg_s"] = len(df) / duration

df.to_csv(csv_path, index=False)

print(
    f"Saved {csv_path.name}: "
    f"{len(df)} rows, "
    f"{df['device_id'].nunique() if 'device_id' in df.columns else 'unknown'} devices"
)
PY

  echo "Saved $LEVEL result successfully."

else
  echo "First argument must be start or save."
  exit 1
fi
