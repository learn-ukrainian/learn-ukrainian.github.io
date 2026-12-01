"""Book-meaning selection and reviewed public choices for the level sense bindings."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import yaml
from lu_machinery.common.task_store_paths import tasks_dir

from . import lock, registry, sources
from . import sense_bindings as bindings


def validate_formula_record(word: dict, store: dict, evidence: Path, api: sources.Sources) -> None:
    """Keep part W-ids bound to their locked append-only lexical allocations."""
    lock.require(evidence / "_words.yaml")
    bindings.formulas.validate(word, {w["id"]: w for w in store["words"]}, api)
    try:
        registry.check_store(registry.load(evidence / "_words.registry.yaml"), store["words"])
    except ValueError as exc:
        raise ValueError("formula_part_identity_invalid") from exc


def select_store(
    store: dict, inventory: list[dict], book: dict, api: sources.Sources, *, attested: bindings.Context | None = None
) -> tuple[dict[str, dict], list[dict]]:
    """Anna's dictionary chooses the English of each word it prints; formulas take their printed row.

    ``book`` is the extracted meanings file by locator (``sense_bindings.reference_meanings``).
    """
    words = [w for w in store["words"] if w.get("kind") != "formula"]
    rows = api.gloss_rows((w["lemma"], w["pos"]) for w in words).raw
    kaikki = api.kaikki_rows(w["lemma"] for w in words).raw
    context = bindings.Context(store["level"], {}, inventory)
    selected, decisions = {}, []
    for word in words:
        binding, decision = bindings.book_word_binding(
            word, context, book, rows.get((word["lemma"], word["pos"]), []), kaikki.get(word["lemma"])
        )
        decisions.append(decision)
        if binding:
            selected[word["id"]] = binding
    records = {w["id"]: w for w in store["words"]}
    for word in store["words"]:
        if word.get("kind") != "formula":
            continue
        bindings.formulas.validate(word, records, api)
        prior = attested.entries.get(word["id"], {}) if attested is not None else {}
        if attested is not None and "attestation" in prior:
            selection = attested.select(word, [], None, api=api)
            if selection.reason:
                raise ValueError(selection.reason)
            selected[word["id"]] = prior
            decisions.append({"word": word["id"], "evidence_id": prior["attestation"]["evidence_id"]})
            continue
        binding, decision = bindings.auto_formula_binding(word, api.formula_rows(word).raw, inventory, book)
        decisions.append(decision)
        if binding:
            selected[word["id"]] = binding
    return selected, decisions


def parser(command: str) -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog=f"sense-{command}",
        description=(
            "Select the English of each word Anna Ohoiko's Oho! A1 dictionary prints, formula atoms,\n"
            "or reviewed lexical spans. Book bindings record the book meaning with its page locator and credit."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n  .venv/bin/python -m scripts.curriculum.evidence sense-select a1\n"
            "  .venv/bin/python -m scripts.curriculum.evidence sense-select a1 --write\n"
            "  .venv/bin/python -m scripts.curriculum.evidence sense-select a1 --check\n"
            "  .venv/bin/python -m scripts.curriculum.evidence sense-select a1 --reference-meanings /path/meanings.jsonl\n"
            "  .venv/bin/python -m scripts.curriculum.evidence sense-bind a1 --word W-001 --candidates\n"
            "  .venv/bin/python -m scripts.curriculum.evidence sense-bind a1 --word W-001 --row-id 1 --span-index 0 --atom-index 0 --review-task REVIEW --author-model gpt-6.2-sol\n"
            "  .venv/bin/python -m scripts.curriculum.evidence sense-bind a1 --word W-294 --attestation RECEIPT.json\n"
            f"Inputs: sense-select reads the extracted book meanings ({bindings.MEANINGS_FILE} in this\n"
            "  checkout, else in the main checkout; --reference-meanings overrides).\n"
            "  An attestation cites a Sources row (vts:ID, balla:ID, or textbook:CHUNK). Supply its\n"
            "  SHA-256, exact supporting excerpt, and the reviewed English gloss. For a textbook,\n"
            "  supply the evidence pack slug and T-id too. Run build-words to refresh the store.\n"
            "Outputs: JSON decisions/candidates; --write updates bindings + lock; --check reselects and\n"
            "  compares with the committed bindings.\n"
            "Exit codes: 0 success; 1 invalid or stale evidence; 2 usage.\n"
            "Related: build-words, words-verify, pack-verify; docs/runbooks/reference-sense-bindings.md"
        ),
    )
    p.add_argument("level", help="Evidence level, e.g. a1")
    p.add_argument("--evidence-dir", type=Path, help="Evidence directory (default: level directory)")
    if command == "select":
        p.add_argument(
            "--reference-meanings", type=Path, help=f"Extracted book meanings JSONL (default: {bindings.MEANINGS_FILE})"
        )
        modes = p.add_mutually_exclusive_group()
        modes.add_argument(
            "--write", action="store_true", help="Update bindings and lock; report and skip stale formula bindings"
        )
        modes.add_argument(
            "--check", action="store_true", help="Reselect and require the committed bindings to equal the result"
        )
    else:
        p.add_argument("--word", required=True, help="W-id whose candidate list is the subject")
        p.add_argument("--candidates", action="store_true", help="List public dictionary candidates without writing")
        p.add_argument("--row-id", type=int, help="Dictionary row id from candidate list")
        p.add_argument("--span-index", type=int, help="Parser position from candidate list")
        p.add_argument("--atom-index", type=int, default=0, help="Atom position from candidate list (default: 0)")
        p.add_argument(
            "--attestation",
            type=Path,
            help="Formula receipt JSON with evidence_id, row_sha256, quote, gloss and, for textbooks, pack and text_id",
        )
        p.add_argument("--review-task", help="Terminal Ukrainian review dispatch id")
        p.add_argument(
            "--author-model", help="Lexical review author consistency check; identity is derived from the dispatch"
        )
    return p


def main(argv: list[str] | None = None, *, command: str = "select") -> int:
    args = parser(command).parse_args(argv)
    evidence = args.evidence_dir or bindings.ROOT / "curriculum/l2-uk-en/evidence" / args.level
    path = evidence / bindings.BINDINGS
    try:
        store = yaml.safe_load((evidence / "_words.yaml").read_text())
        context = bindings.Context.read(args.level, evidence)
        if context.invalid:
            raise ValueError("sense_bindings_invalid")
        with sources.Sources() as api:
            if command == "bind":
                word = next((w for w in store["words"] if w["id"] == args.word), None)
                if word is None:
                    raise ValueError("word_missing")
                is_formula = word.get("kind") == "formula"
                if is_formula:
                    validate_formula_record(word, store, evidence, api)
                if args.attestation is not None:
                    if (
                        not is_formula
                        or args.candidates
                        or args.atom_index
                        or any(
                            value is not None
                            for value in (args.row_id, args.span_index, args.review_task, args.author_model)
                        )
                    ):
                        raise ValueError(bindings.formulas.ATTESTATION_INVALID)
                    receipt = json.loads(args.attestation.read_text(encoding="utf-8"))
                    ref = bindings.formulas.attestation_ref(word, receipt, api, args.level, evidence, None)
                    context.entries[args.word] = {
                        "word": args.word,
                        "method": bindings.formulas.METHOD,
                        "definition_sha256": word["definition_sha256"],
                        "attestation": receipt,
                        "receipt_sha256": bindings.digest(receipt),
                    }
                    bindings.write(path, args.level, context.entries)
                    print(json.dumps({"word": args.word, "evidence_id": ref["evidence_id"], "status": "bound"}))
                    return 0
                rows = bindings.rows_for(word, api)
                pool = bindings.candidate_list(word, rows)
                if args.candidates:
                    print(
                        json.dumps(
                            {
                                "word": args.word,
                                "candidates_sha256": bindings.digest(pool),
                                "candidates": pool,
                                **(
                                    {
                                        **bindings.formulas.definition(word),
                                        "definition_sha256": word["definition_sha256"],
                                    }
                                    if word.get("kind") == "formula"
                                    else {"lemma": word["lemma"], "pos": word["pos"]}
                                ),
                            },
                            ensure_ascii=False,
                        )
                    )
                    return 0
                if word.get("kind") == "formula":
                    if None in (args.row_id, args.span_index):
                        raise ValueError("formula_coordinates_required")
                    chosen = next(
                        (
                            c
                            for c in pool
                            if c["id"] == args.row_id
                            and c["span_index"] == args.span_index
                            and c["atom_index"] == args.atom_index
                        ),
                        None,
                    )
                    context.entries[args.word] = bindings.formula_binding(word, pool, chosen)
                else:
                    if None in (args.row_id, args.span_index, args.review_task):
                        raise ValueError("review_arguments_required")
                    context.entries[args.word] = bindings.reviewed_binding(
                        word,
                        pool,
                        args.row_id,
                        args.span_index,
                        args.review_task,
                        tasks_dir(),
                        args.author_model,
                        atom_index=args.atom_index,
                    )
                bindings.write(path, args.level, context.entries)
                print(
                    json.dumps(
                        {
                            "word": args.word,
                            "id": args.row_id,
                            "span_index": args.span_index,
                            "atom_index": args.atom_index,
                            "status": "bound",
                        }
                    )
                )
                return 0
            book = bindings.reference_meanings(bindings.meanings_path(args.reference_meanings), context.inventory)
            selected, decisions = select_store(store, context.inventory, book, api, attested=context)
            if args.write:
                by_id = {w["id"]: w for w in store["words"]}
                for wid, binding in context.entries.items():
                    if binding["method"] == "reviewed.v1":
                        selected[wid] = binding
                    elif binding["method"] == "formula_row.v1":
                        if "attestation" in binding:
                            if selected.get(wid) != binding:
                                raise ValueError(bindings.formulas.ATTESTATION_INVALID)
                            continue
                        word = by_id.get(wid)
                        valid = word is not None and word.get("kind") == "formula"
                        if valid:
                            validate_formula_record(word, store, evidence, api)
                            valid = context.select(word, bindings.rows_for(word, api), None, api=api).gloss is not None
                        if not valid:
                            selected.pop(wid, None)
                            decisions = [d for d in decisions if d["word"] != wid]
                            decisions.append({"word": wid, "reason": "formula_binding_invalid"})
                            continue
                        selected[wid] = binding
                bindings.write(path, args.level, selected)
            if args.check:
                for wid, binding in context.entries.items():
                    if binding["method"] not in {"reviewed.v1", "formula_row.v1"}:
                        continue
                    word = next((w for w in store["words"] if w["id"] == wid), None)
                    if word is None:
                        raise ValueError("word_missing")
                    rows = bindings.rows_for(word, api)
                    if word.get("kind") == "formula":
                        validate_formula_record(word, store, evidence, api)
                    if binding["method"] == "formula_row.v1":
                        if context.select(word, rows, None, api=api).gloss is None:
                            raise ValueError("formula_binding_invalid")
                        # A formula chosen by the book meaning is reselected; coordinate-only
                        # bindings keep their explicit public sense choice.
                        if "meaning" in binding and selected.get(wid) != binding:
                            raise ValueError("formula_binding_reselection_failed")
                        selected.pop(wid, None)
                        continue
                    pool = bindings.candidate_list(word, rows)
                    current = bindings.reviewed_binding(
                        word,
                        pool,
                        binding["id"],
                        binding["span_index"],
                        binding["reviewer"]["task_id"],
                        tasks_dir(),
                        atom_index=binding["atom_index"],
                    )
                    if current != binding:
                        raise ValueError("review_subject_stale_or_unapproved")
                    selected.pop(wid, None)
                expected = {k: v for k, v in context.entries.items() if v["method"] == bindings.BOOK_METHOD}
                if selected != expected:
                    raise ValueError("reference_binding_reselection_failed")
            print(
                json.dumps(
                    {
                        "decisions": decisions,
                        # A lexical choice names its match; a formula choice names its row coordinates.
                        "resolved": sum("match" in d or "id" in d or "evidence_id" in d for d in decisions),
                        "book_glosses": sum(d.get("match") == "book" for d in decisions),
                        "total": len(decisions),
                    },
                    ensure_ascii=False,
                )
            )
        return 0
    except Exception as error:
        # Only controlled reason codes are reported; parse, SQLite and ledger errors
        # are named by type, never printed whole.
        safe_codes = {
            "sense_bindings_invalid",
            "word_missing",
            "review_arguments_required",
            "reference_binding_reselection_failed",
            "reference_meanings_missing",
            "reference_meanings_coverage_invalid",
            "reference_meanings_entry_invalid",
            "review_task_invalid",
            "review_author_identity_invalid",
            "review_effort_invalid",
            "review_harness_invalid",
            "review_not_done_or_unrelated",
            "review_identity_unknown",
            "review_family_invalid",
            "review_result_changed",
            "review_subject_stale_or_unapproved",
            "review_sources_unproven",
            "review_date_invalid",
            "formula_coordinates_required",
            bindings.formulas.ATTESTATION_INVALID,
            "formula_binding_invalid",
            "formula_binding_reselection_failed",
            "formula_gloss_ineligible",
            "formula_part_identity_invalid",
            "formula_vesum_unavailable",
            "formula_tokens_invalid",
            "formula_punctuation_invalid",
            "formula_token_parts_mismatch",
            "formula_part_cycle",
            "formula_part_missing_or_retired",
            "formula_part_non_lexical",
            "formula_part_ambiguous",
            "formula_part_entry_invalid",
            "formula_part_form_invalid",
            "formula_alias_unattested",
            "formula_alias_invalid",
            "formula_definition_invalid",
        }
        reason = str(error) if isinstance(error, ValueError) and str(error) in safe_codes else type(error).__name__
        print(json.dumps({"status": "failed", "reason": reason}))
        return 1
