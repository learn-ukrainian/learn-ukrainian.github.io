"""Source material loader — reads JSONLs and discovery files for wiki compilation.

Loads literary texts, textbook chunks, and discovery files from Google Drive
and the local curriculum directory. Groups source material by topic for
compilation into wiki articles.
"""

import json
import re
from collections.abc import Callable, Iterable
from pathlib import Path

import yaml

from .config import CURRICULUM_DIR, LITERARY_DIR, PROJECT_ROOT, TEXTBOOK_CHUNKS_DIR

_KEBAB_NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def core_a1_refusal_for(names: Iterable[str], *, tool: str) -> str | None:
    """Return the shared core-A1 refusal when any directory name is core A1, else None (#10171).

    ``names`` are directory names of a resolved path (``dir_names_below``) or of
    a wiki domain. Each lowercase kebab-case name goes through V7's
    ``core_a1_refusal``, so ``a1`` and manifest aliases of it such as ``a1-v1``
    are refused with the same message. Other names (``.reviews``, ``_archive``,
    ``l2-uk-en``, seminar tracks) are not levels and pass. Track and slug
    arguments use ``core_a1_track_refusal`` instead, which refuses non-kebab input.
    """
    from scripts.build.v7_build import core_a1_refusal

    for name in names:
        name = str(name).lower()
        if _KEBAB_NAME.fullmatch(name):
            refusal = core_a1_refusal(name, "all", tool=tool)
            if refusal is not None:
                return refusal
    return None


def core_a1_track_refusal(track: str, *, tool: str, slug: str = "all") -> str | None:
    """Return the shared refusal for a track (and slug) argument, else None (#10171).

    This is V7's ``core_a1_refusal`` unchanged: core A1 and its aliases are refused,
    and so is any track or slug that is not plain kebab-case (``a1/``, ``./a1``,
    ``a2/../a1``, a slug of ``../a1/x``), because the readers join both into paths.
    """
    from scripts.build.v7_build import core_a1_refusal

    refusal: str | None = core_a1_refusal(str(track), str(slug), tool=tool)
    return refusal


def dir_names_below(path: Path, root: Path) -> tuple[str, ...]:
    """Directory names of ``path`` below ``root``, or below the last part named like ``root``.

    The second form covers the same tree in another checkout (a worktree
    reading the primary checkout's ``wiki/`` or ``curriculum/l2-uk-en/``).
    Paths outside both forms have no names to check.
    """
    resolved = Path(path).resolve()
    try:
        return resolved.relative_to(root.resolve()).parts[:-1]
    except ValueError:
        pass
    parts = resolved.parts[:-1]
    anchors = [index for index, part in enumerate(parts) if part == root.name]
    return parts[anchors[-1] + 1 :] if anchors else ()


class CoreA1Refused(ValueError):
    """A wiki or retrieval tool was asked to read retired core A1 input (#10171)."""


if __name__ != "scripts.wiki.sources":
    # With scripts/ on sys.path this file also loads as ``wiki.sources``. Both copies
    # share the canonical class, so ``except CoreA1Refused`` matches either copy's refusal.
    try:
        from scripts.wiki import sources as _canonical_sources
    except ImportError:  # the repository root is not importable, so this copy is the only one
        pass
    else:
        CoreA1Refused = _canonical_sources.CoreA1Refused  # type: ignore[misc]


def require_non_core_a1(
    *,
    tool: str,
    tracks: Iterable[str] = (),
    slug: str = "all",
    paths: Iterable[Path] = (),
    root: Path = CURRICULUM_DIR,
    names: Iterable[str] = (),
) -> None:
    """Raise ``CoreA1Refused`` with the shared refusal when any input is core A1 (#10171).

    ``tracks`` (with ``slug``) are arguments and are checked strictly
    (``core_a1_track_refusal``); ``paths`` are resolved and checked by their
    directory names below ``root``; ``names`` are directory names already split.
    """
    refusal = next(
        (found for track in tracks if (found := core_a1_track_refusal(track, tool=tool, slug=slug))),
        None,
    )
    if refusal is None:
        dir_names = [*names, *(name for path in paths for name in dir_names_below(path, root))]
        refusal = core_a1_refusal_for(dir_names, tool=tool)
    if refusal is not None:
        raise CoreA1Refused(refusal)

