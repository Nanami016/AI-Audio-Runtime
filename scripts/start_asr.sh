#!/usr/bin/env bash
# Start the local qwen3-asr-server on port 8001 and wait for health.
set -euo pipefail

ASR_DIR="/Users/kazami_kei/Downloads/Project/qwen3-asr-server"
PORT="${ASR_PORT:-8001}"
HEALTH_URL="http://127.0.0.1:${PORT}/health"
LOG_DIR="$ASR_DIR/logs"

mkdir -p "$LOG_DIR"

if curl -sf --max-time 2 "$HEALTH_URL" >/dev/null 2>&1; then
  echo "ASR server already running on port ${PORT}"
  exit 0
fi

echo "Starting qwen3-asr-server on port ${PORT}..."
nohup "$ASR_DIR/.venv/bin/python" "$ASR_DIR/asr_server.py" --port "$PORT" --preload \
  >> "$LOG_DIR/asr_server.log" 2>&1 &

echo "Waiting for health check..."
for _ in $(seq 1 120); do
  if curl -sf --max-time 2 "$HEALTH_URL" >/dev/null 2>&1; then
    echo "ASR server ready: ${HEALTH_URL}"
    exit 0
  fi
  sleep 1
done

echo "ASR server failed to become ready within 120s" >&2
exit 1
