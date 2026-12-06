#!/usr/bin/env bash
# Point linbpq PORT 8 ION ADDR at the second-door BPQ face (18700).
set -euo pipefail
CFG="${BPQ_CFG:-/home/kg9ni/linbpq/bpq32.cfg}"
TS="$(date -u +%Y%m%dT%H%M%SZ)"
BAK="${CFG}.bak-before-clerk-port8-${TS}"
mkdir -p /home/kg9ni/linbpq-coexist/logs
cp -a "$CFG" "$BAK"
echo "Backup: $BAK"

python3 - <<'PY'
from pathlib import Path
import re
cfg = Path("/home/kg9ni/linbpq/bpq32.cfg")
text = cfg.read_text()
pat = re.compile(
    r"(PORTNUM=8\b.*?^\s*ADDR\s+)127\.0\.0\.1\s+8700(\b)",
    re.MULTILINE | re.DOTALL,
)
new, n = pat.subn(r"\g<1>127.0.0.1 18700\2", text, count=1)
if n != 1:
    raise SystemExit(f"expected to rewrite exactly 1 PORT8 ADDR 8700→18700, got {n}")
cfg.write_text(new)
print("Rewrote PORT 8 ADDR → 127.0.0.1 18700")
PY

echo "$BAK" > /home/kg9ni/linbpq-coexist/logs/port8-clerk-backup.path
echo "Next: free :8700, start clerk ion, restart linbpq visible."
echo "Rollback: /home/kg9ni/linbpq-coexist/bin/restore-port8-stock.sh"
