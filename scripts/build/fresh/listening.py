"""Listening models attested by locked pack records, never synthetic audio."""

from __future__ import annotations

import html
import re
from collections.abc import Iterator, Mapping, Sequence, Set
from dataclasses import dataclass
from typing import Any

from scripts.curriculum.evidence.pack import is_local_audio_url, load_schema
from scripts.curriculum.evidence.word_records import is_formula, printed
from scripts.curriculum.resolver.tokenize import lookup_form, tokenize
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


def clip_models_text(video: dict, text: Any, words: dict) -> bool:
    """Whether a clip's declared models say exactly this printed text (stress marks, case and punctuation aside)."""
    vid = video.get("id")
    models = video.get("models")
    if not isinstance(vid, str) or not isinstance(models, dict) or not isinstance(text, str):
        return False
    wanted = _print_tokens(text)
    for target in [*(models.get("words") or []), *(models.get("letters") or [])]:
        value, error = model_target(target, vid, {"videos": [video]}, words) if isinstance(target, str) else (None, "")
        if error is None and wanted and _print_tokens(str(value)) == wanted:
            return True
    return False


def comparison_clip(
    text: Any, lesson: dict[str, Any], videos_by_id: dict[str, Any], words: dict, *, closing_word: str | None = None,
) -> str | None:
    """Match ordinary rows locally. A closing comparison requires the exact cited word recording."""
    for cited in lesson.get("videos") or []:
        ref = cited.get("evidence") if isinstance(cited, dict) else None
        video = videos_by_id.get(ref) if isinstance(ref, str) else None
        if not isinstance(video, dict):
            continue
        if closing_word is not None:
            if (video.get("models") or {}).get("words") != [closing_word] or not is_adapt_audio(video):
                continue
        elif not is_local_audio_url(str(video.get("url") or "")):
            continue
        if clip_models_text(video, text, words):
            return ref
    return None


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
    # Standalone audio blocks never print the script.
    # A video or a quiz item does not opt a vocabulary record out of print.
    audio_pack = {"videos": [record for record in pack.get("videos", []) if is_adapt_audio(record)]}
    covered, _ = ear_taught_coverage(
        {"steps": draft["steps"]}, lesson, audio_pack, words, level="a1", taught_letters=set(letters)
    )
    return frozenset(covered)


def letter_carriers(
    draft: dict[str, Any], lesson: dict[str, Any], pack: dict[str, Any], words: dict[str, Any], letters: Set[str] | None
) -> tuple[frozenset[str], frozenset[str]]:
    """Return (word IDs, clip URLs) that belong only beside the letter they introduce.

    The carrier is an incidental word with untaught letters, heard in a letter recording that a step
    places. Vocabulary and Resources would play or print it again without the cue for the target sound.
    """
    vocabulary = (lesson.get("inventory") or {}).get("vocabulary") or {}
    listed = {
        group: {item["evidence"] if isinstance(item, dict) else item for item in vocabulary.get(group) or []}
        for group in ("core", "incidental", "recycled")
    }
    unreadable = {
        record["id"] for record in words.get("words") or []
        if record["id"] in listed["incidental"] - listed["core"] - listed["recycled"]
        and _has_untaught_letters(printed(record), None if letters is None else set(letters))
    }
    placed = {
        block.get("ref") for step in draft.get("steps") or [] for block in step.get("blocks") or []
        if block.get("kind") == "video"
    }
    word_ids: set[str] = set()
    urls: set[str] = set()
    for record in pack.get("videos") or []:
        models = record.get("models") or {}
        modelled = set(models.get("words") or [])
        if record["id"] in placed and models.get("letters") and modelled and modelled <= unreadable:
            word_ids |= modelled
            urls.add(record["url"])
    return frozenset(word_ids), frozenset(urls)


