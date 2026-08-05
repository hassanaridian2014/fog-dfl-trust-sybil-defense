import os, json, time, ssl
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

CSV_PATH = os.getenv("REPLAY_CSV", "balanced_mqtt_replay_dataset.csv")
MQTT_HOST = os.getenv("MQTT_HOST", "127.0.0.1")
MQTT_PORT = int(os.getenv("MQTT_PORT", "8883"))
MQTT_TOPIC = os.getenv("MQTT_TOPIC", "iot/behavior")
MQTT_USERNAME = os.getenv("MQTT_USERNAME", "device")
MQTT_PASSWORD = os.getenv("MQTT_PASSWORD", "device_password")
MQTT_CA = os.getenv("MQTT_CA", "certs/ca.crt")

df = pd.read_csv(CSV_PATH)
label_col = "true_label" if "true_label" in df.columns else "label"

print("Using CSV:", CSV_PATH)
print("Rows:", len(df))
print(df[label_col].value_counts())

try:
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
except Exception:
    client = mqtt.Client()

client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)

if MQTT_PORT == 8883 and Path(MQTT_CA).exists():
    client.tls_set(ca_certs=MQTT_CA, cert_reqs=ssl.CERT_REQUIRED)

client.connect(MQTT_HOST, MQTT_PORT, 60)
client.loop_start()
time.sleep(1)

for i, row in df.iterrows():
    msg = {f: float(row[f]) for f in FEATURES}
    msg["device_id"] = str(row.get("device_id", row.get("node_id", f"replay_device_{i}")))
    msg["fog_id"] = str(row.get("fog_id", i % 5))
    msg["true_label"] = str(row[label_col])
    msg["timestamp"] = time.time()

    info = client.publish(MQTT_TOPIC, json.dumps(msg), qos=1)
    info.wait_for_publish(timeout=5)

    if i % 100 == 0:
        print("Published:", i)
    time.sleep(0.01)

time.sleep(5)
client.loop_stop()
client.disconnect()
print("Replay completed.")
