"""Plan-stage representability and R2/R3 checks for A1 activities under the fresh activity rules."""

from __future__ import annotations

import re
from pathlib import Path

from scripts.build.fresh.draft_schema import load_fresh_constraints
from scripts.build.fresh.listening import LETTER_SOUNDS, choice_error, ear_taught_clip_words, model_target
from scripts.build.fresh.record_choices import (
    CHOICE_ACTIVITIES,
    CONSTRAINTS_PATH,
    REQUIRED_CHOICE_ACTIVITIES,
    ChoiceError,
    ChoiceRecords,
    drill_option_range_error,
    is_ukrainian_text,
    source_kinds,
)
from scripts.curriculum.evidence.publication import quote_attribution
from scripts.curriculum.evidence.word_records import is_formula
from scripts.curriculum.resolver.tokenize import lookup_form

from . import codes
from .cross import LevelPlans, PriorHistory, collect_introductions
from .pack import Pack, WordStore
from .report import Outcome, Report
from .scope import CYRILLIC_LETTER_CLASS

_WORD_ID = re.compile(r"^W-[0-9]+$")
_GRAMMAR_ID = re.compile(r"^G-[a-z0-9]+-[0-9]{3}$")
_VIDEO_ID = re.compile(r"^V-[0-9]+$")
_SINGLE_UKRAINIAN_LETTER = re.compile(f"^[{CYRILLIC_LETTER_CLASS}]$")


class _ComprehensionHostNotUkrainianError(ChoiceError):
    """Raised when an A1 comprehension host is English teach text or a non-Ukrainian quote (R3)."""


def _check_legacy_choice(records: ChoiceRecords, activity: dict, item: dict, rules: dict) -> None:
    typ, kind, source = activity["type"], item["kind"], item["options_from"]
    if kind == "teach-content" or source == "teach-options":
        raise ChoiceError("teach_content_withdrawn")
    rule = rules["by_type"][f"{typ}-a1"]
    mode = item.get("mode")
    if typ == "fill-in":
        admitted = rule["allowed_kinds_by_mode"].get(mode, [])
    elif "kind_is" in rule:
        admitted = [rule["kind_is"]]
    else:
        admitted = rule.get("allowed_kinds", rule.get("allowed_kinds_if_options", []))
    if kind not in admitted:
        raise ChoiceError("choice_kind_not_admitted")
    if source not in rules["plan_option_sources"].get(kind, ()) or (
        kind == "comprehension" and (source == "boolean") != (typ == "true-false")
    ):
        raise ChoiceError("choice_source_not_admitted")

    target = item.get("target_record")
    refs = item.get("option_records") or []
    host = item.get("host") or {}
    options = activity.get("options") or []
    if kind == "comprehension":
        if host.get("kind") == "teach":
            raise _ComprehensionHostNotUkrainianError(
                f"host teach:{host.get('ref', '?')} is English teach text, not a Ukrainian dialogue or quote"
            )
        dialogue = records.lesson.get("dialogue") or {}
        if host.get("kind") == "dialogue" and _host_precedes_activity(records.lesson, {dialogue.get("step")}, activity):
            return
        quote = host.get("ref")
        quote_steps = {step["id"] for step in records.steps.values() if quote in (step.get("evidence") or [])}
        if (
            host.get("kind") != "quote"
            or quote not in records.texts
            or not _host_precedes_activity(records.lesson, quote_steps, activity)
        ):
            raise ChoiceError("comprehension_host_ineligible")
        if not is_ukrainian_text(records.texts[quote].get("quote")):
            raise _ComprehensionHostNotUkrainianError(f"quote host {quote} is not Ukrainian text")
        try:
            quote_attribution(records.texts[host["ref"]], repo_root=records.repo_root)
        except OSError, ValueError:
            raise ChoiceError("comprehension_quote_not_publishable") from None
    elif kind == "listening":
        if not isinstance(target, str):
            raise ChoiceError("listening_target_invalid")
        records.video_host(host, target)
        value, error = model_target(target, host["ref"], records.pack, records.words)
        if error or value is None:
            raise ChoiceError(error or "listening_target_invalid")
        if source == "letters":
            choices = refs if refs else options
            if len(choices) < 2 or not set(choices) <= set(options):
                raise ChoiceError("listening_options_missing")
        else:
            if len(refs) < 2 or target not in refs:
                raise ChoiceError("listening_option_record_missing")
            choices = []
            for ref in refs:
                word = records.word(ref)
                if is_formula(word) and isinstance(word.get("text"), str) and word["text"] and word.get("parts"):
                    printed = [word["text"]]
                else:
                    printed = [
                        form["form"]
                        for form in word.get("forms") or []
                        if form.get("learner") is True and isinstance(form.get("form"), str)
                    ]
                matches = [form for form in printed if form in options]
                if ref == target and value in matches:
                    choices.append(value)
                elif ref != target and matches:
                    choices.append(matches[0])
                else:
                    raise ChoiceError("listening_option_not_taught")
        keys = [
            i for i, choice in enumerate(choices) if lookup_form(choice).casefold() == lookup_form(value).casefold()
        ]
        if len(keys) != 1:
            raise ChoiceError("listening_key_not_unique")
        # C18 checks the declared print pool against the state at the
        # activity, including letters from earlier lessons.
        letters = {choice.casefold() for choice in choices} if source == "letters" else set(records.letters)
        error = choice_error(
            item, choices, keys[0], value, records.words, letters=letters, record_ids=records.cited
        )
        if error:
            raise ChoiceError(error)
    elif kind == "form":
        record = records.word(target)
        usable = {
            form["form"]
            for form in record.get("forms") or []
            if form.get("learner") is True and isinstance(form.get("form"), str)
        }
        if len(usable & set(options) if typ in {"quiz", "fill-in"} else usable) < 2:
            raise ChoiceError("choice_form_options_unavailable")
    elif kind == "vocabulary":
        if target not in refs or len(refs) < (3 if typ == "odd-one-out" else 2):
            raise ChoiceError("choice_word_options_unavailable")
        words = [records.word(ref) for ref in refs]
        if len({word.get("lemma") for word in words}) != len(words) or any(
            not any(
                form.get("learner") is True and (typ != "quiz" or form.get("form") in options)
                for form in word.get("forms") or []
            )
            for word in words
        ):
            raise ChoiceError("choice_word_options_unavailable")
    elif kind == "orthography":
        records.word(target)
        if not any(set(options) == set(entry["options"]) for entry in rules["orthography_lists"]):
            raise ChoiceError("choice_orthography_options_unavailable")


