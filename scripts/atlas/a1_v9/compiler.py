"""Compile frozen A1 selections into canonical `word-card.v3` records (design v9).

Mechanical facts (identity, POS, forms, stress, synthesized cells, dictionary partition,
senses, government, aspect partners) come from read-only store readers. The one editorial
choice on a card, its example, is published only after an independent review recorded in
`reviews.json` binds its exact value digest. Ukrainian is the only card language: there are
no translations and the English toggle defaults to off everywhere.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from . import dictionary as dic
from .paradigm import (
    AuxForms,
    StressContext,
    blockers,
    conjugation_class,
    is_clean,
    make_cell,
    nominal_table,
    notices,
    tag_parts,
    verb_aspect,
    verb_column,
    verb_derivatives,
)
from .sources import ACUTE, Refusal, SourceReaders, digest, require

ROOT = Path(__file__).resolve().parents[3]
REGISTRY = "registry/atlas/a1-v9"
PILOT = f"{REGISTRY}/pilot.json"
REVIEWS = f"{REGISTRY}/reviews.json"
RECORDS = f"{REGISTRY}/records.jsonl"
RECEIPT = f"{REGISTRY}/receipt.json"
SELECTION = "registry/atlas/a1/selection.json"
SCHEMA = "word-card.v3"
AUTHOR = {"model": "claude-opus-5-5", "family": "anthropic"}
POS_LABELS = {
    "noun": "іменник",
    "adj": "прикметник",
    "pron": "займенник",
    "numr": "числівник",
    "verb": "дієслово",
    "adv": "прислівник",
    "prep": "прийменник",
    "conj": "сполучник",
    "part": "частка",
    "intj": "вигук",
}
ULIF_POS = {
    "noun": ("іменник", "множинний іменник"),
    "adj": ("прикметник",),
    "pron": ("займенник", "прикметник", "іменник"),
    "numr": ("числівник",),
    "verb": ("дієслово",),
    "adv": ("прислівник",),
    "prep": ("прийменник",),
    "conj": ("сполучник",),
    "part": ("частка",),
    "intj": ("вигук",),
}
INVARIABLE = ("adv", "prep", "conj", "part", "intj")
GENDERS = {"m": "чоловічий рід", "f": "жіночий рід", "n": "середній рід"}
PRON_TYPES = {
    "pers": "особовий",
    "refl": "зворотний",
    "pos": "присвійний",
    "dem": "вказівний",
    "int": "питальний",
    "rel": "відносний",
    "neg": "заперечний",
    "def": "означальний",
    "ind": "неозначений",
}
EXAMPLE_MAX = 200


# ---------------------------------------------------------------------- identity


def teaching_pos(tags: str) -> str:
    """v9 §1: `adj:pron`/`noun:pron` teach as pronouns, `adj:numr` as numerals."""
    parts = tag_parts(tags)
    if parts[0] in ("noun", "adj") and "pron" in parts:
        return "pron"
    if parts[0] == "adj" and "numr" in parts:
        return "numr"
    return parts[0]


def citation(forms: list[dict[str, Any]], lemma: str) -> dict[str, Any]:
    usable = [form for form in forms if form["form"] == lemma and is_clean(form["tags"])]
    require(usable, "vesum_citation_form_missing")
    return usable[0]


def clean_entries(readers: SourceReaders, lemma: str, stored: str) -> list[int]:
    out = []
    for entry in readers.lemma_entries(lemma, stored):
        forms = readers.entry_forms(entry)
        if any(f["form"] == lemma and is_clean(f["tags"]) for f in forms):
            out.append(entry)
    return out


def _aspect_label(label: str) -> set[str]:
    found = set()
    if re.search(r"(?<![\w])недоконаного", label):
        found.add("imperf")
    if re.search(r"(?<![\wе])доконаного", label) or "і доконаного" in label:
        found.add("perf")
    return found


def ulif_binding(readers: SourceReaders, lemma: str, teaching: str, aspect: str | None) -> dict[str, Any]:
    """Bind the lexeme to one ULIF entry by POS (and, for verbs, by aspect label)."""
    entries = readers.ulif_entries(lemma)
    if not entries:
        return {"state": "unresolved:ulif_entry_missing", "candidates": []}
    by_pos = [e for e in entries if e["label"].startswith(ULIF_POS[teaching])]
    if not by_pos:
        return {
            "state": "unresolved:pos_label_conflict",
            "candidates": [[e["id"], e["headword"], e["label"]] for e in entries],
        }
    if teaching == "verb":
        matching = [e for e in by_pos if aspect in _aspect_label(e["label"])]
        if not matching:
            # Design-approval defect 1: a ULIF entry exists but its aspect label disagrees with
            # VESUM (покупати, поспілкуватися). Kept apart from a missing entry.
            return {
                "state": "unresolved:aspect_label_conflict",
                "candidates": [[e["id"], e["headword"], e["label"]] for e in by_pos],
            }
    else:
        matching = by_pos
        if not matching:
            return {
                "state": "unresolved:pos_label_conflict",
                "candidates": [[e["id"], e["headword"], e["label"]] for e in entries],
            }
    if len(matching) > 1:
        return {
            "state": "unresolved:same_label_homonyms",
            "candidates": [[e["id"], e["headword"], e["label"]] for e in matching],
        }
    entry = matching[0]
    return {
        "state": "bound",
        "ulif_entry_id": entry["id"],
        "headword": entry["headword"],
        "label": entry["label"],
        "sha256": entry["sha256"],
    }


# ---------------------------------------------------------------------- dictionary


def _pos_fits(teaching: str, printed: set[str | None]) -> bool:
    """A partition fits when it prints no grammar label, or one label is this lexeme's POS."""
    labels = printed - {None}
    return not labels or teaching in labels or (teaching == "pron" and "adj" in labels)


