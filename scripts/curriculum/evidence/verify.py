"""Verification of the level word store (_words.yaml and _words.registry.yaml).

Re-derives every fact from current sources; read-only.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator

if __package__ in (None, ""):  # run as a file: put the repository root on sys.path
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
    __package__ = "scripts.curriculum.evidence"

from lu_machinery.common.task_store_paths import tasks_dir

from scripts.curriculum.validate import codes as plan_codes
from scripts.curriculum.validate.loader import PlanError, read_plan_text, retirement_record
from scripts.verification import stress
from scripts.wiki.sources_db import using_connection

from . import codes, lock, pack, publication, registry, sense_bindings, sources
from .words import (
    cefr_field,
    cited_rows,
    find_plans_citing,
    is_learner_form,
    load_schema,
    needs_no_stress,
    packed_stress_reason,
    store_scheme,
    strip_combining_stress,
)

REPO_ROOT = Path(__file__).resolve().parents[3]


def _without_identity(value: Any, *, legacy: bool) -> Any:
    """Value part of a cited record: drop row_sha256 (and row_id for legacy stores, which never had it)."""
    if not isinstance(value, dict):
        return value
    dropped = {"row_sha256", "row_id"} if legacy else {"row_sha256"}
    return {key: item for key, item in value.items() if key not in dropped}


def _drift(strict: bool, errors: list[str], warnings: list[str], message: str) -> None:
    """SOURCE_CHANGED is an error under --strict and a warning otherwise; never silent."""
    line = f"{codes.SOURCE_CHANGED}: {message}"
    if strict:
        errors.append(line)
    else:
        warnings.append(line)


def verify_words_store(
    level: str,
    *,
    evidence_dir: Path | None = None,
    plans_dir: Path | None = None,
    sources_instance: sources.Sources | None = None,
    strict: bool = False,
    report: Callable[[str], None] | None = None,
) -> dict[str, Any]:
    """Verify an existing level word store against sources, ledger, and lock."""
    evidence_base = (
        Path(evidence_dir) if evidence_dir is not None else REPO_ROOT / "curriculum/l2-uk-en/evidence" / level
    )
    plans_base = Path(plans_dir) if plans_dir is not None else REPO_ROOT / "curriculum/l2-uk-en/lesson-plans" / level
    retirement_record(plans_base)

    binding_context = sense_bindings.Context.read(level, evidence_base)
    store_path = evidence_base / "_words.yaml"
    registry_path = evidence_base / "_words.registry.yaml"

    errors: list[str] = []
    warnings: list[str] = []
    not_checked: list[str] = []

    if not store_path.is_file():
        return {
            "status": "failed",
            "level": level,
            "errors": [f"{codes.SOURCE_UNAVAILABLE}: store file missing at {store_path}"],
            "warnings": [],
        }

    if not registry_path.is_file():
        return {
            "status": "failed",
            "level": level,
            "errors": [f"{codes.SOURCE_UNAVAILABLE}: registry file missing at {registry_path}"],
            "warnings": [],
        }

    # 1. Lock checks
    if not lock.check(store_path):
        errors.append(f"{codes.LOCK_MISMATCH}: store file lock mismatch: {store_path}")
    if not lock.check(registry_path):
        errors.append(f"{codes.LOCK_MISMATCH}: registry file lock mismatch: {registry_path}")

    # 2. Schema check
    try:
        store_doc = yaml.safe_load(store_path.read_text(encoding="utf-8"))
        if not isinstance(store_doc, dict):
            errors.append(f"{codes.INVALID_REQUEST}: {store_path} is not a valid YAML mapping")
            return {
                "status": "failed",
                "level": level,
                "errors": errors,
                "warnings": warnings,
            }
        schema = load_schema("evidence-words-v1.schema.json")
        validator = Draft202012Validator(schema)
        schema_errs = list(validator.iter_errors(store_doc))
        for err in schema_errs:
            errors.append(f"{codes.FORM_MISMATCH}: schema error: {err.message}")
    except Exception as exc:
        errors.append(f"{codes.INVALID_REQUEST}: failed parsing {store_path}: {exc}")
        return {
            "status": "failed",
            "level": level,
            "errors": errors,
            "warnings": warnings,
        }

    # 3. Registry check
    try:
        registry_records = registry.load(registry_path)
        registry.check_store(registry_records, store_doc.get("words", []))
    except Exception as exc:
        errors.append(str(exc))

    owns_sources = False
    if sources_instance is None:
        sources_instance = sources.Sources(report=report)
        owns_sources = True

    try:
        # 4. Compare source versions
        built_with = store_doc.get("built_with", {})
        current_vesum = sources_instance._vesum_identity()[0]
        with using_connection(sources_instance._db()):
            current_stress = stress.source_info()
        current_trie = current_stress.get("trie_digest", current_stress["digest"])
        current_overrides = (
            sources._file_hash(stress.STRESS_OVERRIDES_PATH) if stress.STRESS_OVERRIDES_PATH.exists() else None
        )
        source_version_changed = (
            built_with.get("vesum") != current_vesum
            or built_with.get("trie") != current_trie
            or ("ulif" in current_stress and built_with.get("ulif_forms") != current_stress["ulif"]["digest"])
            or ("overrides_sha256" in built_with and built_with["overrides_sha256"] != current_overrides)
        )
        if source_version_changed:
            _drift(strict, errors, warnings, "word-store stress source identity changed; rebuild its proof")

        # 4b. sources.db identity scheme (rows-v2: cited rows; file-v1: retired file digest)
        scheme = store_scheme(store_doc)
        legacy = scheme != sources.SOURCES_DB_SCHEME
        if legacy:
            msg = (
                f"{codes.LEGACY_IDENTITY}: built_with.sources_db is a file digest ({scheme}); "
                f"rebuild the store for {sources.SOURCES_DB_SCHEME}"
            )
            if strict:
                errors.append(msg)
            else:
                warnings.append(msg)
        else:
            recorded_aggregate = sources.aggregate_digest(
                pair for word in store_doc.get("words", []) for pair in cited_rows(word)
            )
            if recorded_aggregate != built_with.get("sources_db"):
                errors.append(
                    f"{codes.LOCK_MISMATCH}: built_with.sources_db {str(built_with.get('sources_db'))[:12]}... "
                    f"does not aggregate the recorded row_sha256 values ({recorded_aggregate[:12]}...)"
                )
        rows_drifted_total = 0

        pending_forms_count = 0
        override_forms_count = 0
        unresolved_uncited_count = 0
        total_forms = 0

        words_list = store_doc.get("words", [])
        kaikki_result = sources_instance.kaikki_rows(
            word["lemma"] for word in words_list if word.get("kind") != "formula"
        )
        if any(isinstance(word.get("gloss_source"), str) for word in words_list) and (
            "kaikki_content_sha256" not in built_with or "kaikki_attribution" not in built_with
        ):
            errors.append(
                f"{codes.GLOSS_MISMATCH}: new gloss provenance requires Kaikki header identity and attribution"
            )
        if "kaikki_content_sha256" in built_with and built_with["kaikki_content_sha256"] != kaikki_result.content_hash:
            _drift(strict, errors, warnings, "Kaikki side DB content identity changed")
        if "kaikki_attribution" in built_with and built_with["kaikki_attribution"] != sources.KAIKKI_ATTRIBUTION:
            errors.append(f"{codes.GLOSS_MISMATCH}: Kaikki attribution changed")

        # Check numeric ID ordering
        prev_num = 0
        for w in words_list:
            cur_num = registry.number(w["id"])
            if cur_num <= prev_num:
                errors.append(f"{codes.REGISTRY_MISMATCH}: word ids not in strictly increasing order: {w['id']}")
            prev_num = cur_num

        for word in words_list:
            if word.get("kind") == "formula":
                try:
                    sense_bindings.formulas.validate(word, {w["id"]: w for w in words_list}, sources_instance)
                    selection = binding_context.select(
                        word, sense_bindings.rows_for(word, sources_instance), None, api=sources_instance
                    )
                    if selection.reason:
                        (
                            errors
                            if word.get("gloss_en") or selection.reason != "formula_binding_missing"
                            else warnings
                        ).append(f"{word['id']}: {selection.reason}")
                    if (
                        word.get("gloss_en") != selection.gloss
                        or word.get("gloss_ref") != selection.ref
                        or word.get("gloss_source") != selection.source
                        or word.get("gloss_basis") != selection.basis
                    ):
                        errors.append(f"{word['id']}: formula_binding_invalid")
                    unchecked = sense_bindings.local_proof(binding_context.entries.get(word["id"], {}))
                    if unchecked:
                        warnings.append(f"{word['id']}: {sense_bindings.CI_NOTICE}")
                        not_checked.append(f"{word['id']}:{unchecked}")
                except (ValueError, OSError, KeyError) as exc:
                    errors.append(f"{word['id']}: {exc}")
                continue
            word_id = word["id"]
            lemma = word["lemma"]
            pos = word["pos"]
            entry = word.get("entry")

            word_rows_drifted = False

            def cited_row_check(
                label: str, stored: Any, expected: Any, *, word_id: str = word_id, lemma: str = lemma
            ) -> None:
                """rows-v2 per-record identity: missing → FORM_MISMATCH; drift → SOURCE_CHANGED."""
                nonlocal word_rows_drifted
                if legacy or not isinstance(stored, dict):
                    return
                recorded = stored.get("row_sha256")
                if not recorded:
                    errors.append(f"{codes.FORM_MISMATCH}: {label} of {word_id} ({lemma}) has no row_sha256")
                    return
                current = expected.get("row_sha256") if isinstance(expected, dict) else None
                if current is None:
                    word_rows_drifted = True
                    _drift(
                        strict, errors, warnings, f"{label} of {word_id} ({lemma}): cited row missing at its locator"
                    )
                elif current != recorded:
                    word_rows_drifted = True
                    _drift(
                        strict,
                        errors,
                        warnings,
                        f"{label} of {word_id} ({lemma}): cited row changed "
                        f"(recorded {recorded[:12]}..., current {current[:12]}...)",
                    )

            # Check CEFR against source
            cefr_hits = sources_instance.cefr_levels([lemma]).raw.get(lemma, [])
            exact_cefr = next((h for h in cefr_hits if sources.normalize_spelling(h.get("word", "")) == lemma), None)
            expected_cefr = None
            if exact_cefr and exact_cefr.get("level") in {"A1", "A2", "B1", "B2", "C1", "C2"}:
                expected_cefr = cefr_field(exact_cefr)

            stored_cefr = word.get("cefr")
            if _without_identity(stored_cefr, legacy=legacy) != _without_identity(expected_cefr, legacy=legacy):
                errors.append(
                    f"{codes.CEFR_MISMATCH}: stored CEFR {_without_identity(stored_cefr, legacy=legacy)} differs from "
                    f"source {_without_identity(expected_cefr, legacy=legacy)} for {word_id} ({lemma})"
                )
            cited_row_check("cefr", stored_cefr, expected_cefr)

            # Check Gloss against source
            gloss_rows = sources_instance.gloss_rows([(lemma, pos)]).raw.get((lemma, pos), [])
            pronoun_entry = any("pron" in str(form.get("tags", "")).split(":") for form in word.get("forms", []))
            selection = binding_context.select(
                word,
                gloss_rows,
                kaikki_result.raw.get(lemma),
                pronoun_entry=pronoun_entry,
                ulif_entries=sources_instance.ulif_entries([lemma]).raw.get(lemma, []),
            )
            if selection.reason == "reference_binding_invalid":
                errors.append(f"{codes.GLOSS_MISMATCH}: {word_id}: {selection.reason}")
            if word.get("gloss_basis") != selection.basis:
                errors.append(f"{codes.GLOSS_MISMATCH}: {word_id}: binding_basis_mismatch")
            method = binding_context.entries.get(word_id, {}).get("method")
            if method in sense_bindings.LOCAL_PROOF_METHODS:
                warnings.append(f"{word_id}: {sense_bindings.CI_NOTICE}")
                unchecked = sense_bindings.LOCAL_PROOF_METHODS[method]
                not_checked.append(f"{word_id}:{unchecked}")
            expected_gloss = selection.gloss
            expected_gloss_source = selection.source
            expected_gloss_ref = selection.ref

            stored_gloss = word.get("gloss_en")
            if stored_gloss is not None and not sources.is_learner_gloss(stored_gloss):
                errors.append(f"{codes.GLOSS_NOT_LEARNER_SENSE}: {word_id} ({lemma}): {stored_gloss!r}")
            stored_gloss_source = word.get("gloss_source")
            stored_gloss_ref = word.get(
                "gloss_ref", stored_gloss_source if isinstance(stored_gloss_source, dict) else None
            )
            expected_source_for_shape = (
                expected_gloss_ref if isinstance(stored_gloss_source, dict) else expected_gloss_source
            )
            if (
                stored_gloss != expected_gloss
                or _without_identity(stored_gloss_source, legacy=legacy)
                != _without_identity(expected_source_for_shape, legacy=legacy)
                or _without_identity(stored_gloss_ref, legacy=legacy)
                != _without_identity(expected_gloss_ref, legacy=legacy)
            ):
                errors.append(
                    f"{codes.GLOSS_MISMATCH}: stored gloss ({stored_gloss!r}, "
                    f"{_without_identity(stored_gloss_source, legacy=legacy)}) differs from source "
                    f"({expected_gloss!r}, {_without_identity(expected_source_for_shape, legacy=legacy)}) "
                    f"for {word_id} ({lemma})"
                )
            cited_row_check("gloss_source", stored_gloss_ref, expected_gloss_ref)

            # Heritage hits are copied by value; each carries the identity of the rows it was read from.
            stored_heritage = word.get("heritage")
            if isinstance(stored_heritage, list) and stored_heritage and not legacy:
                current_hits = sources_instance.heritage([lemma]).raw.get(lemma, [])
                current_digests = [hit.get("row_sha256") for hit in current_hits]
                recorded_digests = []
                for index, hit in enumerate(stored_heritage):
                    recorded = hit.get("row_sha256") if isinstance(hit, dict) else None
                    if not recorded:
                        errors.append(
                            f"{codes.FORM_MISMATCH}: heritage[{index}] of {word_id} ({lemma}) has no row_sha256"
                        )
                        continue
                    if sources.heritage_hit_digest(hit) != recorded:
                        errors.append(
                            f"{codes.LOCK_MISMATCH}: heritage[{index}] of {word_id} ({lemma}) "
                            f"does not match its own row_sha256"
                        )
                    recorded_digests.append(recorded)
                if recorded_digests and recorded_digests != current_digests:
                    word_rows_drifted = True
                    _drift(
                        strict,
                        errors,
                        warnings,
                        f"heritage of {word_id} ({lemma}): cited rows changed "
                        f"({len(recorded_digests)} recorded, {len(current_digests)} current)",
                    )

            if entry == "unresolved":
                cites = find_plans_citing(word_id, plans_base)
                if cites:
                    errors.append(f"{codes.UNRESOLVED_CITED}: unresolved word {word_id} ({lemma}) is cited by {cites}")
                else:
                    unresolved_uncited_count += 1
                rows_drifted_total += int(word_rows_drifted)
                continue

            # Resolved entry
            paradigm_res = sources_instance.inspect_lemma_forms(lemma, pos)
            forms_by_entry = paradigm_res.forms_by_entry

            # ULIF spelling group check for this word (also gates ULIF-keyed entries)
            ulif_group = sources_instance.ulif_entries([lemma]).raw.get(lemma, [])
            ulif_checked = sources_instance.ulif_group_checked(ulif_group)

            if isinstance(entry, dict) and entry.get("source") == "vesum":
                entry_id = entry.get("entry_id")
            elif isinstance(entry, dict) and entry.get("source") == "ulif":
                req_hi = entry.get("key", [None, 1])[1]
                ulif_homonym = next((e for e in ulif_group if e.get("homonym_index") == req_hi), None)
                if ulif_homonym is None:
                    errors.append(f"{codes.FORM_MISMATCH}: entry {entry} for {lemma} ({pos}) not found in ULIF")
                    continue
                if len(forms_by_entry) == 1:
                    entry_id = next(iter(forms_by_entry))
                else:
                    sorted_eids = sorted(forms_by_entry.keys())
                    if isinstance(req_hi, int) and 1 <= req_hi <= len(sorted_eids):
                        entry_id = sorted_eids[req_hi - 1]
                    else:
                        entry_id = None
            else:
                entry_id = None

            if entry_id is None or entry_id not in forms_by_entry:
                errors.append(f"{codes.FORM_MISMATCH}: entry {entry} for {lemma} ({pos}) no longer in VESUM")
                continue

            vesum_forms = forms_by_entry[entry_id]
            stored_forms = word.get("forms", [])
            total_forms += len(stored_forms)

            # Compare the complete paradigm, including count and form ordering
            if len(stored_forms) != len(vesum_forms):
                errors.append(
                    f"{codes.FORM_MISMATCH}: paradigm length mismatch for {word_id} ({lemma}): "
                    f"{len(stored_forms)} stored forms vs {len(vesum_forms)} in VESUM"
                )

            # ULIF spelling group was fetched above during entry resolution
            matching_entry = None
            if ulif_checked:
                # Preserve the full-group check, but re-derive citations only
                # from headwords matching this lemma exactly, including case.
                ulif_group = [
                    e for e in ulif_group if strip_combining_stress(e.get("canonical_headword") or "") == lemma
                ]
                if isinstance(entry, dict) and entry.get("source") == "ulif":
                    matching_entry = next((e for e in ulif_group if e.get("homonym_index") == entry["key"][1]), None)
                elif isinstance(word.get("ulif"), dict) and word["ulif"].get("source") == "ulif":
                    matching_entry = next(
                        (e for e in ulif_group if e.get("homonym_index") == word["ulif"]["key"][1]), None
                    )
                elif len(ulif_group) == 1:
                    matching_entry = ulif_group[0]

            # The stored ulif object cites one entry row (with its ordered sections).
            stored_ulif = word.get("ulif")
            if isinstance(stored_ulif, dict):
                expected_ulif = None
                if matching_entry is not None:
                    expected_ulif = {"row_sha256": sources.row_digest(matching_entry)}
                cited_row_check("ulif", stored_ulif, expected_ulif)
            rows_drifted_total += int(word_rows_drifted)
            # A stress mismatch is SOURCE_CHANGED only when a source this word copies from moved.
            word_source_changed = source_version_changed or word_rows_drifted
            bound_homonym = entry["key"][1] if isinstance(entry, dict) and entry.get("source") == "ulif" else None

            for idx, (sf, vf) in enumerate(zip(stored_forms, vesum_forms, strict=False)):
                form_str = sf.get("form")
                tags_str = sf.get("tags")
                vf_form = vf.get("word_form")
                vf_tags = vf.get("tags")

                if form_str != vf_form or tags_str != vf_tags:
                    errors.append(
                        f"{codes.FORM_MISMATCH}: form at index {idx} mismatch for {word_id}: "
                        f"({form_str!r}, {tags_str!r}) vs VESUM ({vf_form!r}, {vf_tags!r})"
                    )
                    continue

                # Excluding marker check
                vf_markers = vf.get("markers", [])
                if sf.get("learner") is True and not is_learner_form(vf_tags, vf_markers):
                    errors.append(
                        f"{codes.LEARNER_MARKER}: form {form_str!r} of {word_id} is marked learner: true but carries excluded tags or markers: {vf_tags}, {vf_markers}"
                    )

                # ULIF check
                if sf.get("stress_source") == "ulif" and not ulif_checked:
                    errors.append(
                        f"{codes.UNCHECKED_ULIF}: form {form_str!r} of {word_id} has stress_source: ulif but group is unchecked"
                    )

                # Stress check
                stored_stress_source = sf.get("stress_source")
                stored_stressed = sf.get("stressed")

                if stored_stress_source == "none" and stored_stressed != form_str:
                    errors.append(
                        f"{codes.STRESS_MISMATCH}: stress_source none requires stressed == form: {form_str!r} vs {stored_stressed!r}"
                    )

                # Re-derive rule 4 stress
                expected_override = False
                pending_reason = stress.pending_stress_reason(form_str)
                if pending_reason:
                    expected_source = "pending"
                    expected_stressed = None
                elif needs_no_stress(form_str):
                    expected_source = "none"
                    expected_stressed = form_str
                else:
                    stress_res = sources_instance.stress_for_form(
                        form_str, tags_str, lemma=lemma, homonym=bound_homonym
                    )
                    raw_st = stress_res.raw
                    st_status = raw_st.get("status")
                    matches = raw_st.get("matches", [])
                    if st_status == "ok" and len(matches) == 1 and not packed_stress_reason(matches[0]):
                        selected_source = matches[0].get("source", "trie")
                        expected_source = "trie" if selected_source == "override" else selected_source
                        expected_stressed = stress.pedagogical_stressed_form(matches[0])
                        expected_override = bool(matches[0].get("override_applied"))
                    else:
                        expected_source = "pending"
                        expected_stressed = None

                stress_mismatch = False
                if stored_stress_source != expected_source or (
                    expected_stressed is not None and stored_stressed != expected_stressed
                ):
                    stress_mismatch = True
                if stored_stress_source == "pending" and "stressed" in sf:
                    stress_mismatch = True
                if bool(sf.get("override")) != expected_override:
                    stress_mismatch = True

                if stress_mismatch:
                    msg = (
                        f"form {form_str!r} ({word_id}): stored ({stored_stress_source}, {stored_stressed}) "
                        f"!= current ({expected_source}, {expected_stressed}); "
                        f"override {bool(sf.get('override'))} != {expected_override}"
                    )
                    if word_source_changed and not pending_reason:
                        _drift(strict, errors, warnings, msg)
                    else:
                        errors.append(f"{codes.STRESS_MISMATCH}: {msg}")

                if stored_stress_source == "pending":
                    pending_forms_count += 1
                if sf.get("override") is True:
                    override_forms_count += 1

            if len(stored_forms) > len(vesum_forms):
                for sf in stored_forms[len(vesum_forms) :]:
                    errors.append(f"{codes.FORM_MISMATCH}: extra form {sf.get('form')!r} for {word_id} not in VESUM")

        status = "failed" if errors else ("warning" if warnings else "ok")

        return {
            "status": status,
            "level": level,
            "strict": strict,
            "words_count": len(words_list),
            "forms_count": total_forms,
            "pending_forms_count": pending_forms_count,
            "override_forms_count": override_forms_count,
            "unresolved_uncited_count": unresolved_uncited_count,
            "source_version_changed": source_version_changed,
            "sources_db_scheme": scheme,
            "cited_rows_drifted_words": rows_drifted_total,
            "book_meanings": {"status": "unverifiable_in_ci", "meanings_file_required": True}
            if any(
                sense_bindings.LOCAL_PROOF_METHODS.get(w.get("gloss_basis", {}).get("method")) == "book_meaning"
                for w in words_list
            )
            else {"status": "not_applicable"},
            "not_checked": not_checked,
            "snapshot": sources_instance.snapshot_report(),
            "errors": errors,
            "warnings": warnings,
        }
    finally:
        if owns_sources:
            sources_instance.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m scripts.curriculum.evidence words-verify",
        description=(
            "Verify integrity of the level word store (_words.yaml) against sources and ledger.\n"
            "Use in CI and preflight to detect corruption or unauthorized edits; read-only."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  .venv/bin/python -m scripts.curriculum.evidence words-verify a1\n"
            "  .venv/bin/python -m scripts.curriculum.evidence words-verify a1 --strict\n"
            "  .venv/bin/python -m scripts.curriculum.evidence words-verify a1 --json\n\n"
            "Outputs:\n"
            "  None (read-only verification check)\n\n"
            "Exit codes:\n"
            "  0: Store verified cleanly (or source_changed/legacy_identity under non-strict)\n"
            "  1: Lock mismatch, registry disagreement, corruption, or source_changed under --strict\n\n"
            "Outcome Codes:\n"
            f"{codes.help_text()}\n"
        ),
    )
    parser.add_argument("level", help="Target curriculum level slug (e.g. 'a1', 'a2')")
    parser.add_argument("--strict", action="store_true", help="Fail on source_changed instead of warning")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON result to stdout")
    parser.add_argument("--evidence-dir", type=Path, default=None, help="Override evidence output directory")
    parser.add_argument("--plans-dir", type=Path, default=None, help="Override lesson plans directory")
    parser.add_argument(
        "--sources-db", type=Path, default=None, help="Override sources database path (default: data/sources.db)"
    )
    parser.add_argument("--vesum-db", type=Path, default=None, help="Override VESUM database path")

    args = parser.parse_args(argv)

    report = lambda msg: print(f"progress: {msg}", file=sys.stderr)  # noqa: E731
    explicit_sources = None
    if args.sources_db is not None or args.vesum_db is not None:
        explicit_sources = sources.Sources(sources_db=args.sources_db, vesum_db=args.vesum_db, report=report)

    try:
        result = verify_words_store(
            args.level,
            evidence_dir=args.evidence_dir,
            plans_dir=args.plans_dir,
            sources_instance=explicit_sources,
            strict=args.strict,
            report=report,
        )
    except Exception as exc:
        if args.json:
            print(json.dumps({"status": "failed", "error": str(exc)}, indent=2))
        else:
            print(f"Error: {exc}", file=sys.stderr)
        return 1
    finally:
        if explicit_sources is not None:
            explicit_sources.close()

    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(f"Word Store Verification: level={result['level']} status={result['status'].upper()}")
        print(f"Verified: {result.get('words_count', 0)} records, {result.get('forms_count', 0)} forms")
        print("Open records / reports:")
        print(f"  pending forms: {result.get('pending_forms_count', 0)}")
        print(f"  override forms: {result.get('override_forms_count', 0)}")
        print(f"  unresolved un-cited records: {result.get('unresolved_uncited_count', 0)}")

        for warn in result.get("warnings", []):
            print(f"WARNING: {warn}", file=sys.stderr)
        for err in result.get("errors", []):
            print(f"ERROR: {err}", file=sys.stderr)

    return 1 if result["status"] == "failed" else 0


def _standard_text_location(sources_instance: sources.Sources, text: str) -> str | None:
    """The 'start-end' file lines holding text exactly, or None (pack-verify's standard check, #9487)."""
    wanted = text.split("\n")
    try:
        lines = sources.read_standard_lines(sources_instance.standard_path)
    except (OSError, UnicodeDecodeError):
        return None
    for start in range(len(lines) - len(wanted) + 1):
        if lines[start : start + len(wanted)] == wanted:
            return f"{start + 1}-{start + len(wanted)}"
    return None


def cited_gloss_ids(plan: dict) -> set[str]:
    """Vocabulary referenced by core/incidental/recycled inventories or uses."""

    def ids(value: Any) -> set[str]:
        if isinstance(value, str):
            return {value} if re.fullmatch(r"W-\d+", value) else set()
        if isinstance(value, dict):
            return set().union(*(ids(item) for item in value.values()))
        if isinstance(value, list):
            return set().union(*(ids(item) for item in value))
        return set()

    found: set[str] = set()

    def walk(value: Any) -> None:
        if isinstance(value, dict):
            for key, item in value.items():
                if key in {"core", "incidental", "recycled", "uses"}:
                    found.update(ids(item))
                else:
                    walk(item)
        elif isinstance(value, list):
            for item in value:
                walk(item)

    walk(plan)
    return found


def verify_plan_glosses(
    plan: dict, store: dict, module: str, api: sources.Sources, *, binding_context: sense_bindings.Context | None = None
) -> list[str]:
    """Unconditional learner-gloss gate for a module's cited words.

    Recompute the builder's gap diagnostics without adding fields to records.
    Proper names require a nonempty paradigm with prop on every form.
    """
    errors: list[str] = []
    binding_context = binding_context or sense_bindings.Context.read(
        store.get("level", module.split("/")[0]), REPO_ROOT / "curriculum/l2-uk-en/evidence" / module.split("/")[0]
    )
    by_id = {word["id"]: word for word in store.get("words", [])}
    cited = cited_gloss_ids(plan)
    requested = [by_id[wid] for wid in sorted(cited) if wid in by_id]
    common = [
        word
        for word in requested
        if not (word.get("forms") and all("prop" in form.get("tags", "").split(":") for form in word["forms"]))
    ]
    rows = (
        api.gloss_rows((word["lemma"], word["pos"]) for word in common if word.get("kind") != "formula").raw
        if common
        else {}
    )
    payloads = api.kaikki_rows(word["lemma"] for word in common if word.get("kind") != "formula").raw if common else {}
    ulif = api.ulif_entries(word["lemma"] for word in common if word.get("kind") != "formula").raw if common else {}
    for wid in sorted(cited):
        word = by_id.get(wid)
        if word is None:
            errors.append(f"{codes.GLOSS_MISSING}: {module} {wid} (lemma unavailable): word_record_missing")
            continue
        label = f"{module} {wid} ({word.get('text', word.get('lemma'))})"
        stored = word.get("gloss_en")
        if stored is not None and not sources.is_learner_gloss(stored):
            errors.append(f"{codes.GLOSS_NOT_LEARNER_SENSE}: {label}: {stored!r}")
        if word not in common:
            continue
        is_formula = word.get("kind") == "formula"
        if is_formula:
            try:
                sense_bindings.formulas.validate(word, by_id, api)
            except (ValueError, OSError, KeyError) as exc:
                errors.append(f"{label}: {exc}")
                continue
        selection = binding_context.select(
            word,
            api.formula_rows(word).raw if is_formula else rows.get((word["lemma"], word["pos"]), []),
            payloads.get(word.get("lemma")),
            api=api,
            ulif_entries=ulif.get(word.get("lemma"), []),
        )
        if (
            selection.gloss
            and stored
            and (
                stored != selection.gloss
                or word.get("gloss_basis") != selection.basis
                or (selection.ref and selection.ref.get("span") and word.get("gloss_ref") != selection.ref)
                or (is_formula and word.get("gloss_source") != selection.source)
            )
        ):
            errors.append(f"{codes.GLOSS_MISMATCH}: {label}: selected_gloss_changed")
        if selection.reason in {
            "reference_binding_invalid",
            "formula_binding_missing",
            "formula_binding_invalid",
            sense_bindings.formulas.ATTESTATION_INVALID,
        }:
            errors.append(f"{codes.GLOSS_MISSING}: {label}: {selection.reason}")
        elif selection.reason == codes.GLOSS_SENSE_UNRESOLVED:
            errors.append(f"{codes.GLOSS_SENSE_UNRESOLVED}: {label}: candidates={list(selection.candidates)!r}")
        elif not stored or not isinstance(stored, str) or not stored.strip():
            errors.append(f"{codes.GLOSS_MISSING}: {label}: builder reason={selection.reason or 'gloss_not_stored'}")
    return errors


def _excerpt_budget_errors(
    module: str, plan_doc: dict, pack_doc: dict, registry: dict, api: sources.Sources, repo_root: Path | None = None
) -> list[str]:
    """Owned attributed excerpts (#10106): print rights, lesson budgets, course caps, denominators.

    Quote-need refusals are already reported by ``quote_attribution`` above; the shared
    ``lesson_print_errors`` adds every other print and the aggregate caps, and the database
    checks cover the denominators and canonical sections of the sources this module prints.
    The course caps count the tree under ``repo_root`` (default: this checkout).
    """
    texts = {text["id"]: text for text in pack_doc.get("texts", []) if isinstance(text, dict) and "id" in text}
    examples = {ex["id"]: ex for ex in pack_doc.get("examples", []) if isinstance(ex, dict) and "id" in ex}
    exercises = {ex["id"]: ex for ex in pack_doc.get("exercises", []) if isinstance(ex, dict) and "id" in ex}
    usages, found = publication.lesson_print_errors(
        module, plan_doc, texts, examples, registry, exercises=exercises, replaces=(module, None), repo_root=repo_root
    )
    errors = list(dict.fromkeys(message for _step, message in found))
    if usages:
        execute = api._db().execute
        errors += publication.denominator_drift(
            execute, registry, sorted({usage.file for usage in usages}), repo_root=repo_root
        )
        errors += publication.unit_mapping_errors(execute, usages, texts)
    return errors


def _plan_cited_refs(plan: Any) -> set[str]:
    """Every string in the plan: each pack record id it names, in any field (#13494 F6).

    A cited record can reach a learner page by many fields: quote, example and recap prints, any step
    ``evidence`` ref a draft block prints (fresh-build check 3), Resources credits (step ``evidence``,
    ``explains``, ``ref``) and activity reads. Naming no field keeps a new one from escaping the check.
    """
    found: set[str] = set()
    stack = [plan]
    while stack:
        value = stack.pop()
        if isinstance(value, str):
            found.add(value)
        elif isinstance(value, dict):
            stack.extend(value.values())
        elif isinstance(value, list):
            stack.extend(value)
    return found


def verify_pack(
    level: str,
    slug: str,
    *,
    evidence_dir: Path | None = None,
    plans_dir: Path | None = None,
    sources_instance: sources.Sources | None = None,
    standard_path: Path | None = None,
    offline: bool = False,
    strict: bool = False,
    require_plan: bool = True,
    report: Callable[[str], None] | None = None,
    reference_meanings: Path | None = None,
    repo_root: Path | None = None,
) -> dict[str, Any]:
    """Verify integrity of a module evidence pack against sources, locks, and State Standard.

    The provisional lock is taken before the plan exists (fresh-build program §5 step 2a), so
    ``require_plan=False`` reports an absent plan's planned quote use as not_checked. Plan
    review keeps the default and fails closed on it; an existing unreadable plan always fails.
    A cited gloss whose sense binding CI cannot check is checked against its host-local proof
    when one is present (``sense_bindings.LocalProof``: the extracted book meanings,
    ``reference_meanings`` else ``sense_bindings.meanings_path()``, and the dispatch task store);
    with none it stays a CI notice warning.
    ``repo_root`` is the curriculum tree whose source registry, owned-rights overlay, plans and
    site data the publication checks and owned-excerpt course caps read (#10106); default: this checkout.
    ``plans_dir`` and ``evidence_dir`` default to that tree; an explicit root must hold both policy files.
    """
    tree = Path(repo_root) if repo_root is not None else REPO_ROOT
    plans_base = Path(plans_dir) if plans_dir is not None else tree / "curriculum/l2-uk-en/lesson-plans" / level
    retirement_record(plans_base)
    plan_path = plans_base / f"{slug}.yaml"
    if plan_path.is_file():
        read_plan_text(plan_path)
    if strict and offline:
        return {
            "status": "failed",
            "level": level,
            "slug": slug,
            "module": f"{level}/{slug}",
            "errors": [f"{codes.INVALID_REQUEST}: --strict and --offline together are refused"],
            "warnings": [],
            "reports": [],
            "chunk_id_moved": [],
            "not_checked": [],
        }

    evidence_base = Path(evidence_dir) if evidence_dir is not None else tree / "curriculum/l2-uk-en/evidence" / level
    pack_path = evidence_base / f"{slug}.yaml"

    errors: list[str] = []
    if repo_root is not None:
        # An explicit tree is the publication policy for everything below; a missing or malformed policy
        # file fails here even when this pack prints nothing (#13494).
        for load in (lambda: publication.load_registry(repo_root=tree), lambda: publication.load_owned_rights(tree)):
            try:
                load()
            except ValueError as exc:
                errors.append(str(exc))
    warnings: list[str] = []
    reports: list[str] = []
    chunk_id_moved: list[str] = []
    not_checked: list[str] = []

    if not pack_path.is_file():
        return {
            "status": "failed",
            "level": level,
            "slug": slug,
            "module": f"{level}/{slug}",
            "errors": [f"{codes.SOURCE_UNAVAILABLE}: pack file missing at {pack_path}"],
            "warnings": [],
            "reports": [],
            "chunk_id_moved": [],
            "not_checked": [],
        }

    # 1. Lock check
    if not lock.check(pack_path):
        errors.append(f"{codes.LOCK_MISMATCH}: pack file lock mismatch: {pack_path}")

    # 2. Schema check & forbidden words field
    try:
        pack_doc = yaml.safe_load(pack_path.read_text(encoding="utf-8"))
        if not isinstance(pack_doc, dict):
            errors.append(f"{codes.INVALID_REQUEST}: {pack_path} is not a valid YAML mapping")
            return {
                "status": "failed",
                "level": level,
                "slug": slug,
                "module": f"{level}/{slug}",
                "errors": errors,
                "warnings": warnings,
                "reports": reports,
                "chunk_id_moved": chunk_id_moved,
                "not_checked": not_checked,
            }

        if "words" in pack_doc:
            errors.append(f"{codes.WORDS_FIELD_FORBIDDEN}: pack contains forbidden 'words' field")

        schema = load_schema("evidence-pack-v1.schema.json")
        validator = Draft202012Validator(schema)
        schema_errors = list(validator.iter_errors(pack_doc))
        for err in schema_errors:
            errors.append(f"{codes.FORM_MISMATCH}: schema error: {err.message}")
    except Exception as exc:
        errors.append(f"{codes.INVALID_REQUEST}: failed parsing {pack_path}: {exc}")
        return {
            "status": "failed",
            "level": level,
            "slug": slug,
            "module": f"{level}/{slug}",
            "errors": errors,
            "warnings": warnings,
            "reports": reports,
            "chunk_id_moved": chunk_id_moved,
            "not_checked": not_checked,
        }

    owns_sources = False
    if sources_instance is None:
        sources_instance = sources.Sources(standard_path=standard_path, report=report)
        owns_sources = True

    try:
        # 3. sources.db identity scheme: rows-v2 verifies each cited row below;
        #    file-v1 recorded a file digest, which only the retired file hash could check.
        built_with = pack_doc.get("built_with", {})
        scheme = pack.pack_scheme(pack_doc)
        legacy = scheme != sources.SOURCES_DB_SCHEME
        rows_drifted: list[str] = []
        if legacy:
            msg = (
                f"{codes.LEGACY_IDENTITY}: built_with.sources_db is a file digest ({scheme}); "
                f"rebuild the pack for {sources.SOURCES_DB_SCHEME}"
            )
            if strict:
                errors.append(msg)
            else:
                warnings.append(msg)
        else:
            recorded_aggregate = sources.aggregate_digest(pack.cited_rows(pack_doc))
            if recorded_aggregate != built_with.get("sources_db"):
                errors.append(
                    f"{codes.LOCK_MISMATCH}: built_with.sources_db {str(built_with.get('sources_db'))[:12]}... "
                    f"does not aggregate the recorded row_sha256 values ({recorded_aggregate[:12]}...)"
                )

        def cited_row_check(item_id: str, source: dict[str, Any], row: dict[str, Any] | None) -> None:
            """rows-v2: a cited row must exist at its locator and still digest to what the pack recorded."""
            if legacy:
                return
            recorded = source.get("row_sha256") if isinstance(source, dict) else None
            if not recorded:
                errors.append(f"{codes.FORM_MISMATCH}: {item_id} source has no row_sha256")
                return
            if row is None:
                rows_drifted.append(item_id)
                _drift(strict, errors, warnings, f"{item_id} cited row missing at its locator {pack.locator(source)}")
                return
            current = sources.row_digest(row)
            if current != recorded:
                rows_drifted.append(item_id)
                _drift(
                    strict,
                    errors,
                    warnings,
                    f"{item_id} cited row changed (recorded {recorded[:12]}..., current {current[:12]}...)",
                )

        # Helper to verify quotes against chunk and source_file
        def verify_quote(
            item_id: str,
            quote: str,
            recorded_sha: str,
            source: dict[str, Any],
            table: str = "textbooks",
        ) -> None:
            source_file = source["file"]
            chunk_id = source["chunk_id"]
            actual_sha = hashlib.sha256(quote.encode("utf-8")).hexdigest()
            if actual_sha != recorded_sha:
                errors.append(
                    f"{codes.LOCK_MISMATCH}: {item_id} quote sha256 mismatch: recorded {recorded_sha[:12]}..., actual {actual_sha[:12]}..."
                )

            norm_quote = " ".join(sources.normalize_spelling(quote).split())
            if table == "textbooks":
                chunk = sources_instance.get_textbook_chunk(chunk_id)
            else:
                chunk = sources_instance.get_literary_chunk(chunk_id)

            # The cited row's identity is judged on its own, before any file-level
            # quote fallback: a missing or changed row is drift even when the quote
            # survives elsewhere in the file (chunk_id_moved stays an extra report).
            cited_row_check(item_id, source, chunk)
            # A plan-cited record's declared source selects its publication policy and attribution, so it must be
            # the cited row's own file (and, for a text, page); without the row it is refused (#13494 F6).
            if item_id in cited_refs:
                if chunk is None:
                    errors.append(
                        f"{codes.PUBLICATION_RIGHT}: {item_id} source identity cannot be established: "
                        f"no {table} row at its chunk_id"
                    )
                elif chunk.get("source_file") != source_file:
                    errors.append(f"{codes.PUBLICATION_RIGHT}: {item_id} source file differs from its cited row")
                elif item_id in text_ids and chunk.get("page") != source.get("page"):
                    errors.append(f"{codes.PUBLICATION_ATTRIBUTION}: {item_id} page differs from its cited row")

            found_in_chunk = False
            if chunk is not None:
                norm_chunk = " ".join(sources.normalize_spelling(chunk["text"]).split())
                if norm_quote in norm_chunk:
                    found_in_chunk = True

            if not found_in_chunk:
                # Substring search over concatenated text of source_file's chunks in section order
                if table == "textbooks":
                    file_chunks = sources_instance.get_textbook_file_chunks(source_file)
                else:
                    file_chunks = sources_instance.get_literary_file_chunks(source_file)
                norm_file = " ".join(sources.normalize_spelling(" ".join(c["text"] for c in file_chunks)).split())
                if norm_quote in norm_file:
                    chunk_id_moved.append(item_id)
                    reports.append(
                        f"{codes.CHUNK_ID_MOVED}: {item_id} chunk_id {chunk_id} moved but quote found in file {source_file}"
                    )
                else:
                    errors.append(
                        f"{codes.QUOTE_MISMATCH}: {item_id} quote no longer found in source_file {source_file}: {quote[:40]!r}"
                    )

        # 4. Texts
        quote_refs = {}
        cited_refs: set[str] = set()
        text_ids = {t["id"] for t in pack_doc.get("texts", [])}
        budget_plan = None
        try:
            plan_doc = yaml.safe_load(read_plan_text(plan_path))
            if not isinstance(plan_doc, dict):
                raise ValueError("plan must be a mapping")
            quote_refs = publication.quoted_records(plan_doc)
            cited_refs = _plan_cited_refs(plan_doc)
            budget_plan = plan_doc
            if cited_gloss_ids(plan_doc):
                try:
                    store = yaml.safe_load((evidence_base / "_words.yaml").read_text(encoding="utf-8"))
                    if not isinstance(store, dict):
                        raise ValueError("word store must be a mapping")
                    context = sense_bindings.Context.read(level, evidence_base, repo_root=tree)
                    proof = sense_bindings.LocalProof(
                        level, context.inventory, sense_bindings.meanings_path(reference_meanings), tasks_dir
                    )
                    words_by_id = {word.get("id"): word for word in store.get("words", []) if isinstance(word, dict)}
                    for wid in sorted(cited_gloss_ids(plan_doc)):
                        binding = context.entries.get(wid, {})
                        unchecked = sense_bindings.local_proof(binding)
                        if not unchecked:
                            continue
                        proven = proof.check(words_by_id.get(wid), binding, sources_instance)
                        if proven is None:  # no local proof here (CI): the notice stays, never a pass
                            warnings.append(f"{level}/{slug} {wid}: {sense_bindings.CI_NOTICE}")
                            not_checked.append(f"{wid}:{unchecked}")
                        elif not proven:
                            errors.append(
                                f"{codes.SENSE_PROOF_INVALID}: {level}/{slug} {wid}: the local {unchecked} proof "
                                "is present but does not verify"
                            )
                    errors.extend(
                        verify_plan_glosses(
                            plan_doc,
                            store,
                            f"{level}/{slug}",
                            sources_instance,
                            binding_context=context,
                        )
                    )
                except (OSError, ValueError, yaml.YAMLError, KeyError, TypeError) as exc:
                    errors.append(
                        f"{codes.SOURCE_UNAVAILABLE}: {level}/{slug}: word-store gloss gate: {type(exc).__name__}"
                    )
        except PlanError as exc:
            if exc.code != plan_codes.PLAN_NOT_FOUND:
                raise
            if require_plan:
                errors.append(f"{codes.PUBLICATION_PLAN_UNRESOLVED}: cannot resolve planned quote use: {exc.code}")
            else:
                not_checked.append("planned_quote_use")
                reports.append(
                    f"{codes.NOT_CHECKED}: planned quote use not checked: no plan yet (plan review checks it)"
                )
        except (OSError, ValueError, yaml.YAMLError, AttributeError, TypeError) as exc:
            errors.append(
                f"{codes.PUBLICATION_PLAN_UNRESOLVED}: cannot resolve planned quote use: {type(exc).__name__}"
            )
        if not schema_errors:
            try:
                pack.check_planned_images(pack_doc.get("images", []), budget_plan or {}, evidence_base, tree)
            except ValueError as exc:
                errors.append(str(exc))
        registry_loaded = False
        try:
            publication_registry = publication.load_registry(repo_root=repo_root)
            registry_loaded = True
        except ValueError as exc:
            errors.append(str(exc))
            publication_registry = {}
        for t in pack_doc.get("texts", []):
            verify_quote(t["id"], t["quote"], t["sha256"], t["source"], table="textbooks")
            if t["id"] in quote_refs:
                try:
                    publication.quote_attribution(t, publication_registry, repo_root=repo_root)
                except ValueError as exc:
                    errors.append(str(exc))
        for ref in quote_refs.keys() - {t["id"] for t in pack_doc.get("texts", [])}:
            errors.append(f"{codes.PUBLICATION_RIGHT}: planned quote {ref} missing from pack")
        if budget_plan is not None and registry_loaded:  # an empty, valid registry still checks every print
            try:
                errors.extend(
                    _excerpt_budget_errors(
                        f"{level}/{slug}", budget_plan, pack_doc, publication_registry, sources_instance, repo_root
                    )
                )
            except ValueError as exc:
                errors.append(str(exc))

        # 5. Exercises
        for x in pack_doc.get("exercises", []):
            verify_quote(x["id"], x["quote"], x["sha256"], x["source"], table="textbooks")

        # 6. Examples
        for ex in pack_doc.get("examples", []):
            kind = ex["source"].get("kind")
            table = "literary_texts" if kind == "literary" else "textbooks"
            verify_quote(ex["id"], ex["text"], ex["sha256"], ex["source"], table=table)

        # 7. Errors
        for err_rec in pack_doc.get("errors", []):
            row_id = err_rec["source"]["id"]
            row = sources_instance.get_ua_gec_error_by_id(row_id)
            if row is None:
                errors.append(f"{codes.ERROR_MISMATCH}: error {err_rec['id']} row {row_id} not found in ua_gec_errors")
            elif row["error"] != err_rec["incorrect"] or row["correct"] != err_rec["correct"]:
                errors.append(
                    f"{codes.ERROR_MISMATCH}: error {err_rec['id']} content changed in source: "
                    f"expected ({err_rec['incorrect']!r}, {err_rec['correct']!r}), "
                    f"got ({row['error']!r}, {row['correct']!r})"
                )
            cited_row_check(err_rec["id"], err_rec["source"], row)

        # 8. Notes
        for note_rec in pack_doc.get("notes", []):
            row_id = note_rec["source"]["id"]
            row = sources_instance.get_style_guide_entry(row_id)
            if row is None:
                errors.append(f"{codes.ERROR_MISMATCH}: note {note_rec['id']} row {row_id} not found in style_guide")
            elif row["word"] != note_rec["word"] or row["text"] != note_rec["text"]:
                errors.append(
                    f"{codes.ERROR_MISMATCH}: note {note_rec['id']} content changed in source: "
                    f"expected word={note_rec['word']!r}, text={note_rec['text'][:40]!r}, "
                    f"got word={row['word']!r}, text={row['text'][:40]!r}"
                )
            cited_row_check(note_rec["id"], note_rec["source"], row)

        # 9. Standard
        for std_rec in pack_doc.get("standard", []):
            lines_str = std_rec["lines"]
            start_str, end_str = lines_str.split("-")
            cur_text, cur_sha = sources_instance.get_standard_lines(int(start_str), int(end_str))
            if cur_sha != std_rec["file_sha256"]:
                errors.append(
                    f"{codes.STANDARD_MISMATCH}: standard {std_rec['id']} file_sha256 changed: "
                    f"expected {std_rec['file_sha256'][:12]}..., got {cur_sha[:12]}..."
                )
            if cur_text != std_rec["text"]:
                found = _standard_text_location(sources_instance, std_rec["text"])
                errors.append(
                    f"{codes.STANDARD_MISMATCH}: standard {std_rec['id']} text differs from the Standard's lines "
                    f"{lines_str}: expected {std_rec['text'][:40]!r}, got {cur_text[:40]!r}"
                    + (
                        f"; the recorded text is at lines {found} (rebuild the pack if it predates LF numbering)"
                        if found
                        else "; the recorded text is not in the file"
                    )
                )

        # 10. Videos
        modeled_words = {
            ref
            for video in pack_doc.get("videos", [])
            if isinstance(video.get("models"), dict) and isinstance(video["models"].get("words"), list)
            for ref in video["models"].get("words", [])
            if isinstance(ref, str)
        }
        if modeled_words:
            store_path = evidence_base / "_words.yaml"
            try:
                word_store = yaml.safe_load(store_path.read_text(encoding="utf-8"))
                known_words = {word["id"] for word in word_store["words"]}
            except (OSError, ValueError, TypeError, KeyError, yaml.YAMLError):
                errors.append(f"{codes.SOURCE_UNAVAILABLE}: level word store unavailable for video models")
                known_words = set()
            for ref in sorted(modeled_words - known_words):
                errors.append(f"{codes.FORM_MISMATCH}: video model word {ref} not in level word store")
        url_checks: list[dict[str, Any]] = []
        for vid_rec in pack_doc.get("videos", []):
            if offline:
                not_checked.append(vid_rec["id"])
                reports.append(f"{codes.NOT_CHECKED}: video {vid_rec['id']} not checked (offline)")
            elif pack.is_local_audio_url(vid_rec["url"]):
                try:
                    publication.audio_attribution(vid_rec)
                    mime = pack.local_audio_mime(tree, vid_rec["url"])
                    url_checks.append({"id": vid_rec["id"], "outcome": "ok", "content_type": mime})
                except ValueError as exc:
                    url_checks.append({"id": vid_rec["id"], "outcome": codes.UNVERIFIABLE})
                    msg = f"{codes.UNVERIFIABLE}: video {vid_rec['id']} local audio check failed: {exc}"
                    (errors if strict else warnings).append(msg)
            else:
                try:
                    res = sources_instance.check_url(vid_rec["url"], timeout=10.0)
                    status = res["http_status"]
                    outcome = sources.classify_link_status(status)
                    if outcome == sources.LIVE_LINK:
                        outcome = "ok"
                    url_checks.append({"id": vid_rec["id"], "outcome": outcome, **res})
                    if outcome != "ok":
                        msg = f"{outcome}: video {vid_rec['id']} url {vid_rec['url']} returned status {status}"
                        (errors if strict else warnings).append(msg)
                except Exception as exc:
                    url_checks.append({"id": vid_rec["id"], "outcome": codes.UNVERIFIABLE})
                    msg = f"{codes.UNVERIFIABLE}: video {vid_rec['id']} url check failed: {exc}"
                    (errors if strict else warnings).append(msg)

        # 11. Unsupported
        open_unsupported = [
            u["id"] for u in pack_doc.get("unsupported", []) if isinstance(u, dict) and u.get("status") == "open"
        ]
        resolved_unsupported = [
            u["id"] for u in pack_doc.get("unsupported", []) if isinstance(u, dict) and u.get("status") == "resolved"
        ]
        if open_unsupported:
            msg = f"{codes.OPEN_UNSUPPORTED}: {len(open_unsupported)} unsupported records open: {open_unsupported}"
            reports.append(msg)
            if strict:
                errors.append(msg)

        if rows_drifted:
            reports.append(f"{codes.SOURCE_CHANGED}: {len(rows_drifted)} cited rows drifted: {rows_drifted}")

        status = "failed" if errors else ("warning" if warnings else "ok")

        return {
            "status": status,
            "level": level,
            "slug": slug,
            "module": f"{level}/{slug}",
            "texts_count": len(pack_doc.get("texts", [])),
            "exercises_count": len(pack_doc.get("exercises", [])),
            "examples_count": len(pack_doc.get("examples", [])),
            "errors_count": len(pack_doc.get("errors", [])),
            "notes_count": len(pack_doc.get("notes", [])),
            "videos_count": len(pack_doc.get("videos", [])),
            "url_checks": url_checks,
            "standard_count": len(pack_doc.get("standard", [])),
            "unsupported_open_count": len(open_unsupported),
            "unsupported_resolved_count": len(resolved_unsupported),
            "sources_db_scheme": scheme,
            "cited_rows_drifted": rows_drifted,
            "chunk_id_moved": chunk_id_moved,
            "not_checked": not_checked,
            "snapshot": sources_instance.snapshot_report(),
            "reports": reports,
            "warnings": warnings,
            "errors": errors,
        }
    finally:
        if owns_sources:
            sources_instance.close()


def main_excerpt_report(argv: list[str] | None = None) -> int:
    """Metadata-only course report of owned attributed excerpts per named source (#10106)."""
    parser = argparse.ArgumentParser(
        prog="python -m scripts.curriculum.evidence excerpt-report",
        description=(
            "Report, per owned Ukrainian Lessons / Anna Ohoiko source, the course-wide excerpted share against its cap.\n"
            "Use before admitting an excerpt or to audit site data; it prints counts and characters, never source text."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  .venv/bin/python -m scripts.curriculum.evidence excerpt-report\n"
            "  .venv/bin/python -m scripts.curriculum.evidence excerpt-report --json\n"
            "  .venv/bin/python -m scripts.curriculum.evidence excerpt-report --no-db\n\n"
            "Counts: every planned quote print in every active lesson plan, plus tracked site-data sentences\n"
            "(site/src/data/lexicon-sentence-inventory.json, lexicon-daily-pool.json). A site row without a\n"
            "locator is unresolved provenance and counts against every named source, never as zero.\n"
            "With a sources database, registry denominators are checked against full sections.\n\n"
            "Outputs:\n"
            "  JSON or a table on stdout; no files written, read-only.\n\n"
            "Exit codes:\n"
            "  0: report produced and every cap holds (a source over cap through site data alone is reported\n"
            "     over_cap and admits no new excerpt, without failing)\n"
            "  1: a cap is exceeded by lesson prints, a policy is invalid, usage is unresolvable or a denominator drifted\n\n"
            "Related: docs/l2-uk-direct/textbook-selection.yaml, registry/sources/owned-rights.yaml, issue #10106.\n\n"
            "Outcome Codes:\n"
            f"{codes.help_text()}\n"
        ),
    )
    parser.add_argument("--json", action="store_true", help="Emit the machine-readable report as JSON on stdout")
    parser.add_argument(
        "--sources-db",
        type=Path,
        default=None,
        help="Sources database for the denominator check (default: data/sources.db when present)",
    )
    parser.add_argument(
        "--no-db", action="store_true", help="Skip the database denominator check (report shows not_checked)"
    )
    args = parser.parse_args(argv)

    api = None
    if not args.no_db:
        candidate = sources.Sources(sources_db=args.sources_db) if args.sources_db else sources.Sources()
        if candidate.sources_db.is_file():
            api = candidate
        else:
            candidate.close()
            if args.sources_db is not None:
                print(f"Error: {codes.SOURCE_UNAVAILABLE}: sources database not found", file=sys.stderr)
                return 1
    try:
        result = publication.course_report(execute=None if api is None else api._db().execute)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    finally:
        if api is not None:
            api.close()
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(f"Owned excerpt course report: status={result['status'].upper()} denominators={result['denominators']}")
        for row in result["sources"]:
            if "course_cap" not in row:
                print(f"  {row['source']}: {row['status']}")
                continue
            print(
                f"  {row['source']}: {row.get('status')} total={row.get('total_chars')} cap={row['course_cap']} "
                f"site={row.get('site_chars')} lessons={row['lesson_chars']} admitted={row['admitted_excerpts']} "
                f"kinds={','.join(row['kinds']) or 'none'}"
            )
        print(f"Unresolved site provenance: {result['unresolved_site_provenance']}")
        for err in result["errors"]:
            print(f"ERROR: {err}", file=sys.stderr)
    return 1 if result["status"] == "failed" else 0


def main_pack(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m scripts.curriculum.evidence pack-verify",
        description=(
            "Verify integrity of a module evidence pack (<slug>.yaml) against sources, locks, and State Standard.\n"
            "Use in CI and preflight to detect quote shifts, source edits, or open claims; read-only."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  .venv/bin/python -m scripts.curriculum.evidence pack-verify a1 alphabet\n"
            "  .venv/bin/python -m scripts.curriculum.evidence pack-verify a1 alphabet --strict\n"
            "  .venv/bin/python -m scripts.curriculum.evidence pack-verify a1 alphabet --offline\n"
            "  .venv/bin/python -m scripts.curriculum.evidence pack-verify a1 alphabet --json\n"
            "  .venv/bin/python -m scripts.curriculum.evidence pack-verify a1 alphabet --reference-meanings /path/meanings.jsonl\n"
            "  .venv/bin/python -m scripts.curriculum.evidence pack-verify a1 alphabet --repo-root ../other-tree\n\n"
            "Publication policy:\n"
            "  Quote rights, owned excerpts and credits come from the --repo-root tree's\n"
            "  docs/l2-uk-direct/textbook-selection.yaml and registry/sources/owned-rights.yaml; its plans and\n"
            "  evidence are the default inputs. --plans-dir and --evidence-dir override only the input\n"
            "  directories, never the policy tree. A --repo-root without both policy files fails.\n\n"
            "Sense bindings:\n"
            "  A cited gloss whose binding CI cannot check (book meaning, review provenance) is checked\n"
            "  against its host-local proof when present: a book-backed binding must equal what selection\n"
            f"  derives from the extracted book meanings (--reference-meanings, else {sense_bindings.MEANINGS_FILE}\n"
            "  in this checkout or the main checkout), and a reviewed binding needs its review dispatch in\n"
            "  the task store. Absent: a CI notice warning, never a pass. Present but not verifying:\n"
            f"  {codes.SENSE_PROOF_INVALID}.\n\n"
            "Outputs:\n"
            "  None (read-only verification check)\n\n"
            "Exit codes:\n"
            "  0: Pack verified cleanly (or source_changed/legacy_identity/open_unsupported under non-strict;\n"
            "     with no plan yet, planned quote use is not_checked and plan review checks it)\n"
            "  1: Lock mismatch, quote mismatch, error mismatch, standard mismatch, open unsupported under --strict, or refused --strict --offline\n\n"
            "Outcome Codes:\n"
            f"{codes.help_text()}\n"
        ),
    )
    parser.add_argument("level", help="Target curriculum level slug (e.g. 'a1', 'a2')")
    parser.add_argument("slug", help="Target module slug (e.g. 'alphabet', 'introductions')")
    parser.add_argument("--strict", action="store_true", help="Fail on source_changed or open unsupported")
    parser.add_argument("--offline", action="store_true", help="Do not check video URLs over network")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON result to stdout")
    parser.add_argument("--evidence-dir", type=Path, default=None, help="Override evidence output directory")
    parser.add_argument("--plans-dir", type=Path, default=None, help="Override lesson plans directory")
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=None,
        help="Curriculum tree whose publication policy, plans and evidence are read (default: this checkout)",
    )
    parser.add_argument(
        "--sources-db", type=Path, default=None, help="Override sources database path (default: data/sources.db)"
    )
    parser.add_argument("--vesum-db", type=Path, default=None, help="Override VESUM database path")
    parser.add_argument("--standard-path", type=Path, default=None, help="Override State Standard file path")
    parser.add_argument(
        "--reference-meanings",
        type=Path,
        default=None,
        help=f"Extracted book meanings JSONL (default: {sense_bindings.MEANINGS_FILE}); absent keeps the CI notice",
    )

    args = parser.parse_args(argv)

    report = lambda msg: print(f"progress: {msg}", file=sys.stderr)  # noqa: E731
    explicit_sources = None
    if args.sources_db is not None or args.vesum_db is not None or args.standard_path is not None:
        explicit_sources = sources.Sources(
            sources_db=args.sources_db,
            vesum_db=args.vesum_db,
            standard_path=args.standard_path,
            report=report,
        )

    try:
        result = verify_pack(
            args.level,
            args.slug,
            evidence_dir=args.evidence_dir,
            plans_dir=args.plans_dir,
            sources_instance=explicit_sources,
            standard_path=args.standard_path,
            offline=args.offline,
            strict=args.strict,
            require_plan=False,
            report=report,
            reference_meanings=args.reference_meanings,
            repo_root=args.repo_root,
        )
    except Exception as exc:
        if args.json:
            print(json.dumps({"status": "failed", "error": str(exc)}, indent=2))
        else:
            print(f"Error: {exc}", file=sys.stderr)
        return 1
    finally:
        if explicit_sources is not None:
            explicit_sources.close()

    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(f"Evidence Pack Verification: module={result['module']} status={result['status'].upper()}")
        print(
            f"Verified: texts={result['texts_count']}, exercises={result['exercises_count']}, "
            f"examples={result['examples_count']}, errors={result['errors_count']}, "
            f"notes={result['notes_count']}, videos={result['videos_count']}, "
            f"standard={result['standard_count']}"
        )
        print(f"Unsupported: {result['unsupported_open_count']} open, {result['unsupported_resolved_count']} resolved")
        if result["chunk_id_moved"]:
            print(f"Moved chunk IDs (matching text): {result['chunk_id_moved']}")
        if result["not_checked"]:
            print(f"Not checked: {result['not_checked']}")
        for rep in result.get("reports", []):
            print(f"REPORT: {rep}")
        for warn in result.get("warnings", []):
            print(f"WARNING: {warn}", file=sys.stderr)
        for err in result.get("errors", []):
            print(f"ERROR: {err}", file=sys.stderr)

    return 1 if result["status"] == "failed" else 0


if __name__ == "__main__":
    sys.exit(main())
