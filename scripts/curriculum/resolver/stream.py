"""resolve(expanded, allowlist, sources) -> ResolutionStream.

For every token: its class, its candidate records, what deterministic
narrowing left, and the features all candidates share. Nothing is guessed.
A token gets a `selected` record only through narrowing to one record here,
or later through a recorded answer (receipts.py). Two runs over the same
document, allowlist and sources give byte-identical streams.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from scripts.curriculum.evidence import lock, tags
from scripts.curriculum.evidence.word_records import is_formula
from scripts.verification import stress

from . import ambiguity, codes
from .classify import Classified, classify_unit, is_proper_noun
from .inputs import Allowlist, ExpandedDocument, ResolverError, Unit
from .narrow import (
    Candidate,
    FormIndex,
    capitalised_lemma,
    common_features,
    display_attested,
    display_spellings,
    lookup_keys,
)
from .tokenize import HYPHENS, SENTENCE_END, tokenize

PROGRESS_EVERY = 500
REPO_ROOT = Path(__file__).resolve().parents[3]


@dataclass
class ResolutionStream:
    lesson: dict[str, Any]
    inputs: dict[str, str]
    tokens: list[dict[str, Any]]
    failures: list[dict[str, Any]] = field(default_factory=list)
    reports: list[dict[str, Any]] = field(default_factory=list)

    def counts(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for token in self.tokens:
            counts[token["class"]] = counts.get(token["class"], 0) + 1
        return dict(sorted(counts.items()))

    def open_tokens(self) -> list[dict[str, Any]]:
        return [t for t in self.tokens if t["class"] in codes.OPEN_CLASSES]

    def to_dict(self) -> dict[str, Any]:
        return {
            "stream_schema": 1,
            "lesson": self.lesson,
            "inputs": self.inputs,
            "counts": self.counts(),
            "tokens": self.tokens,
            "failures": self.failures,
            "reports": self.reports,
        }

    def to_bytes(self) -> bytes:
        return lock.yaml_bytes(self.to_dict())


def source_inputs(expanded: ExpandedDocument, allowlist: Allowlist, sources: Any) -> dict[str, str]:
    vesum_digest, _metadata = sources._vesum_identity()
    return {
        "expanded_sha256": expanded.sha256,
        "allowlist_sha256": allowlist.sha256,
        "words_lock": allowlist.words_lock,
        "vesum": vesum_digest,
        "trie_digest": stress.source_info()["digest"],
    }


def _entry(item: Classified) -> dict[str, Any]:
    return {
        "unit": item.unit.locator(),
        "unit_index": item.unit.index,
        "role": item.unit.role,
        "offset": item.token.start,
        "token": item.token.text,
        "lookup": item.token.lookup,
        "surface": item.surface,
        "class": None,
        "candidates": [],
        "readings": [],
        "features": [],
        "selected": None,
        "provenance": "deterministic",
    }


DISPLAY = codes.skipped(codes.ABOUT_DISPLAY)


def _directly_after_preposition(text: str, previous: tuple[Classified, list[Candidate]], item: Classified) -> bool:
    """Whether only spaces separate the token from a token every candidate of which is a preposition record."""
    before, candidates = previous
    gap = text[before.token.end : item.token.start]
    return gap.isspace() and bool(candidates) and all(c.record.get("pos") == "prep" for c in candidates)


def _affix_sides(item: Classified) -> tuple[bool, bool]:
    """Whether the span marks the token as an affix: a hyphen before it, after it (`-еньк-`, `-ечок`, `за-`)."""
    text, token = item.unit.text, item.token
    return (
        token.start > 0 and text[token.start - 1] in HYPHENS,
        token.end < len(text) and text[token.end] in HYPHENS,
    )


def display_keys(item: Classified) -> list[str]:
    """The spellings VESUM is asked for a display term; an affix is never looked up (`_decide_display`)."""
    return [] if any(_affix_sides(item)) else display_spellings(item.token.lookup)


def _block(unit: Unit) -> tuple[Any, ...]:
    return (unit.tab, unit.step, unit.activity, unit.item, unit.block)


def _sentence(units: Sequence[Unit], index: int) -> tuple[list[int], str]:
    """The quoted-term units of the sentence holding `units[index]`, and its other text.

    The sentence runs, within the unit's block, from the last sentence end (. ! ? …) before the unit to the first
    after it; only text outside quoted terms ends a sentence."""
    key = _block(units[index])
    quoted, other = [index], []
    i = index - 1
    while i >= 0 and _block(units[i]) == key:
        text = units[i].text
        if units[i].role == "quoted_term":
            quoted.append(i)
        else:
            cut = max(text.rfind(ch) for ch in SENTENCE_END)
            other.append(text[cut + 1 :])
            if cut >= 0:
                break
        i -= 1
    i = index + 1
    while i < len(units) and _block(units[i]) == key:
        text = units[i].text
        if units[i].role == "quoted_term":
            quoted.append(i)
        else:
            ends = [found for found in (text.find(ch) for ch in SENTENCE_END) if found >= 0]
            other.append(text[: min(ends)] if ends else text)
            if ends:
                break
        i += 1
    return sorted(quoted), " ".join(other)


def _decide_display(
    display: list[tuple[dict[str, Any], Classified]],
    tokens: list[dict[str, Any]],
    expanded: ExpandedDocument,
    analyses: dict[str, list[dict[str, Any]]],
) -> None:
    """Admit or fail an about lesson's display terms: quoted-term tokens no allowlist record spells.

    A display term is admitted (`skipped:about_display`: printed as written, without a record or a stress mark) when
    VESUM attests it and its sentence carries English. An affix is attested when an admitted display word or a
    record-resolved word of the same sentence contains it at the position its hyphens mark (`-еньк-` inside the word,
    `-ечок` at its end, `за-` at its start). The English is checked as present, not as a correct gloss: that is the
    lesson review's (writer contract §2a)."""
    units = expanded.units
    sentences: dict[int, tuple[list[int], bool]] = {}

    def sentence(index: int) -> tuple[list[int], bool]:
        if index not in sentences:
            quoted, other = _sentence(units, index)
            sentences[index] = (quoted, any(token.kind == "latin" for token in tokenize(other)))
        return sentences[index]

    words = [(entry, item) for entry, item in display if not any(_affix_sides(item))]
    affixes = [(entry, item) for entry, item in display if any(_affix_sides(item))]
    for entry, item in words:
        found = {key: analyses.get(key, []) for key in display_keys(item)}
        entry["analyses"] = found
        if display_attested(item.token.lookup, {key for key, rows in found.items() if rows}):
            entry["class"] = DISPLAY
            continue
        described = "; ".join(
            f"{key}: {', '.join(sorted({f'{a["lemma"]} ({a["pos"]})' for a in rows})) or 'none'}"
            for key, rows in found.items()
        )
        entry["class"] = codes.DISPLAY_UNATTESTED
        entry["message"] = (
            f"about lesson display term {item.token.text!r} has no allowlist record and VESUM does not attest it; "
            f"VESUM analyses by spelling: {described}"
        )
    by_unit: dict[int, list[dict[str, Any]]] = {}
    for token in tokens:
        by_unit.setdefault(token["unit_index"], []).append(token)
    affix_ids = {id(entry) for entry, _item in affixes}
    for entry, item in affixes:
        before, after = _affix_sides(item)
        affix = item.token.lookup.casefold()
        grounding = [
            token["lookup"].casefold()
            for index in sentence(item.unit.index)[0]
            for token in by_unit.get(index, [])
            if id(token) not in affix_ids and (token["class"] == DISPLAY or token["candidates"])
        ]
        if any(
            len(word) > len(affix)
            and (
                (before and after and affix in word[1:-1])
                or (before and not after and word.endswith(affix))
                or (after and not before and word.startswith(affix))
            )
            for word in grounding
        ):
            entry["class"] = DISPLAY
            continue
        entry["class"] = codes.DISPLAY_UNATTESTED
        entry["message"] = (
            f"about lesson display affix {item.unit.text!r} is not part of an attested word quoted in its sentence "
            "at the position its hyphens mark"
        )
    for entry, item in display:
        if entry["class"] != DISPLAY:
            continue
        if sentence(item.unit.index)[1]:
            # Only an admitted term is a skipped surface: consumers skip that surface before reading the class.
            entry["surface"] = codes.SKIPPED
        else:
            entry["class"] = codes.DISPLAY_UNGLOSSED
            entry["message"] = (
                f"about lesson display term {item.token.text!r} has no allowlist record and its sentence carries "
                "no English to gloss it"
            )


