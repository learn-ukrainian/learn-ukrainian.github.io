#!/usr/bin/env python3
"""
Extract new synonym pairs from manifest and compute their attestation status.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections.abc import Iterator
from functools import cache
from pathlib import Path
from typing import Any

import yaml

# Add script paths to sys.path so we can import from scripts
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from lu_machinery.lib.readonly_sqlite import open_readonly as _open_readonly
from lu_machinery.storage.topology import StoreRefusal, resolve_store

from scripts.audit.generate_practice_deck import (
    CEFR_RANK,
    RealVesumVerifier,
    _build_lexeme,
    _plain,
    _section_items,
    _valid_synonym_distractors,
    is_practice_eligible,
    read_manifest,
)
from scripts.batch.batch_utils import atomic_write
from scripts.lexicon.enrich_manifest import _load_current_slovnyk_cache_file, _slovnyk_cache_path
from scripts.lexicon.source_attribution import VTS_ACADEMIC_LABEL
from scripts.lexicon.source_heteronyms import Sources
from scripts.practice.ulif_synonym_groups import group_from_payload, plain

# Outside the opening cluster, a trailing qualification can belong to
# several members or just one. Only the individually read groups below
# authorize applying it to this member. A changed group needs a fresh read.
_REVIEWED_CLUSTERS = {
    ("5183af4948d28c60", "зіпсований", "несправний"): "який поламався",
    ("a0bc04ef738339d4", "пауза", "перерва"): "перев. у мові, звучанні",
    ("e60460d3bdb98356", "пауза", "перерва"): "між уроками",
    ("fab7807181abe6ee", "вовна", "шерсть"): "перев. у овець, кіз",
}


def article_groups(
    head: str, term: str, heads: list[dict[str, Any]], targets: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """One explicit, scoped dominant-member relation in both checked ULIF readings."""
    def rows(readings: list[dict[str, Any]], word: str) -> Iterator[tuple[int, dict[str, Any]]]:
        for entry in readings:
            if (entry["status"] == "ok" and entry["verified"] and entry["homonym_checked"]
                    and plain(entry["canonical_headword"]) == word):
                for row in entry["sections"].get("synonyms", []):
                    yield entry["entry_id"], row

    indexed = list(rows(heads, head))
    other = list(rows(targets, term))
    proofs = []
    for entry_id, row in indexed:
        matches = [uid for uid, peer in other if peer["text"] == row["text"]]
        group = group_from_payload(row, for_display=True)
        if (len(matches) != 1 or not group or not group.members
                or sum(peer["text"] == row["text"] for _, peer in indexed) != 1):
            continue
        lead = group.dominant
        if not lead.note or lead.lemma not in (head, term) or lead.perfective:
            continue
        partner = term if lead.lemma == head else head
        scope = _REVIEWED_CLUSTERS.get((group.group_id, head, term))
        members = [m for m in group.members if m.lemma == partner and not m.perfective
                   and (not m.cluster or scope)]
        if len(members) != 1 or (members[0].note and not scope):
            continue
        if scope and not any(m.cluster == members[0].cluster and m.note == scope for m in group.members):
            continue
        # Labels belong to the word they follow, even for the reverse direction.
        labels = [f"{m.lemma} — {', '.join(m.labels)}" for m in (lead, members[0]) if m.labels]
        proofs.append({
            "sense": " · ".join(filter(None, [lead.note, scope, *labels])), "ref": f"ulif:section:{row['section_id']}",
            "entries": [entry_id, matches[0]], "group": group.group_id,
        })
    return proofs


def definition_senses(head: str, term: str, reply: str) -> list[dict[str, Any]]:
    """Only explicit synonym lists within definitions, never citations or shared glosses."""
    if reply.startswith("**Official СУМ-20 "):
        # The official response separates examples (—) from numbered definitions.
        if reply.count("**URL**:") != 1:
            return []
        name = re.search(r"^\*\*([^*]+)\*\* \(", reply, re.M)
        url = re.search(r"^\*\*URL\*\*: https://sum20ua.com/\?wordid=(\d+)$", reply, re.M)
        if not name or plain(name[1]) != head or not url:
            return []
        return [
            {"ref": f"sum20:{url[1]}:{number}", "sense": sense}
            for number, sense, synonyms in re.findall(r"^(\d+)\. ([^;\n]+); ([^;\n]+)", reply, re.M)
            if re.fullmatch(r"[а-яіїєґ'-]+(?:, [а-яіїєґ'-]+)*", plain(synonyms.rstrip(". ")))
            and term in plain(synonyms.rstrip(". ")).split(", ")
        ]

    # The mirror and ВТС flatten examples into the body. Accept only the
    # opening definition after an exact noun heading, before any sentence
    # boundary. Keep domain/register markers with the displayed sense.
    if reply.startswith("**СУМ-20 mirror "):
        source = "sum20-mirror"
        text = reply.partition(" · sum20-mirror-rule-v1\n")[2]
    elif f"**Dictionary**: {VTS_ACADEMIC_LABEL}\n" in reply and f"**Headword**: {head}\n" in reply:
        source = "vts"
        text = reply.partition("**Snippet**: ")[2]
    else:
        return []
    match = re.match(
        r"(\S+) ([^, ]+),? -?[а-яіїєґ́']+, [чжс]\.(?:, )? *"
        r"((?:[а-яіїєґ]+\.,? )*)(?:1[.》] )?([А-ЯІЇЄҐ][^.;!?\n]+); (?:те саме, що )?([^.;\n]+)[.;]",
        text,
    )
    if not match or plain(match[1]) != head or plain(match[2]) != head or plain(match[5]) != term:
        return []
    return [{"ref": f"{source}:{head}:1", "sense": match[3] + match[4]}]


def _pos(value: str | None) -> str:
    name = (value or "").split(":")[0]
    return {"adjective": "adj", "adverb": "adv", "infinitive": "verb"}.get(name, name)


def _article_senses(entries: list[dict[str, Any]], client: Sources) -> dict[str, list[dict[str, Any]]]:
    from scripts.lexicon.article_evidence import check_synonym_cohort

    cohort = {
        e["url_slug"]: e for e in entries
        if "ukrajinet" in ((e.get("sections") or {}).get("synonyms") or {}).get("source", "").casefold()
    }
    check_synonym_cohort(cohort)
    by_head: dict[str, set[str]] = {}
    for entry in entries:
        by_head.setdefault(plain(entry["lemma"]), set()).add(_pos(entry.get("pos")))
    pairs = [(slug, plain(e["lemma"]), plain(t)) for slug, e in cohort.items()
             for t in e["sections"]["synonyms"]["items"]]
    words = sorted({word for _, a, b in pairs for word in (a, b)})
    # The text summary truncates readings. Use the complete structured VESUM result.
    client.call("verify_words", {"words": words[:1]})  # initialize the MCP session
    forms = client._rpc("tools/call", {"name": "verify_words", "arguments": {"words": words}})["structuredContent"]
    if forms["status"] != "ok" or forms["result"]["words"] != words:
        raise ValueError("Incomplete VESUM lookup")
    matches = forms["result"]["matches"]
    records = {}
    for start in range(0, len(words), 30):
        chunk = words[start:start + 30]
        result = json.loads(client.call("query_ulif_records", {"words": chunk, "detail": "full"}))
        if not isinstance(result, dict) or not isinstance(result.get("records"), list):
            raise ValueError("Invalid ULIF response")
        if not result["local_copy"]["complete"] or [r["word"] for r in result["records"]] != chunk:
            raise ValueError("Incomplete ULIF lookup")
        for record in result["records"]:
            if record["status"] not in ("ok", "not_found"):
                raise ValueError("Unavailable ULIF reading")
            if record["status"] == "ok" and (not record["verified"] or not record["entries"]):
                raise ValueError("Unverified ULIF response")
            records[record["word"]] = record["entries"]

    @cache
    def fallback(word: str) -> str:
        reply = client.call("query_sum20", {"word": word})
        if reply.startswith("No official "):
            result = client.call("search_slovnyk_me", {"query": word, "dictionaries": ["vts"], "limit": 1, "live": False})
            if not result.startswith(("Found ", "No ")):
                raise ValueError("Unavailable ВТС lookup")
            return result
        if not reply.startswith(("**Official СУМ-20 ", "**СУМ-20 mirror ")):
            raise ValueError("Unavailable СУМ-20 lookup")
        return reply

    labels = {"noun": ("іменник", "множинний"), "verb": ("дієслово",),
              "adj": ("прикметник", "дієприкметник"), "adv": ("прислівник",)}
    evidence: dict[str, list[dict[str, Any]]] = {slug: [] for slug in sorted(cohort)}
    for slug, head, term in pairs:
        pos = _pos(cohort[slug].get("pos"))
        if head == term or pos not in labels or by_head.get(term, {pos}) != {pos}:
            continue
        tags = [[m["tags"] for m in matches[word] if plain(m["lemma"]) == word and m["pos"] == pos]
                for word in (head, term)]
        if not all(tags):
            continue
        heads, targets = [
            [e for e in records[word] if e["status"] == "ok" and e["verified"] and e["homonym_checked"]
             and e["canonical_headword"].islower() and plain(e["canonical_headword"]) == word
             and (e["grammatical_label"] or "").startswith(labels[pos])]
            for word in (head, term)
        ]
        proofs = article_groups(head, term, heads, targets)
        if not proofs and len(heads) == len(targets) == 1:
            proofs = definition_senses(head, term, fallback(head))
            for proof in proofs:
                proof["entries"] = [heads[0]["entry_id"], targets[0]["entry_id"]]
        for proof in proofs:
            selected = [next(e for e in readings if e["entry_id"] == uid)
                        for readings, uid in zip((heads, targets), proof["entries"], strict=True)]
            # Aspect homographs can share the written infinitive but only one
            # ULIF paradigm supplied this group. Keep that VESUM reading.
            bound = []
            for entry, forms_for_word in zip(selected, tags, strict=True):
                label = entry["grammatical_label"]
                aspect = "imperf" if "недоконаного" in label else "perf" if "доконаного" in label else ""
                bound.append([tag for tag in forms_for_word if not aspect or aspect in tag.split(":")])
            if not all(bound):
                continue
            glosses = [reading["sense_gloss"] for reading in selected]
            if any(glosses):
                proof["sense_glosses"] = glosses
            evidence[slug].append({
                "head": head, "pos": cohort[slug]["pos"], "term": term, "vesum": bound, **proof,
            })
    return evidence


def word_in_text(word: str, text: str) -> bool:
    if not text:
        return False
    w_plain = _plain(word)
    t_clean = text.casefold().replace("\u0301", "").replace("́", "").replace("’", "'").replace("ʼ", "'")
    words = re.findall(r"[a-zа-яєіїґ'-]+", t_clean)
    return w_plain in words


def load_slovnyk_cache(lemma: str) -> dict[str, Any] | None:
    """Read a pre-existing slovnyk.me cache row, gated to the current schema (#6524)."""
    return _load_current_slovnyk_cache_file(_slovnyk_cache_path(lemma))


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Verify manifest synonym pairs. Use --article-senses for the frozen Atlas cohort only.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Examples:
  .venv/bin/python -m scripts.lexicon.verify_synonym_pairs --out candidates.jsonl
  .venv/bin/python -m scripts.lexicon.verify_synonym_pairs --article-senses --manifest published.json --out senses.json
Outputs: candidate JSONL or directed Atlas sense evidence JSON. No publication.
Exit codes: 0 success, nonzero on input, source or argument errors.
Related: scripts/lexicon/article_evidence.py, registry/lexicon/article-synonym-senses.json""",
    )
    parser.add_argument("--article-senses", action="store_true",
                        help="Query Sources for the pinned published articles (default: practice candidates)")
    parser.add_argument(
        "--manifest", type=Path, default=Path("site/src/data/lexicon-manifest.json"), help="Manifest JSON (default: site/src/data/lexicon-manifest.json)"
    )
    parser.add_argument(
        "--verdicts",
        type=Path,
        default=Path("registry/lexicon/synonym_pair_verdicts.yaml"),
        help="Practice verdicts (default: registry/lexicon/synonym_pair_verdicts.yaml)",
    )
    parser.add_argument("--out", type=Path, required=True, help="Destination file, e.g. candidates.jsonl or senses.json")
    args = parser.parse_args()

    if args.article_senses:
        manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
        if not isinstance(manifest, dict) or not isinstance(manifest.get("entries"), list):
            raise ValueError("Invalid Atlas manifest")
        entries = manifest["entries"]
        evidence = _article_senses(entries, Sources())
        rows = [f"  {json.dumps(slug, ensure_ascii=False)}: {json.dumps(proofs, ensure_ascii=False)}"
                for slug, proofs in evidence.items()]
        atomic_write(args.out, "{\n" + ",\n".join(rows) + "\n}\n")
        return 0

    # Load adjudicated keys from verdicts YAML if it exists
    adjudicated_keys = set()
    if args.verdicts.exists():
        try:
            with open(args.verdicts, encoding="utf-8") as f:
                verdicts_data = yaml.safe_load(f) or {}
            for item in verdicts_data.get("approved", []):
                a_p = _plain(item["a"])
                b_p = _plain(item["b"])
                if a_p > b_p:
                    a_p, b_p = b_p, a_p
                adjudicated_keys.add((a_p, b_p, item["polarity"]))
            for item in verdicts_data.get("rejected", []):
                a_p = _plain(item["a"])
                b_p = _plain(item["b"])
                if a_p > b_p:
                    a_p, b_p = b_p, a_p
                adjudicated_keys.add((a_p, b_p, item["polarity"]))
            print(f"Loaded {len(adjudicated_keys)} adjudicated keys from {args.verdicts}")
        except Exception as e:
            print(f"Warning: failed to load verdicts file {args.verdicts}: {e}", file=sys.stderr)
    else:
        print(f"Verdicts file {args.verdicts} not found, treating all pairs as new.")

    # 1. Read manifest and build lexemes (reusing deck builder semantics)
    if not args.manifest.exists():
        print(f"Error: manifest file {args.manifest} does not exist", file=sys.stderr)
        return 1

    print("Loading manifest and verifying words with VESUM...")
    entries = read_manifest(args.manifest)
    verifier = RealVesumVerifier()
    eligible = [entry for entry in entries if is_practice_eligible(entry)]

    lexemes_by_entry = []
    for entry in eligible:
        lexeme = _build_lexeme(entry, verifier)
        if lexeme:
            lexemes_by_entry.append((entry, lexeme))

    all_lexemes = [lexeme for _, lexeme in lexemes_by_entry]
    by_plain_lemma = {}
    for lexeme in all_lexemes:
        by_plain_lemma.setdefault(_plain(lexeme["lemma"]), lexeme)

    # 2. Extract candidate pairs
    candidate_pairs = []
    seen_pair_keys = set()
    for entry, lexeme in lexemes_by_entry:
        for polarity, section_name in (("synonym", "synonyms"), ("antonym", "antonyms")):
            for target_label in _section_items(entry, section_name):
                target = by_plain_lemma.get(_plain(target_label))
                if not target:
                    continue
                if CEFR_RANK[lexeme["cefr"]] < CEFR_RANK["B1"]:
                    continue
                if CEFR_RANK[target["cefr"]] > CEFR_RANK[lexeme["cefr"]]:
                    continue
                distractors = _valid_synonym_distractors(target, lexeme, all_lexemes)
                if len(distractors) < 3:
                    continue

                a_orig = lexeme["lemma"]
                b_orig = target["lemma"]
                a_plain = _plain(a_orig)
                b_plain = _plain(b_orig)
                if a_plain > b_plain:
                    a_plain, b_plain = b_plain, a_plain
                    a_orig, b_orig = b_orig, a_orig

                key = (a_plain, b_plain, polarity)
                if key not in seen_pair_keys:
                    seen_pair_keys.add(key)
                    candidate_pairs.append(
                        {
                            "a": a_orig,
                            "b": b_orig,
                            "a_plain": a_plain,
                            "b_plain": b_plain,
                            "polarity": polarity,
                            "key": key,
                        }
                    )

    # Filter out already adjudicated pairs
    new_pairs = [p for p in candidate_pairs if p["key"] not in adjudicated_keys]
    print(f"Found {len(candidate_pairs)} candidate pairs total, {len(new_pairs)} are new.")

    if not new_pairs:
        # Write empty list or touch the output file
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text("")
        print("No new pairs to verify.")
        return 0

    # 3. Compute deterministic attestation
    # Load wiktionary from sources.db in memory for fast lookup
    wiktionary_data = {}
    resolved_sources = resolve_store("sources", PROJECT_ROOT)
    if isinstance(resolved_sources, StoreRefusal):
        if resolved_sources.reason == "store_missing":
            print(
                f"Warning: sources.db unavailable ({resolved_sources.reason}); skipping wiktionary check.",
                file=sys.stderr,
            )
        else:
            print(
                f"Error: sources.db unavailable ({resolved_sources.reason}).",
                file=sys.stderr,
            )
            return 1
    elif resolved_sources.path.exists():
        print(f"Loading wiktionary table from {resolved_sources.path}...")
        try:
            conn = _open_readonly(resolved_sources.path.resolve())
            cursor = conn.cursor()
            cursor.execute("SELECT word, synonyms, antonyms FROM wiktionary")
            for word, syns, ants in cursor.fetchall():
                w_plain = _plain(word)
                combined_text = (syns or "") + " " + (ants or "")
                wiktionary_data.setdefault(w_plain, []).append(combined_text)
            conn.close()
        except Exception as e:
            print(f"Warning: failed to load wiktionary from sources.db: {e}", file=sys.stderr)
    else:
        print("Warning: data/sources.db not found; skipping wiktionary check.", file=sys.stderr)

    # Pre-load slovnyk_cache for all unique words in new pairs to avoid multiple disk reads
    unique_words = set()
    for p in new_pairs:
        unique_words.add(p["a"])
        unique_words.add(p["b"])

    print(f"Loading slovnyk_cache for {len(unique_words)} words...")
    slovnyk_caches = {}
    for word in unique_words:
        cache = load_slovnyk_cache(word)
        if cache:
            slovnyk_caches[word] = cache

    # Process new pairs
    args.out.parent.mkdir(parents=True, exist_ok=True)

    # Open out file to write JSONL
    print(f"Writing verified new pairs to {args.out}...")
    with open(args.out, "w", encoding="utf-8") as out_f:
        for p in new_pairs:
            a_orig = p["a"]
            b_orig = p["b"]
            a_plain = p["a_plain"]
            b_plain = p["b_plain"]
            polarity = p["polarity"]

            attest_sources = set()

            # Check Wiktionary
            # Check if b_plain is a word in a_plain's wiktionary text
            for text in wiktionary_data.get(a_plain, []):
                if word_in_text(b_plain, text):
                    attest_sources.add("wiktionary")
            # Check if a_plain is a word in b_plain's wiktionary text
            for text in wiktionary_data.get(b_plain, []):
                if word_in_text(a_plain, text):
                    attest_sources.add("wiktionary")

            # Check slovnyk_cache
            # For a
            cache_a = slovnyk_caches.get(a_orig)
            if cache_a and "lookups" in cache_a:
                lookups = cache_a["lookups"] or {}
                # Check synonyms
                syn_lookup = lookups.get("synonyms")
                if syn_lookup and word_in_text(b_plain, syn_lookup.get("text", "")):
                    attest_sources.add("synonyms")
                # Check synonyms_karavansky
                kar_lookup = lookups.get("synonyms_karavansky")
                if kar_lookup and word_in_text(b_plain, kar_lookup.get("text", "")):
                    attest_sources.add("synonyms_karavansky")

            # For b
            cache_b = slovnyk_caches.get(b_orig)
            if cache_b and "lookups" in cache_b:
                lookups = cache_b["lookups"] or {}
                # Check synonyms
                syn_lookup = lookups.get("synonyms")
                if syn_lookup and word_in_text(a_plain, syn_lookup.get("text", "")):
                    attest_sources.add("synonyms")
                # Check synonyms_karavansky
                kar_lookup = lookups.get("synonyms_karavansky")
                if kar_lookup and word_in_text(a_plain, kar_lookup.get("text", "")):
                    attest_sources.add("synonyms_karavansky")

            attested = len(attest_sources) > 0

            output_obj = {
                "a": a_orig,
                "b": b_orig,
                "polarity": polarity,
                "attested": attested,
                "attest_sources": sorted(list(attest_sources)),
            }

            # Print to stdout
            print(json.dumps(output_obj, ensure_ascii=False))
            # Write to JSONL file
            out_f.write(json.dumps(output_obj, ensure_ascii=False) + "\n")

    print("Done!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
