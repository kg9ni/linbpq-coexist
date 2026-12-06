# Patches

Preferred path: apply only inside an isolated tree via [BUILD.md](../BUILD.md)
(`work/upstream-build/`). That keeps `rusty-linbpq/upstream` clean for everyday
`vara-eval` work.

Dry-run against the reference tree (do not leave the patch applied there):

```bash
cd /home/kg9ni/projects/rusty-linbpq
patch -p1 --dry-run < /home/kg9ni/linbpq-coexist/patches/0001-vara-busy-on-refreshes-connectpending.patch
```

Live node binary replace is **out of band** — see [PROVE.md](../PROVE.md).