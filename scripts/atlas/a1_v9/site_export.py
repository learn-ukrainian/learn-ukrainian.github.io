"""Export finished A1 v9 word cards for static `/lexicon/a1/<slug>/` rendering.

Each exported card is rebuilt from `registry/atlas/a1-v9/words.json`, committed decisions in
`registry/atlas/a1-v9/decisions/*.json`, and the in-process VESUM/ULIF/Sources readers.
Export fails closed (`Refusal`) whenever any required field — VESUM forms, ULIF stress,
named dictionary meaning source (#14025), or admitted example provenance — loses its source.
A proper name needs no meaning, no example and so no decision: its kind, forms and stress are the whole card.
A refused card is left out and listed under `refused` with its reason; it never stops the other cards.
Every value also needs a source that the permissions register admits to `site` now (#15281, export-provenance.md).

Several cards may share one `slug`: the page is the spelling, the card is `#entry-<card_id>` (identity.md §0).
"""

from __future__ import annotations

import hashlib
import json
import re
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any

import yaml
from lu_machinery.common.scratch import ensure_scratch_root

from scripts.atlas import word_card_foundation as foundation
from scripts.curriculum.evidence.lock import atomic_write

from . import sense_identity
from .build import build_course, named_references
from .decisions import DECISIONS_DIR, load_decisions
from .examples import MODEL_FAMILIES, UKRAINIAN_REVIEWERS, WORD, _words, attribution, display_text
from .idioms import SITE_IDIOMS_NAME, attach_idioms
from .preview import (
    PERSON_ROWS,
    SOURCE_NAMES,
    VERB_ADVANCED_SECTIONS,
    VERB_CORE_SECTIONS,
    _cell_is_empty,
    _headword_display,
    _human_example_source,
    _human_source_label,
    _stress_source_label,
    sense_government_text,
)
from .sources import Refusal, checked_tatoeba, require, text_sha256
from .words import WORDS_FILE, normalize_key

SITE_CARDS_SCHEMA = "a1-v9-site-cards.v1"
SITE_CARDS_FILE = "site/src/data/a1-v9-word-cards.json"
ALLOWED_DICTIONARY_SOURCES = frozenset({"sum20_articles", "sum20_mirror_articles", "slovnyk_me_entries"})
STRESS_NOT_ATTESTED = "unresolved:ulif_slot_omitted"
# A misprint of УМІФ at Київ: the record keeps the note, the page goes without it.
MISPRINTED_NAME_NOTES = ("(столиця Україні)",)

# This export has no field for English or for any text that a model wrote: such a record is refused, never relabelled.
GENERATED_TEXT_KEYS = frozenset({"translations", "gloss_en", "english_gloss"})


def _nonempty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _valid_stress_object(stress: Any, *, field_prefix: str) -> None:
    require(isinstance(stress, dict), f"{field_prefix}_stress_missing")
    state = stress.get("state")
    if state == "none":
        return
    require(state == "marked", f"{field_prefix}_stress_source_missing")
    readings = stress.get("readings")
    require(isinstance(readings, list) and len(readings) >= 1, f"{field_prefix}_stress_source_missing")
    for reading in readings:
        require(isinstance(reading, dict) and _nonempty_str(reading.get("reading")), f"{field_prefix}_stress_missing")
        ev = reading.get("evidence")
        require(
            isinstance(ev, list) and len(ev) >= 1 and all(_nonempty_str(item) for item in ev),
            f"{field_prefix}_stress_source_missing",
        )


def _iter_paradigm_cells(paradigm: dict[str, Any]) -> list[dict[str, Any]]:
    profile = paradigm.get("profile")
    cells: list[dict[str, Any]] = []
    if profile == "verb_paired":
        columns = list(paradigm.get("own_columns") or []) + list(paradigm.get("partner_columns") or [])
        require(bool(columns), "forms_source_missing")
        for col in columns:
            require(isinstance(col, dict) and isinstance(col.get("vesum_entry_id"), int), "forms_source_missing")
            sections = col.get("sections") or {}
            require(isinstance(sections, dict) and bool(sections), "forms_source_missing")
            for sec_cells in sections.values():
                if isinstance(sec_cells, list):
                    cells.extend(c for c in sec_cells if isinstance(c, dict))
    elif profile == "nominal":
        table = paradigm.get("table")
        require(isinstance(table, dict) and isinstance(table.get("cells"), dict), "forms_source_missing")
        assert isinstance(table, dict)
        for col_cells in table["cells"].values():
            if isinstance(col_cells, list):
                cells.extend(c for c in col_cells if isinstance(c, dict))
    elif profile in ("indeclinable", "invariable"):
        return []
    else:
        raise Refusal(f"forms_profile_unsupported:{profile}")
    return cells


def _extract_ulif_entries(ulif: Any) -> list[dict[str, Any]]:
    if not isinstance(ulif, dict):
        return []
    if isinstance(ulif.get("by_aspect"), list):
        entries = ulif["by_aspect"]
    elif isinstance(ulif.get("entries"), list):
        entries = ulif["entries"]
    elif ulif.get("ulif_entry_id") is not None:
        entries = [ulif]
    else:
        entries = []
    out: list[dict[str, Any]] = []
    for item in entries:
        if not isinstance(item, dict):
            continue
        uid = item.get("ulif_entry_id")
        sha = item.get("sha256")
        headword = item.get("headword")
        label = item.get("label") or ""
        if isinstance(uid, int) and uid > 0 and _nonempty_str(sha) and _nonempty_str(headword):
            out.append({"ulif_entry_id": uid, "headword": headword, "label": label, "sha256": sha})
    return out


