#!/usr/bin/env bash
# Start or stop the coexist trial binary. Never overwrites stock linbpq64.
set -euo pipefail

ROOT=/home/kg9ni/linbpq-coexist
BPQ_DIR=/home/kg9ni/linbpq
STOCK="$BPQ_DIR/linbpq64"
TRIAL="$ROOT/build/linbpq64-coexist"
LOG="$ROOT/logs/trial-run.log"

usage() {
  echo "Usage: $0 {start|stop|status}"
  exit 1
}

stock_running() {
  pgrep -f "^$STOCK\$| /home/kg9ni/linbpq/linbpq64\$" >/dev/null 2>&1 \
    || pgrep -x linbpq64 >/dev/null 2>&1 \
    || pgrep -f '/home/kg9ni/linbpq/linbpq64' >/dev/null 2>&1
}

trial_running() {
  pgrep -f '/home/kg9ni/linbpq-coexist/build/linbpq64-coexist' >/dev/null 2>&1
}

status() {
  echo "stock path: $STOCK"
  if stock_running; then
    echo "stock: RUNNING (pid $(pgrep -n -f '/home/kg9ni/linbpq/linbpq64'))"
  else
    echo "stock: not running"
  fi
  if trial_running; then
    echo "trial: RUNNING (pid $(pgrep -n -f 'linbpq64-coexist'))"
  else
    echo "trial: not running"
  fi
  sha256sum -c "$ROOT/pristine/live-path.sha256" 2>&1 | sed 's/^/fingerprint: /'
}

cmd="${1:-}"
case "$cmd" in
  status) status; exit 0 ;;
  start|stop) ;;
  *) usage ;;
esac

mkdir -p "$ROOT/logs"

if [[ "$cmd" == start ]]; then
  test -x "$TRIAL" || { echo "Missing trial binary: $TRIAL" >&2; exit 1; }
  # Checksums use paths relative to repo root (see BUILD.md)
  (
    cd "$ROOT"
    sha256sum -c pristine/live-path.sha256
    sha256sum -c build/linbpq64-coexist.sha256
  )

  if trial_running; then
    echo "Trial already running."
    status
    exit 0
  fi

  if stock_running; then
    echo "Stopping stock linbpq64 (quiet-window trial)..."
    pkill -f '/home/kg9ni/linbpq/linbpq64' || true
    for i in $(seq 1 20); do
      stock_running || break
      sleep 0.5
    done
    if stock_running; then
      echo "Stock still running — refuse to start trial beside it." >&2
      exit 1
    fi
    echo "Stock stopped."
  fi

  echo "Starting trial binary from $BPQ_DIR ..."
  (
    cd "$BPQ_DIR"
    nohup "$TRIAL" >>"$LOG" 2>&1 &
    echo $! >"$ROOT/logs/trial.pid"
  )
  sleep 1
  if trial_running; then
    echo "Trial running: pid $(pgrep -n -f 'linbpq64-coexist')"
    echo "Log: $LOG"
  else
    echo "Trial did not stay up — see $LOG" >&2
    tail -n 40 "$LOG" >&2 || true
    exit 1
  fi
  status
  exit 0
fi

# stop → restore stock
if trial_running; then
  echo "Stopping trial binary..."
  pkill -f '/home/kg9ni/linbpq-coexist/build/linbpq64-coexist' || true
  for i in $(seq 1 20); do
    trial_running || break
    sleep 0.5
  done
  if trial_running; then
    echo "Trial still running — not starting stock yet." >&2
    exit 1
  fi
fi

if stock_running; then
  echo "Stock already running."
  status
  exit 0
fi

echo "Starting stock linbpq64..."
(
  cd "$BPQ_DIR"
  nohup "$STOCK" >>"$ROOT/logs/stock-restart.log" 2>&1 &
)
sleep 1
if stock_running; then
  echo "Stock running: pid $(pgrep -n -f '/home/kg9ni/linbpq/linbpq64')"
else
  echo "Stock did not stay up — see $ROOT/logs/stock-restart.log" >&2
  tail -n 40 "$ROOT/logs/stock-restart.log" >&2 || true
  exit 1
fi
sha256sum -c "$ROOT/pristine/live-path.sha256"
status
