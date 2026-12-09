"""Resolve A1 choices from the reviewed plan and its locked records."""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from typing import Any, TypeGuard

from scripts.build.fresh.draft_schema import FRESH_CONSTRAINTS_NAME, load_fresh_constraints
from scripts.build.fresh.gen_draft_schemas import SCHEMAS_DIR
from scripts.build.fresh.listening import (
    LETTER_SOUNDS,
    choice_error,
    clip_models_text,
    is_adapt_audio,
    matching_model,
    model_target,
)
from scripts.build.fresh.path_guard import checked_path
from scripts.curriculum.evidence.word_records import is_formula
from scripts.curriculum.resolver.tokenize import lookup_form
from scripts.curriculum.validate.scope import CYRILLIC_LETTER_CLASS

CONSTRAINTS_PATH = SCHEMAS_DIR / FRESH_CONSTRAINTS_NAME
# Use the same alphabet and vowel inventory as the fresh syllable rules.
VOWELS = frozenset(
    load_fresh_constraints(str(SCHEMAS_DIR))["by_type"]["count-syllables-a1"]["correct_equals_vowel_count"]
)
_UKRAINIAN_LETTER = re.compile(f"[{CYRILLIC_LETTER_CLASS}]")
_RUSSIAN_ONLY_LETTER = re.compile(r"[ЫыЭэЪъЁё]")
_LATIN_LETTER = re.compile(r"[A-Za-z]")
# Same-origin whole-clip and image paths, as in the pack media contract (#13687).
_AUDIO_PATH = re.compile(r"/(?:[A-Za-z0-9_.-]+/)*[A-Za-z0-9_.-]+\.(?:mp3|ogg|oga|opus|wav|m4a)", re.IGNORECASE)
_IMAGE_FILE = re.compile(r"site/public/(?:[A-Za-z0-9_-][A-Za-z0-9_.-]*/)*[A-Za-z0-9_.-]+\.(?:png|jpe?g|webp|svg)")
_RECORD_ITEM_FIELDS = frozenset({"kind", "options_from", "question", "explanation", "option_why"})
# Computed numeric options. A plan may declare `option_range: N` on each of them
# so that one drill offers 1..N everywhere instead of a count derived from the key.
NUMERIC_SOURCES = frozenset({"beats", "syllable-numbers", "syllable-counts"})
OPTION_RANGE_MAX = 9
REQUIRED_CHOICE_ACTIVITIES = frozenset({"quiz", "fill-in", "true-false", "image-to-letter", "odd-one-out"})
OPTIONAL_CHOICE_ACTIVITIES = frozenset({"error-correction", "translate"})
CHOICE_ACTIVITIES = REQUIRED_CHOICE_ACTIVITIES | OPTIONAL_CHOICE_ACTIVITIES


class ChoiceError(ValueError):
    """A stable reason for an unrepresentable or unbound choice.

    ``str()`` is the stable code. ``layer`` names who must act (the pack by default); ``detail`` says why.
    """

    layer = "pack"

    def __init__(self, code: str, detail: str = "could not bind a planned choice") -> None:
        super().__init__(code)
        self.code = code
        self.detail = detail


class PracticeCountMismatch(ChoiceError):
    """A valid plan and draft disagree on an observe activity's rows: the writer must supply one example per row."""

    layer = "writer"

    def __init__(self, activity: str, planned: int, drafted: int) -> None:
        super().__init__(
            "practice_count_mismatch",
            f"activity {activity} plans {planned} practice row(s) but the draft has {drafted} example(s)",
        )
        self.activity = activity
        self.planned = planned
        self.drafted = drafted


class PracticeCompareError(ChoiceError):
    """A draft's after-Check comparison clips do not bind to the plan's practice rows: the writer must fix them."""

    layer = "writer"

    def __init__(self, code: str, activity: str, row: int | None, detail: str) -> None:
        super().__init__(code, f"activity {activity}" + (f" row {row + 1}" if row is not None else "") + f": {detail}")
        self.activity = activity
        self.row = row


