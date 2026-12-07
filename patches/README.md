# Patches

Preferred path: apply only inside an isolated tree via [BUILD.md](../BUILD.md)
(`work/upstream-build/`). That keeps `rusty-linbpq/upstream` clean for everyday
`vara-eval` work.

## Status (2026-12)

| Patch | Status |
| --- | --- |
| `0001-vara-busy-on-refreshes-connectpending.patch` | **Superseded** — on-air trial parked scan on band noise. See [DESIGN.md](../DESIGN.md). Marker: `0001-...patch.superseded`. |
| `0002-vara-ptt-bridge-connectpending.patch` | **Active trial (v2)** — `PTT ON`/`OFF` sets `PTTState` and refreshes `ConnectPending` (like `PENDING` countdown); does **not** hook energy `BUSY ON`. Built into `build/linbpq64-coexist` 2026-12-06. Rationale vs Data2G: see [DESIGN.md](../DESIGN.md) “Gold standard — Data2G”. |
| `0003-vara-web-abort-actions-visible.patch` | **Active** — unhides VARA web **Actions** (Abort / Kill). `VARA.c` is CRLF; apply with `bin/apply-patch-0003-menubit.py` during build (see [BUILD.md](../BUILD.md)). Everyday cancel without a trial swap: [CANCEL-FORWARD.md](../CANCEL-FORWARD.md). |
| `0004-vara-connect-fail-reportdisc.patch` | **Active** — on outbound CONNECT fail / busy timeout, set `ReportDISC` so the attach drops (prevents stuck In Use / BusyHold). Apply with `bin/apply-patch-0004-connect-fail-reportdisc.py`. |
| `0005-vara-pending-visible.patch` | **Active** — show **Incoming call (PENDING)** on Driver Window + node summary before CONNECTED. Apply with `bin/apply-patch-0005-pending-visible.py`. |
| `0006-vara-scan-ignore-cdbusy.patch` | **Active trial** — scan permission ignores energy **BUSY** (`CDBusy`); still holds for **PTTState** / **ConnectPending**. Apply with `bin/apply-patch-0006-scan-ignore-cdbusy.py`. |

Apply **0002 on pristine upstream** (not on top of 0001). If your tree still has the 0001
hunk on `BUSY ON`, remove it before building v2. Then apply **0003–0006** via the
Python helpers.

Dry-run against the reference tree (do not leave the patch applied there):

```bash
cd /home/kg9ni/projects/rusty-linbpq
patch -p1 --dry-run < /home/kg9ni/linbpq-coexist/patches/0002-vara-ptt-bridge-connectpending.patch
```

Live node binary replace is **out of band** — see [PROVE.md](../PROVE.md).