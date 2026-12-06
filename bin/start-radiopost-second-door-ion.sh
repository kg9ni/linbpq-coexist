#!/usr/bin/env bash
# RadioPost on ION second-door face — companion hold OFF.
# Modem: vara-hf://127.0.0.1:28700  (VARA-shaped face until an ION adapter exists)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
CLIENT="${HOME}/RadioPost/station-kg9ni/bin/start-radiopost-client.sh"
export DISPLAY="${DISPLAY:-:0}"
export RADIOPOST_LEASE_AETHER=off
face_up=0
for _ in 1 2 3 4 5 6; do
  if ss -ltn 2>/dev/null | grep -qE '127\.0\.0\.1:28700\s'; then face_up=1; break; fi
  sleep 0.5
done
if [[ "$face_up" -ne 1 ]]; then
  echo "Clerk RadioPost face is not up on 28700."
  echo "Start: $ROOT/bin/start-vara-second-door.sh ion"
  echo "Press Enter to close…"; read -r _; exit 1
fi
echo "Modem (required):  vara-hf://127.0.0.1:28700"
echo "Aether companion:  OFF"
echo "Press Listen for P2P after setting Modem."
exec "$CLIENT" "$@"
