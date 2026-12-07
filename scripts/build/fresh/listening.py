"""Listening models attested by locked pack records, never synthetic audio."""

from __future__ import annotations

import re
from typing import Any

from scripts.curriculum.evidence.pack import is_local_audio_url, load_schema
from scripts.curriculum.evidence.word_records import is_formula, printed
from scripts.curriculum.resolver.tokenize import lookup_form
from scripts.curriculum.validate.scope import CYRILLIC_LETTER_CLASS

_CYRILLIC_CHAR_RE = re.compile(f"[{CYRILLIC_LETTER_CLASS}]")
_OPTIONAL_CHOICE_ACTIVITIES = frozenset({"error-correction", "translate"})

# The structured table carries its source citations: Pravopys 2019,
# sections 10 and 63.2, and primer/textbook chunks verified through sources MCP.
# Section 1 concerns E/I spelling, not the isolated sound overlaps.
# https://mon.gov.ua/static-objects/mon/sites/1/zagalna%20serednya/Pravopys.2019/ukr.pravopys-2019.pdf
# Digraphs are atomic sounds; iotated letters are modeled in isolation here.
_MODEL_LETTERS = load_schema("evidence-pack-v1.schema.json")["$defs"]["video_record"]["properties"]["models"][
    "properties"
]["letters"]
LETTER_SOUNDS = {letter: tuple(sounds) for letter, sounds in _MODEL_LETTERS["x-sound-sequences"].items()}


def _valid_formula_text(record: dict[str, Any]) -> str | None:
    text = record.get("text")
    parts = record.get("parts")
    if isinstance(text, str) and text and isinstance(parts, list) and parts:
        return text
    return None


def matching_model(target_ref: str | None, video: dict, words: dict) -> bool:
    """Whether a clip explicitly models a store form, formula or sound target."""
    vid = video.get("id")
    if not isinstance(vid, str):
        return False
    _, error = model_target(target_ref, vid, {"videos": [video]}, words)
    return error is None


def model_target(
    target_ref: str | None, video_ref: str, pack: dict[str, Any], words: dict[str, Any]
) -> tuple[str | None, str | None]:
    """Resolve an explicit letter/sound or word ID from structured host models."""
    video = next((v for v in pack.get("videos", []) if v.get("id") == video_ref), None)
    if video is None or not video.get("url"):
        return None, "listening_video_missing"
    if not isinstance(target_ref, str):
        return None, "listening_target_invalid"
    models = video.get("models")
    if not isinstance(models, dict):
        return None, "listening_model_undeclared"
    if target_ref.startswith("W-"):
        target = next((w for w in words.get("words", []) if w.get("id") == target_ref), None)
        if target is None:
            return None, "listening_target_invalid"
        if is_formula(target):
            value = _valid_formula_text(target)
            if value is None:
                return None, "listening_target_invalid"
        else:
            value = target.get("lemma")
            if not any(f.get("learner") is True and f.get("form") == value for f in target.get("forms", [])):
                return None, "listening_target_invalid"
        declared_words = models.get("words", [])
        declared = isinstance(declared_words, list) and target_ref in declared_words
    else:
        if target_ref.casefold() not in LETTER_SOUNDS:
            return None, "listening_target_invalid"
        value = target_ref
        declared_letters = models.get("letters", [])
        declared = isinstance(declared_letters, list) and target_ref.casefold() in {
            letter.casefold() for letter in declared_letters if isinstance(letter, str)
        }
    if not isinstance(value, str) or not value:
        return None, "listening_target_invalid"
    if not declared:
        return None, "listening_model_unverified"
    return value, None


