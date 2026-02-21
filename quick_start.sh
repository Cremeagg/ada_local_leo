#!/usr/bin/env bash
cd "$HOME/dev/ada_local"
source .venv/bin/activate

set -euo pipefail

# Quick Start for ADA Local Leo
# Usage:
#   ./quick_start.sh            # defaults to "gui"
#   ./quick_start.sh gui        # start GUI
#   ./quick_start.sh api        # start FastAPI (remote control surface)
#   ./quick_start.sh both       # start GUI + API
#
# Notes:
# - Assumes you already created the venv at: ./.venv
# - Stores PIDs and logs under ./.run/

MODE="${1:-gui}"
REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RUN_DIR="${REPO_DIR}/.run"
mkdir -p "${RUN_DIR}"

log() { printf "[quick_start] %s\n" "$*"; }

if [[ ! -f "${REPO_DIR}/.venv/bin/activate" ]]; then
  log "ERROR: venv not found at ${REPO_DIR}/.venv"
  log "Create it first: python3 -m venv .venv && source .venv/bin/activate && python3 -m pip install -r requirements.txt"
  exit 1
fi

# Activate venv
# shellcheck disable=SC1091
source "${REPO_DIR}/.venv/bin/activate"

# Start Ollama if not responding
if command -v curl >/dev/null 2>&1; then
  if ! curl -s --max-time 1 http://127.0.0.1:11434 >/dev/null 2>&1; then
    if command -v systemctl >/dev/null 2>&1; then
      log "Ollama not responding; attempting to start systemd service (may prompt for sudo)..."
      if sudo -n true >/dev/null 2>&1; then
        sudo systemctl start ollama || true
      else
        # allow interactive sudo (user can enter password)
        sudo systemctl start ollama || true
      fi
    fi

    # Re-check, else fallback to running 'ollama serve' in the background
    if ! curl -s --max-time 1 http://127.0.0.1:11434 >/dev/null 2>&1; then
      if command -v ollama >/dev/null 2>&1; then
        log "Ollama still not responding; starting 'ollama serve' in background..."
        nohup ollama serve > "${RUN_DIR}/ollama_serve.log" 2>&1 &
        echo $! > "${RUN_DIR}/ollama_serve.pid"
        sleep 1
      else
        log "WARNING: 'ollama' not found. Install Ollama, then: ollama pull qwen3:1.7b"
      fi
    fi
  fi
else
  log "WARNING: curl not found; skipping Ollama health check."
fi

# Optionally ensure a default model exists (non-fatal if missing)
if command -v ollama >/dev/null 2>&1; then
  if ! ollama list 2>/dev/null | grep -qE '^qwen3:1\.7b\b'; then
    log "Default model qwen3:1.7b not found; you can install it with: ollama pull qwen3:1.7b"
  fi
fi

start_gui() {
  if [[ -f "${RUN_DIR}/ada_gui.pid" ]] && kill -0 "$(cat "${RUN_DIR}/ada_gui.pid")" 2>/dev/null; then
    log "GUI already running (PID $(cat "${RUN_DIR}/ada_gui.pid"))."
    return
  fi
  log "Starting GUI (python3 main.py)..."
  nohup python3 "${REPO_DIR}/main.py" > "${RUN_DIR}/ada_gui.log" 2>&1 &
  echo $! > "${RUN_DIR}/ada_gui.pid"
  log "GUI started. PID=$(cat "${RUN_DIR}/ada_gui.pid"). Log=${RUN_DIR}/ada_gui.log"
}

start_api() {
  if [[ -f "${RUN_DIR}/ada_api.pid" ]] && kill -0 "$(cat "${RUN_DIR}/ada_api.pid")" 2>/dev/null; then
    log "API already running (PID $(cat "${RUN_DIR}/ada_api.pid"))."
    return
  fi

  # Ensure uvicorn exists in the venv
  if ! python3 -c "import uvicorn" >/dev/null 2>&1; then
    if [[ -f "${REPO_DIR}/requirements.refactor.txt" ]]; then
      log "Installing API deps (requirements.refactor.txt)..."
      python3 -m pip install -r "${REPO_DIR}/requirements.refactor.txt"
    else
      log "Installing uvicorn + fastapi..."
      python3 -m pip install -U uvicorn fastapi
    fi
  fi

  log "Starting API (uvicorn api.server:app on :8000)..."
  nohup python3 -m uvicorn api.server:app --host 0.0.0.0 --port 8000 > "${RUN_DIR}/ada_api.log" 2>&1 &
  echo $! > "${RUN_DIR}/ada_api.pid"
  log "API started. PID=$(cat "${RUN_DIR}/ada_api.pid"). Log=${RUN_DIR}/ada_api.log"
  log "Health check: curl http://127.0.0.1:8000/health"
}

case "${MODE}" in
  gui)  start_gui ;;
  api)  start_api ;;
  both) start_api; start_gui ;;
  *)
    log "Unknown mode: ${MODE}. Use gui|api|both"
    exit 2
    ;;
esac

log "Done."
