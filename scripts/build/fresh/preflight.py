"""Preflight and gap report generator (#8431 §4, §7 row 0).

Before any paid writer call, verifies availability of evidence records:
- for each step's needs:
  * example: EX- record exists with right kind ('example') and locked bytes
  * quote: T- record exists and the source registry permits this excerpt
    with its required attribution; an owned attributed excerpt (#10106) also stays
    inside its lesson budget and the combined-tree course caps; its bytes, and those of a quote an activity
    focus declares as its host, carry no private-use code point,
    no non-Cyrillic symbol in a transcription bracket, no web-address watermark
    and no word that is neither a word-store spelling nor a VESUM form
    (#9487 C12, scripts/curriculum/validate/quote_bytes.py)
  * error: E- record exists with right kind ('error') and locked bytes
  * video: V- record exists with right kind ('video') and locked bytes
  * culture: T- record exists with right kind ('culture') and locked bytes
  * paradigm: word record and forms exist with non-pending stress
  * image: the step cites an I- record; every I- record a step cites exists in the pack's images
    list and its committed file matches the pinned sha256 (#13687)
- cited forms have non-pending stress (R-23)
- homograph list (candidates for the resolver) is computed over the lesson's allowed words
- failed preflight writes the gap report atomically (mode 0o644) and makes NO call.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from scripts.curriculum.evidence import lesson_lock, lock, publication
from scripts.curriculum.evidence import pack as pack_module
from scripts.curriculum.evidence.word_records import form_for_tag, printed
from scripts.curriculum.resolver.ambiguity import readings
from scripts.curriculum.resolver.inputs import Allowlist
from scripts.curriculum.resolver.narrow import FormIndex, learner_usable
from scripts.curriculum.resolver.tokenize import lookup_form
from scripts.curriculum.validate import quote_bytes
from scripts.curriculum.validate.loader import PlanError, read_plan_text

REPO_ROOT = Path(__file__).resolve().parents[3]

# Need -> pack record list name (schemas/evidence-pack-v1.schema.json, #8431 §4, MAJOR A)
_NEED_TO_PACK_LIST: dict[str, str] = {
    "example": "examples",
    "error": "errors",
    "video": "videos",
    "quote": "texts",
    "culture": "texts",
}


@dataclass(frozen=True)
class Gap:
    """One declared evidence gap (#8431 §4)."""

    step: str
    need: str
    detail: str

    def to_dict(self) -> dict[str, str]:
        return {"step": self.step, "need": self.need, "detail": self.detail}


@dataclass(frozen=True)
class PreflightResult:
    """Deterministic outcome of check 0 preflight (#8431 §7 row 0)."""

    passed: bool
    status: str  # "ok" or "evidence_gap"
    gaps: list[Gap]
    homographs: list[str]
    homograph_count: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "passed": self.passed,
            "gaps": [g.to_dict() for g in self.gaps],
            "homographs": list(self.homographs),
            "homograph_count": self.homograph_count,
        }

    def render_gap_report(self) -> str:
        data = {
            "status": self.status,
            "gaps": [g.to_dict() for g in self.gaps],
        }
        return yaml.safe_dump(data, allow_unicode=True, sort_keys=False)


def compute_homographs(allowlist: Allowlist) -> list[str]:
    """Compute homograph list (ambiguous candidates for resolver) from allowlist."""
    index = FormIndex(allowlist)
    ambiguities: list[str] = []
    for spelling, candidates in index.usable.items():
        if len(readings(candidates)) > 1:
            ambiguities.append(spelling)
    return sorted(ambiguities)


