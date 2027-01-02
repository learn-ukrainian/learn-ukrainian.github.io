"""Lock-safe custody access log and sealed-digest ledger (#9608 AC4).

Both files live in one private host directory outside every checkout. They hold
metadata, counts and SHA-256 digests, never evaluation text.

Lock rule: everything that can be slow or can fail on bad input (validation,
serialization, hashing, admitting the directory) happens before the lock. The
lock covers only the write itself, and waiters block instead of timing out, so
load cannot turn into a spurious refusal.

The steward creates the custody directory (mode 0700) once; a missing directory
is refused so that a mistyped path cannot start a second, empty ledger.
"""

from __future__ import annotations

import fcntl
import json
import os
import re
import uuid
from collections.abc import Iterator, Mapping
from contextlib import contextmanager, suppress
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from scripts.projects.open_model_data.paths import REPO_ROOT
from scripts.projects.open_model_data.review_build.contract import canonical, digest
from scripts.projects.open_model_data.review_build.errors import BuildError
from scripts.projects.open_model_data.review_build.output import OutputGuard, _private_file

EVENT_SCHEMA = "open_model_data_custody_access_event.v1"
MANIFEST_SCHEMA = "open_model_data_sealed_manifest.v1"
LOCK_NAME = ".custody.lock"
TIME_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
RAW_TEXT_KEYS = frozenset({"text", "source", "target", "prompt", "response", "output_text"})

_CALLER_KEYS = {
    EVENT_SCHEMA: frozenset({"actor", "task_id", "operation", "item_counts", "digests"}),
    MANIFEST_SCHEMA: frozenset({"actor", "task_id", "ruler_id", "item_counts", "digests"}),
}
# Stamped here, so a caller cannot backdate or reuse an event.
_STAMPED_KEYS = {
    EVENT_SCHEMA: frozenset({"schema_version", "timestamp_utc", "event_id"}),
    MANIFEST_SCHEMA: frozenset({"schema_version", "timestamp_utc"}),
}
# No pattern admits whitespace or non-ASCII, so a sentence cannot pass as an identifier.
_PATTERNS = {
    "actor": re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,159}"),
    "task_id": re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,159}"),
    "ruler_id": re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,159}"),
    "operation": re.compile(r"[a-z][a-z0-9_]{0,63}"),
    "event_id": re.compile(r"[0-9a-f]{32}"),
}
_NAME = re.compile(r"[a-z0-9][a-z0-9_.-]{0,79}")
_SHA256 = re.compile(r"[0-9a-f]{64}")


class CustodyError(Exception):
    """A typed refusal. It names a code and a line, never file content."""

    def __init__(self, code: str, line: int | None = None):
        self.code = code
        self.line = line
        super().__init__(code if line is None else f"{code} (line {line})")


def _require(condition: bool, code: str) -> None:
    if not condition:
        raise CustodyError(code)


def _matches(pattern: re.Pattern[str], value: object) -> bool:
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def _refuse_raw_text(value: object) -> None:
    if isinstance(value, Mapping):
        for key, nested in value.items():
            _require(not (isinstance(key, str) and key.casefold() in RAW_TEXT_KEYS), "raw_text_field")
            _refuse_raw_text(nested)
    elif isinstance(value, list | tuple):
        for nested in value:
            _refuse_raw_text(nested)


def _is_timestamp(value: object) -> bool:
    try:
        return isinstance(value, str) and datetime.strptime(value, TIME_FORMAT).strftime(TIME_FORMAT) == value
    except ValueError:
        return False


def _validate(record: object, schema: str) -> dict[str, Any]:
    _refuse_raw_text(record)
    if not isinstance(record, dict):
        raise CustodyError("schema_invalid")
    _require(set(record) == _CALLER_KEYS[schema] | _STAMPED_KEYS[schema], "schema_invalid")
    _require(record["schema_version"] == schema and _is_timestamp(record["timestamp_utc"]), "schema_invalid")
    for key, pattern in _PATTERNS.items():
        _require(key not in record or _matches(pattern, record[key]), "schema_invalid")
    counts, digests = record["item_counts"], record["digests"]
    _require(isinstance(counts, dict) and isinstance(digests, dict) and bool(digests), "schema_invalid")
    _require(
        all(_matches(_NAME, name) and type(count) is int and count >= 0 for name, count in counts.items()),
        "schema_invalid",
    )
    _require(
        all(_matches(_NAME, name) and _matches(_SHA256, value) for name, value in digests.items()),
        "schema_invalid",
    )
    if schema == MANIFEST_SCHEMA:
        _require(set(counts) == set(digests), "manifest_counts_mismatch")
    return record


def _record(payload: Mapping[str, Any], schema: str) -> dict[str, Any]:
    _require(isinstance(payload, Mapping), "schema_invalid")
    _require(not _STAMPED_KEYS[schema] & set(payload), "stamped_field")
    stamps = {"schema_version": schema, "timestamp_utc": datetime.now(UTC).strftime(TIME_FORMAT)}
    if schema == EVENT_SCHEMA:
        stamps["event_id"] = uuid.uuid4().hex
    return _validate({**payload, **stamps}, schema)


