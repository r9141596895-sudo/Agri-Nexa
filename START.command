#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$PROJECT_DIR"

PID_DIR="$PROJECT_DIR/.pids"
LOG_DIR="$PROJECT_DIR/.logs"
BACKEND_PID_FILE="$PID_DIR/backend.pid"
FRONTEND_PID_FILE="$PID_DIR/frontend.pid"
BACKEND_LOG="$LOG_DIR/backend.log"
FRONTEND_LOG="$LOG_DIR/frontend.log"

OPEN_BROWSER=1
if [ "${1:-}" = "--no-open" ]; then
  OPEN_BROWSER=0
fi

BACKEND_PORT=8000
FRONTEND_PORT=5173
BACKEND_URL="http://127.0.0.1:${BACKEND_PORT}"
FRONTEND_URL="http://localhost:${FRONTEND_PORT}"

mkdir -p "$PID_DIR" "$LOG_DIR"

# Ensure macOS user/tool binaries are on PATH even when launched from Finder
# Prefer standard Homebrew / system / user Node installs, falling back to bundled Antigravity tools
export PATH="/opt/homebrew/bin:/usr/local/bin:$HOME/.local/bin:$PATH:$HOME/.gemini/antigravity/bin"

echo "============================================================"
echo "  FarmBridge AI — AI/ML Agricultural Platform (One-Click Start)"
echo "============================================================"
echo "Project Directory: $PROJECT_DIR"

# 1. Load environment variables
if [ ! -f "$PROJECT_DIR/.env" ] && [ -f "$PROJECT_DIR/.env.example" ]; then
  echo "[INFO] Creating .env from .env.example..."
  cp "$PROJECT_DIR/.env.example" "$PROJECT_DIR/.env"
fi

if [ -f "$PROJECT_DIR/.env" ]; then
  set -a
  # shellcheck disable=SC1091
  source "$PROJECT_DIR/.env"
  set +a
  echo "[OK] Loaded environment variables from .env"
fi

# 2. Check & prepare Python backend environment
PYTHON_BIN=""
if [ -x "$PROJECT_DIR/backend/.venv/bin/python" ]; then
  PYTHON_BIN="$PROJECT_DIR/backend/.venv/bin/python"
elif command -v python3 >/dev/null 2>&1; then
  PYTHON_BIN="$(command -v python3)"
fi

if [ -z "$PYTHON_BIN" ]; then
  echo "[ERROR] Python 3 not found. Please install Python 3.10+ and try again."
  read -r -p "Press Enter to exit..."
  exit 1
fi

if [ ! -x "$PROJECT_DIR/backend/.venv/bin/python" ]; then
  echo "[INFO] Creating Python virtual environment in backend/.venv..."
  if command -v uv >/dev/null 2>&1; then
    uv venv "$PROJECT_DIR/backend/.venv" --python 3.12 || "$PYTHON_BIN" -m venv "$PROJECT_DIR/backend/.venv"
  else
    "$PYTHON_BIN" -m venv "$PROJECT_DIR/backend/.venv"
  fi
  PYTHON_BIN="$PROJECT_DIR/backend/.venv/bin/python"
fi

echo "[INFO] Checking Python backend dependencies..."
if ! "$PYTHON_BIN" -c "import fastapi, uvicorn, sqlalchemy, sklearn, joblib, pandas, pypdf, PIL" >/dev/null 2>&1; then
  echo "[INFO] Installing missing Python dependencies from backend/requirements.txt..."
  if command -v uv >/dev/null 2>&1; then
    uv pip install --python "$PYTHON_BIN" -r "$PROJECT_DIR/backend/requirements.txt"
  else
    "$PYTHON_BIN" -m pip install --upgrade pip
    "$PYTHON_BIN" -m pip install -r "$PROJECT_DIR/backend/requirements.txt"
  fi
fi
echo "[OK] Python dependencies verified ($("$PYTHON_BIN" --version))"

