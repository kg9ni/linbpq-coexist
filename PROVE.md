# Proves — PTT scan bridge (quiet windows only)

**Stock binary stays stock.** See [BINARIES.md](BINARIES.md). Trial builds are only
`build/linbpq64-coexist`. Never overwrite `/home/kg9ni/linbpq/linbpq64`.

Ernie must approve any node stop/start. This project prepares the patch and side binary first.

**Active trial:** patch **0002** (PTT→`ConnectPending` / `PTTState`). Patch **0001**
(BUSY→scan lock) is superseded — see [DESIGN.md](DESIGN.md).

## P0 — Patch applies cleanly

```bash
cd /home/kg9ni/projects/rusty-linbpq
patch -p1 --dry-run < /home/kg9ni/linbpq-coexist/patches/0002-vara-ptt-bridge-connectpending.patch
```

Success: dry-run reports success, no rejects.

## P1 — Side build (never touches live stock)

Build into **`/home/kg9ni/linbpq-coexist/build/linbpq64-coexist`** only (see [BUILD.md](BUILD.md)).  
Apply **0002 only** — not 0001. Do **not** install over `/home/kg9ni/linbpq/linbpq64`.

Success: trial binary exists; `sha256sum -c pristine/live-path.sha256` still OK.

## P2 — Quiet band still scans (regression vs 0001)

Plain steps: [QUIET-WINDOW.md](QUIET-WINDOW.md). Helper: `bin/run-trial.sh start|stop|status`.

With the **0002** trial binary running:

1. Confirm RIGCONTROL is scanning on an HF VARA port (e.g. PORT 5 Aether).
2. Observe normal band **BUSY ON** / **BUSY OFF** energy blips in NodeDebuglog.
3. Success: **no** `BUSY ON (scan lock ConnectPending=6)` lines; dial **still steps** when quiet.
4. (Status 2026-12-06: **PASSED** — dial steps; no BUSY scan-lock pin. Stock restored after check.)

## P3 — PTT parks dial between bursts (main prove)

**Status 2026-12-06: PENDING** — quiet band / little HF traffic; needs a real
TX or session window with PTT ON/OFF before we can judge the bridge.

1. Confirm dial is stepping while quiet.
2. Ernie starts a **short outbound** that keys PTT (RadioPost client send, or any
   brief TX that logs `PTT ON` / `PTT OFF`).
3. Success: dial **stops stepping** across short gaps between TX bursts.
4. After TX ends and the pending countdown expires: scan **may resume**.

## P4 — RadioPost Gateway (unattended-shaped)

1. Gateway Listening as `KG9NI-2` on control `8915` (no interim listen-hold sidecar if testing this path).
2. linbpq scanning on PORT 5.
3. Inbound or simulated session that keys PTT.
4. Success: dial stays put for the keyed session without relying on energy BUSY alone.
5. Compare with RadioPost-gateway PROVE D when a caller exists.
   Note: always-on Gateway Listening may still need a hold helper until a session-scoped signal exists.

## P5 — RadioPost client outbound (regression)

1. Client lease stack as you use today (`radio.hold` / PENDING).
2. Place or simulate an outbound call.
3. Success: scan still parks (PENDING and/or PTT bridge); no worse dial fight; INTERLOCK watcher still OK.

## P6 — Another VARA port (extensibility)

Repeat a PTT-bridge check on Mercury or Data2G **host** if you can without stealing the port from needed BPQ traffic — or use a bench modem. Success: same ConnectPending behavior (driver is shared).