def resolve(
    expanded: ExpandedDocument,
    allowlist: Allowlist,
    sources: Any,
    *,
    report: Callable[[str], None] | None = None,
    source_quote_units: frozenset[int] = frozenset(),
) -> ResolutionStream:
    # The engine supplies only occurrences verified against the step's evidence,
    # quote block, provenance and exact pack span. No allowlist record is added.
    inputs = source_inputs(expanded, allowlist, sources)
    index = FormIndex(allowlist)
    mapper = tags.TagMapper(report=report)
    cross_check = ambiguity.StressCrossCheck(sources)
    after_preposition = ambiguity.PrepositionStress(sources)
    classified: list[Classified] = []
    tokens: list[dict[str, Any]] = []
    reports: list[dict[str, Any]] = []
    outside: list[tuple[dict[str, Any], Classified]] = []
    display: list[tuple[dict[str, Any], Classified]] = []
    unit_batches = [(unit, classify_unit(unit, allowlist)) for unit in expanded.units]
    total = sum(len(batch) for _, batch in unit_batches)
    position = 0
    for unit, unit_items in unit_batches:
        pinned_formula_id: str | None = None
        if unit.tab == "slovnyk" and unit.role == "record_print" and isinstance(unit.block, str):
            for prefix in ("core_", "inc_"):
                if unit.block.startswith(prefix):
                    candidate_id = unit.block[len(prefix) :]
                    if is_formula(allowlist.records.get(candidate_id)):
                        pinned_formula_id = candidate_id
                    break
        lookup_tokens = [item.token if item.needs_lookup else None for item in unit_items]
        formula_usable, formula_marked, multiword_positions = index.formula_matches(
            unit.text, lookup_tokens, record_id=pinned_formula_id
        )
        previous: tuple[Classified, list[Candidate]] | None = None
        for idx, item in enumerate(unit_items):
            position += 1
            classified.append(item)
            entry = _entry(item)
            if not item.needs_lookup:
                entry["class"] = item.final
                if item.surface == codes.GLOSS_REF:
                    entry["candidates"] = [item.token.lookup] if item.final == codes.RESOLVED else []
                    if item.final == codes.RESOLVED:
                        entry["selected"] = {"record": item.token.lookup, "forms": [], "stressed": None}
                if item.message:
                    entry["message"] = item.message
                previous = None
            else:
                f_cands = formula_usable.get(idx, [])
                l_cands = index.candidates(item.token)
                if f_cands and (pinned_formula_id is not None or idx in multiword_positions or not l_cands):
                    candidates = f_cands
                elif f_cands:
                    candidates = l_cands + f_cands
                else:
                    candidates = l_cands
                if previous is not None and _directly_after_preposition(unit.text, previous, item):
                    candidates = after_preposition(candidates, previous[0].token.lookup)
                previous = (item, candidates)
                name_match = any(c.record_id in allowlist.name_ids for c in candidates)
                cap_match = index.capitalised_match(item.token) or any(
                    capitalised_lemma(c.record) for c in f_cands
                )
                if is_proper_noun(item.token, capitalised_record_match=cap_match, name_match=name_match):
                    entry["surface"] = codes.PROPER_NOUN
                if not candidates and item.unit.index in source_quote_units:
                    entry["surface"] = codes.SKIPPED
                    entry["class"] = codes.skipped("source_quote")
                elif (
                    allowlist.display_terms
                    and item.unit.role == "quoted_term"
                    and (not candidates or any(_affix_sides(item)))
                ):
                    # An affix is never a word, even when a record spells the same letters (-в, в).
                    display.append((entry, item))
                elif not candidates:
                    entry["class"] = codes.LEMMA_OUTSIDE_STATE
                    marked = index.marked_candidates(item.token) + formula_marked.get(idx, [])
                    if marked:
                        entry["marked"] = [
                            {"record": c.record_id, "tags": c.form["tags"], "markers": c.form.get("markers") or []}
                            for c in marked
                        ]
                    outside.append((entry, item))
                else:
                    decision = ambiguity.decide(candidates, label=allowlist.label, spelling=item.token.lookup)
                    entry["class"] = decision.klass
                    entry["candidates"] = decision.record_ids
                    entry["readings"] = [r.to_dict() for r in decision.readings]
                    entry["features"] = common_features(candidates, mapper)
                    entry["selected"] = decision.selected
                    if decision.klass in codes.OPEN_CLASSES:
                        entry["provenance"] = None
                    if decision.message:
                        entry["message"] = decision.message
                    for found in cross_check(candidates):
                        reports.append(
                            {**found, "unit": entry["unit"], "offset": entry["offset"], "token": entry["token"]}
                        )
            tokens.append(entry)
            if report and (position % PROGRESS_EVERY == 0 or position == total):
                report(f"tokens: {position}/{total}")

    keys = sorted(
        {key for _entry_, item in outside for key in lookup_keys(item.token)}
        | {key for _entry_, item in display for key in display_keys(item)}
    )
    analyses = sources.verify_words(keys).raw if keys else {}
    if display:
        _decide_display(display, tokens, expanded, analyses)
    if outside:
        for entry, item in outside:
            found = {key: analyses.get(key, []) for key in lookup_keys(item.token)}
            entry["analyses"] = found
            described = "; ".join(
                f"{key}: {', '.join(sorted({f'{a["lemma"]} ({a["pos"]})' for a in rows})) or 'none'}"
                for key, rows in found.items()
            )
            marked_note = (
                " (only marked, non-learner forms of allowlist records spell it)" if entry.get("marked") else ""
            )
            entry["message"] = (
                f"no learner-usable form of an allowlist record spells {item.token.text!r}{marked_note}; "
                f"VESUM analyses by lookup spelling (hyphenated parts included): {described}"
            )

    failures = [
        {
            "code": entry["class"],
            "unit": entry["unit"],
            "offset": entry["offset"],
            "token": entry["token"],
            "text": expanded.units[item.unit.index].text,
            "message": entry.get("message", ""),
        }
        for entry, item in zip(tokens, classified, strict=True)
        if entry["class"] in codes.FAILURE_CLASSES
    ]
    return ResolutionStream(dict(expanded.lesson), inputs, tokens, failures, reports)


