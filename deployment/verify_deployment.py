from __future__ import annotations
import json
import py_compile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
required = [
    "dfl_client_states.pt", "scaler.pkl", "label_encoder.pkl",
    "trust_fusion_rf.pkl", "feature_config.json", "trust_fusion_config.json",
    "runtime_common.py", "feature_window.py", "trust_engine.py", "merkle.py",
    "blockchain_client.py", "fog_node_runtime.py", "mqtt_device_simulator.py",
    "cooja_log_to_mqtt.py", "docker-compose.yml",
    "mosquitto.conf", "create_mqtt_credentials.sh", "start_deployment.sh",
    "hardhat/contracts/TrustContract.sol", "hardhat/scripts/deploy.js",
    "cooja_project/sybil-node.c", "cooja_project/Makefile",
]
missing = [name for name in required if not (ROOT / name).exists()]
if missing:
    raise FileNotFoundError(f"Missing deployment files: {missing}")

for path in ROOT.rglob("*.py"):
    py_compile.compile(str(path), doraise=True)

compose_text = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
for token in [
    '8883:8883', 'MQTT_PORT: "8883"', 'MQTT_INPUT_TOPIC: iot/behavior',
    'MQTT_USERNAME: fog', 'MQTT_PASSWORD: fog_password',
]:
    assert token in compose_text, f"docker-compose missing {token}"

feature = json.loads((ROOT / "feature_config.json").read_text(encoding="utf-8"))
fusion = json.loads((ROOT / "trust_fusion_config.json").read_text(encoding="utf-8"))
assert len(feature["features"]) == 16
assert abs(float(fusion["dfl_weight"]) + float(fusion["rf_weight"]) - 1.0) < 1e-9

contract = (ROOT / "hardhat/contracts/TrustContract.sol").read_text(encoding="utf-8")
for token in ["setFogAuthorization", "bindDevice", "updateTrust", "anchorBatch"]:
    assert token in contract

runtime = (ROOT / "fog_node_runtime.py").read_text(encoding="utf-8")
for token in [
    "raw_dfl_prediction", "rf_prediction", "framework_prediction",
    "true_label", "live_deployment_results.csv", "anchor_batch",
]:
    assert token in runtime, f"runtime missing {token}"

print("DEPLOYMENT STATIC VERIFICATION: PASS")
print("Files checked:", len(required))