LITERARY_LANGUAGE_PERIODS = ("modern", "middle_ukrainian", "old_east_slavic")
_LANGUAGE_PERIOD_ALIASES = {
    "early-modern": "middle_ukrainian",
    "early_modern": "middle_ukrainian",
}
_UKRAINIAN_SLUG_MAP = {
    "а": "a",
    "б": "b",
    "в": "v",
    "г": "h",
    "ґ": "g",
    "д": "d",
    "е": "e",
    "є": "ye",
    "ж": "zh",
    "з": "z",
    "и": "y",
    "і": "i",
    "ї": "yi",
    "й": "y",
    "к": "k",
    "л": "l",
    "м": "m",
    "н": "n",
    "о": "o",
    "п": "p",
    "р": "r",
    "с": "s",
    "т": "t",
    "у": "u",
    "ф": "f",
    "х": "kh",
    "ц": "ts",
    "ч": "ch",
    "ш": "sh",
    "щ": "shch",
    "ь": "",
    "ю": "yu",
    "я": "ya",
    "'": "",
    "’": "",
    "ʼ": "",
}


def work_to_id(work: str) -> str:
    """Create a stable ASCII work identifier from a human display title."""
    transliterated = "".join(_UKRAINIAN_SLUG_MAP.get(char, char) for char in str(work or "").lower())
    slug = re.sub(r"[^a-z0-9]+", "_", transliterated)
    slug = re.sub(r"_+", "_", slug).strip("_")
    return slug or "unknown_work"


def normalize_language_period(raw_value: object) -> str:
    """Normalize literary language period values to the canonical DB set."""
    value = str(raw_value or "").strip().lower().replace(" ", "_")
    if not value:
        raise ValueError("literary chunk is missing required field 'language_period'")
    canonical = _LANGUAGE_PERIOD_ALIASES.get(value, value)
    if canonical not in LITERARY_LANGUAGE_PERIODS:
        raise ValueError(f"unsupported language_period {raw_value!r}")
    return canonical


def _coerce_year(raw_value: object) -> int | None:
    if raw_value in (None, ""):
        return None
    if isinstance(raw_value, int):
        return raw_value
    text = str(raw_value).strip()
    if not text:
        return None
    return int(text)


def build_literary_row(
    entry: dict,
    *,
    source_file: str,
    chunk_index: int,
    warn: Callable[[str], None] | None = None,
) -> tuple:
    """Normalize a literary JSONL chunk into the DB insert tuple.

    Includes source_url (from upstream JSONL; defaults to "" when absent)
    for primary source linking in modules and literary_attestation.
    """
    work = str(entry.get("work", "") or "").strip()
    if not work:
        work = source_file
        if warn is not None:
            warn(
                f"  ⚠️  {source_file}: missing work for chunk "
                f"{entry.get('chunk_id', f'lit-{source_file}-{chunk_index}')}; using source_file"
            )

    raw_language_period = entry.get("language_period")
    if not raw_language_period and warn is not None:
        warn(
            f"  ⚠️  {source_file}: missing language_period for chunk "
            f"{entry.get('chunk_id', f'lit-{source_file}-{chunk_index}')}; defaulting to modern"
        )

    source_url = str(entry.get("source_url", "") or "").strip()

    return (
        str(entry.get("chunk_id", f"lit-{source_file}-{chunk_index}") or f"lit-{source_file}-{chunk_index}"),
        str(entry.get("section_title", entry.get("title", "")) or ""),
        str(entry.get("text", "") or ""),
        source_file,
        source_url,
        str(entry.get("author", "") or ""),
        work,
        work_to_id(work),
        _coerce_year(entry.get("year")),
        str(entry.get("genre", "") or ""),
        normalize_language_period(raw_language_period or "modern"),
        len(str(entry.get("text", "") or "")),
    )


def load_literary_jsonl(path: Path) -> list[dict]:
    """Load chunks from a single literary text JSONL file.

    Each chunk has: chunk_id, text, source_url, token_count,
    work, author, year, genre, language_period.
    """
    chunks = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                chunks.append(json.loads(line))
    return chunks


def load_textbook_jsonl(path: Path) -> list[dict]:
    """Load chunks from a single textbook JSONL file.

    Each chunk has: chunk_id, text, token_count, section_title,
    grade, author, year, subject, trust_tier, pdf_stem.
    """
    chunks = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                chunk = json.loads(line)
                # Skip garbled chunks
                if chunk.get("quality", {}).get("is_clean", True):
                    chunks.append(chunk)
    return chunks


def list_literary_sources() -> list[Path]:
    """List all literary text JSONL files on Google Drive."""
    if not LITERARY_DIR.exists():
        return []
    return sorted(LITERARY_DIR.glob("*.jsonl"))


