"""Validate a lesson draft (``lesson-draft-v1``) — check 1 of the writer contract (#8431 r3 §7).

Two layers, both deterministic and both plan-free:

1. **Schema** — ``schemas/lesson-draft-<level>-v1.schema.json`` (generated; see
   :mod:`gen_draft_schemas`), with the per-type activity definitions of
   ``schemas/activities-<level>.schema.json`` reachable by ``$ref``.
2. **Code checks** — the invariants JSON Schema cannot express, each named in
   :data:`CODE_CHECKS` so that a failure report says which layer found it.

What this proves is the draft's shape and its declared gaps (contract principle 5). Whether the
step ids, activity ids, ``dialogue.step`` and the evidence-use set arithmetic match the *plan*
is the structure gate (§2, engine E3); this module only takes the plan's activity ``type`` map
when the caller has it, to bind each activity's payload to its exact per-type shape.
"""

from __future__ import annotations

import json
import re
import unicodedata
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from jsonschema import Draft7Validator, Draft202012Validator
from jsonschema.exceptions import best_match
from referencing import Registry, Resource

from scripts.build.fresh.gen_draft_schemas import (
    A1_RECORD_CHOICE_ITEM,
    A1_RECORD_CHOICE_TYPES,
    LEVELS,
    META_KEYS,
    SCHEMAS_DIR,
    draft_schema_filename,
    level_activity_types,
)
from scripts.build.fresh.path_guard import checked_existing_path

SCHEMA_BASE_URI = "https://learn-ukrainian.github.io/schemas/"

#: The inline-markup contract (#8431 r3 §1d, §6) and the accent ban (§3), as the schema's text
#: pattern states it: runs of characters without braces or combining accents, gloss references
#: ``{{gloss:W-<digits>}}`` and quoted-term spans ``{{uk:…}}`` whose content has neither braces
#: nor accents. A token cannot carry both markups; spans do not nest; a stray brace fails.
INLINE_MARKUP_RE = re.compile(r"^(?:[^{}\u0300\u0301]|\{\{gloss:W-[0-9]+\}\}|\{\{uk:[^{}\u0300\u0301]+\}\})*$")
#: Inside an activity payload the level schemas keep their own blank markers — `____`, `{answer}`
#: and `{gap}` in fill-in / cloze sentences, `{{N}}` numbered cloze blanks — so there the rule is:
#: every `{{…}}` token is a gloss reference, a quoted-term span or a numbered blank, single-brace
#: markers are the level schema's, nothing nests, and the accent ban still holds (E1 choice; the
#: contract fixes the markup for writer text fields and leaves item syntax to the level schemas).
ACTIVITY_MARKUP_RE = re.compile(
    r"^(?:[^{}\u0300\u0301]|\{[^{}\u0300\u0301]*\}|\{\{gloss:W-[0-9]+\}\}|\{\{uk:[^{}\u0300\u0301]+\}\}|\{\{[0-9]+\}\})*$"
)
GLOSS_RE = re.compile(r"\{\{gloss:(W-[0-9]+)\}\}")
UK_SPAN_RE = re.compile(r"\{\{uk:([^{}\u0300\u0301]+)\}\}")
COMBINING_ACCENTS = ("\u0300", "\u0301")

#: The invariants validated by code, not by the schema (contract §2, §3, §4, §1c).
CODE_CHECKS: tuple[tuple[str, str], ...] = (
    ("no_combining_accent", "no U+0300/U+0301 in any string of the draft, activity items included (§3)"),
    (
        "no_markdown_image",
        "no string of the draft carries Markdown image syntax `![`; a picture comes only from an `image` block (#13687)",
    ),
    (
        "inline_markup",
        "every string of the draft matches INLINE_MARKUP_RE; activity payload strings match ACTIVITY_MARKUP_RE (§1d, §6)",
    ),
    ("step_ids_unique", "step ids are unique within the draft"),
    ("activity_ids_unique", "activity ids are unique within the draft"),
    ("activity_ref_declared", "every `activity` block and consolidation entry names an id declared in `activities`"),
    ("activity_declared_used", "every declared activity is placed once — in a step or in consolidation"),
    (
        "dialogue_block_once",
        "a `dialogue` block appears at most once, and exactly when top-level `dialogue` is present",
    ),
    ("bilingual_equal_length", "`bilingual.uk` and `bilingual.en` have equal length (§2)"),
    ("translation_en_length", "`dialogue.translation_en` has one entry per line, or is absent (§2)"),
    ("gap_steps_exist", "every `gaps[].step` is a step of the draft (§4)"),
    ("gap_steps_empty", "the steps with empty blocks are exactly the steps named in `gaps` (§4)"),
    (
        "activity_items_per_type",
        "given the plan's type map, each activity's payload validates against its `<type>-<level>` definition (§1c)",
    ),
    (
        "activity_fresh_constraints",
        "a fresh-build payload whose plan type has an entry in schemas/fresh-activity-constraints-v1.json meets that entry (R-19); existing modules are not validated here",
    ),
)