def _plan_inventory_taught(plan_doc: dict, *, use_alone_only: bool = False) -> tuple[set[str], set[str], set[str]]:
    """Taught words (core/introduces only, never incidental), letters and grammar of one plan."""
    intro = collect_introductions(plan_doc, use_alone_only=use_alone_only)
    words = set(intro["vocabulary"])
    letters = {letter.casefold() for letter in intro["letters"]}
    grammar = set(intro["grammar"])
    for lesson in plan_doc.get("lessons") or []:
        if not isinstance(lesson, dict):
            continue
        inventory = lesson.get("inventory") or {}
        if not use_alone_only:
            vocab = inventory.get("vocabulary") or {}
            for entry in vocab.get("core") or []:
                if isinstance(entry, dict) and isinstance(entry.get("evidence"), str):
                    words.add(entry["evidence"])
        phonetics = inventory.get("phonetics") or {}
        for letter in phonetics.get("letters") or []:
            if isinstance(letter, str):
                letters.add(letter.casefold())
        for point in inventory.get("grammar") or []:
            if isinstance(point, dict) and isinstance(point.get("id"), str):
                grammar.add(point["id"])
    return words, letters, grammar


def _prior_taught(
    plan: dict, level_plans: LevelPlans | None, history: PriorHistory | None = None,
) -> tuple[set[str], set[str], set[str], bool]:
    """Cumulative taught records from earlier arc positions and declared prerequisites."""
    position = plan["arc_ref"]["position"]
    if level_plans is None:
        return set(), set(), set(), position > 1
    prereqs = set(plan.get("prerequisites") or [])
    missing_prior = bool(history.missing if history is not None else level_plans.missing_before(position))
    words = set(history.word_positions) if history is not None else set()
    letters = {letter.casefold() for letter in history.letters} if history is not None else set()
    grammar: set[str] = set()
    for prior_pos, (prior_slug, prior_plan, _path) in level_plans.by_position.items():
        if prior_pos < position or prior_slug in prereqs:
            w, l, g = _plan_inventory_taught(prior_plan, use_alone_only=history is not None)
            words |= w
            letters |= l
            grammar |= g
    return words, letters, grammar, missing_prior