# 3. Ensure ML datasets & pre-trained models exist (do not retrain if already saved)
ARTIFACTS_DIR="$PROJECT_DIR/backend/ml/artifacts"
if [ ! -f "$ARTIFACTS_DIR/crop_recommender.joblib" ] || \
   [ ! -f "$ARTIFACTS_DIR/disease_classifier.joblib" ] || \
   [ ! -f "$ARTIFACTS_DIR/yield_estimator.joblib" ]; then
  echo "[INFO] Trained ML model artifacts missing. Running training pipeline once..."
  "$PYTHON_BIN" "$PROJECT_DIR/backend/ml/train_models.py"
else
  echo "[OK] Pre-trained ML models found in backend/ml/artifacts"
fi

# 4. Check Node.js & frontend dependencies
if ! command -v node >/dev/null 2>&1; then
  echo "[ERROR] Node.js not found. Please install Node.js 18+ and try again."
  read -r -p "Press Enter to exit..."
  exit 1
fi

NPM_AVAILABLE=0
if command -v npm >/dev/null 2>&1 && npm --version >/dev/null 2>&1; then
  NPM_AVAILABLE=1
  echo "[OK] Node.js $(node --version) and npm $(npm --version) found"
else
  echo "[OK] Node.js $(node --version) found (npm unavailable; using installed frontend packages)"
fi

if [ ! -d "$PROJECT_DIR/frontend/node_modules" ] || \
   [ ! -f "$PROJECT_DIR/frontend/node_modules/vite/bin/vite.js" ]; then
  if [ "$NPM_AVAILABLE" -ne 1 ]; then
    echo "[ERROR] frontend/node_modules is incomplete and npm is unavailable. Please install Node.js 18+ / npm and run 'npm install' in frontend/."
    read -r -p "Press Enter to exit..."
    exit 1
  fi
  echo "[INFO] Installing frontend Node dependencies..."
  (cd "$PROJECT_DIR/frontend" && npm install)
fi
echo "[OK] Frontend dependencies verified"

# 5. Prevent duplicate instances & check port availability
is_pid_running() {
  local pid="$1"
  [ -n "$pid" ] && kill -0 "$pid" >/dev/null 2>&1
}

if [ -f "$BACKEND_PID_FILE" ] && [ -f "$FRONTEND_PID_FILE" ]; then
  OLD_BPID="$(cat "$BACKEND_PID_FILE" 2>/dev/null || true)"
  OLD_FPID="$(cat "$FRONTEND_PID_FILE" 2>/dev/null || true)"
  if is_pid_running "$OLD_BPID" && is_pid_running "$OLD_FPID"; then
    echo "[INFO] FarmBridge AI is already running (Backend PID $OLD_BPID, Frontend PID $OLD_FPID)."
    if [ "$OPEN_BROWSER" -eq 1 ]; then
      echo "[INFO] Opening $FRONTEND_URL in your default browser..."
      open "$FRONTEND_URL" || true
    fi
    exit 0
  fi
fi

# Clean up stale project PIDs if only one half remained
"$PROJECT_DIR/STOP.command" --quiet >/dev/null 2>&1 || true

# Check if unrelated processes are occupying project ports
if lsof -nP -iTCP:${BACKEND_PORT} -sTCP:LISTEN >/dev/null 2>&1; then
  echo "[ERROR] Port ${BACKEND_PORT} is already in use by another application:"
  lsof -nP -iTCP:${BACKEND_PORT} -sTCP:LISTEN
  echo "Please free port ${BACKEND_PORT} or run STOP.command if it belongs to FarmBridge AI."
  read -r -p "Press Enter to exit..."
  exit 1
fi

if lsof -nP -iTCP:${FRONTEND_PORT} -sTCP:LISTEN >/dev/null 2>&1; then
  echo "[ERROR] Port ${FRONTEND_PORT} is already in use by another application:"
  lsof -nP -iTCP:${FRONTEND_PORT} -sTCP:LISTEN
  echo "Please free port ${FRONTEND_PORT} or run STOP.command if it belongs to FarmBridge AI."
  read -r -p "Press Enter to exit..."
  exit 1
fi

# 6. Start Backend Server (FastAPI + Uvicorn + ML Models)
echo "[START] Launching AI/ML Backend on ${BACKEND_URL}..."
nohup "$PYTHON_BIN" -m uvicorn backend.app.main:app --host 127.0.0.1 --port "$BACKEND_PORT" \
  </dev/null >"$BACKEND_LOG" 2>&1 &
