# Trial wiring — Mercury PORT 4 via second-door clerk

## Order

1. Stop linbpq (visible window → close, or `pkill -x linbpq64` only when Ernie OK).  
2. Start clerk: `/home/kg9ni/linbpq-coexist/bin/start-vara-second-door.sh mercury`  
3. Point PORT 4 at the clerk BPQ face (snippet below).  
4. Start linbpq with `/home/kg9ni/start-linbpq64-visible.sh`.  
5. RadioPost on the clerk face (companion hold **off**, so scanning continues):

   ```bash
   /home/kg9ni/linbpq-coexist/bin/start-radiopost-second-door-mercury.sh
   ```

   In the panel, Modem must be `mercury://127.0.0.1:28300` (not `:8300`).

## Snippet — replace PORT 4 ADDR

Stock:

```text
  ADDR 127.0.0.1 8300
```

Trial (clerk BPQ face):

```text
  ADDR 127.0.0.1 18300
```

Helpers:

```bash
/home/kg9ni/linbpq-coexist/bin/apply-trial-port4-clerk.sh   # backups cfg, rewrites ADDR
/home/kg9ni/linbpq-coexist/bin/restore-port4-stock.sh       # restores from backup
```

## Rollback

1. Stop RadioPost Listen on `28300`.  
2. Stop linbpq.  
3. Stop clerk (close its terminal).  
4. `restore-port4-stock.sh`  
5. Start linbpq visible again.

## Everyday note

Aether dual-waiter (`8915` / Gateway Everyday) stays the normal always-on RadioPost path until
Mercury clerk soaks are comfortable. Clerk is the path to the same model on one-plug modems.
