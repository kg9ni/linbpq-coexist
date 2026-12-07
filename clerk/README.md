# VARA second-door clerk

```bash
python3 vara_second_door.py --profile mercury -v
# or visible:
../bin/start-vara-second-door.sh mercury
../bin/start-vara-second-door.sh data2g-beta1
../bin/start-vara-second-door.sh opennms
../bin/start-vara-second-door.sh ion
../bin/start-all-vara-second-doors.sh
```

- Profiles: [profiles.json](profiles.json) — `KG9NI-1`/`KG9NI-7`/`KG9NI`→BPQ; `KG9NI-2`/`KG9NI-3`→RP.
- RP face accepts **multiple** RadioPost clients (Gateway + P2P). **One TX at a time.**
- Everyday: [EVERYDAY-WIRING.md](EVERYDAY-WIRING.md). Design: [../SECOND-DOOR.md](../SECOND-DOOR.md).
- Prove multi-RP: `../bin/prove-second-door-multi-rp.py`
