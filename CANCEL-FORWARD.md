# Cancel a stuck forward (Abort)

When a VARA port sits in **BusyHold** or **In Use** during a forward and will
not clear, you can abort that port’s session from the web helper — **no linbpq
restart**.

## Everyday (stock linbpq64) — use the helper page

1. Double-click **Cancel Forward (Abort)** on your Desktop  
   **or** open Firefox/Chrome and go to:  
   `http://127.0.0.1:8080/cancel-forward.html`
2. Find the stuck port (3 OpenNMS, 4 Mercury, 5 Aether, 7/9 Data2G, 8 ION).
3. Click **Abort Session** first.
4. Success looks like: the status line says the Abort was sent, and the port
   window’s Channel State / TNC State leaves the stuck forward within a few
   seconds.

If Abort is not enough, try **Kill + Restart** on that same port (restarts only
that port’s VARA TNC link inside linbpq — still not a full node restart).

If the port window still says **In Use** / **BusyHold** after that, linbpq and the
modem/clerk may be out of sync. That usually needs a **quiet-window linbpq
restart** (do not do that while traffic you care about is moving — ask first).

### Why Mercury got stuck (2026-12-07)

Outbound Port 4 forward to K7EK CALLed for ~5 minutes, then the modem sent
**DISCONNECTED** (no link). Stock linbpq reported `VARA} Failure…` but **left
the port Attached** (“In Use by KG9NI-1”) without telling the node to drop the
session. The clerk cleared its owner and refreshed MYCALL; **REGISTERED** lines
were fanned into the still-open BBS forward. BusyHold then sat until a linbpq
restart.

Prevention in this repo: coexist patch **0004** (`ReportDISC` on connect-fail)
and the clerk no longer fans out **REGISTERED** to faces. Everyday stock still
needs the helper / restart for that class of hang until a trial binary is in use.

The helper file lives at:

- Source in this repo: `station-html/cancel-forward.html`
- Live copy linbpq serves: `/home/kg9ni/linbpq/HTML/cancel-forward.html`

After editing the source, copy it again:

```bash
cp -a /home/kg9ni/linbpq-coexist/station-html/cancel-forward.html \
  /home/kg9ni/linbpq/HTML/cancel-forward.html
```

## Trial binary — Actions menu visible on the port page

Stock linbpq hides the **Actions** menu (`Abort Session` / `Kill TNC`) with an
HTML `hidden` flag. Patch **0003** removes that hide in `linbpq64-coexist` only.

Rebuild (applies 0002 + 0003) per [BUILD.md](BUILD.md). Everyday
`/home/kg9ni/linbpq/linbpq64` stays untouched until you choose a quiet-window
trial swap.