#: Loaded once. The test validates this document against :data:`FRESH_CONSTRAINTS_META`.
FRESH_CONSTRAINTS_NAME = "fresh-activity-constraints-v1.json"
FRESH_CONSTRAINTS_META: dict = {
    "$schema": "http://json-schema.org/draft-07/schema#",
    "type": "object",
    "additionalProperties": False,
    "required": [
        "version",
        "blank_marker",
        "record_pattern",
        "answer_tags_min_length",
        "orthography_lists",
        "b2_true_false_cap",
        "by_type",
        "plan_option_sources",
    ],
    "properties": {
        "version": {"const": 3},
        "blank_marker": {"type": "string", "minLength": 1},
        "record_pattern": {"const": "^W-[0-9]*[1-9][0-9]*$"},
        "answer_tags_min_length": {"const": 1},
        "orthography_lists": {
            "type": "array",
            "minItems": 5,
            "maxItems": 5,
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["id", "options", "record_id"],
                "properties": {
                    "id": {"type": "string", "minLength": 1},
                    "options": {"type": "array", "minItems": 2, "maxItems": 2, "items": {"type": "string"}},
                    "record_id": {"type": "string", "minLength": 1},
                    "also_record_id": {"type": "string", "minLength": 1},
                },
            },
        },
        "deferred": {"type": "string", "minLength": 1},
        "b2_true_false_cap": {
            "type": "object",
            "additionalProperties": False,
            "required": ["applied", "why"],
            "properties": {
                "applied": {"const": False},
                "why": {"type": "string", "minLength": 1},
            },
        },
        "by_type": {"type": "object", "minProperties": 1},
        "plan_option_sources": {
            "type": "object",
            "additionalProperties": {"type": "array", "items": {"type": "string"}},
        },
    },
}


@dataclass(frozen=True)
class DraftError:
    """One machine-readable failure of check 1: which check, where, why."""

    check: str
    path: str
    reason: str

    def as_dict(self) -> dict[str, str]:
        return {"check": self.check, "path": self.path, "reason": self.reason}


@dataclass
class DraftValidationError(ValueError):
    errors: list[DraftError] = field(default_factory=list)

    def __str__(self) -> str:  # pragma: no cover - message only
        return "; ".join(f"{e.check}@{e.path}: {e.reason}" for e in self.errors)


def _pointer(parts: Iterator | list) -> str:
    return "/" + "/".join(str(p) for p in parts)


@lru_cache(maxsize=8)
def _registry_for(schemas_dir: str) -> Registry:
    """A registry over every ``schemas/*.json`` file, keyed by ``$id`` and by base-relative name."""
    root = Path(schemas_dir)

    def retrieve(uri: str) -> Resource:
        name = uri.split("#", 1)[0].rsplit("/", 1)[-1]
        path = root / name
        if root == SCHEMAS_DIR:
            path = checked_existing_path(SCHEMAS_DIR.parent, path, "schemas")
        if not path.exists():
            raise LookupError(f"no schema file for {uri!r} under {root}")
        with path.open(encoding="utf-8") as handle:
            return Resource.from_contents(json.load(handle))

    return Registry(retrieve=retrieve)


def load_schema(name: str, schemas_dir: Path | None = None) -> dict:
    path = (schemas_dir or SCHEMAS_DIR) / name
    if schemas_dir is None or schemas_dir == SCHEMAS_DIR:
        path = checked_existing_path(SCHEMAS_DIR.parent, path, "schemas")
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def draft_validator(level: str | None, schemas_dir: Path | None = None) -> Draft202012Validator:
    """The 2020-12 validator for the level's draft schema (or the level-agnostic one)."""
    schemas_dir = schemas_dir or SCHEMAS_DIR
    schema = load_schema(draft_schema_filename(level), schemas_dir)
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema, registry=_registry_for(str(schemas_dir)))


def activity_definitions(level: str, schemas_dir: Path | None = None) -> dict[str, dict]:
    """``{type: definition}`` for the level allowlist, resolved from the level schema."""
    level_schema = load_schema(f"activities-{level}.schema.json", schemas_dir)
    types = level_activity_types(level, level_schema)
    return {t: level_schema["definitions"][f"{t}-{level}"] for t in types}