# --- Files and CLI ---------------------------------------------------------------


def lesson_paths(level: str, slug: str, n: int, *, evidence_dir: Path | None = None) -> dict[str, Path]:
    root = Path(evidence_dir) if evidence_dir is not None else REPO_ROOT / f"curriculum/l2-uk-en/evidence/{level}"
    state = root / "_state" / slug
    return {
        "words": root / "_words.yaml",
        "expanded": state / f"lesson-{n}.expanded.yaml",
        "questions": state / f"lesson-{n}.questions.yaml",
        "resolutions": state / f"lesson-{n}.resolutions.yaml",
    }


def load_allowlist(
    level: str,
    slug: str,
    n: int,
    *,
    plans_dir: Path | None = None,
    evidence_dir: Path | None = None,
    allow_missing_prior: bool = False,
) -> Allowlist:
    """Planned learner state (#8414) ∪ this lesson's core ∪ incidental, by record.

    A `kind: about` lesson's allowlist also admits display terms (`Allowlist.display_terms`)."""
    from scripts.curriculum.learner_state import PlannedStateError, planned_state
    from scripts.curriculum.validate.loader import PlanError, load_plan
    from scripts.curriculum.validate.pack import load_pack

    plans_root = Path(plans_dir) if plans_dir is not None else REPO_ROOT / f"curriculum/l2-uk-en/lesson-plans/{level}"
    evidence_root = (
        Path(evidence_dir) if evidence_dir is not None else REPO_ROOT / f"curriculum/l2-uk-en/evidence/{level}"
    )
    try:
        plan = load_plan(plans_root / f"{slug}.yaml")
        position = (plan.get("arc_ref") or {}).get("position")
        if not isinstance(position, int):
            raise ResolverError(codes.INVALID_INPUT, f"plan {slug} has no arc_ref.position")
        state = planned_state(
            level,
            position,
            n,
            plans_dir=plans_root,
            evidence_dir=evidence_root,
            allow_missing_prior=allow_missing_prior,
        )
        pack_path = evidence_root / f"{slug}.yaml"
        video_models = load_pack(pack_path).video_models if pack_path.is_file() else {}
    except (PlanError, PlannedStateError) as error:
        raise ResolverError(error.code, error.message) from error
    lesson = next(item for item in plan["lessons"] if isinstance(item, dict) and item.get("n") == n)
    inventory = lesson.get("inventory") or {}
    vocabulary = inventory.get("vocabulary") or {}
    lesson_ids = {
        item["evidence"]
        for key in ("core", "incidental")
        for item in vocabulary.get(key) or []
        if isinstance(item, dict) and isinstance(item.get("evidence"), str)
    }
    words_path = lesson_paths(level, slug, n, evidence_dir=evidence_root)["words"]
    if not lock.check(words_path):
        raise ResolverError(codes.LOCK_MISMATCH, f"word store {str(words_path)!r} is absent or disagrees with its lock")
    store = yaml.safe_load(words_path.read_text(encoding="utf-8"))
    letters = set(state.letters) | set((inventory.get("phonetics") or {}).get("letters") or [])
    video_letters = {
        rid: spellings
        for rid, models in video_models.items()
        if (spellings := tuple(sorted({letter for letter in models.letters if len(letter) == 1})))
    }
    return Allowlist.from_store(
        store,
        set(state.all_allowed_ids) | lesson_ids,
        words_lock=Path(f"{words_path}.lock").read_text(encoding="ascii").strip(),
        gloss_ids=frozenset(lesson_ids),
        name_ids=frozenset(state.name_ids),
        letters=frozenset(letters),
        label=f"plan {level}/{slug} lesson {n}",
        display_terms=lesson.get("kind") == "about",
        video_letters=video_letters,
    )


