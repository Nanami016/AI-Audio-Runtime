#!/usr/bin/env bash
# Manage the local qwen3-asr-server on port 8001.
#
# Usage:
#   ./scripts/start_asr.sh            # start (default)
#   ./scripts/start_asr.sh start      # start
#   ./scripts/start_asr.sh stop       # stop
#   ./scripts/start_asr.sh restart    # restart
#   ./scripts/start_asr.sh status     # show status

set -euo pipefail

ASR_DIR="/Users/kazami_kei/Downloads/Project/qwen3-asr-server"
PORT="${ASR_PORT:-8001}"
HEALTH_URL="http://127.0.0.1:${PORT}/health"
LOG_DIR="$ASR_DIR/logs"
PID_FILE="/tmp/ai_audio_runtime_asr_${PORT}.pid"

mkdir -p "$LOG_DIR"

is_healthy() {
  curl -sf --max-time 2 "$HEALTH_URL" >/dev/null 2>&1
}

port_pid() {
  lsof -tiTCP:"$PORT" -sTCP:LISTEN 2>/dev/null | head -1
}

start() {
  if is_healthy; then
    echo "ASR server already running on port ${PORT}"
    local pid
    pid="$(port_pid)"
    if [ -n "$pid" ]; then
      echo "$pid" > "$PID_FILE"
    fi
    exit 0
  fi

  echo "Starting qwen3-asr-server on port ${PORT}..."
  nohup "$ASR_DIR/.venv/bin/python" "$ASR_DIR/asr_server.py" --port "$PORT" --preload \
    >> "$LOG_DIR/asr_server.log" 2>&1 &
  echo $! > "$PID_FILE"

  echo "Waiting for health check..."
  for _ in $(seq 1 120); do
    if is_healthy; then
      echo "ASR server ready: ${HEALTH_URL}"
      exit 0
    fi
    sleep 1
  done

  echo "ASR server failed to become ready within 120s" >&2
  exit 1
}

stop() {
  local pid=""
  if [ -f "$PID_FILE" ]; then
    pid="$(cat "$PID_FILE")"
  fi
  if [ -z "$pid" ] || ! kill -0 "$pid" 2>/dev/null; then
    pid="$(port_pid)"
  fi

  if [ -z "$pid" ]; then
    echo "ASR server is not running on port ${PORT}"
    rm -f "$PID_FILE"
    exit 0
  fi

  echo "Stopping ASR server (pid ${pid})..."
  kill "$pid" 2>/dev/null || true
  for _ in $(seq 1 20); do
    if ! is_healthy && [ -z "$(port_pid)" ]; then
      rm -f "$PID_FILE"
      echo "ASR server stopped"
      exit 0
    fi
    sleep 1
  done

  echo "Force stopping ASR server (pid ${pid})..."
  kill -9 "$pid" 2>/dev/null || true
  rm -f "$PID_FILE"
  echo "ASR server stopped"
}

status() {
  if is_healthy; then
    echo "ASR server is RUNNING on port ${PORT}"
  else
    echo "ASR server is NOT running on port ${PORT}"
    if [ -f "$PID_FILE" ]; then
      echo "Stale pid file: $PID_FILE"
    fi
    exit 1
  fi
}

cmd="${1:-start}"
case "$cmd" in
  start) start ;;
  stop) stop ;;
  restart) stop; start ;;
  status) status ;;
  *)
    echo "Unknown command: $cmd" >&2
    echo "Usage: $0 [start|stop|restart|status]" >&2
    exit 2
    ;;
esac
