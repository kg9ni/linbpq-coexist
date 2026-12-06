# Trial wiring — Data2G beta1 PORT 9 via second-door clerk

Do this only after Mercury clerk soaks are comfortable. One clerk at a time.

## Order

1. Stop linbpq (visible window).
2. Free Data2G cmd port `:9200` (nothing else attached).
3. Start clerk:  
   `/home/kg9ni/linbpq-coexist/bin/start-vara-second-door.sh data2g-beta1`  
   or Desktop → **VARA Second Door Data2G**
4. Apply trial ADDR:  
   `/home/kg9ni/linbpq-coexist/bin/apply-trial-port9-clerk.sh`
5. Start linbpq visible.
6. RadioPost Modem: `data2g://127.0.0.1:29200` with companion **off**.

## Rollback

1. Stop RadioPost Listen on `29200`.
2. Stop linbpq.
3. Stop clerk.
4. `/home/kg9ni/linbpq-coexist/bin/restore-port9-stock.sh`
5. Start linbpq visible.
