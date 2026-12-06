# Trial wiring — ION HF PORT 8 via second-door clerk

One clerk at a time per modem; Mercury/Data2G/OpenNMS clerks may stay up on their own ports.

## Order

1. Stop linbpq (visible window).
2. Start ION HF so `:8700` listens (Desktop → **ION HF START**).
3. Start clerk:  
   `/home/kg9ni/linbpq-coexist/bin/start-vara-second-door.sh ion`  
   or Desktop → **VARA Second Door ION**
4. Apply trial ADDR:  
   `/home/kg9ni/linbpq-coexist/bin/apply-trial-port8-clerk.sh`
5. Start linbpq visible.
6. RadioPost Modem: `vara-hf://127.0.0.1:28700` with companion **off**  
   (ION adapter URL may change later; face is VARA-shaped today).

## Rollback

1. Stop RadioPost Listen on `28700`.
2. Stop linbpq.
3. Stop ION clerk.
4. `/home/kg9ni/linbpq-coexist/bin/restore-port8-stock.sh`
5. Start linbpq visible (ION modem may stay up on `:8700`).
