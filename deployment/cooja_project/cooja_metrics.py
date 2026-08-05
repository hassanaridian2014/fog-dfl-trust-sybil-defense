from __future__ import annotations
import argparse
import pandas as pd

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--events", default="../cooja_raw_events.csv",
        help="CSV produced by cooja_log_to_mqtt.py",
    )
    parser.add_argument("--output", default="cooja_network_metrics.csv")
    args = parser.parse_args()

    df = pd.read_csv(args.events)
    if df.empty:
        raise ValueError("No Cooja events found")
    rows = []
    for device_id, group in df.groupby("device_id"):
        sequence = pd.to_numeric(group["sequence"], errors="coerce").dropna()
        received = int(len(sequence))
        generated = int(sequence.max() + 1) if len(sequence) else received
        rows.append({
            "device_id": device_id,
            "true_label": group["true_label"].dropna().astype(str).iloc[-1],
            "attack": group["attack"].dropna().astype(str).iloc[-1],
            "generated_packets_estimated": generated,
            "received_packets": received,
            "pdr_percent": 100.0 * received / max(generated, 1),
            "packet_loss_percent": 100.0 * max(generated - received, 0) / max(generated, 1),
            "avg_behavior_latency_ms": pd.to_numeric(group["latency_ms"], errors="coerce").mean(),
            "avg_energy_feature": pd.to_numeric(group["energy"], errors="coerce").mean(),
            "final_energest_cpu": pd.to_numeric(group["energest_cpu"], errors="coerce").max(),
            "final_energest_lpm": pd.to_numeric(group["energest_lpm"], errors="coerce").max(),
            "final_energest_tx": pd.to_numeric(group["energest_tx"], errors="coerce").max(),
            "final_energest_rx": pd.to_numeric(group["energest_rx"], errors="coerce").max(),
        })
    result = pd.DataFrame(rows)
    result.to_csv(args.output, index=False)
    print(result.to_string(index=False))
    print("Saved", args.output)

if __name__ == "__main__":
    main()
