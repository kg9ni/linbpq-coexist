# Building `linbpq64-coexist`

Produces **only** `build/linbpq64-coexist`. Never writes `/home/kg9ni/linbpq/linbpq64`.

## Prerequisites

1. Confirm sources are not behind official master (see [VERSIONS.md](VERSIONS.md)).
2. Confirm stock fingerprint still matches:

```bash
sha256sum -c /home/kg9ni/linbpq-coexist/pristine/live-path.sha256
```

## One-shot rebuild (isolated tree)

```bash
set -euo pipefail
ROOT=/home/kg9ni/linbpq-coexist
SRC=/home/kg9ni/projects/rusty-linbpq/upstream
BUILD="$ROOT/work/upstream-build"
OUT="$ROOT/build/linbpq64-coexist"
CFLAGS="-DLINBPQ -MMD -g -fcommon -fasynchronous-unwind-tables"
LIBS="-lpaho-mqtt3a -ljansson -lminiupnpc -lm -lz -lpthread -lconfig -lpcap -lbacktrace"
LDFLAGS="-Xlinker -Map=output.map -lrt"

cd "$SRC"
git fetch origin
test "$(git rev-list --count HEAD..origin/master)" = 0

rm -rf "$BUILD"
mkdir -p "$BUILD" "$ROOT/build"
rsync -a \
  --exclude '.git' \
  --exclude 'linbpq' \
  --exclude 'linbpq-eval*' \
  --exclude 'linbpq-next' \
  --exclude 'output.map' \
  --exclude '*.o' \
  --exclude '*.d' \
  "$SRC/" "$BUILD/"

# Linux is case-sensitive; upstream includes Rigresource.h, file is rigresource.h
ln -sfn rigresource.h "$BUILD/Rigresource.h"

cd "$ROOT"
# Apply 0002–0006. Do NOT apply superseded 0001.
patch -d "$BUILD" -p2 < patches/0002-vara-ptt-bridge-connectpending.patch
python3 bin/apply-patch-0003-menubit.py "$BUILD/VARA.c"
python3 bin/apply-patch-0004-connect-fail-reportdisc.py "$BUILD/VARA.c"
python3 bin/apply-patch-0005-pending-visible.py "$BUILD/VARA.c" "$BUILD/HTTPcode.c"
python3 bin/apply-patch-0006-scan-ignore-cdbusy.py "$BUILD/VARA.c"

cd "$BUILD"
# Fresh tree has no .o files — full make. (makefile target also runs sudo setcap;
# if that fails without a password, copy the binary anyway and setcap later.)
make -j"$(nproc)" CFLAGS="$CFLAGS" LDFLAGS="$LDFLAGS" LIBS="$LIBS" || true
test -x linbpq
cp -a linbpq linbpq-coexist
cp -a linbpq-coexist "$OUT"
(
  cd "$ROOT"
  sha256sum "build/linbpq64-coexist" | tee build/linbpq64-coexist.sha256
  sha256sum -c pristine/live-path.sha256
)
```

After a meaningful rebuild or doc/patch change, commit in this repo (not in
`rusty-linbpq/upstream`). Never commit `work/` or the binary itself — only the
patch, docs, and `*.sha256` fingerprints.

Optional capabilities (same as stock `make`; needs your password if sudo asks):

```bash
sudo setcap "CAP_NET_ADMIN=ep CAP_NET_RAW=ep CAP_NET_BIND_SERVICE=ep" \
  /home/kg9ni/linbpq-coexist/build/linbpq64-coexist
getcap /home/kg9ni/linbpq-coexist/build/linbpq64-coexist
```

## Notes

- Must pass `CFLAGS=...-DLINBPQ...` when building `VARA.o` alone; the makefile only
  sets those flags on the full `all` / `linbpq` target.
- Skip or wrap `sudo setcap` so a password prompt cannot hang an unattended build.
- Warnings from stock `VARA.c` (format / overflow) are expected and unchanged by our patch.
