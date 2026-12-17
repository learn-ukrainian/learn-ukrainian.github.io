#!/usr/bin/env python3
"""Enrich and disambiguate heteronyms/homographs in the Word Atlas (#8022).

Loads the sourced Atlas heteronyms (``curated_heteronyms.json``, written by
``source_heteronyms.py``) and scans live official СУМ-20 rows for distinct
stressed-headword candidates. Candidate evidence needs independent semantic
adjudication.

Usage:
    .venv/bin/python scripts/lexicon/enrich_heteronyms.py --lemma город
    .venv/bin/python scripts/lexicon/enrich_heteronyms.py --lemma замок
    .venv/bin/python scripts/lexicon/enrich_heteronyms.py --scan
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sqlite3
import sys
from contextlib import closing
from functools import lru_cache
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.lexicon.manifest_io import write_manifest
from scripts.lexicon.sum20_store import Sum20StoreError, open_sum20
from scripts.wiki.sum20_official import live_article_predicate, normalize_sum20_lookup, sum20_live_article_where


@lru_cache(maxsize=1)
def _resolve_primary_checkout() -> Path | None:
    parts = ROOT.parts
    if ".worktrees" in parts:
        return Path(*parts[: parts.index(".worktrees")])
    return ROOT


def _resolve_sources_db() -> Path:
    env_path = os.environ.get("SOURCES_DB_PATH")
    if env_path and Path(env_path).is_file():
        return Path(env_path)
    local = ROOT / "data" / "sources.db"
    if local.is_file() and local.stat().st_size > 1_000_000:
        return local
    primary = _resolve_primary_checkout()
    if primary:
        prim_db = primary / "data" / "sources.db"
        if prim_db.is_file():
            return prim_db
    return local


def _resolve_vesum_db() -> Path:
    env_path = os.environ.get("VESUM_DB_PATH")
    if env_path and Path(env_path).is_file():
        return Path(env_path)
    local = ROOT / "data" / "vesum.db"
    if local.is_file() and local.stat().st_size > 1_000_000:
        return local
    primary = _resolve_primary_checkout()
    if primary:
        prim_db = primary / "data" / "vesum.db"
        if prim_db.is_file():
            return prim_db
    return local


CURATED_PATH = Path(__file__).resolve().parent / "curated_heteronyms.json"
CURATED_HETERONYMS: dict[str, list[dict[str, Any]]] = json.loads(CURATED_PATH.read_text(encoding="utf-8"))
HELD_HETERONYMS = frozenset(json.loads(CURATED_PATH.with_name("curated_heteronyms_held.json").read_text(encoding="utf-8")))


def _clean_stressed_headword(stressed_headword: str) -> str:
    """Separate dictionary article numbers from headword and normalize combining accents."""
    cleaned = re.sub(r"\s+\d+$", "", (stressed_headword or "").strip())
    return cleaned.replace("̀", "́")


def build_heteronyms_for_lemma(lemma: str) -> list[dict[str, Any]] | None:
    """Return curated or decolonized modern heteronym definitions for lemma. A held word has none."""
    if normalize_sum20_lookup(lemma) in HELD_HETERONYMS:
        return None
    if lemma in CURATED_HETERONYMS:
        return CURATED_HETERONYMS[lemma]

    # Decolonized lookup: modern authoritative СУМ-20 / ВТС + Soviet colonization context
    try:
        from scripts.lexicon.sum20_lookup import lookup_decolonized_heteronym_evidence

        ev = lookup_decolonized_heteronym_evidence(lemma)
        s20 = ev.get("modern_sum20", [])
        if len(s20) >= 2:
            # Check unique stress patterns across articles. If there are at least two distinct
            # stress patterns, this is a genuine heteronym pair/set.
            unique_stresses = {
                _clean_stressed_headword(s.get("stressed_headword", "")) for s in s20 if s.get("stressed_headword")
            }
            unique_stresses.discard("")
            if len(unique_stresses) >= 2:
                items = []
                col = ev.get("soviet_colonization_context")
                for s in s20:
                    raw_head = s.get("stressed_headword", "")
                    head = _clean_stressed_headword(raw_head) or raw_head or lemma
                    senses = s.get("senses", [])
                    defn = senses[0]["definition"] if senses else (s.get("definition") or "")
                    item: dict[str, Any] = {
                        "headword": head,
                        "gloss": defn[:120].strip(),
                        "short_label": s.get("grammar") or s.get("pos") or "",
                        "pos": "noun" if s.get("pos") in ("ч.", "ж.", "с.") else None,
                        "distinction_note": f"Омограф зі словом «{lemma}» (наголос: {head}).",
                        "soviet_colonization_context": col,
                    }
                    if defn:
                        source_cite = f"СУМ-20 ({s['wordid']})" if s.get("wordid") else "СУМ-20"
                        item["meaning"] = {
                            "definitions": [defn.strip()],
                            "source": source_cite,
                        }
                    items.append(item)
                return items
    except Exception as ex:
        print(f"Warning: error looking up decolonized heteronyms for {lemma}: {ex}", file=sys.stderr)

    return None


def _resolve_atlas_db(custom_path: str | Path | None = None) -> Path:
    if custom_path is not None:
        return Path(custom_path)
    env_path = os.environ.get("ATLAS_DB_PATH")
    if env_path and Path(env_path).is_file():
        return Path(env_path)
    local = ROOT / "data" / "atlas.db"
    if local.is_file():
        return local
    primary = _resolve_primary_checkout()
    if primary:
        prim_db = primary / "data" / "atlas.db"
        if prim_db.is_file():
            return prim_db
    return local


def _resolve_manifest_path(custom_path: str | Path | None = None) -> Path | None:
    if custom_path is not None:
        p = Path(custom_path)
        return p if p.is_file() else None
    local = ROOT / "site" / "src" / "data" / "lexicon-manifest.json"
    if local.is_file():
        return local
    primary = _resolve_primary_checkout()
    if primary:
        prim_m = primary / "site" / "src" / "data" / "lexicon-manifest.json"
        if prim_m.is_file():
            return prim_m
    return None


def _stress(variant: dict[str, Any], lemma: str, stored: Any) -> dict[str, Any]:
    """Stress of the first variant. The stored IPA stays only when it belongs to the same stressed form."""
    form = variant.get("headword", lemma)
    same = isinstance(stored, dict) and stored.get("form") == form
    return {
        "form": form,
        "source": variant.get("stress", {}).get("source", "ukrainian-word-stress"),
        "ipa": (variant.get("pronunciation") or {}).get("ipa") or (stored.get("ipa") if same else None),
    }


def apply_heteronyms(
    db_path: Path | None = None,
    manifest_path: Path | None = None,
    lemmas: list[str] | None = None,
) -> dict[str, int]:
    """Apply heteronym disambiguation and distinction notes to atlas.db and manifest."""
    target_lemmas = lemmas or list(CURATED_HETERONYMS.keys())
    db_file = _resolve_atlas_db(db_path)
    updated_counts = {"db_payloads": 0, "db_articles": 0, "manifest_entries": 0}

    if db_file.is_file():
        conn = sqlite3.connect(db_file)
        cur = conn.cursor()
        for lemma in target_lemmas:
            heteronyms = build_heteronyms_for_lemma(lemma)
            if not heteronyms:
                continue
            row = cur.execute(
                "SELECT payload_json FROM article_payloads WHERE slug = ?",
                (lemma,),
            ).fetchone()
            if row:
                payload = json.loads(row[0])
                payload["heteronyms"] = heteronyms
                primary_het = heteronyms[0]
                payload["display_head"] = primary_het.get("headword", lemma)
                if primary_het.get("gloss"):
                    payload["gloss"] = primary_het["gloss"]
                if primary_het.get("pronunciation"):
                    payload["pronunciation"] = primary_het["pronunciation"]
                if primary_het.get("heritage_status"):
                    payload["heritage_status"] = primary_het["heritage_status"]
                if primary_het.get("distinction_note"):
                    payload["distinction_note"] = primary_het["distinction_note"]
                if primary_het.get("soviet_colonization_context"):
                    payload["soviet_colonization_context"] = primary_het["soviet_colonization_context"]

                if "enrichment" in payload and isinstance(payload["enrichment"], dict):
                    payload["enrichment"]["stress"] = _stress(primary_het, lemma, payload["enrichment"].get("stress"))
                if "sections" in primary_het:
                    if "sections" not in payload or not isinstance(payload["sections"], dict):
                        payload["sections"] = {}
                    payload["sections"].update({k: v for k, v in primary_het["sections"].items() if v})

                heritage_cls = (payload.get("heritage_status") or {}).get("classification") or "standard"
                cur.execute(
                    "UPDATE articles SET display_head = ?, gloss = ?, heritage_classification = ? WHERE slug = ?",
                    (primary_het.get("headword", lemma), payload.get("gloss"), heritage_cls, lemma),
                )
                updated_counts["db_articles"] += 1

                cur.execute(
                    "UPDATE article_payloads SET payload_json = ? WHERE slug = ?",
                    (json.dumps(payload, ensure_ascii=False), lemma),
                )
                updated_counts["db_payloads"] += 1
        conn.commit()
        conn.close()

    m_file = _resolve_manifest_path(manifest_path)
    if m_file and m_file.is_file():
        try:
            with open(m_file, encoding="utf-8") as f:
                manifest_data = json.load(f)
            entries = manifest_data.get("entries", [])
            manifest_dirty = False
            for e in entries:
                lemma = e.get("lemma")
                if lemma in target_lemmas:
                    heteronyms = build_heteronyms_for_lemma(lemma)
                    if heteronyms:
                        e["heteronyms"] = heteronyms
                        primary_het = heteronyms[0]
                        e["display_head"] = primary_het.get("headword", lemma)
                        if primary_het.get("gloss"):
                            e["gloss"] = primary_het["gloss"]
                        if primary_het.get("pronunciation"):
                            e["pronunciation"] = primary_het["pronunciation"]
                        if primary_het.get("heritage_status"):
                            e["heritage_status"] = primary_het["heritage_status"]
                        if primary_het.get("distinction_note"):
                            e["distinction_note"] = primary_het["distinction_note"]
                        if primary_het.get("soviet_colonization_context"):
                            e["soviet_colonization_context"] = primary_het["soviet_colonization_context"]

                        if "enrichment" in e and isinstance(e["enrichment"], dict):
                            e["enrichment"]["stress"] = _stress(primary_het, lemma, e["enrichment"].get("stress"))
                        if "sections" in primary_het:
                            if "sections" not in e or not isinstance(e["sections"], dict):
                                e["sections"] = {}
                            e["sections"].update({k: v for k, v in primary_het["sections"].items() if v})
                        manifest_dirty = True
                        updated_counts["manifest_entries"] += 1
            if manifest_dirty:
                # Replace the directory entry. An in-place open() would mutate
                # the read-only shared manifest cache inode.
                write_manifest(m_file, manifest_data)
        except Exception as ex:
            print(f"Warning: could not update manifest at {m_file}: {ex}", file=sys.stderr)

    return updated_counts


def scan_modern_candidates() -> dict[str, Any]:
    """Account for live official rows under the existing prefix lookup contract.

    Multiple matching groups remain unresolved. No row, curated gloss, mirror,
    or historical parser can adjudicate a modern lexical distinction here.
    """
    with closing(open_sum20(repository_root=ROOT)) as conn:
        conn.execute("BEGIN")
        columns = [str(row[1]) for row in conn.execute("PRAGMA table_info(sum20_articles)")]
        required = {"wordid", "normalized_lookup_key", "stressed_headword", "official_url", "parser_version"}
        if not required.issubset(columns):
            raise Sum20StoreError("sum20_articles_schema_unavailable")
        rows = [dict(row) for row in conn.execute(
            "SELECT wordid, normalized_lookup_key, stressed_headword, official_url, parser_version "
            f"FROM sum20_articles WHERE {live_article_predicate(columns)} ORDER BY wordid"
        )]
        curated = {normalize_sum20_lookup(key) for key in CURATED_HETERONYMS}
        keys = sorted(curated | {row["normalized_lookup_key"] for row in rows if row["normalized_lookup_key"]})
        members = {}
        owners: dict[int, list[str]] = {row["wordid"]: [] for row in rows}
        where = sum20_live_article_where(columns, prefix=True)
        for key in keys:
            wordids = [row[0] for row in conn.execute(
                f"SELECT wordid FROM sum20_articles WHERE {where} ORDER BY wordid", (key, f"{key} %")
            )]
            members[key] = wordids
            for wordid in wordids:
                owners[wordid].append(key)

    by_id = {row["wordid"]: row for row in rows}
    unresolved_rows = {wordid for wordid, groups in owners.items() if len(groups) != 1}
    groups = {}
    candidates = set()
    unresolved_groups = set()
    for key, wordids in members.items():
        stresses = sorted({
            _clean_stressed_headword(by_id[wordid]["stressed_headword"])
            for wordid in wordids if by_id[wordid]["stressed_headword"]
        } - {""})
        if unresolved_rows.intersection(wordids):
            state = "UNKNOWN_LOOKUP_OVERLAP"
            unresolved_groups.add(key)
        elif len(stresses) >= 2:
            state = "candidate_evidence"
            candidates.add(key)
        else:
            state = "no_distinct_stress_evidence" if wordids else "no_live_rows"
        groups[key] = {"state": state, "wordids": wordids, "distinct_clean_stressed_headwords": stresses}

    def exact_set(values: set[str]) -> dict[str, Any]:
        return {"count": len(values), "keys": sorted(values)}

    return {
        "read_status": "COMPLETE",
        "coverage_status": "UNKNOWN" if unresolved_rows else "candidate_evidence_only",
        "source": {
            "table": "sum20_articles", "role": "official", "custody": "open_sum20/read-only",
            "live_predicate": live_article_predicate(columns),
            "rows_sha256": hashlib.sha256(json.dumps(rows, ensure_ascii=False, sort_keys=True).encode()).hexdigest(),
        },
        "interpretation": (
            "Distinct stressed headwords are candidate evidence, not independent semantic adjudication. "
            "No live rows or no distinct stress evidence does not establish word invalidity. "
            "Curated membership is not modern verification; parent coverage remains unresolved."
        ),
        "parent_denominator": {"groups": len(CURATED_HETERONYMS),
                               "variants": sum(len(items) for items in CURATED_HETERONYMS.values())},
        "live_rows": len(rows),
        "live_lookup_keys": exact_set({row["normalized_lookup_key"] for row in rows if row["normalized_lookup_key"]}),
        "candidate_groups": exact_set(candidates),
        "candidate_groups_in_curated": exact_set(candidates & curated),
        "candidate_groups_outside_curated": exact_set(candidates - curated),
        "curated_groups_without_candidate_evidence": exact_set(curated - candidates),
        "unresolved_lookup_groups": exact_set(unresolved_groups),
        "unresolved_row_wordids": sorted(unresolved_rows),
        "rows": [{**row, "lookup_groups": owners[row["wordid"]]} for row in rows],
        "groups": groups,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Inspect curated Atlas heteronyms or enumerate live official SUM-20 candidates.\n"
            "Use --scan for read-only evidence inventory, not semantic verification or parent closeout."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Examples:
  .venv/bin/python scripts/lexicon/enrich_heteronyms.py --scan
  .venv/bin/python scripts/lexicon/enrich_heteronyms.py --lemma город
  .venv/bin/python scripts/lexicon/enrich_heteronyms.py --apply

Outputs:
  --scan prints JSON candidate sets, raw row locators, input digest and unresolved
  coverage. It reads only live official sum20_articles through open_sum20, never
  mirrors or historical dictionaries. Unavailable stores/schema print typed UNKNOWN, not empty coverage.
  --lemma prints existing curated/modern lookup results. --apply writes Atlas DB
  and manifest updates using the existing maintenance behavior. Priority: apply,
  lemma, scan. No mode prints help. Scanning never writes data.
Exit codes:
  0: completed validated scan read (unresolved evidence is labelled), lemma/apply
     completed, or help displayed.
  1: scan store/schema unavailable (UNKNOWN); maintenance errors also fail.
  2: invalid command-line arguments.
Related:
  scripts/lexicon/sum20_lookup.py; scripts/lexicon/sum20_store.py; #8964.
""",
    )
    parser.add_argument("--lemma", help="Inspect one lemma, e.g. город; default: none")
    parser.add_argument("--scan", action="store_true", help="Read live official SUM-20 candidate evidence; default: off")
    parser.add_argument("--apply", action="store_true", help="Update Atlas DB and manifest from curated entries; default: off")
    parser.add_argument("--db", help="Atlas DB path for --apply, e.g. atlas.db; default: resolved Atlas DB")
    parser.add_argument("--manifest", help="Manifest path for --apply, e.g. lexicon-manifest.json; default: resolved manifest")
    args = parser.parse_args()

    if args.apply:
        counts = apply_heteronyms(db_path=args.db, manifest_path=args.manifest)
        print(f"Applied heteronym updates: {counts}")
        return 0

    if args.lemma:
        res = build_heteronyms_for_lemma(args.lemma)
        if res:
            print(json.dumps(res, indent=2, ensure_ascii=False))
        else:
            print(f"No heteronyms found for {args.lemma}")
        return 0

    if args.scan:
        try:
            report = scan_modern_candidates()
        except (Sum20StoreError, sqlite3.Error) as error:
            reason = error.reason if isinstance(error, Sum20StoreError) else "sum20_articles_read_unavailable"
            print(json.dumps({"read_status": "UNKNOWN", "coverage_status": "UNKNOWN", "reason": reason,
                              "owner": "official SUM-20 store custodian"}))
            return 1
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