def _valid_cross_reference(sense: dict[str, Any], own_pos: str | None) -> None:
    """Require the words that the printed definition names, each meaning with its text and the source of its article."""
    ref = sense.get("cross_reference")
    if ref is None:
        return
    printed = {word["target"] for word in named_references(str(sense["definition"]), own_pos)[0]}
    meanings = ref.get("meanings") if isinstance(ref, dict) and ref.get("status") == "resolved" else None
    require(isinstance(meanings, list) and bool(meanings), "cross_reference_sense_not_projected")
    for meaning in meanings or []:
        source, entry_id = meaning.get("source"), meaning.get("id")
        require(
            meaning.get("via", meaning.get("target")) in printed
            and _nonempty_str(meaning.get("definition"))
            and meaning.get("definition_sha256") == text_sha256(meaning["definition"])
            and isinstance(source, str)
            and source in ALLOWED_DICTIONARY_SOURCES
            and isinstance(entry_id, int)
            and entry_id > 0
            and str(meaning.get("definition_locator") or "").startswith(f"{source}:{entry_id} ["),
            "cross_reference_sense_not_projected",
        )


def _is_sourced_prepositional_form(form: dict[str, Any], forms: list[dict[str, Any]]) -> bool:
    """`до ме́не` beside VESUM's `мене`: the rule, the ULIF row and the VESUM form must all be there."""
    stress = form.get("stress") or {}
    # Правопис prints `до се́бе`, ULIF `до́ себе`: the page has no place for both, so the card waits.
    require(not stress.get("source_disagreement"), "form_stress_sources_disagree")
    readings = stress.get("readings") or []
    base = str(form["plain"]).rsplit(" ", 1)[-1]
    return bool(
        form.get("origin") == "synthesized"
        and form.get("rule") == "ulif_prepositional_variant"
        and _nonempty_str(form.get("condition"))
        and readings
        and all(any(str(ev).startswith("ulif_forms:") for ev in reading.get("evidence") or []) for reading in readings)
        and any(other.get("origin") == "vesum" and other.get("plain") == base for other in forms)
    )


def _is_sourced_ulif_form(form: dict[str, Any]) -> bool:
    """`лю́ті`: VESUM has no such form at this entry, so the card names the row of the bound ULIF table."""
    row = form.get("ulif_form_id")
    stress = form.get("stress") or {}
    evidence = [ev for reading in stress.get("readings") or [] for ev in reading.get("evidence") or []]
    return form.get("origin") == "ulif" and type(row) is int and row > 0 and set(evidence) <= {f"ulif_forms:{row}"}


def _stress_openly_unattested(cell: dict[str, Any], stress: Any) -> bool:
    """An OPTIONAL form whose slot ULIF does not print: shown unmarked with a note (design-v9 §7.6 and §7.8)."""
    return (
        cell.get("obligation") == "optional"
        and isinstance(stress, dict)
        and stress.get("state") == STRESS_NOT_ATTESTED
        and not stress.get("readings")
    )


def site_source_ids(register_path: Path) -> frozenset[str]:
    """The sources that the permissions register admits to the site now. An unreadable register stops the export."""
    try:
        scopes = [(row["id"], row["appears_in"]) for row in foundation.load_register(register_path)["sources"]]
    except (OSError, UnicodeError, yaml.YAMLError, KeyError, TypeError) as error:
        raise Refusal("permissions_register_unreadable") from error
    require(
        scopes
        and all(_nonempty_str(source_id) and isinstance(scope, list) for source_id, scope in scopes)
        and len({source_id for source_id, _ in scopes}) == len(scopes),
        "permissions_register_malformed",
    )
    return frozenset(source_id for source_id, scope in scopes if "site" in scope)


def _blocked_source(evidence: str, permitted: frozenset[str]) -> str | None:
    """Name the source of `evidence` (`<table>:...`) when it may not reach the site; an unknown one never may."""
    from .shared_card import _source_from_evidence  # shared_card imports this module

    try:
        source_id = _source_from_evidence(evidence)[0]
    except Refusal:
        return "unknown"
    return None if source_id in permitted else source_id


def _blocked_example_source(example: dict[str, Any], permitted: frozenset[str]) -> str | None:
    """An example depends on its passage and on the dictionary that explains its marked word."""
    from .shared_card import _example_source  # shared_card imports this module

    passage = example["passage"]
    gloss = (example.get("above_level") or {}).get("gloss") or {}
    try:
        # The book decides, not its table: learner and university books have register rows of their own.
        source_id = _example_source(str(passage["table"]), passage.get("source_file"))
    except Refusal:
        return "unknown"
    if source_id not in permitted:
        return source_id
    tables = [part["source"] for part in (gloss, gloss.get("pointer")) if part]
    return next((blocked for table in tables if (blocked := _blocked_source(f"{table}:", permitted))), None)


def withhold_ineligible_sources(record: dict[str, Any], permitted: frozenset[str]) -> dict[str, Any]:
    """Drop the examples and further meanings of sources that may not reach the site; keep the independent rest.

    A card cannot stand without its forms, stress and chosen meaning, so a blocked source of those refuses the card.
    """

    def need(*evidence: str) -> None:
        for item in evidence:
            blocked = _blocked_source(item, permitted)
            require(blocked is None, f"source_not_site_eligible:{blocked}")

    need("ulif:")
    require("vesum" in permitted, "source_not_site_eligible:vesum")
    forms = [form for cell in _iter_paradigm_cells(record["paradigm"]) for form in cell.get("forms") or []]
    need(*(str(form["rule"]) for form in forms if str(form.get("rule") or "").startswith("pravopys_2019")))
    for stress in (record["stress"], *(form.get("stress") or {} for form in forms)):
        need(*(str(ev) for reading in stress.get("readings") or [] for ev in reading.get("evidence") or []))
    if record.get("card_kind") == "name":
        return record

    dictionary, chosen_id = record["identity"]["dictionary"], record["views"]["a1"]["sense_id"]
    need(f"{dictionary['source']}:")
    senses = []
    for sense in record["senses"]:
        article = f"{(sense.get('partner_ref') or {}).get('target_source', dictionary['source'])}:"
        if sense["sense_id"] == chosen_id:
            need(article, *(f"{ref['source']}:" for ref in (sense.get("cross_reference") or {}).get("meanings") or []))
        elif _blocked_source(article, permitted):
            continue
        senses.append(sense)

    examples, blocked_examples = [], set()
    for example in record["examples"]:
        shown = example.get("state") == "admitted" and example.get("sense_id") == chosen_id
        if shown and (blocked := _blocked_example_source(example, permitted)):
            blocked_examples.add(blocked)
        else:
            examples.append(example)
    require(
        not blocked_examples
        or any(ex.get("state") == "admitted" and ex.get("sense_id") == chosen_id for ex in examples),
        "source_not_site_eligible:" + ",".join(sorted(blocked_examples)),
    )
    return {**record, "senses": senses, "examples": examples}