def ear_taught_clip_words(
    draft: dict[str, Any] | None,
    lesson: dict[str, Any],
    pack: dict[str, Any] | None,
    words: dict[str, Any] | None,
) -> set[str]:
    """Word IDs taught by ear through a cited clip whose models.words names them.

    The clip may be a video block, a bound listening item, or a clip bound to an observe practice row
    (the plan's row host, or the after-Check comparison clip that says a hostless row's example).
    """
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

    def credit_modeled_words(ref: Any) -> None:
        if not isinstance(ref, str) or ref not in cited_videos or ref not in videos_by_id:
            return
        models = videos_by_id[ref].get("models")
        model_words = models.get("words") if isinstance(models, dict) else None
        if isinstance(model_words, list):
            for wid in model_words:
                credit_from_clip(ref, wid)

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
                credit_modeled_words(ref)

    planned_acts = {
        act["id"]: act for act in lesson.get("activities") or [] if isinstance(act, dict) and isinstance(act.get("id"), str)
    }
    for act in draft.get("activities") or []:
        if not isinstance(act, dict):
            continue
        plan_act = planned_acts.get(act.get("id", "")) or {}
        typ = plan_act.get("type")
        rows = plan_act.get("practice")
        if typ == "observe" and isinstance(rows, list):
            examples = act.get("examples")
            for index, row in enumerate(rows):
                host = row.get("host") if isinstance(row, dict) else None
                if isinstance(host, dict) and host.get("kind") == "video":
                    credit_modeled_words(host.get("ref"))
                elif isinstance(examples, list) and index < len(examples):
                    credit_modeled_words(comparison_clip(examples[index], lesson, videos_by_id, words_doc))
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
    clip_words = ear_taught_clip_words(draft, lesson, pack, words)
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


LISTENING_TARGET_PRINTED = "listening_target_printed"
BLIND_PRACTICE_CREDIT_VISIBLE = "blind_practice_credit_visible"
SCORED_LISTENING_RESOURCE_TITLE = "scored_listening_resource_title"
DIALOGUE_AUDIO_LEAK = "dialogue_audio_leak"


def scored_listening_urls(
    lesson: dict[str, Any],
    pack: dict[str, Any],
    draft: Mapping[str, Any] | None = None,
    words: dict[str, Any] | None = None,
) -> set[str]:
    """Find the media whose label would answer a scored item, and every citation sharing their URLs.

    A clip is scored when a scored item on the page binds it:
    - the host of a practice row the plan does not mark as guided (a dictation);
    - every clip a choice item names, planned or declared in the draft: its host, its ``target_record``
      (a letter item derives its key from that clip's ``models.letters``) and its ``option_records``;
    - the after-Check comparison clip of a hostless practice row, matched on the draft's example;
    - a clip cited by a step that carries a recap or checkpoint ``task`` whose ``models.words`` name a word
      the step uses, since the task's answer may be that word.

    Record ids that name no pack video (words, letters, images) drop out of the URL lookup.
    """
    refs: set[str] = set()
    videos_by_id = {
        v["id"]: v for v in pack.get("videos") or [] if isinstance(v, dict) and isinstance(v.get("id"), str)
    }
    draft_activities = {
        act["id"]: act
        for act in (draft or {}).get("activities") or []
        if isinstance(act, dict) and isinstance(act.get("id"), str)
    }

    def add_host(row: dict[str, Any]) -> None:
        host = row.get("host") or {}
        if host.get("kind") == "video":
            refs.add(host["ref"])

    def add_item(item: dict[str, Any]) -> None:
        add_host(item)
        named = [item.get("target_record"), *(item.get("option_records") or [])]
        refs.update(ref for ref in named if isinstance(ref, str))

    for activity in lesson.get("activities") or []:
        examples = draft_activities.get(activity.get("id"), {}).get("examples")
        for index, row in enumerate(activity.get("practice") or []):
            if "host" not in row:
                if words is not None and isinstance(examples, list) and index < len(examples):
                    ref = comparison_clip(examples[index], lesson, videos_by_id, words)
                    if ref is not None:
                        refs.add(ref)
            elif row.get("guided") is not True:
                add_host(row)
        for item in activity.get("item_kinds") or []:
            add_item(item)

    for step in lesson.get("steps") or []:
        if not isinstance(step, dict) or "task" not in step:
            continue
        used = set((step.get("uses") or {}).get("vocabulary") or [])
        for ref in step.get("evidence") or []:
            models = (videos_by_id.get(ref) or {}).get("models") if isinstance(ref, str) else None
            if isinstance(models, dict) and used.intersection(models.get("words") or []):
                refs.add(ref)

    for activity in draft_activities.values():
        for item in activity.get("items") or []:
            if isinstance(item, dict):
                add_item(item)

    return {record["url"] for record in videos_by_id.values() if record["id"] in refs}

