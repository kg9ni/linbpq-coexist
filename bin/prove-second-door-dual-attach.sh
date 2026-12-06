#!/usr/bin/env bash
# Dual-attach prove: clerk owns Mercury; two VARA cmd clients stay up without kickoff.
# Requires: Mercury listening; linbpq NOT holding :8300 (stop linbpq first or use trial ADDR).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PROFILE="${1:-mercury}"
LOG="${ROOT}/logs/second-door-prove.log"
mkdir -p "$ROOT/logs"

if ss -tnp 2>/dev/null | grep 8300 | grep -q linbpq; then
  echo "FAIL: linbpq still holds Mercury :8300 — stop linbpq (visible window) first." >&2
  ss -tnp | grep 8300 || true
  exit 1
fi

if ! ss -lntp 2>/dev/null | grep -q ':8300'; then
  echo "FAIL: Mercury not listening on 8300" >&2
  exit 1
fi

# Free leftover clerk faces
pkill -f 'vara_second_door.py --profile' 2>/dev/null || true
sleep 1

echo "Starting clerk ($PROFILE) …" | tee "$LOG"
python3 "$ROOT/clerk/vara_second_door.py" --profile "$PROFILE" -v >>"$LOG" 2>&1 &
CLERK_PID=$!
echo "clerk_pid=$CLERK_PID" | tee -a "$LOG"
cleanup() {
  kill "$CLERK_PID" 2>/dev/null || true
  wait "$CLERK_PID" 2>/dev/null || true
}
trap cleanup EXIT

# Wait for faces
for i in $(seq 1 30); do
  if ss -lntp 2>/dev/null | grep -q ':18300' && ss -lntp 2>/dev/null | grep -q ':28300'; then
    break
  fi
  sleep 0.2
done
ss -lntp | grep -E '18300|28300|18301|28301' | tee -a "$LOG"

python3 - <<'PY' | tee -a "$LOG"
import socket, time, sys

def talk(port, label, seconds=8):
    s = socket.create_connection(("127.0.0.1", port), timeout=5)
    s.settimeout(1.0)
    def send(line):
        s.sendall((line + "\r\n").encode())
        print(f"{label} → {line}")
    def recv_some():
        try:
            data = s.recv(4096)
            if data:
                print(f"{label} ← {data.decode('utf-8','replace').rstrip()}")
        except socket.timeout:
            pass
    send("VERSION")
    time.sleep(0.5); recv_some()
    send("LISTEN ON")
    time.sleep(0.5); recv_some()
    # Hold the socket open
    end = time.time() + seconds
    while time.time() < end:
        time.sleep(0.5)
        recv_some()
        # peer still connected?
        try:
            s.getpeername()
        except OSError:
            print(f"FAIL: {label} socket died")
            sys.exit(1)
    print(f"PASS: {label} stayed up {seconds}s on :{port}")
    send("LISTEN OFF")
    time.sleep(0.3); recv_some()
    s.close()

import threading
err = []

def run(port, label):
    try:
        talk(port, label, 8)
    except Exception as e:
        err.append(f"{label}: {e}")

t1 = threading.Thread(target=run, args=(18300, "bpq-face"))
t2 = threading.Thread(target=run, args=(28300, "rp-face"))
t1.start(); t2.start()
t1.join(); t2.join()
if err:
    print("FAIL:", err)
    sys.exit(1)
print("PASS: dual-attach — both faces connected 8s without kickoff")
PY

echo "OK — see $LOG"
