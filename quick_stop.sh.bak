\
#!/usr/bin/env bash
set -euo pipefail

# Quick Stop for ADA Local Leo (v2)
#
# Stops:
# - GUI started via quick_start.sh (PID file)
# - API started via quick_start.sh (PID file)
# - If PID files are missing, can also scan and stop "manually started" processes
#   *only if their current working directory is this repo*.
#
# Usage:
#   ./quick_stop.sh              # stop PID-file tracked processes; if none, auto-scan within repo
#   ./quick_stop.sh --scan       # always scan within repo and stop matches (in addition to PID files)
#   ./quick_stop.sh --dry-run    # show what would be stopped (no signals sent)
#   ./quick_stop.sh --hard       # also tries to stop systemd Ollama service
#   ./quick_stop.sh --scan --hard
#
# Safety:
# - Scanning mode only targets processes whose /proc/<pid>/cwd is inside the repo directory.
#   We use /proc/<pid>/cwd (a symlink) to determine a process's current working directory.
#   See: man proc_pid_cwd(5) and common Linux guidance.

HARD="false"
SCAN="false"
DRY="false"

for arg in "$@"; do
  case "$arg" in
    --hard)    HARD="true" ;;
    --scan)    SCAN="true" ;;
    --dry-run) DRY="true" ;;
    *)
      echo "[quick_stop] Unknown option: $arg"
      echo "           Use: --scan --dry-run --hard"
      exit 2
      ;;
  esac
done

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RUN_DIR="${REPO_DIR}/.run"

log() { printf "[quick_stop] %s\n" "$*"; }

kill_pid() {
  local pid="$1"
  local name="$2"

  if [[ "$DRY" == "true" ]]; then
    log "(dry-run) would stop ${name} (PID ${pid})"
    return 0
  fi

  if kill -0 "${pid}" 2>/dev/null; then
    log "Stopping ${name} (PID ${pid})..."
    kill "${pid}" 2>/dev/null || true
    sleep 1
    if kill -0 "${pid}" 2>/dev/null; then
      log "Force stopping ${name} (PID ${pid})..."
      kill -9 "${pid}" 2>/dev/null || true
    fi
  else
    log "${name} not running (stale PID ${pid})."
  fi
}

kill_pidfile() {
  local name="$1"
  local pidfile="${RUN_DIR}/${name}.pid"
  if [[ -f "${pidfile}" ]]; then
    local pid
    pid="$(cat "${pidfile}")"
    kill_pid "${pid}" "${name}"
    rm -f "${pidfile}"
    return 0
  fi
  return 1
}

pid_cwd() {
  local pid="$1"
  # /proc/<pid>/cwd is a symlink; readlink returns the current working directory.
  # If permission denied / process ended, return empty.
  readlink -e "/proc/${pid}/cwd" 2>/dev/null || true
}

pid_cmdline() {
  local pid="$1"
  # cmdline is NUL-separated; translate to spaces.
  tr '\0' ' ' < "/proc/${pid}/cmdline" 2>/dev/null || true
}

pid_in_repo() {
  local pid="$1"
  local cwd
  cwd="$(pid_cwd "${pid}")"
  [[ -n "${cwd}" ]] && [[ "${cwd}" == "${REPO_DIR}"* ]]
}

scan_and_stop() {
  log "Scanning for ADA processes with CWD inside repo: ${REPO_DIR}"

  local found="false"

  # 1) GUI: python ... main.py
  while read -r pid; do
    [[ -z "$pid" ]] && continue
    if pid_in_repo "$pid"; then
      local cmd
      cmd="$(pid_cmdline "$pid")"
      if [[ "$cmd" == *"main.py"* ]]; then
        found="true"
        log "Found GUI candidate PID ${pid}: ${cmd}"
        kill_pid "$pid" "ada_gui(scan)"
      fi
    fi
  done < <(pgrep -u "$USER" -f "python.*main\.py" 2>/dev/null || true)

  # 2) API: uvicorn api.server:app
  while read -r pid; do
    [[ -z "$pid" ]] && continue
    if pid_in_repo "$pid"; then
      local cmd
      cmd="$(pid_cmdline "$pid")"
      if [[ "$cmd" == *"uvicorn"* && "$cmd" == *"api.server:app"* ]]; then
        found="true"
        log "Found API candidate PID ${pid}: ${cmd}"
        kill_pid "$pid" "ada_api(scan)"
      fi
    fi
  done < <(pgrep -u "$USER" -f "api\.server:app" 2>/dev/null || true)

  # 3) Ollama serve started manually inside repo (rare, but possible)
  while read -r pid; do
    [[ -z "$pid" ]] && continue
    if pid_in_repo "$pid"; then
      local cmd
      cmd="$(pid_cmdline "$pid")"
      if [[ "$cmd" == *"ollama"* && "$cmd" == *"serve"* ]]; then
        found="true"
        log "Found ollama serve candidate PID ${pid}: ${cmd}"
        kill_pid "$pid" "ollama_serve(scan)"
      fi
    fi
  done < <(pgrep -u "$USER" -f "ollama.*serve" 2>/dev/null || true)

  if [[ "$found" == "false" ]]; then
    log "Scan found nothing to stop in this repo."
  fi
}

stopped_any="false"

if [[ -d "${RUN_DIR}" ]]; then
  if kill_pidfile "ada_api"; then stopped_any="true"; fi
  if kill_pidfile "ada_gui"; then stopped_any="true"; fi
  if kill_pidfile "ollama_serve"; then stopped_any="true"; fi
else
  log "No .run directory found."
fi

# Auto-scan if user asked, or if nothing was stopped via PID files.
if [[ "$SCAN" == "true" || "$stopped_any" == "false" ]]; then
  scan_and_stop
fi

if [[ "${HARD}" == "true" ]]; then
  if command -v systemctl >/dev/null 2>&1; then
    log "Attempting to stop systemd Ollama service (may prompt for sudo)..."
    if [[ "$DRY" == "true" ]]; then
      log "(dry-run) would run: sudo systemctl stop ollama"
    else
      sudo systemctl stop ollama || true
    fi
  else
    log "systemctl not found; skipping --hard service stop."
  fi
fi

log "Done."
