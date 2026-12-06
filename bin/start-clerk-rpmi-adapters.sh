#!/usr/bin/env bash
# RPMI adapters in front of second-door clerk RP faces for RadioPost Gateway.
# Ports 18620–18623 (avoid 8615 Aether adapter and 8620 lease panel).
set -euo pipefail
TOOLS="${RADIOPOST_TOOLS:-/home/kg9ni/RadioPost/station-kg9ni/tools/radiopost-tools-linux-x64}"
export DISPLAY="${DISPLAY:-:0}"

start_one() {
  local title="$1" listen="$2" cmd="$3"
  local port="${listen##*:}"
  if ss -ltn 2>/dev/null | grep -qE "127\\.0\\.0\\.1:${port}\\s"; then
    echo "already up: $title ($listen)"
    return 0
  fi
  echo "starting $title → $listen"
  xfce4-terminal --disable-server --title="$title" \
    -e "bash -lc '$cmd; echo; read -r -p \"adapter exited — press Enter… \" _'" &
  disown || true
  for _ in $(seq 1 15); do
    if ss -ltn 2>/dev/null | grep -qE "127\\.0\\.0\\.1:${port}\\s"; then
      echo "  listening $listen"
      return 0
    fi
    sleep 0.4
  done
  echo "  WARN: $listen not up yet"
}

start_one "RPMI Mercury clerk" "127.0.0.1:18620" \
  "$TOOLS/radiopost-mercury --listen 127.0.0.1:18620 --mercury 127.0.0.1:28300"

start_one "RPMI Data2G clerk" "127.0.0.1:18621" \
  "$TOOLS/radiopost-vara --data2g --listen 127.0.0.1:18621 --vara 127.0.0.1:29200"

start_one "RPMI OpenNMS clerk" "127.0.0.1:18622" \
  "$TOOLS/radiopost-vara --listen 127.0.0.1:18622 --vara 127.0.0.1:29300"

start_one "RPMI ION clerk" "127.0.0.1:18623" \
  "$TOOLS/radiopost-vara --listen 127.0.0.1:18623 --vara 127.0.0.1:28700"

echo
echo "Gateway More modems:"
echo "  127.0.0.1:18620"
echo "  127.0.0.1:18621"
echo "  127.0.0.1:18622"
echo "  127.0.0.1:18623"
