#!/usr/bin/env bash
set -euo pipefail

cd "$HOME/dev/ada_local"
# shellcheck disable=SC1091
source .venv/bin/activate

# Quick Start (Troubleshooting Mode) for ADA Local Leo
MODE="${1:-gui}"
REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RUN_DIR="${REPO_DIR}/.run"

log() { printf "[quick_start_debug] %s\n" "$*"; }

if [[ ! -x "${REPO_DIR}/quick_start.sh" ]]; then
  log "ERROR: quick_start.sh not found or not executable at: ${REPO_DIR}/quick_start.sh"
  log "Fix: chmod +x quick_start.sh"
  exit 1
fi

"${REPO_DIR}/quick_start.sh" "${MODE}"

GUI_LOG="${RUN_DIR}/ada_gui.log"
API_LOG="${RUN_DIR}/ada_api.log"

wait_for_file() {
  local f="$1"
  local tries=80  # ~8 seconds
  for _ in $(seq 1 "${tries}"); do
    [[ -f "$f" ]] && return 0
    sleep 0.1
  done
  return 1
}

tail_logs() {
  local files=("$@")
  log "Tailing logs (Ctrl+C to stop viewing logs):"
  for f in "${files[@]}"; do
    log "  - ${f}"
  done
  echo
  tail -n 200 -f "${files[@]}"
}

case "${MODE}" in
  gui)
    wait_for_file "${GUI_LOG}" || log "WARNING: GUI log not found yet; tail may fail if it never appears."
    tail_logs "${GUI_LOG}"
    ;;
  api)
    wait_for_file "${API_LOG}" || log "WARNING: API log not found yet; tail may fail if it never appears."
    tail_logs "${API_LOG}"
    ;;
  both)
    wait_for_file "${GUI_LOG}" || true
    wait_for_file "${API_LOG}" || true
    tail_logs "${GUI_LOG}" "${API_LOG}"
    ;;
  *)
    log "Unknown mode: ${MODE}. Use gui|api|both"
    exit 2
    ;;
esac
