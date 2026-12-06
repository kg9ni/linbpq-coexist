#!/usr/bin/env bash
# Start or stop the coexist trial binary. Never overwrites stock linbpq64.
# Always opens linbpq in a visible xfce4-terminal (never nohup / headless).
set -euo pipefail

ROOT=/home/kg9ni/linbpq-coexist
BPQ_DIR=/home/kg9ni/linbpq
STOCK="$BPQ_DIR/linbpq64"
TRIAL="$ROOT/build/linbpq64-coexist"
TERM_BIN="${TERM_BIN:-xfce4-terminal}"
DISPLAY_VAL="${DISPLAY:-:0.0}"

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

# Open linbpq in a new visible terminal; hold open after exit so crash text stays.
launch_in_terminal() {
  local title="$1"
  local binary="$2"
  local cmd

  if ! command -v "$TERM_BIN" >/dev/null 2>&1; then
    echo "Need $TERM_BIN for a visible linbpq window (station default)." >&2
    exit 1
  fi

  # Run from BPQ_DIR; keep the window after exit so Ernie can read crash text.
  # Prefer --hold; also pause on Enter as a second safety net.
  cmd=$(printf 'cd %q && %q; echo; read -r -p "linbpq exited — press Enter to close… " _' \
    "$BPQ_DIR" "$binary")

  DISPLAY="$DISPLAY_VAL" "$TERM_BIN" \
    --title="$title" \
    --working-directory="$BPQ_DIR" \
    --hold \
    -e "bash -lc $(printf '%q' "$cmd")" &
  disown || true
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

  echo "Starting trial binary in a visible terminal from $BPQ_DIR ..."
  launch_in_terminal "linbpq trial (coexist)" "$TRIAL"
  sleep 1
  if trial_running; then
    echo "Trial running: pid $(pgrep -n -f 'linbpq64-coexist')"
    echo "Watch the xfce4-terminal window titled: linbpq trial (coexist)"
  else
    echo "Trial did not stay up — check the terminal window (held open on exit)." >&2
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

echo "Starting stock linbpq64 in a visible terminal..."
launch_in_terminal "linbpq stock" "$STOCK"
sleep 1
if stock_running; then
  echo "Stock running: pid $(pgrep -n -f '/home/kg9ni/linbpq/linbpq64')"
  echo "Watch the xfce4-terminal window titled: linbpq stock"
else
  echo "Stock did not stay up — check the terminal window (held open on exit)." >&2
  exit 1
fi
sha256sum -c "$ROOT/pristine/live-path.sha256"
status
