"""Content-addressed, reviewer-visible shared context for a schema-2 plan review."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

import yaml

from scripts.curriculum.arc.loader import ArcStaleError, load_arc
from scripts.curriculum.evidence import lock
from scripts.curriculum.evidence.words import record_hash
from scripts.curriculum.validate.loader import PlanError
from scripts.curriculum.validate.pack import load_words
from scripts.curriculum.validate.registry import load_registry
from scripts.curriculum.validate.validate import lesson_citations

TREE = "curriculum/l2-uk-en"
SNAPSHOT_PREFIX = "plan-review.shared-context"
SECTIONS = ("words", "grammar", "arc_neighbours", "arc_table", "decisions", "validate_outcome")


class ContextError(ValueError):
    def __init__(self, code: str, section: str, detail: str):
        self.code = code
        self.message = f"{section}: {detail}"
        super().__init__(f"{code}: {self.message}")


def unique_mapping(pairs: list[tuple]) -> dict:
    result: dict = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate mapping key {key!r}")
        result[key] = value
    return result


class _UniqueLoader(yaml.SafeLoader):
    pass


def _unique_yaml_mapping(loader: yaml.SafeLoader, node: yaml.MappingNode) -> dict:
    return unique_mapping(loader.construct_pairs(node, deep=True))


_UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _unique_yaml_mapping)


def read_tree_file(root: Path, path: Path) -> bytes:
    """Read the exact repo-relative path, refusing links or paths outside the checkout."""
    if not path.is_relative_to(root) or path.resolve() != path:
        raise ValueError(f"input path is not a literal checkout file: {path}")
    return path.read_bytes()


def _yaml(data: bytes | str) -> Any:
    return yaml.load(data, Loader=_UniqueLoader)


def _yaml_text(data: Any) -> str:
    return lock.yaml_bytes(data).decode("utf-8")


def snapshot_path(directory: Path, digest: str) -> Path:
    return directory / f"{SNAPSHOT_PREFIX}.{digest}.yaml"


def read_snapshot(root: Path, path: Path, digest: str) -> bytes:
    """Read the addressed bytes and their exact lock sidecar."""
    data = read_tree_file(root, path)
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError("the snapshot does not match its pin")
    if read_tree_file(root, Path(f"{path}.lock")) != f"{digest}\n".encode("ascii"):
        raise ValueError("the snapshot disagrees with its lock")
    return data


def snapshot_sections(data: bytes) -> dict[str, str]:
    sections = _yaml(data)
    if not isinstance(sections, dict) or set(sections) != set(SECTIONS) or not all(
        isinstance(value, str) and value.endswith("\n") for value in sections.values()
    ):
        raise ValueError("the snapshot must contain exactly the six rendered text sections")
    return sections


ARC_SECTION = re.compile(r"(?ms)^## 3\..*?(?=^## |\Z)")
PLAN_V4_SECTION_MAP = re.compile(r"(?ms)^## Section map\b.*?(?=^## |\Z)")
TABLE_SEPARATOR = re.compile(r"\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)*\|?")
A1_PLAN_V4_SOURCE_REL = "plans/a1-plan-v4.md"


def arc_table(arc_source: str, path: str) -> str:
    """The system-or-chunk / section-map table of the arc source, nothing else.

    Legacy arc documents keep that table under ``## 3.``; A1 Plan 4.1
    (``plans/a1-plan-v4.md``) keeps its section-level overview table under
    ``## Section map``. A source without the expected section or table is
    refused by name so another module's lesson detail cannot arrive with it.
    """
    is_plan_v4 = path == A1_PLAN_V4_SOURCE_REL or path.endswith("/a1-plan-v4.md")
    pattern = PLAN_V4_SECTION_MAP if is_plan_v4 else ARC_SECTION
    section_label = "section '## Section map'" if is_plan_v4 else "section 3 (system or chunk table)"
    section = pattern.search(arc_source)
    if section is None:
        raise ValueError(f"the arc source {path} has no {section_label}")
    tables: list[list[str]] = []
    current: list[str] = []
    for line in [*section.group(0).splitlines(), ""]:
        if line.lstrip().startswith("|"):
            current.append(line.strip())
        elif current:
            tables.append(current)
            current = []
    rendered = [
        "\n".join(rows)
        for rows in tables
        if len(rows) >= 3 and TABLE_SEPARATOR.fullmatch(rows[1].strip().replace(" ", ""))
    ]
    if not rendered:
        raise ValueError(f"{section_label} of the arc source {path} holds no table")
    return "\n\n".join(rendered)


def neighbour_positions(arc: Any, position: Any) -> list[Any]:
    positions = arc.get("positions", []) if isinstance(arc, dict) else []
    if position is None:
        return positions
    return [
        item
        for item in positions
        if isinstance(item, dict)
        and isinstance(item.get("position"), int)
        and abs(item["position"] - int(position)) <= 1
    ]


def _index(rows: Any, key: str, pattern: str, section: str) -> dict[str, dict]:
    if not isinstance(rows, list):
        raise ValueError("expected a list of records")
    records: dict[str, dict] = {}
    for row in rows:
        identity = row.get(key) if isinstance(row, dict) else None
        if not isinstance(identity, str) or not re.fullmatch(pattern, identity):
            raise ValueError(f"malformed record id {identity!r}")
        if identity in records:
            raise ContextError("cited_record_ambiguous", section, identity)
        records[identity] = row
    return records


def _required_records(available: dict[str, dict], ids: set[str], section: str) -> dict[str, dict]:
    missing = ids - available.keys()
    if missing:
        raise ContextError("cited_record_missing", section, ", ".join(sorted(missing)))
    return {identifier: available[identifier] for identifier in sorted(ids)}


def _words(root: Path, level: str, citations: set[str]) -> str:
    path = root / TREE / "evidence" / level / "_words.yaml"
    data = read_tree_file(root, path)
    digest = hashlib.sha256(data).hexdigest()
    if read_tree_file(root, Path(f"{path}.lock")) != f"{digest}\n".encode("ascii"):
        raise ValueError("the word store disagrees with its lock")
    store = _yaml(data)
    records = _index(store["words"], "id", r"W-[0-9]+", "words")
    load_words(path)
    return _yaml_text(_required_records(records, citations, "words"))


def _grammar(root: Path, level: str, position: int, plan: dict, citations: set[str]) -> str:
    path = root / TREE / "lesson-plans" / level / "_grammar.yaml"
    rows = _yaml(read_tree_file(root, path))
    records = _index(rows, "id", rf"G-{re.escape(level)}-[0-9]{{3}}", "grammar")
    failures: list = []
    registry = load_registry(path, level, failures)
    if registry is None or failures:
        raise ValueError(failures[0].render() if failures else "the grammar registry is missing")
    parsed, _ = registry
    for lesson in plan["lessons"]:
        for step in lesson["steps"]:
            for field in ("introduces", "uses"):
                citations.update((step.get(field) or {}).get("grammar") or [])
    required = _required_records(records, citations, "grammar")
    retired = sorted(identity for identity, row in required.items() if row.get("superseded_by"))
    if retired:
        raise ContextError("cited_record_retired", "grammar", ", ".join(retired))
    return _yaml_text([
        records[row.id] for row in parsed if row.position <= position or row.id in required
    ])


def _decisions(root: Path, level: str) -> str:
    path = root / TREE / "lesson-plans" / level / "_decisions.yaml"
    document = _yaml(read_tree_file(root, path))
    sources = document["sources"]
    if document.get("schema") != 1 or document.get("level") != level or not isinstance(sources, list) or not sources:
        raise ValueError("expected the generated decisions record for this level")
    for source in sources:
        text = source["text"]
        if not isinstance(source["doc"], str) or not isinstance(text, str) or not text.strip():
            raise ValueError("a decisions source has no document or text")
        if hashlib.sha256(text.encode("utf-8")).hexdigest() != source["section_sha256"]:
            raise ValueError(f"section_sha256 disagrees with the decisions text in {source['doc']}")
        del source["doc_sha256"]
    del document["generator"]
    return _yaml_text(document)


def project(root: Path, level: str, slug: str, plan: dict) -> dict[str, str]:
    """Build the single projection used by the writer and live comparisons."""
    section = "plan"
    try:
        position = plan["arc_ref"]["position"]
        citations = {identifier for lesson in plan["lessons"] for _, identifier in lesson_citations(lesson)}
        section = "words"
        words = _words(root, level, {identifier for identifier in citations if identifier.startswith("W-")})
        section = "grammar"
        grammar = _grammar(
            root, level, position, plan, {identifier for identifier in citations if identifier.startswith("G-")}
        )
        section = "arc_neighbours"
        arc_path = root / TREE / "lesson-plans" / level / "_arc.yaml"
        arc = _yaml(read_tree_file(root, arc_path))
        positions = arc["positions"]
        if not isinstance(positions, list) or not positions or any(
            not isinstance(row, dict) or type(row.get("position")) is not int or not isinstance(row.get("slug"), str)
            for row in positions
        ):
            raise ValueError("the arc positions are malformed")
        numbers = {row["position"] for row in positions}
        if len(numbers) != len(positions) or not any(
            row["position"] == position and row["slug"] == slug for row in positions
        ):
            raise ValueError(f"position {position} is ambiguous or does not identify {slug}")
        neighbours = neighbour_positions(arc, position)
        section = "arc_table"
        allowed_sources = {f"docs/epics/fresh-build-{level}-arc.md"}
        if level == "a1":
            allowed_sources.add(A1_PLAN_V4_SOURCE_REL)
        recorded_source = arc["source"]["path"]
        if recorded_source not in allowed_sources:
            expected = " or ".join(sorted(allowed_sources))
            raise ValueError(f"the arc source must be {expected}")
        source_path = root / recorded_source
        source = read_tree_file(root, source_path)
        load_arc(level, arc_path=arc_path, doc_path=source_path)
        table = arc_table(source.decode("utf-8"), source_path.relative_to(root).as_posix())
        section = "decisions"
        decisions = _decisions(root, level)
        return {
            "words": words,
            "grammar": grammar,
            "arc_neighbours": _yaml_text(neighbours),
            "arc_table": table + "\n",
            "decisions": decisions,
        }
    except ContextError:
        raise
    except (OSError, ValueError, ArcStaleError, PlanError, yaml.YAMLError, KeyError, TypeError, AttributeError) as error:
        raise ContextError("shared_context_unavailable", section, str(error)) from error


def differences(old_bytes: bytes, new_bytes: bytes) -> dict[str, str]:
    """Name sections and changed record, position or outcome ids."""
    old, new = snapshot_sections(old_bytes), snapshot_sections(new_bytes)
    result = {}
    for section in SECTIONS:
        if old[section] == new[section]:
            continue
        ids: list[str] = []
        if section == "words":
            before, after = (_yaml(doc[section]) for doc in (old, new))
            ids = [
                identity for identity in sorted(before.keys() | after.keys())
                if (record_hash(before[identity], identity) if identity in before else None)
                != (record_hash(after[identity], identity) if identity in after else None)
            ]
        elif section in {"grammar", "arc_neighbours"}:
            key = "id" if section == "grammar" else "position"
            before, after = ({row[key]: row for row in _yaml(doc[section])} for doc in (old, new))
            ids = [str(identity) for identity in sorted(before.keys() | after.keys()) if before.get(identity) != after.get(identity)]
        elif section == "validate_outcome":
            before, after = (json.loads(doc[section]) for doc in (old, new))
            ids = sorted({
                row["code"] for key in ("notes", "not_checked", "failures", "waivers")
                for first, second in ((before, after), (after, before))
                for row in first[key] if row not in second[key]
            } | {key for key in before if isinstance(before[key], dict) and before[key] != after[key]})
        result[section] = "shared_context_changed" + (": " + ", ".join(ids) if ids else "")
    return result
