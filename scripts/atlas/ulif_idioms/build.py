"""End-to-end builder for the canonical ULIF idioms file for the new Word Atlas (#14568).

Produces:
1. ``ulif_idioms.json`` (one self-contained file containing:
   - metadata, source citations, 200-name equivalence proof summary, and counts
   - ``idioms``: every ULIF idiom name keyed by ``idiom_key``, with its structured
     articles (``headword_formula``, ``grammar_note``, ``senses`` with separated
     ``examples`` and ``author``, ``clean_text``), named ``source_id``/``source_citation``,
     ``match_tier``, ``corpus_frequency``, and ``open_reason`` if still without text
   - ``words``: for every word (keyed by ``spelling#homonym_index`` AND indexed by
     ``spelling``), its ordered list of idioms sorted by ``corpus_chunks`` descending
     then display name, with homonym resolution flags and ambiguity markers
   - ``open_idioms``: every idiom without text, with its reason and ULIF fetch target)
2. ``ulif_idioms.sha256`` — SHA-256 digest of ``ulif_idioms.json``.
3. ``equivalence_proof_200.json`` — full 200-name side-by-side equivalence proof record.
4. ``open_fetch_list.json`` — ordered list of open idioms ready for ``fetch.py``.
"""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import sys
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from scripts.atlas.ulif_idioms.clean import (
    FRAZ_2003_CITATION,
    FRAZ_2003_SOURCE_ID,
    ULIF_CITATION,
    ULIF_SOURCE_ID,
    article_to_dict,
)
from scripts.atlas.ulif_idioms.corpus_freq import (
    CORPUS_FTS_TABLES,
    CORPUS_SIGNAL_NAME,
    CorpusFrequency,
    score_idioms_in_corpus,
)
from scripts.atlas.ulif_idioms.extract import (
    UlifIdiomLink,
    extract_ulif_phraseology,
    resolve_homonym_links,
)
from scripts.atlas.ulif_idioms.fetch import LEDGER_FILENAME, IdiomFetchLedger, build_open_fetch_list
from scripts.atlas.ulif_idioms.match import (
    EQUIVALENCE_SAMPLE_SIZE,
    load_frazeolohichnyi_index,
    match_all_ulif_idioms,
    prove_ulif_2003_equivalence,
)