# `page_fields` locations: "<tab>, line <n>" for page text and "<tab>, line <n>, <Tag>.<path>" for props.
_PAGE_LOCATION = re.compile(r"^(?P<tab>.+?), line (?P<line>\d+)(?:, <(?P<tag>[^>]+)>\.(?P<path>.+))?$")
# A quiz prints every option of an item, so an option never singles out its key.
_QUIZ_CHOICE = re.compile(r"^questions\[\d+\]\.options\[\d+\]\.text$")
# Translate reveals standalone written keys only after Check.
_WRITTEN_TRANSLATION_KEY = re.compile(r"^questions\[\d+\]\.(?:answer|alternatives\[\d+\])$")
# These components show their feedback fields only once the learner has answered (site/src/components,
# packages/activity-kit). Any other component, such as WatchAndRepeat, prints them in view.
_ANSWER_FEEDBACK = re.compile(r"(?:^|\.)(?:explanation|option_why|optionWhy|why)(?:\[\d+\])?$")
_FEEDBACK_AFTER_ANSWER = frozenset(
    {
        "Anagram",
        "CountSyllables",
        "DivideWords",
        "ErrorCorrection",
        "FillIn",
        "GroupSort",
        "ImageToLetter",
        "MatchUp",
        "OddOneOut",
        "Order",
        "PickSyllables",
        "Quiz",
        "Select",
        "Translate",
        "TrueFalse",
        "Unjumble",
    }
)
_PRACTICE_MODEL = re.compile(r"^examples\[\d+\]$")
_PRINT_TOKEN = re.compile(r"[^\W_]+(?:['’ʼ][^\W_]+)*")
_STRESS_MARK = re.compile("[̀́]")


def _print_tokens(text: str) -> list[str]:
    # lookup_form folds the apostrophe variants the resolver treats as one spelling.
    plain = lookup_form(_STRESS_MARK.sub("", html.unescape(text)))
    return [token.casefold() for token in _PRINT_TOKEN.findall(plain)]


def _target_tokens(text: str) -> list[str]:
    # A letter row models one letter in both cases ("О о"); printing either shape gives it away.
    tokens = _print_tokens(text)
    return tokens[:1] if len(set(tokens)) == 1 else tokens


def _prints(text: str, target: list[str]) -> bool:
    tokens = _print_tokens(text)
    return bool(target) and any(tokens[i : i + len(target)] == target for i in range(len(tokens) - len(target) + 1))


READING_ANSWER_EXPOSED = "a1_trial_reading_answer_exposed"


@dataclass(frozen=True)
class ClosingReading:
    words: frozenset[str] = frozenset()
    word_ids: frozenset[str] = frozenset()
    glosses: frozenset[str] = frozenset()
    urls: frozenset[str] = frozenset()
    source_urls: frozenset[str] = frozenset()


def _reading_tokens(text: str) -> list[str]:
    plain = _STRESS_MARK.sub("", html.unescape(text))
    return [token.lookup.casefold() for token in tokenize(plain)]


def closing_reading(lesson: dict, pack: dict, words: dict, text: Sequence[str]) -> ClosingReading:
    """Find spellings and recording URLs reserved for the trial's own closing read."""
    groups = [_reading_tokens(part) for line in text for part in re.split(r" / |[.!?…]", line)]
    read = {token for group in groups for token in group if _CYRILLIC_CHAR_RE.search(token)}
    if not read:
        return ClosingReading()
    phrases = [f" {' '.join(group)} " for group in groups]
    vocabulary = (lesson.get("inventory") or {}).get("vocabulary") or {}
    core = {item["evidence"] for item in vocabulary.get("core") or []}
    listed = {item["evidence"] if isinstance(item, dict) else item
              for group in ("incidental", "recycled") for item in vocabulary.get(group) or []}
    word_ids: set[str] = set()
    glosses: set[str] = set()
    taught_glosses: set[str] = set()
    headwords: set[str] = set()
    taught: set[str] = set()
    for record in words.get("words") or []:
        head = _reading_tokens(printed(record) or "")
        spellings = {head[0]} if len(head) == 1 else set()
        if len(head) > 1 and is_formula(record):
            phrase = f" {' '.join(head)} "
            if any(phrase in line for line in phrases):
                spellings.update(head)
        for form in record.get("forms") or []:
            tokens = _reading_tokens(form.get("form") or "")
            if len(tokens) == 1:
                spellings.add(tokens[0])
        wid = record["id"]
        if wid in core:
            taught.update(spellings)
            if gloss := record.get("gloss_en"):
                taught_glosses.add(" ".join(_reading_tokens(gloss)))
        elif read & spellings:
            word_ids.add(wid)
            if wid in listed:
                headwords.update(head)
                if gloss := record.get("gloss_en"):
                    glosses.add(" ".join(_reading_tokens(gloss)))
    urls = {
        video["url"] for video in pack.get("videos") or []
        if word_ids.intersection((video.get("models") or {}).get("words") or [])
    }
    # Shared episode pages also credit teaching clips. Reserve only the reading's own source pages.
    sources: set[str] = set()
    shared: set[str] = set()
    for video in pack.get("videos") or []:
        if source := (video.get("audio_source") or {}).get("url"):
            (sources if video.get("url") in urls else shared).add(source)
    return ClosingReading(
        frozenset((read | headwords) - taught), frozenset(word_ids), frozenset(glosses - taught_glosses), frozenset(urls),
        frozenset(sources - shared),
    )


