#!/usr/bin/env bash
# One RadioPost P2P panel per clerk RP face (KG9NI Listen).
# Uses separate panel ports so they do not fight the everyday lease panel on 8620.
# Companion hold OFF. Only one TX at a time across Gateway + these windows.
set -euo pipefail
LEASE="${HOME}/RadioPost/station-kg9ni/bin/radiopost-lease-client"
export DISPLAY="${DISPLAY:-:0}"
export RADIOPOST_LEASE_AETHER=off

if [[ ! -x "$LEASE" ]]; then
  echo "Missing $LEASE" >&2
  exit 1
fi

# label|modem|clerk_rp_port|panel_port
faces=(
  "Mercury|mercury://127.0.0.1:28300|28300|8630"
  "Data2G|data2g://127.0.0.1:29200|29200|8631"
  "OpenNMS|vara-hf://127.0.0.1:29300|29300|8632"
  "ION|vara-hf://127.0.0.1:28700|28700|8633"
)

for entry in "${faces[@]}"; do
  IFS='|' read -r label modem clerk_port panel <<<"$entry"
  if ! ss -ltn 2>/dev/null | grep -F ":${clerk_port}" | grep -q LISTEN; then
    echo "SKIP $label — clerk RP face :${clerk_port} not listening"
    continue
  fi
  if ss -ltn 2>/dev/null | grep -F ":${panel}" | grep -q LISTEN; then
    echo "Panel :${panel} already up for $label — opening browser"
    xdg-open "http://127.0.0.1:${panel}/" >/dev/null 2>&1 || true
    continue
  fi
  echo "Starting P2P panel for $label on :${panel}"
  echo "  Modem:     $modem"
  echo "  Callsign:  KG9NI"
  echo "  Then:      Listen for P2P"
  xfce4-terminal --disable-server --title="RadioPost P2P $label (:${panel})" \
    -e "bash -lc 'export RADIOPOST_LEASE_AETHER=off; echo Modem: $modem; echo Callsign: KG9NI; echo Listen for P2P; echo Panel http://127.0.0.1:${panel}/; echo companion OFF; echo; exec \"$LEASE\" panel --port ${panel}'" &
  disown || true
  for _ in $(seq 1 40); do
    if ss -ltn 2>/dev/null | grep -qE "127\\.0\\.0\\.1:${panel}\\s"; then
      break
    fi
    sleep 0.15
  done
  xdg-open "http://127.0.0.1:${panel}/" >/dev/null 2>&1 || true
  sleep 0.4
done

echo
echo "In each browser panel: set Modem to that window's string, callsign KG9NI, Listen for P2P."
echo "Gateway stays on KG9NI-2. Only one path TX at a time."