def activity_payload_schema(definition: dict) -> dict:
    """The per-type definition with the meta keys removed — the shape the draft's payload must fit.

    ``type``, ``placement``, ``title``, ``notes`` and the gate flags belong to the plan or the
    engine (contract §2); ``id`` and ``instruction`` are validated by the draft schema.
    """
    properties = {k: v for k, v in definition.get("properties", {}).items() if k not in META_KEYS}
    derived: dict = {
        "type": "object",
        "additionalProperties": False,
        "properties": properties,
        "required": [k for k in definition.get("required", []) if k not in META_KEYS],
    }
    for keyword in ("allOf", "anyOf", "oneOf", "if", "then", "else", "not", "dependentRequired"):
        if keyword in definition:
            derived[keyword] = definition[keyword]
    return derived


@lru_cache(maxsize=8)
def load_fresh_constraints(schemas_dir: str) -> dict:
    """The fresh-build constraint document, loaded once per schemas directory and checked against its meta-schema."""
    with (Path(schemas_dir) / FRESH_CONSTRAINTS_NAME).open(encoding="utf-8") as handle:
        data = json.load(handle)
    validator = Draft7Validator(FRESH_CONSTRAINTS_META)
    failures = sorted(validator.iter_errors(data), key=lambda error: [str(part) for part in error.absolute_path])
    if failures:
        detail = "; ".join(f"{_pointer(error.absolute_path)}: {error.message}" for error in failures)
        raise ValueError(f"{FRESH_CONSTRAINTS_NAME} does not match its meta-schema: {detail}")
    return data


def _required_item_fields(errors: list[DraftError], key: str, item: dict, path: str, rule: dict) -> None:
    """Apply the field-presence part of one fresh ``by_type`` rule."""
    required = list(rule.get("required_item_fields", []))
    if "options" in item:
        required.extend(rule.get("required_item_fields_if_options", []))
    for field_name in dict.fromkeys(required):
        if field_name not in item:
            errors.append(
                DraftError(
                    "activity_fresh_constraints",
                    path + "/" + field_name,
                    f"{key}: required_item_field_missing ({field_name})",
                )
            )


def _alias_conflicts(errors: list[DraftError], key: str, item: dict, path: str) -> None:
    """Reject contradictory spellings of the same answer field in fresh drafts."""
    if "correct" in item and "answer" in item:
        correct, answer = item["correct"], item["answer"]
        equivalent = correct == answer
        if isinstance(correct, int) and not isinstance(correct, bool) and isinstance(answer, str):
            options = item.get("options")
            if isinstance(options, list) and 0 <= correct < len(options):
                option = options[correct]
                if isinstance(option, dict):
                    option = option.get("text")
                equivalent = option == answer
        if not equivalent:
            errors.append(
                DraftError(
                    "activity_fresh_constraints",
                    path + "/answer",
                    f"{key}: conflicting_answer_aliases (correct vs answer)",
                )
            )
    if "correction" in item and "answer" in item and item["correction"] != item["answer"]:
        errors.append(
            DraftError(
                "activity_fresh_constraints",
                path + "/answer",
                f"{key}: conflicting_answer_aliases (correction vs answer)",
            )
        )


