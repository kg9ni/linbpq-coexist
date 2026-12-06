# Trial wiring — OpenNMS/VARA PORT 3 via second-door clerk

One clerk at a time per modem; Mercury/Data2G clerks may stay up on their own ports.

## Order

1. Stop linbpq (visible window).
2. Free OpenNMS cmd port `:9300`.
3. Start clerk:  
   `/home/kg9ni/linbpq-coexist/bin/start-vara-second-door.sh opennms`  
   or Desktop → **VARA Second Door OpenNMS**
4. Apply trial ADDR:  
   `/home/kg9ni/linbpq-coexist/bin/apply-trial-port3-clerk.sh`
5. Start linbpq visible.
6. RadioPost Modem: `vara-hf://127.0.0.1:29300` with companion **off**.

## Rollback

1. Stop RadioPost Listen on `29300`.
2. Stop linbpq.
3. Stop OpenNMS clerk.
4. `/home/kg9ni/linbpq-coexist/bin/restore-port3-stock.sh`
5. Start linbpq visible.