def choose_partition(
    readers: SourceReaders, lemma: str, teaching: str, head_readings: list[str]
) -> tuple[dict[str, Any] | None, dict[str, Any] | None, str | None]:
    """Allowlist precedence; one partition per lexeme or a typed hold."""
    for group in (readers.sum20_official(lemma), readers.sum20_mirror(lemma), readers.vts(lemma)):
        reason = None
        for source in group:
            if dic.redirect_target(source):
                return source, {"partition": "redirect", "span": [0, len(source["article_text"])]}, None
            parts = dic.partitions(source, lemma)
            if not parts:
                reason = "dictionary_partition_unresolved"
                continue
            fitting = [p for p in parts if _pos_fits(teaching, dic.partition_pos(source, p))]
            if head_readings:
                # A partition printing a stressed head must print this lexeme's stress: a
                # stress-distinct homonym (за́мок / замо́к) is never bound by spelling alone.
                fitting = [p for p in fitting if ACUTE not in (p.get("head") or "") or p["head"] in head_readings]
            if len(fitting) == 1:
                return source, fitting[0], None
            reason = "dictionary_homonym_unbound" if fitting else "dictionary_pos_mismatch"
        if reason:
            return None, None, reason
    return None, None, "dictionary_entry_missing"


def dictionary_block(readers: SourceReaders, lemma: str, teaching: str, head_readings: list[str]) -> dict[str, Any]:
    source, part, reason = choose_partition(readers, lemma, teaching, head_readings)
    if source is None or part is None:
        return {"state": "unresolved:" + (reason or "dictionary_entry_missing"), "senses": []}
    redirect = None
    target = dic.redirect_target(source)
    if target:
        redirect = {"from": dic._locator(source, 0, len(source["article_text"])), "to": target}
        source, part, t_reason = choose_partition(readers, target, teaching, [])
        if source is None or part is None or dic.redirect_target(source):
            return {"state": "unresolved:redirect_" + (t_reason or "chain"), "senses": [], "redirect": redirect}
    block = dic.senses(source, part)
    (h_start, h_end), _ = dic.split_senses(source, part["span"])
    block["aspect_heads"] = dic.aspect_heads(source, (h_start, h_end))
    block["aspect_references"] = dic.aspect_references(source, part["span"])
    block["state"] = "bound"
    block["redirect"] = redirect
    return block


# ---------------------------------------------------------------------- verbs


