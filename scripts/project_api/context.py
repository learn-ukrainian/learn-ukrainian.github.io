"""Product paths used by Monitor health and orient."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import cast

from lu_machinery.api.monitor_context import MonitorContext, resolve_context
from lu_machinery.storage.topology import (
    StoreRefusal,
    resolve_active_sources_db,
    resolve_store,
    unavailable_store_path,
)

_ROOTS_KEY = "project_api.roots"


@dataclass(frozen=True)
class ProductRoots:
    """Filesystem roots of the product routes for one context."""

    sources_db_path: Path


def _default_roots(ctx: MonitorContext) -> ProductRoots:
    project_root = ctx.roots.project_root
    if ctx.root is not None:
        sources_db_path = resolve_active_sources_db(project_root, env={}).path
    else:
        store = resolve_store("sources", project_root)
        sources_db_path = unavailable_store_path("sources") if isinstance(store, StoreRefusal) else store.path
    return ProductRoots(sources_db_path=sources_db_path)


def product_roots(ctx: MonitorContext | None = None) -> ProductRoots:
    """The product roots of ``ctx``, computed once per context."""
    resolved = resolve_context(ctx)
    return cast(ProductRoots, resolved.runtime.get_or_create_derived(_ROOTS_KEY, lambda: _default_roots(resolved)))
