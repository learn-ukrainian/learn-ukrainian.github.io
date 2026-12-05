"""Plan-stage representability of A1 choices under the fresh activity rules."""

from __future__ import annotations

from pathlib import Path

from scripts.build.fresh.draft_schema import load_fresh_constraints
from scripts.build.fresh.listening import choice_error, model_target
from scripts.build.fresh.record_choices import (
    CHOICE_ACTIVITIES,
    CONSTRAINTS_PATH,
    REQUIRED_CHOICE_ACTIVITIES,
    ChoiceError,
    ChoiceRecords,
    source_kind,
)
from scripts.curriculum.evidence.publication import quote_attribution
from scripts.curriculum.resolver.tokenize import lookup_form

from . import codes
from .pack import Pack, WordStore
from .report import Outcome, Report


def _check_legacy_choice(records: ChoiceRecords, activity: dict, item: dict, rules: dict) -> None:
    typ, kind, source = activity["type"], item["kind"], item["options_from"]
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


def check_choice_plans(
    report: Report,
    plan: dict,
    pack: Pack | None,
    store: WordStore | None,
    *,
    provisional: bool,
    strict: bool,
    repo_root: Path,
) -> None:
    """Check declared items. Only the provisional admission path requires declarations on old-format plans."""
    if plan["level"] != "a1":
        return
    activities = [act for lesson in plan["lessons"] for act in lesson.get("activities") or []]
    declared = any("item_kinds" in act for act in activities)
    if not (provisional or strict or declared):
        return
    rules = load_fresh_constraints(str(CONSTRAINTS_PATH.parent))
    required = provisional or declared
    evidence = (
        {**pack.choice_media, "texts": [raw for section, raw in pack.recap_records.values() if section == "texts"]}
        if pack
        else {}
    )
    for lesson in plan["lessons"]:
        if lesson["kind"] == "about":
            continue
        n = lesson["n"]
        records = (
            ChoiceRecords(lesson, evidence, {"words": store.choice_records}, repo_root=repo_root)
            if store and pack
            else None
        )
        for activity in lesson.get("activities") or []:
            activity_type = activity["type"]
            declarations = activity.get("item_kinds")
            label = f"{activity['id']} ({activity_type})"
            if activity_type not in CHOICE_ACTIVITIES:
                if declarations is not None:
                    report.failures.append(
                        Outcome(codes.A1_CHOICE_UNREPRESENTABLE, f"{label}: choice_type_not_admitted", n)
                    )
                continue
            if declarations is None or (not declarations and activity_type in REQUIRED_CHOICE_ACTIVITIES):
                outcomes = report.failures if required else report.not_checked
                outcomes.append(
                    Outcome(codes.A1_CHOICE_UNDECLARED, f"{label}: item count and representability are unknown", n)
                )
                continue
            if records is None:
                continue  # The failed evidence load is already in the report.
            for index, item in enumerate(declarations, 1):
                source = item["options_from"]
                try:
                    if source_kind(activity_type, source) == item["kind"]:
                        choice = records.resolve(activity_type, item)
                        if choice.fact and not _host_precedes_activity(lesson, {item["host"]["ref"]}, activity):
                            raise ChoiceError("teach_content_host_ineligible")
                    else:
                        _check_legacy_choice(records, activity, item, rules)
                except ChoiceError as error:
                    report.failures.append(
                        Outcome(codes.A1_CHOICE_UNREPRESENTABLE, f"{label} item {index}: {error}", n)
                    )
                else:
                    report.notes.append(
                        Outcome(
                            codes.A1_CHOICE_CHECKED,
                            f"{label} item {index}: {item['kind']}/{source} can be built from the planned records",
                            n,
                        )
                    )


def _host_precedes_activity(lesson: dict, hosts: set[str | None], activity: dict) -> bool:
    for step in lesson["steps"]:
        if step["id"] in hosts:
            return True  # Check 7 verifies actual within-step ordering.
        if activity["id"] in (step.get("practice") or []):
            return False
    return False