def source_kinds(activity_type: str, source: str) -> frozenset[str]:
    rule = load_fresh_constraints(str(SCHEMAS_DIR))["by_type"].get(f"{activity_type}-a1", {})
    kinds = rule.get("record_option_sources", {}).get(source)
    if isinstance(kinds, str):
        return frozenset({kinds})
    if isinstance(kinds, list) and all(isinstance(kind, str) for kind in kinds):
        return frozenset(kinds)
    return frozenset()


def source_kind(activity_type: str, source: str) -> str | None:
    kinds = source_kinds(activity_type, source)
    return next(iter(kinds)) if len(kinds) == 1 else None


def citations(lesson: dict[str, Any]) -> set[str]:
    """The authentications already required by the lesson prompt and plan validator."""
    from scripts.curriculum.validate.validate import lesson_citations

    return {ref for _, ref in lesson_citations(lesson)}


def is_ukrainian_text(value: object) -> bool:
    """Whether a comprehension host carries Ukrainian text rather than English prose or Russian script (R3)."""
    if not isinstance(value, str) or _RUSSIAN_ONLY_LETTER.search(value):
        return False
    cyrillic = len(_UKRAINIAN_LETTER.findall(value))
    return cyrillic > 0 and cyrillic > len(_LATIN_LETTER.findall(value))


def _english(value: object) -> TypeGuard[str]:
    # Contract 2 judges the English wording. Here require Latin text and
    # exclude other scripts and inline markup from fixed options and facts.
    return (
        isinstance(value, str)
        and bool(re.search(r"[A-Za-z]", value))
        and not any(ch.isalpha() and "LATIN" not in unicodedata.name(ch, "") for ch in value)
        and not any(mark in value for mark in ("{{", "}}", "<", ">"))
    )


def _word_form(record: dict, tags: str | None) -> tuple[str, str | None]:
    candidates = {
        (
            form["form"],
            form["stressed"]
            if isinstance(form.get("stressed"), str) and form.get("stress_source") not in (None, "pending")
            else None,
        )
        for form in record.get("forms") or []
        if form.get("learner") is True
        and isinstance(form.get("form"), str)
        and (form.get("tags") == tags if tags else form["form"] == record.get("lemma"))
    }
    texts = {form for form, _ in candidates}
    if len(texts) != 1 or not next(iter(texts)):
        raise ChoiceError("choice_word_form_unavailable")
    stresses = {value for _, value in candidates if value}
    return next(iter(texts)), next(iter(stresses)) if len(stresses) == 1 else None


def _image_media(record: dict) -> dict:
    file = record.get("file") or ""
    if (
        not isinstance(file, str)
        or not _IMAGE_FILE.fullmatch(file)
        or not all(
            isinstance(record.get(key), str) and record[key].strip()
            for key in ("alt_en", "author", "owner", "license", "license_url")
        )
        or not record["license_url"].startswith("https://")
    ):
        raise ChoiceError("choice_image_unavailable")
    credit = f"{record['author']}, {record['owner']} ({record['license']})"
    if record.get("adapted") and record.get("adaptation"):
        credit += f"; adapted: {record['adaptation']}"
    return {
        "kind": "image",
        "src": file.removeprefix("site/public"),
        "alt": record["alt_en"],
        "credit": credit,
        "credit_url": record["license_url"],
    }


def _audio_media(record: dict, repo_root: Path | None) -> dict:
    url = record.get("url") or ""
    if not isinstance(url, str) or not _AUDIO_PATH.fullmatch(url) or {".", ".."}.intersection(url.split("/")):
        raise ChoiceError("choice_clip_requires_local_audio")
    if repo_root is not None:
        try:
            file = checked_path(repo_root, "site/public" + url, "site/public")
        except OSError, RuntimeError, ValueError:
            raise ChoiceError("choice_clip_requires_local_audio") from None
        if not file.is_file():
            raise ChoiceError("choice_clip_file_unavailable")
    return {"kind": "audio", "src": url}


