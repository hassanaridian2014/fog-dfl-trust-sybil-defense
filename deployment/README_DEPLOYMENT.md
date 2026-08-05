# Proposed Fog-DFL Framework Deployment

## Official method

**Proposed Fog-DFL Framework with Subjective Logic and Multi-Evidence Trust Fusion**

The supervised detector uses three labels: `honest`, `low_risk_sybil`, and
`high_risk_sybil`. `suspicious` and `malicious` are trust-layer states, not
supervised ML labels.

The deployment logs these stages separately:

1. Proposed Fog-DFL Detection-Only Stage
2. Behavioural Evidence Estimator Only
3. Proposed Fog-DFL Framework with Subjective Logic and Multi-Evidence Trust Fusion

## Deployment pipeline

Cooja or Python traffic source
→ secure Mosquitto MQTT (`iot/behavior`)
→ seven-event fog window
→ 16-feature extraction
→ fog-local DFL and neighbour consensus
→ behavioural evidence estimation
→ Subjective Logic and multi-evidence trust fusion
→ local restrict/quarantine/revoke
→ Merkle batch and proof verification
→ optional Web3/Hardhat contract
→ `live_deployment_results.csv`

## Prerequisites

- Linux/Ubuntu or WSL2
- Docker and Docker Compose
- Python 3.10+
- OpenSSL
- Mosquitto client utilities (`mosquitto_passwd`)
- Contiki-NG and Java 17 for Cooja

## Preflight

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python verify_deployment.py
python run_self_test.py
```

## Start secure MQTT + Hardhat + fog runtime

Without blockchain transactions:

```bash
ENABLE_WEB3=0 bash start_deployment.sh
```

With blockchain receipts, gas and latency:

```bash
ENABLE_WEB3=1 bash start_deployment.sh
```

## Traffic source A: feature-level smoke source

```bash
source .venv/bin/activate
python mqtt_device_simulator.py
```

## Traffic source B: Cooja raw-event deployment

Follow `cooja_project/README_COOJA.md`, then:

```bash
source .venv/bin/activate
python cooja_log_to_mqtt.py /absolute/path/COOJA.testlog
```

## Collect real deployment evidence

No deployment-result graph or final deployment table is generated before the
machine deployment. After the run, collect these raw outputs and provide them
for final analysis:

- `live_deployment_results.csv`
- `blockchain_receipts.csv` when Web3 is enabled
- `merkle_batches.csv`
- `cooja_raw_events.csv`
- `cooja_network_metrics.csv`
- `blocked_devices.json`

Do not compare the deployment with the base paper until the real deployment
outputs have been collected and validated.

## Scope limitation

This is a reproducible local Cooja/MQTT/Hardhat deployment demonstration. It is
not a production field installation until the enforcement output is connected
to a physical gateway firewall or production MQTT dynamic-security controller.