def _quote_byte_gaps(
    quote_records: dict[str, str],
    pack_records: dict[str, dict[str, Any]],
    store_records: dict[str, dict[str, Any]],
    lookup: Callable[[list[str]], set[str]] | None,
) -> list[Gap]:
    """quote_bytes gaps for the quote records a lesson's steps need (#9487 C12)."""
    gaps: list[Gap] = []
    tokens: dict[str, list[quote_bytes.WordToken]] = {}
    for rid, step_id in quote_records.items():
        text = pack_records[rid].get("quote")
        if not isinstance(text, str):
            continue
        for defect in quote_bytes.byte_defects(text):
            gaps.append(Gap(step=step_id, need="quote_bytes", detail=f"{defect.kind}: quote {rid} {defect.detail}"))
        tokens[rid] = quote_bytes.word_tokens(text)
    if not any(tokens.values()):
        return gaps
    known = quote_bytes.known_spellings(
        text
        for record in store_records.values()
        for text in [record.get("lemma"), *(form.get("form") for form in record.get("forms") or [])]
        if isinstance(text, str)
    )
    try:
        unknown = set(
            quote_bytes.unknown_words(
                [token for found in tokens.values() for token in found], known, lookup or quote_bytes.vesum_lookup
            )
        )
    except quote_bytes.VesumUnavailable as error:
        first = next(iter(tokens))
        return [*gaps, Gap(step=quote_records[first], need="quote_bytes", detail=f"vesum_unavailable: {error}")]
    for rid, found in tokens.items():
        words = [token.surface for token in found if token.surface in unknown]
        if words:
            detail = f"{quote_bytes.NOT_IN_VESUM}: quote {rid} prints {', '.join(map(repr, words))}"
            gaps.append(Gap(step=quote_records[rid], need="quote_bytes", detail=detail))
    return gaps


def _excerpt_budget_gaps(
    plan_entry: dict[str, Any],
    pack_records: dict[str, dict[str, Any]],
    record_list_map: dict[str, str],
    source_registry: dict[str, Any] | None,
    first_step_id: str,
    *,
    module: str,
    repo_root: Path | None,
) -> list[Gap]:
    """Owned-excerpt and recap print rights, lesson budgets and course caps, as publication_right gaps."""
    texts = {rid: rec for rid, rec in pack_records.items() if record_list_map.get(rid) == "texts"}
    examples = {rid: rec for rid, rec in pack_records.items() if record_list_map.get(rid) == "examples"}
    exercises = {rid: rec for rid, rec in pack_records.items() if record_list_map.get(rid) == "exercises"}
    lesson = {"lessons": [plan_entry]}
    try:
        if repo_root is not None:
            # An explicit build root is the publication policy: both its files must hold even when this
            # lesson prints nothing (#13494). An injected registry stands in for the root's own.
            if source_registry is None:
                publication.load_registry(repo_root=repo_root)
            publication.load_owned_rights(repo_root)
    except ValueError as exc:
        return [Gap(step=first_step_id, need="publication_right", detail=str(exc))]
    try:
        if not publication.plan_occurrences(lesson):
            return []
    except ValueError as exc:
        return [Gap(step=first_step_id, need="publication_right", detail=str(exc))]
    try:
        registry = publication.load_registry(repo_root=repo_root) if source_registry is None else source_registry
    except ValueError as exc:
        return [Gap(step=first_step_id, need="publication_right", detail=str(exc))]
    lesson_key = str(plan_entry.get("n", 1))
    try:
        _usages, found = publication.lesson_print_errors(
            module, lesson, texts, examples, registry, exercises=exercises, replaces=(module, lesson_key), repo_root=repo_root
        )
    except ValueError as exc:  # e.g. an unreadable owned-rights overlay
        return [Gap(step=first_step_id, need="publication_right", detail=str(exc))]
    return [Gap(step=step or first_step_id, need="publication_right", detail=detail) for step, detail in found]