@dataclass(frozen=True)
class ChoiceOption:
    text: str
    ref: str
    record_kind: str
    media: dict | None = None
    stressed_text: str | None = None


@dataclass(frozen=True)
class ResolvedChoice:
    options: tuple[ChoiceOption, ...]
    key: int
    host: dict | None = None
    image: dict | None = None
    prompt_form: str | None = None


class ChoiceRecords:
    """One lesson's certified option sources, shared by plan-validate and the writer gates."""

    def __init__(
        self,
        lesson: dict,
        pack: dict,
        words: dict,
        *,
        repo_root: Path | None = None,
        known_letters: Iterable[str] | None = None,
    ):
        self.lesson = lesson
        self.pack = pack
        self.words = words
        self.repo_root = repo_root
        self.cited = citations(lesson)
        self.word_records: dict[str, dict] = {word["id"]: word for word in words.get("words") or []}
        self.videos: dict[str, dict] = {video["id"]: video for video in pack.get("videos") or []}
        self.video_refs = {video["evidence"] for video in lesson.get("videos") or []}
        self.images = {image["id"]: image for image in pack.get("images") or []}
        self.texts = {record["id"]: record for record in pack.get("texts") or []}
        self.steps = {step["id"]: step for step in lesson.get("steps") or []}
        self.letters = {
            letter.casefold(): letter
            for letter in ((lesson.get("inventory") or {}).get("phonetics") or {}).get("letters") or []
        }
        for letter in known_letters or ():
            if isinstance(letter, str) and letter:
                self.letters.setdefault(letter.casefold(), letter.upper() if len(letter) == 1 else letter)

    def word(self, ref: str | None, *, cited: bool = True) -> dict:
        if ref is None or ref not in self.word_records or (cited and ref not in self.cited):
            raise ChoiceError("choice_word_not_cited")
        return self.word_records[ref]

    def video(self, ref: str | None) -> dict:
        if ref is None or ref not in self.video_refs or ref not in self.videos:
            raise ChoiceError("choice_video_not_cited")
        record = self.videos[ref]
        models = record.get("models")
        if not isinstance(models, dict) or not (models.get("words") or models.get("letters")):
            raise ChoiceError("listening_model_undeclared")
        for field in ("words", "letters"):
            values = models.get(field, [])
            if not isinstance(values, list) or not all(isinstance(value, str) for value in values):
                raise ChoiceError("listening_model_invalid")
        return record

    def video_host(self, host: dict, target: str | None) -> dict:
        if host.get("kind") != "video":
            raise ChoiceError("listening_host_ineligible")
        video = self.video(host.get("ref"))
        if not matching_model(target, video, self.words):
            _, error = model_target(target, video["id"], self.pack, self.words)
            raise ChoiceError(error or "listening_model_unverified")
        return host

    def practice_clip(self, host: Any) -> dict:
        """The in-place clip of one practice item: a cited, playable, locally served pack audio record."""
        if not isinstance(host, dict) or host.keys() - {"kind", "ref"} or host.get("kind") != "video":
            raise ChoiceError("practice_host_ineligible")
        record = self.video(host.get("ref"))
        if not is_adapt_audio(record):
            raise ChoiceError("practice_clip_requires_audio")
        return {**_audio_media(record, self.repo_root), "ref": record["id"]}

    def practice_plan(self, activity: dict) -> list[dict] | None:
        """Resolve a planned observe activity's optional `practice` list; None when not declared.

        Each entry matches one draft example in the same order. An entry with a host plays the
        cited clip in place. The optional guided flag is plan metadata for the listening gate.
        """
        if "practice" not in activity:
            return None
        entries = activity["practice"]
        if activity.get("type") != "observe":
            raise ChoiceError("practice_not_admitted")
        if not isinstance(entries, list) or not entries:
            raise ChoiceError("practice_entry_invalid")
        resolved = []
        for entry in entries:
            if (
                not isinstance(entry, dict)
                or entry.keys() - {"host", "guided"}
                or not isinstance(entry.get("guided", False), bool)
            ):
                raise ChoiceError("practice_entry_invalid")
            resolved.append({"clip": self.practice_clip(entry["host"])} if "host" in entry else {})
        return resolved

    def practice(self, activity: dict, examples: Any, compare: Any = None) -> list[dict] | None:
        """The planned practice entries bound to the draft's examples, one to one and in order.

        The draft may name an after-Check comparison clip for a row whose plan entry has no host.
        It must be a cited clip that says that row's model; such a row plays it only after Check.
        """
        aid = str(activity.get("id"))
        resolved = self.practice_plan(activity)
        if resolved is None:
            if compare is not None:
                raise PracticeCompareError(
                    "practice_compare_not_admitted", aid, None, "the plan declares no practice rows"
                )
            return None
        if not isinstance(examples, list) or len(examples) != len(resolved):
            drafted = len(examples) if isinstance(examples, list) else 0
            raise PracticeCountMismatch(aid, len(resolved), drafted)
        if compare is None:
            return resolved
        if not isinstance(compare, list) or len(compare) != len(resolved):
            drafted = len(compare) if isinstance(compare, list) else 0
            raise PracticeCompareError(
                "practice_compare_count_mismatch", aid, None, f"{len(resolved)} row(s) but {drafted} compare entr(ies)"
            )
        for row, ref in enumerate(compare):
            if ref is None:
                continue
            if "clip" in resolved[row]:
                raise PracticeCompareError(
                    "practice_compare_not_admitted", aid, row, "the plan's host already plays before Check"
                )
            if not isinstance(ref, str) or ref not in self.video_refs or ref not in self.videos:
                raise PracticeCompareError("practice_compare_not_cited", aid, row, f"{ref!r} is not a cited clip")
            if not clip_models_text(self.videos[ref], examples[row], self.words):
                raise PracticeCompareError(
                    "practice_compare_model_mismatch", aid, row, f"{ref} does not model the row's example"
                )
            resolved[row] = {"clip": self.practice_clip({"kind": "video", "ref": ref}), "after_check": True}
        return resolved

    def image(self, ref: str | None) -> tuple[dict, dict]:
        if ref not in self.cited or ref not in self.images:
            raise ChoiceError("choice_image_not_cited")
        record = self.images[ref]
        depicts = record.get("depicts")
        if not isinstance(depicts, list) or not depicts or not all(isinstance(word, str) for word in depicts):
            raise ChoiceError("choice_image_model_undeclared")
        media = _image_media(record)
        if self.repo_root is not None:
            try:
                file = checked_path(self.repo_root, Path(record["file"]), "site/public")
                if sha256(file.read_bytes()).hexdigest() != record.get("sha256"):
                    raise ChoiceError("choice_image_unavailable")
            except OSError, RuntimeError, ValueError:
                raise ChoiceError("choice_image_unavailable") from None
        return record, media

    def resolve(self, activity_type: str, item: dict) -> ResolvedChoice:
        source = item["options_from"]
        kind = item.get("kind")
        if kind == "teach-content" or source == "teach-options":
            raise ChoiceError("teach_content_withdrawn")
        if kind not in source_kinds(activity_type, source):
            raise ChoiceError("choice_source_not_admitted")
        refs = item.get("option_records") or []
        target = item.get("target_record")
        host = item.get("host") or {}
        cue = item.get("cue_record")
        tags = item.get("form_tags")
        image = prompt_form = None
        if cue and source != "diagrams" and (source, activity_type) != ("letters", "image-to-letter"):
            raise ChoiceError("choice_cue_not_admitted")
        if tags and (kind == "listening" or source not in {"letters", "beats", "syllable-numbers", "syllable-counts"}):
            raise ChoiceError("choice_form_selector_not_admitted")
        if host and (source == "words" or (source == "letters" and kind != "listening")):
            raise ChoiceError("choice_host_not_admitted")
        if item.get("mode"):
            raise ChoiceError("choice_mode_not_admitted")
        option_range = item.get("option_range")
        if option_range is not None and (
            source not in NUMERIC_SOURCES or type(option_range) is not int or not 2 <= option_range <= OPTION_RANGE_MAX
        ):
            raise ChoiceError("choice_option_range_invalid")

        if source == "clips":
            if target in self.word_records:
                self.word(target)
            elif not isinstance(target, str) or target.casefold() not in LETTER_SOUNDS:
                raise ChoiceError("listening_target_invalid")
            elif target.casefold() not in self.letters:
                raise ChoiceError("listening_target_not_planned")
            if host:
                self.video_host(host, target)
            clips = [self.video(ref) for ref in refs]
            for record in clips:
                models = record["models"]
                targets = [*(models.get("words") or []), *(models.get("letters") or [])]
                if not any(matching_model(value, record, self.words) for value in targets):
                    raise ChoiceError("listening_model_unverified")
            matches = [index for index, record in enumerate(clips) if matching_model(target, record, self.words)]
            if len(matches) != 1:
                raise ChoiceError("listening_key_not_unique")
            if len({clip.get("url") for clip in clips}) != len(clips):
                raise ChoiceError("choice_option_not_unique")
            options = [
                ChoiceOption(f"Clip {index + 1}", record["id"], "video", _audio_media(record, self.repo_root))
                for index, record in enumerate(clips)
            ]
            key = matches[0]
        elif source == "words":
            self.word(target)
            options = []
            for ref in refs:
                word = self.word(ref)
                stressed = None
                if is_formula(word):
                    text = word.get("text")
                    parts = word.get("parts")
                    if not isinstance(text, str) or not text or not isinstance(parts, list) or not parts:
                        raise ChoiceError("choice_word_form_unavailable")
                else:
                    text, stressed = _word_form(word, tags)
                options.append(ChoiceOption(text, ref, "word", stressed_text=stressed))
            key = _unique_index(refs, target)
        elif source == "glosses":
            self.word(target)
            self.video_host(host, target)
            options = []
            for ref in refs:
                gloss = self.word(ref).get("gloss_en")
                if not _english(gloss):
                    raise ChoiceError("choice_gloss_unavailable")
                options.append(ChoiceOption(gloss, ref, "word"))
            key = _unique_index(refs, target)
        elif source in {"images", "diagrams"}:
            self.word(target, cited=source == "diagrams" and not host)
            if source == "images" or host:
                self.video_host(host, target)
            if source == "diagrams" and (cue not in self.cited or cue not in self.texts):
                raise ChoiceError("choice_diagram_source_not_cited")
            pictures = [self.image(ref) for ref in refs]
            key = _unique_index([target in record.get("depicts", []) for record, _ in pictures], True)
            if len({media["src"] for _, media in pictures}) != len(pictures):
                raise ChoiceError("choice_option_not_unique")
            options = [ChoiceOption(media["alt"], record["id"], "image", media) for record, media in pictures]
        elif source == "letters":
            if kind == "listening":
                if not isinstance(target, str) or target.startswith("W-"):
                    raise ChoiceError("listening_target_invalid")
                self.video_host(host, target)
                letter = target.casefold()
                if any(not isinstance(ref, str) or ref.casefold() not in self.letters for ref in refs) or (
                    letter not in self.letters
                ):
                    raise ChoiceError("choice_letter_not_planned")
                options = [ChoiceOption(ref, ref.casefold(), "inventory_letter") for ref in refs]
                key = _unique_index([ref.casefold() for ref in refs], letter)
                sound_error = choice_error(
                    item,
                    [option.text for option in options],
                    key,
                    target,
                    self.words,
                    letters=set(self.letters),
                    record_ids=self.cited,
                )
                if sound_error:
                    raise ChoiceError(sound_error)
            else:
                if target in self.video_refs:
                    modeled = self.video(target)["models"].get("letters") or []
                    if len(modeled) != 1:
                        raise ChoiceError("choice_letter_model_not_unique")
                    letter = modeled[0]
                else:
                    form, _ = _word_form(self.word(target), tags)
                    letter = lookup_form(form)[:1]
                letter = letter.casefold()
                if any(ref.casefold() not in self.letters for ref in refs) or letter not in self.letters:
                    raise ChoiceError("choice_letter_not_planned")
                options = [ChoiceOption(self.letters[ref.casefold()], ref.casefold(), "inventory_letter") for ref in refs]
                key = _unique_index([ref.casefold() for ref in refs], letter)
                if activity_type == "image-to-letter":
                    record, image = self.image(cue)
                    if target not in record.get("depicts", []):
                        raise ChoiceError("choice_image_target_mismatch")
        elif source in {"beats", "syllable-numbers", "syllable-counts"}:
            if refs:
                raise ChoiceError("choice_computed_options_supplied")
            word = self.word(target)
            form, stressed = _word_form(word, tags)
            count = sum(letter in VOWELS for letter in form.casefold())
            if not count or any(char.isspace() for char in form):
                raise ChoiceError("choice_word_form_unavailable")
            if host:
                self.video_host(host, target)
            else:
                prompt_form = form
            if source == "syllable-counts":
                key = count - 1
                size = max(count + 1, 2)
            else:
                # The sole accent in the verified store form follows its vowel.
                text = unicodedata.normalize("NFD", stressed or "")
                if (
                    not stressed
                    or text.count("\u0301") != 1
                    or count < 2
                    or unicodedata.normalize("NFC", text.replace("\u0301", "")) != unicodedata.normalize("NFC", form)
                ):
                    raise ChoiceError("choice_stress_unavailable")
                before = unicodedata.normalize("NFC", text.split("\u0301", 1)[0])
                if before[-1:].casefold() not in VOWELS:
                    raise ChoiceError("choice_stress_unavailable")
                key = sum(letter in VOWELS for letter in before.casefold()) - 1
                size = count
            if option_range is not None:
                # The declared drill range replaces the key-derived count; it must still hold the key.
                if option_range <= key:
                    raise ChoiceError("choice_option_range_excludes_key")
                size = option_range
            options = [
                ChoiceOption(
                    str(i + 1),
                    word["id"],
                    "word",
                    {"kind": "beat", "count": size, "position": i + 1} if source == "beats" else None,
                )
                for i in range(size)
            ]
        else:
            raise ChoiceError("choice_source_not_admitted")
        if (
            len(options) < (3 if activity_type == "odd-one-out" else 2)
            or len({unicodedata.normalize("NFC", o.text).strip().casefold() for o in options}) != len(options)
            or not 0 <= key < len(options)
        ):
            raise ChoiceError("choice_key_or_options_invalid")
        return ResolvedChoice(tuple(options), key, host or None, image, prompt_form)