BACKEND_PID=$!
echo "$BACKEND_PID" > "$BACKEND_PID_FILE"

echo "[WAIT] Waiting for backend health check & ML model loading..."
BACKEND_READY=0
for i in $(seq 1 120); do
  if ! is_pid_running "$BACKEND_PID"; then
    echo "[ERROR] Backend process exited unexpectedly! Last log lines:"
    tail -n 30 "$BACKEND_LOG" || true
    rm -f "$BACKEND_PID_FILE"
    read -r -p "Press Enter to exit..."
    exit 1
  fi
  if curl -fsS "${BACKEND_URL}/api/v1/health" >/dev/null 2>&1; then
    BACKEND_READY=1
    break
  fi
  sleep 1
done

if [ "$BACKEND_READY" -ne 1 ]; then
  echo "[ERROR] Backend did not become ready within 120 seconds. Check $BACKEND_LOG:"
  tail -n 30 "$BACKEND_LOG" || true
  "$PROJECT_DIR/STOP.command" --quiet >/dev/null 2>&1 || true
  read -r -p "Press Enter to exit..."
  exit 1
fi

HEALTH_JSON="$(curl -fsS "${BACKEND_URL}/api/v1/health")"
echo "[OK] Backend is healthy: $HEALTH_JSON"

# 7. Start Frontend Server (Vite)
echo "[START] Launching Frontend on ${FRONTEND_URL}..."
(
  cd "$PROJECT_DIR/frontend"
  if [ -f "./node_modules/vite/bin/vite.js" ]; then
    nohup node ./node_modules/vite/bin/vite.js --host 127.0.0.1 --port "$FRONTEND_PORT" --strictPort \
      </dev/null >"$FRONTEND_LOG" 2>&1 &
  else
    nohup npm run dev -- --host 127.0.0.1 --port "$FRONTEND_PORT" --strictPort \
      </dev/null >"$FRONTEND_LOG" 2>&1 &
  fi
  echo $! > "$FRONTEND_PID_FILE"
)
FRONTEND_PID="$(cat "$FRONTEND_PID_FILE")"

echo "[WAIT] Waiting for frontend server to be ready..."
FRONTEND_READY=0
for i in $(seq 1 30); do
  if ! is_pid_running "$FRONTEND_PID"; then
    echo "[ERROR] Frontend process exited unexpectedly! Last log lines:"
    tail -n 30 "$FRONTEND_LOG" || true
    "$PROJECT_DIR/STOP.command" --quiet >/dev/null 2>&1 || true
    read -r -p "Press Enter to exit..."
    exit 1
  fi
  if curl -fsS "http://127.0.0.1:${FRONTEND_PORT}" >/dev/null 2>&1; then
    FRONTEND_READY=1
    break
  fi
  sleep 1
done

if [ "$FRONTEND_READY" -ne 1 ]; then
  echo "[ERROR] Frontend did not become ready within 30 seconds. Check $FRONTEND_LOG:"
  tail -n 30 "$FRONTEND_LOG" || true
  "$PROJECT_DIR/STOP.command" --quiet >/dev/null 2>&1 || true
  read -r -p "Press Enter to exit..."
  exit 1
fi

echo ""
echo "============================================================"
echo "  FarmBridge AI is LIVE!"
echo "  Website  : ${FRONTEND_URL}"
echo "  API Docs : ${BACKEND_URL}/docs"
echo "  Backend  : PID ${BACKEND_PID} (Log: .logs/backend.log)"
echo "  Frontend : PID ${FRONTEND_PID} (Log: .logs/frontend.log)"
echo "============================================================"
if [ "$OPEN_BROWSER" -eq 1 ]; then
  echo "Opening ${FRONTEND_URL} in your default browser..."
  open "$FRONTEND_URL" || true
fi

echo ""
echo "Servers are running in the background."
echo "You may keep this window open (press Ctrl+C to stop), or double-click STOP.command anytime."

cleanup_on_exit() {
  echo ""
  echo "[STOP] Stopping FarmBridge AI servers..."
  "$PROJECT_DIR/STOP.command" --quiet || true
  exit 0
}
trap cleanup_on_exit INT TERM

while is_pid_running "$BACKEND_PID" && is_pid_running "$FRONTEND_PID"; do
  sleep 2
done
