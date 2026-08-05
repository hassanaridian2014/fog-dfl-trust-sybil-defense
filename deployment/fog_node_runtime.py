from __future__ import annotations
import csv
import hashlib
import json
import os
import time
from collections import deque
from pathlib import Path

import paho.mqtt.client as mqtt
import psutil

from blockchain_client import BlockchainClient
from feature_window import WindowFeatureExtractor
from merkle import proof as merkle_proof, root_hex, verify as verify_merkle
from runtime_common import ProposedFrameworkPredictor, load_json, save_json_atomic
from trust_engine import MultiEvidenceTrustEngine

ROOT = Path(__file__).resolve().parent
INPUT_TOPIC = os.getenv("MQTT_INPUT_TOPIC", "iot/behavior")
OUTPUT_TOPIC = os.getenv("MQTT_OUTPUT_TOPIC", "fog/trust_decisions")
HOST = os.getenv("MQTT_HOST", "127.0.0.1")
PORT = int(os.getenv("MQTT_PORT", "8883"))
CSV_PATH = ROOT / os.getenv("LIVE_RESULTS_CSV", "live_deployment_results.csv")
BLOCKLIST_PATH = ROOT / "blocked_devices.json"
BATCH_SIZE = int(os.getenv("MERKLE_BATCH_SIZE", "32"))
RESET_BLOCKLIST = os.getenv("RESET_BLOCKLIST", "1") == "1"
ENFORCE_LOCAL_BLOCKLIST = os.getenv("ENFORCE_LOCAL_BLOCKLIST", "1") == "1"

STATE_CODES = {
    "trusted": 1, "suspicious": 2, "low_risk_sybil": 3,
    "high_risk_sybil": 4, "malicious": 5,
}
CSV_FIELDS = [
    "timestamp", "device_id", "fog_id", "true_label",
    "raw_dfl_prediction", "raw_dfl_confidence",
    "rf_prediction", "rf_confidence",
    "framework_prediction", "framework_confidence",
    "belief", "disbelief", "uncertainty", "trust_score",
    "trust_state", "decision", "enforced",
    "feature_latency_ms", "inference_latency_ms", "trust_latency_ms",
    "merkle_latency_ms", "blockchain_latency_ms", "end_to_end_latency_ms",
    "throughput_msg_s", "cpu_percent", "memory_mb",
    "merkle_root", "merkle_proof_verified", "gas_used", "tx_hash",
    "dfl_weight", "rf_weight", "sybil_boost",
]

def append_csv(row: dict) -> None:
    exists = CSV_PATH.exists()
    with CSV_PATH.open("a", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS, extrasaction="ignore")
        if not exists:
            writer.writeheader()
        writer.writerow({name: row.get(name, "") for name in CSV_FIELDS})

def load_blocklist() -> set[str]:
    if RESET_BLOCKLIST or not BLOCKLIST_PATH.exists():
        save_json_atomic(BLOCKLIST_PATH, [])
        return set()
    with BLOCKLIST_PATH.open("r", encoding="utf-8") as handle:
        return set(json.load(handle))

predictor = ProposedFrameworkPredictor()
extractor = WindowFeatureExtractor(
    window_events=int(load_json("feature_config.json").get("window_events", 7))
)

MODEL_FEATURES = (
    load_json("feature_config.json").get("feature_names")
    or load_json("feature_config.json").get("features")
    or load_json("feature_config.json").get("selected_features")
    or [
        "sent_total", "received_total", "protocol_diversity",
        "message_burstiness", "mqtt_ratio", "discovery_ratio",
        "protocol_entropy", "unique_peers", "dominant_protocol_ratio",
        "avg_latency", "latency_spike_ratio", "avg_msg_size",
        "avg_energy", "energy_variance", "avg_enr_similarity",
        "peer_overlap_ratio",
    ]
)

trust_engine = MultiEvidenceTrustEngine()
blockchain = BlockchainClient()
blocked = load_blocklist()
pending_records = []
processed = 0
started_runtime = time.perf_counter()
model_hash = hashlib.sha256((ROOT / "model_dfl.pt").read_bytes()).hexdigest()
process = psutil.Process(os.getpid())

def _mqtt_reason_failed(reason_code) -> bool:
    """Support both Paho MQTT v1 integer codes and v2 ReasonCode objects."""
    failure_flag = getattr(reason_code, "is_failure", None)

    if failure_flag is not None:
        return bool(failure_flag)

    value = getattr(reason_code, "value", reason_code)

    try:
        return int(value) != 0
    except (TypeError, ValueError):
        return str(reason_code).strip().lower() not in {"0", "success"}


def on_connect(client, userdata, flags, reason_code, properties=None):
    if _mqtt_reason_failed(reason_code):
        raise ConnectionError(f"MQTT connection failed: {reason_code}")

    client.subscribe(INPUT_TOPIC, qos=1)

    print(
        f"Connected to {HOST}:{PORT}; subscribed to {INPUT_TOPIC}",
        flush=True,
    )

