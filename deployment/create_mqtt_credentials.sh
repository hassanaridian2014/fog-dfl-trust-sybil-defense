#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p certs mosquitto-data mosquitto-log
rm -f certs/ca.key certs/ca.crt certs/server.key certs/server.csr certs/server.crt
openssl genrsa -out certs/ca.key 2048
openssl req -x509 -new -nodes -key certs/ca.key -sha256 -days 3650 \
  -subj "/CN=FogDFL Local CA" -out certs/ca.crt
openssl genrsa -out certs/server.key 2048
openssl req -new -key certs/server.key -subj "/CN=mosquitto" -out certs/server.csr
cat > certs/server.ext <<'EOF'
subjectAltName=DNS:localhost,DNS:mosquitto,IP:127.0.0.1
extendedKeyUsage=serverAuth
EOF
openssl x509 -req -in certs/server.csr -CA certs/ca.crt -CAkey certs/ca.key \
  -CAcreateserial -out certs/server.crt -days 825 -sha256 -extfile certs/server.ext

rm -f passwords
if command -v mosquitto_passwd >/dev/null 2>&1; then
  mosquitto_passwd -b -c passwords device device_password
  mosquitto_passwd -b passwords fog fog_password
  mosquitto_passwd -b passwords observer observer_password
elif command -v docker >/dev/null 2>&1; then
  touch passwords
  docker run --rm -v "$PWD:/work" eclipse-mosquitto:2 \
    sh -lc "mosquitto_passwd -b -c /work/passwords device device_password && \
            mosquitto_passwd -b /work/passwords fog fog_password && \
            mosquitto_passwd -b /work/passwords observer observer_password"
else
  echo "Need mosquitto_passwd or Docker to create MQTT credentials." >&2
  exit 1
fi

chmod 600 certs/ca.key passwords
chmod 644 certs/ca.crt certs/server.crt certs/server.key
echo "MQTT TLS certificates and credentials created."
