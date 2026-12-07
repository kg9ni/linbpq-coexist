# Design — HF scan coexist with RadioPost (VARA driver)

## Trial result — patch 0001 superseded (2026-12, on air)

**Hypothesis:** Treat every host `BUSY ON` like `PENDING` (`ConnectPending = 6`) so
RadioPost control-API traffic (which Aether docs describe as `BUSY`/`PTT`, not
`PENDING`) would park the dial across TX gaps.

**What we saw:** With `build/linbpq64-coexist` (0001 only), Aether still emitted
**many short `BUSY ON` / `BUSY OFF` blips** from its **energy / channel-busy detector**
on a normal band — not only during a RadioPost session. Each `BUSY ON` **reset**
`ConnectPending` to 6, so the scan counter never reached zero and **the dial did not
step** for long stretches. That is the opposite of “scan when clear, park when
RadioPost needs the radio.”

**Lesson:** On Aether, `BUSY ON`/`OFF` is **channel energy**, not “this station has a
lease or session.” During a control client’s **own** session, Aether intentionally
keeps the host on `BUSY OFF` while turn-taking (see Aether `host-interfaces.md` §4) so
DCD-honouring hosts are not stuck; gaps between bursts are bridged by **`PTT ON`/`OFF`**
and (for intentional holds) **`PENDING` / `CANCELPENDING`**, not raw busy lines.

**Operational note:** Stop the 0001 trial binary when done (`bin/run-trial.sh stop`) so
the node returns to stock scan behavior until a v2 build is proven.

## Proposed v2 (linbpq side)

| Signal | Who sends it | Meaning for scan | Use for RadioPost coexist? |
| --- | --- | --- | --- |
| `PENDING` / `CANCELPENDING` | Aether when `host.scans=true` (inbound call) or `radio.hold` / `radio.release` (lease) | `ConnectPending` refreshed / cleared — **designed scan lock** | **Yes — primary** for client outbound (lease stack) and any path that can call `radio.hold` |
| `PTT ON` / `PTT OFF` | Modem whenever it keys (including RadioPost TX) | Stock: keys radio if `PTT FLRIG`; scan hold while `CDBusy` only — **gaps** between bursts if busy detector is OFF | **Yes — v2 patch 0002** sets `PTTState` (missing in stock VARA.c) and refreshes `ConnectPending` on PTT edges to bridge gaps **without** locking on noise |
| `BUSY ON` / `OFF` | Aether busy detector (energy) | Stock: hold scan **only while** `CDBusy` set; clears on `BUSY OFF` | **No** for unconditional `ConnectPending` (0001) — too noisy on air |
| `CONNECTED` / `DISCONNECTED` | Host session lines for **this** program’s calls | BPQ session + INTERLOCK when ATTACHed | **Partial** — linbpq often never sees Gateway/other-callsign sessions as a host `CONNECTED` |
| `CONNECTING` | VARA driver internal to linbpq **outbound** `CONNECT` | Not sent for control-API RadioPost | **No** for coexist |
| Tune `radio.busy_threshold_db` | Operator / Aether UI | Fewer false `channel_busy` / busy hints | Helps **before TX**, does **not** replace scan-lock policy |

**Recommended stack for KG9NI (plain language):**

1. **Keep Aether `radio.hold` → `PENDING`** for RadioPost **client** outbound (already
   proved in quiet window). Keep the INTERLOCK watcher (`ATT` Aether port while hold).
2. **Revert patch 0001** on the running node (stock `linbpq64` or trial stop).
3. **Next linbpq experiment:** build with **`0002-vara-ptt-bridge-connectpending.patch`**
   only (PTT bridges gaps; no BUSY→ConnectPending). Prove outbound + Gateway with scan
   **still stepping** on a quiet band between sessions.
4. **Gateway “always listening”** still needs either **hold for the Listening window**
   (sidecar or adapter), or an Aether product signal that means “I have a control
   session” — not energy `BUSY` alone.

