# Station selector panel — design (no build yet)

**For:** Ernie (KG9NI) and anyone reusing this station package  
**Date:** 11 Dec 2026 (Africa/Accra)  
**Rules:** Design only. **No Pi changes in this note.** **Never transmit** from the panel.  
**Mockup to open in a browser:** [`stance-selector-mockup.html`](stance-selector-mockup.html) (same folder)

This page is the opening screen on the phone/iPad: pick **one** operating stance, pick a few options, then tap **Apply**. It does not key the radio.

---

## Plain picture

Think of the Pi as a small radio desk that can only run **one main program family at a time**:

| Button on the phone | What that means | Behind the scenes command |
|---------------------|-----------------|---------------------------|
| **1 — LinBPQ** (default) | Packet BBS / node | `station-stance.sh linbpq` |
| **2 — RadioPost** | RadioPost + one modem (Aether or Mercury) | `station-stance.sh radiopost-aether` or `… radiopost-mercury` |
| **3 — Digital apps** | Digi screen over Wi‑Fi (fldigi now; WSJT‑X / JS8 later) | `station-stance.sh digi-fldigi` (later `digi-wsjtx`, `digi-js8call`) |
| **4 — APRS** | Future — button shown disabled | *(not built yet)* |

**Options before Apply** (example):

- **Screen profile** for digi: `phone` · `phone-land` · `ipad` (matches `DIGI_SCREEN` / `apply-screen-profile.sh`)
- **RadioPost modem**: Aether or Mercury
- **Open digi screen after Apply**: yes/no (opens the noVNC bookmark when digi is ready)

Only one stance may own the USB sound card and CAT/PTT path. The scripts already enforce that with `stance.lock` and `active-stance`.

---

## What already exists (do not reinvent)

| Piece | Where (station package) | Role today |
|-------|-------------------------|------------|
| Stance dispatcher | `scripts/station-stance.sh` | Thin router to radiopost / digi helpers |
| Lock + fail-closed | `~/kg9ni5-station-state/stance.lock`, `active-stance` | One switch at a time; LinBPQ is the safe home |
| Digi start / stop | `stances/digi/digi-run.sh`, `digi-stop.sh` | Persistent digi + noVNC; screen profiles |
| Digi URL | `stances/digi/novnc-url.sh` | Bookmark like `http://10.42.0.1:6080/vnc.html?…` |
| Admin page (iPad layout) | `admin/index.html` + `admin/server.py` on **port 9090** | Safari UI; HTTP Basic = LinBPQ web user/password |
| Wi‑Fi AP for phone/iPad | `stances/wifi-ap/` — SSID **KG9NI-5**, Pi at **10.42.0.1** | Phone link while radio is in use |
| Ledger | `docs/ADDITIONS.md` | One row per addition |

**Note for this OptiPlex workspace:** those live files sit in  
`/home/kg9ni/projects/kg9ni-5-rpi-linbpq-station`  
(not inside `linbpq-coexist`). This design doc is checked in here so it is easy to push and review; **implementation should land in the station package** next to `admin/` and `stances/`.

---

## Recommendation: where the page is hosted

### Prefer: extend the existing admin page on port 9090

**Why this fits a Pi 3B+ (1 GB RAM):**

- One process already running: `kg9ni5-admin.service` → stdlib `admin/server.py` (no new Python stack, no Node, no extra daemon).
- Same Safari bookmark Ernie already knows: `http://10.42.0.1:9090/` on the AP (or the Pi’s house IP on home Wi‑Fi).
- Same look (dark green phone/iPad layout) and same Basic auth Ernie already uses.
- Status and Apply can call the **same** `station-stance.sh` the SSH path uses — one truth.

**What changes (later, when building):**

1. New **opening section** (or first screen) on `admin/index.html`: stance buttons + options + Apply.  
2. Small JSON APIs on `admin/server.py`, for example:
   - `GET /api/stance` → current `active-stance`, lock busy?, digi/noVNC up?, short human text  
   - `POST /api/stance` → `{ "stance": "linbpq|radiopost-aether|…", "screen": "ipad|phone|phone-land" }` → runs allow-listed `station-stance.sh` only  