def _withhold_ineligible_idioms(cards: list[dict[str, Any]], doc: dict[str, Any], permitted: frozenset[str]) -> None:
    """Take the idioms of a blocked source from the document and from the cards, and count their links as waiting."""
    blocked = {key for key, idiom in doc["idioms"].items() if _blocked_source(f"{idiom['source']}:", permitted)}
    if not blocked:
        return
    for card in cards:
        if "idioms" in card:
            card["idioms"] = [link for link in card["idioms"] if link["key"] not in blocked]
            if not card["idioms"]:
                del card["idioms"]
    removed = [variant for key in blocked for variant in doc["idioms"].pop(key)["variants"]]
    counts, links = doc["counts"], sum(len(variant["entries"]) for variant in removed)
    counts["cards_with_idioms"] = sum("idioms" in card for card in cards)
    counts["links_placed"] -= links
    counts["links_waiting"] = dict(sorted({**counts["links_waiting"], "source_not_site_eligible": links}.items()))
    counts["idioms"] = len(doc["idioms"])
    counts["variants"] -= len(removed)


def _refuse_generated_text(record: dict[str, Any]) -> None:
    """Text that a model wrote may not pass for a dictionary or book quotation, and may not vanish in silence."""
    senses = [s for s in record.get("senses") or [] if isinstance(s, dict)]
    examples = [e for e in record.get("examples") or [] if isinstance(e, dict)]
    references = [m for s in senses for m in (s.get("cross_reference") or {}).get("meanings") or []]
    glosses = [(e.get("above_level") or {}).get("gloss") or {} for e in examples]
    for item in (record, *senses, *examples, *references, *glosses):
        origin = (item.get("producer") or {}).get("kind", "source_extract")
        require(
            origin == "source_extract" and not any(item.get(key) for key in GENERATED_TEXT_KEYS),
            "generated_text_in_site_record",
        )


def validate_finished_card_sources(record: dict[str, Any]) -> None:
    """Refuse any finished card whose forms, stress, meaning, example, or decision lacks a verified source."""
    require(isinstance(record, dict), "card_malformed")
    _refuse_generated_text(record)
    pub = record.get("publication") or {}
    require(
        pub.get("status") == "ready" and not pub.get("blockers") and not pub.get("holds"),
        "card_not_ready",
    )

    identity = record.get("identity") or {}
    vesum_ids = identity.get("vesum_entry_ids")
    require(
        isinstance(vesum_ids, list) and len(vesum_ids) >= 1 and all(isinstance(e, int) and e > 0 for e in vesum_ids),
        "vesum_source_missing",
    )
    citation = identity.get("vesum_citation")
    require(
        isinstance(citation, list)
        and len(citation) == 2
        and isinstance(citation[0], int)
        and citation[0] > 0
        and _nonempty_str(citation[1]),
        "vesum_source_missing",
    )

    ulif_entries = _extract_ulif_entries(identity.get("ulif"))
    require(bool(ulif_entries), "ulif_source_missing")

    _valid_stress_object(record.get("stress"), field_prefix="headword")
    if record.get("card_kind") == "name":
        _valid_name_kind(record.get("name_kind") or {}, citation or [], ulif_entries)
    else:
        dictionary = identity.get("dictionary") or {}
        dict_source = dictionary.get("source")
        require(
            dict_source in ALLOWED_DICTIONARY_SOURCES
            and dict_source in SOURCE_NAMES
            and isinstance(dictionary.get("id"), int)
            and dictionary["id"] > 0
            and _nonempty_str(dictionary.get("sha256")),
            "meaning_source_missing",
        )
        _valid_meaning_and_examples(record)
    _valid_forms(record.get("paradigm") or {})


def _valid_name_kind(kind: dict[str, Any], citation: list[Any], ulif_entries: list[dict[str, Any]]) -> None:
    """The kind of a name is the tag of its own VESUM form, the note is the one of its own ULIF entry."""
    require(
        _nonempty_str(kind.get("label")) and kind.get("source") == f"vesum:{citation[0]} {citation[1]}",
        "name_kind_source_missing",
    )
    own = {f"ulif_dictua_entries:{entry['ulif_entry_id']} sense_gloss" for entry in ulif_entries}
    require(
        "note" not in kind or (_nonempty_str(kind["note"]) and kind.get("note_source") in own),
        "name_note_source_missing",
    )


def _sense_article_and_partition(sense: dict[str, Any], dictionary: dict[str, Any]) -> tuple[dict[str, Any], str]:
    """Return `(article, partition)` for one sense: its partner article for «Док. до X», else the card's own."""
    pref = sense.get("partner_ref")
    if pref is not None:
        require(isinstance(pref, dict), "sense_identity_article_missing")
        assert isinstance(pref, dict)
        source = pref.get("target_source")
        entry_id = pref.get("target_id")
        sha256 = pref.get("target_sha256")
        partition = str(pref.get("target_partition") or "article")
        require(
            isinstance(source, str)
            and source in ALLOWED_DICTIONARY_SOURCES
            and source in SOURCE_NAMES
            and isinstance(entry_id, int)
            and not isinstance(entry_id, bool)
            and entry_id > 0
            and _nonempty_str(sha256),
            "sense_identity_article_missing",
        )
        assert isinstance(entry_id, int)
        return {"table": str(source), "id": entry_id, "sha256": str(sha256)}, partition
    return (
        {
            "table": str(dictionary["source"]),
            "id": int(dictionary["id"]),
            "sha256": str(dictionary["sha256"]),
        },
        str(dictionary.get("partition") or "article"),
    )


