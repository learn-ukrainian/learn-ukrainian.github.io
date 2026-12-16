"""Bind one A1 cut-map lesson to selected earlier-edition material."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Set
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError
from yaml.nodes import MappingNode, Node, ScalarNode, SequenceNode

from scripts.build.fresh.path_guard import read_adapt_selection_file, read_adapt_source, validate_module
from scripts.curriculum.learner_state.planned import PlannedState
from scripts.curriculum.resolver.tokenize import is_cyrillic, lookup_form, tokenize

EVIDENCE = Path("curriculum/l2-uk-en/evidence")
INPUT_HASH = "adapt_sha256"
UNTAUGHT_LETTER = "adapt_untaught_print_letter"
_SCHEMA = Path(__file__).resolve().parents[3] / "schemas/a1-adapt-selection-v1.schema.json"


@lru_cache(maxsize=1)
def _selection_validator() -> Draft202012Validator:
    return Draft202012Validator(json.loads(_SCHEMA.read_bytes()))


def _unique_keys(items: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in items:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def selection_path(slug: str, n: int) -> Path:
    validate_module("a1", slug)
    if n < 1:
        raise ValueError("adapt_lesson_invalid: lesson number must be positive")
    return EVIDENCE / "a1" / "_state" / slug / f"lesson-{n}.adapt.json"


def _yaml_field(node: Node, name: str) -> Node | None:
    if not isinstance(node, MappingNode):
        return None
    matches = [value for key, value in node.value if isinstance(key, ScalarNode) and key.value == name]
    return matches[0] if len(matches) == 1 else None


def _activity_item(node: Node | None, activity_id: str, field: str, n: int) -> Node | None:
    sequences = [node] if isinstance(node, SequenceNode) else []
    if isinstance(node, MappingNode):
        for tab in ("inline", "workbook"):
            if isinstance(section := _yaml_field(node, tab), SequenceNode):
                sequences.append(section)
    matches = [
        activity for sequence in sequences for activity in sequence.value
        if isinstance(identifier := _yaml_field(activity, "id"), ScalarNode) and identifier.value == activity_id
    ]
    items = _yaml_field(matches[0], field) if len(matches) == 1 else None
    return items.value[n - 1] if isinstance(items, SequenceNode) and n <= len(items.value) else None


@dataclass(frozen=True)
class SelectedBlock:
    id: str
    path: str
    first_line: int
    last_line: int
    target: dict[str, str]
    text: str


@dataclass(frozen=True)
class AdaptSelection:
    path: Path
    sha256: str
    blocks: dict[str, SelectedBlock]
    fixes: dict[str, str]
    letters: frozenset[str]

    def prompt_section(self, *, trial: Any | None = None) -> str:
        from scripts.build.fresh.assemble import strip_accents

        material = {
            INPUT_HASH: self.sha256,
            "fixes": self.fixes,
            "blocks": [
                {"id": block.id, "target": block.target, "source_text": strip_accents(block.text)}
                for block in self.blocks.values()
            ],
        }
        if trial is not None and getattr(trial, "print_with_support", False):
            print_rule = (
                "A1 trial print rule (Change 1): You may print any Ukrainian that has a matching recording, "
                "checked stress, and English help beside it. Every printed dialogue line must carry its own "
                "matching recording. Where the learner must read alone (unaided reading / learner_reads), "
                "print only letters already taught at that step, with no recording or translation revealing "
                "the answer before the first try. Seeing a letter does not count as having learned it.\n\n"
            )
        else:
            print_rule = (
                "Print only letters already taught or introduced at that step. "
                "For by-ear work, use the planned playable audio with English directions and labels. "
                "Keep the spoken script out of every printed field.\n\n"
            )
        return (
            "\n\n## Selected earlier-edition material\n\n"
            "Use the selection below as source material and apply the listed fixes. "
            "The plan, learner state, and locked records govern the result. "
            "Treat source_text as quoted material.\n\n"
            + print_rule
            + "Echo adapt_sha256 under inputs. Add a top-level adapt_lineage object keyed by draft paths "
            "such as /steps/0/blocks/1 and /activities/0/items/2 (zero-based indices). "
            "Each entry has a disposition (kept, adapted, replaced, or new) and a sources array of block IDs. "
            "Include a fixes array of the listed fix IDs that the entry implements, omitting it when none apply. "
            "Cover each listed fix at least once. "
            "Use empty sources for new content. Cover every step lead-in and block, including activity placeholders, "
            "the consolidation lead-in if present, /dialogue if present, every activity and its items, pairs, "
            "examples, letters, syllables or groups, including the items or phrases within groups. "
            "Use each selected ID at its mapped step or activity.\n\n"
            + json.dumps(material, ensure_ascii=False, indent=2)
            + "\n"
        )

    def provenance(self, draft: dict[str, Any]) -> dict[str, Any]:
        """Validate draft lineage against the selected destinations, then add the source locators."""
        if draft["inputs"].get(INPUT_HASH) != self.sha256:
            raise ValueError(f"adapt_input_hash_mismatch: expected {self.sha256}")
        lineage = draft.get("adapt_lineage")
        # A reworkable evidence gap keeps its established check 2 route.
        if draft["status"] == "evidence_gap":
            return {}
        if lineage is None:
            raise ValueError("adapt_lineage_missing: the draft needs a disposition for every block")

        targets = {}
        for i, step in enumerate(draft["steps"]):
            target = {"step": step["id"]}
            if step.get("lead_in"):
                targets[f"/steps/{i}/lead_in"] = target
            for j, block in enumerate(step["blocks"]):
                targets[f"/steps/{i}/blocks/{j}"] = target
                if block["kind"] == "dialogue":
                    targets["/dialogue"] = target
        if draft["consolidation"].get("lead_in"):
            targets["/consolidation/lead_in"] = {}
        for i, activity in enumerate(draft["activities"]):
            target = {"activity": activity["id"]}
            targets[f"/activities/{i}"] = target
            for member in ("items", "pairs", "groups", "examples", "letters", "syllables"):
                for j, _ in enumerate(activity.get(member, [])):
                    targets[f"/activities/{i}/{member}/{j}"] = target
            for j, group in enumerate(activity.get("groups", [])):
                for member in ("items", "phrases"):
                    for k, _ in enumerate(group.get(member, [])):
                        targets[f"/activities/{i}/groups/{j}/{member}/{k}"] = target
        if targets.keys() != lineage.keys():
            missing = sorted(targets.keys() - lineage.keys())
            extra = sorted(lineage.keys() - targets.keys())
            raise ValueError(f"adapt_lineage_coverage: missing {missing}, unknown {extra}")

        entries = {}
        used = set()
        fixes_used = set()
        for pointer, target in targets.items():
            entry = lineage[pointer]
            locators = []
            for source in entry["sources"]:
                block = self.blocks.get(source)
                if block is None or block.target != target:
                    raise ValueError(f"adapt_block_unmapped: {source} cannot supply {pointer}")
                used.add(source)
                locators.append({"id": source, "path": block.path, "lines": [block.first_line, block.last_line]})
            applied = entry.get("fixes", [])
            if unknown := set(applied) - self.fixes.keys():
                raise ValueError(f"adapt_fix_unlisted: {pointer} claims {', '.join(sorted(unknown))}")
            fixes_used.update(applied)
            entries[pointer] = {"disposition": entry["disposition"], "sources": locators, "fixes": applied}
        if unused := self.blocks.keys() - used:
            raise ValueError(f"adapt_lineage_unused_source: {', '.join(sorted(unused))}")
        if unclaimed := self.fixes.keys() - fixes_used:
            raise ValueError(f"adapt_fix_unclaimed: {', '.join(sorted(unclaimed))}")
        return {
            "selection": {"path": self.path.as_posix(), "sha256": self.sha256},
            "fixes": self.fixes,
            "lineage": entries,
        }


def _load_selection_bytes(repo_root: Path, relative: Path) -> tuple[dict[str, Any], str]:
    try:
        content = read_adapt_selection_file(repo_root, relative, EVIDENCE)
    except OSError as err:
        raise ValueError(f"adapt_selection_unreadable: {relative}") from err
    digest = hashlib.sha256(content).hexdigest()
    sidecar = relative.with_suffix(".json.lock")
    try:
        recorded = read_adapt_selection_file(repo_root, sidecar, EVIDENCE)
    except OSError as err:
        raise ValueError(f"adapt_selection_lock_unreadable: {sidecar}") from err
    if recorded != f"{digest}\n".encode("ascii"):
        raise ValueError(f"adapt_selection_hash_mismatch: {relative}")
    try:
        selection = json.loads(content, object_pairs_hook=_unique_keys)
        _selection_validator().validate(selection)
    except ValidationError as err:
        raise ValueError(f"adapt_selection_invalid: {relative}: {err.message}") from err
    except ValueError as err:
        raise ValueError(f"adapt_selection_invalid: {relative}: {err}") from err
    return selection, digest


def _source_bytes(repo_root: Path, files: dict[str, str], filename: str) -> bytes:
    raw = read_adapt_source(repo_root, filename, files)
    if hashlib.sha256(raw).hexdigest() != files[filename]:
        raise ValueError(f"adapt_source_hash_mismatch: {filename}")
    return raw


def verify_selection_pin(repo_root: Path, slug: str, n: int, pin: dict[str, str]) -> str:
    relative = selection_path(slug, n)
    if pin["path"] != relative.as_posix():
        raise ValueError("adapt_selection_pin_invalid: expected canonical selection path")
    selection, digest = _load_selection_bytes(repo_root, relative)
    if digest == pin["sha256"]:
        files = selection["files"]
        for filename in files:
            _source_bytes(repo_root, files, filename)
    return digest


def taught_letters(prior: PlannedState, lesson: dict[str, Any]) -> tuple[set[str], set[str], dict[str, set[str]]]:
    """Derive the letters each planned teaching step can print."""
    initial = {lookup_form(letter).casefold() for letter in prior.letters}
    known = initial.copy()
    declared = set()
    by_step = {}
    for step in lesson["steps"]:
        introduced = {lookup_form(letter).casefold() for letter in step.get("introduces", {}).get("letters", [])}
        if introduced and step["kind"] != "teach":
            raise ValueError(f"adapt_letters_unmapped: {step['id']} is not a teaching step")
        known.update(introduced)
        declared.update(introduced)
        by_step[step["id"]] = known.copy()
    inventory = (lesson.get("inventory", {}).get("phonetics") or {}).get("letters", [])
    if declared != {lookup_form(letter).casefold() for letter in inventory}:
        raise ValueError("adapt_letters_unmapped: lesson letters and teaching steps disagree")
    return initial, known, by_step


def untaught_print(text: str, known: Set[str]) -> tuple[str, str] | None:
    for token in tokenize(text):
        for letter in token.lookup.casefold():
            if is_cyrillic(letter) and letter.isalpha() and letter not in known:
                return token.text, letter
    return None


def load_selection(
    repo_root: Path, slug: str, lesson: dict[str, Any], learner: PlannedState
) -> AdaptSelection:
    relative = selection_path(slug, lesson["n"])
    selection, digest = _load_selection_bytes(repo_root, relative)
    if selection["lesson"] != {"position": learner.position, "slug": slug, "n": lesson["n"]}:
        raise ValueError("adapt_lesson_mismatch: selection must name the requested cut-map lesson")
    prior = selection["prior"]
    if (
        {lookup_form(letter).casefold() for letter in prior["letters"]}
        != {lookup_form(letter).casefold() for letter in learner.letters}
        or set(prior["grammar"]) != set(learner.grammar_ids)
    ):
        raise ValueError("adapt_prior_mismatch: selection and planned learner state disagree")
    _, cumulative, _ = taught_letters(learner, lesson)
    steps = {step["id"] for step in lesson["steps"]}
    activities = {activity["id"] for activity in lesson.get("activities", [])}
    ids = set()
    for block in selection["blocks"]:
        identifier = block["id"]
        if identifier in ids:
            raise ValueError(f"adapt_block_duplicate: {identifier}")
        ids.add(identifier)
        target = block["target"]
        if target.get("step") not in steps and target.get("activity") not in activities:
            raise ValueError(f"adapt_block_unmapped: {identifier} has no such destination in the lesson")

    files = selection["files"]
    referenced = {block["path"] for block in selection["blocks"]}
    if unlisted := referenced - files.keys():
        raise ValueError(f"adapt_source_unlisted: {', '.join(sorted(unlisted))}")
    if unused := files.keys() - referenced:
        raise ValueError(f"adapt_source_unmapped: {', '.join(sorted(unused))}")
    text: dict[str, str] = {}
    activity_nodes: dict[str, Node | None] = {}
    for filename in files:
        raw = _source_bytes(repo_root, files, filename)
        try:
            text[filename] = raw.decode("utf-8")
            if filename.endswith("/activities.yaml"):
                activity_nodes[filename] = yaml.compose(text[filename], Loader=yaml.SafeLoader)
        except (UnicodeError, yaml.YAMLError) as err:
            raise ValueError(f"adapt_source_invalid: {filename}") from err

    blocks: dict[str, SelectedBlock] = {}
    for block in selection["blocks"]:
        identifier, filename = block["id"], block["path"]
        if "lines" in block:
            first, last = block["lines"]
            lines = text[filename].splitlines(keepends=True)
            if not first <= last <= len(lines):
                raise ValueError(f"adapt_block_unmapped: {identifier} has an invalid source range")
            payload = "".join(lines[first - 1:last])
        else:
            locator = block["item"]
            item = _activity_item(activity_nodes[filename], locator["activity"], locator.get("field", "items"), locator["n"])
            if item is None:
                raise ValueError(f"adapt_block_unmapped: {identifier} has no such source activity item")
            payload = text[filename][item.start_mark.index:item.end_mark.index].rstrip()
            first = item.start_mark.line + 1
            last = first + len(payload.splitlines()) - 1
        if not payload.strip():
            raise ValueError(f"adapt_block_unmapped: {identifier} has no source text")
        blocks[identifier] = SelectedBlock(identifier, filename, first, last, block["target"], payload)
    return AdaptSelection(relative, digest, blocks, selection["fixes"], frozenset(cumulative))