def verb_lexeme(readers: SourceReaders, aux: AuxForms, lemma: str, entries: list[int]) -> dict[str, Any]:
    """One verb lexeme: its own aspect column(s) and ULIF binding(s)."""
    columns, bindings, withheld = [], [], []
    for entry in entries:
        forms = readers.entry_forms(entry)
        aspect = verb_aspect(citation(forms, lemma)["tags"])
        binding = ulif_binding(readers, lemma, "verb", aspect)
        ulif = readers.ulif_forms(binding["ulif_entry_id"]) if binding["state"] == "bound" else []
        derivatives, d_withheld = verb_derivatives(readers, ulif)
        stress = StressContext(readers, lemma, binding)
        column = verb_column(forms, aspect, stress, aux, ulif, derivatives)
        column["vesum_entry_id"] = entry
        column["lemma"] = lemma
        column["conjugation"] = conjugation_class(column, lemma)
        columns.append(column)
        bindings.append({"aspect": aspect, **binding})
        withheld += column.pop("withheld") + d_withheld
    columns.sort(key=lambda c: c["aspect"] != "imperf")
    return {"columns": columns, "ulif": bindings, "withheld": withheld}


def _partner_entries(readers: SourceReaders, partner: str, aspect: str) -> list[int]:
    return [
        e
        for e in clean_entries(readers, partner, "verb")
        if verb_aspect(citation(readers.entry_forms(e), partner)["tags"]) == aspect
    ]


def aspect_partners(
    readers: SourceReaders, lemma: str, aspect: str, block: dict[str, Any], selection_ids: dict[str, str]
) -> list[dict[str, Any]]:
    """Aspect partners proven by a dictionary co-mention; Anna-500 is a cross-check only.

    Evidence is either a paired article header (`… недок., … док.`) or a «Док. до X»
    reference in either partner's article. A pair only Anna-500 lists stays
    `held:aspect_pair_unreviewed` and is not rendered side by side.
    """
    other = "perf" if aspect == "imperf" else "imperf"
    anna = readers.anna_pairs().get(lemma, [])
    found: dict[str, str] = {}
    for head in block.get("aspect_heads") or []:
        if head["head"] != lemma and head["aspect"] == other:
            found.setdefault(head["head"], head["locator"])
    for ref in block.get("aspect_references") or []:
        if ref["target"] != lemma:
            found.setdefault(ref["target"], ref["locator"])
    candidates = [p for item in anna for p in item["partners"] if p not in found]
    for candidate in dict.fromkeys(candidates):
        other_block = dictionary_block(readers, candidate, "verb", [])
        for ref in other_block.get("aspect_references") or []:
            if ref["target"] == lemma:
                found.setdefault(candidate, ref["locator"])
        for head in other_block.get("aspect_heads") or []:
            if head["head"] == lemma and head["aspect"] == aspect:
                found.setdefault(candidate, head["locator"])
    partners = []
    for partner, locator in found.items():
        entries = _partner_entries(readers, partner, other)
        partners.append(
            {
                "lemma": partner,
                "aspect": other,
                "evidence": locator,
                "vesum_entry_ids": entries,
                "state": "bound" if len(entries) == 1 else "unresolved:partner_vesum_entry",
                "card_id": selection_ids.get(partner),
                "anna_500_cross_check": [i["section"] for i in anna if partner in i["partners"]],
            }
        )
    for partner in dict.fromkeys(candidates):
        if partner in found:
            continue
        partners.append(
            {
                "lemma": partner,
                "aspect": other,
                "evidence": None,
                "vesum_entry_ids": [],
                "state": "held:aspect_pair_unreviewed",
                "card_id": selection_ids.get(partner),
                "anna_500_cross_check": [i["section"] for i in anna if partner in i["partners"]],
            }
        )
    return partners


# ---------------------------------------------------------------------- nouns: number restriction


def number_restriction(block: dict[str, Any]) -> dict[str, Any]:
    """v9 §3.B/§3.C: singular-only evidence is sense-scoped; card-wide `—` needs every included sense."""
    header = block.get("header") or {}
    senses = block.get("senses") or []
    covered = {}
    for sense in senses:
        evidence = header.get("singular_only", []) + sense["singular_only"]
        if evidence:
            covered[sense["sense_id"]] = evidence
    restrictions = [{"kind": "singularia_tantum", "sense_id": sid, "evidence": ev} for sid, ev in covered.items()]
    card_wide = bool(senses) and len(covered) == len(senses)
    return {
        "restrictions": restrictions,
        "card_wide": card_wide,
        "uncovered": [s["sense_id"] for s in senses if s["sense_id"] not in covered],
    }


