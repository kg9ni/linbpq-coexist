# Proves — BUSY scan lock (quiet windows only)

**Stock binary stays stock.** See [BINARIES.md](BINARIES.md). Trial builds are only
`build/linbpq64-coexist`. Never overwrite `/home/kg9ni/linbpq/linbpq64`.

Ernie must approve any node stop/start. This project prepares the patch and side binary first.

## P0 — Patch applies cleanly

```bash
cd /home/kg9ni/projects/rusty-linbpq
patch -p1 --dry-run < /home/kg9ni/linbpq-coexist/patches/0001-vara-busy-on-refreshes-connectpending.patch
```

Success: dry-run reports success, no rejects.

## P1 — Side build (never touches live stock)

Build into **`/home/kg9ni/linbpq-coexist/build/linbpq64-coexist`** only.  
Do **not** install over `/home/kg9ni/linbpq/linbpq64`.

Success: trial binary exists; `sha256sum -c pristine/live-path.sha256` still OK; live
node still running stock if it was already up.

## P2 — BUSY locks scan (bench)

With the specialized binary running in a quiet window:

1. Confirm RIGCONTROL is scanning on an HF VARA port (e.g. PORT 5 Aether).
2. Induce or observe `BUSY ON` on that port’s host interface (RadioPost activity or modem busy).
3. Success: dial **stops stepping** across short busy/clear flickers (ConnectPending bridge).
4. After busy stays clear past the pending timeout: scan **may resume**.

## P3 — RadioPost Gateway (unattended-shaped)

1. Gateway Listening as `KG9NI-2` on control `8915` (no interim listen-hold sidecar if testing this path).
2. linbpq scanning on PORT 5.
3. Inbound or simulated busy for a Gateway session.
4. Success: dial stays put for the session without Aether `radio.hold`.
5. Compare with RadioPost-gateway PROVE D when a caller exists.

## P4 — RadioPost client outbound (regression)

1. Client lease stack as you use today (`radio.hold` / PENDING).
2. Place or simulate an outbound call.
3. Success: scan still parks (PENDING and/or BUSY); no worse dial fight; INTERLOCK watcher still OK.

## P5 — Another VARA port (extensibility)

Repeat a busy-lock check on Mercury or Data2G **host** busy if you can without stealing the port from needed BPQ traffic — or use a bench modem. Success: same ConnectPending behavior (driver is shared).
