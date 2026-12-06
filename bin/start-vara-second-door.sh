#!/usr/bin/env bash
# Start the VARA second-door clerk in a visible XFCE terminal.
# Profile default: mercury. Real modem must be free (linbpq not holding that cmd port).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PROFILE="${1:-mercury}"
export DISPLAY="${DISPLAY:-:0}"

# Do not exec the terminal: callers that get SIGTERM must not take the clerk with them.
xfce4-terminal \
  --disable-server \
  --title="VARA second-door ($PROFILE)" \
  --working-directory="$ROOT" \
  -e "bash -lc 'python3 \"$ROOT/clerk/vara_second_door.py\" --profile \"$PROFILE\" -v; echo; read -r -p \"clerk exited — press Enter to close… \" _'" &
disown || true