def _activity_fresh_constraint_errors(
    draft: dict,
    level: str,
    schemas_dir: Path | None,
    activity_types: Mapping[str, str],
) -> list[DraftError]:
    """Code check ``activity_fresh_constraints``.

    ``activity_payload_schema`` only restates a level-schema definition (it keeps ``properties`` and
    drops plan meta keys). The constraint file is not that shape: a blank count, a closed option
    list, and a per-activity item cap are not properties it can require. This check applies them
    with its own walk. It runs only for a plan type that has an entry, so existing modules — which
    never pass through draft validation — are untouched.
    """
    data = load_fresh_constraints(str(schemas_dir or SCHEMAS_DIR))
    by_type = data["by_type"]
    blank_re = re.compile(data["blank_marker"])
    record_re = re.compile(data["record_pattern"])
    tags_min = data["answer_tags_min_length"]
    lists = data["orthography_lists"]
    errors: list[DraftError] = []
    for a_index, activity in enumerate(draft.get("activities", [])):
        path = f"/activities/{a_index}"
        if not isinstance(activity, dict):
            continue
        type_name = activity_types.get(activity.get("id"))
        if type_name is None:
            continue
        key = f"{type_name}-{level}"
        rule = by_type.get(key)
        if rule is None:
            continue
        if rule.get("forbidden"):
            errors.append(DraftError("activity_fresh_constraints", path + "/type", f"{key}: forbidden in fresh drafts"))
            continue
        for field_name in rule.get("required_activity_fields", []):
            if field_name not in activity:
                errors.append(
                    DraftError(
                        "activity_fresh_constraints",
                        path + "/" + field_name,
                        f"{key}: required_activity_field_missing ({field_name})",
                    )
                )
        items = activity.get("items")
        items_max = rule.get("items_max")
        if items_max is not None and isinstance(items, list) and len(items) > items_max:
            errors.append(
                DraftError(
                    "activity_fresh_constraints",
                    path + "/items",
                    f"{key}: {len(items)} items exceeds the cap of {items_max}",
                )
            )
        groups = activity.get("groups")
        if isinstance(groups, list):
            for g_index, group in enumerate(groups):
                if not isinstance(group, dict):
                    continue
                group_path = f"{path}/groups/{g_index}"
                for field_name in rule.get("required_group_fields", []):
                    if field_name not in group:
                        errors.append(
                            DraftError(
                                "activity_fresh_constraints",
                                group_path + "/" + field_name,
                                f"{key}: required_group_field_missing ({field_name})",
                            )
                        )
                entries = group.get("items")
                if rule.get("group_entry_shape") == "object" and isinstance(entries, list):
                    for e_index, entry in enumerate(entries):
                        entry_path = f"{group_path}/items/{e_index}"
                        if not isinstance(entry, dict):
                            errors.append(
                                DraftError(
                                    "activity_fresh_constraints",
                                    entry_path,
                                    f"{key}: group_entry_must_be_object",
                                )
                            )
                            continue
                        for field_name in rule.get("required_group_entry_fields", []):
                            if field_name not in entry:
                                errors.append(
                                    DraftError(
                                        "activity_fresh_constraints",
                                        entry_path + "/" + field_name,
                                        f"{key}: required_group_entry_field_missing ({field_name})",
                                    )
                                )
        pairs = activity.get("pairs")
        if isinstance(pairs, list):
            role_rule = rule.get("record_field_by_side_role", {})
            for p_index, pair in enumerate(pairs):
                if not isinstance(pair, dict):
                    continue
                pair_path = f"{path}/pairs/{p_index}"
                for field_name in rule.get("required_pair_fields", []):
                    if field_name not in pair:
                        errors.append(
                            DraftError(
                                "activity_fresh_constraints",
                                pair_path + "/" + field_name,
                                f"{key}: required_pair_field_missing ({field_name})",
                            )
                        )
                for role_name, record_name in (
                    ("left_role", role_rule.get("left_role")),
                    ("right_role", role_rule.get("right_role")),
                ):
                    if record_name and activity.get(role_name) == role_rule.get("when") and record_name not in pair:
                        errors.append(
                            DraftError(
                                "activity_fresh_constraints",
                                pair_path + "/" + record_name,
                                f"{key}: required_pair_record_missing ({record_name})",
                            )
                        )
        modes = rule.get("modes", {})
        if not isinstance(items, list):
            if "modes" in rule:
                errors.append(DraftError("activity_fresh_constraints", path + "/items", f"{key}: items must be a list"))
            items = []
        for i_index, item in enumerate(items):
            item_path = f"{path}/items/{i_index}"
            if not isinstance(item, dict):
                # Item shape belongs to the level activity schema. Some families
                # (order, for example) admit strings; these rules constrain objects.
                # Malformed strings/objects still fail activity_items_per_type.
                continue
            if level == "a1" and "options_from" in item:
                declared_kinds = rule.get("record_option_sources", {}).get(item["options_from"])
                admitted_kinds = (
                    {declared_kinds}
                    if isinstance(declared_kinds, str)
                    else set(declared_kinds)
                    if isinstance(declared_kinds, list)
                    else set()
                )
                if item["kind"] not in admitted_kinds:
                    errors.append(DraftError(
                        "activity_fresh_constraints",
                        item_path + "/options_from",
                        f"{key}: choice_source_not_admitted ({item['kind']}/{item['options_from']})",
                    ))
                continue
            _required_item_fields(errors, key, item, item_path, rule)
            _alias_conflicts(errors, key, item, item_path)
            if rule.get("options_mode_forbids") and "options" in item:
                for field_name in rule["options_mode_forbids"]:
                    if field_name in item:
                        errors.append(
                            DraftError(
                                "activity_fresh_constraints",
                                item_path + "/" + field_name,
                                f"{key}: options_mode_forbids_field ({field_name})",
                            )
                        )
            if rule.get("options_mode_exactly_one_correct") and isinstance(item.get("options"), list):
                correct_count = sum(
                    isinstance(option, dict) and option.get("correct") is True for option in item["options"]
                )
                if correct_count != 1:
                    errors.append(
                        DraftError(
                            "activity_fresh_constraints",
                            item_path + "/options",
                            f"{key}: options_mode_requires_exactly_one_correct ({correct_count} found)",
                        )
                    )
            sentence = item.get("sentence")
            blank_count = len(blank_re.findall(sentence)) if isinstance(sentence, str) else 0
            if "sentence_blanks" in rule and blank_count != rule["sentence_blanks"]:
                errors.append(
                    DraftError(
                        "activity_fresh_constraints",
                        item_path + "/sentence",
                        f"{key}: sentence must contain exactly {rule['sentence_blanks']} blank marker ({blank_count} found)",
                    )
                )
            mode = item.get("mode")
            kind = item.get("kind")
            allowed_kinds = rule.get("allowed_kinds")
            if "options" in item and "allowed_kinds_if_options" in rule:
                allowed_kinds = rule["allowed_kinds_if_options"]
            elif mode in rule.get("allowed_kinds_by_mode", {}):
                allowed_kinds = rule["allowed_kinds_by_mode"][mode]
            if allowed_kinds is not None and kind not in allowed_kinds:
                errors.append(
                    DraftError(
                        "activity_fresh_constraints",
                        item_path + "/kind",
                        f"{key}: kind_not_admitted ({kind!r})",
                    )
                )
            if rule.get("kind_is") is not None and kind != rule["kind_is"]:
                errors.append(
                    DraftError(
                        "activity_fresh_constraints",
                        item_path + "/kind",
                        f"{key}: kind_must_be_{rule['kind_is']} ({kind!r})",
                    )
                )
            expected_kinds = rule.get("mode_kind", {}).get(mode)
            if expected_kinds is not None and kind not in expected_kinds:
                errors.append(
                    DraftError(
                        "activity_fresh_constraints",
                        item_path + "/kind",
                        f"{key}: kind_not_admitted_for_mode ({mode}: {kind!r})",
                    )
                )
            kind_fields = rule.get("required_item_fields_by_kind", {})
            if "options" in item and "required_item_fields_by_kind_if_options" in rule:
                kind_fields = rule["required_item_fields_by_kind_if_options"]
            for field_name in kind_fields.get(kind, []):
                if field_name not in item:
                    errors.append(
                        DraftError(
                            "activity_fresh_constraints",
                            item_path + "/" + field_name,
                            f"{key}: required_kind_field_missing ({field_name}; kind={kind})",
                        )
                    )
            if rule.get("option_why_length") is not None:
                feedback = item.get("option_why")
                if isinstance(feedback, list) and len(feedback) != rule["option_why_length"]:
                    errors.append(
                        DraftError(
                            "activity_fresh_constraints",
                            item_path + "/option_why",
                            f"{key}: option_why_length_mismatch (expected {rule['option_why_length']})",
                        )
                    )
            if "modes" not in rule:
                continue
            required_by_mode = rule.get("required_item_fields_by_mode", {}).get(mode, [])
            for field_name in required_by_mode:
                if field_name not in item:
                    errors.append(
                        DraftError(
                            "activity_fresh_constraints",
                            item_path + "/" + field_name,
                            f"{key}: required_mode_field_missing ({field_name}; mode={mode})",
                        )
                    )
            if mode not in modes:
                if mode == "orthography":
                    reason = f"{key}: orthography is admitted only at a1"
                elif mode is None:
                    reason = f"{key}: mode is required"
                else:
                    reason = f"{key}: mode {mode!r} is not admitted"
                errors.append(DraftError("activity_fresh_constraints", item_path + "/mode", reason))
                continue
            spec = modes[mode]
            if "options_min" in spec:
                record = item.get("record")
                if not isinstance(record, str) or record_re.fullmatch(record) is None:
                    errors.append(
                        DraftError(
                            "activity_fresh_constraints",
                            item_path + "/record",
                            f"{key}: form-choice requires record matching {data['record_pattern']}",
                        )
                    )
                tags = item.get("answer_tags")
                if not isinstance(tags, str) or len(tags) < tags_min:
                    errors.append(
                        DraftError(
                            "activity_fresh_constraints",
                            item_path + "/answer_tags",
                            f"{key}: form-choice requires answer_tags with minLength {tags_min}",
                        )
                    )
                options = item.get("options")
                if not isinstance(options, list) or not spec["options_min"] <= len(options) <= spec["options_max"]:
                    errors.append(
                        DraftError(
                            "activity_fresh_constraints",
                            item_path + "/options",
                            f"{key}: form-choice options must have {spec['options_min']} to {spec['options_max']} entries",
                        )
                    )
            elif spec.get("options_from") == "orthography_lists":
                # Canonical apostrophe translation table is scripts.build.linear_pipeline._VESUM_APOSTROPHE_TRANSLATION.
                # Imported lazily so importing draft_schema does not incur importing linear_pipeline.
                from scripts.build.linear_pipeline import _VESUM_APOSTROPHE_TRANSLATION

                options = item.get("options")
                match = None
                if isinstance(options, list) and all(isinstance(o, str) for o in options):
                    norm_options = [opt.translate(_VESUM_APOSTROPHE_TRANSLATION) for opt in options]
                    norm_options_set = set(norm_options)
                    for entry in lists:
                        entry_options = [
                            opt.translate(_VESUM_APOSTROPHE_TRANSLATION) if isinstance(opt, str) else opt
                            for opt in entry["options"]
                        ]
                        if len(options) == len(entry["options"]) and norm_options_set == set(entry_options):
                            match = entry
                            break
                if match is None:
                    errors.append(
                        DraftError(
                            "activity_fresh_constraints",
                            item_path + "/options",
                            f"{key}: orthography options must equal exactly one closed list",
                        )
                    )
                else:
                    raw_answer = item.get("answer")
                    if not isinstance(raw_answer, str):
                        errors.append(
                            DraftError(
                                "activity_fresh_constraints",
                                item_path + "/answer",
                                f"{key}: orthography answer is outside its option list",
                            )
                        )
                    else:
                        norm_answer = raw_answer.translate(_VESUM_APOSTROPHE_TRANSLATION)
                        entry_options_set = {
                            opt.translate(_VESUM_APOSTROPHE_TRANSLATION) if isinstance(opt, str) else opt
                            for opt in match["options"]
                        }
                        if norm_answer not in entry_options_set or raw_answer not in options:
                            errors.append(
                                DraftError(
                                    "activity_fresh_constraints",
                                    item_path + "/answer",
                                    f"{key}: orthography answer is outside its option list",
                                )
                            )
    return errors