def list_textbook_sources(*, grades: list[int] | None = None,
                          subjects: list[str] | None = None) -> list[Path]:
    """List textbook chunk JSONL files, optionally filtered by grade/subject.

    Args:
        grades: Filter to specific grades (e.g., [5, 6, 7]).
        subjects: Filter to subjects containing these strings (e.g., ["istoria", "ukrlit"]).
    """
    if not TEXTBOOK_CHUNKS_DIR.exists():
        return []

    files = []
    for grade_dir in sorted(TEXTBOOK_CHUNKS_DIR.iterdir()):
        if not grade_dir.is_dir():
            continue
        # Parse grade number from dir name "grade-05"
        grade_num = int(grade_dir.name.split("-")[-1])
        if grades and grade_num not in grades:
            continue

        for jsonl in sorted(grade_dir.glob("*.jsonl")):
            if subjects:
                stem = jsonl.stem.lower()
                if not any(s in stem for s in subjects):
                    continue
            files.append(jsonl)
    return files


def load_discovery(track: str, slug: str) -> dict | None:
    """Load a single discovery file for a track module.

    Returns the parsed YAML or None if not found. Core A1 is refused, existing
    discovery files included: they derive from the retired ``plans/a1`` (#10171).
    """
    require_non_core_a1(tool="wiki_sources", tracks=[track], slug=slug)
    path = CURRICULUM_DIR / track / "discovery" / f"{slug}.yaml"
    if not path.exists():
        return None
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_dossier_text(track: str, slug: str) -> str | None:
    """Load the verified research dossier for a track slug, if present."""
    path = PROJECT_ROOT / "docs" / "research" / track / f"{slug}.md"
    if not path.is_file():
        return None
    return path.read_text(encoding="utf-8")


def _plan_files(track: str) -> list[Path]:
    """Return non-hidden, non-backup plan files for a track."""
    plans_dir = CURRICULUM_DIR / "plans" / track
    if not plans_dir.exists():
        return []
    return sorted(
        p for p in plans_dir.glob("*.yaml")
        if not p.name.startswith(".") and not p.name.endswith(".bak")
    )


def list_discovery_slugs_readonly(track: str) -> list[str]:
    """List track slugs without creating discovery files on disk."""
    discovery_dir = CURRICULUM_DIR / track / "discovery"
    slugs = set()
    if discovery_dir.exists():
        slugs.update(p.stem for p in discovery_dir.glob("*.yaml"))
    slugs.update(plan_path.stem for plan_path in _plan_files(track))
    return sorted(slugs)


def list_discovery_slugs(track: str) -> list[str]:
    """List all module slugs, reconciling plans with discovery files.

    Auto-generates a discovery file for any plan that lacks one. This runs on
    every call: ``_auto_generate_discovery`` skips slugs that already have a
    discovery file, so existing files are untouched and only the missing ones
    are created.

    Reconciling — rather than short-circuiting on the first non-empty glob —
    fixes the Phase-4 wiki-discovery gap (#2535): a track whose discovery dir
    was seeded earlier (e.g. bio's original 180) must still surface
    later-added plans (bio-181..310), not just the slugs that happened to have
    a discovery file at seed time. ``list_discovery_slugs_readonly`` provides
    the same reconciled view without the on-disk side effect for callers that
    must not write. Core A1 is refused: its plans are retired (#10171).
    """
    require_non_core_a1(tool="wiki_sources", tracks=[track])
    discovery_dir = CURRICULUM_DIR / track / "discovery"

    plan_files = _plan_files(track)
    if plan_files:
        _auto_generate_discovery(track, plan_files, discovery_dir)

    if discovery_dir.exists():
        return sorted(p.stem for p in discovery_dir.glob("*.yaml"))

    return []


def _auto_generate_discovery(
    track: str, plan_files: list, discovery_dir: Path
) -> None:
    """Generate discovery files from plan data when none exist.

    Extracts keywords from plan title, section names, objectives,
    and vocabulary hints to create minimal discovery files. Core A1 is refused (#10171):
    the track, any plan file in a core-A1 directory and a core-A1 target directory.
    """
    require_non_core_a1(
        tool="wiki_sources",
        tracks=[track],
        paths=[*map(Path, plan_files), discovery_dir / "target.yaml"],  # a file inside the target
    )
    from datetime import UTC, datetime

    from pipeline.vocab_helpers import extract_vocab_words

    discovery_dir.mkdir(parents=True, exist_ok=True)
    now = datetime.now(UTC).isoformat()
    count = 0

    for plan_path in plan_files:
        slug = plan_path.stem
        disc_path = discovery_dir / f"{slug}.yaml"
        if disc_path.exists():
            continue

        plan = yaml.safe_load(plan_path.read_text("utf-8"))
        if not plan or not isinstance(plan, dict):
            continue

        # Extract keywords
        keywords = []
        title = plan.get("title", "")
        if title:
            keywords.append(title)
        for section in (plan.get("content_outline") or []):
            if isinstance(section, dict):
                name = section.get("section", "")
                if name:
                    keywords.append(name)
        for obj in (plan.get("objectives") or []):
            if any("\u0400" <= c <= "\u04FF" for c in str(obj)):
                keywords.append(str(obj))
        for word in extract_vocab_words(plan.get("vocabulary_hints") or []):
            keywords.append(word)

        discovery = {
            "discovered_at": now,
            "query_keywords": keywords,
            "error": None,
            "warning": "Auto-generated from plan",
            "rag_chunks": [],
            "rag_literary": [],
        }

        with open(disc_path, "w", encoding="utf-8") as f:
            yaml.dump(discovery, f, allow_unicode=True, default_flow_style=False)
        count += 1

    if count:
        print(f"  📝 Auto-generated {count} discovery files for {track}")


