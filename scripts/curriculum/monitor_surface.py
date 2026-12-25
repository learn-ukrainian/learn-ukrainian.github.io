"""Product calls the Monitor API makes (machinery move step 4, slices S2 and S3a, #12504).

The Monitor routers under ``scripts/project_api`` do not import the pipeline, audit
or wiki modules below. ``scripts/project_api/curriculum_state.py`` loads this module
once, by the name in ``scripts/curriculum/monitor_paths.v1.json`` (field
``monitor_surface``), and the routers call it.
"""

from __future__ import annotations

import sqlite3
import sys
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

# ``pipeline.*`` uses bare imports (``from pipeline.core import log``), so
# scripts/ must be importable. These are the module objects the Monitor used
# before this wrapper existed. The wiki compiler is the top-level ``wiki``
# package on that path. ``scripts.wiki`` is a second module object, and the
# route sweep rewrites state paths on ``wiki``, so this wrapper imports ``wiki``.
_SCRIPTS_DIR = str(Path(__file__).resolve().parents[1])
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

import wiki.config as wiki_config
import wiki.sources as wiki_sources
import wiki.state as wiki_state
from pipeline.state import is_complete as phase_is_complete
from pipeline.state import load_state as load_pipeline_state
from scripts.audit import check_adrs
from scripts.audit.status_cache import get_source_paths, read_status

__all__ = [
    "collect_adr_governance_summary",
    "get_source_paths",
    "hramatka_dimension_order",
    "hramatka_vesum_path",
    "list_discovery_slugs_readonly",
    "load_pipeline_state",
    "load_wiki_progress",
    "phase_is_complete",
    "read_status",
    "scan_hramatka_lesson",
    "search_sources_text",
    "verify_hramatka_words",
    "vesum_form_count",
    "wiki_dir",
    "wiki_state_dir",
    "wiki_track_domains",
]


def wiki_dir() -> Path:
    """Wiki tree the compiler is configured to read."""
    return Path(wiki_config.WIKI_DIR)


def wiki_state_dir() -> Path:
    """Wiki compiler state directory."""
    return Path(wiki_state.WIKI_STATE_DIR)


def wiki_track_domains() -> dict[str, list[str]]:
    """Track id to wiki domain prefixes."""
    domains: dict[str, list[str]] = wiki_config.TRACK_DOMAINS
    return domains


def list_discovery_slugs_readonly(track: str) -> list[str]:
    """Track slugs from plans and discovery files, without writing discovery."""
    slugs: list[str] = list(wiki_sources.list_discovery_slugs_readonly(track))
    return slugs


def load_wiki_progress() -> dict[str, Any]:
    """Wiki compilation progress in the shape ``wiki.state.load_progress`` returns."""
    progress: dict[str, Any] = wiki_state.load_progress()
    return progress


def collect_adr_governance_summary() -> dict[str, int]:
    result = check_adrs.CheckResult()
    result.adrs = check_adrs._load_adrs()
    if not result.adrs:
        result.warnings.append("No ADRs found")
    else:
        check_adrs._check_numbering(result.adrs, result)
        check_adrs._check_required_fields(result.adrs, result)
        check_adrs._check_stale_proposed(
            result.adrs,
            result,
            check_adrs.STALE_PROPOSED_DAYS_DEFAULT,
        )
        check_adrs._check_supersede_chains(result.adrs, result)
        check_adrs._check_index_drift(result.adrs, result)
    return {
        "adrs_total": len(result.adrs),
        "adrs_warnings": len(result.warnings),
        "adrs_errors": len(result.errors),
    }


def hramatka_dimension_order() -> tuple[str, ...]:
    """The deterministic Hramatka quality-gate dimensions."""
    from scripts.audit.hramatka_qg_rules import DIMENSION_ORDER

    return DIMENSION_ORDER


def scan_hramatka_lesson(lesson: Mapping[str, Any]) -> dict[str, Any]:
    """Run the product quality gate for a generated Hramatka lesson."""
    from scripts.audit.hramatka_qg_rules import scan_hramatka_lesson as scan

    return scan(lesson)


def hramatka_vesum_path(explicit: str | Path | None = None) -> Path:
    """Resolve an explicit dictionary binding or the product's configured default."""
    from scripts.rag import config as rag_config
    from scripts.verification import vesum

    return vesum._resolve_vesum_db_path(explicit) if explicit is not None else rag_config.VESUM_DB_PATH


def verify_hramatka_words(
    words: list[str], *, pos_filter: str | None = None, db_path: Path
) -> dict[str, list[dict]]:
    """Attest forms using the product dictionary implementation."""
    from scripts.verification import vesum

    return vesum.verify_words(words, pos_filter=pos_filter, db_path=db_path)


def vesum_form_count(db_path: Path) -> int:
    """Number of forms in the bound dictionary, for Monitor readiness."""
    from scripts.verification import vesum

    conn = vesum.get_vesum_conn(db_path)
    return int(conn.execute("SELECT COUNT(*) FROM forms").fetchone()[0])


def _run_sources_query[T](handle: Any, callback: Callable[[], T]) -> T:
    """Run a lazy RAG query with the Monitor's context-owned read-only handle."""
    from rag.query import sources_db

    if handle is None or not handle.path.exists():
        raise FileNotFoundError("data/sources.db not found")
    connection = handle.connect(read_only=True)
    connection.row_factory = sqlite3.Row
    try:
        with sources_db.using_connection(connection):
            return callback()
    finally:
        connection.close()


def search_sources_text(
    handle: Any, q: str, *, grade: int | None = None, subject: str | None = None,
    trust_tier: int | None = None, limit: int = 5,
) -> list[dict[str, Any]]:
    """Search source text, or preserve the empty result when the corpus is absent."""
    from rag.query import search_text

    try:
        return _run_sources_query(
            handle, lambda: search_text(q, grade=grade, subject=subject, trust_tier=trust_tier, limit=limit)
        )
    except FileNotFoundError:
        return []
