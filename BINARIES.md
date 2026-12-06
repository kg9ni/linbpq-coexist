# Binaries — pristine stock vs coexist trial

**Ernie’s rule:** always keep a **fully unmodified** working `linbpq64` so everyday
operation can run stock whenever we are not actively proving this project.

## Hard rules

1. **Never overwrite** `/home/kg9ni/linbpq/linbpq64` with a coexist build.
2. Everyday / “not working this project” → run the **stock** binary at that path.
3. Coexist experiments → `build/linbpq64-coexist` only (distinct name).
4. Do not restart the live node while traffic may be active unless Ernie explicitly asks.

## Paths

| Role | Path | Notes |
| --- | --- | --- |
| **Live stock (everyday)** | `/home/kg9ni/linbpq/linbpq64` | Unmodified; leave it alone |
| **Pristine fingerprint copy** | `pristine/linbpq64` | Byte copy + checksum for restore reference |
| **Coexist trial build** | `build/linbpq64-coexist` | Patch **0002** PTT bridge; rebuilt 2026-12-06; never installed as plain `linbpq64` in `~/linbpq/` |
| **Coexist checksum** | `build/linbpq64-coexist.sha256` | Verify after rebuild |

## Fingerprint (captured 2026-12-06)

See `pristine/linbpq64.sha256` and `pristine/README.txt`.

Verify live still matches fingerprint:

```bash
sha256sum -c /home/kg9ni/linbpq-coexist/pristine/live-path.sha256
```

(That file records the hash of `/home/kg9ni/linbpq/linbpq64` at capture time.)

## After a coexist trial — back to everyday

1. Stop the **trial** binary only (quiet window / Ernie OK).
2. Start **stock** `/home/kg9ni/linbpq/linbpq64` again when Ernie asks.
3. If the live file were ever damaged (should not happen under these rules):

```bash
cp -a /home/kg9ni/linbpq-coexist/pristine/linbpq64 /home/kg9ni/linbpq/linbpq64
sha256sum -c /home/kg9ni/linbpq-coexist/pristine/linbpq64.sha256
```

## What agents must not do

- Replace or `install` over `/home/kg9ni/linbpq/linbpq64`
- Name a coexist binary `linbpq64` inside `~/linbpq/`
- Assume stock may be mutated “temporarily”