def _validate_sense_identity(sense: dict[str, Any], dictionary: dict[str, Any], seen_ws: set[str]) -> str | None:
    """Fail closed unless a sense carries a valid `lasting` ws_ identity or explicit unresolved reason."""
    require(_nonempty_str(sense.get("definition")), "meaning_sense_missing")
    require(_nonempty_str(sense.get("definition_locator")), "meaning_locator_missing")
    article, _partition = _sense_article_and_partition(sense, dictionary)
    lasting = sense.get("lasting")
    require(isinstance(lasting, dict), "sense_identity_missing")
    assert isinstance(lasting, dict)
    require("sense_id" in lasting and "reason" in lasting, "sense_identity_invalid")
    ws = lasting["sense_id"]
    reason = lasting["reason"]
    if ws is not None:
        require(
            isinstance(ws, str) and bool(sense_identity.SENSE_ID.fullmatch(ws)) and reason is None,
            "sense_identity_invalid",
        )
        assert isinstance(ws, str)
        require(ws not in seen_ws, "sense_identity_duplicate")
        seen_ws.add(ws)
    else:
        require(_nonempty_str(reason), "sense_identity_invalid")
    parent = lasting.get("parent_sense_id")
    if parent is not None:
        require(
            ws is not None
            and isinstance(parent, str)
            and bool(sense_identity.SENSE_ID.fullmatch(parent))
            and parent != ws,
            "sense_identity_invalid",
        )
    locator = lasting.get("locator")
    def_sha = lasting.get("definition_sha256")
    expected_prefix = f"{article['table']}:{article['id']} ["
    require(
        _nonempty_str(locator)
        and locator == sense["definition_locator"]
        and str(locator).startswith(expected_prefix)
        and _nonempty_str(def_sha)
        and def_sha == text_sha256(sense_identity.normal(sense["definition"])),
        "sense_identity_mismatch",
    )
    return ws if isinstance(ws, str) else None


def _project_sense_identity(sense: dict[str, Any], dictionary: dict[str, Any]) -> dict[str, Any]:
    """Project one sense's durable `ws_` identity (or unresolved reason) with article, partition, locator and hash."""
    lasting = sense["lasting"]
    article, partition = _sense_article_and_partition(sense, dictionary)
    return {
        "sense_id": lasting["sense_id"],
        "reason": lasting["reason"],
        "parent_sense_id": lasting.get("parent_sense_id"),
        "article": article,
        "partition": partition,
        "locator": str(lasting["locator"]),
        "definition_sha256": str(lasting["definition_sha256"]),
    }


def _valid_meaning_and_examples(record: dict[str, Any]) -> None:
    dictionary = record["identity"]["dictionary"]
    views_a1 = (record.get("views") or {}).get("a1") or {}
    sense_id = views_a1.get("sense_id")
    require(_nonempty_str(sense_id), "meaning_sense_missing")
    senses = record.get("senses") or []
    chosen_sense = next((s for s in senses if isinstance(s, dict) and s.get("sense_id") == sense_id), None)
    require(chosen_sense is not None and _nonempty_str(chosen_sense.get("definition")), "meaning_sense_missing")
    assert chosen_sense is not None
    require(_nonempty_str(chosen_sense.get("definition_locator")), "meaning_locator_missing")
    seen_ws: set[str] = set()
    chosen_ws = _validate_sense_identity(chosen_sense, dictionary, seen_ws)
    for other in senses:
        if (
            isinstance(other, dict)
            and other.get("sense_id") != sense_id
            and other.get("definition")
            and not other.get("candidate_only")
        ):
            require(_nonempty_str(other.get("sense_id")), "meaning_sense_missing")
            _validate_sense_identity(other, dictionary, seen_ws)
    _valid_cross_reference(chosen_sense, (record.get("grammar") or {}).get("pos"))

    decision = views_a1.get("decision") or {}
    picked = decision.get("picked_by") or {}
    approved = decision.get("approved_by") or {}
    p_model = str(picked.get("model") or "")
    a_model = str(approved.get("model") or "")
    p_fam = MODEL_FAMILIES.get(p_model, "")
    a_fam = UKRAINIAN_REVIEWERS.get(a_model, "")
    require(
        bool(p_fam) and bool(a_fam) and p_fam != a_fam and _nonempty_str(decision.get("source_file")),
        "decision_provenance_missing",
    )

    admitted_examples = [
        ex
        for ex in (record.get("examples") or [])
        if isinstance(ex, dict) and ex.get("state") == "admitted" and ex.get("sense_id") == sense_id
    ]
    require(bool(admitted_examples), "example_source_missing")
    for ex in admitted_examples:
        if "canonical_sense_id" in ex:
            require(ex["canonical_sense_id"] == chosen_ws, "example_sense_identity_mismatch")
        if "lasting" in ex and ex["lasting"] is not None:
            require(
                isinstance(ex["lasting"], dict) and ex["lasting"].get("sense_id") == chosen_ws,
                "example_sense_identity_mismatch",
            )
        if "sense_identity" in ex and ex["sense_identity"] is not None:
            require(
                isinstance(ex["sense_identity"], dict) and ex["sense_identity"].get("sense_id") == chosen_ws,
                "example_sense_identity_mismatch",
            )
        require(_nonempty_str(ex.get("text")), "example_source_missing")
        require(_nonempty_str(ex.get("attribution")), "example_source_missing")
        require(_nonempty_str(ex.get("value_sha256")), "example_source_missing")
        passage = ex.get("passage") or {}
        span = passage.get("span")
        require(
            _nonempty_str(passage.get("table"))
            and isinstance(passage.get("id"), int)
            and passage["id"] > 0
            and isinstance(span, list)
            and len(span) == 2
            and all(isinstance(n, int) and n >= 0 for n in span)
            and span[1] > span[0]
            and _nonempty_str(passage.get("chunk_sha256")),
            "example_provenance_missing",
        )
        review = ex.get("review") or {}
        require(
            review.get("verdict") == "APPROVE"
            and str(review.get("reviewer_model") or "") in UKRAINIAN_REVIEWERS
            and _nonempty_str(review.get("id")),
            "example_review_missing",
        )
        if passage["table"] == "tatoeba":
            # The licence asks for the contributor: the row must be whole, and the credit line must say what it says.
            row = {**(ex.get("tatoeba") or {}), "text": ex["text"]}
            require(
                checked_tatoeba(row)
                and row["id"] == passage["id"]
                and ex["attribution"] == attribution({**row, "table": "tatoeba"}),
                "tatoeba_credit_missing",
            )


