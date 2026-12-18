"""Assembler for fresh build engine Part E3a and E3c-1 (issues #8397, #8430, #8431 r3).

Pure functions for:
- Check 5: draft -> expanded document (plain forms only, step ids on units, provenance)
- Check 9: apply stress -> lesson-<n>.stressed.yaml, Slovnyk, Resursy, locks, frontmatter, render MDX
- Check 11: verify_shippable --fresh

Rule 3 compliance: Zero Cyrillic string literals in this module. All Ukrainian text
comes from records (pack, word store) or the writer's resolved draft.
Rule 4 (R-11) compliance: No forbidden paths.

Provenance Contract (E3c-1 / ADR-011 / Review Contract #8430):

Units and spans (r3 invariant):
- A provenance *unit* is the locator (tab, step, activity, item, block) — the same `unit` a
  resolution receipt names. Its final rendered text is what the renderer emits at that
  location (after stress and print substitution, with `{{uk:...}}` unwrapped and
  `{{gloss:W-n}}` replaced).
- Every expanded-document unit (one resolver unit) becomes exactly one span, in document
  order. `span` is the span's index within its unit; `start`/`end` are character offsets in
  the unit's final rendered text. Spans partition their unit: sorted by `start` they are
  contiguous, start at 0, and their texts concatenate byte for byte to the unit's rendered
  text (no trimming, no whitespace tolerance).
- `role` is the resolver role of the span's expanded unit (`narration`, `quoted_term`,
  `gloss_ref`, `record_print`, `error_text`, `item_option`, ...). Digest alignment uses it
  to reproduce the receipt token sequence per span (see scripts/review/digest/generator.py).
- Receipt offsets are relative to the plain (unstressed) text of the resolver unit, i.e. of
  the span; the digest converts them to unit-relative rendered offsets in one named function
  (`align_receipt_tokens`) before matching `[start, end)`.
- The renderer reports a rendered piece per expanded unit. A unit the renderer did not emit
  fails check 9 closed (`span_location_unrendered`); a rendered piece whose letters differ
  from the stressed unit text fails closed (`span_text_not_in_rendered_output`). No global
  search of the page string is used anywhere.
- Verification runs against what the page receives, i.e. the final MDX after every
  `generate_mdx` transform. The Urok renderer records the byte range of every unit it emits
  (`_UrokWriter` -> `LessonUnitMap`, scripts/generate_mdx/unit_map.py); `generate_mdx`
  carries that map through each transform of the Lesson tab and of the document (frontmatter
  parsing, section clean-up, readings insertion, YouTube embedding, inline activity
  injection, folk blocks, callouts, slug links, bad-form markers, HTML fixes, comment
  removal, story sections, dialogues, duplicate-H1 removal, heading emojis, tab strip and
  wrap, document assembly, `normalize_mdx`). Every transform reports its own edit record
  (the input ranges it removed or replaced and what it put there, `EditLog`/`LineEdits`),
  and the map moves units by those records alone, by position, never by matching text: a
  unit no edit touches keeps its shifted location, a unit an edit overlaps is marked lost
  with the transform's name, and a removed unit is never re-attached to identical text
  elsewhere (two identical `# WORD` lines, the first removed as duplicate H1: its unit is
  lost, not moved onto the survivor). Check 9 then reads every unit back at its own location
  in the final MDX and fails closed: removed -> `span_location_unrendered`, rewritten ->
  `span_text_not_in_rendered_output` (engine layer, reason names the transform). Dialogue lines are emitted by the renderer as the page's
  DialogueBox component; their units are the escaped bytes inside the `exchanges` payload,
  decoded back at verification (`CODEC_JS_JSON_STRING`). Urok block text is taken from the
  draft with end-of-line whitespace dropped (`page_text`), the one normalization the page
  applies to prose, so a unit never claims bytes the page has no place for.
- Vpravy units are located in the component props the page's React components consume: the
  activity payload is parsed by `ActivityParser` and serialized by its `_activity_to_mdx`
  (the same call `generate_mdx` makes for every `INJECT_ACTIVITY` marker and for the Vpravy
  tab); the JSX block of every activity is tracked in the same map through the transforms,
  and the `JSON.parse(...)`/string props are read back (`component_props_from_jsx`) from the
  block as it stands in the final MDX. Each unit group (activity, item, block) must equal,
  byte for byte, the prop field that corresponds to its role (`page_field_text`: prompt,
  option n, answer, error text, explanation, instruction). A field the parser or serializer
  dropped or changed fails closed with `span_location_unrendered` (engine layer); a
  transform that rewrote the block fails closed with `span_text_not_in_rendered_output`.
  For every choice span with `is_key` the page's own key (the option flagged `correct`,
  `answer`/`correctForm` equality, `correct` index, `correctIndices`) must agree, else
  `span_key_not_on_page`.
- A string `answer` on quiz / multiple-choice / select / translate / odd-one-out that names
  one of the item's choices (check 4) is a key like the integer `correct`: it is no provenance
  unit, and the payload key is rewritten to the rendered text of the option it names. The
  resolver skips options. Vocabulary choices carry the stress from their bound word records. A translate
  item without options keeps its answer and each accepted alternative as separate units.
  The page locates them in the fields Translate reveals after Check.
- Slovnyk entries print the record's own lemma stress (never the resolver's selection), and
  Resursy titles print unstressed; those two tabs are compared accent-stripped against the
  stressed unit text, every other tab must match exactly. The one activity exception is the
  error-correction correction (`record_side: correct`): it prints the E- record's `correct`
  text as the pack has it (unstressed), because the ErrorCorrection component compares the
  option chips — never stressed, resolver SKIPPED_ROLES — to `correctForm` byte for byte.

Every span in the final lesson-<n>.provenance.yaml carries:
1. `record_kind` — for `source: record` spans, one of a closed set with its review fix layer:
   - "word"          -> "word_store" (W- prefix: word store records, paradigms, slovnyk entries, store form options,
                                      and `{{gloss:W-n}}` references, which print the record's lemma and gloss)
   - "quote"         -> "pack"       (T- prefix: textbook / literary quotes in urok)
   - "example"       -> "pack"       (EX- prefix: textbook / literary examples in urok)
   - "exercise_text" -> "pack"       (X- prefix: pack exercise records)
   - "error"         -> "pack"       (E- prefix: pack error records in vpravy)
   - "note"          -> "pack"       (N- prefix: style-guide note records)
   - "video"         -> "pack"       (V- prefix: video records in urok or resursy)
   - "resource"      -> "pack"       (cited text / resource records in resursy)
   - null / None     -> "regenerate_lesson" (writer prose)
   Derivation is strictly from the engine record id prefix / pack section, never from text.

2. `record_side` — for error-correction items:
   - The span holding the E- record's incorrect text:
     source="record", ref=<E-id>, record_kind="error", record_side="incorrect"
   - The correction/answer span holding the E- record's correct text:
     source="record", ref=<E-id>, record_kind="error", record_side="correct"
   - null / None elsewhere.
   Blame rule: R2b blames nothing with record_side: incorrect.

3. `option_origin` and `is_key` — for every learner choice span:
   - option_origin: "store" when choices come from engine store-generated form options
     (form-choice; ref carries word record id W-...).
   - option_origin: "record_derived" for options resolved from A1 plan records.
   - option_origin: "writer_typed" for other draft options.
   - is_key: true for correct choice(s), false for distractors.
   - null / None for non-choice spans.
   Blame rule: R2b blames nothing with option_origin: writer_typed and is_key: false.

Per-Type Key Rule Table (A1 learner choices):
---------------------------------------------------------------------------------------------------------
Activity Type       Choice Field     Key Identification Rule                     Check 4 Failure Reason
---------------------------------------------------------------------------------------------------------
quiz /              options          1. Dict options: option.correct is True     - No correct option: answer_key_missing
multiple-choice                      2. Int field: item.correct (index)          - Multiple correct options: answer_key_ambiguous
                                     3. Str field: item.answer (text)            - Index out of range: answer_index_out_of_range
                                                                                 - Text not in options: answer_not_in_options
                                                                                 - Text appears >1 in options: answer_key_ambiguous
                                                                                 - correct & answer conflict: answer_key_conflict
                                                                                 - Neither provided: answer_key_missing

fill-in             options          mode == "form-choice":                      - Invalid/missing form: form_choice_options_invalid
(form-choice)                        item.answer matches word form tags          - Duplicate options: form_choice_options_invalid
                                     option_origin: store, ref: word id          - Answer not in options: form_choice_options_invalid

fill-in             options          item.answer (text)                          - Answer not in options: answer_not_in_options
(orthography)                                                                    - Duplicate answer in options: answer_key_ambiguous

error-correction    options          item.correction or item.answer (text)       - Answer not in options: answer_not_in_options
(with choices)                                                                   - Duplicate answer in options: answer_key_ambiguous
                                                                                 - Sentence/error mismatch: error_text_mismatch
                                                                                 - Sentence error count != 1: error_text_ambiguous
                                                                                 - Pack record mismatch: error_ref_mismatch

image-to-letter     options          item.letter (text)                          - Letter not in options: answer_not_in_options
                                                                                 - Duplicate letter in options: answer_key_ambiguous

translate           options          option.correct is True on option dict       - No correct option: answer_key_missing
                    (optional)       or standalone answer for written response

odd-one-out         words            1. item.correct (integer index)             - Index out of range: answer_index_out_of_range
                                     2. item.answer (word text)                  - Answer not in words: answer_not_in_options
                                                                                 - Duplicate answer in words: answer_key_ambiguous
                                                                                 - correct & answer conflict: answer_key_conflict
                                                                                 - Neither provided: answer_key_missing

pick-syllables      syllables        item/act.correctIndices (integer indices)   - correctIndices empty: answer_key_missing
                                                                                 - Index out of range: answer_index_out_of_range
                                                                                 - Duplicate indices: answer_key_ambiguous

select              options          option.correct is True on option dict       - Correct count < min_correct: select_correct_set_invalid
---------------------------------------------------------------------------------------------------------

Item 4 Implementation Choice (Rendered Text in Provenance):
The final lesson-<n>.provenance.yaml rewrites span text in-place from the renderer's own
per-unit rendered pieces (stressed text, printable form options, unwrapped `{{uk:...}}`,
replaced `{{gloss:W-n}}`, the Slovnyk lemma and the Resursy title). Rationale:
1. Single canonical source of truth for text across all spans.
2. Reviewer quote matching: findings quote directly from the rendered page with stress, so
   exact substring matching against span text is simple and consistent.
3. Downstream tooling (e.g. digest generator, review validators) reads span["text"] without
   schema branching or duplicate keys.
4. Avoids redundant text fields on 99% of spans that do not change under print substitution,
   preserving byte-stability and minimal file footprint.
"""

from __future__ import annotations

import copy
import html
import json
import math
import re
from collections.abc import Iterable, Mapping, Set
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urldefrag, urlsplit

import yaml
from jsonschema import Draft202012Validator

from scripts.audit.bio_lit_cross_reference import transliterate_uk_to_en
from scripts.audit.check_no_internal_ids import DOCS_DIR, INTERNAL_ID_PATTERNS, scan_text
from scripts.build.fresh.a1_trial import (
    CODE_DIALOGUE_LINE_UNRECORDED,
    CODE_DIALOGUE_TRANSLATION_MISSING,
    CODE_UNAIDED_READING_UNTAUGHT_LETTER,
    A1TrialLesson,
)
from scripts.build.fresh.adapt import INPUT_HASH, UNTAUGHT_LETTER, taught_letters, untaught_print
from scripts.build.fresh.learner_record_ids import (
    RAW_RECORD_ID,
    component_props_from_jsx,
    find_raw_record_id,
    page_fields,
)
from scripts.build.fresh.listening import (
    LISTENING_TARGET_PRINTED,
    READING_ANSWER_EXPOSED,
    SCORED_LISTENING_RESOURCE_TITLE,
    closing_reading,
    is_adapt_audio,
    letter_carriers,
    printed_closing_reading_answer,
    printed_listening_target,
    scored_listening_urls,
)
from scripts.build.fresh.path_guard import checked_existing_path, checked_path
from scripts.build.fresh.record_choices import (
    ChoiceError,
    ResolvedChoice,
    image_credit,
    learner_form_stress,
    materialize_activities,
)
from scripts.build.text_utils import display_apostrophe
from scripts.curriculum import pedagogy_config as config
from scripts.curriculum.evidence import lesson_lock, lock, publication
from scripts.curriculum.evidence.pack import image_file_digest, is_local_audio_url
from scripts.curriculum.evidence.sources import Sources
from scripts.curriculum.evidence.word_records import form_for_tag, printed
from scripts.curriculum.learner_state.immersion import compute_lesson_immersion_band
from scripts.curriculum.learner_state.planned import PlannedStateError, planned_state
from scripts.curriculum.resolver import codes as resolver_codes
from scripts.curriculum.resolver import receipts
from scripts.curriculum.resolver.inputs import Allowlist, ExpandedDocument, ResolverError
from scripts.curriculum.resolver.narrow import FormIndex
from scripts.curriculum.resolver.stream import load_allowlist, resolve
from scripts.curriculum.resolver.tokenize import lookup_form, tokenize
from scripts.curriculum.validate import codes as plan_codes
from scripts.curriculum.validate.loader import PlanError, load_plan, retirement_record
from scripts.generate_mdx.atlas_links import atlas_href_for
from scripts.generate_mdx.converters import (
    DIALOGUE_BOX_CLOSING_LINE,
    DIALOGUE_BOX_DEFAULT_TITLE,
    DIALOGUE_BOX_PAYLOAD_PREFIX,
    DIALOGUE_BOX_PAYLOAD_SUFFIX,
    dialogue_box_header_lines,
    mdx_safe_text,
)
from scripts.generate_mdx.core import generate_mdx
from scripts.generate_mdx.unit_map import (
    CODEC_JS_JSON_STRING,
    CODEC_PLAIN,
    LOST_REMOVED,
    Edit,
    LessonUnitMap,
    UnitMapError,
    apply_edits,
    encode_js_json_string,
)

REPO_ROOT = Path(__file__).resolve().parents[3]
EXPANDED_SCHEMA_PATH = REPO_ROOT / "schemas" / "lesson-expanded-v1.schema.json"
PROVENANCE_SCHEMA_PATH = REPO_ROOT / "schemas" / "lesson-provenance-v1.schema.json"

_CACHED_EXPANDED_VALIDATOR: Draft202012Validator | None = None
_CACHED_PROVENANCE_VALIDATOR: Draft202012Validator | None = None

# Failure codes
EXAMPLE_NOT_FOUND = "example_not_found"
TEXT_NOT_FOUND = "text_not_found"
PARADIGM_NOT_FOUND = "paradigm_not_found"
WORD_NOT_FOUND = "word_not_found"
FORM_NOT_FOUND = "form_not_found"
VIDEO_NOT_FOUND = "video_not_found"
DIALOGUE_AUDIO_INVALID = "dialogue_audio_invalid"
DIALOGUE_AUDIO_UNPLAYABLE = "dialogue_audio_unplayable"
DIALOGUE_AUDIO_FILE_MISSING = "dialogue_audio_file_missing"
_VIDEO_REF_RE = re.compile(r"^V-[0-9]+$")
ACTIVITY_NOT_FOUND = "activity_not_found"
DRAFT_STATUS_NOT_OK = "draft_status_not_ok"
PLAN_ARC_REF_INVALID = "plan_arc_ref_invalid"
PRIOR_PLANS_MISSING = "prior_plans_missing"
LOCK_CHECK_FAILED = "lock_check_failed"
LESSON_LOCK_ENTRY_MISSING = "lesson_lock_entry_missing"
LESSON_LOCK_MISMATCH = "lesson_lock_mismatch"
IMMERSION_BAND_FAILED = "immersion_band_failed"
STREAM_BLOCKED = "stream_blocked"
_AUDIT_ID_KINDS = frozenset(spec.kind for spec in INTERNAL_ID_PATTERNS)


class AssemblerError(Exception):
    """Failure during lesson assembly."""

    def __init__(self, code: str, message: str, layer: str = "pack") -> None:
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message
        self.layer = layer