@dataclass(frozen=True)
class ListeningTargetLeak:
    """A scored listening, dictation, or unaided-reading answer exposed before the learner's first try."""

    activity: str
    item: str
    target: str
    location: str
    text: str
    layer: str
    code: str = LISTENING_TARGET_PRINTED

    def reason(self, lesson: str) -> str:
        shown = self.text if len(self.text) <= 120 else self.text[:117] + "..."
        if self.code == BLIND_PRACTICE_CREDIT_VISIBLE:
            return (
                f"{self.code}: {lesson}, activity {self.activity} {self.item}: "
                f"the clip credit at {self.location} ({shown!r}) is visible before Check. "
                "Only plan-marked guided rows may show a credit before Check."
            )
        if self.code == READING_ANSWER_EXPOSED:
            return (
                f"{self.code}: {lesson}, activity {self.activity} {self.item}: "
                f"answer support at {self.location} ({shown!r}) is visible or playable before the first try. "
                "Keep answer support out of unaided reading."
            )
        if self.code == DIALOGUE_AUDIO_LEAK:
            return (
                f"{self.code}: {lesson}, activity {self.activity} {self.item}: "
                f"dialogue audio at {self.location} ({shown!r}) exposes a scored recording before Check or first try. "
                "Keep a scored line silent until after the learner's first try."
            )
        return (
            f"{LISTENING_TARGET_PRINTED}: {lesson}, activity {self.activity} {self.item}: its answer {self.target!r} "
            f"is printed at {self.location} ({shown!r}), so a learner can answer it without listening. "
            "Print a scored listening answer only behind the practice Check or among the quiz options."
        )


def _inferred_dictation_rows(tag: str, props: Mapping[str, Any]) -> list[int]:
    if tag != "Observe":
        return []
    rows: list[int] = []
    for index, row in enumerate(props.get("practice") or []):
        if not isinstance(row, dict) or row.get("guided") is True or row.get("afterCheck") is True:
            continue
        if row.get("audio") or (row.get("host") or {}).get("kind") == "video":
            rows.append(index)
    return rows


def _inferred_listening_items(
    props: Mapping[str, Any], draft_activity: Mapping[str, Any] | None
) -> list[int]:
    indices: set[int] = set()
    for index, question in enumerate(props.get("questions") or []):
        if not isinstance(question, dict):
            continue
        host = question.get("host")
        if isinstance(host, dict) and (host.get("kind") in {"video", "audio"} or host.get("audioUrl") or host.get("url")):
            indices.add(index)
    if isinstance(draft_activity, Mapping):
        for index, item in enumerate(draft_activity.get("items") or []):
            if isinstance(item, Mapping) and item.get("kind") == "listening":
                indices.add(index)
    return sorted(indices)