def _valid_forms(paradigm: dict[str, Any]) -> None:
    cells = _iter_paradigm_cells(paradigm)
    attested_count = 0
    for cell in cells:
        state = str(cell.get("form_state") or "")
        if state.startswith("unresolved:"):
            require(cell.get("obligation") == "optional", "form_unresolved_required")
            continue
        if state.startswith("structurally_absent:"):
            continue
        require(state in ("attested", "synthesized"), f"form_state_invalid:{state}")
        forms = cell.get("forms")
        require(isinstance(forms, list) and len(forms) >= 1, "forms_source_missing")
        assert isinstance(forms, list)
        for form in forms:
            require(isinstance(form, dict) and _nonempty_str(form.get("plain")), "forms_source_missing")
            origin = form.get("origin")
            if state == "attested":
                attested_count += 1
                require(
                    (origin == "vesum" and isinstance(form.get("vesum_form_id"), int) and form["vesum_form_id"] > 0)
                    or _is_sourced_prepositional_form(form, forms)
                    or _is_sourced_ulif_form(form),
                    "forms_source_missing",
                )
            else:
                require(origin == "synthesized" and _nonempty_str(form.get("rule")), "forms_source_missing")
            if not _stress_openly_unattested(cell, form.get("stress")):
                _valid_stress_object(form.get("stress"), field_prefix="form")
    if paradigm.get("profile") in ("verb_paired", "nominal"):
        require(attested_count > 0, "forms_source_missing")


def _project_cell(cell: dict[str, Any] | None) -> dict[str, Any]:
    if cell is None or _cell_is_empty(cell):
        return {"state": "empty", "forms": []}
    state = str(cell["form_state"])
    if state.startswith("structurally_absent:"):
        return {"state": "absent", "forms": []}
    out_forms: list[dict[str, Any]] = []
    for form in cell.get("forms") or []:
        stress = form["stress"]
        if stress["state"] == "marked":
            display = " / ".join(r["reading"] for r in stress["readings"])
            evidence = [ev for r in stress["readings"] for ev in r["evidence"]]
        else:
            display = str(form["plain"])
            evidence = []
        item: dict[str, Any] = {
            "plain": str(form["plain"]),
            "display": display,
            "origin": str(form["origin"]),
            "stress_state": str(stress["state"]),
            "stress_evidence": evidence,
        }
        if form.get("vesum_form_id") is not None:
            item["vesum_form_id"] = int(form["vesum_form_id"])
        if form.get("ulif_form_id") is not None:
            item["ulif_form_id"] = int(form["ulif_form_id"])
        if form.get("rule"):
            item["rule"] = str(form["rule"])
        if form.get("condition"):
            item["condition"] = str(form["condition"])
        out_forms.append(item)
    out: dict[str, Any] = {"state": state, "forms": out_forms}
    if any(form["stress_state"] == STRESS_NOT_ATTESTED for form in out_forms):
        out["obligation"] = str(cell["obligation"])
    return out


def _project_table(
    key: str,
    title: str,
    group: str,
    headers: list[str],
    raw_rows: list[tuple[str, list[dict[str, Any] | None]]],
) -> dict[str, Any] | None:
    if not raw_rows or not headers:
        return None
    active_cols = [
        idx
        for idx in range(len(headers))
        if any(idx < len(cells) and not _cell_is_empty(cells[idx]) for _, cells in raw_rows)
    ]
    if not active_cols:
        return None
    filtered_headers = [headers[idx] for idx in active_cols]
    rows: list[dict[str, Any]] = []
    for label, cells in raw_rows:
        projected = [cells[idx] if idx < len(cells) else None for idx in active_cols]
        if any(not _cell_is_empty(c) for c in projected):
            rows.append({"label": label, "cells": [_project_cell(c) for c in projected]})
    if not rows:
        return None
    return {"key": key, "title": title, "group": group, "headers": filtered_headers, "rows": rows}


