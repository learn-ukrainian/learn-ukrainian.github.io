"""Closed-world Atlas tree verifier (atlas site split v10 U1c): tree identity.

The one definition of ``route_set(tree)`` and ``tree_digest(tree)`` for both
Pages sites. The file is self-contained (standard library, no sibling imports)
because the atlas repository runs it as ``python -I .../verify_atlas_tree.py``,
which does not put the script's directory on ``sys.path``. U1 extends this
file with its archive and tree modes; it does not redefine these functions.
Two values identify a tree:

- :func:`tree_digest` — SHA-256 over the tree's ordered relative paths, lengths
  and bytes, with the exporter's framing (``scripts/atlas/export_runtime_shards.py``
  ``_tree_digest``). Paths are relative to the tree root, so the same tree hashes
  the same whether it is served at ``/atlas/`` or ``/atlas-main/``.
- :func:`route_set` — the entry-route slugs of the CURRENT generation (the
  design's advertised set A), read from integrity-checked entry shards. Its
  digest in records and markers is ``atlas_settlement.route_set_sha256``.

``vendor_atlas_tree.py`` verifies a pinned tree at build time and reads shards
through :func:`runtime_shard_records`; main's settle job recomputes both values
from the live tree.
"""

from __future__ import annotations

import gzip
import hashlib
import io
import json
import os
import struct
import zlib
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import Any

ENTRY_SHARD_SCHEMA = "atlas-entry-shard"


class TreeIdentityError(ValueError):
    """The tree, or one of its runtime shards, does not verify."""


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def tree_digest(root: Path) -> str:
    """SHA-256 over ``root``'s ordered relative paths, lengths and bytes.

    Each regular file contributes ``len(path) path len(bytes) bytes`` (8-byte
    big-endian lengths, so no two trees frame alike); anything that is not a
    regular file contributes a distinct marker, so it can never equal a real tree.
    """
    digest = hashlib.sha256()
    entries: list[tuple[str, Path]] = []
    for directory, _dirs, files in os.walk(root):
        entries.extend((Path(directory, name).relative_to(root).as_posix(), Path(directory, name)) for name in files)
    for relative, path in sorted(entries):
        encoded = relative.encode("utf-8")
        digest.update(struct.pack(">Q", len(encoded)) + encoded)
        if not path.is_file() or path.is_symlink():
            digest.update(b"\xff" + struct.pack(">Q", 0))
            continue
        digest.update(struct.pack(">Q", path.stat().st_size))
        with path.open("rb") as handle:
            while chunk := handle.read(1 << 16):
                digest.update(chunk)
    return digest.hexdigest()


def _safe_relative(rel: Any) -> str:
    if (
        not isinstance(rel, str)
        or not rel
        or "\\" in rel
        or rel.startswith("/")
        or any(part in {"", ".", ".."} for part in rel.split("/"))
    ):
        raise TreeIdentityError("unsafe runtime shard path")
    return rel


def runtime_shard_records(
    version_root: Path,
    index: Mapping[str, Any],
    *,
    schema: str,
    data_version: str,
) -> Iterator[list[dict[str, Any]]]:
    """Read each pinned shard after checking its path, hashes and envelope.

    Search prefix shards replicate rows, so retain shard boundaries for duplicate
    detection. Entry shards partition routes and never replicate them.
    """
    for descriptor in index["shards"].values():
        rel = _safe_relative(descriptor["url"])
        path = version_root / rel
        blob = path.read_bytes()
        if (
            descriptor["encoding"] != "gzip"
            or len(blob) != descriptor["bytes"]
            or sha256_hex(blob) != descriptor["sha256"]
        ):
            raise TreeIdentityError(f"runtime shard compressed integrity mismatch: {rel}")
        size = descriptor["uncompressedBytes"]
        if not isinstance(size, int) or size < 0:
            raise TreeIdentityError(f"invalid runtime shard uncompressedBytes: {rel}")
        with gzip.GzipFile(fileobj=io.BytesIO(blob)) as stream:
            raw = stream.read(size + 1)
        if len(raw) != size or sha256_hex(raw) != descriptor["jsonSha256"]:
            raise TreeIdentityError(f"runtime shard JSON integrity mismatch: {rel}")
        payload = json.loads(raw)
        if payload["schema"] != schema or payload["schemaVersion"] != 1 or payload["dataVersion"] != data_version:
            raise TreeIdentityError(f"runtime shard identity mismatch: {rel}")
        rows = payload["records"]
        if (
            not isinstance(rows, list)
            or len(rows) != descriptor["count"]
            or any(not isinstance(row, dict) for row in rows)
        ):
            raise TreeIdentityError(f"runtime shard records/count mismatch: {rel}")
        yield rows


def route_set(tree_root: Path) -> frozenset[str]:
    """Return the entry-route slugs of the CURRENT generation under ``tree_root``.

    ``tree_root`` holds ``current.json`` (an extracted ``atlas/`` directory, an
    installed ``<dist>/<base>/`` or a downloaded live tree).
    """
    try:
        current = json.loads((tree_root / "current.json").read_bytes())
        data_version = current["dataVersion"]
        if not isinstance(data_version, str) or not data_version:
            raise TreeIdentityError("current.json dataVersion is missing")
        manifest_url = _safe_relative(current["manifestUrl"])
        parts = manifest_url.split("/")
        if len(parts) != 3 or parts[0] != "versions" or parts[2] != "manifest.json":
            raise TreeIdentityError(f"current.json manifestUrl is not versions/<dir>/manifest.json: {manifest_url!r}")
        version_root = tree_root / "versions" / parts[1]
        manifest = json.loads((version_root / "manifest.json").read_bytes())
        if manifest["dataVersion"] != data_version:
            raise TreeIdentityError("runtime manifest identity mismatch")
        routes: set[str] = set()
        for rows in runtime_shard_records(
            version_root, manifest["entries"], schema=ENTRY_SHARD_SCHEMA, data_version=data_version
        ):
            for row in rows:
                slug = row["slug"]
                if not isinstance(slug, str) or not slug or slug in routes:
                    raise TreeIdentityError("invalid or duplicate runtime route slug")
                routes.add(slug)
    except TreeIdentityError:
        raise
    except (OSError, EOFError, ValueError, KeyError, TypeError, AttributeError, zlib.error) as exc:
        raise TreeIdentityError(f"route set unreadable: {exc}") from exc
    return frozenset(routes)
