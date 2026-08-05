#!/usr/bin/env bash

cd "/home/lenovo/fog-dfl-deployment" || exit 1

count_rows() {
    local file="$1"

    if [[ -f "$file" ]]; then
        local lines
        lines=$(wc -l < "$file")
        if (( lines > 0 )); then
            echo $((lines - 1))
        else
            echo 0
        fi
    else
        echo 0
    fi
}

echo "=== EVALUATION RUN ==="
echo "Raw events: $(count_rows cooja_raw_events.csv)"
echo "Framework rows: $(count_rows live_deployment_results.csv)"

python3 - <<'PY'
import csv
import json
from pathlib import Path

blocked_file = Path("blocked_devices.json")
if blocked_file.exists():
    try:
        blocked = json.loads(blocked_file.read_text())
        print("Blocked devices:", len(blocked))
    except Exception as exc:
        print("Blocked devices: READ_ERROR", exc)
else:
    print("Blocked devices: 0")

results = Path("live_deployment_results.csv")

transactions = 0
merkle_roots = 0
verified_proofs = 0
gas_records = 0

if results.exists():
    with results.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if str(row.get("tx_hash", "")).strip():
                transactions += 1

            if str(row.get("merkle_root", "")).strip():
                merkle_roots += 1

            if str(row.get("gas_used", "")).strip():
                gas_records += 1

            proof = str(row.get("merkle_proof_verified", "")).strip().lower()
            if proof in {"true", "1", "yes"}:
                verified_proofs += 1

print("Transactions:", transactions)
print("Merkle roots:", merkle_roots)
print("Verified proofs:", verified_proofs)
print("Gas records:", gas_records)
PY