def _project_paradigm_tables(paradigm: dict[str, Any]) -> list[dict[str, Any]]:
    profile = paradigm.get("profile")
    tables: list[dict[str, Any]] = []
    if profile == "verb_paired":
        columns = sorted(
            list(paradigm.get("own_columns") or []) + list(paradigm.get("partner_columns") or []),
            key=lambda c: c["aspect"] != "imperf",
        )
        imperf = next((c for c in columns if c["aspect"] == "imperf"), None)
        perf = next((c for c in columns if c["aspect"] == "perf"), None)
        pair = [c for c in (imperf, perf) if c]
        heads = [("Недоконаний вид" if c["aspect"] == "imperf" else "Доконаний вид") + f": {c['lemma']}" for c in pair]

        def section(col: dict[str, Any] | None, sec_key: str) -> list[dict[str, Any]]:
            return col["sections"].get(sec_key, []) if col else []

        def by_label(sec_cells: list[dict[str, Any]], lbl: str) -> dict[str, Any] | None:
            return next((c for c in sec_cells if c["label"] == lbl), None)

        def build_section(sec_key: str, title: str, group: str) -> dict[str, Any] | None:
            if sec_key == "future":
                sources: list[tuple[str, list[dict[str, Any]]]] = []
                if imperf:
                    sources.append(("Недоконаний вид, складена форма", section(imperf, "futr_analytic")))
                    sources.append(("Недоконаний вид, складна форма", section(imperf, "futr_synthetic")))
                if perf:
                    sources.append(("Доконаний вид, проста форма", section(perf, "futr_simple")))
                head = [name for name, _ in sources]
                rows = [(lbl, [by_label(cells, lbl) for _, cells in sources]) for lbl in PERSON_ROWS]
                return _project_table(sec_key, title, group, head, rows)
            if sec_key == "impr":
                rows = [
                    (lbl, [by_label(section(c, "impr_synthetic"), lbl) for c in pair]) for lbl in ("ти", "ми", "ви")
                ]
                return _project_table(sec_key, title, group, heads, rows)
            if sec_key == "impr_analytical":
                rows = [
                    (lbl, [by_label(section(c, "impr_analytical"), lbl) for c in pair])
                    for lbl in ("він, вона, воно", "вони")
                ]
                return _project_table(sec_key, title, group, heads, rows)
            labels: list[str] = []
            for col in pair:
                for cell in section(col, sec_key):
                    if cell["label"] not in labels:
                        labels.append(cell["label"])
            rows = [(lbl, [by_label(section(c, sec_key), lbl) for c in pair]) for lbl in labels]
            return _project_table(sec_key, title, group, heads, rows)

        for sec_key, title in VERB_CORE_SECTIONS:
            tbl = build_section(sec_key, title, "core")
            if tbl is not None:
                tables.append(tbl)
        for sec_key, title in VERB_ADVANCED_SECTIONS:
            tbl = build_section(sec_key, title, "advanced")
            if tbl is not None:
                tables.append(tbl)
    elif profile == "nominal":
        table = paradigm["table"]
        keys = [c["key"] for c in table["columns"]]
        headers = [c["label"] for c in table["columns"]]
        labels = [cell["label"] for cell in table["cells"][keys[0]]]
        rows = [
            (lbl, [next((c for c in table["cells"][k] if c["label"] == lbl), None) for k in keys]) for lbl in labels
        ]
        tbl = _project_table("declension", "Відмінювання", "core", headers, rows)
        if tbl is not None:
            tables.append(tbl)
    return tables


def _project_references(sense: dict[str, Any]) -> list[dict[str, Any]]:
    """Every meaning that the definition points to, in print order; an empty list for a definition of its own."""
    return [
        {
            "target": ref["target"],
            **({"via": ref["via"]} if "via" in ref else {}),
            "number": ref.get("sense_number"),
            "shades": ref["shades"],
            "definition": ref["definition"],
            "definition_locator": ref["definition_locator"],
            "definition_sha256": ref["definition_sha256"],
            "source": {"table": ref["source"], "label": _human_source_label(ref["source"]), "id": int(ref["id"])},
        }
        for ref in (sense.get("cross_reference") or {}).get("meanings", [])
    ]


def _project_marked_word(above: dict[str, Any], text: str) -> dict[str, Any]:
    """The one word above A1 in an example, its place in `text`, and its dictionary meaning.

    `text_parts` is the sentence in pieces: every second piece is the marked word as the sentence prints it.
    """
    gloss = above.get("gloss") or {}
    label = SOURCE_NAMES.get(str(gloss.get("source")))
    printed = all(_nonempty_str(gloss.get(key)) for key in ("lemma", "definition", "definition_locator"))
    require(printed and label, "marked_word_meaning_missing")
    out = {key: gloss[key] for key in ("lemma", "definition", "definition_locator", "source")} | {"source_label": label}
    if pointer := gloss.get("pointer"):
        out["pointer"] = {**pointer, "source_label": SOURCE_NAMES[pointer["source"]]}
    parts, end = [], 0
    for match in re.finditer(f"(?:{WORD.pattern}|\u0301)+", text):
        if _words(match[0]) == [above["word"]]:
            parts += [text[end : match.start()], match[0]]
            end = match.end()
    require(parts, "marked_word_not_in_the_sentence")
    return {"word": above["word"], "gloss": out, "text_parts": [*parts, text[end:]]}


def _project_name_kind(kind: dict[str, Any]) -> dict[str, Any]:
    """What the page says about a name. A note that repeats the label («(ім'я)») or is misprinted stays in the record."""
    out = {"label": kind["label"], "source": kind["source"]}
    note = kind.get("note")
    if note and note not in MISPRINTED_NAME_NOTES and _words(note) != _words(kind["label"]):
        out |= {"note": note, "note_source": kind["note_source"]}
    return out