def extract_source_refs(discovery: dict) -> dict[str, list[str]]:
    """Extract source references (chunk_ids) from a discovery file.

    Returns dict with keys: 'literary', 'textbook', 'image'.
    """
    refs: dict[str, list[str]] = {
        "literary": [],
        "textbook": [],
        "image": [],
    }
    for chunk in discovery.get("rag_literary", []):
        cid = chunk.get("chunk_id", "")
        if cid:
            refs["literary"].append(cid)
    for chunk in discovery.get("rag_chunks", []):
        cid = chunk.get("chunk_id", "")
        if cid:
            refs["textbook"].append(cid)
    for img in discovery.get("rag_images", []):
        iid = img.get("chunk_id", img.get("image_id", ""))
        if iid:
            refs["image"].append(iid)
    return refs


def find_literary_by_keywords(keywords: list[str]) -> list[Path]:
    """Find literary JSONL files whose names match any of the keywords.

    Uses fuzzy stem matching — e.g., keyword "shevchenko" matches
    "ukrlib-shevchenko.jsonl" and "wave7-shevchenko-ukraina-skhid-zakhid.jsonl".
    """
    all_files = list_literary_sources()
    matches = []
    for f in all_files:
        stem = f.stem.lower()
        for kw in keywords:
            if kw.lower() in stem:
                matches.append(f)
                break
    return matches


def find_literary_by_chunk_ids(chunk_ids: list[str]) -> dict[Path, list[str]]:
    """Map chunk IDs to their source JSONL files.

    Chunk IDs have a hash prefix (e.g., "04bf5f0f_c0000") that doesn't
    directly map to filenames. We need to scan files to find matches.

    For efficiency, builds an index on first call.

    Returns: {jsonl_path: [matching_chunk_ids]}
    """
    if not chunk_ids:
        return {}

    target_ids = set(chunk_ids)
    result: dict[Path, list[str]] = {}

    for jsonl_path in list_literary_sources():
        matched = []
        with open(jsonl_path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                # Quick check before full parse — chunk_id is near the start
                for cid in target_ids:
                    if cid in line:
                        chunk = json.loads(line)
                        if chunk.get("chunk_id") in target_ids:
                            matched.append(chunk["chunk_id"])
        if matched:
            result[jsonl_path] = matched
    return result


def _gather_discovery_sources_from_loaded(discovery: dict) -> dict:
    """Gather source material from an already-loaded discovery document.

    Returns:
        {
            "discovery": <parsed discovery dict>,
            "keywords": [query keywords],
            "literary_chunks": [chunk dicts from literary JSONLs],
            "textbook_chunks": [chunk dicts from textbook JSONLs],
            "literary_files": [Paths to matching literary JSONLs],
        }
    """
    keywords = discovery.get("query_keywords", [])

    # Gather inline chunks from discovery (already have text snippets)
    literary_chunks = discovery.get("rag_literary", [])
    textbook_chunks = discovery.get("rag_chunks", [])

    # Find full literary source files by keywords
    # Extract author/topic keywords from the query_keywords
    search_terms = []
    for kw in keywords[:3]:  # First few are usually topic-specific
        # Take individual words that look like names/topics
        for word in kw.split():
            if len(word) > 4 and word[0].isupper():
                search_terms.append(word.lower())

    literary_files = find_literary_by_keywords(search_terms) if search_terms else []

    return {
        "discovery": discovery,
        "keywords": keywords,
        "literary_chunks": literary_chunks,
        "textbook_chunks": textbook_chunks,
        "literary_files": literary_files,
    }


def gather_discovery_sources_readonly(track: str, slug: str) -> dict:
    """Gather discovery-backed source material without writing repo files."""
    discovery = load_discovery(track, slug)
    if not discovery:
        return {"error": f"No discovery file for {track}/{slug}"}
    return _gather_discovery_sources_from_loaded(discovery)


def gather_discovery_sources(track: str, slug: str) -> dict:
    """Gather all source material referenced by a discovery file."""
    return gather_discovery_sources_readonly(track, slug)
