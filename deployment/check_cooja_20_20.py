from pathlib import Path

import pandas as pd

EXPECTED = {
    f"cooja_node_{number}"
    for number in range(2, 22)
}

raw_path = Path("cooja_raw_events.csv")
result_path = Path("live_deployment_results.csv")

if not raw_path.exists():
    print("Waiting for cooja_raw_events.csv")
    raise SystemExit

raw = pd.read_csv(raw_path)
raw_nodes = set(
    raw["device_id"].astype(str).unique()
)

if result_path.exists() and result_path.stat().st_size:
    results = pd.read_csv(result_path)
    result_nodes = set(
        results["device_id"].astype(str).unique()
    )
else:
    result_nodes = set()

print(
    f"Raw coverage: "
    f"{len(EXPECTED & raw_nodes)}/20"
)

print(
    f"Inference coverage: "
    f"{len(EXPECTED & result_nodes)}/20"
)

print(
    "Missing raw:",
    sorted(EXPECTED - raw_nodes),
)

print(
    "Missing inference:",
    sorted(EXPECTED - result_nodes),
)

if (
    EXPECTED.issubset(raw_nodes)
    and EXPECTED.issubset(result_nodes)
):
    print("PASS: FULL 20/20 CLASSIFICATION COVERAGE")
else:
    print("RUNNING: coverage not complete yet")