def choice_error(
    item: dict[str, Any],
    texts: list[Any],
    key: int,
    target: str,
    words: dict[str, Any],
    *,
    letters: set[str],
    record_ids: set[str],
) -> str | None:
    """Require one target and taught options with no contained sound distractor."""
    if not 0 <= key < len(texts):
        return "listening_key_not_unique"
    if not all(isinstance(text, str) for text in texts):
        return "listening_option_invalid"
    spellings = [lookup_form(text).casefold() for text in texts]
    matches = [text == lookup_form(target).casefold() for text in spellings]
    if len(set(spellings)) != len(spellings) or matches != [i == key for i in range(len(texts))]:
        return "listening_key_not_unique"
    if not item["target_record"].startswith("W-"):
        target_sounds = LETTER_SOUNDS.get(target.casefold())
        if target_sounds is None:
            return "listening_target_invalid"
        if any(
            text not in LETTER_SOUNDS or text not in {letter.casefold() for letter in letters} for text in spellings
        ):
            return "listening_letter_not_taught"
        for index, text in enumerate(spellings):
            if index == key:
                continue
            sounds = LETTER_SOUNDS[text]
            if any(target_sounds[start : start + len(sounds)] == sounds for start in range(len(target_sounds))):
                return "listening_key_not_unique"
    else:
        bindings = item.get("option_records")
        records = {w["id"]: w for w in words.get("words", []) if w["id"] in record_ids}
        if not isinstance(bindings, list) or len(bindings) != len(texts):
            return "listening_option_record_missing"
        for ref, text in zip(bindings, texts, strict=True):
            record = records.get(ref, {})
            if is_formula(record):
                formula_text = _valid_formula_text(record)
                if formula_text is None or lookup_form(formula_text).casefold() != lookup_form(text).casefold():
                    return "listening_option_not_taught"
            elif not any(
                f.get("learner") is True and lookup_form(f.get("form", "")).casefold() == lookup_form(text).casefold()
                for f in record.get("forms", [])
            ):
                return "listening_option_not_taught"
        if bindings[key] != item["target_record"]:
            return "listening_target_record_mismatch"
    return None


def _has_untaught_letters(text: str | None, taught_letters: set[str] | None) -> bool:
    if taught_letters is None or not isinstance(text, str) or not text:
        return False
    chars = {ch.casefold() for ch in _CYRILLIC_CHAR_RE.findall(text)}
    return bool(chars) and not (chars <= taught_letters)


def is_adapt_audio(record: dict[str, Any]) -> bool:
    """Whether a pack record names a directly playable audio resource."""
    checked = record.get("checked") or {}
    return is_local_audio_url(str(record.get("url") or "")) or str(checked.get("content_type", "")).startswith("audio/")


def adapt_ear_only_words(
    draft: dict[str, Any], lesson: dict[str, Any], pack: dict[str, Any], words: dict[str, Any], letters: frozenset[str]
) -> frozenset[str]:
    # Standalone audio blocks use the native player and never print the script.
    # A video or a quiz item does not opt a vocabulary record out of print.
    audio_pack = {"videos": [record for record in pack.get("videos", []) if is_adapt_audio(record)]}
    covered, _ = ear_taught_coverage(
        {"steps": draft["steps"]}, lesson, audio_pack, words, level="a1", taught_letters=set(letters)
    )
    return frozenset(covered)


def _ear_taught_clip_words(
    draft: dict[str, Any] | None,
    lesson: dict[str, Any],
    pack: dict[str, Any] | None,
    words: dict[str, Any] | None,
) -> set[str]:
    """Word IDs taught by ear through a cited clip whose models.words names them (video block or listening item)."""
    if not draft or not pack:
        return set()
    cited_videos = {
        v["evidence"] for v in lesson.get("videos") or [] if isinstance(v, dict) and isinstance(v.get("evidence"), str)
    }
    videos_by_id = {
        v["id"]: v for v in pack.get("videos") or [] if isinstance(v, dict) and isinstance(v.get("id"), str)
    }
    words_doc = words or {"words": []}
    credited: set[str] = set()

    def credit_from_clip(vid_ref: Any, target_rid: Any) -> None:
        if (
            isinstance(vid_ref, str)
            and vid_ref in cited_videos
            and vid_ref in videos_by_id
            and isinstance(target_rid, str)
            and target_rid.startswith("W-")
            and matching_model(target_rid, videos_by_id[vid_ref], words_doc)
        ):
            credited.add(target_rid)

    for step in draft.get("steps") or []:
        for block in step.get("blocks") or []:
            if not isinstance(block, dict) or block.get("kind") != "video":
                continue
            ref = block.get("ref")
            if not isinstance(ref, str) or ref not in cited_videos or ref not in videos_by_id:
                continue
            target = block.get("target_record")
            if isinstance(target, str):
                credit_from_clip(ref, target)
            else:
                models = videos_by_id[ref].get("models")
                model_words = models.get("words") if isinstance(models, dict) else None
                if isinstance(model_words, list):
                    for wid in model_words:
                        credit_from_clip(ref, wid)

    planned_acts = {
        act["id"]: act for act in lesson.get("activities") or [] if isinstance(act, dict) and isinstance(act.get("id"), str)
    }
    for act in draft.get("activities") or []:
        if not isinstance(act, dict):
            continue
        plan_act = planned_acts.get(act.get("id", "")) or {}
        typ = plan_act.get("type")
        declarations = plan_act.get("item_kinds") or []
        raw_items = act.get("items") or []
        choice_items = (
            [item for item in raw_items if isinstance(item, dict) and ("options" in item or "options_from" in item)]
            if typ in _OPTIONAL_CHOICE_ACTIVITIES
            else [item for item in raw_items if isinstance(item, dict)]
        )
        for idx, item in enumerate(choice_items):
            if item.get("kind") != "listening":
                continue
            if "options_from" in item and idx < len(declarations) and isinstance(declarations[idx], dict):
                decl = declarations[idx]
                target = decl.get("target_record")
                host = decl.get("host") or {}
                if isinstance(host, dict) and host.get("kind") == "video":
                    credit_from_clip(host.get("ref"), target)
                if decl.get("options_from") == "clips":
                    for clip_ref in decl.get("option_records") or []:
                        credit_from_clip(clip_ref, target)
            else:
                host = item.get("host") or {}
                if isinstance(host, dict) and host.get("kind") == "video":
                    credit_from_clip(host.get("ref"), item.get("target_record"))
    return credited


