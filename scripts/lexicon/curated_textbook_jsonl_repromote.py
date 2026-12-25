#!/usr/bin/env python3
"""Mine school-textbook JSONL (or textbooks table) and curated auto-approve to Atlas.

Reads all grade-*/**.jsonl under GDrive textbook_chunks (or --chunks-root),
or falls back to sources.db textbooks excluding private lexicon sources.

Policy: source_family=textbook → auto-approve with POS+gloss (VESUM POS,
СУМ-20/ВТС gloss). СУМ-11 (Soviet-era) is banned, including as gloss fill
(#7453, operator 2026-08-30) — see
``docs/runbooks/word-atlas-entry-model.md`` § Definitional sources.

Usage::

    .venv/bin/python -m scripts.lexicon.curated_textbook_jsonl_repromote \\
      --write-inventory --write-decisions --apply --write --report
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from lu_machinery.lib.readonly_sqlite import open_readonly as _open_readonly
from lu_machinery.storage.topology import StoreRefusal, resolve_store

from scripts.audit import apply_source_inventory_promotion as apply
from scripts.audit import plan_source_inventory_promotion as planner
from scripts.audit.source_inventory_intake import read_source_inventory, source_inventory_candidates
from scripts.audit.source_inventory_review_decisions import source_inventory_key
from scripts.lexicon.build_data_manifest import _lemma_key
from scripts.lexicon.content_lexicon_reconciler import extract_ukrainian_tokens
from scripts.lexicon.enrich_manifest import _sum20_definition_card, _vts_definition_card
from scripts.lexicon.grow_lexicon_from_content import build_payload, build_skeleton_entry, write_candidates
from scripts.lexicon.lemma_normalization import strip_acute_stress
from scripts.verification.vesum import verify_word

SOURCE_ID = "textbook-jsonl-curated-2026-07-19-bulk"
INV_REL = f"data/lexicon/source-inventory/oneshot/{SOURCE_ID}.yaml"
DEFAULT_INVENTORY = PROJECT_ROOT / f"registry/lexicon/source-inventory/oneshot/{SOURCE_ID}.yaml"
DEFAULT_DECISIONS = (
    PROJECT_ROOT / "registry/lexicon/source-inventory-review-decisions/"
    "2026-07-19-textbook-jsonl-curated-bulk-approve.yaml"
)
CANDIDATES_FILENAME = "atlas-textbook-jsonl-curated-candidates.json"
PLAN_FILENAME = "atlas-textbook-jsonl-curated-plan.json"
DEFAULT_MANIFEST = PROJECT_ROOT / "site/src/data/lexicon-manifest.json"
DEFAULT_FINGERPRINT = PROJECT_ROOT / "site/src/data/lexicon-manifest.fingerprint.json"

_POS_MAP = {
    "adj": "adjective",
    "adjective": "adjective",
    "adv": "adverb",
    "adverb": "adverb",
    "verb": "verb",
    "noun": "noun",
    "prep": "preposition",
    "preposition": "preposition",
    "conj": "conjunction",
    "numr": "numeral",
    "numeral": "numeral",
    "pron": "pronoun",
    "pronoun": "pronoun",
    "part": "particle",
    "intj": "interjection",
    "abbr": "abbreviation",
}

# Private / non-school sources already handled by Ohoiko/ULP pipeline.
_SKIP_SOURCE_PREFIXES = (
    "ulp-",
    "anna-ohoiko-",
    "antonenko-",
    "pohribnyi-",
)


def _scratch_output(filename: str) -> Path:
    """Resolve at call time; the caller's TMPDIR/task wrapper owns cleanup.

    Keep artifacts available for downstream readers after this module returns.
    Standalone callers can use ``lu_machinery.tools.task_scratch run`` to supply
    the same managed TMPDIR lifecycle used by dispatch.
    """
    return Path(os.environ.get("TMPDIR") or tempfile.gettempdir()) / filename


def resolve_chunks_root() -> Path | None:
    env = os.environ.get("LU_GDRIVE_DATA")
    roots: list[Path] = []
    if env:
        roots.append(Path(env) / "textbook_chunks")
    roots.extend(
        Path.home().glob("Library/CloudStorage/GoogleDrive-*/My Drive/Projects/learn-ukrainian-data/textbook_chunks")
    )
    roots.append(PROJECT_ROOT / "data" / "textbook_chunks")
    for root in roots:
        if root.is_dir() and any(root.glob("grade-*/*.jsonl")):
            return root
    return None


def _norm_lemma(text: str) -> str:
    cleaned = strip_acute_stress(text).replace("ʼ", "'").replace("’", "'").replace("`", "'")
    cleaned = " ".join(cleaned.split())
    if cleaned.isupper() and len(cleaned) <= 10:
        return cleaned
    return cleaned.casefold()


def _vesum_pos(lemma: str) -> str | None:
    hits = verify_word(lemma) or []
    if not hits:
        return None
    raw = str(hits[0].get("pos") or "").strip().lower()
    return _POS_MAP.get(raw, raw or None)


def _sum20_vts_gloss(lemma: str) -> str | None:
    """СУМ-20/ВТС gloss fill for inventory rows.

    СУМ-11 (Soviet-era) is banned on Atlas, including as inventory gloss fill
    (#7453, operator 2026-08-30). Tries СУМ-20 first, then falls back to ВТС —
    never to СУМ-11 — matching the public ``_definition_cards`` source order
    in ``enrich_manifest.py``.
    """
    for card_fn in (_sum20_definition_card, _vts_definition_card):
        card = card_fn(lemma)
        definitions = card.get("definitions") if card else None
        if not definitions:
            continue
        text = " ".join(str(definitions[0]).split())
        if not text:
            continue
        if len(text) > 180:
            text = text[:177] + "..."
        return text
    return None


def iter_jsonl_texts(chunks_root: Path) -> Iterable[tuple[str, str, str]]:
    """Yield (source_file, chunk_id, text) from grade JSONL files."""
    for path in sorted(chunks_root.glob("grade-*/*.jsonl")):
        source_file = path.stem
        if source_file.startswith(_SKIP_SOURCE_PREFIXES):
            continue
        with path.open(encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                try:
                    obj = json.loads(line)
                except json.JSONDecodeError:
                    continue
                text = obj.get("text") or ""
                if not text.strip():
                    continue
                chunk_id = str(obj.get("chunk_id") or f"{source_file}_row")
                yield source_file, chunk_id, text


def iter_db_texts(db_path: Path) -> Iterable[tuple[str, str, str]]:
    conn = _open_readonly(db_path)
    try:
        rows = conn.execute("SELECT source_file, chunk_id, text FROM textbooks WHERE text IS NOT NULL").fetchall()
    finally:
        conn.close()
    for source_file, chunk_id, text in rows:
        if not source_file or not text:
            continue
        if str(source_file).startswith(_SKIP_SOURCE_PREFIXES):
            continue
        # skip pure lexicon private remnants
        yield str(source_file), str(chunk_id or source_file), str(text)


def mine_headwords(
    texts: Iterable[tuple[str, str, str]],
    *,
    min_freq: int,
    max_lemmas: int | None = None,
) -> list[dict[str, Any]]:
    from scripts.verification.vesum import verify_words

    counts: Counter[str] = Counter()
    locators: dict[str, str] = {}
    for source_file, chunk_id, text in texts:
        for tok in extract_ukrainian_tokens(text):
            lemma = _norm_lemma(tok)
            if len(lemma) < 2 or " " in lemma:
                continue
            counts[lemma] += 1
            locators.setdefault(lemma, f"{source_file}::{chunk_id}")

    frequent = [(lemma, freq) for lemma, freq in counts.most_common() if freq >= min_freq]
    print({"unique_tokens": len(counts), "freq_ge_min": len(frequent)}, flush=True)

    # Batch VESUM POS first (cheap, local) to bound the set of lemmas that need a
    # СУМ-20/ВТС gloss lookup (per-lemma, network-backed — #7453 removed the
    # СУМ-11 bulk-SQL gloss fill, so this filter now runs before the gloss fetch
    # rather than after it).
    batch_size = 500
    candidates = [lemma for lemma, _freq in frequent]
    pos_by_lemma: dict[str, str] = {}
    for i in range(0, len(candidates), batch_size):
        chunk = candidates[i : i + batch_size]
        verified = verify_words(chunk) or {}
        for lemma in chunk:
            hits = verified.get(lemma) or []
            if not hits:
                continue
            raw = str(hits[0].get("pos") or "").strip().lower()
            pos = _POS_MAP.get(raw, raw or None)
            if pos:
                pos_by_lemma[lemma] = pos
        print(f"  vesum scanned {min(i + batch_size, len(candidates))}/{len(candidates)}", flush=True)

    print({"vesum_attested": len(pos_by_lemma)}, flush=True)

    rows: list[dict[str, Any]] = []
    for lemma, freq in frequent:
        if lemma not in pos_by_lemma:
            continue
        gloss = _sum20_vts_gloss(lemma)
        if not gloss:
            continue
        rows.append(
            {
                "lemma": lemma,
                "pos": pos_by_lemma[lemma],
                "gloss": gloss,
                "locator": locators[lemma],
                "source_id": SOURCE_ID,
                "source_family": "textbook",
                "extraction_mode": "textbook_jsonl_token",
                "count": freq,
            }
        )
        if max_lemmas is not None and len(rows) >= max_lemmas:
            break
    return rows


def write_inventory(rows: Sequence[Mapping[str, Any]], path: Path) -> Path:
    headwords = [
        {
            "lemma": r["lemma"],
            "pos": r["pos"],
            "gloss": r["gloss"],
            "locator": r["locator"],
            "context": (
                "Curated school-textbook inventory (JSONL/token mine); auto-approve policy — no AI linguistic review."
            ),
        }
        for r in rows
    ]
    doc = {
        "version": 1,
        "kind": "atlas_source_inventory",
        "sources": [
            {
                "id": SOURCE_ID,
                "source_family": "textbook",
                "extraction_mode": "curated_bulk",
                "title": "School textbook JSONL curated bulk 2026-07-19",
                "locator": "GDrive textbook_chunks grade JSONL / sources.db textbooks",
                "notes": (
                    "Derived headword metadata only; raw textbook prose is not committed. "
                    "Curated-source auto-approve; Daily Word / Practice / cloze frozen without "
                    "surface_admission."
                ),
                "headwords": headwords,
            }
        ],
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False, width=100), encoding="utf-8")
    return path


def write_decisions(rows: Sequence[Mapping[str, Any]], path: Path) -> Path:
    decisions = []
    for row in rows:
        lemma = str(row["lemma"])
        locator = str(row["locator"])
        key = source_inventory_key(lemma=lemma, inventory_path=INV_REL, locator=locator)
        decisions.append(
            {
                "lemma": lemma,
                "decision": "approve_for_publish",
                "approved_pos": row["pos"],
                "approved_gloss": row["gloss"],
                "sense_note": "curated textbook auto-approve (JSONL mine); no AI review",
                "source_inventory": {
                    "key": key,
                    "path": INV_REL,
                    "locator": locator,
                    "source_id": SOURCE_ID,
                    "source_family": "textbook",
                },
                "evidence_refs": [
                    "curated source family textbook",
                    "VESUM POS + СУМ-20/ВТС gloss",
                ],
            }
        )
    doc = {
        "version": 1,
        "kind": "atlas_source_inventory_review_decisions",
        "batch_id": "source-inventory-textbook-jsonl-curated-bulk-2026-07-19",
        "batch_label": "textbook-jsonl-curated-bulk-approve-2026-07-19",
        "reviewer": "operator-curated-source-trust",
        "reviewed_at": "2026-07-19",
        "source_queue": {
            "workflow": "source_inventory_publish_review_queue.v1",
            "total_queue_rows": len(decisions),
            "approved_in_queue": len(decisions),
            "promotion_batch_size": len(decisions),
        },
        "production_outputs_updated": [],
        "decisions": decisions,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False, width=100), encoding="utf-8")
    return path


def build_candidates(inventory_path: Path, out: Path) -> Path:
    records = read_source_inventory(inventory_path, project_root=PROJECT_ROOT)
    cands = source_inventory_candidates(records)
    auto_merge = []
    for item in cands:
        entry = build_skeleton_entry(item.lemma)
        if item.pos:
            entry["pos"] = item.pos
        if item.gloss:
            entry["gloss"] = item.gloss
        entry["primary_source"] = "source_inventory_grow"
        prov = []
        for p in item.source_provenance:
            pp = dict(p)
            ip = str(pp.get("inventory_path") or "")
            if not ip.startswith("data/"):
                if "data/lexicon/source-inventory/" in ip:
                    pp["inventory_path"] = (
                        "data/lexicon/source-inventory/" + ip.split("data/lexicon/source-inventory/")[-1]
                    )
                else:
                    pp["inventory_path"] = INV_REL
            prov.append(pp)
        entry["source_provenance"] = prov
        entry["heritage_status"] = {
            "classification": "unknown",
            "attestations": [],
            "is_russianism": False,
            "russian_shadow": False,
            "vesum_attested": bool(verify_word(item.lemma) or []),
            "calque_warning": None,
            "warning_severity": "none",
        }
        auto_merge.append(entry)
    payload = build_payload(
        total_delta=len(cands),
        processed=len(cands),
        auto_merge=auto_merge,
        needs_review=[],
        limit=None,
    )
    payload["generated_from"] = "curated_textbook_jsonl_repromote.v1"
    write_candidates(payload, out)
    return out


def apply_plan(
    *,
    candidates: Path,
    decisions: Path,
    manifest: Path,
    fingerprint: Path,
    write: bool,
    plan_out: Path | None = None,
) -> dict[str, Any]:
    plan = planner.build_promotion_plan(
        candidates_path=candidates,
        decision_files=[decisions],
        manifest_path=manifest,
    )
    planner.write_plan(plan, plan_out if plan_out is not None else _scratch_output(PLAN_FILENAME))
    print("plan", plan["counts"], flush=True)
    if not write:
        return {"plan": plan["counts"], "wrote": False}

    manifest_payload = json.loads(manifest.read_text(encoding="utf-8"))
    before = len(manifest_payload["entries"])
    result = apply.apply_promotion_plan(manifest_payload, plan)
    promoted = [row["lemma"] for row in result["promoted_entries"]]

    def delta_self_check(path: Path) -> int:
        data = json.loads(path.read_text(encoding="utf-8"))
        entries = {_lemma_key(str(e.get("lemma") or "")): e for e in data["entries"] if isinstance(e, dict)}
        failures: list[str] = []
        for lemma in promoted:
            entry = entries.get(_lemma_key(lemma))
            if entry is None:
                failures.append(f"{lemma}: missing")
                continue
            try:
                apply._validate_privacy_safe_provenance(entry)
            except Exception as exc:
                failures.append(str(exc))
            if not (entry.get("gloss") or "").strip():
                failures.append(f"{lemma}: empty gloss")
            if not (entry.get("pos") or "").strip():
                failures.append(f"{lemma}: empty pos")
        if failures:
            print("DELTA FAIL", failures[:20], flush=True)
            return 2
        print("DELTA OK", len(promoted), flush=True)
        return 0

    if result["counts"]["promoted"]:
        result = apply.write_manifest_if_changed(
            manifest_payload,
            result,
            manifest_path=manifest,
            fingerprint_path=fingerprint,
            self_check=delta_self_check,
        )
    after = len(json.loads(manifest.read_text(encoding="utf-8"))["entries"])
    summary = {
        "before": before,
        "after": after,
        "promoted": result["counts"]["promoted"],
        "skipped_existing": result["counts"]["skipped_existing"],
        "outputs": result.get("production_outputs_updated"),
    }
    print("apply", summary, flush=True)
    return summary


def main(argv: Sequence[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        description="Mine curated textbook headwords and prepare gated promotion artifacts.\n"
        "Use for curated-source repromotion; manifest publication requires --apply --write.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  .venv/bin/python -m scripts.lexicon.curated_textbook_jsonl_repromote --min-freq 5\n"
            "  .venv/bin/python -m scripts.lexicon.curated_textbook_jsonl_repromote --apply --report\n"
            "Outputs: inventory/decision YAML when requested; --apply writes candidates and plan JSON.\n"
            "Scratch defaults use caller TMPDIR (else the system temp directory); caller owns cleanup.\n"
            "Standalone runs can use lu_machinery.tools.task_scratch run for managed scratch.\n"
            "Only --apply --write updates manifest/fingerprint; no surface-admission changes.\n"
            "Exit codes: 0 success; nonzero on input, validation or write errors.\n"
            "Related: #9702; scripts.audit.plan_source_inventory_promotion."
        ),
    )
    p.add_argument("--chunks-root", type=Path, default=None, help="Grade JSONL root (default auto-discovery)")
    p.add_argument("--from-db", action="store_true", help="Mine sources.db textbooks instead of JSONL (default off)")
    # Keep the frozen store-path call AST; Action.help supplies CLI documentation.
    db_argument = p.add_argument("--db", type=Path, default=None)
    db_argument.help = "Textbook database (default: resolved sources store; example ./textbooks.db)"
    p.add_argument("--min-freq", type=int, default=3, help="Minimum token frequency (default 3; example 5)")
    p.add_argument("--max-lemmas", type=int, default=None, help="Maximum mined lemmas (default unlimited; example 100)")
    p.add_argument(
        "--inventory-out",
        type=Path,
        default=DEFAULT_INVENTORY,
        help=f"Inventory YAML destination (default {DEFAULT_INVENTORY.relative_to(PROJECT_ROOT)})",
    )
    p.add_argument(
        "--decisions-out",
        type=Path,
        default=DEFAULT_DECISIONS,
        help=f"Decision YAML destination (default {DEFAULT_DECISIONS.relative_to(PROJECT_ROOT)})",
    )
    p.add_argument(
        "--candidates-out",
        type=Path,
        default=None,
        help=f"Candidate JSON destination (default caller temp root/{CANDIDATES_FILENAME})",
    )
    p.add_argument(
        "--plan-out",
        type=Path,
        default=None,
        help=f"Plan JSON outside the repository (default caller temp root/{PLAN_FILENAME})",
    )
    p.add_argument(
        "--manifest",
        type=Path,
        default=DEFAULT_MANIFEST,
        help="Manifest JSON (default site/src/data/lexicon-manifest.json)",
    )
    p.add_argument(
        "--fingerprint",
        type=Path,
        default=DEFAULT_FINGERPRINT,
        help="Fingerprint JSON (default site/src/data/lexicon-manifest.fingerprint.json)",
    )
    p.add_argument("--write-inventory", action="store_true", help="Write inventory YAML (default off)")
    p.add_argument("--write-decisions", action="store_true", help="Write inventory and decision YAML (default off)")
    p.add_argument(
        "--apply", action="store_true", help="Write candidates and plan; publish only with --write (default off)"
    )
    p.add_argument("--write", action="store_true", help="Allow manifest/fingerprint writes with --apply (default off)")
    p.add_argument("--report", action="store_true", help="Print JSON summary with --apply (default off)")
    args = p.parse_args(argv)

    def _resolve_db() -> Path:
        if args.db is not None:
            db_path = Path(args.db)
        else:
            resolved = resolve_store("sources", PROJECT_ROOT)
            if isinstance(resolved, StoreRefusal):
                p.error(f"sources database unavailable ({resolved.reason})")
            db_path = resolved.path
        if not db_path.is_file():
            p.error(f"sources database not found: {db_path}")
        return db_path

    if args.from_db:
        db_path = _resolve_db()
        texts = list(iter_db_texts(db_path))
        source_note = f"db:{db_path}"
    else:
        root = args.chunks_root or resolve_chunks_root()
        if root is None:
            print("JSONL root not found; falling back to sources.db", flush=True)
            db_path = _resolve_db()
            texts = list(iter_db_texts(db_path))
            source_note = f"db-fallback:{db_path}"
        else:
            print(f"mining JSONL under {root}", flush=True)
            texts = list(iter_jsonl_texts(root))
            source_note = f"jsonl:{root}"

    print({"text_units": len(texts), "source": source_note, "min_freq": args.min_freq}, flush=True)
    rows = mine_headwords(
        texts,
        min_freq=args.min_freq,
        max_lemmas=args.max_lemmas,
    )
    print({"mined_rows": len(rows)}, flush=True)

    if args.write_inventory or args.write_decisions or args.apply:
        write_inventory(rows, args.inventory_out)
        print("wrote inventory", args.inventory_out, flush=True)
    if args.write_decisions or args.apply:
        write_decisions(rows, args.decisions_out)
        print("wrote decisions", args.decisions_out, "n=", len(rows), flush=True)
    if args.apply:
        candidates_out = (
            args.candidates_out if args.candidates_out is not None else _scratch_output(CANDIDATES_FILENAME)
        )
        build_candidates(args.inventory_out, candidates_out)
        print("wrote candidates", candidates_out, flush=True)
        summary = apply_plan(
            candidates=candidates_out,
            decisions=args.decisions_out,
            manifest=args.manifest,
            fingerprint=args.fingerprint,
            write=args.write,
            plan_out=args.plan_out,
        )
        if args.report:
            print(json.dumps(summary, ensure_ascii=False, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