Patch files: [patches/README.md](patches/README.md).

## Gold standard — Data2G channel access (contrast with Aether)

Ernie’s steer: **Data2G** (KC2G / Ragtime stack) is the best reference for what
`BUSY` and `PENDING` are *for*, because the modem separates **“someone is on the
air with structure”** from **“this connect might be for us — hold scan.”**

From ragtime [`DATA2G.md`](/home/kg9ni/ragtime/docs/DATA2G.md) **Channel access** and the native engine:

| Line | Data2G meaning | Why linbpq should treat it differently |
| --- | --- | --- |
| **`PENDING`** | Raised when a received header **might be a CONNECT to one of our calls** (`--pending` mode: FSK/OFDM/all). Held until the burst body is read or times out; then **`CONNECTED`** or **`CANCELPENDING`**. | **Scan lock** — same job as VARA/Aether inbound `PENDING` and Aether `radio.hold`. Intentional, bursty, tied to **protocol**, not every rumble on the band. |
| **`CANCELPENDING`** | Heard call was not for us (hash miss, wrong body, etc.). | Clears scan lock. |
| **`BUSY ON` / `OFF`** | **Channel access:** hold while a burst is **actually being received** — pilots coherent or in-band energy **≥ ~3 dB** over noise (`receiver.hpp` `ON_AIR_DB`); optional **mid-burst sense** for a Data2G burst whose start was missed, releasing **~2–3 s** after the signal ends. Not “RF floor wiggled.” | Stock linbpq already holds scan **only while** `CDBusy` is set. **Wrong** to also set `ConnectPending=6` on every `BUSY ON` (would still fire often on real traffic). Data2G uses BUSY to **defer TX**, not to replace `PENDING` for scanners. |

Data2G’s own docs ([`pending-header.md`](/home/kg9ni/src/Data2G/docs/pending-header.md)) explain why guessing `PENDING` from weak cues wastes scan time — exactly what patch **0001** accidentally did by equating **all** Aether `BUSY` blips with **PENDING**.

**Aether today (why 0001 failed on air):**

- Host `BUSY` follows a **level-based busy detector** (`busy_threshold_db`, ADR-0078-style metrics), not Data2G’s pilot/3 dB burst hold.
- On a live HF band that produces **frequent short `BUSY ON`/`OFF`** even when no RadioPost session is up.
- Patch 0001 refreshed **`ConnectPending=6` on every `BUSY ON`**, so the scan timer **never counted down** — dial stuck.

**Implication for coexist:** Do **not** copy “BUSY → ConnectPending” from the mistaken 0001 model. Prefer **(1)** Aether **`radio.hold` → `PENDING`** where the app can ask; **(2)** linbpq **PTT bridging (0002)** for gaps between modem TX bursts; **(3)** optional future Aether work to emit **session-scoped** holds (lease / listening) like Data2G’s discriminating `PENDING`, rather than flappy energy `BUSY`.

**2026-12-07 field note — stock `CDBusy` still parks scan:** Even without 0001, case-6
scan permission holds the dial while `BusyFlags & CDBusy`. OpenNMS/Data2G energy BUSY
on a shared INTERLOCK group freezes the dial on strangers’ traffic. Trial **0006** drops
`CDBusy` from that hold check; UI Busy/BusyHold unchanged; PENDING + PTTState + 0002
ConnectPending still park the dial when the activity is ours.

---

## Original design note — BUSY → ConnectPending (0001, withdrawn)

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

### v2 implementation steps

1. Apply **only** `patches/0002-vara-ptt-bridge-connectpending.patch` to pristine upstream.
2. Rebuild `build/linbpq64-coexist`; quiet-window prove per [PROVE.md](PROVE.md) (scan
   steps on clear band; dial stable across RadioPost TX bursts).
3. Leave 0001 unapplied; document kept as `.superseded` beside 0001 patch file.