def _unaided_reading_exposure(
    activity_id: str,
    activity: Mapping[str, Any],
    tab: str,
    line: int,
    tag: str,
    props: Mapping[str, Any],
) -> ListeningTargetLeak | None:
    """Refuse playable recordings or visible translations before Check on an unaided reading task."""
    if not activity.get("learner_reads") and not props.get("learner_reads"):
        return None
    top_audio = props.get("audio") or props.get("host")
    if (
        isinstance(top_audio, dict)
        and top_audio.get("afterCheck") is not True
        and (top_audio.get("kind") in {"video", "audio"} or top_audio.get("url") or top_audio.get("audioUrl"))
    ):
        return ListeningTargetLeak(
            activity_id,
            "unaided reading",
            str(top_audio.get("label") or top_audio.get("url") or "audio"),
            f"{tab}, line {line}, <{tag}>.audio",
            str(top_audio.get("label") or top_audio.get("url") or "playable audio"),
            "writer",
            READING_ANSWER_EXPOSED,
        )
    for key in ("translation_en", "translation", "en"):
        shown = props.get(key)
        if isinstance(shown, str) and shown.strip():
            return ListeningTargetLeak(
                activity_id,
                "unaided reading",
                shown,
                f"{tab}, line {line}, <{tag}>.{key}",
                shown,
                "writer",
                READING_ANSWER_EXPOSED,
            )
    for list_key in ("questions", "items"):
        for item_idx, item in enumerate(props.get(list_key) or []):
            if not isinstance(item, dict):
                continue
            for audio_key in ("audio", "host"):
                media = item.get(audio_key)
                if (
                    isinstance(media, dict)
                    and media.get("afterCheck") is not True
                    and (media.get("kind") in {"video", "audio"} or media.get("url") or media.get("audioUrl"))
                ):
                    return ListeningTargetLeak(
                        activity_id,
                        f"reading item {item_idx + 1}",
                        str(media.get("label") or media.get("url") or "audio"),
                        f"{tab}, line {line}, <{tag}>.{list_key}[{item_idx}].{audio_key}",
                        str(media.get("label") or media.get("url") or "playable audio"),
                        "writer",
                        READING_ANSWER_EXPOSED,
                    )
            for media_idx, opt_media in enumerate(item.get("option_media") or []):
                if (
                    isinstance(opt_media, dict)
                    and opt_media.get("kind") == "audio"
                    and opt_media.get("afterCheck") is not True
                ):
                    return ListeningTargetLeak(
                        activity_id,
                        f"reading item {item_idx + 1}",
                        str(opt_media.get("label") or "audio"),
                        f"{tab}, line {line}, <{tag}>.{list_key}[{item_idx}].option_media[{media_idx}]",
                        str(opt_media.get("label") or "playable audio"),
                        "writer",
                        READING_ANSWER_EXPOSED,
                    )
            for tr_key in ("translation_en", "translation", "en"):
                shown = item.get(tr_key)
                if isinstance(shown, str) and shown.strip():
                    return ListeningTargetLeak(
                        activity_id,
                        f"reading item {item_idx + 1}",
                        shown,
                        f"{tab}, line {line}, <{tag}>.{list_key}[{item_idx}].{tr_key}",
                        shown,
                        "writer",
                        READING_ANSWER_EXPOSED,
                    )
    return None


def _dialogue_audio_lines(mdx: str) -> list[tuple[str, int, int, str, str]]:
    """Return ``(tab, line, exchange_index, audio_url, text)`` for every playable DialogueBox line in ``mdx``."""
    from scripts.build.fresh.learner_record_ids import _IMPORTS, _TAG, component_props_from_jsx
    from scripts.generate_mdx.core import parse_frontmatter

    _frontmatter, body = parse_frontmatter(mdx)
    first_line = mdx.count("\n", 0, len(mdx) - len(body)) + 1
    imports = _IMPORTS.match(body)
    start = imports.end() if imports else 0
    line = first_line + body.count("\n", 0, start)
    tab = "page"
    found: list[tuple[str, int, int, str, str]] = []
    for match in _TAG.finditer(body, start):
        line += body[start : match.start()].count("\n")
        tag = match["tag"]
        if tag == "TabItem":
            tab = "page" if match["closing"] else str(component_props_from_jsx(match[0]).get("label") or "tab")
        elif tag == "DialogueBox" and not match["closing"]:
            props = component_props_from_jsx(match[0])
            for idx, exchange in enumerate(props.get("exchanges") or []):
                if not isinstance(exchange, dict):
                    continue
                audio_url = exchange.get("audioUrl")
                if isinstance(audio_url, str) and audio_url.strip():
                    found.append((tab, line, idx, audio_url.strip(), str(exchange.get("text") or "")))
        line += match[0].count("\n")
        start = match.end()
    return found


def _media_urls(value: Any) -> Iterator[str]:
    if isinstance(value, dict):
        for key, child in value.items():
            if key in {"src", "href", "url", "audioUrl", "audioSourceUrl", "sourceUrl"} and isinstance(child, str):
                yield child
            else:
                yield from _media_urls(child)
    elif isinstance(value, list):
        for child in value:
            yield from _media_urls(child)


