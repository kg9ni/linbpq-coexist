#!/usr/bin/env bash
# Point linbpq PORT 9 Data2G beta1 ADDR at the second-door BPQ face (19200).
# Does NOT start/stop linbpq. Backup first. Use only with clerk profile data2g-beta1.
set -euo pipefail
CFG="${BPQ_CFG:-/home/kg9ni/linbpq/bpq32.cfg}"
TS="$(date -u +%Y%m%dT%H%M%SZ)"
BAK="${CFG}.bak-before-clerk-port9-${TS}"
mkdir -p /home/kg9ni/linbpq-coexist/logs
cp -a "$CFG" "$BAK"
echo "Backup: $BAK"

python3 - <<'PY'
from pathlib import Path
import re
cfg = Path("/home/kg9ni/linbpq/bpq32.cfg")
text = cfg.read_text()
pat = re.compile(
    r"(PORTNUM=9\b.*?^\s*ADDR\s+)127\.0\.0\.1\s+9200(\b)",
    re.MULTILINE | re.DOTALL,
)
new, n = pat.subn(r"\g<1>127.0.0.1 19200\2", text, count=1)
if n != 1:
    raise SystemExit(f"expected to rewrite exactly 1 PORT9 ADDR 9200→19200, got {n}")
cfg.write_text(new)
print("Rewrote PORT 9 ADDR → 127.0.0.1 19200")
PY

echo "$BAK" > /home/kg9ni/linbpq-coexist/logs/port9-clerk-backup.path
echo "Next: free :9200, start clerk data2g-beta1, restart linbpq visible."
echo "Rollback: /home/kg9ni/linbpq-coexist/bin/restore-port9-stock.sh"
