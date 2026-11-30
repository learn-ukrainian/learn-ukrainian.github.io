# A1 and A2 plan backup 2026-04-20 — digest and restore record

This directory holds the English-track A1 (55) and A2 (69) plans as they were on 2026-04-20,
124 files. The A1 half is obsolete A1 material kept as a reusable archive
([#10171](https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/10171) AC-02). Every
A1 file here differs from the live legacy plan of the same name in `../../plans/a1/`. No code
reads this directory.

## Kept out of active contexts

No A1 author, reviewer or retrieval context may read it. The fresh writer's `path_guard` and the
reviewer digest refuse every path under `.backup/` (`path_forbidden`), reviewer pin eligibility
refuses it (`pin_v1_or_archive_tree`), the V7 tools refuse core A1, and the Sources index does
not contain it. The probes are in
[`docs/epics/a1-obsolete-input-exclusion-proof.md`](../../../../docs/epics/a1-obsolete-input-exclusion-proof.md)
(`IC-3-NEG`, `C-07-NEG`).

## Digest

`MANIFEST.sha256` holds one SHA-256 line per archived file, in `sha256sum` format, with paths
relative to this directory. It covers every file except `MANIFEST.sha256` and this README.

| Field | Value |
| --- | --- |
| Source commit (on `main`) | `2ff711f68d9ea5cae3869fdace45a72526dd38f0` |
| Git tree of this directory at that commit | `8f571a2ddda008fa689034c6105c9f74f29f8fbf` |
| Files | 124 (`a1/` 55, `a2/` 69) |
| SHA-256 of `MANIFEST.sha256` | `aa394d4fab036ee256196a92a9584d420f811008246a680ad79464a44f0518ef` |

## Restore

Run from the repository root. `DEST` must be an empty directory.

```bash
MANIFEST="$PWD/curriculum/l2-uk-en/.backup/plans-en-a1a2-2026-04-20/MANIFEST.sha256"
git archive 2ff711f68d9ea5cae3869fdace45a72526dd38f0:curriculum/l2-uk-en/.backup/plans-en-a1a2-2026-04-20 \
  | tar -x -C "$DEST"
(cd "$DEST" && sha256sum --check --strict --quiet "$MANIFEST")
```

Proof (2026-11-30, scratch directory): `tar` restored 124 files and `sha256sum --check` exited
`0`. After one byte of `a1/my-morning.yaml` was changed, the same check exited `1`. Putting the
plans back into the live curriculum is a reviewed change, not part of this record.
