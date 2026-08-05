from pathlib import Path
import pandas as pd

path = Path("cooja_raw_events.csv")

if not path.exists() or path.stat().st_size == 0:
    print("Waiting for cooja_raw_events.csv...")
    raise SystemExit

df = pd.read_csv(path)

expected = [
    f"cooja_node_{i}"
    for i in range(2, 22)
]

counts = (
    df.groupby("device_id")
    .size()
    .reindex(expected, fill_value=0)
)

print("RAW EVENTS PER NODE")
print(counts.to_string())

below_100 = counts[counts < 100]

print("\nNodes below 100 events:")

if below_100.empty:
    print("NONE — all nodes reached 100+ events")
else:
    print(below_100.to_string())