def _project_meaning(record: dict[str, Any]) -> dict[str, Any]:
    """The chosen meaning with its source, and the admitted examples of that meaning."""
    dictionary = record["identity"]["dictionary"]
    dict_source = dictionary["source"]
    dict_source_label = _human_source_label(dict_source)
    sense_id = record["views"]["a1"]["sense_id"]
    senses = record["senses"]
    chosen = next(s for s in senses if s["sense_id"] == sense_id)
    chosen_identity = _project_sense_identity(chosen, dictionary)
    other_senses = []
    for s in senses:
        if s["sense_id"] != sense_id and s.get("definition") and not s.get("candidate_only"):
            other_identity = _project_sense_identity(s, dictionary)
            other_senses.append(
                {
                    "sense_id": s["sense_id"],
                    "canonical_sense_id": other_identity["sense_id"],
                    "sense_identity": other_identity,
                    "number": s.get("number"),
                    "qualifier": s.get("qualifier") or "",
                    "definition": s["definition"],
                    "definition_locator": s.get("definition_locator") or "",
                }
            )

    admitted = [ex for ex in record["examples"] if ex.get("state") == "admitted" and ex.get("sense_id") == sense_id]
    projected_examples = [
        {
            "text": display_text(ex["text"]),
            **(
                {"above_level": _project_marked_word(ex["above_level"], display_text(ex["text"]))}
                if ex.get("above_level")
                else {}
            ),
            **({"tatoeba": {k: ex["tatoeba"][k] for k in ("contributor", "license")}} if ex.get("tatoeba") else {}),
            "sense_id": ex["sense_id"],
            "canonical_sense_id": chosen_identity["sense_id"],
            "sense_identity": {**chosen_identity, "article": dict(chosen_identity["article"])},
            "source_label": _human_example_source(ex),
            "attribution": ex["attribution"],
            "passage": {
                "table": ex["passage"]["table"],
                "id": int(ex["passage"]["id"]),
                "chunk_id": str(ex["passage"].get("chunk_id") or ""),
                "source_file": str(ex["passage"].get("source_file") or ""),
                "span": [int(ex["passage"]["span"][0]), int(ex["passage"]["span"][1])],
                "chunk_sha256": str(ex["passage"]["chunk_sha256"]),
            },
            "value_sha256": str(ex["value_sha256"]),
            "review": {
                "id": str(ex["review"]["id"]),
                "reviewer_model": str(ex["review"]["reviewer_model"]),
                "verdict": str(ex["review"]["verdict"]),
            },
        }
        for ex in admitted
    ]

    references = _project_references(chosen)
    return {
        "meaning": {
            "sense_id": chosen["sense_id"],
            "canonical_sense_id": chosen_identity["sense_id"],
            "sense_identity": chosen_identity,
            "number": chosen.get("number"),
            "qualifier": chosen.get("qualifier") or "",
            "government": sense_government_text(chosen),
            "definition": chosen["definition"],
            "definition_locator": chosen["definition_locator"],
            "definition_sha256": text_sha256(chosen["definition"]),
            "source": {
                "table": dict_source,
                "label": dict_source_label,
                "id": int(dictionary["id"]),
                "sha256": str(dictionary["sha256"]),
                "partition": str(dictionary.get("partition") or "article"),
            },
            "other_senses": other_senses,
            **({"references": references} if references else {}),
        },
        "examples": projected_examples,
    }


def project_site_card(record: dict[str, Any], *, decision_file_sha256: str | None) -> dict[str, Any]:
    """Validate all sources on a finished `word-card.v3` record and project one site-ready card."""
    validate_finished_card_sources(record)
    identity, grammar, views_a1 = record["identity"], record["grammar"], record["views"]["a1"]
    display_headword, _stress_attr, _audit_note = _headword_display(record["headword"], record["stress"])
    body: dict[str, Any]
    chosen: dict[str, Any] = {}
    if record.get("card_kind") == "name":
        body = {"card_kind": "name", "name_kind": _project_name_kind(record["name_kind"])}
    else:
        require(_nonempty_str(decision_file_sha256), "decision_provenance_missing")
        body = _project_meaning(record)
        chosen = {
            "dictionary": body["meaning"]["source"],
            "decision": {
                "source_file": str(views_a1["decision"]["source_file"]),
                "file_sha256": decision_file_sha256,
                "picked_by": dict(views_a1["decision"]["picked_by"]),
                "approved_by": dict(views_a1["decision"]["approved_by"]),
            },
        }
    return {
        "card_id": record["card_id"],
        "slug": normalize_key(record["headword"]),
        "headword": record["headword"],
        "display_headword": display_headword,
        "lesson": views_a1.get("lesson"),
        "grammar": {
            "pos": grammar.get("pos"),
            "pos_label": grammar.get("pos_label"),
            "aspect": grammar.get("aspect"),
            "aspect_label": grammar.get("aspect_label"),
            "conjugation": list(grammar.get("conjugation") or []),
            "gender": grammar.get("gender"),
            "gender_label": grammar.get("gender_label"),
            "animacy": grammar.get("animacy"),
        },
        "stress": {
            "state": record["stress"]["state"],
            "readings": [
                {"reading": r["reading"], "evidence": list(r["evidence"])}
                for r in (record["stress"].get("readings") or [])
            ],
            "source_label": _stress_source_label(record["stress"]),
        },
        **body,
        "forms": {
            "profile": record["paradigm"]["profile"],
            "vesum_entry_ids": [int(e) for e in identity["vesum_entry_ids"]],
            "vesum_citation": [int(identity["vesum_citation"][0]), str(identity["vesum_citation"][1])],
            "tables": _project_paradigm_tables(record["paradigm"]),
        },
        "provenance": {
            "vesum_entry_ids": [int(e) for e in identity["vesum_entry_ids"]],
            "vesum_citation": [int(identity["vesum_citation"][0]), str(identity["vesum_citation"][1])],
            "ulif_entries": _extract_ulif_entries(identity.get("ulif")),
            "meaning_form_link_sha256": str(record["meaning_form_link_sha256"]),
            **chosen,
        },
    }


def _word_rows(path: Path) -> list[dict[str, Any]]:
    doc = json.loads(path.read_text(encoding="utf-8"))
    rows = doc.get("rows") if isinstance(doc, dict) else None
    require(
        isinstance(rows, list)
        and all(isinstance(row, dict) and all(_nonempty_str(row.get(k)) for k in ("card_id", "word")) for row in rows)
        and all(_nonempty_str(row.get("form_of", "-")) for row in rows),
        "word_list_malformed",
    )
    return list(rows or [])


def _is_name_row(row: dict[str, Any]) -> bool:
    return row.get("kind") == "name" and not row.get("form_of")