SCHEMA_VERSION = "ulif-idioms-v1"
REPO_SIZE_LIMIT_BYTES = 5 * 1024 * 1024


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def build_idioms_dataset(
    *,
    sources_db: Path,
    raw_cache_db: Path,
    ledger_db: Path,
    output_dir: Path,
    fetch_state_dir: Path | None = None,
    proof_sample_size: int = EQUIVALENCE_SAMPLE_SIZE,
    min_proof_sample_size: int = EQUIVALENCE_SAMPLE_SIZE,
    allow_missing_raw: bool = False,
    skip_corpus_freq: bool = False,
) -> dict[str, Any]:
    """Run the full offline assembly pipeline and write artifacts to *output_dir*.

    Fails closed when ``corpus.missing_raw_count > 0`` unless ``allow_missing_raw=True``.
    Requires at least ``min_proof_sample_size`` dual-attested idioms (default 200) to
    authorize the 2003 dictionary join.
    """
    output_dir.mkdir(parents=True, exist_ok=True)

    corpus = extract_ulif_phraseology(
        ledger_db=ledger_db,
        raw_cache_db=raw_cache_db,
        sources_db=sources_db,
    )
    if corpus.missing_raw_count > 0 and not allow_missing_raw:
        raise RuntimeError(
            f"missing or empty raw ULIF phraseology pages ({corpus.missing_raw_count}): "
            f"{corpus.missing_raw_entries[:10]}; pass allow_missing_raw=True only for partial recovery."
        )
    fraz_index = load_frazeolohichnyi_index(sources_db)
    proof = prove_ulif_2003_equivalence(
        corpus,
        fraz_index,
        sample_size=proof_sample_size,
        min_sample_size=min_proof_sample_size,
    )

    # Load any previously fetched ULIF idioms from resumable fetch ledger
    fetched_texts: dict[str, tuple[str, str]] = {}
    if fetch_state_dir is not None:
        fetch_ledger_path = fetch_state_dir / LEDGER_FILENAME
        if fetch_ledger_path.exists():
            fl = IdiomFetchLedger(fetch_ledger_path)
            try:
                fetched_texts = fl.load_fetched_texts()
            finally:
                fl.close()

    # Gate: match_all_ulif_idioms refuses if proof.verified is False
    records, tier_counts = match_all_ulif_idioms(
        corpus,
        fraz_index,
        proof=proof,
        fetched_ulif_texts=fetched_texts,
    )

    idiom_clean_texts = {k: r.articles[0].clean_text for k, r in records.items() if r.articles}
    resolved_links, homonym_stats = resolve_homonym_links(
        corpus.raw_links,
        homonyms_by_spelling=corpus.homonyms_by_spelling,
        idiom_texts_by_key=idiom_clean_texts,
    )

    if skip_corpus_freq:
        freq_map = {k: CorpusFrequency(0, {}) for k in records}
    else:
        freq_map = score_idioms_in_corpus(
            {k: r.display_name for k, r in records.items()},
            sources_db=sources_db,
        )

    # Group resolved links by idiom_key and by word entry_key
    words_by_idiom: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    links_by_entry: dict[str, list[UlifIdiomLink]] = collections.defaultdict(list)
    entries_by_spelling: dict[str, list[str]] = collections.defaultdict(list)

    for lk in resolved_links:
        words_by_idiom[lk.idiom_key].append(
            {
                "entry_key": lk.entry_key,
                "spelling": lk.spelling,
                "homonym_index": lk.homonym_index,
                "option_value": lk.option_value,
                "homonym_ambiguous": lk.homonym_ambiguous,
                "homonym_resolution": lk.homonym_resolution,
                "homonym_note": lk.homonym_note,
            }
        )
        links_by_entry[lk.entry_key].append(lk)
        if lk.entry_key not in entries_by_spelling[lk.spelling]:
            entries_by_spelling[lk.spelling].append(lk.entry_key)

    # Build idioms dictionary
    idioms_out: dict[str, dict[str, Any]] = {}
    open_for_fetch_map: dict[str, tuple[str, str]] = {}
    for key in sorted(records):
        rec = records[key]
        freq = freq_map.get(key, CorpusFrequency(0, {}))
        idioms_out[key] = {
            "idiom_key": rec.idiom_key,
            "display_name": rec.display_name,
            "display_variants": corpus.idiom_all_display_variants.get(key, [rec.display_name]),
            "status": "open" if rec.match_tier == "open" else "resolved",
            "match_tier": rec.match_tier,
            "source_id": rec.source_id,
            "source_citation": rec.source_citation,
            "fraz_row_ids": rec.fraz_row_ids,
            "ulif_response_sha256": rec.ulif_response_sha256,
            "open_reason": rec.open_reason,
            "corpus_chunks": freq.total_chunks,
            "corpus_breakdown": freq.breakdown,
            "articles": [article_to_dict(art) for art in rec.articles],
            "words": words_by_idiom.get(key, []),
        }
        if rec.match_tier == "open":
            open_for_fetch_map[key] = (rec.display_name, rec.open_reason or "open")

    # Build per-word ordered idiom lists (ordered by corpus_chunks DESC, then display_name ASC)
    words_out: dict[str, dict[str, Any]] = {}
    for entry_key in sorted(links_by_entry):
        word_links = links_by_entry[entry_key]
        word_meta = corpus.word_entries.get(entry_key)
        ordered_items: list[dict[str, Any]] = []
        for lk in word_links:
            freq = freq_map.get(lk.idiom_key, CorpusFrequency(0, {}))
            rec = records[lk.idiom_key]
            ordered_items.append(
                {
                    "idiom_key": lk.idiom_key,
                    "display_name": lk.option_value,
                    "corpus_chunks": freq.total_chunks,
                    "status": "open" if rec.match_tier == "open" else "resolved",
                    "source_id": rec.source_id,
                    "ulif_option_order": lk.option_order,
                    "homonym_ambiguous": lk.homonym_ambiguous,
                    "homonym_resolution": lk.homonym_resolution,
                    "homonym_note": lk.homonym_note,
                }
            )
        ordered_items.sort(key=lambda it: (-int(it["corpus_chunks"]), str(it["display_name"]).lower(), str(it["idiom_key"])))
        for rank, item in enumerate(ordered_items, start=1):
            item["rank"] = rank

        sp = word_links[0].spelling
        hi = word_links[0].homonym_index
        words_out[entry_key] = {
            "entry_key": entry_key,
            "spelling": sp,
            "homonym_index": hi,
            "canonical_headword": word_meta.canonical_headword if word_meta else sp,
            "grammatical_label": word_meta.grammatical_label if word_meta else "",
            "sense_gloss": word_meta.sense_gloss if word_meta else "",
            "idiom_count": len(ordered_items),
            "resolved_count": sum(1 for it in ordered_items if it["status"] == "resolved"),
            "open_count": sum(1 for it in ordered_items if it["status"] == "open"),
            "idioms": ordered_items,
        }

    open_targets = build_open_fetch_list(open_for_fetch_map, resolved_links)
    resolved_total = sum(1 for r in records.values() if r.match_tier != "open")
    open_total = len(records) - resolved_total
    nonzero_corpus = sum(1 for f in freq_map.values() if f.total_chunks > 0)

    payload = {
        "schema_version": SCHEMA_VERSION,
        "generated_at": datetime.now(UTC).isoformat(),
        "sources": {
            ULIF_SOURCE_ID: ULIF_CITATION,
            FRAZ_2003_SOURCE_ID: FRAZ_2003_CITATION,
        },
        "corpus_signal": {
            "name": CORPUS_SIGNAL_NAME,
            "tables": [tbl for _lbl, tbl in CORPUS_FTS_TABLES],
            "idioms_with_nonzero_hits": nonzero_corpus,
            "ordering_rule": "corpus_chunks DESC, display_name ASC, idiom_key ASC",
        },
        "counts": {
            "ulif_phraseology_pages": corpus.page_count,
            "ulif_missing_raw_pages": corpus.missing_raw_count,
            "ulif_missing_raw_entries": corpus.missing_raw_entries,
            "ulif_raw_links": corpus.total_links,
            "resolved_word_idiom_links": len(resolved_links),
            "distinct_ulif_idioms": len(records),
            "resolved_idioms": resolved_total,
            "open_idioms": open_total,
            "word_entries_with_idioms": len(words_out),
            "distinct_spellings_with_idioms": len(entries_by_spelling),
            "match_tiers": tier_counts,
            "homonym_resolution": homonym_stats,
        },
        "equivalence_proof_summary": {
            "sample_size": proof.sample_size,
            "total_dual_attested": proof.total_dual_attested,
            "same_work_count": proof.same_work_count,
            "same_work_rate": round(proof.same_work_rate, 4),
            "verified": proof.verified,
            "mean_full_similarity": round(proof.mean_full_similarity, 4),
            "median_full_similarity": round(proof.median_full_similarity, 4),
            "mean_core_similarity": round(proof.mean_core_similarity, 4),
            "median_core_similarity": round(proof.median_core_similarity, 4),
            "category_counts": proof.category_counts,
        },
        "idioms": idioms_out,
        "words": words_out,
        "words_by_spelling": {sp: sorted(keys) for sp, keys in sorted(entries_by_spelling.items())},
        "open_idioms": [t.to_dict() for t in open_targets],
    }

    idioms_path = output_dir / "ulif_idioms.json"
    idioms_path.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    idioms_sha = _sha256_file(idioms_path)
    idioms_size = idioms_path.stat().st_size
    (output_dir / "ulif_idioms.sha256").write_text(f"{idioms_sha}  {idioms_path.name}\n", encoding="utf-8")

    proof_path = output_dir / "equivalence_proof_200.json"
    proof_path.write_text(json.dumps(proof.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")

    fetch_list_path = output_dir / "open_fetch_list.json"
    fetch_list_path.write_text(
        json.dumps(
            {
                "generated_at": payload["generated_at"],
                "open_count": len(open_targets),
                "items": [t.to_dict() for t in open_targets],
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    return {
        "idioms_file": str(idioms_path),
        "idioms_sha256": idioms_sha,
        "idioms_size_bytes": idioms_size,
        "exceeds_repo_limit_5mb": idioms_size > REPO_SIZE_LIMIT_BYTES,
        "proof_file": str(proof_path),
        "fetch_list_file": str(fetch_list_path),
        "counts": payload["counts"],
        "equivalence_proof_summary": payload["equivalence_proof_summary"],
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build the canonical ULIF idioms file for Word Atlas cards (#14568).")
    parser.add_argument("--sources-db", type=Path, required=True)
    parser.add_argument("--raw-cache-db", type=Path, required=True)
    parser.add_argument("--ledger-db", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--fetch-state-dir", type=Path, default=None)
    parser.add_argument("--allow-missing-raw", action="store_true")
    parser.add_argument("--skip-corpus-freq", action="store_true")
    args = parser.parse_args(argv)

    summary = build_idioms_dataset(
        sources_db=args.sources_db,
        raw_cache_db=args.raw_cache_db,
        ledger_db=args.ledger_db,
        output_dir=args.output_dir,
        fetch_state_dir=args.fetch_state_dir,
        allow_missing_raw=args.allow_missing_raw,
        skip_corpus_freq=args.skip_corpus_freq,
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
