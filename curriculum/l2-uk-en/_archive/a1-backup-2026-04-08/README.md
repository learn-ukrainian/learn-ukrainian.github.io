# A1 backup 2026-04-08 — digest and restore record

This directory is the full A1 recovery snapshot described in [`../README.md`](../README.md):
`activities/`, `content/`, `orchestration/`, `research/`, `status/` and `vocabulary/`, 1944
files. It is obsolete A1 material kept as a reusable archive
([#10171](https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/10171) AC-02).

## Kept out of active contexts

No A1 author, reviewer or retrieval context may read it. The fresh writer's `path_guard` and the
reviewer digest refuse every path under `_archive/` (`path_forbidden`), reviewer pin eligibility
refuses it (`pin_v1_or_archive_tree`), the V7 tools refuse core A1, and the Sources index does
not contain it. The probes are in
[`docs/epics/a1-obsolete-input-exclusion-proof.md`](../../../../docs/epics/a1-obsolete-input-exclusion-proof.md)
(`IC-1-NEG`, `IC-2-NEG`, `IC-4-NEG`, `IC-6-NEG`, `IC-7-NEG`).

It stays at this path because `scripts/audit/immersion_gate_calibration.py`, a calibration
script that is not an authoring or review context, reads `content/`.

## Digest

`MANIFEST.sha256` holds one SHA-256 line per archived file, in `sha256sum` format, with paths
relative to this directory. It covers every file except `MANIFEST.sha256` and this README.

| Field | Value |
| --- | --- |
| Source commit (on `main`) | `2ff711f68d9ea5cae3869fdace45a72526dd38f0` |
| Git tree of this directory at that commit | `204327c7c14352432738380b3987d953453edd02` |
| Files | 1944 |
| SHA-256 of `MANIFEST.sha256` | `4d64341876abb4005aae335f07cacc40489bf956c1a11b0979f780fd3b55300d` |

## Restore

Run from the repository root. `DEST` must be an empty directory.

```bash
MANIFEST="$PWD/curriculum/l2-uk-en/_archive/a1-backup-2026-04-08/MANIFEST.sha256"
git archive 2ff711f68d9ea5cae3869fdace45a72526dd38f0:curriculum/l2-uk-en/_archive/a1-backup-2026-04-08 \
  | tar -x -C "$DEST"
(cd "$DEST" && sha256sum --check --strict --quiet "$MANIFEST")
```

Proof (2026-11-30, scratch directory): `tar` restored 1944 files, `sha256sum --check` exited `0`.
The same check on the other archive exits `1` after one byte is changed. Putting files back into
the live curriculum is a reviewed change (`git mv`, see [`../README.md`](../README.md#restoration)),
not part of this record.
