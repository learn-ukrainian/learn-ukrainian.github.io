"""Share catalog probes across lookups of the same read-only generation."""

from collections.abc import Callable, Iterable
from typing import Any, Protocol, cast


class _CatalogReader(Protocol):
    def execute(self, sql: str, /) -> Iterable[tuple[Any, ...]]: ...


def reader_metadata[Metadata](conn: Any, slot: str, read: Callable[[], Metadata]) -> Metadata:
    metadata = getattr(conn, "generation_metadata", None)
    if metadata is None:
        return read()
    lock, values = metadata
    with lock:
        if slot not in values:
            values[slot] = read()
        return cast(Metadata, values[slot])


def columns_on(conn: _CatalogReader, table: str) -> frozenset[str]:
    return reader_metadata(conn, f"columns:{table}", lambda: frozenset(
        str(row[1]) for row in conn.execute(f"PRAGMA table_info({table})")
    ))