def noun_number(
    table: dict[str, Any], forms: list[dict[str, Any]], binding: dict[str, Any], block: dict[str, Any]
) -> tuple[str, list[dict[str, Any]]]:
    keys = [c["key"] for c in table["columns"]]
    clean = [f for f in forms if is_clean(f["tags"])]
    restrictions: list[dict[str, Any]] = []
    if clean and all("ns" in tag_parts(f["tags"]) for f in clean):
        confirmed = binding.get("label", "").startswith("множинний іменник")
        table["columns"].insert(0, {"key": "s", "label": "однина"})
        table["cells"]["s"] = [
            make_cell(
                f"s:{row['slot'].split(':')[1]}",
                row["label"],
                "required",
                [],
                absent="pluralia_tantum" if confirmed else None,
                unresolved="pluralia_tantum_unconfirmed",
            )
            for row in table["cells"]["p"]
        ]
        return "pluralia_tantum", restrictions
    if "p" in keys:
        return "both", restrictions
    rule = number_restriction(block)
    restrictions = rule["restrictions"]
    table["columns"].append({"key": "p", "label": "множина"})
    rows = []
    for row in table["cells"]["s"]:
        case = row["slot"].split(":")[1]
        if rule["card_wide"]:
            rows.append(
                make_cell(f"noun_plural:{case}", row["label"], "conditional_required", [], absent="singularia_tantum")
            )
        else:
            rows.append(
                make_cell(
                    f"noun_plural:{case}",
                    row["label"],
                    "conditional_required",
                    [],
                    unresolved="plural_unattested_unverified",
                )
            )
    table["cells"]["p"] = rows
    return ("singularia_tantum" if rule["card_wide"] else "plural_unverified"), restrictions


# ---------------------------------------------------------------------- examples and reviews


def choose_example(block: dict[str, Any], forms: set[str]) -> dict[str, Any] | None:
    """The shortest attributed illustration of the first sense that has one using a form of this lexeme."""
    for sense in block.get("senses") or []:
        fitting = []
        for quote in sense["illustrations"]:
            text = quote["text"]
            if len(text) > EXAMPLE_MAX or ".." in text or "[" in text or "…" in text:
                continue
            words = {w.lower().replace("’", "'") for w in dic.WORD.findall(text)}
            if words & forms:
                fitting.append(quote)
        if fitting:
            quote = min(fitting, key=lambda q: (len(q["text"]), q["offsets"][0]))
            return {
                "text": quote["text"],
                "attribution": quote["attribution"],
                "locator": quote["locator"],
                "sense_id": sense["sense_id"],
                "source": block["source"],
                "source_sha256": block["sha256"],
            }
    return None


def review_state(card_id: str, facet: str, value: dict[str, Any], reviews: list[dict[str, Any]]) -> dict[str, Any]:
    value_sha = digest(value)
    for review in reviews:
        if review["card_id"] != card_id or review["facet"] != facet:
            continue
        if review["value_sha256"] != value_sha:
            return {"state": "reopened", "reason": "value_changed_since_review", "value_sha256": value_sha}
        require(review["reviewer"]["family"] != AUTHOR["family"], f"reviewer_not_independent:{card_id}:{facet}")
        if review["verdict"] == "APPROVE":
            require(review.get("sources"), f"approval_without_source_receipts:{card_id}:{facet}")
            return {
                "state": "approved",
                "value_sha256": value_sha,
                "reviewer": review["reviewer"],
                "review_sha256": digest(review),
            }
        return {
            "state": "rejected",
            "reason": review.get("reason", "reviewer_rejected"),
            "value_sha256": value_sha,
            "reviewer": review["reviewer"],
            "review_sha256": digest(review),
        }
    return {"state": "pending_independent", "value_sha256": value_sha}


# ---------------------------------------------------------------------- card


def _all_cells(paradigm: dict[str, Any]) -> list[dict[str, Any]]:
    cells = []
    for column in paradigm.get("own_columns", []):
        for rows in column["sections"].values():
            cells += rows
    for rows in (paradigm.get("table") or {}).get("cells", {}).values():
        cells += rows
    cells += paradigm.get("cells", [])
    return cells


