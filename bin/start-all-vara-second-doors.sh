#!/usr/bin/env bash
# Start all everyday VARA second-door clerks (visible terminals).
# Modems must already own their real ports; linbpq should start AFTER clerks.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
export DISPLAY="${DISPLAY:-:0}"

for profile in mercury data2g-beta1 opennms ion; do
  if pgrep -f "vara_second_door.py --profile ${profile}" >/dev/null 2>&1; then
    echo "already running: $profile"
    continue
  fi
  echo "starting clerk: $profile"
  "$ROOT/bin/start-vara-second-door.sh" "$profile"
  sleep 0.8
done
echo "Done. Start linbpq only after BPQ faces are listening (18300/19200/19300/18700)."