def strings_in(node: object, path: str = "") -> Iterator[tuple[str, str]]:
    """Yield ``(json_pointer, string)`` for every string in the draft (keys excluded)."""
    if isinstance(node, str):
        yield path, node
    elif isinstance(node, list):
        for index, item in enumerate(node):
            yield from strings_in(item, f"{path}/{index}")
    elif isinstance(node, dict):
        for key, value in node.items():
            yield from strings_in(value, f"{path}/{key}")


def _markup_re_for(path: str) -> re.Pattern[str]:
    """The strict writer-text regex, or the payload regex under ``/activities/<i>/<payload key>``."""
    parts = path.split("/")
    if len(parts) > 3 and parts[1] == "activities" and parts[3] not in ("id", "instruction"):
        return ACTIVITY_MARKUP_RE
    return INLINE_MARKUP_RE


def _schema_errors(draft: object, level: str | None, schemas_dir: Path | None) -> list[DraftError]:
    validator = draft_validator(level, schemas_dir)
    errors = sorted(validator.iter_errors(draft), key=lambda e: [str(p) for p in e.absolute_path])
    out: list[DraftError] = []
    for error in errors:
        chosen = best_match([error]) or error
        out.append(DraftError("schema", _pointer(chosen.absolute_path), chosen.message))
    return out


