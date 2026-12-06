#!/usr/bin/env bash
# RadioPost on the Mercury *second-door* face — companion hold OFF.
# Goal: Listening beside linbpq without parking the scan dial.
#
# Prerequisites: clerk + trial PORT 4 ADDR already up (see clerk/TRIAL-WIRING.md).
# Modem in the panel must be:  mercury://127.0.0.1:28300
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
CLIENT="${HOME}/RadioPost/station-kg9ni/bin/start-radiopost-client.sh"

export DISPLAY="${DISPLAY:-:0}"
# Critical: do NOT park Aether while using the clerk face.
export RADIOPOST_LEASE_AETHER=off

face_up=0
for _ in 1 2 3 4 5 6; do
  if ss -ltn 2>/dev/null | grep -qE '127\.0\.0\.1:28300\s'; then
    face_up=1
    break
  fi
  sleep 0.5
done
if [[ "$face_up" -ne 1 ]]; then
  echo "Clerk RadioPost face is not up on 28300."
  echo "Look for a desktop window titled: VARA second-door (mercury)"
  echo "Or start: $ROOT/bin/start-vara-second-door.sh mercury"
  echo "Press Enter to close…"
  read -r _
  exit 1
fi

echo "=============================================="
echo "  RadioPost — Mercury SECOND DOOR"
echo "=============================================="
echo "Modem (required):  mercury://127.0.0.1:28300"
echo "Aether companion:  OFF  (so linbpq keeps scanning)"
echo
echo "In the panel: Setup → Modem → paste that string → Start Listen."
echo "Do NOT use mercury://127.0.0.1:8300 (that fights the clerk)."
echo

exec "$CLIENT" "$@"
