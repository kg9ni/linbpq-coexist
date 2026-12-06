#!/usr/bin/env bash
# Point linbpq PORT 3 OpenNMS/VARA ADDR at the second-door BPQ face (19300).
set -euo pipefail
CFG="${BPQ_CFG:-/home/kg9ni/linbpq/bpq32.cfg}"
TS="$(date -u +%Y%m%dT%H%M%SZ)"
BAK="${CFG}.bak-before-clerk-port3-${TS}"
mkdir -p /home/kg9ni/linbpq-coexist/logs
cp -a "$CFG" "$BAK"
echo "Backup: $BAK"

python3 - <<'PY'
from pathlib import Path
import re
cfg = Path("/home/kg9ni/linbpq/bpq32.cfg")
text = cfg.read_text()
pat = re.compile(
    r"(PORTNUM=3\b.*?^\s*ADDR\s+)127\.0\.0\.1\s+9300(\b)",
    re.MULTILINE | re.DOTALL,
)
new, n = pat.subn(r"\g<1>127.0.0.1 19300\2", text, count=1)
if n != 1:
    raise SystemExit(f"expected to rewrite exactly 1 PORT3 ADDR 9300→19300, got {n}")
cfg.write_text(new)
print("Rewrote PORT 3 ADDR → 127.0.0.1 19300")
PY

echo "$BAK" > /home/kg9ni/linbpq-coexist/logs/port3-clerk-backup.path
echo "Next: free :9300, start clerk opennms, restart linbpq visible."
echo "Rollback: /home/kg9ni/linbpq-coexist/bin/restore-port3-stock.sh"