def _parse(line: bytes, schema: str) -> dict[str, Any]:
    try:
        record = json.loads(line)
        _require(canonical(record) == line, "not_canonical")
        return _validate(record, schema)
    except ValueError, RecursionError:
        raise CustodyError("not_canonical") from None


@contextmanager
def _admitted(path: Path, suffix: str) -> Iterator[OutputGuard]:
    """Admit the host-only directory. Distinct suffixes keep a manifest
    replacement from ever landing on the access log or the lock."""
    _require(path.suffix == suffix, "target_name")
    _require(path.parent.is_dir(), "custody_root_missing")
    try:
        with OutputGuard(path.parent, (REPO_ROOT,)) as guard:
            yield guard
    except BuildError as exc:
        raise CustodyError(exc.code) from None
    except OSError:
        raise CustodyError("custody_io") from None


@contextmanager
def _private_append_fd(guard: OutputGuard, name: str) -> Iterator[int]:
    flags = os.O_RDWR | os.O_APPEND | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK
    fd = os.open(name, flags, 0o600, dir_fd=guard.fd)
    try:
        _private_file(fd)
        yield fd
    finally:
        os.close(fd)


@contextmanager
def _locked(guard: OutputGuard) -> Iterator[None]:
    # Closing the descriptor releases the lock, also after a crash. The file is
    # never unlinked: a waiter would otherwise hold a lock nobody else sees.
    with _private_append_fd(guard, LOCK_NAME) as fd:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield


def append_access_event(log_path: Path, event: Mapping[str, Any]) -> dict[str, str]:
    """Durably append one event; return its ID and the SHA-256 of its line.

    ``event`` has exactly ``actor``, ``task_id``, ``operation``, ``item_counts``
    (name to count) and ``digests`` (name to SHA-256, at least one).
    """
    record = _record(event, EVENT_SCHEMA)
    line = canonical(record)
    receipt = {"event_id": record["event_id"], "event_sha256": digest(line)}
    line += b"\n"
    log_path = Path(log_path)
    with (
        _admitted(log_path, ".jsonl") as guard,
        _private_append_fd(guard, log_path.name) as fd,
        _locked(guard),
    ):
        size = os.fstat(fd).st_size
        _require(size == 0 or os.pread(fd, 1, size - 1) == b"\n", "access_log_torn")
        try:
            _require(os.write(fd, line) == len(line), "access_log_short_write")
            os.fsync(fd)
            if size == 0:
                os.fsync(guard.fd)
        except BaseException:
            # An event reported as failed must not stay behind, whole or torn.
            with suppress(OSError):
                os.ftruncate(fd, size)
                os.fsync(fd)
            raise
    return receipt


def verify_access_log(log_path: Path) -> dict[str, Any]:
    """Verify every line; raise :class:`CustodyError` with the first bad line.

    This proves well-formed, unique, text-free events. It cannot show that a
    line was removed: keep the returned ``log_sha256`` elsewhere for that.
    """
    log_path = Path(log_path)
    with _admitted(log_path, ".jsonl") as guard, _locked(guard):
        raw = guard.read(log_path.name)
    _require(bool(raw), "access_log_empty")
    _require(raw.endswith(b"\n"), "access_log_torn")
    seen: set[str] = set()
    for number, line in enumerate(raw[:-1].split(b"\n"), 1):
        try:
            event = _parse(line, EVENT_SCHEMA)
            _require(event["event_id"] not in seen, "duplicate_event")
        except CustodyError as exc:
            raise CustodyError(exc.code, number) from None
        seen.add(event["event_id"])
    return {"schema_version": EVENT_SCHEMA, "status": "passed", "events": len(seen), "log_sha256": digest(raw)}


def write_sealed_manifest(manifest_path: Path, manifest: Mapping[str, Any]) -> dict[str, str]:
    """Atomically write one manifest; return the SHA-256 to commit publicly.

    ``manifest`` has exactly ``actor``, ``task_id``, ``ruler_id`` and, for the
    same artifact names, ``item_counts`` and ``digests``.
    """
    content = canonical(_record(manifest, MANIFEST_SCHEMA)) + b"\n"
    receipt = {"manifest_sha256": digest(content)}
    manifest_path = Path(manifest_path)
    with _admitted(manifest_path, ".json") as guard, _locked(guard):
        guard.write(manifest_path.name, content)
    return receipt


def verify_sealed_manifest(manifest_path: Path) -> dict[str, Any]:
    """Return the validated manifest and the SHA-256 of its exact file bytes."""
    manifest_path = Path(manifest_path)
    with _admitted(manifest_path, ".json") as guard, _locked(guard):
        raw = guard.read(manifest_path.name)
    _require(raw.endswith(b"\n"), "not_canonical")
    return {"manifest": _parse(raw[:-1], MANIFEST_SCHEMA), "manifest_sha256": digest(raw)}