def _gap_errors(draft: dict) -> list[DraftError]:
    """Validate the contract's declared-gap step invariants, without lesson payload checks."""
    errors: list[DraftError] = []
    steps = draft["steps"]
    step_ids = [step["id"] for step in steps]
    if len(step_ids) != len(set(step_ids)):
        errors.append(DraftError("step_ids_unique", "/steps", "step ids must be unique"))
    for index, gap in enumerate(draft["gaps"]):
        if gap["step"] not in step_ids:
            errors.append(DraftError("gap_steps_exist", f"/gaps/{index}/step", "gap names an unknown step"))
    empty_steps = {step["id"] for step in steps if not step["blocks"]}
    gap_steps = {gap["step"] for gap in draft["gaps"]}
    if empty_steps != gap_steps:
        errors.append(DraftError("gap_steps_empty", "/steps", "empty steps must equal the steps named in gaps"))
    return errors


def _validate_gap(draft: dict, level: str | None, schemas_dir: Path | None) -> list[DraftError]:
    """Reuse the contract's identity, step and gap shapes; an incomplete lesson is not a payload."""
    base = load_schema(draft_schema_filename(level), schemas_dir)
    keys = ("draft_schema", "lesson", "inputs", "status", "steps", "gaps")
    schema = {
        "type": "object",
        "required": list(keys),
        "$defs": base["$defs"],
        "properties": {key: base["properties"][key] for key in keys},
    }
    schema["properties"]["gaps"] = {**schema["properties"]["gaps"], "minItems": 1}
    validator = Draft202012Validator(schema, registry=_registry_for(str(schemas_dir or SCHEMAS_DIR)))
    errors = [
        DraftError("schema", _pointer(error.absolute_path), error.message)
        for error in sorted(validator.iter_errors(draft), key=lambda error: [str(part) for part in error.absolute_path])
    ]
    return errors or _gap_errors(draft)


