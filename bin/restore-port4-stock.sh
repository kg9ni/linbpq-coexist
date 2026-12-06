#!/usr/bin/env bash
# Restore bpq32.cfg from backup taken by apply-trial-port4-clerk.sh
set -euo pipefail
CFG="${BPQ_CFG:-/home/kg9ni/linbpq/bpq32.cfg}"
PATHFILE=/home/kg9ni/linbpq-coexist/logs/port4-clerk-backup.path
BAK="${1:-}"
if [[ -z "$BAK" && -f "$PATHFILE" ]]; then
  BAK="$(cat "$PATHFILE")"
fi
if [[ -z "$BAK" || ! -f "$BAK" ]]; then
  echo "Usage: $0 /path/to/bpq32.cfg.bak-before-clerk-…" >&2
  echo "Or run after apply-trial-port4-clerk.sh so $PATHFILE exists." >&2
  exit 1
fi
cp -a "$BAK" "$CFG"
echo "Restored $CFG from $BAK"
grep -n 'PORTNUM=4' -A12 "$CFG" | head -20
