# linbpq-coexist (KG9NI OptiPlex)

Local project to make **linbpq’s HF scan** cooperate with **RadioPost** (client and
Gateway) on a shared radio — by specializing the **VARA modem driver**, not by
abandoning either stack.

**Hard ops rules:**

- Do not restart, stop, or reconnect live linbpq, aetherd, or other modems while traffic
  may be active unless Ernie explicitly asks.
- **Always keep an unmodified stock `linbpq64`.** Everyday operation uses
  `/home/kg9ni/linbpq/linbpq64`. Coexist builds go only to `build/linbpq64-coexist` and
  must **never** overwrite the live stock path. See [BINARIES.md](BINARIES.md).
- **Always a visible terminal.** Stock or trial linbpq must run in an open
  window (xfce4-terminal) so status/log lines stay on screen — never
  background with `nohup`. `bin/run-trial.sh` opens that window on start and
  when restoring stock on stop.

## VARA second door (desk-clerk)

One-plug modems (Mercury, Data2G, …) cannot dual-wait like Aether. This repo now includes
a **station second-door clerk**: linbpq and RadioPost both attach to local faces; the clerk
owns the real modem. Design: [SECOND-DOOR.md](SECOND-DOOR.md). Prove:
[PROVE-SECOND-DOOR.md](PROVE-SECOND-DOOR.md). Trial wiring: [clerk/TRIAL-WIRING.md](clerk/TRIAL-WIRING.md).

```bash
/home/kg9ni/linbpq-coexist/bin/start-vara-second-door.sh mercury   # visible terminal
/home/kg9ni/linbpq-coexist/bin/prove-second-door-dual-attach.sh mercury
```

Profiles for Data2G / OpenNMS / ION: [clerk/profiles.json](clerk/profiles.json).

Stuck forward / BusyHold on a VARA port: abort from the web helper (stock, no
restart) — [CANCEL-FORWARD.md](CANCEL-FORWARD.md) →
`http://127.0.0.1:8080/cancel-forward.html`. Trial patch **0003** also unhides
the Actions menu on `linbpq64-coexist` port pages.

## Why this project (separate from RadioPost-gateway)

| Project | Focus |
| --- | --- |
| `RadioPost-gateway` | Gateway setup, target model, interim Aether lease sidecars |
| **`linbpq-coexist`** | Local linbpq/VARA behavior: park scan when the modem says busy |

Gateway target ([TARGET.md](/home/kg9ni/RadioPost-gateway/TARGET.md)): always-on Gateway
Listening + always-scanning linbpq; hold only when RadioPost traffic needs the radio.
Aether early-`radio.hold` is one unlock. **This project is the linbpq half:** extend
VARA scan-lock so **`PTT ON`/`OFF`** can bridge TX gaps (patch v2), while **`PENDING`**
(from inbound calls or `radio.hold`) stays the intentional lock. Unconditional
**`BUSY ON`** scan lock (trial patch 0001) was **withdrawn** — see [DESIGN.md](DESIGN.md).

## Extensibility (not Aether-only)

On this station, PORT 4 Mercury, PORT 5 Aether, PORT 7/9 Data2G all use linbpq’s
**`DRIVER=VARA`**. The change belongs in [`VARA.c`](../projects/rusty-linbpq/upstream/VARA.c)
so **any** VARA-style host (Aether, Mercury, Data2G, classic VARA) that emits
`PENDING` and (proposed) `PTT`-bridged `ConnectPending` share one driver rule across ports.
Energy `BUSY` alone is not enough on Aether.

Aether-only sidecars stay interim. A VARA-driver scan lock is the longer-term linbpq side.

## Source of truth for the C code

Reference tree (do not confuse with the live node binary):

- `/home/kg9ni/projects/rusty-linbpq/upstream/` — G8BPQ linbpq sources (GPL-3)
- Live node: `/home/kg9ni/linbpq/` (config + running `linbpq64`)

Patches in this repo target the **rusty-linbpq upstream** copy first.

## Docs

| Doc | What |
| --- | --- |
| [BINARIES.md](BINARIES.md) | Stock vs coexist paths; never overwrite live |
| [VERSIONS.md](VERSIONS.md) | Freshness baseline before rebuilds |
| [BUILD.md](BUILD.md) | Isolated rebuild steps → `build/linbpq64-coexist` |
| [DESIGN.md](DESIGN.md) | BUSY→scan-lock design, ripples, non-goals |
| [PROVE.md](PROVE.md) | Quiet-window proves (trial binary only) |
| [QUIET-WINDOW.md](QUIET-WINDOW.md) | Plain-language trial swap steps |
| [RELATIONSHIP.md](RELATIONSHIP.md) | RadioPost client lease + Gateway + this change |
| [patches/](patches/) | Proposed diffs (not applied to live node by default) |

## Status

- Design + **patch 0002** (PTT bridge): applied in isolated `work/upstream-build/` only  
- Patch **0001** (BUSY scan lock): **superseded** after on-air trial  
- Pristine fingerprint of stock `linbpq64`: under `pristine/` — still matches live file  
- Live stock **file**: **untouched**; trial swap via `bin/run-trial.sh`  
- Coexist trial binary: **rebuilt 2026-12-06 with 0002** → `build/linbpq64-coexist` (**running** for PTT prove)

## Keeping git tidy

Commit here after patch, doc, or fingerprint changes. Do **not** commit into
`rusty-linbpq/upstream` for this work — the patch file in `patches/` is the
source of truth. `work/` and the trial binary stay untracked (see `.gitignore`).