def drill_option_range_error(declarations: Any) -> str | None:
    """One drill shows one numeric range: every computed numeric item declares the same option_range, or none does."""
    ranges = [
        declaration.get("option_range")
        for declaration in (declarations if isinstance(declarations, list) else [])
        if isinstance(declaration, dict) and declaration.get("options_from") in NUMERIC_SOURCES
    ]
    if any(value is not None for value in ranges) and len(set(ranges)) != 1:
        return "choice_option_range_not_shared"
    return None


def _unique_index(values: list, target: Any) -> int:
    matches = [index for index, value in enumerate(values) if value == target]
    if len(matches) != 1:
        raise ChoiceError("choice_key_not_unique")
    return matches[0]


def resolve_draft_choice(activity_type: str, item: dict, declaration: dict, records: ChoiceRecords) -> ResolvedChoice:
    if item.keys() - _RECORD_ITEM_FIELDS:
        raise ChoiceError("choice_writer_values_supplied")
    if any(item.get(field) != declaration.get(field) for field in ("kind", "options_from")):
        raise ChoiceError("choice_declaration_mismatch")
    choice = records.resolve(activity_type, declaration)
    if len(item.get("option_why") or []) != len(choice.options):
        raise ChoiceError("choice_feedback_count_mismatch")
    return choice