def _activity_step(lesson: dict, activity_id: str) -> tuple[int, str | None]:
    steps = lesson.get("steps") or []
    for index, step in enumerate(steps):
        if activity_id in (step.get("practice") or []):
            return index, step["id"]
    if steps:
        return len(steps) - 1, steps[-1]["id"]
    return -1, None


def _step_ear_taught_words(
    step: dict,
    lesson: dict,
    evidence: dict,
    words_doc: dict | None,
) -> set[str]:
    """Word IDs taught by ear through a teach step's cited V- clips via the shared #13726 helper."""
    if step.get("kind") != "teach" or not evidence or words_doc is None:
        return set()
    video_blocks = [
        {"kind": "video", "ref": ref}
        for ref in step.get("evidence") or []
        if isinstance(ref, str) and _VIDEO_ID.fullmatch(ref)
    ]
    if not video_blocks:
        return set()
    return ear_taught_clip_words(
        {"steps": [{"id": step.get("id"), "blocks": video_blocks}]},
        lesson,
        evidence,
        words_doc,
    )


def _letter_taught(value: str, avail_letters: set[str]) -> bool:
    folded = value.casefold()
    return folded in avail_letters or (len(folded) > 1 and all(ch in avail_letters for ch in folded))


def _check_untaught_record(
    report: Report,
    ref: object,
    *,
    lesson_n: int,
    step_id: str | None,
    label: str,
    item_index: int,
    avail_words: set[str],
    avail_letters: set[str],
    avail_grammar: set[str],
    plan_words: set[str],
    plan_letters: set[str],
    plan_grammar: set[str],
    videos_by_id: dict[str, dict],
    waived_missing_prior: bool,
) -> bool:
    """Emit A1_ACTIVITY_TARGET_UNTAUGHT if ref (or a V- clip's modeled records) is untaught (R2).

    Returns True when a failure was emitted.
    """
    if not isinstance(ref, str) or not ref:
        return False
    emitted = False

    def fail_untaught(what: str) -> None:
        nonlocal emitted
        emitted = True
        report.failures.append(
            Outcome(
                codes.A1_ACTIVITY_TARGET_UNTAUGHT,
                f"lesson {lesson_n} {label} item {item_index}: {what} has not been taught by this step (R2)",
                lesson_n,
                step_id,
            )
        )

    if _WORD_ID.fullmatch(ref):
        if ref not in avail_words and not (waived_missing_prior and ref not in plan_words):
            fail_untaught(f"target word {ref}")
    elif _GRAMMAR_ID.fullmatch(ref):
        if ref not in avail_grammar and not (waived_missing_prior and ref not in plan_grammar):
            fail_untaught(f"target grammar {ref}")
    elif _VIDEO_ID.fullmatch(ref):
        video = videos_by_id.get(ref)
        raw_models = video.get("models") if isinstance(video, dict) else None
        models: dict = raw_models if isinstance(raw_models, dict) else {}
        for word_id in models.get("words") or []:
            if isinstance(word_id, str) and word_id not in avail_words and not (
                waived_missing_prior and word_id not in plan_words
            ):
                fail_untaught(f"video {ref} model word {word_id}")
        for letter in models.get("letters") or []:
            if isinstance(letter, str) and not _letter_taught(letter, avail_letters) and not (
                waived_missing_prior and not _letter_taught(letter, plan_letters)
            ):
                fail_untaught(f"video {ref} model letter {letter}")
    elif (
        (ref.casefold() in LETTER_SOUNDS or _SINGLE_UKRAINIAN_LETTER.fullmatch(ref))
        and not _letter_taught(ref, avail_letters)
        and not (waived_missing_prior and not _letter_taught(ref, plan_letters))
    ):
        fail_untaught(f"target letter {ref}")
    return emitted


