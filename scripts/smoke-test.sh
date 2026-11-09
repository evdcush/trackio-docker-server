#!/usr/bin/env bash
# Checks the running Trackio stack end to end: host port, then a real client
# run logged and read back from inside the ai-backend network.
set -euo pipefail

cd "$(dirname "$0")/.."

if [[ ! -f .env ]]; then
  echo "FAIL  .env not found; cp .env.example .env and set TRACKIO_WRITE_TOKEN" >&2
  exit 1
fi

port="$(sed -n 's/^TRACKIO_HOST_PORT=\([0-9]*\).*/\1/p' .env | tail -n 1)"
port="${port:-7860}"
uid="$(sed -n 's/^TRACKIO_UID=\([0-9]*\).*/\1/p' .env | tail -n 1)"
uid="${uid:-1000}"

if [[ -d data/trackio ]] && [[ "$(stat -c %u data/trackio)" != "${uid}" ]]; then
  echo "WARN  data/trackio is owned by uid $(stat -c %u data/trackio), not TRACKIO_UID=${uid};" \
       "the server cannot write there (sudo chown -R ${uid} data/trackio)" >&2
fi

if version="$(curl -fsS --max-time 5 "http://127.0.0.1:${port}/version")"; then
  echo "ok    host port ${port}: ${version}"
else
  echo "FAIL  http://127.0.0.1:${port}/version is not answering (docker compose ps / logs trackio)" >&2
  exit 1
fi

docker compose --profile tools run --rm \
  -e TRACKIO_UI_URL="http://127.0.0.1:${port}" \
  trackio-tools python /opt/trackio-tools/smoke_test.py
