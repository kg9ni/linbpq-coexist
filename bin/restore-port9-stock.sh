#!/usr/bin/env bash
# Restore PORT 9 ADDR to stock Data2G beta1 :9200 (or from recorded backup).
set -euo pipefail
CFG="${BPQ_CFG:-/home/kg9ni/linbpq/bpq32.cfg}"
PATHFILE=/home/kg9ni/linbpq-coexist/logs/port9-clerk-backup.path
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
    r"(PORTNUM=9\b.*?^\s*ADDR\s+)127\.0\.0\.1\s+19200(\b)",
    re.MULTILINE | re.DOTALL,
)
new, n = pat.subn(r"\g<1>127.0.0.1 9200\2", text, count=1)
if n != 1:
    raise SystemExit(f"expected to rewrite exactly 1 PORT9 ADDR 19200→9200, got {n}")
cfg.write_text(new)
print("Rewrote PORT 9 ADDR → 127.0.0.1 9200 (stock)")
PY
