#!/usr/bin/env bash
# Point linbpq PORT 4 Mercury ADDR at the second-door BPQ face (18300).
# Does NOT start/stop linbpq. Backup first.
set -euo pipefail
CFG="${BPQ_CFG:-/home/kg9ni/linbpq/bpq32.cfg}"
TS="$(date -u +%Y%m%dT%H%M%SZ)"
BAK="${CFG}.bak-before-clerk-${TS}"
cp -a "$CFG" "$BAK"
echo "Backup: $BAK"

python3 - <<'PY'
from pathlib import Path
import re
cfg = Path("/home/kg9ni/linbpq/bpq32.cfg")
text = cfg.read_text()
# Only the Mercury PORT 4 block: after PORTNUM=4 ... ADDR 127.0.0.1 8300
pat = re.compile(
    r"(PORTNUM=4\b.*?^\s*ADDR\s+)127\.0\.0\.1\s+8300(\b)",
    re.MULTILINE | re.DOTALL,
)
new, n = pat.subn(r"\g<1>127.0.0.1 18300\2", text, count=1)
if n != 1:
    raise SystemExit(f"expected to rewrite exactly 1 PORT4 ADDR 8300→18300, got {n}")
cfg.write_text(new)
print("Rewrote PORT 4 ADDR → 127.0.0.1 18300")
PY

echo "Next: start clerk, then start linbpq visible."
echo "Rollback: /home/kg9ni/linbpq-coexist/bin/restore-port4-stock.sh $BAK"
# Record latest bak for restore default
echo "$BAK" > /home/kg9ni/linbpq-coexist/logs/port4-clerk-backup.path
