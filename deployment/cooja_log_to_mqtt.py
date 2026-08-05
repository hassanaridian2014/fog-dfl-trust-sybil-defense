from __future__ import annotations
import argparse
import csv
import json
import re
import time
from pathlib import Path

import paho.mqtt.client as mqtt

from runtime_common import load_json, stable_fog_id

JSON_PATTERN = re.compile(r"(\{.*\})")
FIELDS = [
    "bridge_timestamp", "device_id", "fog_id", "true_label", "attack",
    "sequence", "protocol", "payload_size", "latency_ms", "energy",
    "peer_overlap_ratio", "enr_similarity", "message_burstiness",
    "energest_cpu", "energest_lpm", "energest_tx", "energest_rx",
]

def follow(path: Path):
    with path.open("r", encoding="utf-8", errors="replace") as handle:
        handle.seek(0, 2)
        while True:
            line = handle.readline()
            if line:
                yield line
            else:
                time.sleep(0.05)

def append_event(path: Path, event: dict):
    exists = path.exists()
    with path.open("a", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, extrasaction="ignore")
        if not exists:
            writer.writeheader()
        writer.writerow({name: event.get(name, "") for name in FIELDS})

def main():
    parser = argparse.ArgumentParser(
        description="Tail the Cooja border-router Test Log and publish raw UDP events to secure MQTT."
    )
    parser.add_argument("logfile", help="Path to COOJA.testlog")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8883)
    parser.add_argument("--topic", default="iot/behavior")
    parser.add_argument("--username", default="device")
    parser.add_argument("--password", default="device_password")
    parser.add_argument("--cafile", default="certs/ca.crt")
    parser.add_argument("--csv", default="cooja_raw_events.csv")
    args = parser.parse_args()

    fog_ids = load_json("feature_config.json").get(
        "fog_ids", [f"fog_{i:02d}" for i in range(5)]
    )
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="cooja-log-bridge")
    client.username_pw_set(args.username, args.password)
    client.tls_set(ca_certs=args.cafile)
    client.connect(args.host, args.port, 60)
    client.loop_start()
    csv_path = Path(args.csv)
    try:
        for line in follow(Path(args.logfile)):
            match = JSON_PATTERN.search(line)
            if not match:
                continue
            try:
                event = json.loads(match.group(1))
                device_id = str(event["device_id"])
                event["fog_id"] = stable_fog_id(device_id, fog_ids)
                event["bridge_timestamp"] = time.time()
                append_event(csv_path, event)
                client.publish(args.topic, json.dumps(event), qos=1)
                print("cooja-udp->mqtt", device_id, event["fog_id"], flush=True)
            except Exception as exc:
                print("bridge parse error:", exc, line.strip(), flush=True)
    finally:
        client.loop_stop()
        client.disconnect()

if __name__ == "__main__":
    main()