def compile_card(
    selection: dict[str, Any],
    readers: SourceReaders,
    aux: AuxForms,
    reviews: list[dict[str, Any]],
    selection_ids: dict[str, str],
) -> dict[str, Any]:
    lemma = selection["text"]
    entry_id = selection["entry"]["entry_id"]
    forms = readers.entry_forms(entry_id)
    cite = citation(forms, lemma)
    stored = tag_parts(cite["tags"])[0]
    teaching = teaching_pos(cite["tags"])
    holds: list[str] = []
    grammar: dict[str, Any] = {"pos": teaching, "pos_label": POS_LABELS[teaching], "stored_pos": stored}
    entries = clean_entries(readers, lemma, stored)
    aspect = verb_aspect(cite["tags"]) if teaching == "verb" else None
    if teaching == "verb":
        aspects = {verb_aspect(citation(readers.entry_forms(e), lemma)["tags"]): e for e in entries}
        biaspectual_ulif = [
            e
            for e in readers.ulif_entries(lemma)
            if e["label"].startswith("дієслово") and _aspect_label(e["label"]) == {"imperf", "perf"}
        ]
        # One card only for a true biaspectual verb: ULIF prints one «недок. і док.» entry.
        # Same-spelling stress-distinct pairs (виклика́ти | ви́кликати) stay two lexemes.
        if len(entries) == 2 and set(aspects) == {"imperf", "perf"} and len(biaspectual_ulif) == 1:
            grammar["aspect"] = "biaspectual"
            grammar["aspect_label"] = "двовидове дієслово"
            own_entries = sorted(entries)
        else:
            if len(entries) > 1:
                holds.append("held:meaning_form_link_unreviewed")
            grammar["aspect"] = aspect
            grammar["aspect_label"] = "недоконаний вид" if aspect == "imperf" else "доконаний вид"
            own_entries = [entry_id]
    elif len(entries) > 1:
        holds.append("held:meaning_form_link_unreviewed")
    binding = ulif_binding(readers, lemma, teaching, aspect)
    stress = StressContext(readers, lemma, binding)
    headword_stress = stress.helper(lemma, cite["tags"])
    head_readings = [r["reading"].lower() for r in headword_stress["readings"]]
    block = dictionary_block(readers, lemma, teaching, head_readings)
    if block["state"] != "bound":
        holds.append("held:" + block["state"].removeprefix("unresolved:"))
    elif any(not sense["definition"] for sense in block["senses"]):
        # A sense whose definition did not parse is never shown blank: the card is held.
        holds.append("held:dictionary_sense_unparsed")
    paradigm: dict[str, Any]
    restrictions: list[dict[str, Any]] = []
    partners: list[dict[str, Any]] = []
    withheld: list[dict[str, Any]] = []
    parts = tag_parts(cite["tags"])
    if teaching == "verb":
        lexeme = verb_lexeme(readers, aux, lemma, own_entries)
        paradigm = {"profile": "verb_paired", "own_columns": lexeme["columns"], "partner_columns": []}
        withheld = lexeme["withheld"]
        binding = {"by_aspect": lexeme["ulif"]}
        grammar["conjugation"] = sorted({c["conjugation"] for c in lexeme["columns"] if c["conjugation"]})
        if aspect is not None and grammar["aspect"] != "biaspectual":
            partners = aspect_partners(readers, lemma, aspect, block, selection_ids)
            for partner in partners:
                if partner["state"] == "bound":
                    p_lexeme = verb_lexeme(readers, aux, partner["lemma"], partner["vesum_entry_ids"])
                    paradigm["partner_columns"] += p_lexeme["columns"]
                    break
        reflexive = clean_entries(readers, lemma + "ся", "verb")
        grammar["reflexive"] = {"lemma": lemma + "ся", "vesum_entry_ids": reflexive} if reflexive else None
    elif teaching in INVARIABLE:
        paradigm = {
            "profile": "invariable",
            "label": "незмінюване слово",
            "cells": [
                make_cell(
                    "inv",
                    "форма",
                    "required",
                    [
                        {
                            "plain": lemma,
                            "origin": "vesum",
                            "vesum_form_id": cite["id"],
                            "tags": cite["tags"],
                            "condition": None,
                            "stress": headword_stress,
                        }
                    ],
                )
            ],
        }
        if teaching == "conj":
            grammar["conj_type"] = "підрядний" if "subord" in parts else "сурядний" if "coord" in parts else None
        if "compb" in parts:
            grammar["comparison"] = {"state": "omitted", "reason": "comparison_forms_not_linked"}
    elif "nv" in parts:
        paradigm = {
            "profile": "indeclinable",
            "label": "невідмінюваний",
            "cells": [
                make_cell(
                    "nv",
                    "усі відмінки",
                    "required",
                    [
                        {
                            "plain": lemma,
                            "origin": "vesum",
                            "vesum_form_id": cite["id"],
                            "tags": cite["tags"],
                            "condition": None,
                            "stress": headword_stress,
                        }
                    ],
                )
            ],
        }
    else:
        table = nominal_table(forms, stored, teaching, stress)
        withheld = table.pop("withheld")
        number = None
        if teaching == "noun":
            number, restrictions = noun_number(table, forms, binding, block)
        paradigm = {"profile": "nominal", "table": table, "number": number}
    if teaching in ("noun",):
        gender = next((GENDERS[g] for g in ("m", "f", "n") if g in parts), None)
        grammar["gender"] = "множинний іменник" if "ns" in parts else gender
        grammar["animacy"] = "істота" if "anim" in parts else "неістота" if "inanim" in parts else None
    if teaching == "pron":
        grammar["pron_type"] = [PRON_TYPES[t] for t in PRON_TYPES if t in parts]
    cells = _all_cells(paradigm)
    blocking = sorted({code for cell in cells for code in blockers(cell)})
    blocked_cells = [cell["slot"] for cell in cells if blockers(cell)]
    notes = sorted({code for cell in cells for code in notices(cell)})
    own_forms = {f["form"].lower() for f in forms if is_clean(f["tags"])}
    example = choose_example(block, own_forms) if block["state"] == "bound" else None
    examples = []
    if example:
        examples.append({**example, "review": review_state(selection["card_id"], "example", example, reviews)})
    else:
        notes.append("example_unavailable")
    for sense in block.get("senses") or []:
        # Records keep the source span of every quotation, never the copied quotation text.
        sense["illustrations"] = [q["locator"] for q in sense["illustrations"]]
    pending = [e for e in examples if e["review"]["state"] != "approved"]
    if blocking:
        status = "blocked"
    elif holds or pending:
        status = "held"
    else:
        status = "ready"
    return {
        "schema": SCHEMA,
        "card_id": selection["card_id"],
        "word_id": selection["word_id"],
        "headword": lemma,
        "stress": headword_stress,
        "grammar": grammar,
        "identity": {
            "vesum_entry_ids": own_entries if teaching == "verb" else [entry_id],
            "vesum_citation": [cite["id"], cite["tags"]],
            "ulif": binding,
            "dictionary": {k: block.get(k) for k in ("source", "id", "sha256", "partition", "redirect")},
        },
        "senses": block.get("senses") or [],
        "dictionary_header": block.get("header"),
        "aspect_partners": partners,
        "paradigm": paradigm,
        "restrictions": restrictions,
        "withheld": withheld,
        "examples": examples,
        "views": {"a1": {"sense_id": None}},
        "translations": {},
        "default_toggle_state": "off",
        "publication": {
            "status": status,
            "blockers": blocking,
            "blocked_cells": blocked_cells,
            "holds": holds + [f"held:example_{e['review']['state']}" for e in pending],
            "notices": sorted(set(notes)),
        },
    }


