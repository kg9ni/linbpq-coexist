# Version baseline (keep current before building)

Captured **2026-12-06** after `git fetch origin` in the G8BPQ source tree.
Live stock binary was **not** replaced.

## LinBPQ

| Item | Version / identity | Role |
| --- | --- | --- |
| **Everyday stock binary** | `/home/kg9ni/linbpq/linbpq64` — fingerprint in `pristine/` (mtime 2026-09-23, BuildID `beead073…`) | Unmodified everyday node — **do not overwrite** |
| **Official G8BPQ git** | `origin/master` @ `228047d` — **6.0.26.1** (October 2026) | Latest published upstream; local is **not behind** |
| **Local source branch** | `vara-eval` @ `5335a55` — **21 commits ahead** of `origin/master` | Station VARA/KEYS/web fixes (includes “keep scanner on busy channel”) |
| **Coexist build base** | `vara-eval` @ `5335a55` + **patch 0002 only** (PTT→`ConnectPending` / `PTTState`) | Trial only → `build/linbpq64-coexist` |
| **Coexist trial binary** | `build/linbpq64-coexist` — rebuilt **2026-12-06** with 0002 (sha256 in `build/linbpq64-coexist.sha256`) | **Running** via `bin/run-trial.sh` for PTT prove; stock file untouched |

Why not build from bare `origin/master` alone: Ernie’s `vara-eval` already carries field VARA fixes
(stuck BUSY, scan-on-busy permission, Data2G retries, etc.). Coexist should sit **on top of
that**, not force a rewind. Official master is fetched and current; we are ahead, not stale.

Patch **0001** (BUSY→`ConnectPending`) is **superseded** — see [DESIGN.md](DESIGN.md). Apply **0002**
on pristine upstream only (not stacked on 0001).

## RadioPost (related station apps)

| Item | Status |
| --- | --- |
| Gateway AppImage | **0.1.0-beta.51** (matches latest GitHub pre-release as of check) |
| Client AppImage | Still **beta.48** on disk (not this project’s build target) |

## Before every coexist rebuild

```bash
cd /home/kg9ni/projects/rusty-linbpq/upstream
git fetch origin
git status -sb          # expect vara-eval ahead of origin/master, not behind
sha256sum -c /home/kg9ni/linbpq-coexist/pristine/live-path.sha256
```

If `git rev-list --count HEAD..origin/master` is not `0`, stop and integrate upstream first.