def printed_closing_reading_answer(mdx: str, reading: ClosingReading) -> ListeningTargetLeak | None:
    """Check the emitted page with the mapped recap print and credit already masked."""
    from scripts.build.fresh.learner_record_ids import _TAG, component_props_from_jsx, page_fields

    # Only the closing Check hides this whole set of examples. An ordinary Observe,
    # or the instruction/prompt of any practice, is still inspected.
    hidden_models: set[int] = set()
    for match in _TAG.finditer(mdx):
        if match["tag"] != "Observe" or match["closing"]:
            continue
        props = component_props_from_jsx(match[0])
        rows = props.get("practice")
        if (
            isinstance(rows, list) and rows and len(rows) == len(props.get("examples") or [])
            and all(isinstance(row, dict) and row.get("closingRead") is True and row.get("afterCheck") is True
                    for row in rows)
            and (rows[0].get("audio") or {}).get("src") in reading.urls
        ):
            hidden_models.add(mdx.count("\n", 0, match.start()) + 1)

    for location, text in page_fields(mdx, lesson_content_only=True):
        field = _PAGE_LOCATION.fullmatch(location)
        path = field["path"] if field else None
        tag = field["tag"] if field else None
        if path and (
            (tag in _FEEDBACK_AFTER_ANSWER and _ANSWER_FEEDBACK.search(path))
            or (tag == "Translate" and _WRITTEN_TRANSLATION_KEY.fullmatch(path))
            or (tag == "Observe" and _PRACTICE_MODEL.fullmatch(path) and field and int(field["line"]) in hidden_models)
        ):
            continue
        tokens = _reading_tokens(text)
        target = next((token for token in tokens if token in reading.words), None)
        meaning = f" {' '.join(tokens)} "
        if not target and any(f" {gloss} " in meaning for gloss in reading.glosses if gloss):
            target = text
        if target:
            return ListeningTargetLeak("recap", "closing read", target, location, text, "writer", READING_ANSWER_EXPOSED)

    if not reading.urls:
        return None
    tab = "page"
    start = 0
    targets = re.compile("(?:" + "|".join(re.escape(url) for url in sorted(reading.urls | reading.source_urls)) + r")(?=$|[\s\"')#<>])")
    for match in _TAG.finditer(mdx):
        if audio := targets.search(html.unescape(mdx[start:match.start()])):
            return ListeningTargetLeak("recap", "closing read", audio[0], tab, "visible audio link",
                                       "writer", READING_ANSWER_EXPOSED)
        if match["tag"] == "TabItem":
            tab = "page" if match["closing"] else str(component_props_from_jsx(match[0]).get("label", "tab"))
        elif match["tag"] and not match["closing"]:
            props = component_props_from_jsx(match[0])
            if match["tag"] == "Observe" and mdx.count("\n", 0, match.start()) + 1 in hidden_models:
                # A separate activity's Check is not the closing attempt.
                props.pop("practice")
            if url := next((url for url in _media_urls(props) if targets.match(url)), None):
                return ListeningTargetLeak("recap", "closing read", url, tab, "playable link or audio",
                                           "writer", READING_ANSWER_EXPOSED)
        start = match.end()
    return None


