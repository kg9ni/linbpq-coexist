#!/usr/bin/env bash
# Restore PORT 3 ADDR to stock OpenNMS/VARA :9300 (or from recorded backup).
set -euo pipefail
CFG="${BPQ_CFG:-/home/kg9ni/linbpq/bpq32.cfg}"
PATHFILE=/home/kg9ni/linbpq-coexist/logs/port3-clerk-backup.path
if [[ $# -ge 1 ]]; then
  BAK="$1"
elif [[ -f "$PATHFILE" ]]; then
  BAK="$(cat "$PATHFILE")"
else
  BAK=""
fi

if [[ -n "$BAK" && -f "$BAK" ]]; then
  cp -a "$BAK" "$CFG"
  echo "Restored $CFG from $BAK"
  exit 0
fi

python3 - <<'PY'
from pathlib import Path
import re
cfg = Path("/home/kg9ni/linbpq/bpq32.cfg")
text = cfg.read_text()
pat = re.compile(
    r"(PORTNUM=3\b.*?^\s*ADDR\s+)127\.0\.0\.1\s+19300(\b)",
    re.MULTILINE | re.DOTALL,
)
new, n = pat.subn(r"\g<1>127.0.0.1 9300\2", text, count=1)
if n != 1:
    raise SystemExit(f"expected to rewrite exactly 1 PORT3 ADDR 19300→9300, got {n}")
cfg.write_text(new)
print("Rewrote PORT 3 ADDR → 127.0.0.1 9300 (stock)")
PY
