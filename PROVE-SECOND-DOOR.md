# Prove: VARA second-door clerk

## A — Dual-attach (no kickoff)

```bash
# linbpq must NOT hold the real modem cmd port
# Stop Desktop linbpq window if needed, then:
/home/kg9ni/linbpq-coexist/bin/prove-second-door-dual-attach.sh mercury
```

**PASS 2026-12-06:** both faces on `18300` and `28300` stayed up 8s; `LISTEN ON` → `OK` each.

## B — Session ownership + PENDING to BPQ face

```bash
# Clerk running and owning Mercury, then:
python3 /home/kg9ni/linbpq-coexist/bin/prove-second-door-session.py
```

**PASS 2026-12-06:** RP `CONNECT` → BPQ face got `PENDING` + `BUSY ON`; BPQ `CONNECT` → `BUSY`.

## C — Live trial with linbpq + RadioPost (2026-12-06)

Applied trial PORT 4 `ADDR 127.0.0.1 18300`, clerk owning Mercury `8300/8301`.

**PASS:** simultaneous ESTAB:

| Path | Who |
| --- | --- |
| `8300/8301` | clerk ↔ Mercury |
| `18300/18301` | linbpq ↔ clerk BPQ face |
| `28300/28301` | RadioPost ↔ clerk RP face |

RadioPost Listen as KG9NI on `mercury://127.0.0.1:28300` reached **listening** with no `held` error (after a clean stop/retry). linbpq stayed on the BPQ face (no kickoff).

Rollback when done: [clerk/TRIAL-WIRING.md](clerk/TRIAL-WIRING.md) /
`bin/restore-port4-stock.sh`.

## D — Listen + scanning (companion off)

```bash
python3 /home/kg9ni/linbpq-coexist/bin/prove-second-door-listen-scan.py
```

**PASS 2026-12-06:** clerk RP face `LISTEN ON` stayed up 20s; dial stepped
(`10143000` → `10147000`); Aether `held: false` the whole time.

RadioPost UI path: `bin/start-radiopost-second-door-mercury.sh` (forces companion
**off**). Modem `mercury://127.0.0.1:28300` — never `:8300` during a clerk trial.

## E — Live inbound during trial window (not Mercury clerk)

**2026-12-06 ~21:35Z:** K5DAT → KG9NI-1 was **Port 3** (OpenNMS/VARA `:9300`), not
Mercury clerk Port 4. Session OK; scan resumed. Clerk dual-attach stayed up beside it.

## F — Mercury clerk outbound (partial)

**2026-12-06 ~21:43–21:57Z:** After CR line-ending fix, Mercury accepted
`CONNECT KG9NI K7EK` via clerk (no `WRONG`). Path keyed (PTT ON). First try: QRM cancel.
Second try: Mercury **CALL held** (~2 min), then retries; gave up at `321 s of calling
(arq:call_max_s), 16 CALLs not sent`. No `CONNECTED` — air/timeout, not a clerk break.
Dual-attach stayed up (linbpq `:18300`, RP `:28300`).

## G — Mercury clerk outbound CONNECTED (air PASS)

**2026-12-06 22:05:23Z:** `CONNECTED KG9NI K7EK 2300` on the Mercury/clerk path (linbpq
via `:18300`). Session ran with traffic; clean `DISCONNECTED` → LISTENING ~22:06:52Z.
RadioPost stayed on `:28300`. Operator report: no problems.

### Follow-up — CALL held visibility

Mercury **CALL held** (peer busy; defer TX) is clear in the modem log but **not** on the
VARA TCP host port, so linbpq / QtTermTCP still look like a normal call-in-progress.
Clerk now surfaces `CALL HELD …` / `CALL RESUMED` to the owning face (PTT grace + optional
Mercury day-log). Kind upstream field note (do not file unless Ernie says):
`RadioPost-learn/advocacy/field-note-mercury-call-held.md`.

## H — Data2G beta1 clerk dual-attach (live)

**2026-12-06 ~22:08Z:** Beside Mercury clerk, Data2G clerk profile `data2g-beta1` owns
`:9200`; linbpq PORT 9 on `:19200`; RP face `:29200` accepts LISTEN. Mercury path still up
(`:8300` / `:18300` / `:28300`).

## I — Data2G RP Listen + scanning

**PASS 2026-12-06:** clerk RP face `:29200` `LISTEN ON` / `REGISTERED`; dial stepped;
Aether `held: false`. Launcher: `bin/start-radiopost-second-door-data2g.sh`
(Modem `data2g://127.0.0.1:29200`, companion off).

## J — Data2G beta1 clerk outbound (air PASS)

