#!/usr/bin/env bash
# RadioPost on the Data2G beta1 *second-door* face — companion hold OFF.
# Modem in the panel must be:  data2g://127.0.0.1:29200
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
CLIENT="${HOME}/RadioPost/station-kg9ni/bin/start-radiopost-client.sh"

export DISPLAY="${DISPLAY:-:0}"
export RADIOPOST_LEASE_AETHER=off

# Prefer -ltn (no root needed for -p). Brief retry — clerk listen can lag the window.
face_up=0
for _ in 1 2 3 4 5 6; do
  if ss -ltn 2>/dev/null | grep -qE '127\.0\.0\.1:29200\s'; then
    face_up=1
    break
  fi
  sleep 0.5
done
if [[ "$face_up" -ne 1 ]]; then
  echo "Clerk RadioPost face is not up on 29200."
  echo "Look for a desktop window titled: VARA second-door (data2g-beta1)"
  echo "Or start: $ROOT/bin/start-vara-second-door.sh data2g-beta1"
  echo "Press Enter to close…"
  read -r _
  exit 1
fi

echo "=============================================="
echo "  RadioPost — Data2G SECOND DOOR"
echo "=============================================="
echo "Modem (required):  data2g://127.0.0.1:29200"
echo "Aether companion:  OFF  (so linbpq keeps scanning)"
echo
echo "In the panel: put that Modem string, then press Listen for P2P."
echo "Do NOT use data2g://127.0.0.1:9200 (that fights the clerk)."
echo

exec "$CLIENT" "$@"
