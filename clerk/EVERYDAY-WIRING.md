# Everyday wiring — second-door clerks (not trial-only)

linbpq `ADDR` points at clerk BPQ faces. Start **modems → clerks → linbpq**.

| PORT | Modem | Stock modem port | Everyday ADDR (clerk BPQ) | Clerk profile | RP face |
| --- | --- | --- | --- | --- | --- |
| 3 | OpenNMS/VARA | 9300 | 19300 | `opennms` | 29300 |
| 4 | Mercury | 8300 | 18300 | `mercury` | 28300 |
| 5 | Aether | 8900 | 8900 (native) | — use `:8915` | — |
| 7 | Data2G 0.6.1 | 8600 | 8600 | **linbpq only** (no RP until 1.0+) | — |
| 8 | ION | 8700 | 18700 | `ion` | 28700 |
| 9 | Data2G beta1 | 9200 | 19200 | `data2g-beta1` | 29200 |

## Apply / restore

```bash
/home/kg9ni/linbpq-coexist/bin/apply-trial-port3-clerk.sh   # → 19300
/home/kg9ni/linbpq-coexist/bin/apply-trial-port4-clerk.sh   # → 18300
/home/kg9ni/linbpq-coexist/bin/apply-trial-port8-clerk.sh   # → 18700
/home/kg9ni/linbpq-coexist/bin/apply-trial-port9-clerk.sh   # → 19200

# Rollback one port:
/home/kg9ni/linbpq-coexist/bin/restore-port3-stock.sh
/home/kg9ni/linbpq-coexist/bin/restore-port4-stock.sh
/home/kg9ni/linbpq-coexist/bin/restore-port8-stock.sh
/home/kg9ni/linbpq-coexist/bin/restore-port9-stock.sh
```

(Names still say “trial”; they are the everyday apply helpers.)

## Start all clerks

```bash
/home/kg9ni/linbpq-coexist/bin/start-all-vara-second-doors.sh
```

Or Desktop: **VARA Second Door** Mercury / Data2G / OpenNMS / ION.

## Port 7

Data2G **0.6.1** on `:8600` stays a direct linbpq TNC. RadioPost does not answer there.
Use Port 9 (beta1) + clerk for Data2G RadioPost paths.

## After closing / restarting a modem

Plain steps (modem → clerk → linbpq check → RPMI → Gateway → optional P2P):

- Desktop: `Modems/KG9NI-MODEM-RESTART-CHEATSHEET.txt`
- Repo copy: [MODEM-RESTART-CHEATSHEET.txt](../MODEM-RESTART-CHEATSHEET.txt)
