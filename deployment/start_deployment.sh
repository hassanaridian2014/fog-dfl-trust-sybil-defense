#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

if [[ ! -f certs/ca.crt || ! -f passwords ]]; then
  if ! command -v mosquitto_passwd >/dev/null 2>&1; then
    echo "Install mosquitto-clients/mosquitto before creating credentials." >&2
    exit 1
  fi
  bash create_mqtt_credentials.sh
fi

rm -f blocked_devices.json live_deployment_results.csv
printf '[]\n' > blocked_devices.json

docker compose up -d mqtt hardhat
echo "Waiting for Hardhat..."
sleep 10
docker compose run --rm hardhat-deploy

if [[ "${ENABLE_WEB3:-0}" == "1" ]]; then
  test -f contract_address.txt
  test -f TrustContractABI.json
fi

docker compose up -d --build fog-runtime
echo "Deployment services started."
echo "Run one traffic source:"
echo "  python mqtt_device_simulator.py"
echo "  python cooja_log_to_mqtt.py /path/to/COOJA.testlog"
