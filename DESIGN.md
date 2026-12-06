# Design — BUSY pauses HF scan (all VARA-driver ports)

## Problem

linbpq steps FLRig (`RIGCONTROL`) while attached to VARA-style modems. For **host-path**
inbound, Aether (and similar) send **`PENDING`**, and the VARA driver sets
`ConnectPending` so the scan must not change frequency.

A **control-API** program (RadioPost client / Gateway) does **not** drive that PENDING
path. Aether’s own linbpq guide states that those sessions reach linbpq as
**`BUSY ON` / `PTT ON` / `PTT OFF`**, and **scan does not treat BUSY as a scan lock**.
With `PTT FLRIG`, each TX may hold a step, then the dial moves again between bursts —
fatal for unattended RadioPost beside an always-scanning node.

## Goal

When **any** `DRIVER=VARA` port reports **`BUSY ON`**, park RIGCONTROL scan the same
way **`PENDING`** does (refresh `ConnectPending`), so:

1. linbpq can keep scanning while the channel is clear.
2. When the modem says busy (RadioPost session, or other VARA busy), the dial stays put.
3. When busy clears (and the pending lock times out), scan may resume.
4. **No Aether-only special case** — Mercury / Data2G / Aether / VARA HF share one driver.

## Why VARA.c (not an APPLICATION, not Gateway-only)

| Approach | Verdict |
| --- | --- |
| BPQ APPLICATION “recognize RadioPost” | Wrong layer; control-API sessions often never enter BPQ routing |
| Aether `radio.hold` early | Good product ask; not under our linbpq fork |
| Gateway interim listen-hold sidecar | Parks scan for whole Listening window; Aether-specific |
| **VARA driver: BUSY → ConnectPending** | Uses signals every VARA port already receives |

## Mechanism (proposed)

In `ProcessLine` for the VARA command TCP stream
([rusty-linbpq/upstream/VARA.c](/home/kg9ni/projects/rusty-linbpq/upstream/VARA.c)):

**Today**

- `BUSY ON` → set `CDBusy`, BusyHold timer, UI — **no** `ConnectPending`
- `PENDING` → `ConnectPending = 6` (scan intervals)
- Scan permission (`case 6`, request): already refuses a step if `CDBusy` **or**
  `ConnectPending` — but `CDBusy` clears on `BUSY OFF` between TX bursts, so the dial
  can move; `ConnectPending` bridges gaps until it counts down

**Change**

- On `BUSY ON`: keep existing busy handling, **and** set `ConnectPending = 6`
  (same as `PENDING`) so brief `BUSY OFF` gaps do not release the scan immediately
- On `BUSY OFF`: keep existing busy-off handling; **do not** clear `ConnectPending`
  here (let the existing scan-interval countdown expire), matching how PENDING is
  cleared by `CANCELPENDING` / timeouts rather than by a busy edge alone
- Optional later: config knob `BUSYSCANLOCK` (default on) if a port must opt out

Debug: log when BUSY refreshes ConnectPending (modem debug), so proves are readable.

## Extensibility

```text
linbpq RIGCONTROL
    └─ each DRIVER=VARA port (Mercury, Aether, Data2G, …)
           └─ host TCP: BUSY ON/OFF, PENDING, PTT, …
                  └─ one shared rule: busy/pending ⇒ don't step dial
```

RadioPost on Aether control still uses the Aether **host** door that linbpq holds; BUSY
from that host session is what we key on. If Mercury/Data2G later grow a second door,
the same VARA busy/pending rules remain the linbpq half of coexistence.

**Not solved by this alone:** exclusive TNC take-turns (RadioPost adapter steals Mercury
`:8300` from linbpq). Scan lock helps **shared** host attachments; it does not create a
second door.

## Ripple effects — RadioPost client lease stack

| Piece | Effect of BUSY→scan-lock |
| --- | --- |
| Client `radio.hold` → host `PENDING` | Still works; may **overlap** with BUSY lock (redundant, OK) |
| INTERLOCK watcher (`ATTACH` PORT 5 while hold) | Still needed: PENDING/BUSY park **scan**, not BPQ INTERLOCK sessions |
| Lease adapter listen-hold (`:8615`) | Less critical for dial fight on outbound if BUSY/PENDING park scan; still useful for explicit lease UX |
| Gateway interim listen-sidecar | May become optional for dial stability on Aether if BUSY tracks Gateway sessions well enough — **must prove on air** |
| Unattended dual-waiter target | Much closer **if** Aether asserts BUSY for the whole Gateway session (or often enough to refresh ConnectPending) |

**Risk:** if Aether only pulses BUSY for energy detect and goes quiet mid-session for longer
than ~6 scan intervals, scan could resume early. Prove and, if needed, raise the counter
or add a sticky “busy scan lock” cleared only after extended clear time.

## Non-goals

- Rewriting linbpq in Rust (that is `rusty-linbpq` long-term)
- Changing `bpq32.cfg` APPLICATION table for RadioPost
- Auto-restarting the live node from tooling
- Claiming Mercury/Data2G can share with RadioPost without a second door

## Implementation steps (careful)

1. Draft patch against `rusty-linbpq/upstream/VARA.c` (this repo’s `patches/`).
2. Build **`build/linbpq64-coexist` only** — never overwrite `/home/kg9ni/linbpq/linbpq64`
   ([BINARIES.md](BINARIES.md)). Keep pristine fingerprint under `pristine/`.
3. Quiet-window trial of the coexist binary + [PROVE.md](PROVE.md); return to stock afterward.
4. Watch RadioPost client outbound + Gateway Listening with scan; adjust if BUSY too short.
5. Cross-link results into RadioPost-gateway / station-kg9ni notes.