**2026-12-06 22:19:09Z:** `CONNECTED KG9NI K7EK 2300` on Port 9 (Data2G clerk `:19200` →
real `:9200`). `DISCONNECTED PEER`; Port 9 cleared. RadioPost stayed on `:29200`.

## K — OpenNMS clerk dual-attach (live)

**2026-12-06 ~22:20Z:** OpenNMS clerk owns `:9300`; linbpq PORT 3 on `:19300`; RP face
`:29300` accepts LISTEN. Mercury + Data2G clerks still up beside it.

**2026-12-06 ~22:21Z:** RadioPost Listening on `vara-hf://127.0.0.1:29300` via clerk
(companion hold OFF). Dual-wait ESTAB: modem↔clerk `:9300`, linbpq↔BPQ face
`:19300`, RadioPost↔RP face `:29300`.

**2026-12-06 22:27:22Z air PASS:** `CONNECTED KG9NI K5DAT-1 500` via OpenNMS clerk (Port 3 / `:19300`). Clean `DISCONNECTED` 22:28:24Z. Dual-wait stayed ESTAB; RadioPost remained on `:29300`.

## L — ION clerk dual-attach (live; CALL-level prove)

**2026-12-06 ~22:30Z:** ION HF started (`host_port` 8700). Clerk profile `ion` owns
`:8700`; linbpq PORT 8 on `:18700`; RP face `:28700` LISTEN. Mercury / Data2G /
OpenNMS clerks reattached beside it after linbpq bounce.

**Air bar:** few stations on ION today — do **not** expect `CONNECTED`. Success for
this modem is dual-attach + outbound **CALL / keying** through the clerk (Port 8),
and optional RadioPost Listen on `vara-hf://127.0.0.1:28700` (companion off).
**2026-12-06 ~22:38–22:39Z CALL PASS:** Port 8 outbound through ION clerk keyed (sustained `PTT ON`/`OFF` cycles) after PipeWire device association fixed in pavucontrol. No answer / `DISCONNECTED` — expected with few ION peers. Dual-wait stayed ESTAB; RadioPost on `:28700`.

## M — Nirvana: multi-RP + three answerers (one TX)

### Multi-client RP face (command plane)

With Mercury clerk up (new multi-RP clerk):

```bash
python3 /home/kg9ni/linbpq-coexist/bin/prove-second-door-multi-rp.py
# other faces: --bpq 127.0.0.1:19200 --rp 127.0.0.1:29200  (etc.)
```

Expect: two RP clients attach; Gateway-side CONNECT → other RP sees PENDING/BUSY;
their CONNECT returns `BUSY`. **Only one TX owner.**

**PASS 2026-12-06 ~22:58Z:** multi-RP prove on Mercury `:28300`, Data2G `:29200`, OpenNMS `:29300`, ION `:28700` — two RP clients attached; second CONNECT → `BUSY`; PENDING/BUSY to the other RP client. **One TX owner** (brief PTT during prove CONNECT).

### Everyday checklist

| Check | OK when |
| --- | --- |
| Clerks on mercury/data2g/opennms/ion | ESTAB modem↔clerk, linbpq↔BPQ face |
| Port 7 | linbpq on 8600 only (no RP) |
| Gateway More modems | all four clerk URLs + Aether 8915; Listening KG9NI-2 |
| P2P windows | one per clerk face, Listening KG9NI-3, companion off |
| Inbound KG9NI-1 | linbpq BBS |
| Inbound KG9NI-7 | linbpq Node |
| Inbound KG9NI | linbpq (legacy terminal path) |
| Inbound KG9NI-2 | Gateway |
| Inbound KG9NI-3 | that modem’s P2P client |
| Air | only the owner keys |

Docs: [NIRVANA.md](NIRVANA.md), [clerk/EVERYDAY-WIRING.md](clerk/EVERYDAY-WIRING.md).

## N — Port 9 BusyHold + BPQ LISTEN OFF veto (2026-12-07)

BBS forward Msg 933 → KC9MTP on Port 9 (Data2G clerk) did `ATT` / dial / `BW2300`,
then sat **In Use by KG9NI-1** + **BusyHold** and never `CONNECT`. Clerk log: BPQ
`LISTEN OFF` while Gateway RP still wanted listen; `_refresh_listen` OR kept modem
`LISTEN ON`. Data2G BUSY flaps → forward stuck. Cleared by linbpq restart.

**Clerk harden:** while BPQ face is connected and `listen_wanted` is false, modem
listen follows BPQ only (RP Gateway/P2P cannot override). Mid-session `owner` still
skips applying LISTEN OFF to the modem. See `_refresh_listen` in
`clerk/vara_second_door.py`.