def _report(message: str) -> None:
    print(f"progress: {message}", file=sys.stderr)


def _load(args: argparse.Namespace) -> tuple[ExpandedDocument, Allowlist, Any]:
    from scripts.curriculum.evidence.sources import Sources

    paths = lesson_paths(args.level, args.slug, args.n, evidence_dir=args.evidence_dir)
    expanded = ExpandedDocument.load(paths["expanded"])
    wanted = {"level": args.level, "slug": args.slug, "n": args.n}
    if expanded.lesson != wanted:
        raise ResolverError(codes.INVALID_INPUT, f"expanded document is for {expanded.lesson}, not {wanted}")
    allowlist = load_allowlist(
        args.level,
        args.slug,
        args.n,
        plans_dir=args.plans_dir,
        evidence_dir=args.evidence_dir,
        allow_missing_prior=args.allow_missing_prior,
    )
    return expanded, allowlist, Sources(vesum_db=args.vesum_db, report=_report)


def _print_failures(stream: ResolutionStream) -> None:
    for failure in stream.failures:
        print(
            f"{failure['code']}: {failure['token']!r} at {failure['unit']} offset {failure['offset']} "
            f"in {failure['text']!r}: {failure['message']}",
            file=sys.stderr,
        )


def _run(args: argparse.Namespace) -> int:
    from . import questions as questions_module
    from . import receipts

    paths = lesson_paths(args.level, args.slug, args.n, evidence_dir=args.evidence_dir)
    if args.command == "check":
        doc = receipts.check_receipts(paths["resolutions"])
        _emit(args, {"status": "ok", "path": str(paths["resolutions"]), "tokens": len(doc["tokens"])})
        return 0
    expanded, allowlist, sources = _load(args)
    with sources:
        stream = resolve(expanded, allowlist, sources, report=_report)
    summary: dict[str, Any] = {
        "lesson": stream.lesson,
        "inputs": stream.inputs,
        "counts": stream.counts(),
        "failures": len(stream.failures),
        "reports": len(stream.reports),
    }
    if args.command == "resolve":
        _print_failures(stream)
        _emit(args, stream.to_dict() if args.json else summary)
        return 1 if stream.failures else 0
    if stream.failures:
        _print_failures(stream)
        _emit(args, {**summary, "status": "failed", "error": "token failures come before any paid question"})
        return 1
    batch = questions_module.build_questions(stream, expanded, allowlist)
    if args.command == "questions":
        written = None
        if not args.dry_run:
            questions_module.write_questions(paths["questions"], batch)
            written = str(paths["questions"])
        blocking = sum(1 for q in batch["questions"] if q["blocking"])
        _emit(
            args,
            batch
            if args.json
            else {**summary, "questions": len(batch["questions"]), "blocking": blocking, "written": written},
        )
        return 0
    # apply
    if batch["questions"]:
        stored = questions_module.load_questions(paths["questions"])
        if stored != batch:
            raise ResolverError(
                codes.STALE_QUESTIONS, f"{paths['questions']} differs from the current inputs; re-emit it"
            )
        if args.answers is None or args.seat is None:
            raise ResolverError(codes.TOKEN_UNRESOLVED, "this lesson has questions: pass the answers file and --seat")
        answers = yaml.safe_load(Path(args.answers).read_text(encoding="utf-8"))
        selections = receipts.apply_answers(batch, answers, args.seat)
    else:
        selections = {}
    doc = receipts.build_receipts(stream, batch, selections, args.seat)
    written = None
    if not args.dry_run:
        receipts.write_receipts(paths["resolutions"], doc)
        written = str(paths["resolutions"])
    _emit(args, doc if args.json else {**summary, "answered": len(selections), "written": written})
    return 0


