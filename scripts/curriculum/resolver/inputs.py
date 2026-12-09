"""The resolver's two inputs: the expanded document and the allowlist.

The expanded document (`lesson-<n>.expanded.yaml`) is written by the engine
(#8431 (f), E3; its schema is the engine's). The resolver checks only the
fields it consumes. The allowlist is the contract's: planned learner state
plus the lesson's `core` and `incidental`, by word-store record. The resolver
takes it as given and never widens it.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from scripts.curriculum.evidence import lock, registry
from scripts.curriculum.evidence.word_records import is_formula

from . import codes
from .tokenize import has_accent


class ResolverError(Exception):
    """A failure outcome that stops the whole run; carries the code."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


def canonical_sha256(data: Any) -> str:
    return hashlib.sha256(
        json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


@dataclass(frozen=True)
class Unit:
    index: int
    tab: str
    activity: str | None
    item: int | None
    block: int | str
    role: str
    text: str
    step: str | None = None

    def locator(self) -> dict[str, Any]:
        data: dict[str, Any] = {"tab": self.tab}
        if self.step is not None:
            data["step"] = self.step
        data.update({"activity": self.activity, "item": self.item, "block": self.block})
        return data


@dataclass(frozen=True)
class ExpandedDocument:
    lesson: dict[str, Any]
    units: tuple[Unit, ...]
    sha256: str

    @classmethod
    def from_data(cls, data: Any, *, sha256: str | None = None) -> ExpandedDocument:
        if not isinstance(data, dict) or not isinstance(data.get("units"), list):
            raise ResolverError(codes.INVALID_INPUT, "the expanded document must be a mapping with a 'units' list")
        lesson = data.get("lesson")
        if not (
            isinstance(lesson, dict)
            and isinstance(lesson.get("level"), str)
            and isinstance(lesson.get("slug"), str)
            and isinstance(lesson.get("n"), int)
        ):
            raise ResolverError(codes.INVALID_INPUT, "the expanded document needs lesson: {level, slug, n}")
        units = []
        for index, raw in enumerate(data["units"]):
            units.append(_unit(index, raw))
        digest = sha256 if sha256 is not None else hashlib.sha256(lock.yaml_bytes(data)).hexdigest()
        return cls({"level": lesson["level"], "slug": lesson["slug"], "n": lesson["n"]}, tuple(units), digest)

    @classmethod
    def load(cls, path: Path) -> ExpandedDocument:
        path = Path(path)
        if not path.is_file():
            raise ResolverError(codes.INVALID_INPUT, f"expanded document {str(path)!r} does not exist")
        if Path(f"{path}.lock").exists():
            lock.require(path)
        content = path.read_bytes()
        try:
            data = yaml.safe_load(content)
        except yaml.YAMLError as error:
            raise ResolverError(codes.INVALID_INPUT, f"{str(path)!r} is not valid YAML: {error}") from error
        return cls.from_data(data, sha256=hashlib.sha256(content).hexdigest())


def _unit(index: int, raw: Any) -> Unit:
    where = f"unit {index}"
    if not isinstance(raw, dict):
        raise ResolverError(codes.INVALID_INPUT, f"{where} is not a mapping")
    for key in ("tab", "activity", "item", "block", "role", "text"):
        if key not in raw:
            raise ResolverError(codes.INVALID_INPUT, f"{where} lacks {key!r}")
    if raw["tab"] not in codes.TABS:
        raise ResolverError(codes.INVALID_INPUT, f"{where} has unknown tab {raw['tab']!r}")
    if raw["role"] not in codes.ROLES:
        raise ResolverError(codes.INVALID_INPUT, f"{where} has unknown role {raw['role']!r}")
    if raw["activity"] is not None and not isinstance(raw["activity"], str):
        raise ResolverError(codes.INVALID_INPUT, f"{where} activity must be a string id or null")
    if raw["item"] is not None and (not isinstance(raw["item"], int) or isinstance(raw["item"], bool)):
        raise ResolverError(codes.INVALID_INPUT, f"{where} item must be an index or null")
    if isinstance(raw["block"], bool) or not isinstance(raw["block"], int | str):
        raise ResolverError(codes.INVALID_INPUT, f"{where} block must be an index or a field name")
    if not isinstance(raw["text"], str):
        raise ResolverError(codes.INVALID_INPUT, f"{where} text must be a string")
    step = raw.get("step")
    if step is not None and not isinstance(step, str):
        raise ResolverError(codes.INVALID_INPUT, f"{where} step must be a string id or null")
    unit = Unit(index, raw["tab"], raw["activity"], raw["item"], raw["block"], raw["role"], raw["text"], step=step)
    if has_accent(unit.text):
        raise ResolverError(
            codes.ACCENT_IN_INPUT,
            f"{where} {unit.locator()} carries a combining accent; the engine applies stress after "
            f"resolution: {unit.text!r}",
        )
    return unit


@dataclass(frozen=True)
class Allowlist:
    """Word-store records the lesson may use, plus what classification needs."""

    records: dict[str, dict[str, Any]]
    gloss_ids: frozenset[str]
    name_ids: frozenset[str]
    letters: frozenset[str]
    words_lock: str
    label: str
    formula_parts: dict[str, dict[str, Any]] = field(default_factory=dict)
    #: A `kind: about` lesson teaches no vocabulary: its quoted-term spans may print VESUM-attested,
    #: English-glossed display Ukrainian that no record holds (stream.py, `about_display`).
    display_terms: bool = False
    #: Declared single-letter spellings in the module's video records, keyed by evidence ID.
    video_letters: dict[str, tuple[str, ...]] = field(default_factory=dict)

    @classmethod
    def from_records(
        cls,
        records: list[dict[str, Any]],
        *,
        gloss_ids: frozenset[str] | set[str] = frozenset(),
        name_ids: frozenset[str] | set[str] = frozenset(),
        letters: frozenset[str] | set[str] = frozenset(),
        words_lock: str | None = None,
        label: str = "allowlist",
        formula_parts: dict[str, dict[str, Any]] | None = None,
        display_terms: bool = False,
        video_letters: dict[str, tuple[str, ...]] | None = None,
    ) -> Allowlist:
        by_id: dict[str, dict[str, Any]] = {}
        for record in records:
            if not isinstance(record, dict) or not isinstance(record.get("id"), str):
                raise ResolverError(codes.INVALID_INPUT, f"allowlist record without an id: {record!r}")
            registry.number(record["id"])
            if record["id"] in by_id:
                raise ResolverError(codes.INVALID_INPUT, f"allowlist lists {record['id']} twice")
            by_id[record["id"]] = record
        ordered = {rid: by_id[rid] for rid in sorted(by_id, key=registry.number)}
        ordered_parts: dict[str, dict[str, Any]] = {}
        if formula_parts:
            for pid, part_rec in formula_parts.items():
                if not isinstance(part_rec, dict) or part_rec.get("id") != pid:
                    raise ResolverError(codes.INVALID_INPUT, f"formula part record id mismatch for {pid!r}")
                registry.number(pid)
            ordered_parts = {pid: formula_parts[pid] for pid in sorted(formula_parts, key=registry.number)}
        digest = (
            words_lock
            if words_lock is not None
            else hashlib.sha256(lock.yaml_bytes(list(ordered.values()))).hexdigest()
        )
        return cls(
            ordered,
            frozenset(gloss_ids),
            frozenset(name_ids),
            frozenset(letter.lower() for letter in letters),
            digest,
            label,
            ordered_parts,
            display_terms,
            video_letters or {},
        )

    @classmethod
    def from_store(
        cls,
        store: dict[str, Any],
        ids: set[str] | frozenset[str],
        *,
        words_lock: str,
        **kwargs: Any,
    ) -> Allowlist:
        by_id = {record["id"]: record for record in store.get("words") or [] if isinstance(record, dict)}
        missing = sorted(set(ids) - set(by_id), key=registry.number)
        if missing:
            raise ResolverError(codes.UNKNOWN_WORD_ID, f"allowlist ids without a word-store record: {missing}")
        selected = [by_id[rid] for rid in ids]
        part_ids: set[str] = set()
        for record in selected:
            if is_formula(record):
                for part in record.get("parts") or []:
                    if isinstance(part, dict) and isinstance(part.get("word"), str):
                        part_ids.add(part["word"])
        missing_parts = sorted(part_ids - set(by_id), key=registry.number)
        if missing_parts:
            raise ResolverError(codes.UNKNOWN_WORD_ID, f"formula part ids without a word-store record: {missing_parts}")
        formula_parts = {pid: by_id[pid] for pid in sorted(part_ids, key=registry.number)}
        return cls.from_records(selected, words_lock=words_lock, formula_parts=formula_parts, **kwargs)

    @property
    def sha256(self) -> str:
        body: dict[str, Any] = {
            "records": list(self.records),
            "gloss_ids": sorted(self.gloss_ids, key=registry.number),
            "name_ids": sorted(self.name_ids, key=registry.number),
            "letters": sorted(self.letters),
        }
        if self.display_terms:
            # Only about lessons carry the key, so every other lesson's digest is unchanged.
            body["display_terms"] = True
        if self.video_letters:
            body["video_letters"] = self.video_letters
        return canonical_sha256(body)
