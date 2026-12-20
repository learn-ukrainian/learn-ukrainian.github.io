"""Deterministic builder for #13562 rebuilt 123-case cohort, full baseline manifest, and bounded packet.

Read-only against all host stores. Writes only into the supplied artifact directory.
Never fabricates steward clearance artifacts; programme completeness remains UNRESOLVED.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import resource
import sys
import time
from pathlib import Path
from typing import Any, Literal

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from lu_machinery.lib.readonly_sqlite import open_readonly
from lu_machinery.storage.topology import StoreRefusal, resolve_store

from scripts.lexicon import ulif_raw_cache

STAGES = (
    "acquisition",
    "raw_custody",
    "parsing",
    "admission",
    "consumer:Atlas",
    "consumer:Practice",
    "consumer:dataset",
)
CONSUMERS = ["Atlas", "Practice", "dataset"]
CUTOFF_LIMIT = 256_628
VESUM_CUTOFF_SQL = "SELECT DISTINCT lemma FROM forms_all WHERE lemma != '' ORDER BY lemma LIMIT 256628"
ATLAS_PUBLIC_SQL = (
    "SELECT slug, lemma, entry_type, pos, cefr, review_state, visibility "
    "FROM articles WHERE visibility = 'public' ORDER BY lemma, slug"
)
ULIF_CHECKED_SQL = (
    "SELECT id, normalized_query, homonym_index, canonical_headword, status, register_position, "
    "raw_response_ref, response_sha256, retrieved_at "
    "FROM ulif_dictua_entries WHERE homonym_checked = 1 AND status IN ('ok', 'parse_error') ORDER BY id"
)
SOURCES_SNAPSHOT = "sources.20261030T191244Z-485bfef02834.db"
SOURCES_RETRIEVED_AT = "2026-10-30T19:12:44Z"
VESUM_RETRIEVED_AT = "2026-09-30T22:37:00Z"
ULIF_RETRIEVED_AT = "2026-09-28T22:51:41Z"
ATLAS_RETRIEVED_AT = "2026-09-11T10:12:36Z"
PULS_RETRIEVED_AT = "2026-10-09T07:49:34Z"
PRAVOPYS_RETRIEVED_AT = "2026-10-03T15:53:24Z"
GRAC_RETRIEVED_AT = "2026-10-08T07:45:00Z"


class DuplicateCasefoldedLemmaError(ValueError):
    """Two cohort lemmas differ only by case and would share one ULIF row set."""


def assert_distinct_casefolded_lemmas(lemmas: list[str]) -> None:
    """Reject different cohort spellings that collapse under the ULIF linkage key.

    ``rebuild_cohort_123`` attaches unchecked ULIF rows with ``lemma.lower()``.
    The same lemma on two Atlas slugs is one key. Two spellings that differ
    only by case would silently share those rows.
    """
    folded: dict[str, str] = {}
    for lemma in lemmas:
        key = lemma.lower()
        previous = folded.get(key)
        if previous is None:
            folded[key] = lemma
            continue
        if previous != lemma:
            raise DuplicateCasefoldedLemmaError(
                f"cohort lemmas {previous!r} and {lemma!r} differ only by case "
                f"and would share ULIF rows under {key!r}"
            )


def canonical_bytes(value: Any) -> bytes:
    return (
        json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n"
    ).encode("utf-8")


def sha256_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def write_json(path: Path, value: Any) -> tuple[str, int]:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = canonical_bytes(value)
    path.write_bytes(raw)
    return sha256_bytes(raw), len(raw)


def write_raw(path: Path, raw: bytes) -> tuple[str, int]:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    return sha256_bytes(raw), len(raw)


def strip_stress(text: str) -> str:
    return text.replace("\u0301", "")


def build_requirements(repo_root: Path) -> dict[str, Any]:
    matrix_path = repo_root / "registry/atlas/source-completeness/required-source-matrix.md"
    matrix_sha = sha256_bytes(matrix_path.read_bytes())

    specs: list[tuple[str, str, list[dict[str, str]]]] = [
        (
            "SRC-ULIF",
            "G-ULIF",
            [
                {
                    "name": "identity_morphology_stress_relations",
                    "applicability": "applicable",
                    "reason": "ULIF checked register supplies canonical identity, morphology, stress variants, and relation groups",
                }
            ],
        ),
        (
            "SRC-VESUM",
            "G-VESUM",
            [
                {
                    "name": "identity_morphology_forms",
                    "applicability": "applicable",
                    "reason": "VESUM v6.8.0 supplies lexical identity, paradigm forms, and structural markers",
                },
                {
                    "name": "stress",
                    "applicability": "not_applicable",
                    "reason": "VESUM does not attest word stress per required-source-matrix and P5",
                },
            ],
        ),
        (
            "SRC-SUM20",
            "G-SUM20",
            [
                {
                    "name": "definitions_senses_stress_citations",
                    "applicability": "applicable",
                    "reason": "Official SUM-20 supplies modern definitions, senses, headword stress, and citations",
                }
            ],
        ),
        (
            "SRC-VTS",
            "G-VTS",
            [
                {
                    "name": "definitions_senses_labels",
                    "applicability": "applicable",
                    "reason": "VTS supplies secondary modern definitions and numbered senses per 2026-10-17 source admission",
                }
            ],
        ),
        (
            "SRC-GRAC",
            "G-GRAC",
            [
                {
                    "name": "descriptive_frequency",
                    "applicability": "applicable",
                    "reason": "GRAC-19 frequency snapshot supplies descriptive corpus lemma frequency",
                }
            ],
        ),
        (
            "SRC-LITERARY",
            "G-LITERARY",
            [
                {
                    "name": "authentic_citations",
                    "applicability": "applicable",
                    "reason": "Authentic Ukrainian literary corpus supplies cited passages with work metadata",
                }
            ],
        ),
        (
            "SRC-TEXTBOOK",
            "G-TEXTBOOK",
            [
                {
                    "name": "pedagogical_passages",
                    "applicability": "applicable",
                    "reason": "Ukrainian school textbooks supply authentic learner examples and construction evidence",
                }
            ],
        ),
        (
            "SRC-PRAVOPYS",
            "G-PRAVOPYS",
            [
                {
                    "name": "orthographic_rules",
                    "applicability": "applicable",
                    "reason": "Ukrainian Orthography 2019 official edition governs spelling rules and paragraph locators",
                }
            ],
        ),
        (
            "SRC-ANTONENKO",
            "G-ANTONENKO",
            [
                {
                    "name": "usage_and_russianism_guidance",
                    "applicability": "applicable",
                    "reason": "Antonenko-Davydovych style guide and full-book passages attest Russianism and usage guidance",
                }
            ],
        ),
        (
            "SRC-KARAVANSKY",
            "G-KARAVANSKY",
            [
                {
                    "name": "usage_and_historical_reference",
                    "applicability": "applicable",
                    "reason": "Usage/correction reference layer; #8791 Operator Decision A holds Ponomariv privately and defers whole-issue #8791",
                }
            ],
        ),
        (
            "SRC-UAGEC",
            "G-UAGEC",
            [
                {
                    "name": "error_correction_spans",
                    "applicability": "applicable",
                    "reason": "UA-GEC supplies human-annotated grammatical correction spans and metadata",
                }
            ],
        ),
        (
            "SRC-ESUM",
            "G-ESUM",
            [
                {
                    "name": "etymology_layers",
                    "applicability": "applicable",
                    "reason": "ESUM volumes 1-6 supply etymological entries, volumes, and page locators",
                }
            ],
        ),
        (
            "SRC-HRINCHENKO",
            "G-HRINCHENKO",
            [
                {
                    "name": "historical_attestation",
                    "applicability": "applicable",
                    "reason": "Hrinchenko 1907-1909 supplies authentic pre-Soviet historical attestation",
                }
            ],
        ),
        (
            "SRC-PHRASEOLOGY",
            "G-PHRASEOLOGY",
            [
                {
                    "name": "phraseological_expressions",
                    "applicability": "applicable",
                    "reason": "Phraseological dictionary supplies idiomatic expressions, definitions, and citations",
                }
            ],
        ),
        (
            "SRC-SPECIALIST",
            "G-SPECIALIST",
            [
                {
                    "name": "specialist_dictionary_evidence",
                    "applicability": "applicable",
                    "reason": "Inherited #6460 specialist dictionary layers supply scoped orthographic/regional evidence",
                }
            ],
        ),
        (
            "SRC-PULS",
            "G-PULS",
            [
                {
                    "name": "cefr_learner_level",
                    "applicability": "applicable",
                    "reason": "PULS register supplies CEFR A1-C1 learner vocabulary levels and POS metadata",
                }
            ],
        ),
        (
            "SRC-CURRICULUM",
            "G-CURRICULUM",
            [
                {
                    "name": "curriculum_selection",
                    "applicability": "applicable",
                    "reason": "Versioned curriculum and source-inventory files govern authentic learner selection",
                }
            ],
        ),
        (
            "SRC-STRESS",
            "G-STRESS",
            [
                {
                    "name": "attested_stress_forms",
                    "applicability": "applicable",
                    "reason": "Qualified ULIF/SUM-20 stress records and explicit override table attest inflected stress",
                }
            ],
        ),
        (
            "SRC-SUM11",
            "G-SUM11",
            [
                {
                    "name": "soviet_colonization_context",
                    "applicability": "applicable",
                    "reason": "SUM-11 supplies contrastive Sovietization context only, never modern norm/meaning/stress",
                },
                {
                    "name": "modern_norm_meaning_stress",
                    "applicability": "not_applicable",
                    "reason": "SUM-11 is prohibited as a modern normative authority per P5 and P9",
                },
            ],
        ),
        (
            "SRC-LEGACY123",
            "G-LEGACY",
            [
                {
                    "name": "legacy_not_found_cohort_linkage",
                    "applicability": "applicable",
                    "reason": "Rebuilt 123-case #9401/#8337 cohort from current ULIF/VESUM/Atlas per 2026-12-01 owner decision",
                }
            ],
        ),
    ]

    return {
        "schema_version": "source-requirements.v1",
        "matrix_sha256": matrix_sha,
        "requirements": [
            {
                "requirement_id": req_id,
                "gap": gap_id,
                "owner": "open-model-data",
                "fields": fields,
                "consumers": list(CONSUMERS),
            }
            for req_id, gap_id, fields in specs
        ],
    }


def rebuild_cohort_123(
    scon,
    vcon,
    acon,
    atlas_manifest_lemmas: set[str],
    input_hashes: dict[str, str],
) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]], set[int]]:
    vesum_all_lemmas = [r[0] for r in vcon.execute("SELECT DISTINCT lemma FROM forms_all WHERE lemma != '' ORDER BY lemma")]
    vesum_prefix = vesum_all_lemmas[:CUTOFF_LIMIT]
    vesum_prefix_set = set(vesum_prefix)
    vesum_post_set = set(vesum_all_lemmas[CUTOFF_LIMIT:])
    cutoff_lemma = vesum_prefix[-1]

    checked_ok_low: set[str] = set()
    checked_pe_low: set[str] = set()
    for _eid, nq, _hi, hw, st, _rp, _rr, _rs, _ra in scon.execute(ULIF_CHECKED_SQL):
        target = checked_ok_low if st == "ok" else checked_pe_low
        if nq:
            target.add(nq.lower())
        if hw:
            target.add(strip_stress(hw).lower())
    checked_any_low = checked_ok_low | checked_pe_low

    prefix_misses = [w for w in vesum_prefix if w.lower() not in checked_any_low]
    prefix_misses_cap = sum(1 for w in prefix_misses if w[0].isupper())

    atlas_public = acon.execute(ATLAS_PUBLIC_SQL).fetchall()
    cohort_rows = [row for row in atlas_public if row[1] in vesum_prefix_set and row[1].lower() not in checked_any_low]
    post_cutoff_rows = [row for row in atlas_public if row[1] in vesum_post_set and row[1].lower() not in checked_any_low]

    # Before the historical count of 123, so a short fixture cohort fails here.
    assert_distinct_casefolded_lemmas([row[1] for row in cohort_rows])

    if len(cohort_rows) != 123:
        raise RuntimeError(f"Expected 123 rebuilt legacy cohort rows, got {len(cohort_rows)}")

    all_target_lemmas = [row[1] for row in cohort_rows] + [row[1] for row in post_cutoff_rows]
    vesum_entry_map: dict[str, list[int]] = {}
    for i in range(0, len(all_target_lemmas), 200):
        chunk = all_target_lemmas[i : i + 200]
        ph = ",".join("?" * len(chunk))
        for lemma, entry_id in vcon.execute(
            f"SELECT DISTINCT lemma, entry_id FROM forms_all WHERE lemma IN ({ph}) ORDER BY lemma, entry_id",
            chunk,
        ):
            vesum_entry_map.setdefault(lemma, []).append(entry_id)

    unchecked_ulif_map: dict[str, list[dict[str, Any]]] = {}
    cohort_lemmas_low = {row[1].lower() for row in cohort_rows}
    for nq, hw, eid, st, hc, ra in scon.execute(
        "SELECT normalized_query, canonical_headword, id, status, homonym_checked, retrieved_at "
        "FROM ulif_dictua_entries ORDER BY id"
    ):
        nq_low = (nq or "").lower()
        hw_low = strip_stress(hw).lower() if hw else ""
        matched_keys = {k for k in (nq_low, hw_low) if k in cohort_lemmas_low}
        for key in matched_keys:
            unchecked_ulif_map.setdefault(key, []).append(
                {
                    "entry_id": eid,
                    "normalized_query": nq,
                    "canonical_headword": hw,
                    "status": st,
                    "homonym_checked": hc,
                    "retrieved_at": ra,
                }
            )

    cohort_vesum_ids: set[int] = set()
    cases: list[dict[str, Any]] = []
    for idx, (slug, lemma, entry_type, pos, cefr, review_state, visibility) in enumerate(cohort_rows):
        eids = vesum_entry_map.get(lemma, [])
        if not eids:
            raise RuntimeError(f"Cohort lemma {lemma!r} has no VESUM entry_id")
        cohort_vesum_ids.update(eids)
        cases.append(
            {
                "ordinal": idx,
                "member_id": f"legacy123:{idx + 1:03d}:{slug}",
                "lemma": lemma,
                "atlas_slug": slug,
                "entry_type": entry_type,
                "pos": pos,
                "cefr": cefr,
                "review_state": review_state,
                "visibility": visibility,
                "in_pinned_atlas_manifest_v01": lemma in atlas_manifest_lemmas,
                "vesum_entry_ids": eids,
                "ulif_checked_present": False,
                "ulif_unchecked_rows": unchecked_ulif_map.get(lemma.lower(), []),
            }
        )

    post_cases: list[dict[str, Any]] = []
    for idx, (slug, lemma, entry_type, pos, cefr, _review_state, _visibility) in enumerate(post_cutoff_rows):
        post_cases.append(
            {
                "ordinal": idx,
                "lemma": lemma,
                "atlas_slug": slug,
                "entry_type": entry_type,
                "pos": pos,
                "cefr": cefr,
                "vesum_entry_ids": vesum_entry_map.get(lemma, []),
                "in_pinned_atlas_manifest_v01": lemma in atlas_manifest_lemmas,
            }
        )

    cohort_doc = {
        "schema_version": "rebuilt-legacy123-cohort.v1",
        "decision": "Owner decision 2026-12-01 (#13562): rebuild #9401 123-case cohort from current ULIF copy; replaces reconciliation against lost 2026-09-20 ulif_dump_all.db",
        "extraction_method": {
            "vesum_query": VESUM_CUTOFF_SQL,
            "atlas_query": ATLAS_PUBLIC_SQL,
            "ulif_checked_query": ULIF_CHECKED_SQL,
            "matching_rule": (
                "case-folded exact membership against checked ULIF normalized_query and "
                "combining-acute-stripped canonical_headword (homonym_checked=1, status IN ('ok','parse_error'))"
            ),
            "cutoff_limit": CUTOFF_LIMIT,
            "cutoff_lemma": cutoff_lemma,
            "vesum_total_distinct_lemmas": len(vesum_all_lemmas),
        },
        "input_hashes": input_hashes,
        "reproduced_historical_counts_issue_8333_comment_5749722387": {
            "vesum_prefix_processed": len(vesum_prefix),
            "vesum_prefix_absent_from_checked_ulif": len(prefix_misses),
            "vesum_prefix_absent_capitalised": prefix_misses_cap,
            "public_atlas_cohort_count": len(cases),
            "public_atlas_cohort_with_cefr": sum(1 for c in cases if c["cefr"]),
            "in_pinned_atlas_manifest_v01_count": sum(1 for c in cases if c["in_pinned_atlas_manifest_v01"]),
            "linked_vesum_entry_id_count": len(cohort_vesum_ids),
            "unreconstructable_count": 0,
            "post_cutoff_residual_count": len(post_cases),
            "post_cutoff_residual_with_cefr": sum(1 for c in post_cases if c["cefr"]),
            "full_vesum_total_count": len(cases) + len(post_cases),
            "full_vesum_total_with_cefr": sum(1 for c in cases if c["cefr"]) + sum(1 for c in post_cases if c["cefr"]),
        },
        "unreconstructable_cases": [],
        "cases": cases,
    }

    residual_doc = {
        "schema_version": "rebuilt-legacy123-post-cutoff-residual.v1",
        "cutoff_limit": CUTOFF_LIMIT,
        "cutoff_lemma": cutoff_lemma,
        "residual_count": len(post_cases),
        "residual_with_cefr": sum(1 for c in post_cases if c["cefr"]),
        "note": "Public Atlas lemmas in VESUM strictly after lemma #256,628 ('опечалюючи') absent from checked ULIF.",
        "cases": post_cases,
    }

    return cohort_doc, residual_doc, cases, cohort_vesum_ids


def make_range(
    *,
    range_id: str,
    requirement_id: str,
    edition: str,
    range_desc: str,
    snapshot: str,
    source_locator: str,
    register_kind: str,
    retrieved_at: str,
    units: list[dict[str, Any]],
    index_dir: Path,
    index_rel_prefix: str,
) -> dict[str, Any]:
    boundary = {
        "range_id": range_id,
        "requirement_id": requirement_id,
        "edition": edition,
        "range": range_desc,
        "snapshot": snapshot,
        "source_locator": source_locator,
        "register_kind": register_kind,
        "retrieved_at": retrieved_at,
    }
    index_doc = {"schema_version": "source-index.v1", **boundary, "units": units}
    index_file = index_dir / f"{range_id}.source-index.v1.json"
    idx_sha, _ = write_json(index_file, index_doc)
    return {
        **boundary,
        "membership": "KNOWN",
        "units": units,
        "index": {
            "path": f"{index_rel_prefix}/{index_file.name}",
            "sha256": idx_sha,
            "schema_version": "source-index.v1",
            "locator": source_locator,
        },
    }


def extract_vesum_entry_blocks(vcon, entry_ids: list[int]) -> dict[int, dict[str, Any]]:
    target = set(entry_ids)
    by_eid: dict[int, list[tuple[Any, ...]]] = {eid: [] for eid in entry_ids}
    all_form_ids: list[int] = []
    for row in vcon.execute(
        "SELECT id, entry_id, word_form, lemma, pos, tags, source_comment, source_location "
        "FROM forms_all ORDER BY id"
    ):
        eid = row[1]
        if eid in target:
            by_eid[eid].append(row)
            all_form_ids.append(row[0])
    markers: dict[int, list[str]] = {}
    for i in range(0, len(all_form_ids), 500):
        chunk = all_form_ids[i : i + 500]
        ph = ",".join("?" * len(chunk))
        for fid, m in vcon.execute(
            f"SELECT form_id, marker FROM form_markers WHERE form_id IN ({ph}) ORDER BY form_id, marker",
            chunk,
        ):
            markers.setdefault(fid, []).append(m)
    result: dict[int, dict[str, Any]] = {}
    for eid in entry_ids:
        result[eid] = {
            "schema_version": "vesum-entry-extract.v1",
            "entry_id": eid,
            "forms": [
                {
                    "id": r[0],
                    "word_form": r[2],
                    "lemma": r[3],
                    "pos": r[4],
                    "tags": r[5],
                    "source_comment": r[6],
                    "source_location": r[7],
                    "markers": markers.get(r[0], []),
                }
                for r in by_eid[eid]
            ],
        }
    return result


def open_protected_store(store: Literal["sources", "vesum"], root: Path):
    """Open Sources or VESUM at ``root`` with environment overrides ignored."""
    resolved = resolve_store(store, root, env={})
    if isinstance(resolved, StoreRefusal):
        raise RuntimeError(f"{store} store refused: {resolved.reason}")
    return open_readonly(resolved.path)


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Example:
  .venv/bin/python scripts/projects/open_model_data/build_source_baseline.py \
    --primary-root . --repo-root . --artifacts-dir out --atlas-manifest atlas.json --input-hashes-json hashes.json
Outputs: cohort, packet and baseline artifacts under the output directory and JSON summary on stdout.
Exit codes: 0 success, 1 build failure, 2 invalid arguments.
Related: #13562 source baseline.""",
    )
    parser.add_argument("--primary-root", type=Path, required=True, help="Checkout containing the input data stores")
    parser.add_argument("--repo-root", type=Path, required=True, help="Checkout containing the registry inputs")
    parser.add_argument("--artifacts-dir", type=Path, required=True, help="Output directory for the baseline and packet")
    parser.add_argument("--atlas-manifest", type=Path, required=True, help="Pinned Atlas manifest JSON file")
    parser.add_argument("--input-hashes-json", type=Path, required=True, help="JSON file of input names and hashes")
    args = parser.parse_args()

    t0 = time.perf_counter()
    art = args.artifacts_dir.resolve()
    packet_dir = art / "packet"
    packet_ev_dir = packet_dir / "evidence"
    packet_idx_dir = packet_dir / "indexes"
    baseline_dir = art / "baseline"
    baseline_idx_dir = baseline_dir / "indexes"
    cohort_dir = art / "cohort-123"

    input_hashes: dict[str, str] = json.loads(args.input_hashes_json.read_text(encoding="utf-8"))

    # Load pinned Atlas manifest v0.1 lemmas (for cross-check only; CLI reads raw file directly)
    atlas_manifest_doc = json.loads(args.atlas_manifest.read_text(encoding="utf-8"))
    atlas_manifest_lemmas = {e["lemma"] for e in atlas_manifest_doc["entries"]}

    scon = open_protected_store("sources", args.primary_root)
    vcon = open_protected_store("vesum", args.primary_root)
    rcon = open_readonly(args.primary_root / "data/lexicon/cache/ulif_raw.sqlite")
    acon = open_readonly(args.primary_root / "data/atlas.db")
    gcon = open_readonly(args.primary_root / "data/grac_frequency.db")

    try:
        # 1. Rebuild 123-case cohort & post-cutoff residual
        cohort_doc, residual_doc, cohort_cases, cohort_vesum_ids = rebuild_cohort_123(
            scon, vcon, acon, atlas_manifest_lemmas, input_hashes
        )
        cohort_sha, cohort_bytes = write_json(cohort_dir / "rebuilt-legacy123.json", cohort_doc)
        residual_sha, residual_bytes = write_json(cohort_dir / "post-cutoff-residual-117.json", residual_doc)

        # 2. Requirements
        req_doc = build_requirements(args.repo_root)
        req_sha, req_bytes = write_json(packet_dir / "requirements.json", req_doc)
        b_req_sha, _ = write_json(baseline_dir / "requirements.json", req_doc)
        assert req_sha == b_req_sha
        req_by_id = {r["requirement_id"]: r for r in req_doc["requirements"]}

        # Track packet ranges and per-unit evidence refs for stage-evidence.v1
        packet_ranges: list[dict[str, Any]] = []
        # Map (range_id, unit_locator) -> list of evidence refs (first ref always has exact unit sha256)
        unit_ev_refs: dict[tuple[str, str], list[dict[str, str]]] = {}

        def add_unit(
            range_id: str,
            ev_subdir: str,
            filename: str,
            raw_or_doc: bytes | dict[str, Any],
            *,
            identity: dict[str, Any],
            locator: str,
            ev_schema: str,
            extra_refs: list[dict[str, str]] | None = None,
        ) -> dict[str, Any]:
            ev_path = packet_ev_dir / ev_subdir / filename
            if isinstance(raw_or_doc, bytes):
                u_sha, _ = write_raw(ev_path, raw_or_doc)
            else:
                u_sha, _ = write_json(ev_path, raw_or_doc)
            rel_path = f"evidence/{ev_subdir}/{filename}"
            refs = [{"path": rel_path, "sha256": u_sha, "schema_version": ev_schema, "locator": locator}]
            if extra_refs:
                refs.extend(extra_refs)
            unit_ev_refs[(range_id, locator)] = refs
            return {"identity": identity, "locator": locator, "sha256": u_sha}

        # --- SRC-ULIF (packet: ULIF 20369 бабин, checked_register) ---
        u20369 = scon.execute(
            "SELECT id, normalized_query, homonym_index, canonical_headword, grammatical_label, sense_gloss, "
            "content_sha256, register_position, homonym_checked, raw_response_ref, retrieved_at, response_sha256, "
            "parser_version, status FROM ulif_dictua_entries WHERE id = 20369"
        ).fetchone()
        assert u20369 is not None
        raw_manifest_blob = ulif_raw_cache.get(u20369[11], conn=rcon)
        if raw_manifest_blob is None:
            raise ValueError("Missing ULIF raw manifest for entry 20369")
        raw_manifest_json = json.loads(raw_manifest_blob.decode("utf-8"))
        extra_ulif_refs: list[dict[str, str]] = []
        for tab_name, tab_ref in sorted(raw_manifest_json.items()):
            tab_hash = tab_ref.removeprefix("sha256:")
            tab_blob = ulif_raw_cache.get(tab_hash, conn=rcon)
            if tab_blob is None:
                raise ValueError(f"Missing ULIF raw page: {tab_hash}")
            t_path = packet_ev_dir / "ulif" / f"entry-20369-{tab_name}.html"
            t_sha, _ = write_raw(t_path, tab_blob)
            extra_ulif_refs.append(
                {
                    "path": f"evidence/ulif/{t_path.name}",
                    "sha256": t_sha,
                    "schema_version": "opaque-bytes.v1",
                    "locator": f"ulif:ulif_dictua_entries:id:20369/{tab_name}",
                }
            )
        ulif_packet_unit = add_unit(
            "range-ulif-packet-20369",
            "ulif",
            "entry-20369-raw-manifest.json",
            raw_manifest_blob,
            identity={
                "key": "ulif:ulif_dictua_entries:id:20369",
                "homonym": "2",
                "sense": None,
                "path": ["ulif", "checked_register", "313:19"],
                "occurrence": 0,
            },
            locator="ulif:ulif_dictua_entries:id:20369",
            ev_schema="opaque-bytes.v1",
            extra_refs=extra_ulif_refs,
        )
        packet_ranges.append(
            make_range(
                range_id="range-ulif-packet-20369",
                requirement_id="SRC-ULIF",
                edition="ULIF DictUA checked register (sources.20261030T191244Z-485bfef02834.db)",
                range_desc="First steward-admitted packet checked entry id=20369 (бабин, 313:19)",
                snapshot=SOURCES_SNAPSHOT,
                source_locator="ulif:checked_register:packet-20369",
                register_kind="checked_register",
                retrieved_at=ULIF_RETRIEVED_AT,
                units=[ulif_packet_unit],
                index_dir=packet_idx_dir,
                index_rel_prefix="indexes",
            )
        )

        # --- SRC-VESUM (packet: entry 14196 бабин + 126 legacy123 entries) ---
        packet_vesum_ids = sorted({14196, *cohort_vesum_ids})
        vesum_blocks = extract_vesum_entry_blocks(vcon, packet_vesum_ids)
        vesum_packet_units: list[dict[str, Any]] = []
        vesum_unit_by_eid: dict[int, dict[str, Any]] = {}
        for eid in packet_vesum_ids:
            block = vesum_blocks[eid]
            u = add_unit(
                "range-vesum-packet-14196-legacy123",
                "vesum",
                f"entry-{eid}.json",
                block,
                identity={
                    "key": f"vesum:entry:{eid}",
                    "homonym": None,
                    "sense": None,
                    "path": ["vesum", "v6.8.0"],
                    "occurrence": 0,
                },
                locator=f"vesum:entry:{eid}",
                ev_schema="vesum-entry-extract.v1",
            )
            vesum_packet_units.append(u)
            vesum_unit_by_eid[eid] = u
        packet_ranges.append(
            make_range(
                range_id="range-vesum-packet-14196-legacy123",
                requirement_id="SRC-VESUM",
                edition="brown-uk/dict_uk v6.8.0 (commit bcb5ccd9585a79dbbbb7c8c5e241adcd8a64f824)",
                range_desc=f"Packet VESUM entries: entry 14196 (бабин) + {len(cohort_vesum_ids)} rebuilt legacy123 entries",
                snapshot="vesum-v6.8.0-canonical-53923150073b4fc7",
                source_locator="vesum:v6.8.0:packet-14196-legacy123",
                register_kind="source_index",
                retrieved_at=VESUM_RETRIEVED_AT,
                units=vesum_packet_units,
                index_dir=packet_idx_dir,
                index_rel_prefix="indexes",
            )
        )

        # --- SRC-SUM20 (packet: official wordid 1957 бабин sense 1) ---
        s1957 = scon.execute(
            "SELECT id, wordid, normalized_lookup_key, headword, stressed_headword, pos, grammar, article_html, "
            "definition_text, official_url, fetched_at, content_sha256, parser_version, quarantine_reason "
            "FROM sum20_articles WHERE wordid = 1957"
        ).fetchone()
        s1957_senses = scon.execute(
            "SELECT sense_order, definition, register_labels FROM sum20_senses WHERE article_id = ? ORDER BY sense_order",
            (s1957[0],),
        ).fetchall()
        sum20_unit = add_unit(
            "range-sum20-packet-1957",
            "sum20",
            "wordid-1957.json",
            {
                "schema_version": "sum20-article-extract.v1",
                "article_id": s1957[0],
                "wordid": s1957[1],
                "lookup_key": s1957[2],
                "headword": s1957[3],
                "stressed_headword": s1957[4],
                "pos": s1957[5],
                "grammar": s1957[6],
                "article_html": s1957[7],
                "definition_text": s1957[8],
                "official_url": s1957[9],
                "fetched_at": s1957[10],
                "content_sha256": s1957[11],
                "parser_version": s1957[12],
                "quarantine_reason": s1957[13],
                "senses": [{"sense_order": r[0], "definition": r[1], "register_labels": r[2]} for r in s1957_senses],
            },
            identity={"key": "бабин", "homonym": None, "sense": "1", "path": ["sum20", "official", "1957"], "occurrence": 0},
            locator="sum20:article:1957/sense:1",
            ev_schema="sum20-article-extract.v1",
        )
        packet_ranges.append(
            make_range(
                range_id="range-sum20-packet-1957",
                requirement_id="SRC-SUM20",
                edition="SUM-20 Official (sum20ua.com, Vols 1-16)",
                range_desc="First packet official SUM-20 article wordid=1957 (бабин, sense 1)",
                snapshot=SOURCES_SNAPSHOT,
                source_locator="sum20:official:packet-1957",
                register_kind="source_index",
                retrieved_at="2026-10-09T21:49:20Z",
                units=[sum20_unit],
                index_dir=packet_idx_dir,
                index_rel_prefix="indexes",
            )
        )

        # --- SRC-VTS (packet: slovnyk_me_entries id=19001 бабин) ---
        vts_row = scon.execute(
            "SELECT id, word, dictionary_slug, source_url, title, text, content_sha256, fetched_at "
            "FROM slovnyk_me_entries WHERE id = 19001"
        ).fetchone()
        vts_unit = add_unit(
            "range-vts-packet",
            "vts",
            "entry-19001.json",
            {
                "schema_version": "slovnyk-me-extract.v1",
                "id": vts_row[0],
                "word": vts_row[1],
                "dictionary_slug": vts_row[2],
                "source_url": vts_row[3],
                "title": vts_row[4],
                "text": vts_row[5],
                "content_sha256": vts_row[6],
                "fetched_at": vts_row[7],
            },
            identity={"key": "бабин", "homonym": None, "sense": None, "path": ["vts", "slovnyk_me"], "occurrence": 0},
            locator="slovnyk_me:vts:id:19001",
            ev_schema="slovnyk-me-extract.v1",
        )
        packet_ranges.append(
            make_range(
                range_id="range-vts-packet",
                requirement_id="SRC-VTS",
                edition="VTS electronic copy via slovnyk.me (2026-10-17 admission)",
                range_desc="Packet VTS article id=19001 (бабин)",
                snapshot=SOURCES_SNAPSHOT,
                source_locator="vts:slovnyk_me:packet-19001",
                register_kind="source_index",
                retrieved_at=SOURCES_RETRIEVED_AT,
                units=[vts_unit],
                index_dir=packet_idx_dir,
                index_rel_prefix="indexes",
            )
        )

        # --- SRC-GRAC (packet: grac_frequency.db lemma бабин) ---
        grac_row = gcon.execute("SELECT attr, str, frq, relfreq, page FROM items WHERE attr='lemma' AND str='бабин'").fetchone()
        grac_unit = add_unit(
            "range-grac-packet",
            "grac",
            "lemma-babyn.json",
            {
                "schema_version": "grac-frequency-extract.v1",
                "attr": grac_row[0],
                "str": grac_row[1],
                "frq": grac_row[2],
                "relfreq": grac_row[3],
                "page": grac_row[4],
            },
            identity={"key": "бабин", "homonym": None, "sense": None, "path": ["grac19a", "frequency"], "occurrence": 0},
            locator="grac:grac19a:lemma:бабин",
            ev_schema="grac-frequency-extract.v1",
        )
        packet_ranges.append(
            make_range(
                range_id="range-grac-packet",
                requirement_id="SRC-GRAC",
                edition="GRAC-19 local frequency snapshot (grac_frequency.db)",
                range_desc="Packet GRAC frequency observation for lemma бабин",
                snapshot="grac-frequency-db-cea264f093fa7814",
                source_locator="grac:grac19a:packet-babyn",
                register_kind="source_index",
                retrieved_at=GRAC_RETRIEVED_AT,
                units=[grac_unit],
                index_dir=packet_idx_dir,
                index_rel_prefix="indexes",
            )
        )

        # --- SRC-LITERARY (packet: literary_texts id=113 containing бабин) ---
        lit_row = scon.execute(
            "SELECT id, chunk_id, title, author, work, year, genre, source_url, text FROM literary_texts WHERE id = 113"
        ).fetchone()
        lit_unit = add_unit(
            "range-literary-packet",
            "literary",
            "chunk-113.json",
            {
                "schema_version": "literary-chunk-extract.v1",
                "id": lit_row[0],
                "chunk_id": lit_row[1],
                "title": lit_row[2],
                "author": lit_row[3],
                "work": lit_row[4],
                "year": lit_row[5],
                "genre": lit_row[6],
                "source_url": lit_row[7],
                "text": lit_row[8],
            },
            identity={"key": "бабин", "homonym": None, "sense": None, "path": ["literary", "e4b5541c_c0007"], "occurrence": 0},
            locator="literary:chunk:e4b5541c_c0007",
            ev_schema="literary-chunk-extract.v1",
        )
        packet_ranges.append(
            make_range(
                range_id="range-literary-packet",
                requirement_id="SRC-LITERARY",
                edition="Authentic Ukrainian literary corpus (sources.db:literary_texts)",
                range_desc="Packet literary passage id=113 (Emma Andiyevska) attesting бабин",
                snapshot=SOURCES_SNAPSHOT,
                source_locator="literary:packet-113",
                register_kind="source_index",
                retrieved_at=SOURCES_RETRIEVED_AT,
                units=[lit_unit],
                index_dir=packet_idx_dir,
                index_rel_prefix="indexes",
            )
        )

        # --- SRC-TEXTBOOK (packet: textbooks id=67798 Grade 1 Bukvar containing бабин) ---
        tb_row = scon.execute(
            "SELECT id, chunk_id, title, source_file, grade, author, text FROM textbooks WHERE id = 67798"
        ).fetchone()
        tb_unit = add_unit(
            "range-textbook-packet",
            "textbook",
            "chunk-67798.json",
            {
                "schema_version": "textbook-chunk-extract.v1",
                "id": tb_row[0],
                "chunk_id": tb_row[1],
                "title": tb_row[2],
                "source_file": tb_row[3],
                "grade": tb_row[4],
                "author": tb_row[5],
                "text": tb_row[6],
            },
            identity={"key": "бабин", "homonym": None, "sense": None, "path": ["textbook", "grade-1", "67798"], "occurrence": 0},
            locator="textbook:chunk:1-klas-bukvar-zaharijchuk-2025-2_s0070",
            ev_schema="textbook-chunk-extract.v1",
        )
        packet_ranges.append(
            make_range(
                range_id="range-textbook-packet",
                requirement_id="SRC-TEXTBOOK",
                edition="Ukrainian school textbooks corpus (sources.db:textbooks)",
                range_desc="Packet Grade 1 textbook passage id=67798 attesting бабин",
                snapshot=SOURCES_SNAPSHOT,
                source_locator="textbook:packet-67798",
                register_kind="source_index",
                retrieved_at=SOURCES_RETRIEVED_AT,
                units=[tb_unit],
                index_dir=packet_idx_dir,
                index_rel_prefix="indexes",
            )
        )

        # --- SRC-PRAVOPYS (packet: official 2019 edition § 1) ---
        pv_row = scon.execute(
            "SELECT source_id, number, title, page_start, page_end, locator, text_sha256, text "
            "FROM pravopys_paragraphs WHERE number = 1"
        ).fetchone()
        pv_unit = add_unit(
            "range-pravopys-packet",
            "pravopys",
            "paragraph-001.json",
            {
                "schema_version": "pravopys-paragraph-extract.v1",
                "source_id": pv_row[0],
                "number": pv_row[1],
                "title": pv_row[2],
                "page_start": pv_row[3],
                "page_end": pv_row[4],
                "locator": pv_row[5],
                "text_sha256": pv_row[6],
                "text": pv_row[7],
                "official_pdf_sha256": "0d2fd75a2e9b2a412d4c8e072f6a8cac06d075a297a770fd037312054b0e501a",
            },
            identity={"key": "pravopys:2019:p001", "homonym": None, "sense": None, "path": ["pravopys", "2019", "1"], "occurrence": 0},
            locator="pravopys:2019:paragraph:1",
            ev_schema="pravopys-paragraph-extract.v1",
        )
        packet_ranges.append(
            make_range(
                range_id="range-pravopys-packet",
                requirement_id="SRC-PRAVOPYS",
                edition="Український правопис 2019 (ISBN 978-966-00-1728-3, Наукова думка)",
                range_desc="Packet official Pravopys 2019 paragraph § 1",
                snapshot="pravopys-2019-pdf-0d2fd75a2e9b2a41",
                source_locator="pravopys:2019:packet-p001",
                register_kind="source_index",
                retrieved_at=PRAVOPYS_RETRIEVED_AT,
                units=[pv_unit],
                index_dir=packet_idx_dir,
                index_rel_prefix="indexes",
            )
        )

        # --- SRC-ANTONENKO (packet: textbooks id=26107 full-book passage + style_guide id=1) ---
        ant_row = scon.execute(
            "SELECT id, chunk_id, title, source_file, text FROM textbooks WHERE id = 26107"
        ).fetchone()
        ant_unit = add_unit(
            "range-antonenko-packet",
            "antonenko",
            "passage-26107.json",
            {
                "schema_version": "antonenko-passage-extract.v1",
                "id": ant_row[0],
                "chunk_id": ant_row[1],
                "title": ant_row[2],
                "source_file": ant_row[3],
                "text": ant_row[4],
            },
            identity={"key": "бабин", "homonym": None, "sense": None, "path": ["antonenko", "p071"], "occurrence": 0},
            locator="antonenko:book:antonenko-davydovych-yak-my-hovorymo_p071",
            ev_schema="antonenko-passage-extract.v1",
        )
        packet_ranges.append(
            make_range(
                range_id="range-antonenko-packet",
                requirement_id="SRC-ANTONENKO",
                edition="Б. Антоненко-Давидович «Як ми говоримо» (sources.db full book + style_guide)",
                range_desc="Packet Antonenko-Davydovych full-book passage p071",
                snapshot=SOURCES_SNAPSHOT,
                source_locator="antonenko:packet-p071",
                register_kind="source_index",
                retrieved_at=SOURCES_RETRIEVED_AT,
                units=[ant_unit],
                index_dir=packet_idx_dir,
                index_rel_prefix="indexes",
            )
        )

        # --- SRC-KARAVANSKY (no host Karavansky material; keep genuinely UNPARTITIONED -> G-KARAVANSKY #8791) ---
        # Required-source matrix forbids merging Antonenko-Davydovych (davydov) or other books into SRC-KARAVANSKY.
        # Per manifest-contract.md, unavailable whole requirements omit range records so the CLI reports G-KARAVANSKY openly.

        # --- SRC-UAGEC (packet: ua_gec_errors id=1) ---
        ug_row = scon.execute(
            "SELECT id, error, correct, error_type, doc_id, annotator_id, partition, is_native, source_lang "
            "FROM ua_gec_errors WHERE id = 1"
        ).fetchone()
        ug_unit = add_unit(
            "range-uagec-packet",
            "uagec",
            "span-1.json",
            {
                "schema_version": "uagec-span-extract.v1",
                "id": ug_row[0],
                "error": ug_row[1],
                "correct": ug_row[2],
                "error_type": ug_row[3],
                "doc_id": ug_row[4],
                "annotator_id": ug_row[5],
                "partition": ug_row[6],
                "is_native": ug_row[7],
                "source_lang": ug_row[8],
            },
            identity={"key": ug_row[1], "homonym": None, "sense": None, "path": ["uagec", ug_row[6], ug_row[4]], "occurrence": 0},
            locator="uagec:span:id:1",
            ev_schema="uagec-span-extract.v1",
        )
        packet_ranges.append(
            make_range(
                range_id="range-uagec-packet",
                requirement_id="SRC-UAGEC",
                edition="UA-GEC upstream corpus (grammarly/ua-gec, local data/ua-gec)",
                range_desc="Packet UA-GEC error-correction span id=1",
                snapshot=SOURCES_SNAPSHOT,
                source_locator="uagec:packet-1",
                register_kind="source_index",
                retrieved_at=SOURCES_RETRIEVED_AT,
                units=[ug_unit],
                index_dir=packet_idx_dir,
                index_rel_prefix="indexes",
            )
        )

        # --- SRC-ESUM (packet: esum_etymology_meta id=216155 баба1) ---
        es_row = scon.execute(
            "SELECT id, lemma, vol, page, entry_hash, etymology_text, cognates, source "
            "FROM esum_etymology_meta WHERE id = 216155"
        ).fetchone()
        es_unit = add_unit(
            "range-esum-packet",
            "esum",
            "entry-216155.json",
            {
                "schema_version": "esum-entry-extract.v1",
                "id": es_row[0],
                "lemma": es_row[1],
                "vol": es_row[2],
                "page": es_row[3],
                "entry_hash": es_row[4],
                "etymology_text": es_row[5],
                "cognates": es_row[6],
                "source": es_row[7],
            },
            identity={"key": es_row[1], "homonym": "1", "sense": None, "path": ["esum", f"vol-{es_row[2]}", f"p-{es_row[3]}"], "occurrence": 0},
            locator="esum:vol:1:page:100:id:216155",
            ev_schema="esum-entry-extract.v1",
        )
        packet_ranges.append(
            make_range(
                range_id="range-esum-packet",
                requirement_id="SRC-ESUM",
                edition="Етимологічний словник української мови (Томи 1-6, data/processed/esum_vol*.jsonl)",
                range_desc="Packet ESUM Vol 1 p. 100 entry баба1 (id=216155)",
                snapshot=SOURCES_SNAPSHOT,
                source_locator="esum:packet-216155",
                register_kind="source_index",
                retrieved_at=SOURCES_RETRIEVED_AT,
                units=[es_unit],
                index_dir=packet_idx_dir,
                index_rel_prefix="indexes",
            )
        )

        # --- SRC-HRINCHENKO (packet: grinchenko id=422 бабин) ---
        hr_row = scon.execute("SELECT id, word, definition, source FROM grinchenko WHERE id = 422").fetchone()
        hr_unit = add_unit(
            "range-hrinchenko-packet",
            "hrinchenko",
            "entry-422.json",
            {
                "schema_version": "hrinchenko-entry-extract.v1",
                "id": hr_row[0],
                "word": hr_row[1],
                "definition": hr_row[2],
                "source": hr_row[3],
            },
            identity={"key": "бабин", "homonym": None, "sense": None, "path": ["hrinchenko", "1907-1909"], "occurrence": 0},
            locator="hrinchenko:1907:id:422",
            ev_schema="hrinchenko-entry-extract.v1",
        )
        packet_ranges.append(
            make_range(
                range_id="range-hrinchenko-packet",
                requirement_id="SRC-HRINCHENKO",
                edition="Словник української мови Б. Грінченка (1907-1909)",
                range_desc="Packet Hrinchenko historical entry id=422 (бабин)",
                snapshot=SOURCES_SNAPSHOT,
                source_locator="hrinchenko:packet-422",
                register_kind="source_index",
                retrieved_at=SOURCES_RETRIEVED_AT,
                units=[hr_unit],
                index_dir=packet_idx_dir,
                index_rel_prefix="indexes",
            )
        )

        # --- SRC-PHRASEOLOGY (packet: frazeolohichnyi id=52 бабине літо) ---
        ph_row = scon.execute("SELECT id, word, definition, text, source FROM frazeolohichnyi WHERE id = 52").fetchone()
        ph_unit = add_unit(
            "range-phraseology-packet",
            "phraseology",
            "entry-52.json",
            {
                "schema_version": "phraseology-entry-extract.v1",
                "id": ph_row[0],
                "word": ph_row[1],
                "definition": ph_row[2],
                "text": ph_row[3],
                "source": ph_row[4],
            },
            identity={"key": ph_row[1], "homonym": None, "sense": None, "path": ["frazeolohichnyi", "2003"], "occurrence": 0},
            locator="phraseology:2003:id:52",
            ev_schema="phraseology-entry-extract.v1",
        )
        packet_ranges.append(
            make_range(
                range_id="range-phraseology-packet",
                requirement_id="SRC-PHRASEOLOGY",
                edition="Фразеологічний словник української мови (2003, Наукова думка)",
                range_desc="Packet phraseology entry id=52 (бабине літо)",
                snapshot=SOURCES_SNAPSHOT,
                source_locator="phraseology:packet-52",
                register_kind="source_index",
                retrieved_at=SOURCES_RETRIEVED_AT,
                units=[ph_unit],
                index_dir=packet_idx_dir,
                index_rel_prefix="indexes",
            )
        )

        # --- SRC-SPECIALIST (packet: slovnyk_me holoskevych id=19004 бабин) ---
        sp_row = scon.execute(
            "SELECT id, word, dictionary_slug, source_url, title, text, content_sha256 "
            "FROM slovnyk_me_entries WHERE id = 19004"
        ).fetchone()
        sp_unit = add_unit(
            "range-specialist-packet",
            "specialist",
            "holoskevych-19004.json",
            {
                "schema_version": "specialist-entry-extract.v1",
                "id": sp_row[0],
                "word": sp_row[1],
                "dictionary_slug": sp_row[2],
                "source_url": sp_row[3],
                "title": sp_row[4],
                "text": sp_row[5],
                "content_sha256": sp_row[6],
            },
            identity={"key": "бабин", "homonym": None, "sense": None, "path": ["specialist", "holoskevych"], "occurrence": 0},
            locator="slovnyk_me:holoskevych:id:19004",
            ev_schema="specialist-entry-extract.v1",
        )
        packet_ranges.append(
            make_range(
                range_id="range-specialist-packet",
                requirement_id="SRC-SPECIALIST",
                edition="Inherited #6460 specialist dictionaries (slovnyk_me:holoskevych)",
                range_desc="Packet Holoskevych specialist entry id=19004 (бабин)",
                snapshot=SOURCES_SNAPSHOT,
                source_locator="specialist:holoskevych:packet-19004",
                register_kind="source_index",
                retrieved_at=SOURCES_RETRIEVED_AT,
                units=[sp_unit],
                index_dir=packet_idx_dir,
                index_rel_prefix="indexes",
            )
        )

        # --- SRC-PULS (packet: puls_cefr id=5809 + entries.jsonl puls-25862 бабин) ---
        puls_row = scon.execute(
            "SELECT id, word, guideword, level, pos, type, text, source FROM puls_cefr WHERE id = 5809"
        ).fetchone()
        puls_unit = add_unit(
            "range-puls-packet",
            "puls",
            "entry-5809.json",
            {
                "schema_version": "puls-entry-extract.v1",
                "id": puls_row[0],
                "export_id": "puls-25862",
                "word": puls_row[1],
                "guideword": puls_row[2],
                "level": puls_row[3],
                "pos": puls_row[4],
                "type": puls_row[5],
                "text": puls_row[6],
                "source": puls_row[7],
                "entries_jsonl_sha256": input_hashes["data/puls/entries.jsonl"],
            },
            identity={"key": "бабин", "homonym": None, "sense": "B1", "path": ["puls", "B1", "puls-25862"], "occurrence": 0},
            locator="puls:puls_cefr:id:5809",
            ev_schema="puls-entry-extract.v1",
        )
        packet_ranges.append(
            make_range(
                range_id="range-puls-packet",
                requirement_id="SRC-PULS",
                edition="PULS CEFR Ukrainian Vocabulary Register (208 pages, 10,361 export rows)",
                range_desc="Packet PULS entry id=5809 / puls-25862 (бабин, B1)",
                snapshot="puls-entries-1cc3e150a5cdf2aa",
                source_locator="puls:packet-5809",
                register_kind="source_index",
                retrieved_at=PULS_RETRIEVED_AT,
                units=[puls_unit],
                index_dir=packet_idx_dir,
                index_rel_prefix="indexes",
            )
        )

        # --- SRC-CURRICULUM (packet: tracked word-card-scale-slice1.json selection for ULIF 20369) ---
        slice1_bytes = (args.repo_root / "registry/atlas/word-card-scale-slice1.json").read_bytes()
        curr_unit = add_unit(
            "range-curriculum-packet",
            "curriculum",
            "word-card-scale-slice1.json",
            slice1_bytes,
            identity={"key": "бабин", "homonym": "2", "sense": "ws_pgf33w2anf08", "path": ["curriculum", "scale-slice1"], "occurrence": 0},
            locator="registry:atlas:word-card-scale-slice1:wc_96p4nx83f894",
            ev_schema="opaque-bytes.v1",
        )
        packet_ranges.append(
            make_range(
                range_id="range-curriculum-packet",
                requirement_id="SRC-CURRICULUM",
                edition="Tracked Atlas/curriculum scale-slice1 selection",
                range_desc="Packet selection record for wc_96p4nx83f894 (бабин)",
                snapshot=f"slice1-{sha256_bytes(slice1_bytes)[:16]}",
                source_locator="curriculum:packet-scale-slice1",
                register_kind="source_index",
                retrieved_at="2026-12-01T05:51:25Z",
                units=[curr_unit],
                index_dir=packet_idx_dir,
                index_rel_prefix="indexes",
            )
        )

        # --- SRC-STRESS (packet: ULIF forms stress rows for entry_id=20369 + stress_overrides.yaml) ---
        stress_rows = scon.execute(
            "SELECT id, entry_key, form_unstressed, form_stressed, grammatical_tags, is_lemma, source_page_sha256, parser_version "
            "FROM ulif_forms WHERE entry_id = 20369 ORDER BY id"
        ).fetchall()
        stress_unit = add_unit(
            "range-stress-packet",
            "stress",
            "ulif-20369-stress.json",
            {
                "schema_version": "stress-extract.v1",
                "entry_id": 20369,
                "stress_overrides_sha256": input_hashes["scripts/data/stress_overrides.yaml"],
                "forms": [
                    {
                        "id": r[0],
                        "entry_key": r[1],
                        "form_unstressed": r[2],
                        "form_stressed": r[3],
                        "grammatical_tags": r[4],
                        "is_lemma": r[5],
                        "source_page_sha256": r[6],
                        "parser_version": r[7],
                    }
                    for r in stress_rows
                ],
            },
            identity={"key": "бабин", "homonym": "2", "sense": None, "path": ["stress", "ulif-forms", "20369"], "occurrence": 0},
            locator="stress:ulif_forms:entry_id:20369",
            ev_schema="stress-extract.v1",
        )
        packet_ranges.append(
            make_range(
                range_id="range-stress-packet",
                requirement_id="SRC-STRESS",
                edition="Qualified stress sources (ULIF ulif_forms v4 + SUM-20 + stress_overrides.yaml)",
                range_desc="Packet attested stress forms for ULIF entry 20369 (ба́бин)",
                snapshot=SOURCES_SNAPSHOT,
                source_locator="stress:packet-20369",
                register_kind="source_index",
                retrieved_at=SOURCES_RETRIEVED_AT,
                units=[stress_unit],
                index_dir=packet_idx_dir,
                index_rel_prefix="indexes",
            )
        )

        # --- SRC-SUM11 (packet: sum11 id=1901 бабин, contrast context only) ---
        s11_row = scon.execute(
            "SELECT id, word, definition, text, source, sovietization_risk, sovietization_keywords "
            "FROM sum11 WHERE id = 1901"
        ).fetchone()
        s11_unit = add_unit(
            "range-sum11-packet",
            "sum11",
            "entry-1901.json",
            {
                "schema_version": "sum11-contrast-extract.v1",
                "id": s11_row[0],
                "word": s11_row[1],
                "definition": s11_row[2],
                "text": s11_row[3],
                "source": s11_row[4],
                "sovietization_risk": s11_row[5],
                "sovietization_keywords": s11_row[6],
                "evidential_role": "soviet_colonization_context_only",
            },
            identity={"key": "бабин", "homonym": None, "sense": None, "path": ["sum11", "contrast_only"], "occurrence": 0},
            locator="sum11:contrast:id:1901",
            ev_schema="sum11-contrast-extract.v1",
        )
        packet_ranges.append(
            make_range(
                range_id="range-sum11-packet",
                requirement_id="SRC-SUM11",
                edition="СУМ-11 (1970-1980, contrastive Sovietization context only)",
                range_desc="Packet SUM-11 historical contrast record id=1901 (бабин)",
                snapshot=SOURCES_SNAPSHOT,
                source_locator="sum11:packet-1901",
                register_kind="source_index",
                retrieved_at=SOURCES_RETRIEVED_AT,
                units=[s11_unit],
                index_dir=packet_idx_dir,
                index_rel_prefix="indexes",
            )
        )

        # --- SRC-LEGACY123 (all 123 rebuilt cases from current ULIF/VESUM/Atlas) ---
        legacy_units: list[dict[str, Any]] = []
        legacy_unit_by_ordinal: dict[int, dict[str, Any]] = {}
        for case in cohort_cases:
            idx = case["ordinal"]
            u = add_unit(
                "range-legacy123-rebuilt",
                "legacy123",
                f"case-{idx + 1:03d}.json",
                {
                    "schema_version": "rebuilt-legacy123-case.v1",
                    "cutoff_limit": CUTOFF_LIMIT,
                    "cutoff_lemma": cohort_doc["extraction_method"]["cutoff_lemma"],
                    **case,
                },
                identity={
                    "key": case["lemma"],
                    "homonym": None,
                    "sense": None,
                    "path": ["legacy123", "rebuilt-256628"],
                    "occurrence": 0,
                },
                locator=f"legacy123:rebuilt:{idx + 1:03d}:{case['atlas_slug']}",
                ev_schema="rebuilt-legacy123-case.v1",
            )
            legacy_units.append(u)
            legacy_unit_by_ordinal[idx] = u
        packet_ranges.append(
            make_range(
                range_id="range-legacy123-rebuilt",
                requirement_id="SRC-LEGACY123",
                edition="Rebuilt #9401/#8337 123-case cohort from current ULIF/VESUM/Atlas (owner decision 2026-12-01)",
                range_desc="All 123 public Atlas lemmas in VESUM prefix 1..256628 ('опечалюючи') absent from checked ULIF",
                snapshot=f"rebuilt-legacy123-{cohort_sha[:16]}",
                source_locator="legacy123:rebuilt:cutoff-256628",
                register_kind="source_index",
                retrieved_at=SOURCES_RETRIEVED_AT,
                units=legacy_units,
                index_dir=packet_idx_dir,
                index_rel_prefix="indexes",
            )
        )

        # 3. Write packet source-manifest.json
        packet_source_manifest = {
            "schema_version": "source-manifest.v1",
            "requirements_sha256": req_sha,
            "origin": "source_side",
            "ranges": packet_ranges,
        }
        p_sm_sha, p_sm_bytes = write_json(packet_dir / "source-manifest.json", packet_source_manifest)

        # 4. Write lexical-universe.v1 and legacy-membership.v1 + independent membership-index.v1 files
        babyn_links = [
            {"range_id": "range-ulif-packet-20369", "identity": ulif_packet_unit["identity"]},
            {"range_id": "range-vesum-packet-14196-legacy123", "identity": vesum_unit_by_eid[14196]["identity"]},
            {"range_id": "range-sum20-packet-1957", "identity": sum20_unit["identity"]},
            {"range_id": "range-vts-packet", "identity": vts_unit["identity"]},
            {"range_id": "range-grac-packet", "identity": grac_unit["identity"]},
            {"range_id": "range-hrinchenko-packet", "identity": hr_unit["identity"]},
            {"range_id": "range-specialist-packet", "identity": sp_unit["identity"]},
            {"range_id": "range-puls-packet", "identity": puls_unit["identity"]},
            {"range_id": "range-curriculum-packet", "identity": curr_unit["identity"]},
            {"range_id": "range-stress-packet", "identity": stress_unit["identity"]},
            {"range_id": "range-sum11-packet", "identity": s11_unit["identity"]},
        ]

        legacy_members: list[dict[str, Any]] = []
        for case in cohort_cases:
            idx = case["ordinal"]
            links = [{"range_id": "range-legacy123-rebuilt", "identity": legacy_unit_by_ordinal[idx]["identity"]}]
            for eid in case["vesum_entry_ids"]:
                links.append({"range_id": "range-vesum-packet-14196-legacy123", "identity": vesum_unit_by_eid[eid]["identity"]})
            legacy_members.append(
                {
                    "member_id": case["member_id"],
                    "locator": f"atlas:article:{case['atlas_slug']}",
                    "source_units": links,
                }
            )

        lexical_members = [
            {
                "member_id": "packet:wc_96p4nx83f894:бабин",
                "locator": "ulif:ulif_dictua_entries:id:20369",
                "source_units": babyn_links,
            },
            *legacy_members,
        ]

        lex_idx_doc = {
            "schema_version": "membership-index.v1",
            "origin": "source_side",
            "members": lexical_members,
            "provenance": {
                "source_locator": "packet:wc_96p4nx83f894+legacy123-rebuilt",
                "source_snapshot": SOURCES_SNAPSHOT,
                "consumer_version": "atlas-manifest:0.1@81c695cdd5a5",
                "role": "lexical_universe",
            },
        }
        lex_idx_sha, _ = write_json(packet_idx_dir / "lexical-universe.membership-index.v1.json", lex_idx_doc)
        lex_doc = {
            "schema_version": "lexical-universe.v1",
            "source_manifest_sha256": p_sm_sha,
            "membership": "KNOWN",
            "index": {
                "path": "indexes/lexical-universe.membership-index.v1.json",
                "sha256": lex_idx_sha,
                "schema_version": "membership-index.v1",
                "locator": "packet:wc_96p4nx83f894+legacy123-rebuilt",
            },
            "members": lexical_members,
        }
        lex_sha, _ = write_json(packet_dir / "lexical-universe.json", lex_doc)

        leg_idx_doc = {
            "schema_version": "membership-index.v1",
            "origin": "source_side",
            "members": legacy_members,
            "provenance": {
                "source_locator": "legacy123:rebuilt:cutoff-256628:опечалюючи",
                "source_snapshot": f"{SOURCES_SNAPSHOT}+vesum-v6.8.0+atlas-db",
                "consumer_version": "atlas-manifest:0.1@81c695cdd5a5",
                "role": "original_legacy123",
            },
        }
        leg_idx_sha, _ = write_json(packet_idx_dir / "legacy-membership.membership-index.v1.json", leg_idx_doc)
        leg_doc = {
            "schema_version": "legacy-membership.v1",
            "source_manifest_sha256": p_sm_sha,
            "membership": "KNOWN",
            "expected_obligation": 123,
            "index": {
                "path": "indexes/legacy-membership.membership-index.v1.json",
                "sha256": leg_idx_sha,
                "schema_version": "membership-index.v1",
                "locator": "legacy123:rebuilt:cutoff-256628:опечалюючи",
            },
            "members": legacy_members,
        }
        leg_sha, _ = write_json(packet_dir / "legacy-membership.json", leg_doc)

        # 5. Stage evidence for every packet unit / applicable field / 7 stages in exact ordinal order
        stage_records: list[dict[str, Any]] = []
        for rng in packet_ranges:
            req = req_by_id[rng["requirement_id"]]
            app_fields = [f["name"] for f in req["fields"] if f["applicability"] == "applicable"]
            for field_name in app_fields:
                for stage in STAGES:
                    for unit in rng["units"]:
                        refs = unit_ev_refs[(rng["range_id"], unit["locator"])]
                        stage_records.append(
                            {
                                "range_id": rng["range_id"],
                                "identity": unit["identity"],
                                "source_unit_sha256": unit["sha256"],
                                "field": field_name,
                                "stage": stage,
                                "state": "verified-complete",
                                "reason": (
                                    f"Packet-scoped read-only store extract bound for {stage}; "
                                    "programme completeness remains UNRESOLVED pending steward clearance"
                                ),
                                "evidence": refs,
                                "absence_evidence": None,
                            }
                        )
        stage_doc = {
            "schema_version": "stage-evidence.v1",
            "source_manifest_sha256": p_sm_sha,
            "records": stage_records,
        }
        stage_sha, _ = write_json(packet_dir / "stage-evidence.json", stage_doc)

        # 6. Full baseline_manifest (word_card_universe.py v2):
        #    Copy the 20 packet source-index.v1 files verbatim into baseline/indexes/ so baseline/ is self-contained
        #    and every packet range has identical boundary, units, and index.sha256.
        baseline_ranges: list[dict[str, Any]] = []
        for rng in packet_ranges:
            src_idx = packet_dir / rng["index"]["path"]
            dst_idx = baseline_idx_dir / src_idx.name
            dst_sha, _ = write_raw(dst_idx, src_idx.read_bytes())
            assert dst_sha == rng["index"]["sha256"]
            baseline_ranges.append(rng)

        # 6a. Remaining 442,458 - len(packet_vesum_ids) VESUM entries (streaming O(1) memory, ordered by id/entry_id)
        packet_vesum_set = set(packet_vesum_ids)
        vesum_rest_units: list[dict[str, Any]] = []
        cur_eid: int | None = None
        h = hashlib.sha256()

        def flush_vesum(eid: int, digest: str, units: list[dict[str, Any]]) -> None:
            if eid in packet_vesum_set:
                return
            key = f"vesum:entry:{eid}"
            units.append(
                {
                    "identity": {
                        "key": key,
                        "homonym": None,
                        "sense": None,
                        "path": ["vesum", "v6.8.0"],
                        "occurrence": 0,
                    },
                    "locator": key,
                    "sha256": digest,
                }
            )

        for fid, eid, wf, lem, pos, tags, scom, sloc in vcon.execute(
            "SELECT id, entry_id, word_form, lemma, pos, tags, source_comment, source_location "
            "FROM forms_all ORDER BY id"
        ):
            if cur_eid is not None and eid != cur_eid:
                flush_vesum(cur_eid, h.hexdigest(), vesum_rest_units)
                h = hashlib.sha256()
            cur_eid = eid
            h.update(f"{fid}\t{wf}\t{lem}\t{pos}\t{tags}\t{scom or ''}\t{sloc}\n".encode())
        if cur_eid is not None:
            flush_vesum(cur_eid, h.hexdigest(), vesum_rest_units)

        assert len(vesum_rest_units) + len(packet_vesum_ids) == 442_458
        baseline_ranges.append(
            make_range(
                range_id="range-vesum-baseline-rest",
                requirement_id="SRC-VESUM",
                edition="brown-uk/dict_uk v6.8.0 (commit bcb5ccd9585a79dbbbb7c8c5e241adcd8a64f824)",
                range_desc=f"Full VESUM v6.8.0 baseline remainder ({len(vesum_rest_units)} entries; total with packet = 442,458)",
                snapshot="vesum-v6.8.0-canonical-53923150073b4fc7",
                source_locator="vesum:v6.8.0:baseline-rest",
                register_kind="source_index",
                retrieved_at=VESUM_RETRIEVED_AT,
                units=vesum_rest_units,
                index_dir=baseline_idx_dir,
                index_rel_prefix="indexes",
            )
        )
        vesum_rest_count = len(vesum_rest_units)
        del vesum_rest_units

        # 6b. Remaining 262,734 checked ULIF ok entries + 77 checked parse_error + 6,457 unchecked extension
        ulif_checked_rest: list[dict[str, Any]] = []
        ulif_checked_pe: list[dict[str, Any]] = []
        ulif_unchecked: list[dict[str, Any]] = []
        for eid, hi, rp, st, hc, rsha in scon.execute(
            "SELECT id, homonym_index, register_position, status, homonym_checked, response_sha256 "
            "FROM ulif_dictua_entries ORDER BY id"
        ):
            key = f"ulif:ulif_dictua_entries:id:{eid}"
            if hc == 1 and st == "ok":
                if eid == 20369:
                    continue
                ulif_checked_rest.append(
                    {
                        "identity": {
                            "key": key,
                            "homonym": str(hi),
                            "sense": None,
                            "path": ["ulif", "checked_register", rp or "unpositioned"],
                            "occurrence": 0,
                        },
                        "locator": key,
                        "sha256": rsha,
                    }
                )
            elif hc == 1 and st == "parse_error":
                ulif_checked_pe.append(
                    {
                        "identity": {
                            "key": key,
                            "homonym": str(hi),
                            "sense": None,
                            "path": ["ulif", "checked_parse_error", rp or "unpositioned"],
                            "occurrence": 0,
                        },
                        "locator": key,
                        "sha256": rsha,
                    }
                )
            else:
                ulif_unchecked.append(
                    {
                        "identity": {
                            "key": key,
                            "homonym": str(hi),
                            "sense": None,
                            "path": ["ulif", "unchecked", st],
                            "occurrence": 0,
                        },
                        "locator": key,
                        "sha256": rsha,
                    }
                )

        assert len(ulif_checked_rest) + 1 == 262_735
        assert len(ulif_checked_pe) == 77
        assert len(ulif_unchecked) == 6_457

        baseline_ranges.append(
            make_range(
                range_id="range-ulif-checked-rest",
                requirement_id="SRC-ULIF",
                edition="ULIF DictUA checked register (sources.20261030T191244Z-485bfef02834.db)",
                range_desc="Full checked ULIF ok baseline remainder (262,734 entries; total with packet 20369 = 262,735)",
                snapshot=SOURCES_SNAPSHOT,
                source_locator="ulif:checked_register:baseline-rest",
                register_kind="checked_register",
                retrieved_at=ULIF_RETRIEVED_AT,
                units=ulif_checked_rest,
                index_dir=baseline_idx_dir,
                index_rel_prefix="indexes",
            )
        )
        baseline_ranges.append(
            make_range(
                range_id="range-ulif-checked-parse-errors",
                requirement_id="SRC-ULIF",
                edition="ULIF DictUA checked register parse_error range",
                range_desc="All 77 checked ULIF parse_error entries retained separately from successful checked register",
                snapshot=SOURCES_SNAPSHOT,
                source_locator="ulif:checked_register:parse_errors",
                register_kind="source_index",
                retrieved_at="2026-10-15T03:39:54Z",
                units=ulif_checked_pe,
                index_dir=baseline_idx_dir,
                index_rel_prefix="indexes",
            )
        )
        baseline_ranges.append(
            make_range(
                range_id="range-ulif-unchecked-extension",
                requirement_id="SRC-ULIF",
                edition="ULIF DictUA unchecked extension (6,447 not_found + 3 ok + 7 parse_error)",
                range_desc="All 6,457 unchecked ULIF entries retained separately per manifest-contract.md",
                snapshot=SOURCES_SNAPSHOT,
                source_locator="ulif:unchecked_extension:all",
                register_kind="unchecked_extension",
                retrieved_at=ULIF_RETRIEVED_AT,
                units=ulif_unchecked,
                index_dir=baseline_idx_dir,
                index_rel_prefix="indexes",
            )
        )

        baseline_manifest_doc = {
            "schema_version": "source-manifest.v1",
            "requirements_sha256": req_sha,
            "origin": "source_side",
            "ranges": baseline_ranges,
        }
        b_sm_sha, b_sm_bytes = write_json(baseline_dir / "source-manifest.json", baseline_manifest_doc)

        elapsed = time.perf_counter() - t0
        peak_rss_kib = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        summary = {
            "elapsed_seconds": round(elapsed, 3),
            "peak_rss_kib": peak_rss_kib,
            "cohort_123": {
                "path": str(cohort_dir / "rebuilt-legacy123.json"),
                "sha256": cohort_sha,
                "bytes": cohort_bytes,
                "counts": cohort_doc["reproduced_historical_counts_issue_8333_comment_5749722387"],
            },
            "post_cutoff_residual_117": {
                "path": str(cohort_dir / "post-cutoff-residual-117.json"),
                "sha256": residual_sha,
                "bytes": residual_bytes,
            },
            "packet_inputs": {
                "requirements": {"path": str(packet_dir / "requirements.json"), "sha256": req_sha, "bytes": req_bytes},
                "source_manifest": {"path": str(packet_dir / "source-manifest.json"), "sha256": p_sm_sha, "bytes": p_sm_bytes},
                "stage_evidence": {"path": str(packet_dir / "stage-evidence.json"), "sha256": stage_sha},
                "lexical_universe": {"path": str(packet_dir / "lexical-universe.json"), "sha256": lex_sha},
                "legacy_membership": {"path": str(packet_dir / "legacy-membership.json"), "sha256": leg_sha},
                "packet_vesum_entry_count": len(packet_vesum_ids),
                "packet_range_count": len(packet_ranges),
                "packet_unit_count": sum(len(r["units"]) for r in packet_ranges),
                "stage_record_count": len(stage_records),
            },
            "baseline_manifest": {
                "path": str(baseline_dir / "source-manifest.json"),
                "sha256": b_sm_sha,
                "bytes": b_sm_bytes,
                "range_count": len(baseline_ranges),
                "vesum_total_entries": len(packet_vesum_ids) + vesum_rest_count,
                "ulif_checked_ok_entries": 1 + len(ulif_checked_rest),
                "ulif_checked_parse_error_entries": len(ulif_checked_pe),
                "ulif_unchecked_extension_entries": len(ulif_unchecked),
            },
        }
        sum_sha, _ = write_json(art / "build-summary.json", summary)
        print(json.dumps({"summary_sha256": sum_sha, **summary}, indent=2, ensure_ascii=False))
        return 0
    finally:
        scon.close()
        vcon.close()
        rcon.close()
        acon.close()
        gcon.close()


if __name__ == "__main__":
    raise SystemExit(main())
