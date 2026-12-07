# VARA second door (station desk-clerk)

Local stand-in for an Aether-like **second door** on one-plug VARA-family modems
(Mercury, Data2G, OpenNMS/VARA, ION). linbpq stays on the BPQ face; RadioPost Gateway
and P2P clients share the RP face (multiple TCP clients). The clerk owns the real modem
sockets.

**One TX at a time:** only one owner may key. Others get `BUSY` / `PENDING`. Shared HF
radio / INTERLOCK still mean only one path on the air.

Stock `/home/kg9ni/linbpq/linbpq64` is never overwritten. Everyday ADDR points linbpq at
clerk BPQ faces; restore scripts roll back to stock modem ports.

## Port map

| Profile | Real cmd/data | BPQ face | RP face | RadioPost scheme |
| --- | --- | --- | --- | --- |
| mercury | 8300/8301 | 18300/18301 | 28300/28301 | `mercury://` |
| data2g-beta1 | 9200/9201 | 19200/19201 | 29200/29201 | `data2g://` |
| opennms | 9300/9301 | 19300/19301 | 29300/29301 | `vara-hf://` |
| ion | 8700/8701 | 18700/18701 | 28700/28701 | `vara-hf://` (VARA-shaped) |

**Port 7** Data2G 0.6.1 (`8600`): linbpq only — RadioPost needs Data2G 1.0+.

**Aether Port 5:** real second door (`8900` + `8915`) — no clerk.

## Faces

| Face | Clients | Role |
| --- | --- | --- |
| BPQ | one (linbpq) | `KG9NI-1` / `KG9NI-7` / `KG9NI` |
| RP | up to 3 | Gateway `KG9NI-2` + P2P client `KG9NI-3` (and spare) |

`MYCALL` on the modem is the **union** of BPQ + all RP clients. `LISTEN ON` if any face
wants listen.

## Callsign routing (inbound)

| Called | Who |
| --- | --- |
| `KG9NI-1` | linbpq BBS (BPQ) |
| `KG9NI-7` | linbpq Node (BPQ) |
| `KG9NI-2` | RadioPost Gateway (RP client that registered it) |
| `KG9NI-3` | RadioPost P2P client window for that modem |
| `KG9NI` | linbpq (legacy terminal / KEYS-style path; not RadioPost) |
| Unclear | Prefer BPQ; log |

Outbound: whoever sent `CONNECT` owns TX until disconnect/abort. Other BPQ/RP clients
get `BUSY` / `PENDING` — **only one can TX**.

## Everyday wiring

See [clerk/EVERYDAY-WIRING.md](clerk/EVERYDAY-WIRING.md), Desktop
**KG9NI Dual-Waiter Reboot Order.txt**, and
[NIRVANA.md](NIRVANA.md).

## Rollback

Per-port: `bin/restore-port{3,4,8,9}-stock.sh` then restart linbpq visible.

## Ops rules

- Visible terminals for clerks and linbpq (never silent `nohup`).
- Companion hold **off** on clerk RP faces so scanning continues while Listening.
- Prove: [PROVE-SECOND-DOOR.md](PROVE-SECOND-DOOR.md), `bin/prove-second-door-multi-rp.py`.