def materialize_activities(
    draft: dict,
    lesson: dict,
    pack: dict,
    words: dict,
    *,
    repo_root: Path | None = None,
    known_letters: Iterable[str] | None = None,
) -> tuple[list[dict], dict[tuple[str, int], ResolvedChoice]]:
    """Supply derived fields to the existing resolver, provenance and render paths."""
    activities = draft.get("activities") or []
    planned = {act["id"]: act for act in lesson.get("activities") or [] if isinstance(act, dict) and "id" in act}
    if not any(
        "options_from" in item for act in activities for item in act.get("items") or [] if isinstance(item, dict)
    ) and not any(
        "practice" in planned.get(act.get("id"), {}) or "compare" in act for act in activities if isinstance(act, dict)
    ):
        return activities, {}
    effective_letters: Iterable[str] | None = known_letters
    if effective_letters is None:
        # Listening/letters items may include letters acquired in earlier lessons or positions;
        # plan-validate (C18 + R2) and check 7 (allowlist.letters) enforce cumulative decodability.
        listening_pool = [
            opt
            for act in lesson.get("activities") or []
            if any(
                isinstance(decl, dict) and decl.get("kind") == "listening" and decl.get("options_from") == "letters"
                for decl in act.get("item_kinds") or []
            )
            for opt in act.get("options") or []
            if isinstance(opt, str) and opt.casefold() in LETTER_SOUNDS
        ]
        if listening_pool:
            effective_letters = listening_pool
    records = ChoiceRecords(lesson, pack, words, repo_root=repo_root, known_letters=effective_letters)
    materialized = []
    resolved = {}
    for activity in activities:
        aid = activity["id"]
        plan = planned[aid]
        practice = records.practice(plan, activity.get("examples"), activity.get("compare"))
        if practice is not None:
            bound = {key: value for key, value in activity.items() if key != "compare"}
            materialized.append({**bound, "practice": practice})
            continue
        if range_error := drill_option_range_error(plan.get("item_kinds")):
            raise ChoiceError(range_error)
        items = []
        for index, item in enumerate(activity.get("items") or []):
            if not isinstance(item, dict) or "options_from" not in item:
                items.append(item)
                continue
            declarations = plan.get("item_kinds") or []
            if index >= len(declarations):
                raise ChoiceError("choice_declaration_missing")
            typ = plan["type"]
            choice = resolve_draft_choice(typ, item, declarations[index], records)
            resolved[aid, index] = choice
            options = [option.text for option in choice.options]
            row = {**item}
            if choice.prompt_form:
                row["question"] += f" {choice.prompt_form}"
            if choice.host:
                row["host"] = choice.host
            if typ == "odd-one-out":
                row.update(words=options, correct=choice.key, prompt=row.pop("question"))
            elif typ == "image-to-letter":
                assert choice.image is not None
                row.update(
                    options=options, letter=options[choice.key], image=choice.image["src"], cue_image=choice.image
                )
            else:
                row.update(options=options, correct=choice.key)
                if any(option.media for option in choice.options):
                    row["option_media"] = [option.media for option in choice.options]
            items.append(row)
        materialized.append({**activity, "items": items} if "items" in activity else activity)
    return materialized, resolved
