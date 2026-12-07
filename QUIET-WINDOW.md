# Quiet-window trial — patch 0002 (PTT bridge)

We built a **trial copy** of linbpq with one small change:
when the modem keys the radio (**PTT ON** / **PTT OFF**), the dial should
**pause stepping** for a short while so it does not jump between TX bursts.
Band-noise **BUSY ON** alone should **not** freeze the dial (that was trial 0001,
which we withdrew).

Your everyday copy at `/home/kg9ni/linbpq/linbpq64` stays untouched.
This trial only runs the separate file `build/linbpq64-coexist`.

## What “quiet window” means

A short stretch with **no important traffic** on the node (no BBS session
you care about, no HF connect in progress). We briefly stop everyday linbpq,
start the trial copy, watch the dial, then put everyday linbpq back.

## Current status (2026-12-07)

- Stock fingerprint: still OK (`pristine/live-path.sha256`).
- **Trial running** (`bin/run-trial.sh start`): `linbpq64-coexist` with
  **0002–0006** (PENDING visible; scan ignores energy BUSY). Everyday stock untouched.
- Quiet-band check (**P2**, 2026-12-06): **PASSED** under 0002 — dial **steps** when quiet.
  Re-prove after **0006**: dial should keep stepping through OpenNMS/Data2G **BUSY ON/OFF**
  flaps unless PENDING / PTT / a live session holds it.
- PTT mid-session prove (**P3**): **PENDING** until a real TX / session window.
- To restore stock: `bin/run-trial.sh stop`.

## Before the swap (one-time after each rebuild)

Grant the trial binary the same network privileges everyday linbpq uses.
In a terminal, type:

```bash
sudo setcap "CAP_NET_ADMIN=ep CAP_NET_RAW=ep CAP_NET_BIND_SERVICE=ep" \
  /home/kg9ni/linbpq-coexist/build/linbpq64-coexist
```

1. Enter your password when asked.
2. Success looks like: the command finishes with no error.
3. Check with:

```bash
getcap /home/kg9ni/linbpq-coexist/build/linbpq64-coexist
```

You should see the three `CAP_NET_…` words listed.

## Pause the interim Gateway hold (so the dial can move)

Right now the Gateway “listen hold” helper parks the dial whenever Gateway
is Listening. That hides the PTT test. For this trial:

1. In RadioPost Gateway, click **Stop** (or close the answering window) so it is not Listening.
2. Or stop the helper:

```bash
pkill -f watch_gateway_hold.py || true
```

Leave the client lease helpers alone unless Ernie asks otherwise.

## Visible terminal (always)

linbpq of any flavor (stock or trial) must run in a **visible** terminal
window so you can see status/log lines — the same way you normally start
it from the command line. `bin/run-trial.sh` opens a new **xfce4-terminal**
for start and for restore-on-stop. Do **not** background with `nohup`
(that hides the window). Before each new launch it **closes** leftover
windows titled **linbpq stock** / **linbpq trial (coexist)** so dead ones
do not pile up.

## Swap to the trial binary

```bash
/home/kg9ni/linbpq-coexist/bin/run-trial.sh start
```

Success: a new terminal titled **linbpq trial (coexist)** appears with the
usual status lines, stock has stopped, and `ps` shows `linbpq64-coexist`.
## What to watch (the PTT prove)

1. Confirm FLRig / the radio **is scanning** again (dial stepping) while quiet.
2. Start a **short outbound** that actually keys the radio (PTT) — for example a
   brief RadioPost client send on PORT 5 / Aether, or any short VARA TX that
   produces **PTT ON** / **PTT OFF** in the node debug log.
3. Success while keyed / between short bursts: the dial **stops stepping**
   (PTT bridge holds `ConnectPending`).
4. After TX ends and the short hold expires, the dial **may** start stepping again.
5. Band noise that only shows **BUSY ON** / **BUSY OFF** (no PTT) should **not**
   freeze the dial for long stretches.

## Put everyday linbpq back

```bash
/home/kg9ni/linbpq-coexist/bin/run-trial.sh stop
```

Success: a new terminal titled **linbpq stock** appears with the usual
status lines, stock `/home/kg9ni/linbpq/linbpq64` is running again, and:
```bash
sha256sum -c /home/kg9ni/linbpq-coexist/pristine/live-path.sha256
```

still says OK.
