#!/usr/bin/env bash
set -euo pipefail

# Installs ADA Local Leo launchers into the current user's menu and (optionally) Desktop.
# This v2 installer includes the Debug launcher(s).
#
# Usage:
#   bash install_launchers_v2.sh            # install to menu only
#   bash install_launchers_v2.sh --desktop  # also copy a primary launcher to ~/Desktop

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_DIR="$HOME/.local/share/applications"
DESK_DIR="$HOME/Desktop"
DO_DESKTOP="${1:-}"

mkdir -p "$APP_DIR"

install_one () {
  local src="$1"
  local dst="$APP_DIR/$(basename "$src")"
  cp -f "$src" "$dst"
  chmod +x "$dst" || true
  echo "Installed: $dst"
}

install_one "$HERE/ADA-Local-Leo-Start.desktop"
install_one "$HERE/ADA-Local-Leo-Start-GUI-API.desktop"
install_one "$HERE/ADA-Local-Leo-Stop.desktop"
install_one "$HERE/ADA-Local-Leo-Debug.desktop"
install_one "$HERE/ADA-Local-Leo-Debug-GUI-API.desktop"

if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database "$APP_DIR" || true
fi

if [[ "$DO_DESKTOP" == "--desktop" ]]; then
  mkdir -p "$DESK_DIR"
  cp -f "$HERE/ADA-Local-Leo-Start.desktop" "$DESK_DIR/ADA Local Leo.desktop"
  chmod +x "$DESK_DIR/ADA Local Leo.desktop" || true
  echo "Desktop icon copied to: $DESK_DIR/ADA Local Leo.desktop"
  echo "If Mint shows 'Untrusted application launcher', right-click it and choose 'Allow Launching'."
fi

echo "Done."
