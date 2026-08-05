from __future__ import annotations
import argparse
import json
import random
import time
from pathlib import Path

import paho.mqtt.client as mqtt

from runtime_common import load_json, stable_fog_id

ROOT = Path(__file__).resolve().parent

def make_feature_record(device_id: str, true_label: str, fog_id: str) -> dict:
    rng = random.Random(hash((device_id, int(time.time() // 2))))
    honest = true_label == "honest"
    high = true_label == "high_risk_sybil"
    return {
        "timestamp": time.time(),
        "device_id": device_id,
        "fog_id": fog_id,
        "true_label": true_label,
        "attack": "none" if honest else ("flooder" if high else "evasive"),
        "sent_total": rng.uniform(2, 5) if honest else rng.uniform(5, 7),
        "received_total": rng.uniform(2, 5) if honest else rng.uniform(0, 2),
        "protocol_diversity": rng.uniform(2, 4) if honest else rng.uniform(1, 2),
        "message_burstiness": rng.uniform(0.1, 0.4) if honest else rng.uniform(0.55, 0.95),
        "mqtt_ratio": rng.uniform(0.35, 0.75),
        "discovery_ratio": rng.uniform(0.05, 0.25) if honest else rng.uniform(0.25, 0.70),
        "protocol_entropy": rng.uniform(0.6, 1.3) if honest else rng.uniform(0.1, 0.7),
        "unique_peers": rng.uniform(3, 7) if honest else rng.uniform(1, 3),
        "dominant_protocol_ratio": rng.uniform(0.35, 0.65) if honest else rng.uniform(0.65, 0.98),
        "avg_latency": rng.uniform(15, 55) if honest else rng.uniform(55, 160),
        "latency_spike_ratio": rng.uniform(0.0, 0.15) if honest else rng.uniform(0.25, 0.75),
        "avg_msg_size": rng.uniform(80, 350),
        "avg_energy": rng.uniform(20, 55) if honest else rng.uniform(45, 95),
        "energy_variance": rng.uniform(1, 8) if honest else rng.uniform(8, 35),
        "avg_enr_similarity": rng.uniform(0.65, 0.98) if honest else rng.uniform(0.05, 0.55),
        "peer_overlap_ratio": rng.uniform(0.55, 0.95) if honest else rng.uniform(0.05, 0.50),
    }

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8883)
    parser.add_argument("--topic", default="iot/behavior")
    parser.add_argument("--username", default="device")
    parser.add_argument("--password", default="device_password")
    parser.add_argument("--cafile", default=str(ROOT / "certs" / "ca.crt"))
    parser.add_argument("--devices", type=int, default=30)
    parser.add_argument("--interval", type=float, default=0.1)
    args = parser.parse_args()

    fog_ids = load_json("feature_config.json").get(
        "fog_ids", [f"fog_{i:02d}" for i in range(5)]
    )
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="device-simulator")
    client.username_pw_set(args.username, args.password)
    client.tls_set(ca_certs=args.cafile)
    client.connect(args.host, args.port, 60)
    client.loop_start()
    try:
        while True:
            for index in range(args.devices):
                if index % 10 < 5:
                    label = "honest"
                elif index % 10 < 8:
                    label = "low_risk_sybil"
                else:
                    label = "high_risk_sybil"
                device_id = f"{label}_device_{index:03d}"
                fog_id = stable_fog_id(device_id, fog_ids)
                record = make_feature_record(device_id, label, fog_id)
                client.publish(args.topic, json.dumps(record), qos=1)
                print("published", device_id, fog_id, label, flush=True)
                time.sleep(args.interval)
    finally:
        client.loop_stop()
        client.disconnect()

if __name__ == "__main__":
    main()