def check_choice_plans(
    report: Report,
    plan: dict,
    pack: Pack | None,
    store: WordStore | None,
    *,
    provisional: bool,
    strict: bool,
    repo_root: Path,
    level_plans: LevelPlans | None = None,
    allow_missing_prior: bool = False,
    prior_history: PriorHistory | None = None,
) -> None:
    """Check R2 taught-target compliance on all A1 activities and R3 / representability on A1 choices."""
    if plan["level"] != "a1":
        return
    activities = [act for lesson in plan["lessons"] for act in lesson.get("activities") or []]
    declared = any("item_kinds" in act for act in activities)
    check_choices = provisional or strict or declared
    # Practice clips are checked whenever a plan declares them, even without choice items.
    has_practice = any("practice" in act for act in activities)
    rules = load_fresh_constraints(str(CONSTRAINTS_PATH.parent)) if check_choices else {}
    required = provisional or declared
    evidence = (
        {**pack.choice_media, "texts": [raw for section, raw in pack.recap_records.values() if section == "texts"]}
        if pack
        else {}
    )
    videos_by_id = {video["id"]: video for video in evidence.get("videos") or [] if isinstance(video, dict) and video.get("id")}
    words_doc = {"words": store.choice_records} if store else None
    cum_words, cum_letters, cum_grammar, missing_prior = _prior_taught(plan, level_plans, prior_history)
    waived_missing_prior = allow_missing_prior and missing_prior
    plan_words, plan_letters, plan_grammar = _plan_inventory_taught(plan)
    for lesson in plan["lessons"]:
        for step in lesson.get("steps") or []:
            plan_words |= _step_ear_taught_words(step, lesson, evidence, words_doc)

    for lesson in plan["lessons"]:
        if lesson.get("kind") == "about":
            continue
        n = lesson["n"]
        steps = lesson.get("steps") or []
        step_words: list[set[str]] = []
        step_letters: list[set[str]] = []
        step_grammar: list[set[str]] = []
        running_words = set(cum_words)
        running_letters = set(cum_letters)
        running_grammar = set(cum_grammar)
        for step in steps:
            intro = step.get("introduces") or {}
            running_words |= set(intro.get("vocabulary") or [])
            running_words |= _step_ear_taught_words(step, lesson, evidence, words_doc)
            running_letters |= {letter.casefold() for letter in intro.get("letters") or []}
            running_grammar |= set(intro.get("grammar") or [])
            step_words.append(set(running_words))
            step_letters.append(set(running_letters))
            step_grammar.append(set(running_grammar))

        records = (
            ChoiceRecords(
                lesson,
                evidence,
                {"words": store.choice_records},
                repo_root=repo_root,
                known_letters=cum_letters | running_letters,
            )
            if (check_choices or has_practice) and store and pack
            else None
        )

        for activity in lesson.get("activities") or []:
            activity_type = activity["type"]
            label = f"{activity['id']} ({activity_type})"
            step_idx, step_id = _activity_step(lesson, activity["id"])
            avail_words = step_words[step_idx] if step_idx >= 0 else cum_words
            avail_letters = step_letters[step_idx] if step_idx >= 0 else cum_letters
            avail_grammar = step_grammar[step_idx] if step_idx >= 0 else cum_grammar

            # R2 on declared activity.targets (every A1 activity type).
            for target_index, target_id in enumerate(activity.get("targets") or [], 1):
                _check_untaught_record(
                    report,
                    target_id,
                    lesson_n=n,
                    step_id=step_id,
                    label=label,
                    item_index=target_index,
                    avail_words=avail_words,
                    avail_letters=avail_letters,
                    avail_grammar=avail_grammar,
                    plan_words=plan_words,
                    plan_letters=plan_letters,
                    plan_grammar=plan_grammar,
                    videos_by_id=videos_by_id,
                    waived_missing_prior=waived_missing_prior,
                )

            if "practice" in activity:
                # R2 on the clip models, then the same binding the assembler applies (cited playable audio).
                for index, entry in enumerate(activity["practice"], 1):
                    if isinstance(entry, dict) and isinstance(entry.get("host"), dict):
                        _check_untaught_record(
                            report,
                            entry["host"].get("ref"),
                            lesson_n=n,
                            step_id=step_id,
                            label=label,
                            item_index=index,
                            avail_words=avail_words,
                            avail_letters=avail_letters,
                            avail_grammar=avail_grammar,
                            plan_words=plan_words,
                            plan_letters=plan_letters,
                            plan_grammar=plan_grammar,
                            videos_by_id=videos_by_id,
                            waived_missing_prior=waived_missing_prior,
                        )
                if records is not None:
                    try:
                        records.practice_plan(activity)
                    except ChoiceError as error:
                        report.failures.append(
                            Outcome(codes.A1_CHOICE_UNREPRESENTABLE, f"{label} practice: {error}", n, step_id)
                        )

            if not check_choices:
                continue

            declarations = activity.get("item_kinds")
            if activity_type not in CHOICE_ACTIVITIES:
                if declarations is not None:
                    report.failures.append(
                        Outcome(codes.A1_CHOICE_UNREPRESENTABLE, f"{label}: choice_type_not_admitted", n, step_id)
                    )
                continue
            if declarations is None or (not declarations and activity_type in REQUIRED_CHOICE_ACTIVITIES):
                outcomes = report.failures if required else report.not_checked
                outcomes.append(
                    Outcome(codes.A1_CHOICE_UNDECLARED, f"{label}: item count and representability are unknown", n, step_id)
                )
                continue
            if range_error := drill_option_range_error(declarations):
                report.failures.append(Outcome(codes.A1_CHOICE_UNREPRESENTABLE, f"{label}: {range_error}", n, step_id))
            for index, item in enumerate(declarations, 1):
                source = item["options_from"]
                if item["kind"] == "teach-content" or source == "teach-options":
                    report.failures.append(
                        Outcome(
                            codes.A1_TEACH_CONTENT_WITHDRAWN,
                            f"lesson {n} {label} item {index}: teach-content/teach-options is withdrawn at A1 (R3)",
                            n,
                            step_id,
                        )
                    )
                    continue
                # R2 on declared choice targets and option records (W-, letter, V- clip models, grammar).
                r2_failed = _check_untaught_record(
                    report,
                    item.get("target_record"),
                    lesson_n=n,
                    step_id=step_id,
                    label=label,
                    item_index=index,
                    avail_words=avail_words,
                    avail_letters=avail_letters,
                    avail_grammar=avail_grammar,
                    plan_words=plan_words,
                    plan_letters=plan_letters,
                    plan_grammar=plan_grammar,
                    videos_by_id=videos_by_id,
                    waived_missing_prior=waived_missing_prior,
                )
                for option_ref in item.get("option_records") or []:
                    if _check_untaught_record(
                        report,
                        option_ref,
                        lesson_n=n,
                        step_id=step_id,
                        label=label,
                        item_index=index,
                        avail_words=avail_words,
                        avail_letters=avail_letters,
                        avail_grammar=avail_grammar,
                        plan_words=plan_words,
                        plan_letters=plan_letters,
                        plan_grammar=plan_grammar,
                        videos_by_id=videos_by_id,
                        waived_missing_prior=waived_missing_prior,
                    ):
                        r2_failed = True
                if records is None:
                    continue  # The failed evidence load is already in the report.
                try:
                    if item["kind"] in source_kinds(activity_type, source):
                        records.resolve(activity_type, item)
                    else:
                        _check_legacy_choice(records, activity, item, rules)
                except _ComprehensionHostNotUkrainianError as error:
                    report.failures.append(
                        Outcome(
                            codes.A1_COMPREHENSION_HOST_NOT_UKRAINIAN,
                            f"lesson {n} {label} item {index}: {error} (R3)",
                            n,
                            step_id,
                        )
                    )
                except ChoiceError as error:
                    report.failures.append(
                        Outcome(codes.A1_CHOICE_UNREPRESENTABLE, f"{label} item {index}: {error}", n, step_id)
                    )
                else:
                    if not r2_failed:
                        report.notes.append(
                            Outcome(
                                codes.A1_CHOICE_CHECKED,
                                f"{label} item {index}: {item['kind']}/{source} can be built from the planned records",
                                n,
                                step_id,
                            )
                        )

        # Advance cumulative taught sets to include everything taught in this lesson.
        lesson_w, lesson_l, lesson_g = _plan_inventory_taught({"lessons": [lesson]})
        cum_words = running_words | lesson_w
        cum_letters = running_letters | lesson_l
        cum_grammar = running_grammar | lesson_g


def _host_precedes_activity(lesson: dict, hosts: set[str | None], activity: dict) -> bool:
    for step in lesson["steps"]:
        if step["id"] in hosts:
            return True  # Check 7 verifies actual within-step ordering.
        if activity["id"] in (step.get("practice") or []):
            return False
    return False