def ear_taught_coverage(
    draft: dict[str, Any] | None,
    lesson: dict[str, Any],
    pack: dict[str, Any] | None,
    words: dict[str, Any] | None,
    *,
    level: str | None,
    taught_letters: set[str] | None,
) -> tuple[set[str], set[tuple[str, str]]]:
    """Return (credited_word_ids, credited_core_forms) taught by ear during A1 letter acquisition.

    A word counts as taught by ear only when (1) level is A1 (or unspecified with an active letter
    inventory), (2) its printed text/lemma contains at least one Ukrainian letter outside
    ``taught_letters`` (so printing it is forbidden by the letter inventory), and (3) the draft
    presents it through a cited clip whose structured ``models.words`` names it, in a ``video``
    block or a bound ``listening`` item. Printed-form coverage stays required for every word whose
    letters are already taught and for all A2+ lessons.
    """
    if isinstance(level, str) and level.lower() != "a1":
        return set(), set()
    if taught_letters is None:
        return set(), set()
    clip_words = _ear_taught_clip_words(draft, lesson, pack, words)
    if not clip_words:
        return set(), set()
    word_map = {
        rec["id"]: rec for rec in (words or {}).get("words") or [] if isinstance(rec, dict) and isinstance(rec.get("id"), str)
    }
    vocab = (lesson.get("inventory") or {}).get("vocabulary") or {}
    credited_words: set[str] = set()
    credited_forms: set[tuple[str, str]] = set()

    for group in ("core", "recycled"):
        for item in vocab.get(group) or []:
            rid = item["evidence"] if isinstance(item, dict) else item
            if not isinstance(rid, str) or rid not in clip_words:
                continue
            record = word_map.get(rid)
            surface = printed(record) if record is not None else (item.get("lemma") if isinstance(item, dict) else None)
            if _has_untaught_letters(surface, taught_letters):
                credited_words.add(rid)

    for item in vocab.get("core") or []:
        if not isinstance(item, dict):
            continue
        rid = item.get("evidence")
        if not isinstance(rid, str) or rid not in credited_words:
            continue
        record = word_map.get(rid)
        for tag in item.get("forms") or []:
            if not isinstance(tag, str):
                continue
            if record is None:
                credited_forms.add((rid, tag))
            elif is_formula(record):
                if _has_untaught_letters(record.get("text"), taught_letters):
                    credited_forms.add((rid, tag))
            else:
                lemma = record.get("lemma")
                if (
                    isinstance(lemma, str)
                    and lemma
                    and _has_untaught_letters(lemma, taught_letters)
                    and any(
                        isinstance(f, dict)
                        and f.get("learner") is True
                        and f.get("tags") == tag
                        and f.get("form") == lemma
                        for f in record.get("forms") or []
                    )
                ):
                    credited_forms.add((rid, tag))

    return credited_words, credited_forms