# ---------------------------------------------------------------------- batch


def load_json(root: Path, rel: str) -> Any:
    return json.loads((root / rel).read_text())


def compile_pilot(root: Path, readers: SourceReaders) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    pilot = load_json(root, PILOT)
    selection_doc = load_json(root, SELECTION)
    records = {r["word_id"]: r for r in selection_doc["records"]}
    selection_ids = {
        r["text"]: r["card_id"] for r in selection_doc["records"] if r["status"] == "selected" and r.get("card_id")
    }
    reviews_path = root / REVIEWS
    reviews = json.loads(reviews_path.read_text())["reviews"] if reviews_path.exists() else []
    aux = AuxForms(readers)
    out = []
    for word_id in pilot["word_ids"]:
        selection = records.get(word_id)
        if selection is None or selection["status"] != "selected" or not selection.get("card_id"):
            raise Refusal(f"selection_not_allocated:{word_id}")
        try:
            out.append(compile_card(selection, readers, aux, reviews, selection_ids))
        except Refusal as refusal:
            raise Refusal(f"{word_id}:{refusal}") from refusal
    receipt = {
        "schema": "a1-v9-receipt.v1",
        "pins": readers.pins(),
        "pilot_sha256": digest(pilot),
        "selection_sha256": digest(selection_doc),
        "reviews_sha256": digest(reviews),
        "records_sha256": digest(out),
        "count": len(out),
        "status": {s: sum(1 for r in out if r["publication"]["status"] == s) for s in ("ready", "held", "blocked")},
    }
    return out, receipt