def get_expanded_validator(schema_path: Path | None = None) -> Draft202012Validator:
    global _CACHED_EXPANDED_VALIDATOR
    if _CACHED_EXPANDED_VALIDATOR is None:
        path = schema_path or checked_existing_path(REPO_ROOT, EXPANDED_SCHEMA_PATH, "schemas")
        schema = json.loads(path.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        _CACHED_EXPANDED_VALIDATOR = Draft202012Validator(schema)
    return _CACHED_EXPANDED_VALIDATOR


def get_provenance_validator(schema_path: Path | None = None) -> Draft202012Validator:
    global _CACHED_PROVENANCE_VALIDATOR
    if _CACHED_PROVENANCE_VALIDATOR is None:
        path = schema_path or checked_existing_path(REPO_ROOT, PROVENANCE_SCHEMA_PATH, "schemas")
        schema = json.loads(path.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        _CACHED_PROVENANCE_VALIDATOR = Draft202012Validator(schema)
    return _CACHED_PROVENANCE_VALIDATOR


def derive_record_kind(ref: str | None, tab: str | None = None) -> str:
    """Derive closed-set record_kind from record identifier prefix and context.

    Emitted set from evidence schemas:
      W-  -> word
      EX- -> example
      X-  -> exercise_text
      E-  -> error
      N-  -> note
      V-  -> video
      I-  -> image
      T-  -> resource (resursy tab) or quote (urok tab)
    Any unknown prefix fails with unknown_record_prefix (layer engine).
    """
    if not ref:
        raise AssemblerError("unknown_record_prefix", "record identifier is missing", layer="engine")
    if ref.startswith("W-"):
        return "word"
    if ref.startswith("EX-"):
        return "example"
    if ref.startswith("X-"):
        return "exercise_text"
    if ref.startswith("E-"):
        return "error"
    if ref.startswith("N-"):
        return "note"
    if ref.startswith("V-"):
        return "video"
    if ref.startswith("I-"):
        return "image"
    if ref.startswith("T-"):
        if tab == "resursy":
            return "resource"
        return "quote"
    raise AssemblerError("unknown_record_prefix", f"unknown record prefix in identifier {ref!r}", layer="engine")


def _resolve_single_quiz_key(item: dict[str, Any], opts: list[Any]) -> int | None:
    dict_correct = [i for i, opt in enumerate(opts) if isinstance(opt, dict) and opt.get("correct") is True]
    has_int = "correct" in item and isinstance(item["correct"], int)
    has_str = "answer" in item and isinstance(item["answer"], str)
    if len(dict_correct) > 1:
        raise AssemblerError("answer_key_ambiguous", "multiple options marked correct in quiz", layer="writer")
    resolved: set[int] = set()
    if has_int:
        resolved.add(item["correct"])
    if has_str:
        offered = [opt.get("text") if isinstance(opt, dict) else opt for opt in opts]
        matched = [i for i, opt_txt in enumerate(offered) if opt_txt == item["answer"]]
        if len(matched) > 1:
            raise AssemblerError("answer_key_ambiguous", "answer matches multiple options", layer="writer")
        if matched:
            resolved.add(matched[0])
    if len(dict_correct) == 1:
        resolved.add(dict_correct[0])
    if len(resolved) > 1:
        raise AssemblerError("answer_key_conflict", "conflicting quiz answer keys", layer="writer")
    return next(iter(resolved)) if resolved else None


def strip_accents(text: str) -> str:
    """Strip combining grave (U+0300) and combining acute (U+0301) accents."""
    return text.replace("\u0300", "").replace("\u0301", "")


_UK_MARKUP_RE = re.compile(r"\{\{uk:([^{}\u0300\u0301]+)\}\}")
_GLOSS_MARKUP_RE = re.compile(r"^\{\{gloss:(W-[0-9]+)\}\}$")
_GLOSS_INLINE_RE = re.compile(r"\{\{gloss:(W-[0-9]+)\}\}")

# Check 9 failure codes for the provenance/render agreement (fail closed, engine layer).
SPAN_LOCATION_UNRENDERED = "span_location_unrendered"
SPAN_TEXT_NOT_IN_RENDERED_OUTPUT = "span_text_not_in_rendered_output"
SPAN_KEY_NOT_ON_PAGE = "span_key_not_on_page"
PROVENANCE_UNIT_COUNT_MISMATCH = "provenance_unit_count_mismatch"

# Choice types whose string `answer` names one of the item's choices (check 4) — a key, never
# printed text. A translate item may carry no options; its `answer` is then answer text.
STRING_KEY_ANSWER_TYPES = frozenset({"quiz", "multiple-choice", "select", "translate", "odd-one-out"})


def string_key_answer(act_type: str, item: dict[str, Any]) -> str | None:
    """The item's string `answer` when it is a key naming one of its choices, else None."""
    if act_type not in STRING_KEY_ANSWER_TYPES:
        return None
    answer = item.get("answer")
    choices = item.get("words") if act_type == "odd-one-out" else item.get("options")
    if not isinstance(answer, str) or not isinstance(choices, list):
        return None
    plain = [c.get("text") if isinstance(c, dict) else c for c in choices]
    return answer if plain.count(answer) == 1 else None


# Closed learner-text surface for plan/pack metadata. Unknown prose is author-only.
# Bindings (ids, selectors, kinds) are separate and grant no sibling prose rights.
LEARNER_TEXT_ALLOWLIST = {
    "plan.lessons.*.title": "Learner lesson title.",
    "plan.lessons.*.job": "Learner outcome in lesson frontmatter.",
    "plan.lessons.*.reading_passages.*.title": "Hosted reading title.",
    "plan.lessons.*.reading_passages.*.genre": "Hosted reading genre label.",
    "pack.examples.*.text": "Example bytes explicitly selected by the draft.",
    "pack.examples.*.translation_en": "Example translation with A1 scaffolding.",
    "pack.images.*.file": "Verified public picture asset.",
    "pack.images.*.alt_en": "Accessible picture description.",
    "pack.images.*.label_en": "Separate A1 picture label.",
    "pack.images.*.author": "Source attribution.",
    "pack.images.*.owner": "Rights holder.",
    "pack.images.*.source_url": "Original source page.",
    "pack.images.*.license": "Source licence.",
    "pack.images.*.license_url": "Source licence link.",
    "pack.images.*.adaptation": "Adaptation notice.",
    "pack.images.*.maker": "Drawing credit.",
    "pack.images.*.tool": "Reported drawing tool.",
    "pack.images.*.style": "Drawing style.",
    "pack.videos.*.title": "Public video title.",
    "pack.videos.*.channel": "Public media attribution.",
    "pack.videos.*.url": "Public media link.",
    "pack.texts.*.episode_url": "Registry-permitted public episode link.",
    "pack.texts.*.url": "Registry-permitted public episode link.",
    "pack.texts.*.quote": "Only selected quotes with publication-registry permission.",
}

# Every explicitly English input channel must be classified here. The page
# invariant discovers field reads independently, then probes every channel.
# Writer-controlled bilingual prose is separate from assembler additions;
# classification records that boundary and grants no new publication rights.
ENGLISH_CHANNELS = {
    "plan.lessons.*.steps.*.task.context_en": "plan_task_scaffolding",
    "plan.lessons.*.steps.*.task.instruction_en": "plan_task_scaffolding",
    "plan.lessons.*.steps.*.task.success_criteria_en.*": "plan_task_scaffolding",
    "pack.examples.*.translation_en": "body_support",
    "draft.dialogue.translation_en.*": "body_support",
    "draft.steps.*.blocks.*.en.*": "writer_bilingual",
    "words.words.*.gloss_en": "vocabulary_and_inline_support",
}


# Resolver candidates are source metadata, never learner text.
ENGLISH_METADATA_FIELDS = frozenset({"words.words.*.candidates.*.sense_gloss", "words.words.*.sense_gloss"})


def plan_arc_position(plan: dict[str, Any]) -> int:
    """Read the schema's positive integer position, never coerce malformed plans."""
    arc_ref = plan.get("arc_ref")
    position = arc_ref.get("position") if isinstance(arc_ref, dict) else None
    if type(position) is not int or position < 1:
        raise AssemblerError(PLAN_ARC_REF_INVALID, "arc_ref.position must be a positive integer", layer="plan")
    return position


def learner_text_permission(
    path: str, record: dict[str, Any], *, repo_root: Path | None = None
) -> str | dict[str, str] | None:
    """Use the build root's registry-owned permission for both excerpts and resource URLs.

    Quote rights and episode-link rights are distinct registry permissions:
    linking a no-copy source never grants permission to publish its excerpt.
    """
    if path not in LEARNER_TEXT_ALLOWLIST:
        raise AssemblerError("learner_text_not_allowed", f"unclassified learner text: {path}", layer="engine")
    try:
        if path == "pack.texts.*.quote":
            return publication.quote_attribution(record, repo_root=repo_root)
        if path in {"pack.texts.*.episode_url", "pack.texts.*.url"}:
            return publication.resource_citation(record, repo_root=repo_root)
    except ValueError as exc:
        raise AssemblerError(str(exc).split(":", 1)[0], str(exc)) from exc
    return None


def learner_text_allowed(path: str, record: dict[str, Any] | None = None, *, repo_root: Path | None = None) -> bool:
    """Admission for a metadata leaf; unknown paths and unpermitted URLs fail closed."""
    if path not in LEARNER_TEXT_ALLOWLIST:
        return False
    if path.startswith("pack.texts."):
        if record is None:
            return False
        permission = learner_text_permission(path, record, repo_root=repo_root)
        if path.endswith(".quote"):
            return bool(permission)
        url = record.get(path.rsplit(".", 1)[-1])
        return bool(isinstance(permission, dict) and url and permission.get("description") == f"<{url}>")
    return True


def recap_learner_print(
    selection: str | dict, evidence: list[str], pack: dict, *, repo_root: Path | None = None
) -> tuple[str, str | None]:
    """Check every source field before selecting recap print; retain quote attribution."""
    from scripts.curriculum.validate.review_gates import _print_holds

    ref = selection if isinstance(selection, str) else selection["ref"]
    found = [(section, record) for section in ("texts", "examples", "exercises")
             for record in pack.get(section, []) if record.get("id") == ref]
    if len(found) != 1 or ref not in evidence:
        raise AssemblerError("recap_task_print", "recap print must be cited printable evidence")
    section, record = found[0]
    field = {"texts": "quote", "examples": "text"}.get(section)
    prefix = {"texts": "T-", "examples": "EX-"}.get(section)
    if field is None or not ref.startswith(prefix):
        raise AssemblerError("learner_text_not_allowed", "unclassified recap record kind")
    attribution = None
    for key in ("quote", "text", "items_sample"):
        if key in record:
            permission = learner_text_permission(f"pack.{section}.*.{key}", record, repo_root=repo_root)
            if key == field:
                attribution = permission
    text = record.get(field)
    if not isinstance(text, str) or not text:
        raise AssemblerError("recap_task_print", "recap source has no printable text")
    if isinstance(selection, dict):
        if not selection["words"] or any(not _print_holds(strip_accents(text), word, exact=True)
                                         for word in selection["words"]):
            raise AssemblerError("recap_task_print", "recap words must occur in the exact source print")
        text = " / ".join(selection["words"])
    return text, attribution


def _trial_recap_print(trial: A1TrialLesson | None, units: list[dict]) -> list[dict]:
    return [unit for unit in units if str(unit.get("block")).startswith("recap_print_")] if trial else []


def body_english_support_allowed(level: str, module_num: int = 1) -> bool:
    """Only A1 bands permit mirrored examples/dialogues and inline English scaffolding.

    A2 bands keep examples and dialogues Ukrainian; B1+ restricts English to
    Slovnyk. Vocabulary-tab translations are independent of this body policy.
    """
    return config.compute_immersion_band(level, module_num)["key"].startswith("a1-")


def stressed_formula_prints(stressed_doc: dict[str, Any]) -> dict[str, str]:
    """Each formula record's Slovnyk print as the resolver stressed it, by record id.

    A formula's stress depends on its context (`у ме́не`), so no record form carries it; the
    resolver stresses the formula's own Slovnyk unit (`core_<id>` or `inc_<id>`)."""
    prints: dict[str, str] = {}
    for unit in stressed_doc.get("units", []):
        block = unit.get("block")
        if unit.get("tab") == "slovnyk" and unit.get("role") == "record_print" and isinstance(block, str):
            for prefix in ("core_", "inc_"):
                if block.startswith(prefix):
                    prints[block[len(prefix) :]] = str(unit.get("text", ""))
    return prints


def stressed_headword(record: dict[str, Any], formula_prints: Mapping[str, str] | None = None) -> str:
    if record.get("kind") == "formula" and formula_prints and record.get("id") in formula_prints:
        return formula_prints[record["id"]]
    lemma = str(printed(record) or "")
    form = next((f for f in record.get("forms", []) if isinstance(f, dict) and f.get("form") == lemma), None)
    if form is not None and form.get("stress_source") != "pending" and form.get("stressed"):
        return str(form["stressed"])
    return lemma


def gloss_replacer(
    words_store: dict[str, Any], *, include_english: bool = True, formula_prints: Mapping[str, str] | None = None
) -> Any:
    """Return the renderer's `{{gloss:W-n}}` -> "lemma (gloss)" substitution for one word store.

    The returned callable takes a `_GLOSS_INLINE_RE` match (group 1 is the W- id) and prints the
    record's stressed lemma, with the display apostrophe, and its sense gloss.
    """
    words_by_id = {w["id"]: w for w in words_store.get("words", []) if isinstance(w, dict) and "id" in w}

    def replace_gloss(match: re.Match[str]) -> str:
        wid = match.group(1)
        w_rec = words_by_id.get(wid)
        if w_rec:
            lem = display_apostrophe(stressed_headword(w_rec, formula_prints))
            gl = w_rec.get("gloss_en") or ""
            return f"{lem} ({gl})" if gl and include_english else lem
        return wid

    return replace_gloss


def render_unit_piece(text: str, replace_gloss: Any) -> str:
    """The renderer's output for one expanded unit's (stressed) text.

    Unwraps `{{uk:...}}` and replaces `{{gloss:W-n}}`; applied per unit so a block's output
    is by construction the concatenation of its units' pieces (the unit->output mapping the
    provenance file is verified against).
    """
    return _GLOSS_INLINE_RE.sub(replace_gloss, _UK_MARKUP_RE.sub(r"\1", text))


# Where each unit block lives in the component props, per activity type: the prop holding the
# item list, then the item field per block role. `opt` names the list field of learner choices
# and, for dict choices, the text key. Activity-level units use the handling below.
_PAGE_ITEM_LIST: dict[str, str] = {
    "quiz": "questions",
    "multiple-choice": "questions",
    "select": "questions",
    "translate": "questions",
    "true-false": "items",
    "fill-in": "items",
    "error-correction": "items",
    "image-to-letter": "items",
    "odd-one-out": "items",
    "unjumble": "items",
    "anagram": "items",
    "divide-words": "items",
    "watch-and-repeat": "items",
    "count-syllables": "items",
}
_PAGE_ITEM_FIELDS: dict[str, dict[str, Any]] = {
    "quiz": {"prompt": "question", "explanation": "explanation", "opt": ("options", "text")},
    "multiple-choice": {"prompt": "question", "explanation": "explanation", "opt": ("options", "text")},
    "select": {"prompt": "question", "explanation": "explanation", "opt": ("options", "text")},
    "translate": {"prompt": "source", "answer": "answer", "explanation": "explanation", "opt": ("options", "text")},
    "true-false": {"prompt": "statement", "explanation": "explanation"},
    "fill-in": {"prompt": "sentence", "answer": "answer", "explanation": "explanation", "opt": ("options", None)},
    "error-correction": {
        "prompt": "sentence",
        "error": "errorWord",
        "answer": "correctForm",
        "explanation": "explanation",
        "opt": ("options", None),
    },
    "image-to-letter": {"prompt": "question", "explanation": "explanation", "opt": ("options", None)},
    "odd-one-out": {"prompt": "prompt", "explanation": "explanation", "opt": ("words", None)},
    "unjumble": {"prompt": "jumbled", "answer": "answer", "explanation": "explanation"},
    "anagram": {"answer": "answer", "explanation": "explanation"},
    "divide-words": {"answer": "answer", "explanation": "explanation"},
    "watch-and-repeat": {"explanation": "explanation"},
    "count-syllables": {"explanation": "explanation"},
}
# Activity-level blocks (item is None): the prop of the same name; pick-syllables choices.
_PAGE_ACTIVITY_FIELDS: dict[str, dict[str, Any]] = {
    "observe": {"opt": ("examples", None), "prompt": "prompt"},
    "pick-syllables": {"instruction": "instruction", "explanation": "explanation", "opt": ("syllables", None)},
    "order": {"instruction": "instruction", "explanation": "explanation"},
}
_LETTER_GRID_FIELDS = ("upper", "lower", "emoji", "key_word", "note")
_LETTER_CELL_BLOCK_RE = re.compile(r"^letter_(\d+)_(.+)$")
# These legacy renderers have no separate instruction prop. Fresh assembly puts
# the instruction in their existing visible title (Cloze uses its MDX heading).
_PAGE_INSTRUCTION_FIELD = {
    "cloze": "_heading",
    "essay-response": "title",
    "critical-analysis": "title",
    "comparative-study": "title",
    "authorial-intent": "title",
    "reading": "title",
}
_OPT_BLOCK_RE = re.compile(r"^opt_([0-9]+)$")
_ALTERNATIVE_BLOCK_RE = re.compile(r"^alternative_([0-9]+)$")
_OPTION_WHY_BLOCK_RE = re.compile(r"^option_why_([0-9]+)$")
_PAIR_WHY_BLOCK_RE = re.compile(r"^pair_why_([0-9]+)$")
_PAIR_SIDE_BLOCK_RE = re.compile(r"^pair_([lr])_([0-9]+)$")
_PAIR_SIDES = (("left", "l"), ("right", "r"))
_ENTRY_WHY_BLOCK_RE = re.compile(r"^entry_why_([0-9]+)_([0-9]+)$")
_GROUP_ENTRY_BLOCK_RE = re.compile(r"^group_([0-9]+)_([0-9]+)$")
_PHRASE_BLOCK_RE = re.compile(r"phrase_([0-9]+)_([0-9]+)")
#: The learner label of each recap-task `response_mode` (schemas/module-plan-v2.schema.json).
#: `spoken_or_written` asks for both a spoken and a written part, so the page must not offer a choice.
RESPONSE_MODE_LABELS = {
    "spoken": "spoken",
    "written": "written",
    "selection": "selection",
    "spoken_or_written": "spoken and written",
}


def _prop_text(value: Any) -> str | None:
    return value if isinstance(value, str) else None


def record_bound_pair_sides(pair: Any, pair_idx: int) -> list[tuple[str, str, str]]:
    """(side, unit block, word record) for each MatchUp side the draft binds with `left_record`/`right_record`.

    A bound side prints a learner form of its record, so it is a record unit stressed from that
    record like a bound choice option; an unbound side stays writer text outside the units.
    """
    if not isinstance(pair, dict):
        return []
    return [
        (side, f"pair_{letter}_{pair_idx}", record)
        for side, letter in _PAIR_SIDES
        if isinstance(pair.get(side), str) and isinstance(record := pair.get(f"{side}_record"), str) and record
    ]


def form_choice_options(item: Any) -> list[tuple[str, str]]:
    """(unit block, option text) for each option of a fill-in form-choice item.

    Each option prints a learner form of the item's word `record`, so it is a record unit stressed
    from that record like a bound choice option.
    """
    if not isinstance(item, dict) or item.get("mode") != "form-choice":
        return []
    opts = item.get("options") or item.get("choices") or item.get("distractors") or []
    return [
        (f"opt_{index}", str(opt.get("text") if isinstance(opt, dict) else opt))
        for index, opt in enumerate(opts)
        if not isinstance(opt, bool)
    ]


def _option_text(choices: Any, index: int, text_key: str | None) -> str | None:
    if not isinstance(choices, list) or not 0 <= index < len(choices):
        return None
    choice = choices[index]
    if text_key is not None:
        return _prop_text(choice.get(text_key)) if isinstance(choice, dict) else None
    return _prop_text(choice)


def page_option_is_key(
    act_type: str, props: dict[str, Any], item_idx: int | None, opt_idx: int, *, key_index: int | None = None
) -> bool | None:
    """Whether the page flags option `opt_idx` as a correct choice, or None when not derivable."""
    if item_idx is None:
        if act_type == "pick-syllables":
            indices = props.get("correctIndices")
            return opt_idx in indices if isinstance(indices, list) else None
        return None
    items = props.get(_PAGE_ITEM_LIST.get(act_type, ""))
    if not isinstance(items, list) or not 0 <= item_idx < len(items) or not isinstance(items[item_idx], dict):
        return None
    item = items[item_idx]
    if act_type in ("quiz", "multiple-choice", "select", "translate"):
        choices = item.get("options")
        if not isinstance(choices, list) or not 0 <= opt_idx < len(choices) or not isinstance(choices[opt_idx], dict):
            return None
        return choices[opt_idx].get("correct") is True
    if act_type == "fill-in":
        return _option_text(item.get("options"), opt_idx, None) == item.get("answer")
    if act_type == "error-correction":
        return _option_text(item.get("options"), opt_idx, None) == item.get("correctForm")
    if act_type == "odd-one-out":
        return item.get("correct") == opt_idx
    if act_type == "image-to-letter" and isinstance(item.get("answer"), str) and "options" not in item:
        # The component offers `[answer, *distractors]`; the located field already encodes the key.
        return opt_idx == key_index
    return None


def page_field_text(
    act_type: str,
    props: dict[str, Any],
    item_idx: int | None,
    block: int | str,
    *,
    key_index: int | None = None,
) -> str | None:
    """The text the page component receives at the field a unit block describes, or None.

    None means the component receives no such field (dropped by the parser or the serializer,
    an out-of-range option, an unknown activity type); the caller fails closed. `key_index` is
    the index of the item's key option per provenance (needed where the component splits the
    choices into an answer and distractors).
    """
    block_key = str(block)
    opt_match = _OPT_BLOCK_RE.match(block_key)
    option_why_match = _OPTION_WHY_BLOCK_RE.match(block_key)
    if item_idx is None:
        if block_key == "instruction":
            return _prop_text(props.get(_PAGE_INSTRUCTION_FIELD.get(act_type, "instruction")))
        if act_type == "letter-grid" and (cell := _LETTER_CELL_BLOCK_RE.fullmatch(block_key)):
            letters = props.get("letters")
            index = int(cell[1])
            if isinstance(letters, list) and index < len(letters) and isinstance(letters[index], dict):
                return _prop_text(letters[index].get(cell[2]))
            return None
        pair_why_match = _PAIR_WHY_BLOCK_RE.match(block_key)
        if pair_why_match and act_type == "match-up":
            pairs = props.get("pairs")
            pair_idx = int(pair_why_match.group(1))
            if isinstance(pairs, list) and pair_idx < len(pairs) and isinstance(pairs[pair_idx], dict):
                return _prop_text(pairs[pair_idx].get("why"))
            return None
        pair_side_match = _PAIR_SIDE_BLOCK_RE.match(block_key)
        if pair_side_match and act_type == "match-up":
            pairs = props.get("pairs")
            pair_idx = int(pair_side_match.group(2))
            if isinstance(pairs, list) and pair_idx < len(pairs) and isinstance(pairs[pair_idx], dict):
                return _prop_text(pairs[pair_idx].get("left" if pair_side_match.group(1) == "l" else "right"))
            return None
        if act_type == "phrase-table" and (phrase := _PHRASE_BLOCK_RE.fullmatch(block_key)):
            groups = props.get("groups")
            group_idx, phrase_idx = map(int, phrase.groups())
            if isinstance(groups, list) and group_idx < len(groups) and isinstance(groups[group_idx], dict):
                return _option_text(groups[group_idx].get("phrases"), phrase_idx, "phrase")
            return None
        entry_why_match = _ENTRY_WHY_BLOCK_RE.match(block_key)
        group_entry_match = _GROUP_ENTRY_BLOCK_RE.match(block_key)
        if (entry_why_match or group_entry_match) and act_type == "group-sort":
            groups = props.get("groups")
            group_idx, entry_idx = map(int, (entry_why_match or group_entry_match).groups())
            if isinstance(groups, dict) and group_idx < len(groups):
                entries = list(groups.values())[group_idx]
                if isinstance(entries, list) and entry_idx < len(entries) and isinstance(entries[entry_idx], dict):
                    return _prop_text(entries[entry_idx].get("why" if entry_why_match else "text"))
            return None
        fields = _PAGE_ACTIVITY_FIELDS.get(act_type, {})
        if opt_match and "opt" in fields:
            list_name, text_key = fields["opt"]
            return _option_text(props.get(list_name), int(opt_match.group(1)), text_key)
        prop_name = fields.get(block_key)
        return _prop_text(props.get(prop_name)) if prop_name else None

    list_name = _PAGE_ITEM_LIST.get(act_type)
    fields = _PAGE_ITEM_FIELDS.get(act_type)
    if list_name is None or fields is None:
        return None
    items = props.get(list_name)
    if not isinstance(items, list) or not 0 <= item_idx < len(items) or not isinstance(items[item_idx], dict):
        return None
    item = items[item_idx]
    if act_type == "translate" and (alternative := _ALTERNATIVE_BLOCK_RE.fullmatch(block_key)):
        return _option_text(item.get("alternatives"), int(alternative[1]), None)
    if option_why_match:
        feedback = item.get("option_why")
        why_idx = int(option_why_match.group(1))
        if act_type == "image-to-letter" and key_index is not None:
            # The span locator uses the authored index; the page payload puts
            # the answer before all distractors.
            why_idx = 0 if why_idx == key_index else why_idx + (why_idx < key_index)
        return _prop_text(feedback[why_idx]) if isinstance(feedback, list) and why_idx < len(feedback) else None
    if opt_match:
        if "opt" not in fields:
            return None
        opt_idx = int(opt_match.group(1))
        choices_name, text_key = fields["opt"]
        located = _option_text(item.get(choices_name), opt_idx, text_key)
        if located is None and act_type == "image-to-letter" and key_index is not None:
            # The ImageToLetter component offers `[answer, *distractors]`: the key is the answer
            # field, distractor n is the n-th non-key choice.
            if opt_idx == key_index:
                return _prop_text(item.get("answer"))
            distractors = item.get("distractors")
            distractor_idx = opt_idx - (1 if key_index < opt_idx else 0)
            return _option_text(distractors, distractor_idx, None) if isinstance(distractors, list) else None
        return located
    prop_name = fields.get(block_key)
    return _prop_text(item.get(prop_name)) if prop_name else None


def locate_units_in_component_props(
    stressed_doc: dict[str, Any],
    engine_pieces: dict[int, str],
    parsed_activities: dict[str, Any],
    page_jsx: dict[str, list[str]],
    *,
    spans: list[dict[str, Any]] | None = None,
) -> dict[int, str]:
    """Locate every activity unit in the props the page component receives.

    `engine_pieces` is the engine's own unit->text mapping for the activity payload it handed
    to the parser (`apply_stress_to_activities`); `parsed_activities` maps activity id to the
    parsed `ActivityParser` object (its type); `page_jsx` maps activity id to the component
    JSX block(s) of that activity as they stand in the final MDX (tracked by `generate_mdx`
    through its transforms, see `scripts/generate_mdx/unit_map.py`). For each unit group
    (activity, item, block) the concatenation of its pieces must equal the corresponding prop
    field of every block, byte for byte; otherwise the group's first unit fails closed with
    `span_location_unrendered`. Returns the located pieces keyed by unit index.
    """
    props_by_activity: dict[str, list[dict[str, Any]]] = {}
    groups: dict[tuple[Any, ...], list[int]] = {}
    for idx, unit in enumerate(stressed_doc.get("units", [])):
        if unit.get("activity") is not None:
            loc_key = (unit.get("tab"), unit.get("step"), unit.get("activity"), unit.get("item"), unit.get("block"))
            groups.setdefault(loc_key, []).append(idx)

    # The provenance key per (activity, item): the option index whose spans carry is_key: true.
    key_index_by_item: dict[tuple[Any, Any], int | None] = {}
    if spans is not None:
        keyed: dict[tuple[Any, Any], set[int]] = {}
        for loc_key in groups:
            _tab, _step, act_id, item_idx, block = loc_key
            opt_match = _OPT_BLOCK_RE.match(str(block))
            if opt_match and any(spans[i].get("is_key") is True for i in groups[loc_key] if i < len(spans)):
                keyed.setdefault((act_id, item_idx), set()).add(int(opt_match.group(1)))
        for item_key, indices_set in keyed.items():
            key_index_by_item[item_key] = next(iter(indices_set)) if len(indices_set) == 1 else None

    located: dict[int, str] = {}
    for loc_key, indices in groups.items():
        _tab, _step, act_id, item_idx, block = loc_key
        first = indices[0]
        act_obj = parsed_activities.get(act_id)
        if act_obj is None:
            raise AssemblerError(
                SPAN_LOCATION_UNRENDERED,
                f"the renderer emitted nothing for unit {first} at {loc_key}: activity {act_id!r} is not on the page",
                layer="engine",
            )
        act_type = str(getattr(act_obj, "type", ""))
        if act_id not in props_by_activity:
            blocks = page_jsx.get(str(act_id)) or []
            if not blocks:
                raise AssemblerError(
                    SPAN_LOCATION_UNRENDERED,
                    f"the renderer emitted nothing for unit {first} at {loc_key}: no {act_type} component for "
                    f"activity {act_id!r} is on the page",
                    layer="engine",
                )
            props_by_activity[act_id] = [component_props_from_jsx(block) for block in blocks]
        pieces = []
        for idx in indices:
            if idx not in engine_pieces:
                raise AssemblerError(
                    SPAN_LOCATION_UNRENDERED,
                    f"the renderer emitted nothing for unit {idx} at {loc_key}",
                    layer="engine",
                )
            pieces.append(engine_pieces[idx])
        expected = "".join(pieces)
        key_index = key_index_by_item.get((act_id, item_idx))
        for props in props_by_activity[act_id]:
            field = page_field_text(act_type, props, item_idx, block, key_index=key_index)
            if field is None:
                raise AssemblerError(
                    SPAN_LOCATION_UNRENDERED,
                    f"unit {first} at {loc_key}: the {act_type} component receives no {block!r} field for item "
                    f"{item_idx} (expected {expected!r})",
                    layer="engine",
                )
            if field != expected:
                raise AssemblerError(
                    SPAN_LOCATION_UNRENDERED,
                    f"unit {first} at {loc_key}: the {act_type} component receives {field!r} in its {block!r} "
                    f"field, not the unit text {expected!r}",
                    layer="engine",
                )
            opt_match = _OPT_BLOCK_RE.match(str(block))
            span_is_key = spans[first].get("is_key") if spans is not None and first < len(spans) else None
            if opt_match and isinstance(span_is_key, bool):
                page_is_key = page_option_is_key(
                    act_type, props, item_idx, int(opt_match.group(1)), key_index=key_index
                )
                if page_is_key is not None and page_is_key != span_is_key:
                    raise AssemblerError(
                        SPAN_KEY_NOT_ON_PAGE,
                        f"unit {first} at {loc_key}: provenance marks is_key={span_is_key} but the {act_type} "
                        f"component flags this choice {'correct' if page_is_key else 'not correct'}",
                        layer="engine",
                    )
        for idx, piece in zip(indices, pieces, strict=True):
            located[idx] = piece
    return located


@dataclass(frozen=True)
class CheckResult:
    check: int
    passed: bool
    step: str | None = None
    activity: str | None = None
    token: str | None = None
    reason: str | None = None
    layer: str | None = None
    artifacts: dict[str, Any] = field(default_factory=dict)
    code: str | None = None

    def to_dict(self) -> dict[str, Any]:
        result: dict[str, Any] = {"check": self.check, "passed": self.passed}
        if self.step is not None:
            result["step"] = self.step
        if self.activity is not None:
            result["activity"] = self.activity
        if self.token is not None:
            result["token"] = self.token
        if self.reason is not None:
            result["reason"] = self.reason
        if self.layer is not None:
            result["layer"] = self.layer
        if self.code is not None:
            result["code"] = self.code
        return result


_TRAILING_LINE_WHITESPACE_RE = re.compile(r"[ \t]+$", re.MULTILINE)


def page_text(text: str) -> str:
    """Draft or record text as the page can carry it.

    Whitespace at the end of a line is dropped (the site's markdown normalizer strips it,
    MD009); nothing else changes. Urok block text is taken this way at assembly so a unit
    never claims bytes the page has no place for. Vpravy text is not normalized: it reaches
    the page inside component props, where every byte is kept.
    """
    return _TRAILING_LINE_WHITESPACE_RE.sub("", text)


def _split_inline_spans(text: str, default_role: str) -> list[tuple[str, str]]:
    """Split text with inline markup into (role, text) spans.

    Matches {{uk:...}} as quoted_term and {{gloss:W-...}} as gloss_ref.
    All other text receives default_role.
    """
    pattern = re.compile(r"(\{\{uk:[^{}\u0300\u0301]+\}\}|\{\{gloss:W-[0-9]+\}\})")
    parts = pattern.split(text)
    spans: list[tuple[str, str]] = []
    uk_re = re.compile(r"^\{\{uk:([^{}\u0300\u0301]+)\}\}$")
    gloss_re = re.compile(r"^\{\{gloss:(W-[0-9]+)\}\}$")

    for part in parts:
        if not part:
            continue
        uk_match = uk_re.match(part)
        if uk_match:
            spans.append(("quoted_term", strip_accents(uk_match.group(1))))
            continue
        gloss_match = gloss_re.match(part)
        if gloss_match:
            spans.append(("gloss_ref", strip_accents(part)))
            continue
        spans.append((default_role, part))

    return spans


def plan_quote_units(
    expanded: ExpandedDocument,
    provenance: dict[str, Any],
    draft: dict[str, Any],
    lesson: dict[str, Any],
    pack: dict[str, Any],
) -> frozenset[int]:
    """Locate exact, plan-listed source quote occurrences for display only.

    Use the existing quote block and record provenance, never punctuation or
    a text search. A unit must cover the whole pack span with the assembler's
    plain-text normalization; partial or rewritten quotes get no admission.
    """
    planned = {step["id"]: set(step.get("evidence") or []) for step in lesson.get("steps") or []}
    blocks = {
        (step["id"], index): block
        for step in draft.get("steps") or []
        for index, block in enumerate(step.get("blocks") or [])
        if block.get("kind") == "quote"
    }
    texts = {record["id"]: record for record in pack.get("texts") or []}
    spans = provenance.get("spans") or []
    if len(spans) != len(expanded.units):
        return frozenset()
    admitted = set()
    for unit, span in zip(expanded.units, spans, strict=True):
        if (
            unit.tab != "urok" or unit.role != "record_print"
            or unit.activity is not None or unit.item is not None
            or span.get("source") != "record" or span.get("record_kind") != "quote"
            or span.get("role") != unit.role
            or any(span.get(key) != value for key, value in unit.locator().items())
        ):
            continue
        block = blocks.get((unit.step, unit.block), {})
        ref = block.get("ref")
        record = texts.get(ref)
        if not record or ref != span.get("ref") or ref not in planned.get(unit.step, set()):
            continue
        quote = record.get("quote")
        if not isinstance(quote, str):
            continue
        exact = strip_accents(page_text(quote))
        if (
            unit.text == exact and span.get("text") == exact
            and span.get("start") == 0 and span.get("end") == len(exact)
            and span.get("span") == 0
        ):
            admitted.add(unit.index)
    return frozenset(admitted)


def _shared_dialogue_english(dialogue: dict[str, Any]) -> list[Any]:
    """The one English line that serves a trial exchange whose turns are all the same words, else ``[]``.

    The writer still supplies English for every turn. Identical turns need it printed once, below the exchange.
    """
    texts = [line.get("text") for line in dialogue.get("lines") or [] if isinstance(line, dict)]
    english = dialogue.get("translation_en") or []
    same = len(texts) > 1 and len(english) == len(texts) and len(set(texts)) == 1 and len(set(english)) == 1
    return english[:1] if same and str(english[0]).strip() else []


def assemble_expanded_document(
    draft: dict[str, Any],
    plan: dict[str, Any],
    pack: dict[str, Any],
    words_store: dict[str, Any],
    level: str,
    slug: str,
    lesson_n: int,
    *,
    repo_root: Path | None = None,
    ear_only_words: frozenset[str] = frozenset(),
    adapt_letters: Set[str] | None = None,
    adapt_word_ids: Set[str] = frozenset(),
    known_letters: Set[str] | None = None,
    allowlist: Allowlist | None = None,
    trial: A1TrialLesson | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Assemble lesson draft into expanded document and provenance structures.

    Returns (expanded_doc_dict, provenance_dict).
    Every unit carries 'step' (plan step id, or None for tabs without steps).
    Plain forms only: quotes, examples, paradigms, glosses have accents stripped.
    Fails closed with named AssemblerError codes on missing records.
    """
    status = draft.get("status")
    if status != "ok":
        raise AssemblerError(DRAFT_STATUS_NOT_OK, f"draft status is {status!r}, expected 'ok'")

    lesson_entry: dict[str, Any] = {}
    for entry in plan.get("lessons", []):
        if isinstance(entry, dict) and entry.get("n") == lesson_n:
            lesson_entry = entry
            break
    if not lesson_entry:
        raise AssemblerError("lesson_not_found", f"lesson {lesson_n} not found in plan")
    texts = {record["id"]: record for record in pack.get("texts") or [] if isinstance(record, dict) and "id" in record}
    examples = {record["id"]: record for record in pack.get("examples") or [] if isinstance(record, dict) and "id" in record}
    try:
        excerpt_errors = publication.printed_excerpt_errors(draft, lesson_entry, texts, examples, repo_root=repo_root)
    except ValueError as exc:
        raise AssemblerError(str(exc).split(":", 1)[0], str(exc), layer="pack") from exc
    if excerpt_errors:
        raise AssemblerError(publication.codes.EXCERPT_LESSON_BUDGET, excerpt_errors[0], layer="writer")

    planned_tasks = {step["id"]: step["task"] for step in lesson_entry.get("steps", []) if "task" in step} if level == "a1" else {}
    if planned_tasks and [step.get("id") for step in draft.get("steps", [])] != [step["id"] for step in lesson_entry["steps"]]:
        raise AssemblerError("recap_task_order", "draft must preserve approved recap step order")
    literacy = bool((lesson_entry.get("inventory", {}).get("phonetics") or {}).get("letters"))
    # Any other A1 lesson reads a glyph against the resolver allowlist: its cumulative taught
    # letters, and the learner-usable forms of the words this lesson may use.
    taught_letters: frozenset[str] = frozenset()
    allowed_words: FormIndex | None = None
    if level == "a1" and allowlist is not None and not literacy:
        taught_letters, allowed_words = allowlist.letters, FormIndex(allowlist)
    include_english = body_english_support_allowed(level, plan_arc_position(plan))

    words_by_id: dict[str, dict[str, Any]] = {}
    for w in words_store.get("words", []):
        if isinstance(w, dict) and "id" in w:
            words_by_id[w["id"]] = w

    texts_by_id: dict[str, dict[str, Any]] = {}
    for t in pack.get("texts", []):
        if isinstance(t, dict) and "id" in t:
            texts_by_id[t["id"]] = t

    examples_by_id: dict[str, dict[str, Any]] = {}
    for ex in pack.get("examples", []):
        if isinstance(ex, dict) and "id" in ex:
            examples_by_id[ex["id"]] = ex

    videos_by_id: dict[str, dict[str, Any]] = {}
    for v in pack.get("videos", []):
        if isinstance(v, dict) and "id" in v:
            videos_by_id[v["id"]] = v

    paradigms_by_id: dict[str, dict[str, Any]] = {}
    for st in lesson_entry.get("steps", []):
        if isinstance(st, dict) and "paradigm" in st and isinstance(st["paradigm"], dict):
            pid = st["paradigm"].get("id")
            if pid:
                paradigms_by_id[pid] = st["paradigm"]

    errors_by_id: dict[str, dict[str, Any]] = {}
    for e in pack.get("errors", []):
        if isinstance(e, dict) and "id" in e:
            errors_by_id[e["id"]] = e

    units: list[dict[str, Any]] = []
    spans: list[dict[str, Any]] = []
    block_span_counts: dict[tuple[Any, ...], int] = {}
    block_offsets: dict[tuple[Any, ...], int] = {}

    def add_unit(
        tab: str,
        step: str | None,
        activity: str | None,
        item: int | None,
        block: int | str,
        role: str,
        text: str,
        *,
        source: str = "writer_prose",
        ref: str | None = None,
        record_kind: str | None = None,
        record_side: str | None = None,
        option_origin: str | None = None,
        is_key: bool | None = None,
    ) -> None:
        if role == "quoted_term" and (literacy or allowed_words is not None):
            # A letter, its bracketed sound, or a capital/small pair is a
            # phonetics item. A multi-letter word keeps the ordinary word path.
            # A lesson that teaches letters sends every glyph here, so Check 7
            # names an untaught one. In any other A1 lesson a word the lesson
            # may use keeps its word reading, a taught glyph is a letter, and
            # an untaught glyph keeps the word path and its refusal.
            letter_tokens = tokenize(text)
            if letter_tokens and all(
                token.kind == "cyrillic" and (
                    len(token.lookup) == 1
                    or (len(token.lookup) == 2 and token.lookup[0].casefold() == token.lookup[1].casefold())
                )
                and (
                    literacy
                    or (
                        allowed_words is not None
                        and token.lookup[0].casefold() in taught_letters
                        and not allowed_words.candidates(token)
                    )
                )
                for token in letter_tokens
            ):
                role = "phonetics"
        if role == "gloss_ref":
            # The page prints the word record's lemma and gloss here; the writer only typed the id.
            gloss_match = _GLOSS_MARKUP_RE.match(text)
            if gloss_match is None:
                raise AssemblerError("gloss_ref_malformed", f"gloss reference {text!r} is not {{{{gloss:W-n}}}}")
            source = "record"
            ref = gloss_match.group(1)
        exact_formula = source == "record" and words_by_id.get(ref, {}).get("kind") == "formula"
        clean = strip_accents(text) if source != "writer_prose" and not exact_formula else text
        loc_key = (tab, step, activity, item, block)
        span_idx = block_span_counts.get(loc_key, 0)
        start_off = block_offsets.get(loc_key, 0)
        end_off = start_off + len(clean)
        block_span_counts[loc_key] = span_idx + 1
        block_offsets[loc_key] = end_off

        units.append(
            {
                "tab": tab,
                "step": step,
                "activity": activity,
                "item": item,
                "block": block,
                "role": role,
                "text": clean,
            }
        )
        record_kind = (record_kind or derive_record_kind(ref, tab)) if source == "record" else None
        spans.append(
            {
                "tab": tab,
                "step": step,
                "activity": activity,
                "item": item,
                "block": block,
                "span": span_idx,
                "start": start_off,
                "end": end_off,
                "source": source,
                "ref": ref,
                "role": role,
                "text": clean,
                "record_kind": record_kind,
                "record_side": record_side,
                "option_origin": option_origin,
                "is_key": is_key,
            }
        )

    # 1. Tab: urok (Lesson)
    for step in draft.get("steps", []):
        if not isinstance(step, dict):
            continue
        step_id = step.get("id")
        lead_in = step.get("lead_in")
        if lead_in:
            for role, span_text in _split_inline_spans(page_text(lead_in), "narration"):
                add_unit("urok", step_id, None, None, "lead_in", role, span_text, source="writer_prose")

        blocks = step.get("blocks", [])
        for block_idx, block in enumerate(blocks):
            if not isinstance(block, dict):
                continue
            kind = block.get("kind")

            if kind == "prose":
                prose_text = block.get("text", "")
                for role, span_text in _split_inline_spans(page_text(prose_text), "narration"):
                    add_unit("urok", step_id, None, None, block_idx, role, span_text, source="writer_prose")

            elif kind == "example":
                ref_id = block.get("ref", "")
                ex_rec = examples_by_id.get(ref_id)
                if ex_rec is None:
                    raise AssemblerError(EXAMPLE_NOT_FOUND, f"example record {ref_id} not found in pack")
                ex_text = page_text(str(ex_rec.get("text", "")))
                add_unit("urok", step_id, None, None, block_idx, "record_print", ex_text, source="record", ref=ref_id)

            elif kind == "quote":
                ref_id = block.get("ref", "")
                t_rec = texts_by_id.get(ref_id)
                if t_rec is None:
                    raise AssemblerError(TEXT_NOT_FOUND, f"quote record {ref_id} not found in pack")
                quote_text = page_text(str(t_rec.get("quote", "")))
                add_unit(
                    "urok", step_id, None, None, block_idx, "record_print", quote_text, source="record", ref=ref_id
                )

            elif kind == "paradigm":
                ref_id = block.get("ref", "")
                p_info = paradigms_by_id.get(ref_id)
                if p_info is None:
                    raise AssemblerError(PARADIGM_NOT_FOUND, f"paradigm {ref_id} not found in lesson steps")
                wid = p_info.get("word", "")
                w_rec = words_by_id.get(wid)
                if w_rec is None:
                    raise AssemblerError(
                        WORD_NOT_FOUND, f"word record {wid} for paradigm {ref_id} not found in words store"
                    )
                for f_idx, ftag in enumerate(p_info.get("forms", [])):
                    form_entry = form_for_tag(w_rec, ftag)
                    if form_entry is None:
                        raise AssemblerError(
                            FORM_NOT_FOUND, f"form tag {ftag} not found for word {wid} in paradigm {ref_id}"
                        )
                    p_form_text = str(form_entry.get("form") or form_entry.get("stressed") or "")
                    add_unit(
                        "urok",
                        step_id,
                        None,
                        None,
                        f"paradigm_{block_idx}_{f_idx}",
                        "record_print",
                        p_form_text,
                        source="record",
                        ref=wid,
                    )

            elif kind == "table":
                rows = block.get("rows", [])
                for r_idx, row in enumerate(rows):
                    if isinstance(row, list):
                        for c_idx, cell in enumerate(row):
                            c_str = str(cell)
                            for role, span_text in _split_inline_spans(page_text(c_str), "narration"):
                                add_unit(
                                    "urok",
                                    step_id,
                                    None,
                                    None,
                                    f"table_{block_idx}_{r_idx}_{c_idx}",
                                    role,
                                    span_text,
                                    source="writer_prose",
                                )

            elif kind == "pronunciation":
                pron_text = block.get("text", "")
                for role, span_text in _split_inline_spans(page_text(pron_text), "narration"):
                    add_unit("urok", step_id, None, None, block_idx, role, span_text, source="writer_prose")

            elif kind == "bilingual":
                uk_lines = block.get("uk", [])
                for line_idx, line in enumerate(uk_lines):
                    l_str = str(line)
                    for role, span_text in _split_inline_spans(page_text(l_str), "narration"):
                        add_unit(
                            "urok",
                            step_id,
                            None,
                            None,
                            f"bilingual_{block_idx}_{line_idx}",
                            role,
                            span_text,
                            source="writer_prose",
                        )
                for line_idx, line in enumerate(block.get("en", [])):
                    add_unit(
                        "urok",
                        step_id,
                        None,
                        None,
                        f"bilingual_en_{block_idx}_{line_idx}",
                        "vesum_exempt",
                        str(line),
                        source="writer_prose",
                    )

            elif kind in ("culture", "tip", "summary", "callout"):
                txt = block.get("text", "")
                for role, span_text in _split_inline_spans(page_text(txt), "narration"):
                    add_unit("urok", step_id, None, None, block_idx, role, span_text, source="writer_prose")

            elif kind == "video":
                ref_id = block.get("ref", "")
                vid_rec = videos_by_id.get(ref_id)
                if vid_rec is None:
                    raise AssemblerError(VIDEO_NOT_FOUND, f"video record {ref_id} not found in pack")
                v_lead = block.get("lead_in")
                if v_lead:
                    for role, span_text in _split_inline_spans(page_text(v_lead), "narration"):
                        add_unit(
                            "urok",
                            step_id,
                            None,
                            None,
                            f"video_lead_{block_idx}",
                            role,
                            span_text,
                            source="writer_prose",
                        )

            elif kind == "dialogue":
                dial = draft.get("dialogue") or {}
                for line_idx, line in enumerate(dial.get("lines", [])):
                    if isinstance(line, dict):
                        _resolve_dialogue_line_audio(line, line_idx + 1, videos_by_id, repo_root=repo_root)
                        l_text = str(line.get("text", ""))
                        for role, span_text in _split_inline_spans(page_text(l_text), "dialogue_line"):
                            add_unit(
                                "urok",
                                step_id,
                                None,
                                None,
                                f"dialogue_{line_idx}",
                                role,
                                span_text,
                                source="writer_prose",
                            )
                shared = _shared_dialogue_english(dial) if trial is not None else []
                for line_idx, line in enumerate((shared or dial.get("translation_en") or []) if include_english else []):
                    add_unit(
                        "urok",
                        step_id,
                        None,
                        None,
                        f"dialogue_translation_{line_idx}",
                        "vesum_exempt",
                        str(line),
                        source="writer_prose",
                    )

        task = planned_tasks.get(step_id)
        if task:
            for key, text in [("context_en", task["context_en"]), ("instruction_en", task["instruction_en"]),
                              ("response_mode", "Response: " + RESPONSE_MODE_LABELS[task["response_mode"]]),
                              *[(f"criterion_{i}", value) for i, value in enumerate(task["success_criteria_en"])]]:
                add_unit("urok", step_id, None, None, f"recap_{key}", "instruction", page_text(text), source="writer_prose")
            for i, selection in enumerate(task["learner_reads"]):
                ref = selection if isinstance(selection, str) else selection["ref"]
                evidence = next(st for st in lesson_entry["steps"] if st["id"] == step_id).get("evidence", [])
                selected, attribution = recap_learner_print(selection, evidence, pack, repo_root=repo_root)
                # The trial tests decoding this exact print. Resolve it as letters/syllables,
                # so the store supplies neither stress nor a gloss for the closing selection.
                role = "phonetics" if trial is not None else "record_print"
                add_unit("urok", step_id, None, None, f"recap_print_{i}", role, page_text(selected), source="record", ref=ref)
                if attribution:
                    add_unit("urok", step_id, None, None, f"recap_attribution_{i}", "vesum_exempt",
                             attribution, source="record", ref=ref)

    # Consolidation lead-in
    consol_lead = (draft.get("consolidation") or {}).get("lead_in")
    if consol_lead:
        for role, span_text in _split_inline_spans(page_text(consol_lead), "narration"):
            add_unit("urok", None, None, None, "consolidation_lead_in", role, span_text, source="writer_prose")

    # 2. Activities. The renderer injects a draft activity block into Lesson.
    act_to_step: dict[str, str] = {}
    for st in lesson_entry.get("steps", []):
        if isinstance(st, dict):
            st_id = st.get("id")
            if st_id:
                for act_ref in st.get("practice", []):
                    if isinstance(act_ref, str):
                        act_to_step[act_ref] = st_id

    inline_activity_ids: set[str] = set()
    for st in draft.get("steps", []):
        if isinstance(st, dict):
            st_id = st.get("id")
            if st_id:
                for bl in st.get("blocks", []):
                    if isinstance(bl, dict) and bl.get("kind") == "activity":
                        act_ref = bl.get("ref")
                        if isinstance(act_ref, str):
                            act_to_step[act_ref] = st_id
                            inline_activity_ids.add(act_ref)

    plan_acts_by_id = {
        act["id"]: act for act in (lesson_entry.get("activities") or []) if isinstance(act, dict) and "id" in act
    }

    try:
        activities, resolved_choices = materialize_activities(
            draft, lesson_entry, pack, words_store, repo_root=repo_root, known_letters=known_letters,
            trial=trial is not None,
        )
    except ChoiceError as error:
        raise AssemblerError(error.code, error.detail, layer=error.layer) from error
    for act in activities:
        if not isinstance(act, dict):
            continue
        act_id = act.get("id")
        if not act_id or act_id not in plan_acts_by_id:
            raise AssemblerError(ACTIVITY_NOT_FOUND, f"draft activity {act_id} not found in plan")
        act_type = plan_acts_by_id[act_id].get("type")
        act_step = act_to_step.get(act_id)
        act_tab = "urok" if act_id in inline_activity_ids else "vpravy"
        instr = act.get("instruction")
        if instr:
            for role, span_text in _split_inline_spans(str(instr), "instruction"):
                add_unit(act_tab, act_step, act_id, None, "instruction", role, span_text, source="writer_prose")

        if act_type == "observe":
            if isinstance(prompt := act.get("prompt"), str):
                for role, span_text in _split_inline_spans(prompt, "item_prompt"):
                    add_unit(act_tab, act_step, act_id, None, "prompt", role, span_text, source="writer_prose")
            for idx, example in enumerate(act.get("examples") or []):
                example = str(example.get("text", "")) if isinstance(example, dict) else str(example)
                # Only adapted letter drills (or A1 trial guided letter passes) use the phonetics allowlist.
                letter_drill = (
                    (adapt_letters is not None or (trial is not None and trial.print_with_support))
                    and (tokens := tokenize(example))
                    and all(token.kind == "cyrillic" and len(token.lookup) == 1 for token in tokens)
                )
                for role, span_text in _split_inline_spans(example, "phonetics" if letter_drill else "item_prompt"):
                    add_unit(act_tab, act_step, act_id, None, f"opt_{idx}", role, span_text, source="writer_prose")

        if act_type == "letter-grid":
            for idx, letter in enumerate(act.get("letters") or []):
                for field in _LETTER_GRID_FIELDS:
                    if isinstance(text := letter.get(field), str):
                        role = "phonetics" if field in {"upper", "lower"} else "item_prompt"
                        for span_role, span_text in _split_inline_spans(text, role):
                            add_unit(act_tab, act_step, act_id, None, f"letter_{idx}_{field}", span_role, span_text)

        if act_type == "pick-syllables" and "syllables" in act:
            syls = act.get("syllables") or []
            corr_indices = set(act.get("correctIndices") or [])
            for s_idx, syl in enumerate(syls):
                is_key = s_idx in corr_indices
                for role, span_text in _split_inline_spans(str(syl), "item_option"):
                    add_unit(
                        act_tab,
                        act_step,
                        act_id,
                        None,
                        f"opt_{s_idx}",
                        role,
                        span_text,
                        source="writer_prose",
                        option_origin="writer_typed",
                        is_key=is_key,
                    )

        if act_type in {"pick-syllables", "order"} and isinstance(act.get("explanation"), str):
            for role, span_text in _split_inline_spans(act["explanation"], "instruction"):
                add_unit(act_tab, act_step, act_id, None, "explanation", role, span_text, source="writer_prose")

        if act_type == "match-up":
            for pair_idx, pair in enumerate(act.get("pairs", [])):
                for side, block, record in record_bound_pair_sides(pair, pair_idx):
                    add_unit(
                        act_tab, act_step, act_id, None, block, "item_option", pair[side],
                        source="record", ref=record, record_kind="word", option_origin="record_derived",
                    )
                if isinstance(pair, dict) and isinstance(pair.get("why"), str):
                    for role, span_text in _split_inline_spans(pair["why"], "instruction"):
                        add_unit(
                            act_tab,
                            act_step,
                            act_id,
                            None,
                            f"pair_why_{pair_idx}",
                            role,
                            span_text,
                            source="writer_prose",
                        )

        if act_type == "phrase-table":
            for group_idx, group in enumerate(act["groups"]):
                for phrase_idx, phrase in enumerate(group["phrases"]):
                    text = phrase["phrase"] if isinstance(phrase, dict) else phrase
                    for role, span_text in _split_inline_spans(text, "item_prompt"):
                        add_unit(
                            act_tab, act_step, act_id, None, f"phrase_{group_idx}_{phrase_idx}",
                            role, span_text, source="writer_prose",
                        )

        if act_type == "group-sort":
            for group_idx, group in enumerate(act.get("groups", [])):
                if not isinstance(group, dict):
                    continue
                for entry_idx, entry in enumerate(group.get("items", [])):
                    if isinstance(entry, dict) and isinstance(entry.get("text"), str):
                        for role, span_text in _split_inline_spans(entry["text"], "item_prompt"):
                            add_unit(
                                act_tab,
                                act_step,
                                act_id,
                                None,
                                f"group_{group_idx}_{entry_idx}",
                                role,
                                span_text,
                                source="writer_prose",
                            )
                    if isinstance(entry, dict) and isinstance(entry.get("why"), str):
                        for role, span_text in _split_inline_spans(entry["why"], "instruction"):
                            add_unit(
                                act_tab,
                                act_step,
                                act_id,
                                None,
                                f"entry_why_{group_idx}_{entry_idx}",
                                role,
                                span_text,
                                source="writer_prose",
                            )

        for item_idx, item in enumerate(act.get("items", [])):
            if not isinstance(item, dict):
                continue

            typed_translate = act_type == "translate" and not item.get("options")
            prompt = receipts.requirement_sentence(item) or (item.get("source") if typed_translate else None)
            if prompt:
                if act_type == "fill-in" and item.get("mode") == "orthography":
                    marker = re.search(r"_{3,}|\[blank\]", prompt)
                    if marker is None:
                        raise AssemblerError("orthography_slot_missing", f"{act_id} item {item_idx} has no blank")
                    start, end = marker.span()
                    while start and (prompt[start - 1].isalpha() or prompt[start - 1] in "'’ʼ`‘"):
                        start -= 1
                    while end < len(prompt) and (prompt[end].isalpha() or prompt[end] in "'’ʼ`‘"):
                        end += 1
                    for role, span_text in _split_inline_spans(prompt[:start], "item_prompt"):
                        add_unit(act_tab, act_step, act_id, item_idx, "prompt", role, span_text, source="writer_prose")
                    add_unit(
                        act_tab,
                        act_step,
                        act_id,
                        item_idx,
                        "prompt",
                        "vesum_exempt",
                        prompt[start:end],
                        source="writer_prose",
                    )
                    for role, span_text in _split_inline_spans(prompt[end:], "item_prompt"):
                        add_unit(act_tab, act_step, act_id, item_idx, "prompt", role, span_text, source="writer_prose")
                elif act_type == "error-correction":
                    error_ref = item.get("error_ref")
                    err_rec = errors_by_id.get(error_ref) if error_ref else None
                    error_text = err_rec.get("incorrect") if err_rec else item.get("error")
                    if isinstance(error_text, str) and error_text and error_text in prompt:
                        before, after = prompt.split(error_text, 1)
                        for role, span_text in _split_inline_spans(before, "item_prompt"):
                            add_unit(
                                act_tab, act_step, act_id, item_idx, "prompt", role, span_text, source="writer_prose"
                            )
                        add_unit(
                            act_tab,
                            act_step,
                            act_id,
                            item_idx,
                            "prompt",
                            "error_text",
                            error_text,
                            source="record",
                            ref=error_ref,
                            record_kind="error",
                            record_side="incorrect",
                        )
                        for role, span_text in _split_inline_spans(after, "item_prompt"):
                            add_unit(
                                act_tab, act_step, act_id, item_idx, "prompt", role, span_text, source="writer_prose"
                            )
                    else:
                        for role, span_text in _split_inline_spans(prompt, "item_prompt"):
                            add_unit(
                                act_tab, act_step, act_id, item_idx, "prompt", role, span_text, source="writer_prose"
                            )
                else:
                    for role, span_text in _split_inline_spans(prompt, "item_prompt"):
                        add_unit(act_tab, act_step, act_id, item_idx, "prompt", role, span_text, source="writer_prose")

            # Answer-like candidate fields: only string values are answer text. Booleans
            # (true/false activities) and integers (`correct` as an option index in quiz and
            # odd-one-out items) are keys, not text to resolve, stress or render. A string
            # `answer` on a choice type names one of the options (check 4: answer_not_in_options)
            # and is a key too: the page prints only the option it flags correct, so the option
            # span (is_key: true) carries that text.
            # For error-correction, use the field validated by check 4 (correction, falling back to answer).
            if act_type == "error-correction":
                corr_val = item.get("correction") if item.get("correction") is not None else item.get("answer")
                answer = corr_val if isinstance(corr_val, str) and corr_val.strip() else None
            elif string_key_answer(act_type, item) is not None:
                answer = None
            else:
                answer = None
                for key in ("answer", "correction", "target", "correct", "is_true", "isTrue"):
                    val = item.get(key)
                    if isinstance(val, str) and val.strip():
                        answer = val
                        break
            if answer:
                if act_type == "translate":
                    # The translation parser trims the edges of answer text.
                    answer = answer.strip()
                for role, span_text in _split_inline_spans(answer, "item_answer"):
                    if act_type == "error-correction":
                        error_ref = item.get("error_ref")
                        add_unit(
                            act_tab,
                            act_step,
                            act_id,
                            item_idx,
                            "answer",
                            role,
                            span_text,
                            source="record",
                            ref=error_ref,
                            record_kind="error",
                            record_side="correct",
                        )
                    else:
                        add_unit(act_tab, act_step, act_id, item_idx, "answer", role, span_text, source="writer_prose")

            if typed_translate:
                for alt_idx, alternative in enumerate(item.get("alternatives") or []):
                    for role, span_text in _split_inline_spans(alternative.strip(), "item_answer"):
                        add_unit(
                            act_tab, act_step, act_id, item_idx, f"alternative_{alt_idx}", role, span_text,
                            source="writer_prose",
                        )

            resolved_choice = resolved_choices.get((act_id, item_idx))
            if resolved_choice is not None:
                for opt_idx, option in enumerate(resolved_choice.options):
                    add_unit(
                        act_tab, act_step, act_id, item_idx, f"opt_{opt_idx}", "item_option", option.text,
                        source="record", ref=option.ref, record_kind=option.record_kind,
                        option_origin="record_derived", is_key=opt_idx == resolved_choice.key,
                    )
            elif act_type == "odd-one-out" and "words" in item:
                words_list = item.get("words") or []
                corr_idx = item.get("correct") if isinstance(item.get("correct"), int) else None
                ans_str = str(item.get("answer")) if item.get("answer") is not None else None
                for opt_idx, w_val in enumerate(words_list):
                    is_key = (opt_idx == corr_idx) if corr_idx is not None else (str(w_val) == ans_str)
                    for role, span_text in _split_inline_spans(str(w_val), "item_option"):
                        add_unit(
                            act_tab,
                            act_step,
                            act_id,
                            item_idx,
                            f"opt_{opt_idx}",
                            role,
                            span_text,
                            source="writer_prose",
                            option_origin="writer_typed",
                            is_key=is_key,
                        )
            elif act_type == "pick-syllables" and "syllables" in item:
                syls = item.get("syllables") or []
                corr_indices = set(item.get("correctIndices") or [])
                for opt_idx, syl in enumerate(syls):
                    is_key = opt_idx in corr_indices
                    for role, span_text in _split_inline_spans(str(syl), "item_option"):
                        add_unit(
                            act_tab,
                            act_step,
                            act_id,
                            item_idx,
                            f"opt_{opt_idx}",
                            role,
                            span_text,
                            source="writer_prose",
                            option_origin="writer_typed",
                            is_key=is_key,
                        )
            else:
                opts = item.get("options") or item.get("choices") or item.get("distractors") or []
                if act_type == "fill-in" and item.get("mode") == "form-choice":
                    word_ref = item.get("record")
                    if not isinstance(word_ref, str) or not word_ref:
                        # Same named reason as check 4: a form-choice item without its word record is
                        # invalid, never a set of writer-typed options.
                        raise AssemblerError(
                            "form_choice_options_invalid",
                            f"form-choice item {item_idx} of {act_id} names no word record",
                            layer="writer",
                        )
                    ans_text = item.get("answer")
                    for block, opt_str in form_choice_options(item):
                        is_key = opt_str == str(ans_text)
                        for role, span_text in _split_inline_spans(opt_str, "item_option"):
                            add_unit(
                                act_tab,
                                act_step,
                                act_id,
                                item_idx,
                                block,
                                role,
                                span_text,
                                source="record",
                                ref=word_ref,
                                record_kind="word",
                                option_origin="store",
                                is_key=is_key,
                            )
                elif opts:
                    for opt_idx, opt in enumerate(opts):
                        if isinstance(opt, bool):
                            continue
                        opt_val = opt.get("text") if isinstance(opt, dict) else opt
                        if opt_val is None or isinstance(opt_val, bool):
                            continue
                        opt_str = str(opt_val)
                        if act_type == "translate":
                            opt_str = opt_str.strip()

                        is_key = False
                        if act_type in ("quiz", "multiple-choice"):
                            if "_resolved_key_index" in item:
                                is_key = opt_idx == item["_resolved_key_index"]
                            else:
                                res_key = _resolve_single_quiz_key(item, opts)
                                is_key = opt_idx == res_key
                        elif isinstance(opt, dict) and "correct" in opt:
                            is_key = bool(opt.get("correct"))
                        elif act_type == "fill-in":
                            is_key = opt_str == item.get("answer")
                        elif act_type == "error-correction":
                            corr = item.get("correction") or item.get("answer")
                            is_key = opt_str == str(corr)
                        elif act_type == "image-to-letter":
                            is_key = opt_str == item.get("letter")
                        elif act_type == "translate":
                            if isinstance(opt, dict) and "correct" in opt:
                                is_key = bool(opt.get("correct"))
                            elif "answer" in item:
                                is_key = opt_str == item.get("answer")
                        elif act_type == "select":
                            is_key = bool(opt.get("correct")) if isinstance(opt, dict) else False
                        else:
                            if "correct" in item and isinstance(item["correct"], int):
                                is_key = opt_idx == item["correct"]
                            elif "answer" in item and isinstance(item["answer"], str):
                                is_key = opt_str == item["answer"]

                        for role, span_text in _split_inline_spans(opt_str, "item_option"):
                            add_unit(
                                act_tab,
                                act_step,
                                act_id,
                                item_idx,
                                f"opt_{opt_idx}",
                                role,
                                span_text,
                                source="writer_prose",
                                option_origin="writer_typed",
                                is_key=is_key,
                            )

            err_txt = None
            for key in ("error", "incorrect"):
                val = item.get(key)
                if val is not None and not isinstance(val, bool) and str(val).strip():
                    err_txt = str(val)
                    break
            if err_txt:
                for role, span_text in _split_inline_spans(err_txt, "error_text"):
                    if act_type == "error-correction":
                        error_ref = item.get("error_ref")
                        add_unit(
                            act_tab,
                            act_step,
                            act_id,
                            item_idx,
                            "error",
                            role,
                            span_text,
                            source="record",
                            ref=error_ref,
                            record_kind="error",
                            record_side="incorrect",
                        )
                    else:
                        add_unit(act_tab, act_step, act_id, item_idx, "error", role, span_text, source="writer_prose")

            expl = item.get("explanation")
            if expl and isinstance(expl, str):
                for role, span_text in _split_inline_spans(expl, "instruction"):
                    add_unit(
                        act_tab, act_step, act_id, item_idx, "explanation", role, span_text, source="writer_prose"
                    )

            feedback = item.get("option_why")
            for why_idx, why in enumerate(feedback if isinstance(feedback, list) else []):
                if isinstance(why, str):
                    for role, span_text in _split_inline_spans(why, "instruction"):
                        add_unit(
                            act_tab,
                            act_step,
                            act_id,
                            item_idx,
                            f"option_why_{why_idx}",
                            role,
                            span_text,
                            source="writer_prose",
                        )

            pairs = item.get("pairs") or []
            for p_idx, pair in enumerate(pairs):
                if isinstance(pair, dict):
                    left = pair.get("left") if not isinstance(pair.get("left"), bool) else None
                    if left is None:
                        left = pair.get("prompt") if not isinstance(pair.get("prompt"), bool) else None
                    right = pair.get("right") if not isinstance(pair.get("right"), bool) else None
                    if right is None:
                        right = pair.get("answer") if not isinstance(pair.get("answer"), bool) else None
                    if left:
                        for role, span_text in _split_inline_spans(str(left), "item_prompt"):
                            add_unit(
                                act_tab,
                                act_step,
                                act_id,
                                item_idx,
                                f"pair_l_{p_idx}",
                                role,
                                span_text,
                                source="writer_prose",
                            )
                    if right:
                        for role, span_text in _split_inline_spans(str(right), "item_answer"):
                            add_unit(
                                act_tab,
                                act_step,
                                act_id,
                                item_idx,
                                f"pair_r_{p_idx}",
                                role,
                                span_text,
                                source="writer_prose",
                            )

    # 3. Tab: slovnyk (Vocabulary)
    vocab_inv = lesson_entry.get("inventory", {}).get("vocabulary", {})
    core_items = vocab_inv.get("core", [])
    incidental_items = vocab_inv.get("incidental", [])

    reading = closing_reading(lesson_entry, pack, words_store, [u["text"] for u in _trial_recap_print(trial, units)])
    carrier_words, carrier_urls = (
        letter_carriers(draft, lesson_entry, pack, words_store, known_letters) if trial is not None else (frozenset(), frozenset())
    )
    seen_vocab = set(ear_only_words | reading.word_ids | carrier_words)
    for c in core_items:
        if isinstance(c, dict):
            wid = c.get("evidence")
            if wid and wid not in seen_vocab:
                seen_vocab.add(wid)
                w_rec = words_by_id.get(wid)
                if not w_rec:
                    raise AssemblerError(WORD_NOT_FOUND, f"core word {wid} not found in words store")
                lemma = str(printed(w_rec) or "")
                add_unit("slovnyk", None, None, None, f"core_{wid}", "record_print", lemma, source="record", ref=wid)

    for inc in incidental_items:
        wid = inc.get("evidence") if isinstance(inc, dict) else inc
        if isinstance(wid, str) and wid not in seen_vocab:
            seen_vocab.add(wid)
            w_rec = words_by_id.get(wid)
            if not w_rec:
                raise AssemblerError(WORD_NOT_FOUND, f"incidental word {wid} not found in words store")
            lemma = str(printed(w_rec) or "")
            add_unit("slovnyk", None, None, None, f"inc_{wid}", "record_print", lemma, source="record", ref=wid)

    # 4. Tab: resursy (Resources) - CITED ids only
    resursy_adapt_letters = None if (trial is not None and trial.print_with_support) else adapt_letters
    resources = build_resursy_entries(
        lesson_entry, pack, repo_root=repo_root,
        adapt_letters=resursy_adapt_letters, adapt_word_ids=adapt_word_ids, words_store=words_store,
        scored_urls=scored_listening_urls(lesson_entry, pack, draft, words_store),
        held_out_urls=reading.urls | reading.source_urls | carrier_urls,
        trial=trial is not None,
    )
    for cid, clip in ear_vocabulary_entries(
        draft, pack, resources, ear_only_words,
        adapt_letters=resursy_adapt_letters, adapt_word_ids=adapt_word_ids, words_store=words_store,
    ):
        add_unit("slovnyk", None, None, None, f"audio_{cid}", "vesum_exempt", clip["title"], source="record", ref=cid)
    for cid, section, resource in resources:
        # Resource metadata is exempt from vocabulary checks; quote prose is not.
        role = "vesum_exempt" if section == "books" else "record_print"
        add_unit("resursy", None, None, None, f"res_{cid}", role, resource["title"], source="record", ref=cid)

    expanded_doc = {
        "expanded_schema": 1,
        "lesson": {
            "level": level,
            "slug": slug,
            "n": lesson_n,
        },
        "units": units,
    }

    provenance_doc = {
        "provenance_schema": 1,
        "lesson": {
            "level": level,
            "slug": slug,
            "n": lesson_n,
        },
        "spans": spans,
    }

    return expanded_doc, provenance_doc


def write_expanded_document(
    expanded_doc: dict[str, Any],
    provenance_doc: dict[str, Any],
    output_dir: Path,
    lesson_n: int,
) -> tuple[Path, Path]:
    """Write expanded document with lock sidecar, and provenance document with lock sidecar."""
    output_dir.mkdir(parents=True, exist_ok=True)
    exp_path = output_dir / f"lesson-{lesson_n}.expanded.yaml"
    prov_path = output_dir / f"lesson-{lesson_n}.provenance.yaml"

    prov_validator = get_provenance_validator()
    prov_validator.validate(provenance_doc)

    content_bytes = lock.yaml_bytes(expanded_doc)
    lock.write(exp_path, content_bytes)

    prov_bytes = lock.yaml_bytes(provenance_doc)
    lock.write(prov_path, prov_bytes)

    return exp_path, prov_path


def rendered_units_for_tabs(
    stressed_doc: dict[str, Any],
    *,
    slovnyk_entries: list[tuple[str, dict[str, Any]]],
    audio_vocabulary: list[tuple[str, dict[str, Any]]],
    resursy_entries: list[tuple[str, str, dict[str, Any]]],
) -> dict[int, str]:
    """Per-unit rendered pieces for the Slovnyk and Resursy tabs.

    Those tabs are built from records, not from units; the unit's location is the entry the
    tab builder produced for the same record id (block `core_<id>` / `inc_<id>` -> the vocab
    entry's lemma, block `audio_<id>` -> the teaching label, block `res_<id>` -> the
    resource title). A unit without an entry stays
    unmapped and fails closed in finalize_provenance_from_stressed_units.
    """
    vocab_by_id = {wid: entry for wid, entry in slovnyk_entries}
    audio_by_id = dict(audio_vocabulary)
    resources_by_id = {rid: entry for rid, _section, entry in resursy_entries}
    pieces: dict[int, str] = {}
    for idx, unit in enumerate(stressed_doc.get("units", [])):
        tab = unit.get("tab")
        block = str(unit.get("block", ""))
        if tab == "slovnyk":
            for prefix in ("core_", "inc_"):
                if block.startswith(prefix) and block[len(prefix) :] in vocab_by_id:
                    pieces[idx] = str(vocab_by_id[block[len(prefix) :]].get("lemma", ""))
            if block.startswith("audio_") and block[6:] in audio_by_id:
                pieces[idx] = str(audio_by_id[block[6:]]["title"])
        elif tab == "resursy" and block.startswith("res_") and block[4:] in resources_by_id:
            pieces[idx] = str(resources_by_id[block[4:]].get("title", ""))
    return pieces


def finalize_provenance_from_stressed_units(
    provenance_doc: dict[str, Any],
    stressed_doc: dict[str, Any],
    rendered_by_unit: dict[int, str],
    *,
    words_store: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Rebuild the provenance spans from the renderer's per-unit pieces.

    `rendered_by_unit` maps an expanded-unit index to the text the renderer emitted for it
    (the renderer's own unit->output mapping). Every unit must be present; each piece must
    carry the stressed unit's letters (exactly for urok/vpravy, accent-stripped for the
    record prints: Slovnyk lemma, Resursy title, error-correction correction; see the module
    docstring). Span text, `span`, `start` and `end` are then recomputed so that each unit's
    spans partition its rendered text.
    """
    updated = copy.deepcopy(provenance_doc)
    spans = updated.get("spans", [])
    stressed_units = stressed_doc.get("units", [])
    if len(spans) != len(stressed_units):
        raise AssemblerError(
            PROVENANCE_UNIT_COUNT_MISMATCH,
            f"provenance span count ({len(spans)}) does not match stressed unit count ({len(stressed_units)})",
            layer="engine",
        )
    replace_gloss = gloss_replacer(
        words_store or {},
        include_english=body_english_support_allowed(stressed_doc.get("lesson", {}).get("level", "a1")),
        formula_prints=stressed_formula_prints(stressed_doc),
    )

    unit_offsets: dict[tuple[Any, ...], int] = {}
    unit_span_counts: dict[tuple[Any, ...], int] = {}
    for idx, (span, unit) in enumerate(zip(spans, stressed_units, strict=True)):
        loc_key = (unit.get("tab"), unit.get("step"), unit.get("activity"), unit.get("item"), unit.get("block"))
        span_loc = (span.get("tab"), span.get("step"), span.get("activity"), span.get("item"), span.get("block"))
        if span_loc != loc_key or span.get("role") != unit.get("role"):
            raise AssemblerError(
                PROVENANCE_UNIT_COUNT_MISMATCH,
                f"provenance span {idx} {span_loc} does not describe stressed unit {idx} {loc_key}",
                layer="engine",
            )
        piece = rendered_by_unit.get(idx)
        if piece is None:
            raise AssemblerError(
                SPAN_LOCATION_UNRENDERED,
                f"the renderer emitted nothing for unit {idx} at {loc_key} ({unit.get('text')!r})",
                layer="engine",
            )
        expected = render_unit_piece(str(unit.get("text", "")), replace_gloss)
        if unit.get("tab") in ("slovnyk", "resursy") or span.get("record_side") == "correct":
            # Record prints (Slovnyk lemma, Resursy title, error-correction correction): the page
            # carries the record's own stress (or none), see docstring.
            agrees = strip_accents(piece) == strip_accents(expected)
        else:
            agrees = piece == expected
        if not agrees:
            raise AssemblerError(
                SPAN_TEXT_NOT_IN_RENDERED_OUTPUT,
                f"unit {idx} at {loc_key} renders as {piece!r}, stressed unit text is {expected!r}",
                layer="engine",
            )
        span_idx = unit_span_counts.get(loc_key, 0)
        start_off = unit_offsets.get(loc_key, 0)
        end_off = start_off + len(piece)
        unit_span_counts[loc_key] = span_idx + 1
        unit_offsets[loc_key] = end_off
        span["span"] = span_idx
        span["start"] = start_off
        span["end"] = end_off
        span["text"] = piece

    validator = get_provenance_validator()
    validator.validate(updated)
    return updated


def check_5_assembly(
    draft: dict[str, Any],
    plan: dict[str, Any],
    pack: dict[str, Any],
    words_store: dict[str, Any],
    level: str,
    slug: str,
    lesson_n: int,
    *,
    output_dir: Path | None = None,
    repo_root: Path | None = None,
    adapt_provenance: dict[str, Any] | None = None,
    ear_only_words: frozenset[str] = frozenset(),
    adapt_letters: Set[str] | None = None,
    adapt_word_ids: Set[str] = frozenset(),
    known_letters: Set[str] | None = None,
    allowlist: Allowlist | None = None,
    trial: A1TrialLesson | None = None,
) -> CheckResult:
    """Check 5: Assemble draft to expanded document, validate schema and accent ban.

    Every draft, a reused one that skipped preflight included, first rechecks its owned-excerpt
    prints against the lesson budget and the combined-tree course caps (#10106).
    """
    if INPUT_HASH in draft.get("inputs", {}) and adapt_provenance is None:
        return CheckResult(check=5, passed=False, reason="adapt_selection_required: use build --adapt", layer="driver")
    if trial is not None:
        missing_audio = dialogue_lines_without_audio(draft)
        if missing_audio:
            line_idx, _speaker, text = missing_audio[0]
            return CheckResult(
                check=5,
                passed=False,
                reason=f"{CODE_DIALOGUE_LINE_UNRECORDED}: dialogue line {line_idx} ({text!r}) has no matching recording",
                layer="writer",
                code=CODE_DIALOGUE_LINE_UNRECORDED,
                token=text,
            )
    excerpt_failure = _excerpt_course_failure(plan, pack, level, slug, lesson_n, repo_root)
    if excerpt_failure is not None:
        return CheckResult(
            check=5, passed=False, reason=excerpt_failure["reason"], layer="pack", step=excerpt_failure["step"] or None
        )
    try:
        expanded_doc, provenance_doc = assemble_expanded_document(
            draft, plan, pack, words_store, level, slug, lesson_n,
            repo_root=repo_root, ear_only_words=ear_only_words,
            adapt_letters=adapt_letters, adapt_word_ids=adapt_word_ids,
            known_letters=known_letters, allowlist=allowlist, trial=trial,
        )
    except AssemblerError as exc:
        return CheckResult(
            check=5,
            passed=False,
            reason=f"{exc.code}: {exc.message}",
            layer=exc.layer,
            code=exc.code,
            activity=getattr(exc.__cause__, "activity", None),
        )
    except Exception as exc:
        return CheckResult(check=5, passed=False, reason=f"assembly raised: {exc}", layer="writer")

    if adapt_provenance is not None:
        provenance_doc["adapt"] = adapt_provenance

    validator = get_expanded_validator()
    errors = sorted(validator.iter_errors(expanded_doc), key=lambda e: e.path)
    if errors:
        err = errors[0]
        return CheckResult(
            check=5,
            passed=False,
            reason=f"expanded document schema validation failed at {list(err.path)}: {err.message}",
            layer="writer",
        )

    prov_validator = get_provenance_validator()
    prov_errors = sorted(prov_validator.iter_errors(provenance_doc), key=lambda e: e.path)
    if prov_errors:
        err = prov_errors[0]
        return CheckResult(
            check=5,
            passed=False,
            reason=f"provenance document schema validation failed at {list(err.path)}: {err.message}",
            layer="writer",
        )

    for idx, u in enumerate(expanded_doc.get("units", [])):
        txt = u.get("text", "")
        # Check 9 attributes IDs after the final renderer has exposed them to learners.
        finding = next(
            (item for item in scan_text(txt, DOCS_DIR / level / slug / f"{lesson_n}.mdx")
             if item.kind not in _AUDIT_ID_KINDS),
            None,
        )
        if finding is not None:
            return CheckResult(
                check=5, passed=False, layer="writer",
                step=u.get("step"), activity=u.get("activity"), token=finding.value,
                reason=f"internal_learner_term: {finding.kind}: {finding.value}",
            )
        if "\u0300" in txt or "\u0301" in txt:
            return CheckResult(
                check=5,
                passed=False,
                step=u.get("step"),
                activity=u.get("activity"),
                token=txt,
                reason=f"combining accent in unit {idx}: {txt!r}",
                layer="writer",
            )

    try:
        ExpandedDocument.from_data(expanded_doc)
    except ResolverError as err:
        return CheckResult(check=5, passed=False, reason=f"ExpandedDocument rejected: {err.message}", layer="writer")

    if output_dir is not None:
        write_expanded_document(expanded_doc, provenance_doc, output_dir, lesson_n)

    return CheckResult(
        check=5,
        passed=True,
        artifacts={"expanded_doc": expanded_doc, "provenance": provenance_doc},
    )


def apply_stress(expanded_doc: dict[str, Any], stream: Any) -> dict[str, Any]:
    """Apply stress from stream tokens to expanded document units by unit index."""
    tokens = getattr(stream, "tokens", None) or (stream.get("tokens") if isinstance(stream, dict) else [])

    replacements_by_unit: dict[int, list[tuple[int, int, str]]] = {}
    for tok in tokens:
        if not isinstance(tok, dict):
            continue
        selected = tok.get("selected")
        if not isinstance(selected, dict):
            continue
        stressed = selected.get("stressed")
        if not stressed or stressed == "pending":
            continue
        unit_idx = tok.get("unit_index")
        offset = tok.get("offset")
        tok_str = str(tok.get("token", ""))
        if isinstance(unit_idx, int) and isinstance(offset, int) and tok_str:
            replacements_by_unit.setdefault(unit_idx, []).append((offset, len(tok_str), str(stressed)))

    units = copy.deepcopy(expanded_doc.get("units", []))
    for unit_idx, unit in enumerate(units):
        reps = replacements_by_unit.get(unit_idx)
        if not reps:
            continue
        reps.sort(key=lambda item: item[0], reverse=True)
        txt = unit["text"]
        for start, length, stressed_val in reps:
            if start + length <= len(txt):
                original = txt[start : start + length]
                plain = strip_accents(stressed_val)
                if len(plain) != len(original) or lookup_form(plain).casefold() != lookup_form(original).casefold():
                    raise AssemblerError("stress_surface_mismatch", "stress must preserve the token's characters", "engine")
                # Records supply accents; the writer supplies the characters and case.
                characters = iter(original)
                replacement = "".join(
                    ch if ch in ("\u0300", "\u0301") else next(characters) for ch in stressed_val
                )
                txt = txt[:start] + replacement + txt[start + length :]
        unit["text"] = txt

    return {
        "stressed_schema": 1,
        "lesson": expanded_doc.get("lesson"),
        "units": units,
    }


def apply_choice_stress(
    stressed_doc: dict[str, Any],
    choices: dict[tuple[str, int], ResolvedChoice],
    activities: Iterable[Any] = (),
    words_store: Mapping[str, Any] | None = None,
) -> None:
    """Mark the option units in place from their bound records before rendering.

    The options are the resolved choices, and in `activities` the record-bound MatchUp sides and
    the fill-in form-choice options (each a learner form of its word record in `words_store`).
    A form-choice `answer` unit prints exactly as its key option: the FillIn component compares
    the chosen option to the answer byte for byte.

    Every unit that prints a record form also gets the display apostrophe: paradigm cells, the
    options above and any `option_records` choice (with its `answer`, so the page keys stay equal),
    record-bound MatchUp sides and GroupSort entries, and the form a choice appends to its prompt
    (not the writer's own prompt text). This runs after word resolution, so lookups keep the stored
    spelling.
    """
    option_prints: dict[tuple[Any, Any, str], str] = {
        (activity, item, f"opt_{index}"): option.stressed_text
        for (activity, item), choice in choices.items()
        for index, option in enumerate(choice.options)
        if option.stressed_text
    }
    answer_prints: dict[tuple[Any, Any, str], str] = {}
    record_items: set[tuple[Any, Any]] = set(choices)  # their option and answer units print record forms
    record_blocks: set[tuple[Any, str]] = set()  # activity-level units that print a record form
    words_by_id = {
        word["id"]: word for word in (words_store or {}).get("words", []) if isinstance(word, dict) and "id" in word
    }
    for act in activities:
        if not isinstance(act, dict):
            continue
        for pair_idx, pair in enumerate(act["pairs"] if isinstance(act.get("pairs"), list) else []):
            for side, block, record in record_bound_pair_sides(pair, pair_idx):
                record_blocks.add((act.get("id"), block))
                if record in words_by_id and (stressed := learner_form_stress(words_by_id[record], pair[side])):
                    option_prints[(act.get("id"), None, block)] = stressed
        for group_idx, group in enumerate(act["groups"] if isinstance(act.get("groups"), list) else []):
            for entry_idx, entry in enumerate(group.get("items") or [] if isinstance(group, dict) else []):
                if isinstance(entry, dict) and entry.get("record") in words_by_id:
                    record_blocks.add((act.get("id"), f"group_{group_idx}_{entry_idx}"))
        for item_idx, item in enumerate(act["items"] if isinstance(act.get("items"), list) else []):
            if isinstance(item, dict) and any(ref in words_by_id for ref in item.get("option_records") or []):
                record_items.add((act.get("id"), item_idx))
            word = words_by_id.get(item["record"]) if isinstance(item, dict) and isinstance(item.get("record"), str) else None
            options = form_choice_options(item)
            if word is None or not options:
                continue
            record_items.add((act.get("id"), item_idx))
            for block, text in options:
                if stressed := learner_form_stress(word, text):
                    option_prints[(act.get("id"), item_idx, block)] = stressed
            if isinstance(answer := item.get("answer"), str):
                answer_prints[(act.get("id"), item_idx, "answer")] = learner_form_stress(word, answer) or answer
    for unit in stressed_doc["units"]:
        if unit.get("activity") is None:
            if str(unit.get("block", "")).startswith("paradigm_"):
                unit["text"] = display_apostrophe(unit["text"])
            continue
        location = (unit.get("activity"), unit.get("item"), unit.get("block"))
        if unit.get("role") == "item_option" and (option_text := option_prints.get(location)):
            if strip_accents(option_text) != unit["text"]:
                raise AssemblerError("stress_surface_mismatch", "stress must preserve the option's characters", "engine")
            unit["text"] = option_text
        elif unit.get("role") == "item_answer" and (answer_text := answer_prints.get(location)) is not None:
            # The resolver may have stressed the answer on its own; the key option's print wins.
            if strip_accents(answer_text) != strip_accents(unit["text"]):
                raise AssemblerError("stress_surface_mismatch", "stress must preserve the answer's characters", "engine")
            unit["text"] = answer_text
        activity, item, block = location
        if item is None:
            prints_record = (activity, block) in record_blocks
        else:
            prints_record = (activity, item) in record_items and (str(block).startswith("opt_") or block == "answer")
        if prints_record:
            unit["text"] = display_apostrophe(unit["text"])
    for (activity, item), choice in choices.items():
        if not choice.prompt_form:
            continue
        prompt = [
            unit for unit in stressed_doc["units"]
            if (unit.get("activity"), unit.get("item"), unit.get("block")) == (activity, item, "prompt")
        ]
        if prompt:
            # The appended record form is the last word of the prompt; it holds no space.
            written, space, form = prompt[-1]["text"].rpartition(" ")
            prompt[-1]["text"] = written + space + display_apostrophe(form)


def write_stressed_document(stressed_doc: dict[str, Any], output_dir: Path, lesson_n: int) -> Path:
    """Write stressed document with lock sidecar."""
    output_dir.mkdir(parents=True, exist_ok=True)
    stressed_path = output_dir / f"lesson-{lesson_n}.stressed.yaml"
    content_bytes = lock.yaml_bytes(stressed_doc)
    lock.write(stressed_path, content_bytes)
    return stressed_path


def vocabulary_pos(w_rec: dict[str, Any]) -> str:
    """The Slovnyk part-of-speech label for one word record.

    VESUM files pronouns under a noun or adjective head with a ``pron`` tag
    (``noun:anim:s:v_naz:pron:pers:1``), and the word store keeps that head as
    ``pos``. Ukrainian grammar counts займенник as its own part of speech, so a
    noun- or adjective-headed record whose every form carries ``pron`` is
    labelled a pronoun (the same rule as ``scripts/curriculum/evidence/tags.py``).
    ``pron`` on an adverb (``adv:pron:int:rel``, як) or numeral (скільки) marks
    a pronominal adverb or numeral, which keeps its own part of speech.
    """
    pos = str(w_rec.get("pos", ""))
    tags = [str(f.get("tags") or "") for f in w_rec.get("forms") or [] if isinstance(f, dict)]
    if pos in {"noun", "adj"} and tags and all("pron" in tag.split(":") for tag in tags):
        return "pronoun"
    return pos


def build_slovnyk_entries(
    lesson_plan: dict[str, Any],
    words_store: dict[str, Any],
    stream: Any = None,
    *,
    ear_only_words: frozenset[str] = frozenset(),
    formula_prints: Mapping[str, str] | None = None,
) -> list[tuple[str, dict[str, Any]]]:
    """Build Slovnyk vocabulary entries (core then incidental) as (word record id, item)."""
    vocab_inv = lesson_plan.get("inventory", {}).get("vocabulary", {})
    core_items = vocab_inv.get("core", [])
    incidental_items = vocab_inv.get("incidental", [])

    words_by_id: dict[str, dict[str, Any]] = {}
    for w in words_store.get("words", []):
        if isinstance(w, dict) and "id" in w:
            words_by_id[w["id"]] = w

    selected_senses: dict[str, str] = {}
    tokens = getattr(stream, "tokens", None) or (stream.get("tokens") if isinstance(stream, dict) else [])
    for tok in tokens:
        if isinstance(tok, dict):
            sel = tok.get("selected")
            if isinstance(sel, dict):
                rec = sel.get("record")
                if rec and rec in words_by_id:
                    w_rec = words_by_id[rec]
                    gloss = w_rec.get("gloss_en") or ""
                    if gloss:
                        selected_senses[rec] = str(gloss)

    entries: list[tuple[str, dict[str, Any]]] = []

    seen = set(ear_only_words)

    def process_item(wid: str, forms_list: list[str]) -> None:
        if wid in seen:
            return
        seen.add(wid)
        if wid not in words_by_id:
            return
        w_rec = words_by_id[wid]
        lemma = str(printed(w_rec) or "")

        gloss = selected_senses.get(wid) or str(w_rec.get("gloss_en") or "")
        try:
            atlas_href = (
                None
                if w_rec.get("kind") == "formula"
                else atlas_href_for(lemma, translation=gloss, pos=str(w_rec.get("pos", "")))
            )
        except Exception:
            atlas_href = None

        # Taught forms are the stressed forms of the plan's form tags
        taught_forms: list[str] = []
        for ftag in forms_list:
            f_entry = form_for_tag(w_rec, ftag)
            if f_entry:
                if f_entry.get("stress_source") == "pending" or not f_entry.get("stressed"):
                    taught_forms.append(str(f_entry.get("form", "")))
                else:
                    taught_forms.append(str(f_entry["stressed"]))

        item_entry: dict[str, Any] = {
            "lemma": stressed_headword(w_rec, formula_prints),
            "translation": gloss,
            "pos": vocabulary_pos(w_rec),
            "atlas_href": atlas_href,
        }
        if taught_forms:
            item_entry["forms"] = taught_forms
        entries.append((wid, item_entry))

    seen_vocab: set[str] = set()
    for c in core_items:
        if isinstance(c, dict):
            wid = c.get("evidence")
            if wid and wid not in seen_vocab:
                seen_vocab.add(wid)
                process_item(wid, c.get("forms", []))

    for inc in incidental_items:
        wid = inc.get("evidence") if isinstance(inc, dict) else inc
        if isinstance(wid, str):
            process_item(wid, [])

    return entries


def build_slovnyk_tab(
    lesson_plan: dict[str, Any],
    words_store: dict[str, Any],
    stream: Any = None,
) -> list[dict[str, Any]]:
    """Build Slovnyk vocabulary items (core and incidental) for this lesson."""
    return [item for _wid, item in build_slovnyk_entries(lesson_plan, words_store, stream)]


def _latin_resource_label(title: str) -> str:
    # School textbook citations append grade, part and printed pages after the work title.
    # Keep that metadata readable in English and leave punctuation and numbers in place.
    name, separator, details = title.rpartition("», ")
    if separator:
        details = re.sub(r"^(\d+(?:–\d+)?) клас(?=,)", r"grade \1", details)
        details = details.replace(", ч. ", ", part ").replace(", с. ", ", p. ")
        title = name + separator + details
    def latin_word(match: re.Match[str]) -> str:
        word = strip_accents(match[0])
        latin = transliterate_uk_to_en(word.replace("'", "").replace("’", "").replace("ʼ", ""))
        if word.isupper():
            return latin.upper()
        if word[0].isupper():
            return latin.capitalize()
        return latin

    # Split the Cyrillic run at digits so e.g. a grade suffix keeps its number and
    # its letters are transliterated instead of leaving a mixed-script label.
    return re.sub(r"[а-щьюяєіїґ][а-щьюяєіїґ'’ʼ\u0300\u0301]*", latin_word, title, flags=re.IGNORECASE)


def build_resursy_entries(
    lesson_plan: dict[str, Any],
    pack: dict[str, Any],
    *,
    warnings: list[dict[str, str]] | None = None,
    repo_root: Path | None = None,
    adapt_letters: Set[str] | None = None,
    adapt_word_ids: Set[str] = frozenset(),
    words_store: dict[str, Any] | None = None,
    scored_urls: Set[str] | None = None,
    held_out_urls: Set[str] = frozenset(),
    trial: bool = False,
) -> list[tuple[str, str, dict[str, Any]]]:
    """Build Resursy entries from cited pack records only, as (record id, section, entry).

    Trial Resources omit answer media and use English recording labels. Other builds
    keep their numbered scored recordings and the adapt labels set by lesson scope.
    """
    entries: list[tuple[str, str, dict[str, Any]]] = []

    texts_by_id: dict[str, dict[str, Any]] = {}
    for t in pack.get("texts", []):
        if isinstance(t, dict) and "id" in t:
            texts_by_id[t["id"]] = t

    videos_by_id: dict[str, dict[str, Any]] = {}
    for v in pack.get("videos", []):
        if isinstance(v, dict) and "id" in v:
            videos_by_id[v["id"]] = v

    cited_text_ids: list[str] = []
    cited_video_ids: list[str] = []
    cited_standard_ids: list[str] = []
    for st in lesson_plan.get("steps", []):
        if isinstance(st, dict):
            for ev in [*st.get("evidence", []), *st.get("explains", []), *([st["ref"]] if st.get("ref") else [])]:
                if isinstance(ev, str):
                    if ev.startswith("T-") and ev not in cited_text_ids:
                        cited_text_ids.append(ev)
                    elif ev.startswith("V-") and ev not in cited_video_ids:
                        cited_video_ids.append(ev)
                    elif ev.startswith("S-") and ev not in cited_standard_ids:
                        cited_standard_ids.append(ev)
    # Standard records carry line locators and a file digest, but no citable
    # bibliographic metadata (evidence-pack-v1). Apply contract §1a's explicit
    # omission warning rather than silently dropping the citation or inventing it.
    standard_ids = {record["id"] for record in pack.get("standard", [])}
    for cid in cited_standard_ids:
        if cid not in standard_ids:
            raise AssemblerError("standard_not_found", f"cited standard record {cid} not found in pack")
        if warnings is not None:
            warnings.append({"code": "resource_citation_omitted", "record": cid, "reason": "citable_metadata_missing"})
    for v_entry in lesson_plan.get("videos", []):
        if isinstance(v_entry, dict):
            ev = v_entry.get("evidence")
            if isinstance(ev, str) and ev not in cited_video_ids:
                cited_video_ids.append(ev)

    if scored_urls is None:
        scored_urls = scored_listening_urls(lesson_plan, pack)
    if trial:
        blocked_urls = {urldefrag(url).url for url in scored_urls | held_out_urls}
        # A media fragment starts playback within a file. The resource link still
        # gives access to the whole file, including from a checked redirect alias.
        bindings = {rid: _resource_binding_urls(record) for rid, record in videos_by_id.items()}
        blocked_urls |= {url for urls in bindings.values() if urls & blocked_urls for url in urls}
        words_by_id = {w["id"]: w for w in (words_store or {}).get("words", [])}

    for cid in cited_text_ids:
        t_rec = texts_by_id.get(cid)
        if t_rec is None:
            raise AssemblerError(TEXT_NOT_FOUND, f"cited text record {cid} not found in pack")
        citation = learner_text_permission("pack.texts.*.url", t_rec, repo_root=repo_root)
        if citation is None:
            if warnings is not None:
                warnings.append(
                    {"code": "resource_citation_omitted", "record": cid, "reason": "citable_metadata_missing"}
                )
            continue
        resource: dict[str, Any] = {**citation, "author": "", "pages": ""}
        if trial and urldefrag(resource.get("url") or "").url in blocked_urls:
            continue
        if adapt_letters is not None and untaught_print(resource["title"], adapt_letters):
            resource["title"] = _latin_resource_label(resource["title"])
        entries.append((cid, "books", resource))

    for number, vid_id in enumerate(cited_video_ids, 1):
        vid = videos_by_id.get(vid_id)
        if vid is None:
            raise AssemblerError(VIDEO_NOT_FOUND, f"cited video record {vid_id} not found in pack")
        if trial and bindings[vid_id] & blocked_urls:
            continue
        if vid.get("url") in held_out_urls:
            entries.append((vid_id, "youtube", {"title": f"№ {number}"}))
            continue
        title = f"№ {number}" if vid.get("url") in scored_urls else ""
        if trial and is_adapt_audio(vid):
            title = _trial_audio_label(vid, words_by_id)
            credit = _audio_credit(vid, warnings if warnings is not None else [])
            if not title:
                if warnings is not None:
                    warnings.append({"code": "resource_citation_omitted", "record": vid_id, "reason": "audio_label_missing"})
                continue
            if credit is not None:
                url = _adapt_audio_url(vid)
                entries.append((vid_id, "audio", {"role": "audio", "title": title, "url": url, "credit": credit}))
        elif adapt_letters is not None and is_adapt_audio(vid):
            url = _adapt_audio_url(vid)
            credit = publication.audio_attribution(vid)
            title = title or _adapt_audio_label(vid, words_store, adapt_letters, adapt_word_ids)
            entries.append((vid_id, "audio", {"role": "audio", "title": title, "url": url, "credit": credit}))
        elif vid:
            chan = str(vid.get("channel") or "")
            entries.append(
                (
                    vid_id,
                    "youtube",
                    {
                        "title": title or str(vid.get("title") or chan),
                        "url": str(vid.get("url") or ""),
                        "channel": chan,
                        "description": chan if vid.get("title") else "",
                    },
                )
            )

    return entries


def _resource_binding_urls(record: dict[str, Any]) -> set[str]:
    checked = record.get("checked") or {}
    return {urldefrag(url).url for url in (record.get("url"), checked.get("final_url")) if url}


def _trial_audio_label(record: dict[str, Any], words_by_id: dict[str, dict[str, Any]]) -> str:
    """Use the checked title's English wording or the verified audio model."""
    title = str(record.get("title") or "").strip()
    if not untaught_print(title, set()) and title != record.get("channel") and re.search(r"[A-Za-z]", title):
        return title

    models = record.get("models") or {}
    word_ids = models.get("words") or []
    gloss = (words_by_id.get(word_ids[0], {}).get("gloss_en") or "").strip() if len(word_ids) == 1 else ""
    letters = models.get("letters") or []
    if letters:
        label = f"{'Letter' if len(letters) == 1 else 'Letters'} {', '.join(letters)}"
        return f"{label} in the Ukrainian word for {gloss}" if gloss else label
    # Bilingual titles give the English phrase after the Ukrainian recording title.
    if english := re.search(r" \(([^()]+)\)$", title):
        label = english[1]
        if not untaught_print(label, set()) and re.search(r"[A-Za-z]", label):
            return label
    return gloss[:1].upper() + gloss[1:]


def build_resursy_tab(
    lesson_plan: dict[str, Any],
    pack: dict[str, Any],
    *,
    repo_root: Path | None = None,
) -> dict[str, list[dict[str, Any]]]:
    """Build Resursy external resources dictionary from cited pack records only."""
    result: dict[str, list[dict[str, Any]]] = {}
    for _rid, section, entry in build_resursy_entries(lesson_plan, pack, repo_root=repo_root):
        result.setdefault(section, []).append(entry)
    return result


def _adapt_audio_label(
    record: dict[str, Any], words_store: dict[str, Any] | None, letters: Set[str], word_ids: Set[str]
) -> str:
    """Use a printable clip title or derive a label from what the clip models.

    A letter prints as its capital and small shapes once it is taught. A word prints with its gloss
    once the word is in scope and every letter in it is taught. Otherwise, only the gloss prints.
    """
    title = str(record.get("title") or "").strip()
    if title and title != record.get("channel") and not untaught_print(title, letters):
        return title

    models = record.get("models") or {}
    words_by_id = {w["id"]: w for w in (words_store or {}).get("words", []) if isinstance(w, dict) and "id" in w}
    parts: list[str] = []
    for letter in models.get("letters") or []:
        shapes = f"{letter[:1].upper()}{letter[1:].lower()} {letter.lower()}"
        if not untaught_print(shapes, letters):
            parts.append(shapes)
    for word_id in models.get("words") or []:
        word = words_by_id.get(word_id)
        if word is None:
            raise ValueError(
                f"adapt_audio_label_invalid: {record['id']}: modelled word {word_id} is not in the words store"
            )
        gloss = str(word.get("gloss_en") or "").strip()
        headword = display_apostrophe(stressed_headword(word))
        if word_id in word_ids and headword and not untaught_print(headword, letters):
            parts.append(f"{headword} ({gloss})" if gloss else headword)
        elif gloss:
            parts.append(gloss)
        else:
            raise ValueError(f"adapt_audio_label_invalid: {record['id']}: {word_id} has no printable form or gloss")
    label = ", ".join(parts)
    if label[:1].isascii():
        # A label that opens with an English gloss reads as a heading in the vocabulary tab.
        label = label[:1].upper() + label[1:]
    if not label or untaught_print(label, letters):
        raise ValueError(f"adapt_audio_label_invalid: {record['id']}: the clip models no printable letter or word")
    return label


def _adapt_audio_url(record: dict[str, Any]) -> str:
    url = str(record.get("url") or "")
    if not is_local_audio_url(url):
        parsed = urlsplit(url)
        if (
            parsed.scheme != "https"
            or not parsed.hostname
            or "%" in parsed.netloc
            or parsed.username is not None
            or parsed.port == 0
            or re.search(r"[\s\\\x00-\x1f\x7f]", url)
        ):
            raise ValueError(f"adapt_audio_source_invalid: {record['id']}")
    return url


def _audio_bounds(record: dict[str, Any], url: str) -> dict[str, float]:
    """Resolve explicit pack intervals and time fragments without inventing an endpoint."""
    segment = (record.get("models") or {}).get("segment")
    fragment = urlsplit(url).fragment
    ranges = []
    number = r"[0-9]+(?:\.[0-9]+)?"
    for interval, separator in ((segment, "–"), (fragment[2:] if fragment.startswith("t=") else None, ",")):
        if interval is None:
            continue
        if not isinstance(interval, str) or not re.fullmatch(rf"{number}{separator}{number}", interval):
            raise ValueError(f"audio_range_invalid: {record['id']}")
        start, end = map(float, interval.split(separator))
        if not (math.isfinite(start) and math.isfinite(end) and start < end):
            raise ValueError(f"audio_range_invalid: {record['id']}")
        ranges.append((start, end))
    if not ranges:
        return {}
    if len(ranges) == 2 and ranges[0] != ranges[1]:
        raise ValueError(f"audio_range_mismatch: {record['id']}")
    start, end = ranges[0]
    return {"audioStart": start, "audioEnd": end}


def dialogue_lines_without_audio(draft: Mapping[str, Any]) -> list[tuple[int, str, str]]:
    """Return ``(line_number, speaker, text)`` (1-based) for every printed dialogue line without ``audio_ref``.

    A dialogue is printed only when a step in ``draft["steps"]`` places a ``{"kind": "dialogue"}`` block.
    Returns an empty list when the draft prints no dialogue or when every printed line carries ``audio_ref``.
    """
    has_dialogue_block = any(
        isinstance(block, Mapping) and block.get("kind") == "dialogue"
        for step in (draft.get("steps") or [])
        if isinstance(step, Mapping)
        for block in (step.get("blocks") or [])
    )
    if not has_dialogue_block:
        return []
    dialogue = draft.get("dialogue")
    if not isinstance(dialogue, Mapping):
        return []
    missing: list[tuple[int, str, str]] = []
    for line_num, line in enumerate(dialogue.get("lines") or [], 1):
        if not isinstance(line, Mapping):
            continue
        text = str(line.get("text") or "")
        if not text.strip():
            continue
        audio_ref = line.get("audio_ref")
        if not isinstance(audio_ref, str) or not audio_ref.strip():
            missing.append((line_num, str(line.get("speaker") or ""), text))
    return missing


def _resolve_dialogue_line_audio(
    line: Mapping[str, Any],
    line_num: int,
    videos_by_id: Mapping[str, dict[str, Any]],
    *,
    repo_root: Path | None = None,
) -> dict[str, str | float] | None:
    """Validate a dialogue line's optional ``audio_ref`` against the pack, local asset, and credit."""
    if "audio_ref" not in line or line["audio_ref"] is None:
        return None
    audio_ref = line["audio_ref"]
    if not isinstance(audio_ref, str) or not _VIDEO_REF_RE.fullmatch(audio_ref):
        raise AssemblerError(
            DIALOGUE_AUDIO_INVALID,
            f"dialogue line {line_num}: audio_ref {audio_ref!r} must name a pack record (V-...)",
            layer="writer",
        )
    vid_rec = videos_by_id.get(audio_ref)
    if vid_rec is None:
        raise AssemblerError(
            VIDEO_NOT_FOUND,
            f"dialogue line {line_num}: audio record {audio_ref} not found in pack",
            layer="pack",
        )
    if not is_adapt_audio(vid_rec):
        raise AssemblerError(
            DIALOGUE_AUDIO_UNPLAYABLE,
            f"dialogue line {line_num}: audio record {audio_ref} is not a playable audio recording",
            layer="pack",
        )
    try:
        url = _adapt_audio_url(vid_rec)
        bounds = _audio_bounds(vid_rec, url)
    except ValueError as exc:
        raise AssemblerError(
            DIALOGUE_AUDIO_UNPLAYABLE,
            f"dialogue line {line_num}: {exc}",
            layer="pack",
        ) from exc
    if is_local_audio_url(url) and repo_root is not None:
        try:
            audio_file = checked_path(repo_root, "site/public" + url, "site/public")
        except (OSError, RuntimeError, ValueError) as exc:
            raise AssemblerError(
                DIALOGUE_AUDIO_UNPLAYABLE,
                f"dialogue line {line_num}: audio record {audio_ref} has an invalid local path",
                layer="pack",
            ) from exc
        if not audio_file.is_file() or audio_file.stat().st_size == 0:
            raise AssemblerError(
                DIALOGUE_AUDIO_FILE_MISSING,
                f"dialogue line {line_num}: audio record {audio_ref} has no playable file at {url}",
                layer="pack",
            )
    try:
        credit = publication.audio_attribution(vid_rec)
    except ValueError as exc:
        code = str(exc).split(":", 1)[0]
        raise AssemblerError(
            code,
            f"dialogue line {line_num}: {exc}",
            layer="pack",
        ) from exc
    return {"audioUrl": url, **bounds, "audioEpisode": credit["text"], "audioSourceUrl": credit["url"]}


def ear_vocabulary_entries(
    draft: dict[str, Any],
    pack: dict[str, Any],
    resources: list[tuple[str, str, dict[str, Any]]],
    ear_only_words: frozenset[str],
    *,
    adapt_letters: Set[str] | None,
    adapt_word_ids: Set[str],
    words_store: dict[str, Any],
) -> list[tuple[str, dict[str, Any]]]:
    """Give taught clips their teaching labels independently of their Resources titles."""
    if not ear_only_words or adapt_letters is None:
        return []
    audio = {rid: entry for rid, section, entry in resources if section == "audio"}
    videos = {record["id"]: record for record in pack.get("videos", []) if record["id"] in audio}
    clips: dict[str, dict[str, Any]] = {}
    for step in draft["steps"]:
        for block in step["blocks"]:
            ref = block.get("ref")
            if block["kind"] == "video" and ref in audio and ref not in clips:
                record = videos[ref]
                target = block.get("target_record")
                model_words = (record.get("models") or {}).get("words") or []
                if ear_only_words.intersection([target] if target else model_words):
                    clips[ref] = {**audio[ref], "title": _adapt_audio_label(record, words_store, adapt_letters, adapt_word_ids)}
    return list(clips.items())


@dataclass(frozen=True)
class _UnitFragment:
    """One expanded unit's contribution to a rendered line: its index and rendered piece."""

    index: int
    piece: str
    codec: str = CODEC_PLAIN


class _UrokWriter:
    """Builds the Urok markdown line by line and records every unit's byte range in it.

    Lines are joined with a newline; the renderer's own trailing blank lines are dropped at
    the end. A unit fragment is emitted exactly as mapped (encoded per its codec), so the
    resulting `LessonUnitMap` is the renderer's own unit->output mapping, not a search.
    """

    def __init__(self) -> None:
        self._lines: list[str] = []
        self._length = 0
        self._ranges: list[tuple[int, int, int, str, str]] = []

    def line(self, *fragments: str | _UnitFragment) -> None:
        position = self._length + (1 if self._lines else 0)
        parts: list[str] = []
        for fragment in fragments:
            if isinstance(fragment, _UnitFragment):
                encoded = (
                    encode_js_json_string(fragment.piece)
                    if fragment.codec == CODEC_JS_JSON_STRING
                    else mdx_safe_text(fragment.piece, preserve_heading_markup=True).replace("[", "&#91;")
                )
                # Plain units track their source entities; check 9 decodes them
                # only after verifying their exact location in the final page.
                mapped_piece = fragment.piece if fragment.codec == CODEC_JS_JSON_STRING else encoded
                self._ranges.append((fragment.index, position, position + len(encoded), mapped_piece, fragment.codec))
                parts.append(encoded)
                position += len(encoded)
            else:
                parts.append(fragment)
                position += len(fragment)
        self._lines.append("".join(parts))
        self._length = position

    def blank(self) -> None:
        self.line()

    def finish(self) -> tuple[str, LessonUnitMap]:
        while self._lines and self._lines[-1] == "":
            self._lines.pop()
        text = "\n".join(self._lines)
        unit_map = LessonUnitMap(text)
        for index, start, end, piece, codec in self._ranges:
            unit_map.track(index, start, end, piece, codec)
        return text, unit_map


def _picture_lines(record: dict, repo_root: Path | None) -> list[str]:
    """Print only the verified public fields. Metadata stays out of vocabulary resolution."""
    try:
        image_file_digest(record, repo_root=repo_root)
    except ValueError as exc:
        raise AssemblerError("image_file_invalid", str(exc), layer="pack") from exc

    def literal(value: str) -> str:
        # Keep names and descriptions literal in MDX, including braces and quotes.
        return "{" + json.dumps(value, ensure_ascii=False) + "}"

    src = literal(record["file"].removeprefix("site/public"))
    credit = literal(image_credit(record))
    if record["origin"] == "sourced":
        credit += f' · <a href={literal(record["source_url"])}>Source</a> · <a href={literal(record["license_url"])}>Licence</a>'
    return [
        "<figure>",
        f'<img src={src} alt={literal(record["alt_en"])} loading="lazy" />',
        f'<figcaption><strong>{literal(record["label_en"])}</strong><br /><small>{credit}</small></figcaption>',
        "</figure>",
    ]


def _render_urok_markdown(
    draft: dict[str, Any],
    stressed_doc: dict[str, Any],
    pack: dict[str, Any],
    words_store: dict[str, Any],
    *,
    include_english: bool | None = None,
    repo_root: Path | None = None,
    adapt: bool = False,
    require_audio_credit: bool = False,
    pair_dialogue_english: bool = False,
    closing_feedback: Set[str] = frozenset(),
) -> tuple[str, LessonUnitMap]:
    """Render Tab 1 (Urok) markdown from draft and stressed units.

    Returns the markdown and the renderer's unit->output mapping: the byte range and rendered
    piece of every expanded unit it consumed, keyed by unit index. Every block is the
    concatenation of its units' pieces in order. Dialogue lines are emitted as the page's
    DialogueBox component; their units live in the `exchanges` payload (`CODEC_JS_JSON_STRING`).
    """
    stressed_units = stressed_doc.get("units", [])
    if include_english is None:
        include_english = body_english_support_allowed(stressed_doc.get("lesson", {}).get("level", "a1"))
    replace_gloss = gloss_replacer(
        words_store, include_english=include_english, formula_prints=stressed_formula_prints(stressed_doc)
    )

    unit_indices_by_block: dict[tuple[str | None, str | None, int | str], list[int]] = {}
    for i, u in enumerate(stressed_units):
        if u.get("activity") is not None:
            continue
        key = (u.get("tab"), u.get("step"), u.get("block"))
        unit_indices_by_block.setdefault(key, []).append(i)

    texts_by_id: dict[str, dict[str, Any]] = {}
    for t in pack.get("texts", []):
        if isinstance(t, dict) and "id" in t:
            texts_by_id[t["id"]] = t

    examples_by_id: dict[str, dict[str, Any]] = {}
    for ex in pack.get("examples", []):
        if isinstance(ex, dict) and "id" in ex:
            examples_by_id[ex["id"]] = ex

    videos_by_id: dict[str, dict[str, Any]] = {}
    for v in pack.get("videos", []):
        if isinstance(v, dict) and "id" in v:
            videos_by_id[v["id"]] = v

    def unit_fragments(indices: list[int], codec: str = CODEC_PLAIN) -> list[str | _UnitFragment]:
        return [_UnitFragment(i, render_unit_piece(stressed_units[i]["text"], replace_gloss), codec) for i in indices]

    def block_fragments(
        step_id: str | None, block_key: int | str, fallback: str = "", codec: str = CODEC_PLAIN
    ) -> list[str | _UnitFragment]:
        indices = unit_indices_by_block.get(("urok", step_id, block_key))
        if indices:
            return unit_fragments(indices, codec)
        piece = render_unit_piece(fallback, replace_gloss)
        return [
            encode_js_json_string(piece)
            if codec == CODEC_JS_JSON_STRING
            else mdx_safe_text(piece, preserve_heading_markup=True).replace("[", "&#91;")
        ]

    def joined(cells: list[list[str | _UnitFragment]], separator: str) -> list[str | _UnitFragment]:
        out: list[str | _UnitFragment] = []
        for c_idx, cell in enumerate(cells):
            if c_idx:
                out.append(separator)
            out.extend(cell)
        return out

    images = {image["id"]: image for image in pack.get("images") or []}
    w = _UrokWriter()

    for step in draft.get("steps", []):
        if not isinstance(step, dict):
            continue
        step_id = step.get("id")

        lead_in = step.get("lead_in")
        if lead_in:
            w.line(*block_fragments(step_id, "lead_in", lead_in))
            w.blank()

        deferred: list[str] = []
        for block_idx, block in enumerate(step.get("blocks", [])):
            if not isinstance(block, dict):
                continue
            kind = block.get("kind")

            if kind == "prose":
                w.line(*block_fragments(step_id, block_idx, block.get("text", "")))
                w.blank()

            elif kind == "example":
                ref_id = block.get("ref", "")
                ex_rec = examples_by_id.get(ref_id)
                if ex_rec:
                    en = str(ex_rec.get("translation_en") or "") if include_english else ""
                    w.line("> ", *block_fragments(step_id, block_idx, str(ex_rec.get("text", ""))))
                    if en:
                        w.line(">")
                        w.line("> *", mdx_safe_text(en), "*")
                    w.blank()

            elif kind == "quote":
                ref_id = block.get("ref", "")
                t_rec = texts_by_id.get(ref_id)
                if t_rec:
                    attr = learner_text_permission("pack.texts.*.quote", t_rec, repo_root=repo_root)
                    w.line("> ", *block_fragments(step_id, block_idx, str(t_rec.get("quote", ""))))
                    if attr:
                        w.line(">")
                        w.line("> — *", mdx_safe_text(attr), "*")
                    w.blank()

            elif kind == "paradigm":
                indices = [
                    i
                    for i, u in enumerate(stressed_units)
                    if u.get("tab") == "urok"
                    and u.get("activity") is None
                    and u.get("step") == step_id
                    and str(u.get("block", "")).startswith(f"paradigm_{block_idx}_")
                ]
                w.line("| | |")
                w.line("| --- | --- |")
                for u_idx in indices:
                    w.line("| ", *unit_fragments([u_idx]), " |")
                w.blank()

            elif kind == "table":
                rows = block.get("rows", [])
                if rows:
                    header = [
                        block_fragments(step_id, f"table_{block_idx}_0_{c_idx}", str(c))
                        for c_idx, c in enumerate(rows[0])
                    ]
                    w.line("| ", *joined(header, " | "), " |")
                    w.line("| " + " | ".join("---" for _ in header) + " |")
                    for r_idx, row in enumerate(rows[1:], start=1):
                        cells = [
                            block_fragments(step_id, f"table_{block_idx}_{r_idx}_{c_idx}", str(c))
                            for c_idx, c in enumerate(row)
                        ]
                        w.line("| ", *joined(cells, " | "), " |")
                    w.blank()

            elif kind == "pronunciation":
                w.line(*block_fragments(step_id, block_idx, block.get("text", "")))
                w.blank()

            elif kind == "bilingual":
                uk_lines = block.get("uk", [])
                en_lines = block.get("en", [])
                w.line("| | |")
                w.line("| --- | --- |")
                for line_idx, (u_raw, e_raw) in enumerate(zip(uk_lines, en_lines, strict=False)):
                    w.line(
                        "| ",
                        *block_fragments(step_id, f"bilingual_{block_idx}_{line_idx}", str(u_raw)),
                        " | ",
                        *block_fragments(step_id, f"bilingual_en_{block_idx}_{line_idx}", str(e_raw)),
                        " |",
                    )
                w.blank()

            elif kind in ("culture", "callout"):
                w.line("> [!note]")
                w.line("> ", *block_fragments(step_id, block_idx, block.get("text", "")))
                w.blank()

            elif kind == "tip":
                w.line("> [!tip]")
                w.line("> ", *block_fragments(step_id, block_idx, block.get("text", "")))
                w.blank()

            elif kind == "summary":
                w.line("> [!summary]")
                w.line("> ", *block_fragments(step_id, block_idx, block.get("text", "")))
                w.blank()

            elif kind == "video":
                v_lead = block.get("lead_in")
                if v_lead:
                    w.line(*block_fragments(step_id, f"video_lead_{block_idx}", v_lead))
                    w.blank()
                ref_id = block.get("ref", "")
                vid_rec = videos_by_id.get(ref_id)
                if vid_rec:
                    chan = str(vid_rec.get("channel") or "")
                    url = str(vid_rec.get("url") or "")
                    if is_adapt_audio(vid_rec):
                        try:
                            url = _adapt_audio_url(vid_rec)
                            props: dict[str, str | float] = {
                                "audioUrl": url, **_audio_bounds(vid_rec, url), "sourceEpisode": chan,
                            }
                            if adapt or require_audio_credit or "audio_source" in vid_rec:
                                credit = publication.audio_attribution(vid_rec)
                                props.update(sourceEpisode=credit["text"], sourceUrl=credit["url"])
                        except ValueError as exc:
                            raise AssemblerError(str(exc).split(":", 1)[0], str(exc), layer="pack") from exc
                        attrs = " ".join(f"{key}={{{json.dumps(value)}}}" for key, value in props.items())
                        w.line(f'<ClipPlayer client:only="react" {attrs} />')
                        w.blank()
                        continue
                    # A paragraph of its own: generate_mdx replaces a YouTube link with the
                    # player, and a blockquote marker here would be left behind as an empty quote.
                    w.line("[", mdx_safe_text(chan), "](", mdx_safe_text(url), ")")
                    w.blank()

            elif kind == "dialogue":
                # The page's DialogueBox component, with each line's units inside its
                # `exchanges` payload (the same JSX `generate_mdx` builds for legacy dialogues).
                dial = draft.get("dialogue") or {}
                lines = dial.get("lines", [])
                translations = dial.get("translation_en") or []
                if pair_dialogue_english and translations and len(translations) != len(lines):
                    raise AssemblerError(
                        "translation_en_length",
                        f"dialogue.translation_en has {len(translations)} English lines for {len(lines)} dialogue turns",
                        layer="writer",
                    )
                shared = _shared_dialogue_english(dial) if pair_dialogue_english else []
                translations = (shared or translations) if include_english else []
                english_by_turn = pair_dialogue_english and not shared
                payload: list[str | _UnitFragment] = [DIALOGUE_BOX_PAYLOAD_PREFIX, "["]
                for line_idx, line in enumerate(lines):
                    if not isinstance(line, dict):
                        continue
                    resolved_audio = _resolve_dialogue_line_audio(
                        line, line_idx + 1, videos_by_id, repo_root=repo_root
                    )
                    if len(payload) > 2:
                        payload.append(",")
                    payload.append('{"speaker":"' + encode_js_json_string(str(line.get("speaker", ""))) + '","text":"')
                    payload.extend(
                        block_fragments(
                            step_id, f"dialogue_{line_idx}", line.get("text", ""), codec=CODEC_JS_JSON_STRING
                        )
                    )
                    payload.append('"')
                    if english_by_turn and translations:
                        payload.append(',"translationEn":"')
                        payload.extend(
                            block_fragments(
                                step_id, f"dialogue_translation_{line_idx}", str(translations[line_idx]),
                                codec=CODEC_JS_JSON_STRING,
                            )
                        )
                        payload.append('"')
                    for attr, value in (resolved_audio or {}).items():
                        encoded = f'"{encode_js_json_string(value)}"' if isinstance(value, str) else json.dumps(value)
                        payload.append(f',"{attr}":{encoded}')
                    payload.append("}")
                payload.extend(("]", DIALOGUE_BOX_PAYLOAD_SUFFIX))
                for header_line in dialogue_box_header_lines("Dialogue" if adapt else DIALOGUE_BOX_DEFAULT_TITLE):
                    w.line(header_line)
                w.line(*payload)
                if translations and not english_by_turn:
                    # Reuse DialogueBox's English support prop, after all Ukrainian
                    # exchanges. Each translation keeps its own unit location.
                    english_payload: list[str | _UnitFragment] = ["  en={JSON.parse('\""]
                    for line_idx, translation in enumerate(translations):
                        if line_idx:
                            english_payload.append(encode_js_json_string("\n"))
                        english_payload.extend(
                            block_fragments(
                                step_id,
                                f"dialogue_translation_{line_idx}",
                                str(translation),
                                codec=CODEC_JS_JSON_STRING,
                            )
                        )
                    english_payload.append("\"')}")
                    w.line(*english_payload)
                w.line(DIALOGUE_BOX_CLOSING_LINE)
                w.blank()

            elif kind == "image":
                for ref in block["refs"]:
                    if ref not in images:
                        raise AssemblerError("image_not_found", f"missing picture {ref}", layer="pack")
                    for line in _picture_lines(images[ref], repo_root):
                        w.line(line)
                    w.blank()

            elif kind == "activity":
                ref_id = block.get("ref", "")
                if ref_id in closing_feedback:
                    deferred.append(ref_id)
                    continue
                if ref_id:
                    w.line(f"<!-- INJECT_ACTIVITY: {ref_id} -->")
                    w.blank()

        for key, indices in unit_indices_by_block.items():
            if key[0] == "urok" and key[1] == step_id and isinstance(key[2], str) and key[2].startswith("recap_"):
                if key[2].startswith("recap_attribution_"):
                    w.line("> — *", *unit_fragments(indices), "*")
                else:
                    w.line(*unit_fragments(indices))
                w.blank()
        # A step's task and its unaided print follow the writer blocks. Check belongs below both.
        for ref_id in deferred:
            w.line(f"<!-- INJECT_ACTIVITY: {ref_id} -->")
            w.blank()

    consol_lead = (draft.get("consolidation") or {}).get("lead_in")
    if consol_lead:
        w.line(*block_fragments(None, "consolidation_lead_in", consol_lead))
        w.blank()

    # Only the renderer's own trailing block separators are dropped; a unit's bytes (including
    # edge whitespace) are emitted exactly as mapped, so the mapping describes the output.
    return w.finish()


def _audio_credit(record: dict, warnings: list[dict[str, str]]) -> dict[str, str] | None:
    if "audio_source" not in record:
        warnings.append({"code": "audio_attribution_missing", "record": record["id"], "reason": "audio_source_missing"})
        return None
    return publication.audio_attribution(record)


def _render_activity_credits(
    mdx: str, unit_map: LessonUnitMap, plan_acts_by_id: dict[str, dict], pack: dict[str, Any], repo_root: Path
) -> str:
    """Put the source credit after each rendered activity, using its mapped MDX range."""
    activity_reads = {aid: act["learner_reads"] for aid, act in plan_acts_by_id.items() if act.get("learner_reads")}
    if not activity_reads:
        return mdx
    owned = publication.load_owned_rights(repo_root)
    texts = {
        record["id"]: record
        for record in pack.get("texts") or []
        if (record.get("source") or {}).get("file") in owned
    }
    edits = []
    for key, unit in unit_map.units.items():
        if not isinstance(key, tuple) or key[0] != "activity" or unit.end is None:
            continue
        lines = []
        for selection in activity_reads.get(key[1], []):
            ref = selection if isinstance(selection, str) else selection["ref"]
            if ref in texts:
                credit = publication.quote_attribution(texts[ref], repo_root=repo_root)
                lines.append(f"> — *{mdx_safe_text(credit)}*")
        if lines:
            edits.append(Edit(unit.end, unit.end, "\n\n" + "\n\n".join(lines)))
    if not edits:
        return mdx
    edits.sort(key=lambda edit: edit.start)
    credited = apply_edits(mdx, edits)
    unit_map.carry(mdx, credited, "activity_credits", edits)
    return credited


def expand_payload_text(value: Any, replace_gloss: Any) -> Any:
    """Expand print markup in every nested payload field, including non-units."""
    if isinstance(value, str):
        return render_unit_piece(value, replace_gloss)
    if isinstance(value, list):
        return [expand_payload_text(item, replace_gloss) for item in value]
    if isinstance(value, dict):
        return {key: expand_payload_text(item, replace_gloss) for key, item in value.items()}
    return value


def apply_stress_to_activities(
    draft_activities: list[dict[str, Any]],
    stressed_doc: dict[str, Any],
    replace_gloss_fn: Any,
    *,
    activity_types: dict[str, str] | None = None,
) -> tuple[list[dict[str, Any]], dict[int, str]]:
    """Apply stress from stressed units to draft activity fields.

    Returns the stressed activity payloads (the engine's input to the component renderer)
    and the renderer's unit->output mapping: the rendered piece of every expanded unit it
    consumed, keyed by unit index. Intentionally unmarked fields also update their units
    in the stressed document so provenance can verify the exact learner-facing text.
    `activity_types` maps activity id to its plan type; on a
    string-key choice type (STRING_KEY_ANSWER_TYPES) the `answer` key is rewritten to the
    rendered text of the option it names instead of being stressed on its own.
    """
    activity_types = activity_types or {}
    stressed_units = stressed_doc.get("units", [])
    rendered_by_unit: dict[int, str] = {}
    activity_indices: dict[tuple[str | None, int | None, int | str], list[int]] = {}
    for i, u in enumerate(stressed_units):
        if u.get("activity") is not None:
            key = (u.get("activity"), u.get("item"), u.get("block"))
            activity_indices.setdefault(key, []).append(i)

    def format_act_text(
        act_id: str | None, item_idx: int | None, block_key: int | str, fallback: str, *, record_print: bool = False
    ) -> str:
        indices = activity_indices.get((act_id, item_idx, block_key))
        if not indices:
            piece = render_unit_piece(fallback, replace_gloss_fn)
            return strip_accents(piece) if record_print else piece
        pieces = []
        for i in indices:
            unit = stressed_units[i]
            piece = render_unit_piece(unit["text"], replace_gloss_fn)
            if record_print:
                piece = strip_accents(piece)
                unit["text"] = piece
            rendered_by_unit[i] = piece
            pieces.append(piece)
        return "".join(pieces)

    def format_options(act_id: str | None, item_idx: int | None, opts: list[Any]) -> list[Any]:
        new_opts = []
        for opt_idx, opt in enumerate(opts):
            if isinstance(opt, dict) and "text" in opt:
                opt_copy = dict(opt)
                opt_copy["text"] = format_act_text(act_id, item_idx, f"opt_{opt_idx}", opt["text"])
                new_opts.append(opt_copy)
            elif isinstance(opt, str):
                new_opts.append(format_act_text(act_id, item_idx, f"opt_{opt_idx}", opt))
            else:
                new_opts.append(opt)
        return new_opts

    def option_plain_text(opt: Any) -> str | None:
        if isinstance(opt, dict):
            opt = opt.get("text")
        return opt if isinstance(opt, str) else None

    stressed_activities = copy.deepcopy(draft_activities)
    for act, draft_act in zip(stressed_activities, draft_activities, strict=True):
        if not isinstance(act, dict):
            continue
        act_id = act.get("id")
        act_type = str(activity_types.get(str(act_id), act.get("type") or ""))
        if "instruction" in act:
            act["instruction"] = format_act_text(act_id, None, "instruction", act["instruction"])
        if isinstance(act.get("syllables"), list):
            act["syllables"] = format_options(act_id, None, act["syllables"])
        if act_type == "observe" and isinstance(act.get("examples"), list):
            act["examples"] = format_options(act_id, None, act["examples"])
        if act_type == "observe" and isinstance(act.get("prompt"), str):
            act["prompt"] = format_act_text(act_id, None, "prompt", act["prompt"])
        if act_type == "letter-grid":
            for idx, letter in enumerate(act.get("letters") or []):
                for field in _LETTER_GRID_FIELDS:
                    if isinstance(text := letter.get(field), str):
                        letter[field] = format_act_text(act_id, None, f"letter_{idx}_{field}", text)
        if isinstance(act.get("explanation"), str):
            act["explanation"] = format_act_text(act_id, None, "explanation", act["explanation"])
        if isinstance(act.get("pairs"), list):
            for pair_idx, pair in enumerate(act["pairs"]):
                for side, block, _record in record_bound_pair_sides(pair, pair_idx):
                    pair[side] = format_act_text(act_id, None, block, pair[side])
                if isinstance(pair, dict) and isinstance(pair.get("why"), str):
                    pair["why"] = format_act_text(act_id, None, f"pair_why_{pair_idx}", pair["why"])
        if act_type == "phrase-table":
            for group_idx, group in enumerate(act["groups"]):
                for phrase_idx, phrase in enumerate(group["phrases"]):
                    block = f"phrase_{group_idx}_{phrase_idx}"
                    if isinstance(phrase, dict):
                        phrase["phrase"] = format_act_text(act_id, None, block, phrase["phrase"])
                    else:
                        group["phrases"][phrase_idx] = format_act_text(act_id, None, block, phrase)
        if isinstance(act.get("groups"), list):
            for group_idx, group in enumerate(act["groups"]):
                if not isinstance(group, dict) or not isinstance(group.get("items"), list):
                    continue
                for entry_idx, entry in enumerate(group["items"]):
                    if isinstance(entry, dict) and isinstance(entry.get("text"), str):
                        entry["text"] = format_act_text(act_id, None, f"group_{group_idx}_{entry_idx}", entry["text"])
                    if isinstance(entry, dict) and isinstance(entry.get("why"), str):
                        entry["why"] = format_act_text(act_id, None, f"entry_why_{group_idx}_{entry_idx}", entry["why"])
        draft_items = draft_act.get("items", []) if isinstance(draft_act, dict) else []
        for item_idx, item in enumerate(act.get("items", [])):
            if not isinstance(item, dict):
                continue
            # The stress on the target would reveal the key in these questions.
            stress_question = item.get("kind") == "feature" and item.get("options_from") in ("beats", "syllable-numbers")
            if act_type == "translate" and not item.get("options"):
                if isinstance(item.get("source"), str):
                    item["source"] = format_act_text(act_id, item_idx, "prompt", item["source"])
                if isinstance(item.get("alternatives"), list):
                    item["alternatives"] = [
                        format_act_text(act_id, item_idx, f"alternative_{idx}", alternative)
                        for idx, alternative in enumerate(item["alternatives"])
                    ]
            for prompt_key in ("prompt", "sentence", "question", "cue", "statement"):
                if prompt_key in item and isinstance(item[prompt_key], str):
                    item[prompt_key] = format_act_text(
                        act_id, item_idx, "prompt", item[prompt_key], record_print=stress_question
                    )
            draft_item = draft_items[item_idx] if item_idx < len(draft_items) else {}
            key_answer = string_key_answer(act_type, draft_item) if isinstance(draft_item, dict) else None
            for ans_key in ("answer", "correction", "correct", "target", "is_true", "isTrue"):
                if ans_key == "answer" and isinstance(key_answer, str):
                    continue
                if ans_key in item and isinstance(item[ans_key], str):
                    # An error-correction correction is the E- record's `correct` text: the
                    # ErrorCorrection component compares the (never stressed) option chips to it
                    # byte for byte, so it prints as the record has it.
                    item[ans_key] = format_act_text(
                        act_id, item_idx, "answer", item[ans_key], record_print=act_type == "error-correction"
                    )
            for err_key in ("error", "incorrect"):
                if err_key in item and isinstance(item[err_key], str):
                    item[err_key] = format_act_text(act_id, item_idx, "error", item[err_key])
            if "explanation" in item and isinstance(item["explanation"], str):
                item["explanation"] = format_act_text(act_id, item_idx, "explanation", item["explanation"])
            if isinstance(item.get("option_why"), list):
                item["option_why"] = [
                    format_act_text(act_id, item_idx, f"option_why_{why_idx}", why) if isinstance(why, str) else why
                    for why_idx, why in enumerate(item["option_why"])
                ]
            for opt_key in ("options", "choices", "distractors", "words", "syllables"):
                if opt_key in item and isinstance(item[opt_key], list):
                    item[opt_key] = format_options(act_id, item_idx, item[opt_key])
            if isinstance(key_answer, str):
                # The key names a draft option; on the page it must equal that option's rendered
                # text, or the component flags no option correct.
                choices_key = "words" if act_type == "odd-one-out" else "options"
                draft_choices = draft_item.get(choices_key)
                rendered_choices = item.get(choices_key)
                if isinstance(draft_choices, list) and isinstance(rendered_choices, list):
                    key_indices = [i for i, opt in enumerate(draft_choices) if option_plain_text(opt) == key_answer]
                    if len(key_indices) == 1 and key_indices[0] < len(rendered_choices):
                        keyed = option_plain_text(rendered_choices[key_indices[0]])
                        if keyed is not None:
                            item["answer"] = keyed
            if "pairs" in item and isinstance(item["pairs"], list):
                for p_idx, pair in enumerate(item["pairs"]):
                    if isinstance(pair, dict):
                        for left_key in ("left", "prompt"):
                            if left_key in pair:
                                pair[left_key] = format_act_text(act_id, item_idx, f"pair_l_{p_idx}", pair[left_key])
                        for right_key in ("right", "answer"):
                            if right_key in pair:
                                pair[right_key] = format_act_text(act_id, item_idx, f"pair_r_{p_idx}", pair[right_key])
    return expand_payload_text(stressed_activities, replace_gloss_fn), rendered_by_unit


def _page_unit_label(key: Any, stressed_doc: dict[str, Any]) -> str:
    """Name a tracked page unit in a check 9 reason: the stressed unit's location or the activity."""
    if isinstance(key, int):
        units = stressed_doc.get("units", [])
        if 0 <= key < len(units):
            unit = units[key]
            loc_key = (unit.get("tab"), unit.get("step"), unit.get("activity"), unit.get("item"), unit.get("block"))
            return f"unit {key} at {loc_key}"
        return f"unit {key}"
    if isinstance(key, tuple) and key and key[0] == "activity":
        return f"activity {key[1]!r} component"
    return repr(key)


def _trial_unaided_reading_check(
    draft: dict[str, Any],
    lesson_entry: dict[str, Any],
    pack: dict[str, Any],
    page_jsx: dict[str, list[str]],
    *,
    cumulative: set[str],
    by_step: dict[str, set[str]],
    repo_root: Path | None = None,
) -> CheckResult | None:
    """Stop 5b + Change 1: unaided reading tasks may print only taught letters."""
    from scripts.curriculum.validate.activity_report import UNSCORED_ACTIVITY_TYPES

    step_for_activity: dict[str, str] = {}
    for step in lesson_entry.get("steps") or []:
        if isinstance(step, dict) and isinstance(step.get("id"), str):
            for aid in step.get("practice") or []:
                step_for_activity.setdefault(str(aid), step["id"])

    draft_acts_by_id = {
        str(act.get("id")): act for act in (draft.get("activities") or []) if isinstance(act, dict) and act.get("id")
    }
    pack_texts: dict[str, str] = {}
    for section, text_field in (("texts", "quote"), ("examples", "text"), ("exercises", "items_sample")):
        for rec in pack.get(section) or []:
            if isinstance(rec, dict) and isinstance(rec.get("id"), str) and isinstance(rec.get(text_field), str):
                pack_texts[rec["id"]] = rec[text_field]

    for activity in lesson_entry.get("activities") or []:
        if not isinstance(activity, dict):
            continue
        aid = str(activity.get("id") or "")
        act_type = str(activity.get("type") or "")
        step_id = step_for_activity.get(aid)
        allowed = by_step.get(step_id, cumulative) if step_id is not None else cumulative

        # 1. Explicit learner_reads declarations always enforce taught letters.
        for selection in activity.get("learner_reads") or []:
            if isinstance(selection, str):
                text = pack_texts.get(selection, "")
                if found := untaught_print(text, allowed):
                    token, letter = found
                    return CheckResult(
                        check=9,
                        passed=False,
                        layer="plan",
                        code=CODE_UNAIDED_READING_UNTAUGHT_LETTER,
                        token=token,
                        step=step_id,
                        activity=aid,
                        reason=(
                            f"{CODE_UNAIDED_READING_UNTAUGHT_LETTER}: unaided reading learner_reads {selection} "
                            f"in activity {aid} prints {token!r} with untaught letter {letter!r}"
                        ),
                    )
            elif isinstance(selection, dict):
                for word in selection.get("words") or []:
                    if isinstance(word, str) and (found := untaught_print(word, allowed)):
                        token, letter = found
                        return CheckResult(
                            check=9,
                            passed=False,
                            layer="plan",
                            code=CODE_UNAIDED_READING_UNTAUGHT_LETTER,
                            token=token,
                            step=step_id,
                            activity=aid,
                            reason=(
                                f"{CODE_UNAIDED_READING_UNTAUGHT_LETTER}: unaided reading learner_reads "
                                f"{selection.get('ref')} in activity {aid} prints {token!r} with untaught letter {letter!r}"
                            ),
                        )

        # 2. Rendered JSX of declared learner_reads or non-listening scored activities (no audio support).
        if act_type in UNSCORED_ACTIVITY_TYPES and not activity.get("learner_reads"):
            continue
        draft_act = draft_acts_by_id.get(aid) or {}
        draft_items = draft_act.get("items") or []
        all_listening = bool(draft_items) and all(
            isinstance(item, dict)
            and (
                item.get("kind") == "listening"
                or (isinstance(item.get("host"), dict) and item["host"].get("kind") in {"video", "audio"})
            )
            for item in draft_items
        )
        if all_listening and not activity.get("learner_reads"):
            continue
        for jsx in page_jsx.get(aid, []):
            for location, text in page_fields(jsx, lesson_content_only=True):
                if found := untaught_print(text, allowed):
                    token, letter = found
                    return CheckResult(
                        check=9,
                        passed=False,
                        layer="writer",
                        code=CODE_UNAIDED_READING_UNTAUGHT_LETTER,
                        token=token,
                        step=step_id,
                        activity=aid,
                        reason=(
                            f"{CODE_UNAIDED_READING_UNTAUGHT_LETTER}: unaided reading activity {aid} "
                            f"prints {token!r} with untaught letter {letter!r} at {location}"
                        ),
                    )
    return None


def check_9_stress_and_render(
    expanded_doc: dict[str, Any],
    draft: dict[str, Any],
    plan: dict[str, Any],
    pack: dict[str, Any],
    words_store: dict[str, Any],
    stream: Any,
    level: str,
    slug: str,
    lesson_n: int,
    *,
    provenance_doc: dict[str, Any] | None = None,
    repo_root: Path = REPO_ROOT,
    output_dir: Path | None = None,
    site_dir: Path | None = None,
    plans_dir: Path | None = None,
    evidence_dir: Path | None = None,
    ear_only_words: frozenset[str] = frozenset(),
    adapt_word_ids: Set[str] = frozenset(),
    known_letters: Set[str] | None = None,
    trial: A1TrialLesson | None = None,
) -> CheckResult:
    """Check 9: Apply stress, build Slovnyk and Resursy, verify locks, render MDX."""
    try:
        arc_position = plan_arc_position(plan)
    except AssemblerError as exc:
        return CheckResult(check=9, passed=False, reason=str(exc), layer=exc.layer, code=exc.code)
    try:
        stressed_doc = apply_stress(expanded_doc, stream)
    except Exception as exc:
        return CheckResult(
            check=9, passed=False, reason=f"stress application raised: {exc}", layer=getattr(exc, "layer", "writer")
        )

    tokens = getattr(stream, "tokens", None) or (stream.get("tokens") if isinstance(stream, dict) else [])
    for tok in tokens:
        if isinstance(tok, dict):
            klass = str(tok.get("class", ""))
            sel = tok.get("selected")
            # A resolved `{{gloss:W-n}}` reference carries no stress of its own (the page prints
            # the record's lemma), so its null `stressed` is not a pending stress.
            if klass == "pending_stress" or (
                isinstance(sel, dict)
                and (sel.get("stressed") is None or sel.get("stressed") == "pending")
                and not klass.startswith("skipped")
                and tok.get("surface") != "gloss_ref"
            ):
                return CheckResult(
                    check=9,
                    passed=False,
                    token=str(tok.get("token", "")),
                    reason="pending stress in stream",
                    layer="word_store",
                )

    lesson_entry: dict[str, Any] = {}
    for entry in plan.get("lessons", []):
        if isinstance(entry, dict) and entry.get("n") == lesson_n:
            lesson_entry = entry
            break
    if not lesson_entry:
        return CheckResult(check=9, passed=False, reason=f"lesson {lesson_n} not found in plan", layer="plan")
    adapt = INPUT_HASH in draft.get("inputs", {})
    recap_print = _trial_recap_print(trial, expanded_doc.get("units", []))
    closing_answers = closing_reading(lesson_entry, pack, words_store, [unit["text"] for unit in recap_print])
    carrier_words, carrier_urls = (
        letter_carriers(draft, lesson_entry, pack, words_store, known_letters) if trial is not None else (frozenset(), frozenset())
    )

    slovnyk_entries = build_slovnyk_entries(
        lesson_entry,
        words_store,
        stream,
        ear_only_words=ear_only_words | closing_answers.word_ids | carrier_words,
        formula_prints=stressed_formula_prints(stressed_doc),
    )
    vocab_items = [item for _wid, item in slovnyk_entries]
    resource_warnings: list[dict[str, str]] = []

    # Check on-disk lesson lock
    lock_ok, lock_diff = lesson_lock.check_lesson_lock(
        level,
        slug,
        evidence_dir=evidence_dir,
        plans_dir=plans_dir,
        repo_root=repo_root,
    )
    if not lock_ok:
        return CheckResult(
            check=9,
            passed=False,
            reason=f"lessons.lock.yaml check failed: {lock_diff}",
            layer="pack",
        )

    # Compute lesson lock
    try:
        lock_doc = lesson_lock.compute_lesson_lock(
            level,
            slug,
            plan_dict=plan,
            pack_dict=pack,
            words_dict=words_store,
            repo_root=repo_root,
            evidence_dir=evidence_dir,
            plans_dir=plans_dir,
        )
        lesson_entry_sha256 = None
        for l_item in lock_doc.get("lessons", []):
            if l_item.get("n") == lesson_n:
                lesson_entry_sha256 = l_item.get("entry_sha256")
                break
    except Exception as exc:
        return CheckResult(check=9, passed=False, reason=f"lesson lock calculation failed: {exc}", layer="pack")

    if not lesson_entry_sha256:
        return CheckResult(
            check=9, passed=False, reason=f"lesson {lesson_n} lock entry not found in computed lock", layer="plan"
        )

    draft_lock_entry = draft.get("inputs", {}).get("lesson_lock_entry_sha256")
    if not draft_lock_entry:
        return CheckResult(
            check=9, passed=False, reason="draft inputs missing lesson_lock_entry_sha256", layer="writer"
        )
    if draft_lock_entry != lesson_entry_sha256:
        return CheckResult(
            check=9,
            passed=False,
            reason=f"draft lesson_lock_entry_sha256 {draft_lock_entry!r} != computed {lesson_entry_sha256!r}",
            layer="writer",
        )

    # Immersion band computation (arc position validated before any reads).
    p_root = plans_dir or (repo_root / f"curriculum/l2-uk-en/lesson-plans/{level}")
    e_root = evidence_dir or (repo_root / f"curriculum/l2-uk-en/evidence/{level}")
    try:
        p_state = planned_state(
            level,
            arc_position,
            lesson_n,
            allow_missing_prior=False,
            plans_dir=p_root,
            evidence_dir=e_root,
        )
        if getattr(p_state, "waiver", None):
            return CheckResult(
                check=9,
                passed=False,
                reason=f"{PRIOR_PLANS_MISSING}: {p_state.waiver}",
                layer="plan",
            )
        cumulative_core_count = p_state.cumulative_core_count
    except PlannedStateError as exc:
        code = getattr(exc, "code", PRIOR_PLANS_MISSING)
        return CheckResult(check=9, passed=False, reason=f"{code}: {exc}", layer="plan")
    except Exception as exc:
        return CheckResult(check=9, passed=False, reason=f"planned state computation failed: {exc}", layer="plan")

    trial_print = trial is not None and trial.print_with_support
    if trial_print or recap_print:
        try:
            prior, cumulative, by_step = taught_letters(p_state, lesson_entry)
        except ValueError as exc:
            return CheckResult(
                check=9,
                passed=False,
                layer="plan",
                code=CODE_UNAIDED_READING_UNTAUGHT_LETTER,
                reason=f"{CODE_UNAIDED_READING_UNTAUGHT_LETTER}: {exc}",
            )
    elif adapt:
        prior, cumulative, by_step = taught_letters(p_state, lesson_entry)
    else:
        prior, cumulative, by_step = (set(), set(), {})
    for unit in recap_print:
        if found := untaught_print(unit["text"], by_step[unit["step"]]):
            token, letter = found
            return CheckResult(
                check=9, passed=False, layer="plan", code=CODE_UNAIDED_READING_UNTAUGHT_LETTER,
                token=token, step=unit["step"], reason=f"Closing task {token!r} uses untaught letter {letter!r}",
            )
    scored_urls = scored_listening_urls(lesson_entry, pack, draft, words_store)
    resursy_entries = build_resursy_entries(
        lesson_entry, pack, warnings=resource_warnings, repo_root=repo_root,
        adapt_letters=cumulative if (adapt and not trial_print) else None, adapt_word_ids=adapt_word_ids, words_store=words_store,
        scored_urls=scored_urls,
        held_out_urls=closing_answers.urls | closing_answers.source_urls | carrier_urls,
        trial=trial is not None,
    )
    external_resources: dict[str, list[dict[str, Any]]] = {}
    for rid, section, entry in resursy_entries:
        if entry.get("url") in scored_urls and not re.fullmatch(r"№ [1-9][0-9]*", entry.get("title") or ""):
            return CheckResult(
                check=9,
                passed=False,
                reason=f"{SCORED_LISTENING_RESOURCE_TITLE}: Resources link for {rid} needs a numbered title",
                layer="engine",
                code=SCORED_LISTENING_RESOURCE_TITLE,
                token=rid,
            )
        external_resources.setdefault(section, []).append(entry)

    try:
        band = compute_lesson_immersion_band(
            track=level,
            arc_position=arc_position,
            lesson_n=lesson_n,
            cumulative_core_count=cumulative_core_count,
            lesson_kind=lesson_entry.get("kind"),
        )
        immersion_band_key = band.band_key
    except Exception as exc:
        return CheckResult(check=9, passed=False, reason=f"immersion band computation failed: {exc}", layer="plan")

    plan_lessons = plan.get("lessons", [])
    offset = next(
        (i for i, l in enumerate(plan_lessons) if isinstance(l, dict) and l.get("n") == lesson_n), lesson_n - 1
    )
    base = f"/{level}/{slug}/"
    previous = base if offset == 0 else f"{base}{lesson_n - 1}/"
    following = f"{base}{lesson_n + 1}/" if offset + 1 < len(plan_lessons) else base

    meta_data = {
        "title": str(lesson_entry.get("title", "")),
        # Rationale is authoring guidance, not a learner description.
        "subtitle": "",
        # Only this lesson's lock entry: a whole-lock hash would change every page when any lesson's entry did (#13803).
        "evidence": {
            "lesson_entry_sha256": lesson_entry_sha256,
        },
        "immersion": immersion_band_key,
        "job": str(lesson_entry.get("job") or ""),
        "prev": previous,
        "next": following,
        "lesson": lesson_n,
        "module_slug": slug,
        # Plan reading passages that name a hosted reading (`title` + `reading_slug`) print as
        # the Lesson tab's reading list, the contract `generate_mdx` already has for `readings`.
        "readings": [
            {key: entry[key] for key in ("title", "genre", "reading_slug") if key in entry}
            for entry in lesson_entry.get("reading_passages") or []
            if isinstance(entry, dict)
        ],
    }
    include_english = body_english_support_allowed(level, arc_position)
    replace_gloss = gloss_replacer(
        words_store, include_english=include_english, formula_prints=stressed_formula_prints(stressed_doc)
    )
    meta_data = expand_payload_text(meta_data, replace_gloss)
    for reading in meta_data["readings"]:
        for field_name in ("title", "genre"):
            if field_name in reading:
                reading[field_name] = mdx_safe_text(reading[field_name])

    plan_acts_by_id = {
        act["id"]: act for act in (lesson_entry.get("activities") or []) if isinstance(act, dict) and "id" in act
    }

    for draft_act in (draft.get("activities") or []):
        if isinstance(draft_act, dict):
            act_id = draft_act.get("id")
            if not act_id or act_id not in plan_acts_by_id:
                return CheckResult(
                    check=9,
                    passed=False,
                    reason=f"{ACTIVITY_NOT_FOUND}: draft activity {act_id} not found in plan",
                    layer="plan",
                )

    try:
        choices, resolved_choices = materialize_activities(
            draft, lesson_entry, pack, words_store, repo_root=repo_root, known_letters=known_letters,
            trial=trial is not None,
        )
    except ChoiceError as error:
        return CheckResult(check=9, passed=False, reason=str(error), layer="writer", code=error.code)
    try:
        apply_choice_stress(stressed_doc, resolved_choices, choices, words_store)
    except AssemblerError as exc:
        return CheckResult(check=9, passed=False, reason=str(exc), layer=exc.layer, code=exc.code)
    closing_feedback = {act["id"] for act in choices if any(r.get("closing_read") for r in act.get("practice", []))}
    try:
        urok_md, unit_map = _render_urok_markdown(
            draft, stressed_doc, pack, words_store, include_english=include_english,
            repo_root=repo_root, adapt=(adapt and not trial_print), require_audio_credit=trial_print,
            pair_dialogue_english=trial is not None, closing_feedback=closing_feedback,
        )
    except AssemblerError as exc:
        return CheckResult(check=9, passed=False, reason=f"{exc.code}: {exc.message}", layer=exc.layer, code=exc.code)
    stressed_activities, activity_pieces = apply_stress_to_activities(
        choices,
        stressed_doc,
        replace_gloss,
        activity_types={aid: str(act.get("type") or "") for aid, act in plan_acts_by_id.items()},
    )
    from scripts.yaml_activities import ActivityParser, QuizActivity

    activity_parser = ActivityParser(typed_translate=True)
    videos_by_id = {video["id"]: video for video in pack.get("videos", [])}
    converted_activities = []
    parsed_by_id: dict[str, Any] = {}
    for act_dict in stressed_activities:
        if not isinstance(act_dict, dict):
            continue
        act_id = act_dict.get("id")
        plan_act = plan_acts_by_id.get(act_id)
        if not plan_act:
            return CheckResult(
                check=9,
                passed=False,
                reason=f"{ACTIVITY_NOT_FOUND}: draft activity {act_id} not found in plan",
                layer="plan",
            )
        act_payload = copy.deepcopy(act_dict)
        act_payload["type"] = plan_act.get("type")
        act_payload["placement"] = plan_act.get("placement")
        # Components with an instruction prop own its display. Never promote
        # that same text to a title/heading; title-only legacy components are
        # handled by the explicit page-field contract below.
        if not act_payload.get("title") or act_payload.get("title") == act_payload.get("instruction"):
            act_payload["title"] = ""
        if act_payload.get("type") in _PAGE_INSTRUCTION_FIELD and act_payload.get("instruction"):
            act_payload["title"] = act_payload["instruction"]
        act_payload["title"] = mdx_safe_text(act_payload["title"]).replace("[", "&#91;")
        if "practice" in act_payload:
            # Only the plan can permit a credit to appear before Check. A comparison clip the draft binds
            # to a hostless row plays only after Check, with the model.
            page_practice: list[dict[str, Any]] = []
            for entry, planned in zip(act_payload["practice"], plan_act["practice"], strict=True):
                row: dict[str, Any] = {"guided": True} if planned.get("guided") is True else {}
                if act_id in closing_feedback:
                    row["closingRead"] = True
                if entry.get("after_check") is True:
                    row["afterCheck"] = True
                clip = entry.get("clip")
                if clip is not None:
                    try:
                        record = videos_by_id[clip["ref"]]
                        clip_credit = publication.audio_attribution(record)
                    except (KeyError, ValueError) as exc:
                        return CheckResult(check=9, passed=False, reason=f"practice_clip_credit_missing: {exc}", layer="pack")
                    row["audio"] = {"src": clip["src"], "credit": clip_credit}
                    if act_id in closing_feedback:
                        try:
                            bounds = _audio_bounds(record, _adapt_audio_url(record))
                            if not bounds:
                                raise ValueError(f"audio_range_missing: {clip['ref']}")
                        except ValueError as exc:
                            return CheckResult(check=9, passed=False, reason=str(exc), layer="pack")
                        row["audio"].update(bounds)
                page_practice.append(row)
            act_payload["practice"] = page_practice
        # The parser already preserves host metadata in each quiz question. Resolve
        # media here from the locked pack rather than accepting a writer-supplied URL.
        for item in act_payload.get("items") or []:
            if isinstance(item, dict) and (
                (item.get("host") or {}).get("kind") == "video"
                or (item.get("kind") == "listening" and "options_from" not in item)
            ):
                host = item.get("host") or {}
                video = videos_by_id.get(host.get("ref"))
                if host.get("kind") != "video" or video is None:
                    return CheckResult(check=9, passed=False, reason="listening_video_missing", layer="pack")
                host_media: dict[str, Any] = {"kind": "video", "ref": video["id"], "url": video["url"]}
                if is_adapt_audio(video):
                    try:
                        url = _adapt_audio_url(video)
                        host_media.update(kind="audio", url=url, **_audio_bounds(video, url))
                        credit = (
                            publication.audio_attribution(video)
                            if trial_print
                            else _audio_credit(video, resource_warnings)
                        )
                    except ValueError as exc:
                        return CheckResult(check=9, passed=False, reason=str(exc), layer="pack")
                    if credit:
                        host_media["credit"] = credit
                if channel := video.get("channel"):
                    host_media["label"] = channel
                item["host"] = host_media

        try:
            act_obj = activity_parser._parse_activity(act_payload)
            if act_payload.get("type") == "essay-response":
                # Its legacy serializer concatenates instruction and prompt. The
                # instruction is already visible as the title; keep the prompt once.
                act_obj.instruction = ""
            act_obj.placement = plan_act.get("placement")
            converted_activities.append(act_obj)
            parsed_by_id[str(act_id)] = act_obj
        except Exception as exc:
            return CheckResult(
                check=9,
                passed=False,
                reason=f"activity parsing failed for {act_id}: {exc}",
                layer="writer",
            )
        if isinstance(act_obj, QuizActivity):
            try:
                for item_idx, question in enumerate(act_obj.items):
                    choice = resolved_choices.get((str(act_id), item_idx))
                    if choice and question.option_media:
                        for media, option in zip(question.option_media, choice.options, strict=True):
                            if media and media["kind"] == "audio":
                                record = videos_by_id[option.ref]
                                media.update(_audio_bounds(record, media["src"]))
                                if credit := _audio_credit(record, resource_warnings):
                                    media["credit"] = credit
            except ValueError as exc:
                return CheckResult(check=9, passed=False, reason=str(exc), layer="pack")

    source_prov = provenance_doc
    if source_prov is None and output_dir is not None:
        prov_path = output_dir / f"lesson-{lesson_n}.provenance.yaml"
        if prov_path.is_file():
            source_prov = yaml.safe_load(prov_path.read_text(encoding="utf-8"))

    try:
        audio_vocabulary = ear_vocabulary_entries(
            draft, pack, resursy_entries, ear_only_words,
            adapt_letters=cumulative if (adapt and not trial_print) else None, adapt_word_ids=adapt_word_ids, words_store=words_store,
        )
        mdx_content = generate_mdx(
            md_content=urok_md,
            module_num=lesson_n,
            yaml_activities=converted_activities,
            meta_data=meta_data,
            vocab_items=vocab_items,
            external_resources=external_resources,
            level=level,
            pipeline_version="v7",
            build_status="draft",
            fresh=True,
            unit_map=unit_map,
            include_activities_tab=(lesson_entry.get("kind") != "about"),
            audio_vocabulary=[entry for _, entry in audio_vocabulary],
            workbook_only=adapt,
            vocab_deck_first=trial is not None,
        )
    except Exception as exc:
        return CheckResult(check=9, passed=False, reason=f"MDX rendering failed: {exc}", layer="writer")

    try:
        mdx_content = _render_activity_credits(mdx_content, unit_map, plan_acts_by_id, pack, repo_root)
    except ValueError as exc:
        return CheckResult(check=9, passed=False, reason=str(exc), layer="pack")

    # Inspect the source before entities/JSON can conceal a missed print marker.
    payloads = [stressed_activities, meta_data, vocab_items, external_resources]
    if re.search(r"\{\{(?:gloss|uk):", html.unescape(mdx_content)) or any(
        re.search(r"\{\{(?:gloss|uk):", json.dumps(payload, ensure_ascii=False)) for payload in payloads
    ):
        return CheckResult(check=9, passed=False, reason="unexpanded_print_placeholder", layer="engine")

    leak = find_raw_record_id(mdx_content, lesson=lesson_entry, draft=draft)
    if leak is not None:
        return CheckResult(
            check=9, passed=False, reason=leak.reason, layer=leak.layer, token=leak.record_id, code=RAW_RECORD_ID
        )

    # Provenance is verified against what the page receives. Every urok unit is read back at
    # its own location in the final MDX (the renderer's mapping carried through every
    # `generate_mdx` transform); vpravy units are located in the props of the component JSX
    # as it stands in the final MDX.
    try:
        page_units = unit_map.verify(mdx_content)
    except UnitMapError as exc:
        code = SPAN_LOCATION_UNRENDERED if exc.kind == LOST_REMOVED else SPAN_TEXT_NOT_IN_RENDERED_OUTPUT
        return CheckResult(
            check=9,
            passed=False,
            reason=f"{code}: {_page_unit_label(exc.key, stressed_doc)}: {exc.message}",
            layer="engine",
        )
    rendered_by_unit: dict[int, str] = {
        key: html.unescape(text)
        if stressed_doc["units"][key].get("tab") == "urok"
        and not str(stressed_doc["units"][key].get("block", "")).startswith("dialogue_")
        else text
        for key, text in page_units.items()
        if isinstance(key, int)
    }
    page_jsx: dict[str, list[str]] = {}
    for key, text in page_units.items():
        if isinstance(key, tuple) and key[0] == "activity":
            page_jsx.setdefault(str(key[1]), []).append(text)
    if closing_answers.words or closing_answers.urls:
        # Mask only the mapped learner print and its source credit. An identical
        # word printed anywhere else remains visible to the answer check.
        reading_check_mdx = mdx_content
        ranges = sorted((unit.start, unit.end) for key, unit in unit_map.units.items()
                        if isinstance(key, int) and unit.start is not None and unit.end is not None
                        and str(stressed_doc["units"][key].get("block")).startswith(("recap_print_", "recap_attribution_")))
        for start, end in reversed(ranges):
            replacement = re.sub(r"[^\n]", " ", reading_check_mdx[start:end])
            reading_check_mdx = reading_check_mdx[:start] + replacement + reading_check_mdx[end:]
        if reading_leak := printed_closing_reading_answer(reading_check_mdx, closing_answers):
            return CheckResult(
                check=9, passed=False, reason=reading_leak.reason(f"{level}/{slug} lesson {lesson_n}"),
                layer=reading_leak.layer, code=READING_ANSWER_EXPOSED, token=reading_leak.target,
            )
    # A scored listening or dictation answer printed in view lets the learner answer without the sound.
    try:
        listening_leak = printed_listening_target(
            mdx_content,
            lesson_entry,
            page_jsx,
            scored_urls=scored_urls | closing_answers.urls,
            all_tabs=(trial is not None),
            include_unlisted=(trial is not None),
            draft=draft if trial is not None else None,
        )
    except ValueError as exc:
        return CheckResult(check=9, passed=False, reason=str(exc), layer="engine", code=LISTENING_TARGET_PRINTED)
    if listening_leak is not None:
        return CheckResult(
            check=9,
            passed=False,
            reason=listening_leak.reason(f"{level}/{slug} lesson {lesson_n}"),
            layer=listening_leak.layer,
            code=listening_leak.code,
            activity=listening_leak.activity,
            token=listening_leak.target,
        )
    rendered_by_unit.update(
        rendered_units_for_tabs(
            stressed_doc, slovnyk_entries=slovnyk_entries,
            audio_vocabulary=audio_vocabulary, resursy_entries=resursy_entries,
        )
    )
    try:
        rendered_by_unit.update(
            locate_units_in_component_props(
                stressed_doc,
                activity_pieces,
                parsed_by_id,
                page_jsx,
                spans=source_prov.get("spans") if isinstance(source_prov, dict) else None,
            )
        )
    except AssemblerError as exc:
        return CheckResult(check=9, passed=False, reason=f"{exc.code}: {exc.message}", layer=exc.layer, code=exc.code)

    if trial is not None:
        missing_audio = dialogue_lines_without_audio(draft)
        if missing_audio:
            line_idx, _speaker, text = missing_audio[0]
            return CheckResult(
                check=9,
                passed=False,
                layer="writer",
                code=CODE_DIALOGUE_LINE_UNRECORDED,
                token=text,
                reason=f"{CODE_DIALOGUE_LINE_UNRECORDED}: dialogue line {line_idx} ({text!r}) has no matching recording",
            )
    if trial_print:
        dial = draft.get("dialogue") or {}
        dial_lines = [line for line in dial.get("lines") or [] if isinstance(line, dict)]
        if dial_lines:
            dial_step = (lesson_entry.get("dialogue") or {}).get("step")
            dial_known = by_step.get(dial_step, cumulative) if isinstance(dial_step, str) else cumulative
            has_untaught_dial = any(untaught_print(str(line.get("text") or ""), dial_known) for line in dial_lines)
            translations = dial.get("translation_en") or []
            if has_untaught_dial and (
                len(translations) != len(dial_lines)
                or any(not isinstance(tr, str) or not tr.strip() for tr in translations)
            ):
                return CheckResult(
                    check=9,
                    passed=False,
                    layer="writer",
                    code=CODE_DIALOGUE_TRANSLATION_MISSING,
                    reason=(
                        f"{CODE_DIALOGUE_TRANSLATION_MISSING}: trial dialogue with untaught letters "
                        "must provide non-empty English help (translation_en) for every line"
                    ),
                )
        if reading_fail := _trial_unaided_reading_check(
            draft, lesson_entry, pack, page_jsx, cumulative=cumulative, by_step=by_step, repo_root=repo_root
        ):
            return reading_fail

    if adapt and not trial_print:
        spans = source_prov.get("spans", []) if source_prov is not None else []
        for idx, piece in rendered_by_unit.items():
            unit = stressed_doc["units"][idx]
            if found := untaught_print(piece, by_step.get(unit.get("step"), cumulative)):
                token, letter = found
                span = spans[idx] if idx < len(spans) else {}
                layer = "writer"
                # The writer picks which record form a MatchUp side prints, so an untaught letter
                # there is the writer's to redo; the record only supplies its spelling and stress.
                if span.get("source") == "record" and not _PAIR_SIDE_BLOCK_RE.match(str(unit.get("block"))):
                    layer = "word_store" if str(span.get("ref")).startswith("W-") else "pack"
                return CheckResult(
                    check=9, passed=False, layer=layer, code=UNTAUGHT_LETTER,
                    token=token, step=unit.get("step"), activity=unit.get("activity"),
                    reason=f"{UNTAUGHT_LETTER}: {token!r} uses {letter!r} at {_page_unit_label(idx, stressed_doc)}",
                )
        # Inline activity payloads and dialogue speakers can print outside the expanded units.
        for step in draft["steps"]:
            step_id = step["id"]
            for block in step["blocks"]:
                activity = None
                if block["kind"] == "activity":
                    activity = block["ref"]
                    fields = (
                        (f"activity {activity} {location}", text)
                        for jsx in page_jsx.get(activity, [])
                        for location, text in page_fields(jsx, lesson_content_only=True)
                    )
                elif block["kind"] == "dialogue":
                    fields = (
                        (f"dialogue speaker {i}", line["speaker"])
                        for i, line in enumerate((draft.get("dialogue") or {}).get("lines", []), 1)
                    )
                else:
                    continue
                for location, text in fields:
                    if found := untaught_print(text, by_step[step_id]):
                        token, letter = found
                        return CheckResult(
                            check=9, passed=False, layer="writer", code=UNTAUGHT_LETTER,
                            token=token, step=step_id, activity=activity,
                            reason=f"{UNTAUGHT_LETTER}: {token!r} uses {letter!r} at {location}",
                        )
        for location, text in page_fields(mdx_content, lesson_content_only=True):
            header = location.startswith("page header.")
            if found := untaught_print(text, prior if header else cumulative):
                token, letter = found
                layer = "writer"
                if header:
                    layer = "plan"
                elif location.startswith("Ресурси — Resources,") or text.startswith("Audio: "):
                    layer = "pack"
                return CheckResult(
                    check=9, passed=False, layer=layer, code=UNTAUGHT_LETTER, token=token,
                    reason=f"{UNTAUGHT_LETTER}: {token!r} uses {letter!r} at {location}",
                )

    if output_dir is not None:
        write_stressed_document(stressed_doc, output_dir, lesson_n)

    # Finalize provenance from stressed units and write with lock sidecar; the site is written
    # only once the provenance describes the page.
    final_prov_doc = None
    if source_prov is not None:
        try:
            final_prov_doc = finalize_provenance_from_stressed_units(
                source_prov,
                stressed_doc,
                rendered_by_unit,
                words_store=words_store,
            )
            if output_dir is not None:
                prov_path = output_dir / f"lesson-{lesson_n}.provenance.yaml"
                prov_bytes = lock.yaml_bytes(final_prov_doc)
                lock.write(prov_path, prov_bytes)
        except AssemblerError as exc:
            return CheckResult(
                check=9, passed=False, reason=f"{exc.code}: {exc.message}", layer=exc.layer, code=exc.code
            )
        except Exception as exc:
            return CheckResult(check=9, passed=False, reason=f"provenance finalization failed: {exc}", layer="writer")

    if site_dir is not None:
        site_dir.mkdir(parents=True, exist_ok=True)
        mdx_file = site_dir / f"{lesson_n}.mdx"
        lock.atomic_write(mdx_file, mdx_content.encode("utf-8"))

    artifacts: dict[str, Any] = {
        "stressed_doc": stressed_doc,
        "vocab_items": vocab_items,
        "external_resources": external_resources,
        "warnings": resource_warnings,
        "mdx": mdx_content,
        "meta_data": meta_data,
    }
    if final_prov_doc is not None:
        artifacts["provenance"] = final_prov_doc

    return CheckResult(
        check=9,
        passed=True,
        artifacts=artifacts,
    )


def check_11_render(
    level: str,
    slug: str,
    *,
    astro_build: bool = False,
    module_dir: Path | None = None,
    plan_path: Path | None = None,
    through_lesson: int | None = None,
    only_lesson: int | None = None,
) -> CheckResult:
    """Check 11: verify_shippable --fresh on assembled site docs."""
    from scripts.build.verify_shippable import verify as vs_verify

    rep = vs_verify(
        level,
        slug,
        module_dir=module_dir,
        plan_path=plan_path,
        astro_build=astro_build,
        fresh=True,
        through_lesson=through_lesson,
        only_lesson=only_lesson,
    )
    passed = bool(rep.get("shippable"))
    failures = [step for step in rep.get("steps", []) if step.get("passed") is not True]
    harness_failure = any(step.get("layer") == "harness" for step in failures)
    return CheckResult(
        check=11,
        passed=passed,
        reason=None if passed else "verify_shippable check 11 reported not shippable",
        layer=None if passed else "harness" if harness_failure else "engine",
        artifacts={"verify_shippable": rep},
    )


def _excerpt_course_failure(
    plan: dict[str, Any], pack: dict[str, Any], level: str, slug: str, lesson_n: int, root: Path | None
) -> dict[str, Any] | None:
    """Typed check-5 failure when this lesson's owned-excerpt prints break a budget or cap now."""
    lesson = next((entry for entry in plan.get("lessons", []) if isinstance(entry, dict) and entry.get("n") == lesson_n), None)
    if lesson is None:
        return None  # assembly reports lesson_not_found itself
    texts = {record["id"]: record for record in pack.get("texts") or [] if isinstance(record, dict) and "id" in record}
    examples = {record["id"]: record for record in pack.get("examples") or [] if isinstance(record, dict) and "id" in record}
    exercises = {
        record["id"]: record for record in pack.get("exercises") or [] if isinstance(record, dict) and "id" in record
    }
    module = f"{level}/{slug}"
    try:
        if root is not None:
            # An explicit build root's policy files must hold even when this lesson prints nothing (#13494).
            publication.load_owned_rights(root)
            publication.load_registry(repo_root=root)
        if not publication.plan_occurrences({"lessons": [lesson]}):
            return None
        registry = publication.load_registry(repo_root=root)
        _usages, found = publication.lesson_print_errors(
            module,
            {"lessons": [lesson]},
            texts,
            examples,
            registry,
            exercises=exercises,
            replaces=(module, str(lesson_n)),
            repo_root=root,
        )
    except ValueError as exc:
        found = [("", str(exc))]
    if not found:
        return None
    step, reason = found[0]
    return {"check": 5, "passed": False, "reason": reason, "layer": "pack", "code": reason.split(":", 1)[0], "step": step}


def assemble_lesson(
    level: str,
    slug: str,
    lesson_n: int,
    *,
    repo_root: Path | None = None,
    draft_dict: dict[str, Any] | None = None,
    plan_dict: dict[str, Any] | None = None,
    pack_dict: dict[str, Any] | None = None,
    words_dict: dict[str, Any] | None = None,
    output_dir: Path | None = None,
    site_dir: Path | None = None,
    astro_build: bool = False,
    plans_dir: Path | None = None,
    evidence_dir: Path | None = None,
) -> dict[str, Any]:
    """End-to-end assembly pipeline for one lesson (checks 5, 9, 11).

    Refuses site write on failures or open tokens, writing only state files.
    In-memory plan_dict/words_dict do not override the resolver allowlist:
    its learner state always comes from the locked plan and word store on disk.
    """
    root = repo_root or REPO_ROOT

    paths = lesson_lock.resolve_paths(level, slug, evidence_dir=evidence_dir, plans_dir=plans_dir, repo_root=root)
    if plan_dict is not None and not paths["plan"].is_file():
        retirement_record(paths["plan"].parent)
    try:
        loaded_plan = load_plan(paths["plan"]) if plan_dict is None or paths["plan"].is_file() else plan_dict
    except PlanError as err:
        # Retirement remains a typed refusal before any other input is read.
        if err.code in {plan_codes.PLAN_RETIRED, plan_codes.RETIREMENT_RECORD_INVALID}:
            raise
        return {
            "ok": False,
            "failure": {"check": 9, "passed": False, "reason": str(err), "layer": "engine", "code": err.code},
        }
    state_dir = output_dir or (paths["state_dir"] / slug)
    target_site_dir = site_dir or (root / "site" / "src" / "content" / "docs" / level / slug)

    plan = plan_dict if plan_dict is not None else loaded_plan
    pack = pack_dict if pack_dict is not None else yaml.safe_load(paths["pack"].read_text(encoding="utf-8"))
    words_store = words_dict if words_dict is not None else yaml.safe_load(paths["words"].read_text(encoding="utf-8"))

    if draft_dict is None:
        draft_file = state_dir / f"lesson-{lesson_n}.draft.yaml"
        if not draft_file.is_file():
            raise FileNotFoundError(f"Draft file not found: {draft_file}")
        draft = yaml.safe_load(draft_file.read_text(encoding="utf-8"))
    else:
        draft = draft_dict

    if draft.get("status") != "ok":
        return {
            "ok": False,
            "failure": {
                "check": 5,
                "passed": False,
                "reason": f"{DRAFT_STATUS_NOT_OK}: draft status is {draft.get('status')!r}, expected 'ok'",
                "layer": "writer",
            },
        }

    from scripts.build.fresh.a1_trial import (
        A1TrialConfigError,
        A1TrialStructureError,
        active_trial_context,
        apply_writer_structure,
        load_a1_trial,
        load_writer_structure,
        refuse_draft_trial_keys,
    )

    try:
        trial_settings = load_a1_trial(root)
    except A1TrialConfigError as err:
        return {
            "ok": False,
            "failure": {"check": 5, "passed": False, "reason": str(err), "layer": "engine", "code": err.code},
        }
    trial = trial_settings.lesson_for(level, slug, lesson_n) if trial_settings is not None else None
    draft_trial_err = refuse_draft_trial_keys(draft)
    if draft_trial_err is not None:
        return {
            "ok": False,
            "failure": {
                "check": 5,
                "passed": False,
                "reason": draft_trial_err,
                "layer": "writer",
                "code": draft_trial_err.split(":", 1)[0],
            },
        }
    if trial is not None and trial.writer_step_freedom:
        try:
            ws = load_writer_structure(state_dir, lesson_n)
            if ws is not None:
                plan_copy = dict(plan)
                plan_copy["lessons"] = [
                    apply_writer_structure(entry, ws, level=level, pack=pack, trial=trial)
                    if isinstance(entry, dict) and entry.get("n") == lesson_n
                    else entry
                    for entry in plan.get("lessons") or []
                ]
                plan = plan_copy
        except A1TrialStructureError as err:
            return {
                "ok": False,
                "failure": {"check": 5, "passed": False, "reason": str(err), "layer": err.layer, "code": err.code},
            }

    # Validate locked disk inputs before assembly can write any state artifacts.
    try:
        allowlist = load_allowlist(
            level, slug, lesson_n,
            plans_dir=paths["plan"].parent, evidence_dir=paths["words"].parent,
        )
    except ResolverError as err:
        code, message = err.code, err.message
        layer = "pack" if code in {resolver_codes.UNKNOWN_WORD_ID, resolver_codes.LOCK_MISMATCH} else "engine"
    except (OSError, ValueError) as err:
        code, message, layer = "resolver_input_unavailable", str(err), "pack"
    except Exception as err:
        code, message, layer = "resolver_error", str(err), "engine"
    else:
        code = None
    if code is not None:
        return {
            "ok": False,
            "failure": {"check": 9, "passed": False, "reason": f"{code}: {message}", "layer": layer, "code": code},
        }

    # Check 5: Assembly
    c5 = check_5_assembly(
        draft, plan, pack, words_store, level, slug, lesson_n, output_dir=state_dir, repo_root=root,
        known_letters=allowlist.letters, allowlist=allowlist, trial=trial,
    )
    if not c5.passed:
        return {"ok": False, "failure": c5.to_dict()}

    expanded_doc = c5.artifacts["expanded_doc"]

    # Resolver resolution
    try:
        with active_trial_context(trial_settings), Sources() as sources:
            expanded_obj = ExpandedDocument.from_data(expanded_doc)
            lesson = next(entry for entry in plan["lessons"] if entry["n"] == lesson_n)
            stream = resolve(
                expanded_obj, allowlist, sources,
                source_quote_units=plan_quote_units(expanded_obj, c5.artifacts["provenance"], draft, lesson, pack),
            )
    except ResolverError as err:
        code, message = err.code, err.message
        layer = "pack" if code in {resolver_codes.UNKNOWN_WORD_ID, resolver_codes.LOCK_MISMATCH} else "engine"
    except (OSError, ValueError) as err:
        code, message, layer = "resolver_input_unavailable", str(err), "pack"
    except Exception as err:
        code, message, layer = "resolver_error", str(err), "engine"
    else:
        code = None
    if code is not None:
        return {
            "ok": False,
            "failure": {"check": 9, "passed": False, "reason": f"{code}: {message}", "layer": layer, "code": code},
        }

    # Major 4: Check if stream has any failures or open tokens
    stream_failures = list(getattr(stream, "failures", []) or [])
    tokens = getattr(stream, "tokens", None) or (stream.get("tokens") if isinstance(stream, dict) else [])
    blocking_tokens: list[dict[str, Any]] = []
    for tok in tokens:
        if isinstance(tok, dict):
            klass = str(tok.get("class", ""))
            if (
                klass in resolver_codes.FAILURE_CLASSES
                or klass in ("stress_open", "stress_certain_identity_open")
                or klass in resolver_codes.OPEN_CLASSES
                or klass == "pending_stress"
                or (
                    tok.get("selected") is None
                    and not klass.startswith("skipped")
                    and klass != resolver_codes.LETTER_OR_SYLLABLE
                )
            ):
                blocking_tokens.append(tok)

    if stream_failures or blocking_tokens:
        # Refuse site write: write only state files and return report naming blocking tokens
        stressed_doc = apply_stress(expanded_doc, stream)
        write_stressed_document(stressed_doc, state_dir, lesson_n)
        return {
            "ok": False,
            "failure": {
                "check": 9,
                "passed": False,
                "reason": f"stream has {len(blocking_tokens)} blocking token(s) and {len(stream_failures)} failure(s); refusing site write",
                "layer": "stream",
            },
            "check_5": c5.to_dict(),
            "blocking_tokens": [str(t.get("token", "")) for t in blocking_tokens],
            "blocking_token_classes": [str(t.get("class", "")) for t in blocking_tokens],
            "stream_failures": [str(f) for f in stream_failures],
            "message": f"stream has {len(blocking_tokens)} blocking token(s) and {len(stream_failures)} failure(s); refusing site write",
        }

    # Check 9: Stress and render (clean stream only writes site)
    c9 = check_9_stress_and_render(
        expanded_doc,
        draft,
        plan,
        pack,
        words_store,
        stream,
        level,
        slug,
        lesson_n,
        provenance_doc=c5.artifacts.get("provenance"),
        repo_root=root,
        output_dir=state_dir,
        site_dir=target_site_dir,
        plans_dir=plans_dir,
        evidence_dir=evidence_dir,
        known_letters=allowlist.letters,
        trial=trial,
    )
    if not c9.passed:
        return {"ok": False, "failure": c9.to_dict()}

    # Check 11: Render shippable
    c11 = check_11_render(
        level,
        slug,
        astro_build=astro_build,
        module_dir=target_site_dir,
        plan_path=paths["plan"],
    )

    return {
        "ok": c5.passed and c9.passed and c11.passed,
        "check_5": c5.to_dict(),
        "check_9": c9.to_dict(),
        "check_11": c11.to_dict(),
        "mdx": c9.artifacts.get("mdx"),
        "frontmatter": c9.artifacts.get("meta_data"),
        "warnings": c9.artifacts.get("warnings", []),
    }