def printed_listening_target(
    mdx: str,
    lesson: dict[str, Any],
    activity_jsx: Mapping[str, Sequence[str]],
    *,
    scored_urls: Set[str] | None = None,
    all_tabs: bool = False,
    include_unlisted: bool = False,
    draft: Mapping[str, Any] | None = None,
) -> ListeningTargetLeak | None:
    """Return the first scored listening or dictation answer the rendered page prints or plays in view.

    A clip-backed practice row is a dictation by default. Its model is the answer, hidden until
    Check, and nothing else on the same tab (or any tab when ``all_tabs=True``) may print it.
    The plan may explicitly mark a row as guided practice, so it has no answer to protect. Only
    guided rows may show their credit before Check; an after-Check comparison clip and its credit
    appear only with the model. A listening quiz item prints its key among its options, so only its
    own question and player label (and instruction when ``all_tabs=True``) are checked.
    A dialogue line with playable audio must never expose a scored recording or dictation target before
    Check or the learner's first try on any tab. When ``include_unlisted=True``, activities rendered
    in ``activity_jsx`` that are not named in ``lesson["activities"]`` (such as trial writer-added
    activities) are checked too. ``activity_jsx`` maps each activity id to its component JSX as it
    stands in ``mdx``.
    """
    # Imported here: the page reader pulls in the MDX generator, which imports this module's users.
    from scripts.build.fresh.learner_record_ids import component_props_from_jsx, page_fields

    fields: list[tuple[str, int, str | None, str | None, str, str]] = []
    for location, text in page_fields(mdx, lesson_content_only=True):
        if match := _PAGE_LOCATION.match(location):
            fields.append((match["tab"], int(match["line"]), match["tag"], match["path"], location, text))
    tab_at = {line: tab for tab, line, _tag, _path, _location, _text in fields}
    dialogue_audio = _dialogue_audio_lines(mdx)

    placed: dict[str, tuple[int, str, dict[str, Any]]] = {}
    for activity_id, blocks in activity_jsx.items():
        for jsx in blocks:
            start = mdx.find(jsx)
            opening = re.search(r"^<([A-Za-z][\w.]*)", jsx, re.MULTILINE)
            if start >= 0 and opening is not None:
                line = mdx.count("\n", 0, start + opening.start()) + 1
                placed.setdefault(activity_id, (line, opening[1], component_props_from_jsx(jsx)))
    practice_lines = {line for line, _tag, props in placed.values() if "practice" in props}
    hidden_credits = {
        (line, f"practice[{index}].audio.credit.text")
        for line, tag, props in placed.values()
        if tag == "Observe"
        for index, row in enumerate(props.get("practice") or [])
        if isinstance(row, dict) and (row.get("guided") is not True or row.get("afterCheck") is True)
    }

    draft_acts_by_id: dict[str, Mapping[str, Any]] = {}
    if isinstance(draft, Mapping):
        for act in draft.get("activities") or []:
            if isinstance(act, Mapping) and act.get("id") is not None:
                draft_acts_by_id[str(act["id"])] = act

    activities_to_check: list[dict[str, Any]] = [
        act for act in (lesson.get("activities") or []) if isinstance(act, dict)
    ]
    if include_unlisted:
        known_ids = {str(act.get("id")) for act in activities_to_check}
        for activity_id in placed:
            if activity_id not in known_ids:
                activities_to_check.append({"id": activity_id})

    for activity in activities_to_check:
        activity_id = str(activity.get("id"))
        rows = [
            index
            for index, row in enumerate(activity.get("practice") or [])
            if isinstance(row, dict) and row.get("guided") is not True and (row.get("host") or {}).get("kind") == "video"
        ]
        items = [
            index
            for index, kind in enumerate(activity.get("item_kinds") or [])
            if isinstance(kind, dict) and kind.get("kind") == "listening"
        ]
        if include_unlisted and activity_id in placed:
            _line, _tag, _props = placed[activity_id]
            rows = sorted(set(rows) | set(_inferred_dictation_rows(_tag, _props)))
            items = sorted(set(items) | set(_inferred_listening_items(_props, draft_acts_by_id.get(activity_id))))
        check_reading = all_tabs and activity_id in placed and bool(
            activity.get("learner_reads") or placed[activity_id][2].get("learner_reads")
        )
        if rows or items:
            if activity_id not in placed or placed[activity_id][0] not in tab_at:
                raise ValueError(f"{LISTENING_TARGET_PRINTED}: scored activity {activity_id} is not located on the page")
        elif not check_reading and (not dialogue_audio or activity_id not in placed):
            continue
        line, tag, props = placed[activity_id]
        tab = tab_at.get(line, "page")

        if check_reading and (
            reading_leak := _unaided_reading_exposure(activity_id, activity, tab, line, tag, props)
        ):
            return reading_leak

        examples = props.get("examples") or []
        practice = props.get("practice") or []
        for row in rows:
            if row >= len(examples):
                raise ValueError(f"{LISTENING_TARGET_PRINTED}: activity {activity_id} row {row + 1} has no model")
            target = str(examples[row])
            row_audio: str | None = None
            if tag == "Observe" and row < len(practice) and isinstance(practice[row], dict):
                emitted = practice[row]
                row_audio = (emitted.get("audio") or {}).get("src")
                credit = (emitted.get("audio") or {}).get("credit")
                if emitted.get("guided") is True and credit:
                    return ListeningTargetLeak(
                        activity_id,
                        f"dictation row {row + 1}",
                        target,
                        f"{tab}, line {line}, <{tag}>.practice[{row}].audio.credit.text",
                        credit["text"],
                        "engine",
                        BLIND_PRACTICE_CREDIT_VISIBLE,
                    )
            needle = _target_tokens(target)
            for field_tab, field_line, field_tag, path, location, text in fields:
                if (not all_tabs and field_tab != tab) or not _prints(text, needle):
                    continue
                if path and (
                    (field_line, path) in hidden_credits
                    or _QUIZ_CHOICE.match(path)
                    or (field_tag == "Translate" and _WRITTEN_TRANSLATION_KEY.fullmatch(path))
                    or (field_tag in _FEEDBACK_AFTER_ANSWER and _ANSWER_FEEDBACK.search(path))
                ):
                    continue
                if path and _PRACTICE_MODEL.match(path) and field_line in practice_lines:
                    continue
                # The activity's own model printed in view means the renderer dropped its Check.
                layer = "engine" if field_line == line and path and _PRACTICE_MODEL.match(path) else "writer"
                return ListeningTargetLeak(activity_id, f"dictation row {row + 1}", target, location, text, layer)
            for d_tab, d_line, d_idx, d_audio, d_text in dialogue_audio:
                if (row_audio and d_audio == row_audio) or _prints(d_text, needle):
                    return ListeningTargetLeak(
                        activity_id,
                        f"dictation row {row + 1}",
                        target,
                        f"{d_tab}, line {d_line}, <DialogueBox>.exchanges[{d_idx}].audioUrl",
                        d_text or d_audio,
                        "writer",
                        DIALOGUE_AUDIO_LEAK,
                    )

        if dialogue_audio and tag == "Observe":
            for row, emitted in enumerate(practice):
                if not isinstance(emitted, dict) or emitted.get("afterCheck") is not True:
                    continue
                # A guided sound cue may replay a teaching line. The first row is always the
                # comparison itself, and the page-wide scored URL check still covers every row.
                planned = activity.get("practice") or []
                if (row > 0 and emitted.get("closingRead") is True and emitted.get("guided") is True
                        and row < len(planned) and planned[row].get("guided") is True and planned[row].get("host")):
                    continue
                row_audio = (emitted.get("audio") or {}).get("src")
                if not isinstance(row_audio, str) or not row_audio:
                    continue
                row_target = str(examples[row]) if row < len(examples) else row_audio
                for d_tab, d_line, d_idx, d_audio, d_text in dialogue_audio:
                    if d_audio == row_audio:
                        return ListeningTargetLeak(
                            activity_id,
                            f"practice row {row + 1}",
                            row_target,
                            f"{d_tab}, line {d_line}, <DialogueBox>.exchanges[{d_idx}].audioUrl",
                            d_text or d_audio,
                            "writer",
                            DIALOGUE_AUDIO_LEAK,
                        )

        questions = props.get("questions") or []
        for item in items:
            if item >= len(questions) or not isinstance(questions[item], dict):
                raise ValueError(f"{LISTENING_TARGET_PRINTED}: activity {activity_id} item {item + 1} is not rendered")
            question = questions[item]
            media = question.get("option_media") or []
            for index, option in enumerate(question.get("options") or []):
                if not (isinstance(option, dict) and option.get("correct")):
                    continue
                if index < len(media) and isinstance(media[index], dict) and media[index].get("kind") == "audio":
                    continue  # The key is a clip; its option label names no answer.
                target = str(option.get("text") or "")
                checked_fields: list[tuple[str, Any]] = [
                    (f"questions[{item}].question", question.get("question")),
                    (f"questions[{item}].host.label", (question.get("host") or {}).get("label")),
                ]
                if all_tabs:
                    checked_fields.append(("instruction", props.get("instruction")))
                for path, shown in checked_fields:
                    if isinstance(shown, str) and _prints(shown, _target_tokens(target)):
                        location = f"{tab}, line {line}, <{tag}>.{path}"
                        return ListeningTargetLeak(
                            activity_id, f"listening item {item + 1}", target, location, shown, "writer"
                        )

        if dialogue_audio and tag == "Quiz":
            for q_idx, question in enumerate(questions):
                if not isinstance(question, dict):
                    continue
                q_urls: set[str] = set()
                host = question.get("host")
                if isinstance(host, dict) and host.get("kind") in {"video", "audio"} and isinstance(host.get("url"), str):
                    q_urls.add(host["url"])
                for media_entry in question.get("option_media") or []:
                    if (
                        isinstance(media_entry, dict)
                        and media_entry.get("kind") == "audio"
                        and isinstance(media_entry.get("src"), str)
                    ):
                        q_urls.add(media_entry["src"])
                if not q_urls:
                    continue
                key_target = next(
                    (
                        str(opt.get("text") or "")
                        for opt in (question.get("options") or [])
                        if isinstance(opt, dict) and opt.get("correct")
                    ),
                    next(iter(sorted(q_urls))),
                )
                for d_tab, d_line, d_idx, d_audio, d_text in dialogue_audio:
                    if d_audio in q_urls:
                        return ListeningTargetLeak(
                            activity_id,
                            f"listening item {q_idx + 1}",
                            key_target,
                            f"{d_tab}, line {d_line}, <DialogueBox>.exchanges[{d_idx}].audioUrl",
                            d_text or d_audio,
                            "writer",
                            DIALOGUE_AUDIO_LEAK,
                        )

    if dialogue_audio and scored_urls:
        for d_tab, d_line, d_idx, d_audio, d_text in dialogue_audio:
            if d_audio in scored_urls:
                return ListeningTargetLeak(
                    "scored",
                    "scored clip",
                    d_audio,
                    f"{d_tab}, line {d_line}, <DialogueBox>.exchanges[{d_idx}].audioUrl",
                    d_text or d_audio,
                    "writer",
                    DIALOGUE_AUDIO_LEAK,
                )
    return None