def _code_errors(
    draft: dict, level: str | None, schemas_dir: Path | None, activity_types: Mapping[str, str] | None
) -> list[DraftError]:
    errors: list[DraftError] = []

    for path, text in strings_in(draft):
        if any(accent in unicodedata.normalize("NFD", text) for accent in COMBINING_ACCENTS):
            errors.append(
                DraftError(
                    "no_combining_accent",
                    path,
                    "combining accent (U+0300/U+0301) in a draft string; the writer writes plain text (§3)",
                )
            )
        elif not _markup_re_for(path).fullmatch(text):
            errors.append(
                DraftError(
                    "inline_markup",
                    path,
                    "string violates the inline-markup contract: only {{gloss:W-…}} and {{uk:…}} (plus the level schema's blank markers inside an activity payload), no nesting, no stray brace",
                )
            )
        if "![" in text:
            errors.append(
                DraftError(
                    "no_markdown_image",
                    path,
                    "Markdown image syntax in a draft string; a picture comes only from an `image` block citing an I- record (#13687)",
                )
            )

    steps = draft.get("steps", [])
    step_ids = [s.get("id") for s in steps]
    for step_id in sorted({s for s in step_ids if step_ids.count(s) > 1}):
        errors.append(DraftError("step_ids_unique", "/steps", f"step id {step_id!r} appears more than once"))

    activities = draft.get("activities", [])
    activity_ids = [a.get("id") for a in activities]
    for activity_id in sorted({a for a in activity_ids if activity_ids.count(a) > 1}):
        errors.append(
            DraftError("activity_ids_unique", "/activities", f"activity id {activity_id!r} appears more than once")
        )
    declared = set(activity_ids)

    placed: list[str] = []
    dialogue_blocks: list[str] = []
    for s_index, step in enumerate(steps):
        for b_index, block in enumerate(step.get("blocks", [])):
            path = f"/steps/{s_index}/blocks/{b_index}"
            kind = block.get("kind")
            if kind == "activity":
                placed.append(block.get("ref"))
                if block.get("ref") not in declared:
                    errors.append(
                        DraftError(
                            "activity_ref_declared",
                            path + "/ref",
                            f"activity {block.get('ref')!r} is not declared in `activities`",
                        )
                    )
            elif kind == "dialogue":
                dialogue_blocks.append(path)
            elif kind == "bilingual" and len(block.get("uk", [])) != len(block.get("en", [])):
                errors.append(
                    DraftError(
                        "bilingual_equal_length",
                        path,
                        f"uk has {len(block.get('uk', []))} lines, en has {len(block.get('en', []))}",
                    )
                )
    for c_index, ref in enumerate(draft.get("consolidation", {}).get("activities", [])):
        placed.append(ref)
        if ref not in declared:
            errors.append(
                DraftError(
                    "activity_ref_declared",
                    f"/consolidation/activities/{c_index}",
                    f"activity {ref!r} is not declared in `activities`",
                )
            )
    for activity_id in activity_ids:
        count = placed.count(activity_id)
        if count != 1:
            errors.append(
                DraftError(
                    "activity_declared_used",
                    "/activities",
                    f"activity {activity_id!r} is placed {count} times; expected once (a step block or consolidation)",
                )
            )

    has_dialogue = "dialogue" in draft
    if len(dialogue_blocks) > 1:
        errors.append(DraftError("dialogue_block_once", dialogue_blocks[1], "more than one `dialogue` block"))
    elif bool(dialogue_blocks) != has_dialogue:
        errors.append(
            DraftError(
                "dialogue_block_once",
                dialogue_blocks[0] if dialogue_blocks else "/dialogue",
                "a `dialogue` block and the top-level `dialogue` must appear together",
            )
        )
    if has_dialogue:
        lines = draft["dialogue"].get("lines", [])
        translation = draft["dialogue"].get("translation_en")
        if translation is not None and len(translation) != len(lines):
            errors.append(
                DraftError(
                    "translation_en_length",
                    "/dialogue/translation_en",
                    f"{len(translation)} entries for {len(lines)} lines",
                )
            )

    gap_steps: list[str] = []
    for g_index, gap in enumerate(draft.get("gaps", [])):
        gap_steps.append(gap.get("step"))
        if gap.get("step") not in step_ids:
            errors.append(
                DraftError(
                    "gap_steps_exist",
                    f"/gaps/{g_index}/step",
                    f"gap names step {gap.get('step')!r}, which is not a step of the draft",
                )
            )
    empty_steps = {s.get("id") for s in steps if not s.get("blocks")}
    if empty_steps != set(gap_steps):
        errors.append(
            DraftError(
                "gap_steps_empty",
                "/steps",
                f"steps with empty blocks {sorted(empty_steps)} must equal the steps named in gaps {sorted(set(gap_steps))}",
            )
        )

    if activity_types is not None and level is not None:
        errors.extend(_activity_type_errors(draft, level, schemas_dir, activity_types))
        errors.extend(_activity_fresh_constraint_errors(draft, level, schemas_dir, activity_types))
    return errors