def _repeated_linked_forms(rows: list[dict[str, Any]], card_ids: set[str]) -> list[dict[str, str]]:
    """List the linked forms of exported cards whose spelling stands more than once in the word list.

    A form with a spelling of its own (`бачу`) gets no address here: that would publish new pages.
    """
    spellings = Counter(normalize_key(str(row["word"])) for row in rows)
    forms = [
        {
            "card_id": str(row["card_id"]),
            "slug": normalize_key(str(row["word"])),
            "word": str(row["word"]),
            "target_card_id": str(row["form_of"]),
        }
        for row in rows
        if row.get("form_of") in card_ids and spellings[normalize_key(str(row["word"]))] > 1
    ]
    return sorted(forms, key=lambda form: form["card_id"])


def export_site_cards(
    root: Path,
    readers: Any,
    out_path: Path | None = None,
    *,
    words: list[str] | None = None,
    words_path: Path | None = None,
    decisions_dir: Path | None = None,
    idioms_build: Path | None = None,
    check: bool = False,
) -> dict[str, Any]:
    """Rebuild every decided A1 word card and every name from `root` and export (or `--check`) `site-cards.json`.

    A card that is not finished or lacks a source goes to `refused`. The export itself fails when a card
    named in `words` is refused, or when no decided card is left. With `idioms_build` the cards name their idioms,
    which stand in `a1-v9-word-idioms.json` beside the cards. The permissions register is read again on every
    export, so a source that lost its `site` scope is gone from the next one.
    """
    permitted = site_source_ids(foundation.REGISTER)
    target = out_path or (root / SITE_CARDS_FILE)
    idioms_target = target.with_name(SITE_IDIOMS_NAME)
    # Without the build the cards would lose the idioms that stand beside them.
    require(idioms_build is not None or not idioms_target.exists(), "site_export_idioms_build_required")
    d_dir = decisions_dir or (root / DECISIONS_DIR)
    decisions_by_card, _decision_files = load_decisions(d_dir)
    require(bool(decisions_by_card), "no_committed_decisions")

    word_rows = _word_rows(words_path or (root / WORDS_FILE))
    # Nobody has to choose a meaning for a name, so a name comes from the word list and not from a decision.
    word_of = {row["card_id"]: row["word"] for row in word_rows if _is_name_row(row)}
    word_of |= {cid: str(dec.get("word") or "") for cid, dec in decisions_by_card.items()}
    target_ids = sorted(word_of)
    if words:
        require(out_path is not None and not check, "site_export_word_filter_requires_out")
        wanted = {w.strip() for w in words if w.strip()}
        target_ids = [
            cid
            for cid in target_ids
            if cid in wanted or normalize_key(word_of[cid]) in {normalize_key(w) for w in wanted}
        ]
        require(bool(target_ids), "selected_decision_missing")

    with tempfile.TemporaryDirectory(prefix="a1-v9-site-export-", dir=ensure_scratch_root()) as td:
        tmp_out = Path(td)
        build_course(
            root,
            readers,
            tmp_out,
            words=target_ids,
            words_path=words_path,
            decisions_dir=d_dir,
        )
        compiled, waiting = (
            [json.loads(line) for line in (tmp_out / name).read_text(encoding="utf-8").split("\n") if line]
            for name in ("cards.jsonl", "waiting.jsonl")
        )

    by_id = {card["card_id"]: card for card in compiled}
    require(len(by_id) == len(compiled), "duplicate_card_id")
    waiting_reasons = {row["card_id"]: ",".join(row["reasons"]) for row in waiting}
    projected: list[dict[str, Any]] = []
    refused: list[dict[str, str]] = []
    for cid in target_ids:
        dec = decisions_by_card.get(cid)
        what = "decided_card" if dec else "name_card"
        try:
            require(cid not in waiting_reasons, f"{what}_not_finished:{waiting_reasons.get(cid)}")
            require(cid in by_id, f"{what}_missing")
            sha256 = str(dec["_file_sha256"]) if dec else None
            # The whole record is checked first, so that a blocked source never hides a broken one.
            validate_finished_card_sources(by_id[cid])
            record = withhold_ineligible_sources(by_id[cid], permitted)
            projected.append(project_site_card(record, decision_file_sha256=sha256))
        except Refusal as refusal:
            reason = str(refusal)
        except (AttributeError, KeyError, TypeError, ValueError) as error:  # a malformed record is one bad card
            reason = f"error:{type(error).__name__}:{error}"
        else:
            continue
        refused.append({"card_id": cid, "word": word_of[cid], "reason": reason})
    require(not (words and refused), "selected_card_refused:" + json.dumps(refused, ensure_ascii=False))
    # Names need no decision: without this, a store that outdates every decision would leave a document of names.
    require(
        words or any("card_kind" not in card for card in projected),
        "no_card_exported:" + json.dumps(refused, ensure_ascii=False),
    )

    idioms_doc = attach_idioms(projected, readers, idioms_build) if idioms_build else None
    if idioms_doc:
        _withhold_ineligible_idioms(projected, idioms_doc, permitted)
    used_files = sorted({c["provenance"]["decision"]["source_file"] for c in projected if "card_kind" not in c})
    doc: dict[str, Any] = {
        "schema": SITE_CARDS_SCHEMA,
        "decisions_dir": DECISIONS_DIR,
        "decision_files": used_files,
        "cards": projected,
        "refused": refused,
    }
    linked_forms = _repeated_linked_forms(word_rows, {card["card_id"] for card in projected})
    if linked_forms:
        doc["linked_forms"] = linked_forms
    # The idioms go first: a card must never name an idiom that is not there yet.
    for path, content in ((idioms_target, idioms_doc), (target, doc)):
        if content is None:
            continue
        payload = (json.dumps(content, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
        if check:
            require(path.exists(), f"site_cards_missing:{path}")
            actual = path.read_bytes()
            require(
                hashlib.sha256(actual).hexdigest() == hashlib.sha256(payload).hexdigest(),
                "site_cards_drift",
            )
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            atomic_write(path, payload)
    return doc
