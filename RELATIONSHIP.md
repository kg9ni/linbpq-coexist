# Relationship to RadioPost client & Gateway work

## Two halves of the same station problem

| Half | Where | What it does |
| --- | --- | --- |
| **Modem / RadioPost** | Aether control + optional `radio.hold` | Claim callsigns, answer as `KG9NI-2`, lease API |
| **Node scan** | linbpq RIGCONTROL + VARA driver | Steps FLRig; must **stop stepping** when the radio is in a foreign/control session |

RadioPost-gateway [TARGET.md](/home/kg9ni/RadioPost-gateway/TARGET.md) needs both: Gateway always Listening, linbpq always scanning until RadioPost traffic needs the dial.

## Ripple effects on earlier RadioPost client work

| Client / station piece | With BUSY→ConnectPending |
| --- | --- |
| `radio.hold` → `PENDING` | Still valid; may overlap BUSY lock (harmless redundancy) |
| `watch_radio_hold_interlock.py` | **Keep** — scan lock ≠ INTERLOCK session on PORT 5 |
| `radiopost-aether` `:8615` listen-hold | Less critical for **dial** fight if BUSY parks scan; still useful for explicit lease / tune |
| Manual `RADIO 5 SCANSTOP` | Remains emergency/operator tool |
| Gateway `watch_gateway_hold.py` interim | May become optional for Aether dial stability after P3 proves — do not delete until proved |

**Do not** rip out the client lease stack because of this patch. Prove coexistence first; then simplify sidecars if evidence allows.

## Extensibility vs Aether-only

| Path | Long-term? |
| --- | --- |
| Aether-only early `radio.hold` | Helps Gateway on Aether only |
| Gateway listen-hold sidecar | Aether-only interim; parks scan entire Listening window |
| **VARA.c BUSY → scan lock** | Every `DRIVER=VARA` port on this node |

Mercury/Data2G still need a **second door** (or take-turns) before RadioPost can share them with linbpq. Once they speak busy/pending on a host linbpq still owns, this same driver rule applies.

## Pointers

- Gateway target / interim: `/home/kg9ni/RadioPost-gateway/`
- Client lease lesson: `/home/kg9ni/RadioPost-learn/lessons/06-aether-radio-lease.md`
- Station coexist: `/home/kg9ni/RadioPost/station-kg9ni/COEXISTENCE.md`
- VARA reference sources: `/home/kg9ni/projects/rusty-linbpq/upstream/`
