#!/usr/bin/env bash
set -uo pipefail

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
PID_DIR="$PROJECT_DIR/.pids"
BACKEND_PID_FILE="$PID_DIR/backend.pid"
FRONTEND_PID_FILE="$PID_DIR/frontend.pid"

QUIET=0
if [ "${1:-}" = "--quiet" ]; then
  QUIET=1
fi

log() {
  if [ "$QUIET" -eq 0 ]; then
    echo "$1"
  fi
}

stop_pid_tree() {
  local pid="$1"
  local label="$2"
  if [ -z "$pid" ]; then
    return 0
  fi
  if ! kill -0 "$pid" >/dev/null 2>&1; then
    return 0
  fi

  # Kill child processes first, then the parent
  local children
  children="$(pgrep -P "$pid" 2>/dev/null || true)"
  for c in $children; do
    stop_pid_tree "$c" "$label child"
  done

  log "[STOP] Stopping $label (PID $pid)..."
  kill -TERM "$pid" >/dev/null 2>&1 || true
  for _ in $(seq 1 10); do
    if ! kill -0 "$pid" >/dev/null 2>&1; then
      return 0
    fi
    sleep 0.3
  done
  kill -KILL "$pid" >/dev/null 2>&1 || true
}

stop_port_if_project_owned() {
  local port="$1"
  local pattern="$2"
  local label="$3"
  local pids
  pids="$(lsof -tiTCP:"$port" -sTCP:LISTEN 2>/dev/null || true)"
  for pid in $pids; do
    local cmd
    cmd="$(ps -p "$pid" -o command= 2>/dev/null || true)"
    if echo "$cmd" | grep -qiE "$pattern"; then
      stop_pid_tree "$pid" "$label (port $port)"
    else
      log "[SKIP] Port $port PID $pid is not a FarmBridge AI process ($cmd); leaving untouched."
    fi
  done
}

log "============================================================"
log "  Stopping FarmBridge AI Services"
log "============================================================"

if [ -f "$BACKEND_PID_FILE" ]; then
  BPID="$(cat "$BACKEND_PID_FILE" 2>/dev/null || true)"
  stop_pid_tree "$BPID" "Backend"
  rm -f "$BACKEND_PID_FILE"
fi

if [ -f "$FRONTEND_PID_FILE" ]; then
  FPID="$(cat "$FRONTEND_PID_FILE" 2>/dev/null || true)"
  stop_pid_tree "$FPID" "Frontend"
  rm -f "$FRONTEND_PID_FILE"
fi

# Verify ports 8000 and 5173 are released only if owned by this project
stop_port_if_project_owned 8000 "uvicorn.*backend\.app\.main:app|AgyNexa|FarmBridge" "Backend"
stop_port_if_project_owned 5173 "vite|AgyNexa|FarmBridge" "Frontend"

log "[OK] FarmBridge AI backend and frontend stopped safely."