def on_message(client, userdata, message):
    global processed, pending_records
    received = time.perf_counter()
    try:
        event = json.loads(message.payload.decode("utf-8"))
        device_id = str(event.get("device_id", ""))
        if not device_id:
            raise ValueError("message has no device_id")
        if ENFORCE_LOCAL_BLOCKLIST and device_id in blocked:
            print(f"blocked device ignored: {device_id}", flush=True)
            return

        feature_start = time.perf_counter()
        # FEATURE_WINDOW_REPLAY_PATCH
        # If MQTT message already contains final model features, use them directly.
        if all(k in event for k in MODEL_FEATURES):
            features = {k: float(event.get(k, 0.0)) for k in MODEL_FEATURES}
            features["true_label"] = event.get("true_label", event.get("label", event.get("actual_label", "")))
        else:
            features = extractor.add(event)
        feature_ms = (time.perf_counter() - feature_start) * 1000.0
        if features is None:
            return

        inference_start = time.perf_counter()
        prediction = predictor.predict(features)
        inference_ms = (time.perf_counter() - inference_start) * 1000.0

        trust_start = time.perf_counter()
        trust = trust_engine.evaluate(prediction, features)
        trust_ms = (time.perf_counter() - trust_start) * 1000.0

        record = {
            "timestamp": time.time(),
            "device_id": device_id,
            "fog_id": prediction["fog_id"],
            "true_label": features.get("true_label", event.get("true_label", "")),
            **{key: prediction[key] for key in [
                "raw_dfl_prediction", "raw_dfl_confidence",
                "rf_prediction", "rf_confidence",
                "framework_prediction", "framework_confidence",
                "dfl_weight", "rf_weight", "sybil_boost",
            ]},
            "belief": trust.belief,
            "disbelief": trust.disbelief,
            "uncertainty": trust.uncertainty,
            "trust_score": trust.trust_score,
            "trust_state": trust.trust_state,
            "decision": trust.decision,
            "enforced": trust.decision in {"quarantine", "revoke"},
            "feature_latency_ms": feature_ms,
            "inference_latency_ms": inference_ms,
            "trust_latency_ms": trust_ms,
            "merkle_latency_ms": 0.0,
            "blockchain_latency_ms": 0.0,
            "merkle_root": "",
            "merkle_proof_verified": "",
            "gas_used": "",
            "tx_hash": "",
        }

        if ENFORCE_LOCAL_BLOCKLIST and record["enforced"]:
            blocked.add(device_id)
            save_json_atomic(BLOCKLIST_PATH, sorted(blocked))

        pending_records.append({
            "device_id": device_id,
            "fog_id": record["fog_id"],
            "trust_state": record["trust_state"],
            "trust_score": round(record["trust_score"], 8),
            "timestamp": record["timestamp"],
        })
        if len(pending_records) >= BATCH_SIZE:
            merkle_start = time.perf_counter()
            root = root_hex(pending_records)
            path = merkle_proof(pending_records, 0)
            verified = verify_merkle(pending_records[0], path, root)
            record["merkle_latency_ms"] = (time.perf_counter() - merkle_start) * 1000.0
            record["merkle_root"] = root
            record["merkle_proof_verified"] = bool(verified)
            chain_result = blockchain.anchor_batch(root, model_hash, len(pending_records))
            if chain_result:
                record.update(chain_result)
            pending_records = []

        if blockchain.enabled and record["enforced"] and record["merkle_root"]:
            chain_result = blockchain.update_trust(
                device_id=device_id,
                fog_id=record["fog_id"],
                trust_score=record["trust_score"],
                trust_state_code=STATE_CODES[record["trust_state"]],
                merkle_root=record["merkle_root"],
                model_hash=model_hash,
            )
            if chain_result:
                record["blockchain_latency_ms"] += chain_result["blockchain_latency_ms"]
                record["gas_used"] = (
                    int(record.get("gas_used") or 0) + int(chain_result["gas_used"])
                )
                record["tx_hash"] = chain_result["tx_hash"]

        processed += 1
        elapsed = max(time.perf_counter() - started_runtime, 1e-9)
        record["throughput_msg_s"] = processed / elapsed
        record["cpu_percent"] = process.cpu_percent(interval=None)
        record["memory_mb"] = process.memory_info().rss / (1024 ** 2)
        record["end_to_end_latency_ms"] = (time.perf_counter() - received) * 1000.0
        append_csv(record)
        client.publish(OUTPUT_TOPIC, json.dumps(record, default=str), qos=1)

        print(
            f"{device_id} | fog={record['fog_id']} | raw={record['raw_dfl_prediction']} "
            f"| rf={record['rf_prediction']} | framework={record['framework_prediction']} "
            f"| trust={record['trust_state']} | decision={record['decision']} "
            f"| enforced={record['enforced']}",
            flush=True,
        )
    except Exception as exc:
        print(f"runtime error: {type(exc).__name__}: {exc}", flush=True)

def build_client() -> mqtt.Client:
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="fog-runtime")
    username = os.getenv("MQTT_USERNAME", "fog")
    password = os.getenv("MQTT_PASSWORD", "fog_password")
    client.username_pw_set(username, password)
    ca = os.getenv("MQTT_CA", str(ROOT / "certs" / "ca.crt"))
    client.tls_set(ca_certs=ca)
    client.on_connect = on_connect
    client.on_message = on_message
    return client

if __name__ == "__main__":
    mqtt_client = build_client()
    mqtt_client.connect(HOST, PORT, keepalive=60)
    mqtt_client.loop_forever()