def _emit(args: argparse.Namespace, payload: dict[str, Any]) -> None:
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        for key, value in payload.items():
            print(f"{key}: {json.dumps(value, ensure_ascii=False, sort_keys=True)}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m scripts.curriculum.resolver",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description=(
            "Token resolver for fresh-build lessons (#8413 Brief B, #8431 r3 §3).\n"
            "Use after the engine writes lesson-<n>.expanded.yaml and before stress is applied;\n"
            "do NOT use on v1 modules or on text that already carries stress marks."
        ),
        epilog=(
            "Commands:\n"
            "  resolve    classify and narrow every token; read-only; exit 1 on token failures\n"
            "  questions  write lesson-<n>.questions.yaml (+ .lock), one constrained question per open token\n"
            "  apply      validate the seat's answers and write lesson-<n>.resolutions.yaml (+ .lock)\n"
            "  check      verify a resolutions file against its lock, its schema and its rules\n\n"
            "Files: curriculum/l2-uk-en/evidence/<level>/_state/<slug>/lesson-<n>.{expanded,questions,resolutions}.yaml\n"
            "Exit codes: 0 = success, 1 = failure.\n"
            "Examples:\n"
            "  .venv/bin/python -m scripts.curriculum.resolver resolve a1 sounds-and-letters 1\n"
            "  .venv/bin/python -m scripts.curriculum.resolver questions a1 sounds-and-letters 1 --dry-run --json\n"
            "  .venv/bin/python -m scripts.curriculum.resolver apply a1 sounds-and-letters 1 answers.yaml --seat agy/task-7\n\n"
            "Outcome codes:\n" + codes.help_text()
        ),
    )
    commands = parser.add_subparsers(dest="command", required=True)
    for name, text in (
        ("resolve", "Classify and narrow every token of the expanded document (read-only)."),
        ("questions", "Emit the lesson's constrained-questions batch."),
        ("apply", "Apply a seat's answers and write the resolution receipts."),
        ("check", "Check a resolutions file (lock, schema, rules)."),
    ):
        sub = commands.add_parser(name, help=text, description=text)
        sub.add_argument("level", help="level directory, e.g. a1")
        sub.add_argument("slug", help="module slug (lesson-plans/<level>/<slug>.yaml)")
        sub.add_argument("n", type=int, help="lesson number within the module")
        if name == "apply":
            sub.add_argument("answers", nargs="?", type=Path, help="answers YAML {answers: [{id, record}]}")
            sub.add_argument("--seat", help="answering seat identity from the dispatch record, e.g. agy/task-7")
        if name in ("questions", "apply"):
            sub.add_argument("--dry-run", action="store_true", help="compute and print without writing files")
        sub.add_argument("--json", action="store_true", help="machine-readable output on stdout")
        sub.add_argument("--plans-dir", type=Path, default=None, help="override lesson-plans/<level>/")
        sub.add_argument("--evidence-dir", type=Path, default=None, help="override evidence/<level>/")
        sub.add_argument("--vesum-db", type=Path, default=None, help="override the VESUM database path")
        sub.add_argument(
            "--allow-missing-prior", action="store_true", help="waive missing earlier plans (pilot authoring)"
        )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return _run(args)
    except (ResolverError, ValueError, FileNotFoundError) as error:
        code = getattr(error, "code", None) or str(error).split(":", 1)[0]
        if getattr(args, "json", False):
            print(json.dumps({"status": "failed", "code": code, "error": str(error)}, ensure_ascii=False, indent=2))
        else:
            print(f"Error: {error}", file=sys.stderr)
        return 1
