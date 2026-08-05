import os, json, time, glob, ssl
from pathlib import Path
import pandas as pd
import paho.mqtt.client as mqtt

FEATURES = [
    "sent_total", "received_total", "protocol_diversity",
    "message_burstiness", "mqtt_ratio", "discovery_ratio",
    "protocol_entropy", "unique_peers", "dominant_protocol_ratio",
    "avg_latency", "latency_spike_ratio", "avg_msg_size",
    "avg_energy", "energy_variance", "avg_enr_similarity",
    "peer_overlap_ratio",
]

MQTT_HOST = os.getenv("MQTT_HOST", "127.0.0.1")
MQTT_PORT = int(os.getenv("MQTT_PORT", "8883"))
MQTT_TOPIC = os.getenv("MQTT_TOPIC", "iot/behavior")
MQTT_USERNAME = os.getenv("MQTT_USERNAME", "device")
MQTT_PASSWORD = os.getenv("MQTT_PASSWORD", "device_password")
MQTT_CA = os.getenv("MQTT_CA", "certs/ca.crt")
CSV_PATH = os.getenv("REPLAY_CSV", "")

def find_replay_csv():
    patterns = [
        "*.csv", "evidence/**/*.csv", "artifacts/**/*.csv", "deployment_artifacts/**/*.csv",
        "../**/*.csv"
    ]
    candidates = []
    for pat in patterns:
        candidates.extend(glob.glob(pat, recursive=True))

    good = []
    for c in sorted(set(candidates)):
        try:
            df0 = pd.read_csv(c, nrows=5)
            cols = set(df0.columns)
            has_features = all(f in cols for f in FEATURES)
            has_label = any(x in cols for x in ["true_label", "label", "actual_label", "class"])
            if has_features and has_label:
                good.append(c)
        except Exception:
            pass

    if not good:
        raise SystemExit(
            "No suitable feature CSV found. Run this to locate CSVs:\n"
            "find . -name '*.csv' -maxdepth 4\n\n"
            "Then run:\n"
            "REPLAY_CSV=/path/to/file.csv python mqtt_feature_replay.py"
        )
    return good[0]

if not CSV_PATH:
    CSV_PATH = find_replay_csv()

df = pd.read_csv(CSV_PATH)

label_col = None
for c in ["true_label", "label", "actual_label", "class"]:
    if c in df.columns:
        label_col = c
        break

if label_col is None:
    raise SystemExit("No label column found.")

df = df.dropna(subset=FEATURES + [label_col]).copy()

print("Using CSV:", CSV_PATH)
print("Rows:", len(df))
print("Label column:", label_col)
print("Label counts:")
print(df[label_col].value_counts())

try:
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
except Exception:
    client = mqtt.Client()

if MQTT_USERNAME:
    client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)

if MQTT_PORT == 8883 and Path(MQTT_CA).exists():
    client.tls_set(ca_certs=MQTT_CA, cert_reqs=ssl.CERT_REQUIRED)
    client.tls_insecure_set(False)

client.connect(MQTT_HOST, MQTT_PORT, 60)
client.loop_start()

for i, row in df.iterrows():
    msg = {f: float(row[f]) for f in FEATURES}
    msg["device_id"] = str(row.get("device_id", row.get("node_id", f"replay_device_{i}")))
    msg["fog_id"] = str(row.get("fog_id", i % 5))
    msg["true_label"] = str(row[label_col])
    msg["timestamp"] = time.time()

    client.publish(MQTT_TOPIC, json.dumps(msg), qos=1)

    if i % 500 == 0:
        print("Published:", i)
    time.sleep(0.002)

time.sleep(2)
client.loop_stop()
client.disconnect()
print("Replay completed.")