3. Keep today’s modem / boot / panic tools as **advanced** sections below, or behind a “More station tools” fold — so the first screen stays simple.

### Avoid for v1: a second web service

A separate tiny server would mean another port to remember, another boot unit, and more RAM. Only split later if the admin page becomes too heavy or if other hams want a stance-only package with no LinBPQ admin.

**bpq-portal** is a closed workstream — do not resume it for this.

---

## How Apply calls `station-stance.sh` safely

1. **Allow-list only.** The web server never builds a shell string from free text. Allowed values only, e.g.  
   `linbpq` · `radiopost-aether` · `radiopost-mercury` · `digi-fldigi` · (later) `digi-wsjtx` · `digi-js8call` · `idle` / panic path.
2. **One Apply at a time.** If `stance.lock` is held, return a clear “busy — try again” message; do not queue stacked switches.
3. **Timeouts.** Digi/RadioPost switches can take a minute. Show “switching…” and use a long enough server timeout (same order as today’s admin `station-mode` calls). On timeout, tell Ernie to check status / use SSH `station-stance.sh status`.
4. **Pass screen profile as env**, not as a second privileged command:  
   `DIGI_SCREEN=phone-land station-stance.sh digi-fldigi` (or call `digi-run.sh` which already accepts `DIGI_SCREEN`).
5. **Never TX from Apply.** No Call / Listen / Beacon / Enable Tx / Tune. Digi seed keeps `tx_lock` on for dry-run; the panel only starts listeners and GUIs.
6. **Fail closed.** If Apply fails mid-way, prefer restoring **LinBPQ** (same idea as radiopost/digi scripts today), then show the error text on the phone.
7. **Log.** Append Apply results under `~/station-logs/` so a stuck switch is diagnosable without guessing.

---

## Status display (always visible)

Top of the page, refreshed every few seconds and again after Apply:

| Field | Source idea |
|-------|-------------|
| **Current stance** | `active-stance` file (e.g. `linbpq`, `radiopost-aether`, `digi-fldigi`) |
| **Busy?** | Can we take `stance.lock`? |
| **Radio / CAT hint** | Optional: CAT proxy / `rigctld` up? (read-only — no TX) |
| **Phone link** | AP reachable note: “On Wi‑Fi **KG9NI-5** use `http://10.42.0.1:9090/`” |
| **Digi screen** | If digi: show Open button → noVNC URL from `novnc-url.sh` |

If status cannot be read, show **unknown** and a **Return to LinBPQ** button (same safe home).

---

## How the digi screen (noVNC) opens

1. Ernie chooses **3 — Digital apps** → **fldigi**, picks **Screen profile**, taps **Apply**.  
2. Server runs digi stance / `digi-run` (stops LinBPQ + RadioPost + other digi first).  
3. When status says digi is up, the page shows **Open digi screen**.  
4. That link is the bookmarkable noVNC URL (default host `10.42.0.1`, port `6080`), same query params as `novnc-url.sh` (`autoconnect`, `resize=scale`, etc.).  
5. Safari opens the fldigi window. **Leave Enable Tx OFF** until Ernie says OK in that moment.

WSJT‑X / JS8 buttons stay visible but **disabled** until those sub-stances exist.

---

## Wi‑Fi AP always with the radio

Whenever the Pi is running with the radio attached, Ernie wants the phone/iPad link.

| Piece | Intent |
|-------|--------|
| AP | Built-in Wi‑Fi = AP **KG9NI-5**, address **10.42.0.1** |
| House SSH/Internet | USB dongle stays on home Wi‑Fi |
| After boot | Run `stances/wifi-ap/enable-ap-autostart.sh` once so the AP autoconnects (today’s gap: AP may still be `autoconnect=no` after install) |
| Admin panel | Keep `kg9ni5-admin` enabled so `:9090` is up after boot without starting digi or RadioPost |

The selector panel assumes: join **KG9NI-5** → open `http://10.42.0.1:9090/`.

---

## Auth (simple, no surprises on the AP)

