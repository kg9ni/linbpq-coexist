# RadioPost nirvana — three answerers on every RP-capable VARA port

**Goal:** All linbpq `DRIVER=VARA` ports that RadioPost can use stay listening. A call
goes to the right program by callsign. **Only one path may TX at any instant** (clerk
owner + INTERLOCK).

| Called | Answers |
| --- | --- |
| `KG9NI-1` | linbpq BBS |
| `KG9NI-7` | linbpq Node |
| `KG9NI` | linbpq (legacy terminal / KEYS-style path) |
| `KG9NI-2` | RadioPost Gateway (More modems includes clerk faces) |
| `KG9NI-3` | RadioPost **client** Listen for P2P window for that modem |

## Pieces

1. **Clerks** on Mercury / Data2G beta1 / OpenNMS / ION — [clerk/EVERYDAY-WIRING.md](clerk/EVERYDAY-WIRING.md)
2. **Clerk RPMI adapters** then **Gateway** primary Modem `ws://127.0.0.1:8915/v1`
   plus More modems (host:port — AppImage cannot use `mercury://` here):
   - `127.0.0.1:18620` (Mercury clerk)
   - `127.0.0.1:18621` (Data2G clerk)
   - `127.0.0.1:18622` (OpenNMS clerk)
   - `127.0.0.1:18623` (ION clerk)  
   Start adapters: `bin/start-clerk-rpmi-adapters.sh`  
   (Do not use `8620` — that is the lease panel.)  
   Port map / don’t confuse with `:9200` or old `8612`:
   [CLERK-RPMI-PORTS.txt](CLERK-RPMI-PORTS.txt).
3. **P2P clients** — one window per modem (Desktop **RadioPost P2P All Clerk Faces** or
   per-modem Second Door launchers). Companion hold **off** on clerk faces.
4. **Aether** Port 5 stays the native dual door for Gateway idle + linbpq scan.

## Not covered

- Port 7 Data2G 0.6.1 — linbpq only
- Two HF ports keying at once — never claimed

## After closing / restarting a modem

See [MODEM-RESTART-CHEATSHEET.txt](MODEM-RESTART-CHEATSHEET.txt)
(also on the Desktop under **Modems/**).

## Prove

See [PROVE-SECOND-DOOR.md](PROVE-SECOND-DOOR.md) §M (multi-RP + nirvana checklist).