def preflight_lesson(
    plan_entry: dict[str, Any],
    *,
    pack: dict[str, Any] | None = None,
    word_store: dict[str, Any] | None = None,
    allowlist: Allowlist | None = None,
    source_registry: dict[str, Any] | None = None,
    gap_report_path: Path | None = None,
    pack_path: Path | None = None,
    words_path: Path | None = None,
    level: str | None = None,
    slug: str | None = None,
    words_lock_sha256: str | None = None,
    learner_state: Any = None,
    repo_root: Path | None = None,
    plans_dir: Path | None = None,
    evidence_dir: Path | None = None,
    quote_word_lookup: Callable[[list[str]], set[str]] | None = None,
) -> PreflightResult:
    """Run preflight checks for one lesson entry.

    Verifies availability, record kind, and lock integrity.
    If any gap is found, status is 'evidence_gap', passed is False, and
    gap report is written atomically (0o644) to gap_report_path if specified.
    quote_word_lookup replaces the VESUM lookup of quote words (tests); an unreadable
    VESUM is a ``quote_bytes`` gap, never a pass.
    """
    gaps: list[Gap] = []
    steps = plan_entry.get("steps", [])
    first_step_id = steps[0].get("id", "s1") if steps else "s1"

    # 1. Lock integrity checks (#8431 §4, Finding 3)
    if pack_path is not None:
        if not pack_path.is_file():
            gaps.append(Gap(step=first_step_id, need="pack_missing", detail=f"pack file {pack_path} does not exist"))
        elif not lock.check(pack_path):
            gaps.append(Gap(step=first_step_id, need="pack_lock", detail=f"pack lock mismatch for {pack_path}"))

    if words_path is not None:
        if not words_path.is_file():
            gaps.append(Gap(step=first_step_id, need="words_missing", detail=f"word store {words_path} does not exist"))
        elif not lock.check(words_path):
            gaps.append(Gap(step=first_step_id, need="words_lock", detail=f"words lock mismatch for {words_path}"))

    # Validate the module union before the writer call. Isolated callers supply one lesson.
    if pack and pack.get("images"):
        tree = repo_root or REPO_ROOT
        try:
            plan = {"lessons": [plan_entry]}
            if level and slug:
                base = plans_dir or tree / "curriculum/l2-uk-en/lesson-plans" / level
                plan = yaml.safe_load(read_plan_text(base / f"{slug}.yaml"))
            pack_module.check_planned_images(
                pack["images"], plan, evidence_dir or tree, tree, words=word_store or {"words": []}
            )
        except (PlanError, ValueError, OSError, yaml.YAMLError) as exc:
            gaps.append(Gap(step=first_step_id, need="image", detail=str(exc)))

    # Recomputing a lesson lock also parses the plan. A rejected picture input is already a hard gap.
    if level is not None and slug is not None and not any(g.need == "image" for g in gaps):
        resolved_repo_root = repo_root or REPO_ROOT
        resolved_plans_dir = plans_dir
        resolved_evidence_dir = evidence_dir or (pack_path.parent if pack_path is not None else None)
        ok, diff = lesson_lock.check_lesson_lock(
            level,
            slug,
            plans_dir=resolved_plans_dir,
            evidence_dir=resolved_evidence_dir,
            repo_root=resolved_repo_root,
        )
        if not ok:
            gaps.append(
                Gap(
                    step=first_step_id,
                    need="lesson_lock",
                    detail=f"lesson lock check failed for {level}/{slug}: {diff}",
                )
            )

    # Fail closed if pack or word_store is missing
    if pack is None and pack_path is None:
        gaps.append(Gap(step=first_step_id, need="pack_missing", detail="pack dictionary not provided"))
    if word_store is None and words_path is None:
        gaps.append(Gap(step=first_step_id, need="words_missing", detail="word store dictionary not provided"))

    # 2. Index pack records and their containing lists
    pack_records: dict[str, dict[str, Any]] = {}
    record_list_map: dict[str, str] = {}
    if pack is not None:
        for list_name in pack_module.PACK_RECORD_LISTS:
            for rec in pack.get(list_name) or []:
                if isinstance(rec, dict) and "id" in rec:
                    rid = rec["id"]
                    pack_records[rid] = rec
                    record_list_map[rid] = list_name

    # 3. Index word store records
    store_records: dict[str, dict[str, Any]] = {}
    if word_store is not None:
        for rec in word_store.get("words") or []:
            if isinstance(rec, dict) and "id" in rec:
                store_records[rec["id"]] = rec

    # 4. Check step needs by record kind (containing pack list) and existence
    quote_records: dict[str, str] = {}  # quote record id -> first step that needs it
    for step in steps:
        step_id = step.get("id", "")
        needs = step.get("needs") or []
        if step.get("paradigm") and "paradigm" not in needs:
            needs = [*needs, "paradigm"]
        step_evidence = step.get("evidence") or []
        step_ref = step.get("ref")
        step_explains = step.get("explains") or []

        all_step_citations: list[str] = list(step_evidence) + list(step_explains)
        if step_ref and step_ref not in all_step_citations:
            all_step_citations.append(step_ref)

        for need in needs:
            if need in _NEED_TO_PACK_LIST:
                expected_list = _NEED_TO_PACK_LIST[need]

                citation_candidates = list(all_step_citations)
                # For error need, also inspect step activities error_refs
                if need == "error":
                    step_activities = step.get("practice") or []
                    for act in plan_entry.get("activities", []):
                        if act.get("id") in step_activities:
                            for eref in act.get("error_refs") or []:
                                if eref not in citation_candidates:
                                    citation_candidates.append(eref)

                matching_records = [rid for rid in citation_candidates if record_list_map.get(rid) == expected_list]

                if matching_records:
                    if need == "quote":
                        for rid in matching_records:
                            try:
                                publication.quote_attribution(pack_records[rid], source_registry, repo_root=repo_root)
                            except ValueError as exc:
                                gaps.append(Gap(step=step_id, need="publication_right", detail=str(exc)))
                            quote_records.setdefault(rid, step_id)
                else:
                    # No record found in expected_list
                    mismatched = [
                        rid
                        for rid in citation_candidates
                        if rid in pack_records and record_list_map.get(rid) != expected_list
                    ]
                    missing = [rid for rid in citation_candidates if rid not in pack_records]

                    if mismatched:
                        for rid in mismatched:
                            actual_list = record_list_map[rid]
                            gaps.append(
                                Gap(
                                    step=step_id,
                                    need=need,
                                    detail=f"record {rid} cited for {need} found in list '{actual_list}', expected '{expected_list}'",
                                )
                            )
                    elif missing:
                        for rid in missing:
                            gaps.append(
                                Gap(
                                    step=step_id,
                                    need=need,
                                    detail=f"{need} record {rid} missing from pack",
                                )
                            )
                    else:
                        gaps.append(
                            Gap(
                                step=step_id,
                                need=need,
                                detail=f"step {step_id} needs {need} but cites no record",
                            )
                        )

            elif need == "image":
                if not any(rid.startswith("I-") for rid in all_step_citations):
                    gaps.append(Gap(step=step_id, need="image", detail=f"step {step_id} needs image but cites no I- record"))

            elif need == "paradigm":
                paradigm = step.get("paradigm")
                if not paradigm:
                    gaps.append(
                        Gap(
                            step=step_id,
                            need="paradigm",
                            detail=f"step {step_id} needs paradigm but carries no paradigm block",
                        )
                    )
                else:
                    wid = paradigm.get("word")
                    if not wid or wid not in store_records:
                        gaps.append(
                            Gap(step=step_id, need="word_form", detail=f"paradigm word {wid} missing from word store")
                        )
                    else:
                        w_rec = store_records[wid]
                        p_forms = paradigm.get("forms") or []
                        for p_tag in p_forms:
                            chosen_form = form_for_tag(w_rec, p_tag)
                            if chosen_form is None:
                                gaps.append(
                                    Gap(
                                        step=step_id,
                                        need="word_form",
                                        detail=f"paradigm form tag {p_tag} not found in {wid}",
                                    )
                                )
                            elif chosen_form.get("stress_source") == "pending":
                                gaps.append(
                                    Gap(
                                        step=step_id,
                                        need="cited_form_stress_pending",
                                        detail=f"word_store: cited paradigm form {chosen_form.get('form')!r} ({p_tag}) in {wid} has pending stress",
                                    )
                                )

        # Every cited picture, needed or not, must be a locked record whose file still matches (#13687).
        for rid in dict.fromkeys(all_step_citations):
            if not rid.startswith("I-"):
                continue
            if record_list_map.get(rid) != "images":
                gaps.append(Gap(step=step_id, need="image", detail=f"image record {rid} missing from pack images"))

    # 4a. Owned attributed excerpts (#10106): the lesson's prints against its registry budget and the
    # combined-tree course caps (this lesson replaces its own on-disk counterpart; nothing counts twice).
    if pack is not None:
        gaps += _excerpt_budget_gaps(
            plan_entry,
            pack_records,
            record_list_map,
            source_registry,
            first_step_id,
            module=f"{level}/{slug}" if level and slug else "preflight",
            repo_root=repo_root,
        )

    # 4b. Quote bytes the engine would print verbatim (#9487 C12): the quotes steps need and the quotes an activity
    # focus declares as its host (plan-validate C12 reads the same hosts), at the step whose practice links it.
    linked_at = {item: step.get("id", "") for step in steps for item in step.get("practice") or []}
    for activity in plan_entry.get("activities") or []:
        for rid in quote_bytes.quote_host_refs(activity.get("focus") or ""):
            if record_list_map.get(rid) == "texts":
                quote_records.setdefault(rid, linked_at.get(activity.get("id"), first_step_id))
    gaps += _quote_byte_gaps(quote_records, pack_records, store_records, quote_word_lookup)

    # 5. Check forms bound by the plan for non-pending stress (R-23). A bare word ID
    # cites its printed headword. The post-draft gate checks inflections the writer chooses.
    inv = plan_entry.get("inventory") or {}
    vocab = inv.get("vocabulary") or {}
    cited_tags: dict[str, set[str]] = defaultdict(set)
    cited_words: dict[str, None] = {}
    for field in ("core", "incidental"):
        for item in vocab.get(field) or []:
            if isinstance(item, dict) and (wid := item.get("evidence")):
                cited_words[wid] = None
                if field == "core":
                    cited_tags[wid].update(item.get("forms") or [])
    for activity in plan_entry.get("activities") or []:
        cited_words.update(dict.fromkeys(activity.get("targets") or []))
    cited_words.update(dict.fromkeys(vocab.get("recycled") or []))
    cited_words.update(dict.fromkeys((plan_entry.get("practice") or {}).get("stress") or []))

    cited_spellings: dict[str, set[str]] = defaultdict(set)
    for wid in cited_words:
        record = store_records.get(wid, {})
        if record.get("kind") == "formula":
            for part in record["parts"]:
                cited_spellings[part["word"]].add(lookup_form(part["form"]).casefold())
        elif headword := printed(record):
            cited_spellings[wid].add(lookup_form(headword).casefold())
    dialogue = plan_entry.get("dialogue") or {}
    for field in ("speakers", "places"):
        for item in dialogue.get(field) or []:
            if (wid := item.get("evidence")) and (name := item.get("name")):
                cited_spellings[wid].add(lookup_form(name).casefold())

    for wid in dict.fromkeys((*cited_tags, *cited_spellings)):
        record = store_records.get(wid, {})
        forms = record.get("forms") or []
        tags = cited_tags.get(wid, set())
        chosen_by_tag = {tag: chosen for tag in tags if (chosen := form_for_tag(record, tag)) is not None}
        spellings = cited_spellings.get(wid, set())
        for form in forms:
            if form.get("stress_source") != "pending":
                continue
            tag = form["tags"]
            spelling = form["form"]
            matches_tag = form is chosen_by_tag.get(tag)
            matches_spelling = learner_usable(form) and lookup_form(spelling).casefold() in spellings
            if matches_tag or matches_spelling:
                gaps.append(
                    Gap(
                        step=first_step_id,
                        need="cited_form_stress_pending",
                        detail=f"word_store: cited form {spelling!r} ({tag}) of word {wid} ({record.get('lemma')}) has pending stress",
                    )
                )

    # 6. Compute homographs via resolver restricted to lesson's allowed words (#8431 §8.2, Finding 12)
    if allowlist is not None:
        homographs = compute_homographs(allowlist)
    elif word_store is not None:
        lesson_wids: set[str] = set()
        if learner_state is not None:
            if hasattr(learner_state, "all_allowed_ids"):
                lesson_wids.update(learner_state.all_allowed_ids)
            elif isinstance(learner_state, dict):
                lesson_wids.update(learner_state.get("all_allowed_ids", []))
                lesson_wids.update(learner_state.get("base_ids", []))
                lesson_wids.update(learner_state.get("core_ids", {}).keys())
                lesson_wids.update(learner_state.get("name_ids", {}).keys())

        # Collect word IDs cited in inventory
        for item in vocab.get("core", []):
            if isinstance(item, dict) and "evidence" in item:
                lesson_wids.add(item["evidence"])
        for item in vocab.get("incidental", []):
            if isinstance(item, dict) and "evidence" in item:
                lesson_wids.add(item["evidence"])
        for r in vocab.get("recycled") or []:
            lesson_wids.add(r)

        # Collect words in paradigms
        for step in steps:
            paradigm = step.get("paradigm")
            if isinstance(paradigm, dict) and "word" in paradigm:
                lesson_wids.add(paradigm["word"])

        # Construct allowlist only from lesson's allowed records
        store_words_all = word_store.get("words") or []
        filtered_words = [w for w in store_words_all if w.get("id") in lesson_wids] if lesson_wids else store_words_all

        constructed_allowlist = Allowlist.from_records(
            filtered_words,
            words_lock=words_lock_sha256,
            label="preflight",
        )
        homographs = compute_homographs(constructed_allowlist)
    else:
        homographs = []

    passed = len(gaps) == 0
    status = "ok" if passed else "evidence_gap"

    res = PreflightResult(
        passed=passed,
        status=status,
        gaps=gaps,
        homographs=homographs,
        homograph_count=len(homographs),
    )

    if not passed and gap_report_path is not None:
        gap_report_path = Path(gap_report_path)
        gap_report_path.parent.mkdir(parents=True, exist_ok=True)
        # Atomic write with mode 0o644 (#8431 §4, Finding 4 & 11)
        lock.atomic_write(gap_report_path, res.render_gap_report().encode("utf-8"))

    return res