**v1 proposal — keep what works:**

- HTTP Basic auth with the **same** LinBPQ web username/password from `config/secrets.env` (`BPQ_WEB_USER` / `BPQ_WEB_PASSWORD`).
- The AP itself already has a WPA2 passphrase (`stances/wifi-ap/config.env`, never in git). Anyone on the AP is already “inside the tent.”
- Safari remembers Basic auth after the first prompt — no new login invention.

**Optional later (only if Ernie wants):**

- Checkbox “require password on Apply only” (status readable after AP join without typing) — more work; skip for v1.
- Separate admin password — only if LinBPQ web and station control should differ.

Do **not** put a password in the page URL. Do **not** expose `:9090` to the public Internet.

---

## Rollback and safety

| Situation | What the panel / scripts should do |
|-----------|-------------------------------------|
| Apply fails | Try `station-stance.sh linbpq`; show error |
| Digi done for now | **Return to LinBPQ** → `digi-stop` then `linbpq` |
| Everything weird | **Panic / idle** (stop digi + RadioPost; then offer LinBPQ) — same idea as today’s admin panic |
| Lock stuck | Show holder hint; do not force-kill from the web without a clearly labeled advanced action |
| Overlay ON | Remind: file copies on the Pi may vanish after reboot until overlay policy is set |

**Hard rules (panel + docs):**

- One stance at a time  
- Mutual exclusion via `station-stance.sh` + `stance.lock`  
- Fail closed to LinBPQ  
- Low RAM: reuse admin server; digi never at boot  
- Panel never transmits  

---

## Keep it reusable for other hams

- No callsign, SSID, or password in committed UI text beyond placeholders; read station name from config when implemented.  
- Document hardware: Pi-class board, CAT + optional USB sound, LinBPQ baseline.  
- Ledger any new “stance-selector” addition in `docs/ADDITIONS.md` with install/uninstall/status like other stances.  
- Authors of upstream tools owe nothing; this is a local field panel.

---

## Build plan (small steps — after Ernie says go)

Do **not** start these until Ernie OK’s the design. No TX in any step.

1. **Agree host:** extend `admin/` on `:9090` (this doc’s recommendation).  
2. **Status-only API:** `GET /api/stance` reading `active-stance` + lock + digi pidfiles — show on a mock section of the live admin page.  
3. **Opening UI:** stance buttons + screen profile + Apply (disabled Apply until a stance is chosen). Match phone + iPad layouts.  
4. **Safe Apply:** allow-listed `POST /api/stance` → `linbpq` only first; prove round-trip with radio unplugged.  
5. **RadioPost Apply:** `radiopost-aether` / `radiopost-mercury` with `ALLOW_NO_MODEM=1` dry path; then real path when Ernie OK’s.  
6. **Digi Apply:** `digi-fldigi` + `DIGI_SCREEN`; show **Open digi screen** link; prove `digi-stop` → LinBPQ.  
7. **AP autostart check:** confirm `enable-ap-autostart.sh` done so panel is reachable after reboot with radio gear.  
8. **Disable future buttons** (WSJT‑X, JS8, APRS) until those stances exist.  
9. **Ledger + README:** short operator steps in `docs/admin-panel.md` / ADDITIONS row.  
10. **Pi copy with overlay off** so the new HTML/server survive reboot (same care as the iPad admin copy guide).

---

## What Ernie can do with the mockup today

1. On this computer, open  
   `/home/kg9ni/linbpq-coexist/docs/stance-selector-mockup.html`  
   in Chrome or Firefox (double-click or drag into the browser).  
2. Tap stance buttons, pick a screen profile, tap **Apply** — it only simulates (no Pi, no radio).  
3. Say what feels wrong (wording, order, missing option) before anyone builds on the Pi.

---

## Out of scope for this design

- Building or installing the panel on the Pi  
- Changing running stance, Wi‑Fi, or systemd  
- Any transmit / PTT / Call / Beacon  
- Resuming bpq-portal  
- APRS, WSJT‑X, or JS8 as real Apply targets (buttons only as “later”)