def _activity_type_errors(
    draft: dict, level: str, schemas_dir: Path | None, activity_types: Mapping[str, str]
) -> list[DraftError]:
    """Code check ``activity_items_per_type``: each payload against its exact ``<type>-<level>`` definition."""
    errors: list[DraftError] = []
    definitions = activity_definitions(level, schemas_dir)
    registry = _registry_for(str(schemas_dir or SCHEMAS_DIR))
    for a_index, activity in enumerate(draft.get("activities", [])):
        path = f"/activities/{a_index}"
        if not isinstance(activity, dict):
            errors.append(DraftError("activity_items_per_type", path, "activity is not an object"))
            continue
        activity_id = activity.get("id")
        type_name = activity_types.get(activity_id)
        if type_name is None:
            errors.append(
                DraftError(
                    "activity_items_per_type", path, f"activity {activity_id!r} has no type in the plan's type map"
                )
            )
            continue
        if type_name not in definitions:
            errors.append(
                DraftError(
                    "activity_items_per_type",
                    path,
                    f"type {type_name!r} is not in the {level} allowlist {sorted(definitions)}",
                )
            )
            continue
        payload = {k: v for k, v in activity.items() if k not in ("id", "instruction")}
        schema = activity_payload_schema(definitions[type_name])
        if level == "a1" and type_name in A1_RECORD_CHOICE_TYPES:
            items = schema["properties"]["items"]
            schema["properties"]["items"] = {
                **items,
                "items": {"anyOf": [items["items"], A1_RECORD_CHOICE_ITEM]},
            }
        checker = Draft7Validator(schema, registry=registry)
        for error in sorted(checker.iter_errors(payload), key=lambda e: [str(p) for p in e.absolute_path]):
            chosen = best_match([error]) or error
            errors.append(
                DraftError(
                    "activity_items_per_type",
                    path + _pointer(chosen.absolute_path),
                    f"{type_name}-{level}: {chosen.message}",
                )
            )
    return errors


def validate_draft(
    draft: object,
    level: str | None,
    *,
    schemas_dir: Path | None = None,
    activity_types: Mapping[str, str] | None = None,
) -> list[DraftError]:
    """Return every failure of check 1 for ``draft`` (empty when the draft is valid).

    ``level`` selects the per-level schema (``None`` uses the level-agnostic one and skips the
    per-type activity binding). ``activity_types`` is the plan's ``{activity id: type}`` map; when
    given, each activity's payload is validated against its exact ``<type>-<level>`` definition.
    Schema errors stop the code checks: the code checks assume the schema's shape.
    """
    if level is not None and level not in LEVELS:
        raise ValueError(f"unknown level {level!r}; expected one of {LEVELS}")
    if isinstance(draft, dict) and draft.get("status") == "evidence_gap":
        return _validate_gap(draft, level, schemas_dir)
    errors = _schema_errors(draft, level, schemas_dir)
    if not isinstance(draft, dict):
        return errors
    if errors:
        # The schema binds an activity payload to the union of the level's shapes, so its message
        # for a wrong item names some other type's branch. With the plan's type map the exact
        # per-type message is available: report it instead of the union's for that activity.
        if activity_types is not None and level is not None and isinstance(draft.get("activities"), list):
            typed = _activity_type_errors(draft, level, schemas_dir, activity_types)
            fresh = _activity_fresh_constraint_errors(draft, level, schemas_dir, activity_types)
            replaced = {e.path.split("/")[2] for e in typed if e.path.startswith("/activities/")}
            errors = (
                [e for e in errors if not (e.path.startswith("/activities/") and e.path.split("/")[2] in replaced)]
                + typed
                + fresh
            )
        return errors
    return _code_errors(draft, level, schemas_dir, activity_types)


def assert_valid_draft(draft: object, level: str | None, **kwargs) -> None:
    """Raise :class:`DraftValidationError` carrying every failure, or return silently."""
    errors = validate_draft(draft, level, **kwargs)
    if errors:
        raise DraftValidationError(errors)
