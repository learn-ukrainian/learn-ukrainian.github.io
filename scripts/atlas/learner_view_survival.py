"""Which lexical fields survive from the shared word card to the A1 learner view (#15285).

Pairs each card of the learner view (`a1_v9.site_export.project_site_card`) with its shared word card
(`a1_v9.shared_card`) and gives every field outcome of the shared card one root cause. The shared card already says
what the sources lack or dispute; this module says what happens to a value that the shared card does hold.
The report carries counts, codes, hashes and card ids only, never a word, a definition or a quotation.
"""

from __future__ import annotations

import argparse
import hashlib
import re
import sys
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any

from scripts.atlas.a1_v9 import site_export
from scripts.atlas.a1_v9.examples import display_text
from scripts.atlas.a1_v9.shared_card import (
    MALFORMED_ERRORS,
    _form_display,
    _load_json_dict,
    _load_jsonl_dicts,
    _norm,
    validate_outcomes,
)
from scripts.atlas.a1_v9.sources import Refusal, require
from scripts.atlas.a1_v9.words import normalize_key
from scripts.atlas.word_card_fields import FIELD_GROUPS, GROUP_OF
from scripts.atlas.word_card_resolver import canonical

REPORT_SCHEMA = "a1-v9-learner-view-survival.v1"
CARRIED, PROJECTED = "carried", "projected"
OMITTED, NOT_EXPORTED = "intentional_learner_omission", "not_yet_exported"
DISPOSITIONS = (CARRIED, PROJECTED, OMITTED, NOT_EXPORTED)

SURVIVED, MISSING_SOURCE = "carried_or_projected", "missing_source"
GAP, CONFLICT = "extraction_gap", "unresolved_conflict"
# A field that cannot exist on a card (the aspect partner of a noun) is no loss, so it is counted outside the causes.
NOT_APPLICABLE = "not_applicable"
ROOT_CAUSES = (SURVIVED, OMITTED, MISSING_SOURCE, GAP, CONFLICT, NOT_APPLICABLE)
REASON_CAUSE = {
    "sources_disagree": CONFLICT,
    "no_evidence": MISSING_SOURCE,
    "source_not_available": MISSING_SOURCE,
    "extraction_not_finished": GAP,
    "does_not_apply": NOT_APPLICABLE,
}

# What the A1 learner view does with each of the 27 groups. `members` holds the fields of a group that fare
# differently from its first field; every other member shares the disposition of the group.
FIELD_DISPOSITIONS: dict[str, dict[str, Any]] = {
    "spelling": {"disposition": CARRIED, "learner_view": "headword", "why": "the word itself"},
    "stress": {"disposition": CARRIED, "learner_view": "stress.readings", "why": "every sourced reading is shown"},
    "pos": {
        "disposition": CARRIED,
        "learner_view": "grammar, name_kind, provenance.ulif_entries",
        "why": "part of speech, gender, aspect, animacy, conjugation; the dictionary header stays on the shared card",
        "members": {"grammar": PROJECTED},
    },
    "paradigm": {"disposition": PROJECTED, "learner_view": "forms.tables", "why": "slots are arranged as tables"},
    "homograph_of": {
        "disposition": PROJECTED,
        "learner_view": "slug, linked_forms",
        "why": "finished cards of one spelling share a page; a linked form is listed only where its spelling repeats",
    },
    "definition_uk": {
        "disposition": CARRIED,
        "learner_view": "meaning, meaning.other_senses",
        "why": "every meaning with its lasting ws_ identity; candidates and dictionary redirects stay on the shared card",
    },
    "gloss_en": {"disposition": NOT_EXPORTED, "learner_view": None, "why": "no certified English gloss exists yet"},
    "examples": {
        "disposition": PROJECTED,
        "learner_view": "examples",
        "why": "admitted sentences of the chosen meaning only",
    },
    "government": {
        "disposition": PROJECTED,
        "learner_view": "meaning.government",
        "why": "only what the chosen meaning governs",
    },
    "aspect_pair": {
        "disposition": PROJECTED,
        "learner_view": "grammar.aspect, forms.tables[].headers",
        "why": "own aspect, and the partner verb as a table column; the partner record stays on the shared card",
    },
    "collocations": {
        "disposition": NOT_EXPORTED,
        "learner_view": None,
        "why": "no source extracted, no place on the page",
    },
    "synonyms": {"disposition": NOT_EXPORTED, "learner_view": None, "why": "not extracted, no place on the page"},
    "antonyms": {"disposition": NOT_EXPORTED, "learner_view": None, "why": "not extracted, no place on the page"},
    "idioms": {"disposition": CARRIED, "learner_view": "idioms", "why": "keys of the idioms placed at the ULIF entry"},
    "proverbs": {"disposition": NOT_EXPORTED, "learner_view": None, "why": "no source extracted, no place on the page"},
    "style": {
        "disposition": PROJECTED,
        "learner_view": "meaning.qualifier, meaning.other_senses[].qualifier",
        "why": "printed inside the qualifier of its meaning; labels of the dictionary header stay on the shared card",
    },
    "heritage_status": {
        "disposition": NOT_EXPORTED,
        "learner_view": "meaning.qualifier (regional only)",
        "why": "no heritage source extracted; a regional label is printed inside the qualifier of its meaning",
        "members": {"regional": PROJECTED},
    },
    "etymology": {"disposition": OMITTED, "learner_view": None, "why": "not for A1 learners"},
    "spelling_variants": {
        "disposition": NOT_EXPORTED,
        "learner_view": None,
        "why": "no source extracted, no place on the page; never counted as a form of the paradigm",
    },
    "paronyms": {"disposition": NOT_EXPORTED, "learner_view": None, "why": "not extracted, no place on the page"},
    "job_names": {
        "disposition": PROJECTED,
        "learner_view": "meaning.definition, meaning.other_senses[].definition",
        "why": "read as the pointing definition of the meaning",
    },
    "diminutives": {
        "disposition": PROJECTED,
        "learner_view": "meaning.definition, meaning.other_senses[].definition",
        "why": "read as the pointing definition of the meaning",
    },
    "word_family": {"disposition": NOT_EXPORTED, "learner_view": None, "why": "not extracted, no place on the page"},
    "audio": {"disposition": NOT_EXPORTED, "learner_view": None, "why": "no source extracted, no place on the page"},
    "picture": {"disposition": NOT_EXPORTED, "learner_view": None, "why": "no source extracted, no place on the page"},
    "component_of": {
        "disposition": NOT_EXPORTED,
        "learner_view": None,
        "why": "phrase links are not extracted; frequency is for internal use",
        "members": {"frequency": OMITTED},
    },
    "excluded": {"disposition": OMITTED, "learner_view": None, "why": "excluded by decision (fields-v10.md, row 27)"},
}

# Kept inside the `grammar` value of the shared card but no fact about the word: citations, the builder's own notes,
# and the kind of a name, which is a `grammatical_label` of its own. Any other key that the view lacks is a loss.
GRAMMAR_BOOKKEEPING = frozenset(
    [
        "meaning_form_link_sha256",
        "profile",
        "stored_pos",
        "ulif_entries",
        "vesum_citation",
        "vesum_entry_ids",
        "dictionary_citation",
        "paradigm_number",
        "comparison",
        "name_kind",
    ]
)
NUMBER_MARKS = {"plural_only": "мн.", "singular_only": "одн."}

Verdict = tuple[str, str]
CODE_RE = re.compile(r"[a-z][a-z0-9]*(?:_[a-z0-9]+)+|[a-z]{4,}")


def disposition_of(field: str) -> str:
    """The disposition of one field name, e.g. `regional` inside the group `heritage_status`."""
    entry = FIELD_DISPOSITIONS[GROUP_OF[field]]
    return str(entry.get("members", {}).get(field, entry["disposition"]))


def _code(text: str) -> str:
    """Keep only the machine codes of a reason. A word, a slot or a quotation never passes."""
    return ":".join(part for part in re.split(r"[:,]", text) if CODE_RE.fullmatch(part)) or "uncoded"


class _Pair:
    """One learner-view card beside its shared card, with the lookups that the field checks need."""

    def __init__(self, shared: dict[str, Any], view: dict[str, Any], world: _World) -> None:
        self.shared, self.view, self.world = shared, view, world
        self.card_id = str(shared["card_id"])
        meaning = view.get("meaning") or {}
        self.senses = [s for s in (meaning, *(meaning.get("other_senses") or [])) if s]
        by_ws: dict[str, dict[str, Any]] = {}
        for sense in self.senses:
            ws = sense.get("canonical_sense_id")
            if ws and ws == (sense.get("sense_identity") or {}).get("sense_id"):
                by_ws[str(ws)] = sense
        self.by_ws = by_ws
        meanings = {
            a["subject"]["id"]: a["value"]
            for a in shared["assertions"]
            if a["status"] == "active" and a["field"] == "definition_uk" and a["subject"]["kind"] == "sense"
        }
        self.meanings: dict[str, dict[str, Any]] = meanings
        self.forms = {
            _form_key(f, f["display"])
            for table in view["forms"]["tables"]
            for row in table["rows"]
            for cell in row["cells"]
            for f in cell["forms"]
        }
        self.columns = {
            normalize_key(h.split(": ", 1)[1]) for t in view["forms"]["tables"] for h in t["headers"] if ": " in h
        }

    def sense(self, ws: str) -> dict[str, Any] | Verdict:
        """The learner-view meaning with this lasting identity, or why there is none."""
        meaning = self.meanings.get(ws)
        if meaning is None:
            return GAP, "sense_without_definition"
        if ws in self.by_ws:
            return self.by_ws[ws]
        if meaning.get("candidate_only"):
            return OMITTED, "candidate_sense"
        text = _norm(meaning["definition"])
        same_text = any(_norm(s["definition"]) == text for s in self.senses)
        return GAP, "sense_identity_dropped" if same_text else "sense_dropped"


class _World:
    """The facts that go beyond one card: what is published, under which address, and which spellings repeat."""

    def __init__(self, shared: dict[str, dict[str, Any]], site: dict[str, Any]) -> None:
        self.slugs = {card["card_id"]: card["slug"] for card in site["cards"]}
        self.linked = {(f["card_id"], f["target_card_id"]) for f in site.get("linked_forms") or []}
        words = {cid: normalize_key(card["key_at_creation"]["spelling"]) for cid, card in shared.items()}
        for card in shared.values():
            words |= {v["card_id"]: normalize_key(v["word"]) for v in _values(card, "linked_forms")}
        self.spellings = Counter(words.values())


def _values(card: dict[str, Any], field: str) -> list[Any]:
    return [a["value"] for a in card["assertions"] if a["status"] == "active" and a["field"] == field]


def _form_key(form: dict[str, Any], display: str) -> tuple[Any, ...]:
    row = form.get("vesum_form_id") or form.get("ulif_form_id") or form["plain"]
    return form["origin"], row, display, form.get("condition") or None


def _kept(ok: bool, code: str) -> Verdict:
    return (SURVIVED, "") if ok else (GAP, code)


def _from_header(value: Any) -> bool:
    return isinstance(value, dict) and (value.get("scope") == "header" or value.get("kind") == "dictionary_header")


def _spelling(pair: _Pair, _subject: str, value: Any) -> Verdict:
    return _kept(pair.view["headword"] == value, "spelling_dropped")


def _stress(pair: _Pair, _subject: str, value: Any) -> Verdict:
    wanted = {r["reading"] for r in value["readings"]} if isinstance(value, dict) else {value}
    return _kept(wanted <= {r["reading"] for r in pair.view["stress"]["readings"]}, "stress_reading_dropped")


def _pos(pair: _Pair, _subject: str, value: Any) -> Verdict:
    return _kept(pair.view["grammar"].get("pos") == value, "pos_dropped")


def _gender(pair: _Pair, _subject: str, value: Any) -> Verdict:
    return _kept(pair.view["grammar"].get("gender") == value["label"], "gender_dropped")


def _aspect(pair: _Pair, _subject: str, value: Any) -> Verdict:
    return _kept(pair.view["grammar"].get("aspect") == value["code"], "aspect_dropped")


def _label(pair: _Pair, _subject: str, value: Any) -> Verdict:
    if isinstance(value, str):
        labels = {entry["label"] for entry in pair.view["provenance"]["ulif_entries"]}
        return _kept(value in labels, "ulif_label_dropped")
    kind = pair.view.get("name_kind") or {}
    if "name_kind" in value:
        return _kept(kind.get("label") == value["name_kind"], "name_kind_dropped")
    note = {"label": kind.get("label") or "", "source": "", "note": value["name_note"], "note_source": ""}
    if "note" not in site_export._project_name_kind(note):
        return OMITTED, "name_note_repeated_or_misprinted"
    return _kept(kind.get("note") == value["name_note"], "name_note_dropped")


def _grammar(pair: _Pair, _subject: str, value: Any) -> list[Verdict]:
    if _from_header(value):
        return [(OMITTED, "dictionary_header")]
    shown = pair.view["grammar"]
    facts = {key for key in value if value[key]} - GRAMMAR_BOOKKEEPING
    lost = [
        (GAP, f"grammar_{key}_dropped" if key in shown else f"grammar_{key}_not_exported")
        for key in sorted(facts)
        if shown.get(key) != value[key]
    ]
    return lost or [(SURVIVED, "")]


def _paradigm(pair: _Pair, _subject: str, value: Any) -> Verdict:
    if pair.view["forms"]["profile"] in ("invariable", "indeclinable"):
        same = all(normalize_key(f["plain"]) == normalize_key(pair.view["headword"]) for f in value["forms"])
        return _kept(same, "form_dropped")
    return _kept({_form_key(f, _form_display(f)) for f in value["forms"]} <= pair.forms, "form_dropped")


def _linked_form(pair: _Pair, _subject: str, value: Any) -> Verdict:
    if (value["card_id"], pair.card_id) in pair.world.linked:
        return SURVIVED, ""
    if pair.world.spellings[normalize_key(value["word"])] > 1:
        return GAP, "linked_form_dropped"
    return OMITTED, "linked_form_with_a_spelling_of_its_own"


def _definition(pair: _Pair, subject: str, value: Any) -> list[Verdict]:
    if value.get("kind") == "dictionary_redirect":
        return [(OMITTED, "dictionary_redirect")]
    sense = pair.sense(subject)
    if isinstance(sense, tuple):
        return [sense]
    lost = []
    if _norm(sense["definition"]) != _norm(value["definition"]):
        lost.append((GAP, "definition_changed"))
    if sense["sense_identity"].get("parent_sense_id") != value.get("parent_sense_id"):
        lost.append((GAP, "parent_identity_dropped"))
    for key, mark in NUMBER_MARKS.items():
        if value.get(key) and mark not in sense["qualifier"]:
            lost.append((GAP, f"{key}_not_shown"))
    chosen = bool(value.get("selected_for_a1"))
    pointed = {m["definition_sha256"] for m in (value.get("cross_reference") or {}).get("meanings") or []}
    if chosen and not pointed <= {ref["definition_sha256"] for ref in sense.get("references") or []}:
        lost.append((GAP, "pointed_meaning_dropped"))
    if lost:
        return lost
    # Where another meaning points to a word, the page prints the pointer and not the meaning of that word.
    return [(SURVIVED, ""), *([(OMITTED, "pointed_meaning_of_another_meaning")] if pointed and not chosen else [])]


def _qualifier(pair: _Pair, subject: str, value: Any) -> Verdict:
    if _from_header(value):
        return OMITTED, "dictionary_header"
    sense = pair.sense(subject)
    if isinstance(sense, tuple):
        return sense
    shown = _norm(sense["qualifier"])
    if isinstance(value, str):
        return _kept(shown == _norm(value), "label_dropped")
    return _kept(all(_norm(label) in shown for label in value), "label_dropped")


def _example(pair: _Pair, subject: str, value: Any) -> Verdict:
    if not pair.meanings.get(subject, {}).get("selected_for_a1"):
        return OMITTED, "example_of_another_meaning"
    text = display_text(value["text"])
    shown = [ex for ex in pair.view.get("examples") or [] if ex["text"] == text]
    if not shown:
        return GAP, "example_dropped"
    if not any(ex.get("canonical_sense_id") == subject for ex in shown):
        return GAP, "sense_identity_dropped"
    return _kept(value["attribution"] in {ex.get("attribution") for ex in shown}, "attribution_dropped")


def _government(pair: _Pair, subject: str, value: Any) -> Verdict:
    if _from_header(value):
        return OMITTED, "dictionary_header"
    if not pair.meanings.get(subject, {}).get("selected_for_a1"):
        return OMITTED, "government_of_another_meaning"
    frame = (value.get("reading") or value["frame"]).strip().rstrip(".")
    shown = pair.view["meaning"].get("government") or ""
    return _kept(bool(re.search(rf"(?<![\w-]){re.escape(frame)}(?![\w-])", shown)), "government_dropped")


def _aspect_pair(pair: _Pair, _subject: str, value: Any) -> Verdict:
    if not pair.view["grammar"].get("aspect"):
        return GAP, "aspect_dropped"
    verbs = {value["imperf"], value["perf"]} if value.get("kind") == "shared_aspect_pair" else {value["lemma"]}
    return _kept({normalize_key(v) for v in verbs} <= pair.columns, "aspect_partner_dropped")


def _idiom(pair: _Pair, _subject: str, value: Any) -> Verdict:
    return _kept(value["key"] in {i["key"] for i in pair.view.get("idioms") or []}, "idiom_dropped")


def _pointed_word(pair: _Pair, subject: str, value: Any) -> Verdict:
    sense = pair.sense(subject)
    if isinstance(sense, tuple):
        return sense
    # The definition prints the word with its stress mark, the shared card names it without.
    return _kept(normalize_key(value["target"]) in normalize_key(sense["definition"]), "pointed_word_dropped")


CHECKS: dict[str, Callable[[_Pair, str, Any], Verdict | list[Verdict]]] = {
    "spelling": _spelling, "stress": _stress, "pos": _pos, "grammatical_label": _label, "gender": _gender,
    "aspect": _aspect, "grammar": _grammar, "paradigm": _paradigm, "linked_forms": _linked_form,
    "definition_uk": _definition, "sense_label": _qualifier, "examples": _example, "government": _government,
    "aspect_pair": _aspect_pair, "idioms": _idiom, "style": _qualifier, "register": _qualifier,
    "regional": _qualifier, "job_names": _pointed_word, "diminutives": _pointed_word,
}  # fmt: skip


def _homograph(pair: _Pair, link: dict[str, Any]) -> Verdict:
    other = next(e["id"] for e in link["endpoints"] if e["id"] != pair.card_id)
    if other not in pair.world.slugs:
        return OMITTED, "homonym_without_a_finished_card"
    return _kept(pair.world.slugs[other] == pair.view["slug"], "homonym_on_another_page")


def _stated_once(refs: list[str], links: dict[str, Any], assertions: dict[str, Any]) -> list[str]:
    """Each value once: a link that only repeats one of these assertions (an aspect pair) is no second value."""
    out = []
    for ref in refs:
        if ref in links and links[ref]["type"] != "homograph_of":
            ref = next(aid for aid in links[ref]["assertion_ids"] if aid in assertions)
        out.append(ref)
    return list(dict.fromkeys(out))


def _classify_value(
    pair: _Pair, field: str, subject: str, ref: str, assertions: dict[str, Any], links: dict[str, Any]
) -> list[Verdict]:
    """What became of one value that the shared card holds. The first cause is the one of the value."""
    disposition = disposition_of(field)
    if disposition == OMITTED:
        return [(OMITTED, f"{field}_withheld_from_learners")]
    if disposition == NOT_EXPORTED:
        return [(GAP, f"{field}_not_yet_exported")]
    if ref in links:
        return [_homograph(pair, links[ref])]
    found = CHECKS[field](pair, subject, assertions[ref]["value"])
    return found if isinstance(found, list) else [found]


def classify_card(shared: dict[str, Any], view: dict[str, Any], world: _World) -> list[dict[str, Any]]:
    """One row for every field outcome of the shared card: its root cause and the codes that explain it."""
    pair = _Pair(shared, view, world)
    assertions = {a["assertion_id"]: a for a in shared["assertions"] if a["status"] == "active"}
    links = {link["link_id"]: link for link in shared["links"]}
    rows = []
    for outcome in shared["field_outcomes"]:
        field, subject = outcome["field"], outcome["subject"]
        row = {"card_id": pair.card_id, "subject": subject, "field": field, "group": GROUP_OF[field]}
        if "reason" in outcome:
            cause, stage, found = REASON_CAUSE[outcome["reason"]], "source_to_shared", []
            row["codes"] = [(cause, outcome["reason"])]
        else:
            stage = "shared_to_learner"
            refs = _stated_once(outcome["evidence_refs"], links, assertions)
            found = [_classify_value(pair, field, subject, ref, assertions, links) for ref in refs]
            causes = {value[0][0] for value in found}
            # One lost value is a loss of the field, and one shown value is enough to call the rest a choice.
            cause = next(c for c in (GAP, SURVIVED, OMITTED) if c in causes)
            row["codes"] = sorted({verdict for value in found for verdict in value if verdict[1]})
        rows.append(
            {**row, "root_cause": cause, "stage": stage, "values": dict(Counter(value[0][0] for value in found))}
        )
    return rows


def _denominators(cards: Iterable[dict[str, Any]]) -> dict[str, int]:
    """Five different things, each counted on its own."""
    cards = list(cards)
    spellings = Counter(normalize_key(card["key_at_creation"]["spelling"]) for card in cards)
    return {
        "unique_lemmas": len(spellings),
        "homonyms": sum(n for n in spellings.values() if n > 1),
        "linked_forms": len({v["card_id"] for card in cards for v in _values(card, "linked_forms")}),
        "senses": len({s["sense_id"] for card in cards for s in card["senses"] if s["state"] == "active"}),
        "senses_without_lasting_id": sum(
            a["field"] == "definition_uk" and a["subject"]["kind"] == "card" and "local_sense_id" in a["value"]
            for card in cards
            for a in card["assertions"]
            if a["status"] == "active"
        ),
    }


def _withheld(cards: Iterable[dict[str, Any]]) -> dict[str, Counter[str]]:
    """Values that the shared card keeps but does not vouch for, by field and reason."""
    out: dict[str, Counter[str]] = defaultdict(Counter)
    for card in cards:
        for a in card["assertions"]:
            mapping = a.get("mapping") or {}
            if a["status"] == "active" and mapping.get("confidence", "high") not in ("high", "medium"):
                out[GROUP_OF[a["field"]]][_code(str(mapping.get("note") or ""))] += 1
    return out


def _source_versions(cards: Iterable[dict[str, Any]]) -> dict[str, list[str]]:
    """The pinned inputs that the shared cards themselves name."""
    out: dict[str, set[str]] = defaultdict(set)
    for card in cards:
        inputs = card["build"]["inputs"]
        out["sources"].add(inputs["S"]["consumed"]["ref"])
        out["vesum_sha256"].add(inputs["V"]["vesum"]["content_sha256"])
        out["shared_card_rules"].add(card["build"]["rules_version"])
        out["idioms"] |= {a["snapshot_id"] for a in card["assertions"] if a["field"] == "idioms" and "snapshot_id" in a}
    return {key: sorted(values) for key, values in sorted(out.items())}


def compare(shared_cards: list[dict[str, Any]], site: dict[str, Any]) -> dict[str, Any]:
    """Compare every published learner card with its shared card and report counts by field and root cause."""
    shared = {card["card_id"]: card for card in shared_cards}
    views = {card["card_id"]: card for card in site["cards"]}
    require(site.get("schema") == site_export.SITE_CARDS_SCHEMA, "site_cards_schema_mismatch")
    require(bool(shared) and len(shared) == len(shared_cards), "shared_cards_missing_or_repeated")
    require(bool(views) and len(views) == len(site["cards"]), "site_cards_missing_or_repeated")
    orphans = sorted(set(views) - set(shared))
    require(not orphans, f"learner_card_without_shared_card:{len(orphans)}:{','.join(orphans[:3])}")
    for card in shared_cards:
        validate_outcomes(card)
    for cid, view in views.items():
        link = f"meaning_form_link_sha256:{view['provenance']['meaning_form_link_sha256']}"
        require(link in shared[cid]["identity"]["notes"], f"inputs_from_different_builds:{cid}")

    world = _World(shared, site)
    published = [shared[cid] for cid in sorted(views)]
    rows = [row for card in published for row in classify_card(card, views[card["card_id"]], world)]
    withheld = _withheld(published)
    fields: dict[str, Any] = {}
    for group, entry in FIELD_DISPOSITIONS.items():
        mine = [row for row in rows if row["group"] == group]
        everywhere = [o for card in shared_cards for o in card["field_outcomes"] if GROUP_OF[o["field"]] == group]
        codes: dict[str, Counter[str]] = defaultdict(Counter)
        for row in mine:
            for cause, code in row["codes"]:
                codes[cause][code] += 1
        lost = [row for row in mine if row["root_cause"] == GAP and row["stage"] == "shared_to_learner"]
        fields[group] = {
            "disposition": entry["disposition"],
            "members": {name: disposition_of(name) for name in FIELD_GROUPS[group]},
            "outcomes": {cause: sum(row["root_cause"] == cause for row in mine) for cause in ROOT_CAUSES},
            "values": dict(sum((Counter(row["values"]) for row in mine), Counter())),
            "codes": {cause: dict(counter) for cause, counter in codes.items()},
            "extraction_gap_by_stage": {
                "source_to_shared": sum(row["root_cause"] == GAP for row in mine) - len(lost),
                "shared_to_learner": len(lost),
            },
            "cards_with_a_value": {
                "shared": len({row["card_id"] for row in mine if row["values"]}),
                "learner_view": len({row["card_id"] for row in mine if row["values"].get(SURVIVED)}),
            },
            "cards_lost_on_the_way_to_learners": sorted({row["card_id"] for row in lost})[:5],
            "values_held_back_on_the_shared_card": dict(withheld.get(group, {})),
            "conflicts_in_all_shared_cards": sum(o.get("reason") == "sources_disagree" for o in everywhere),
        }

    refused = {row["card_id"]: _code(row["reason"]) for row in site.get("refused") or []}
    unpublished: Counter[str] = Counter()
    for cid in sorted(set(shared) - set(views)):
        notes = [n for n in shared[cid]["identity"]["notes"] if n.startswith(("hold:", "blocker:"))]
        unpublished.update({_code(n) for n in notes} or {refused.get(cid, "no_committed_decision")})
    return {
        "schema": REPORT_SCHEMA,
        "source_versions": _source_versions(shared_cards),
        "denominators": {
            "shared_cards": len(shared),
            "published_cards": len(views),
            "all_shared": _denominators(shared_cards),
            "published": _denominators(published),
        },
        "unpublished_cards_by_reason": dict(unpublished),
        "root_causes": {cause: sum(row["root_cause"] == cause for row in rows) for cause in ROOT_CAUSES},
        "fields": fields,
    }


def load_shared(directory: Path) -> list[dict[str, Any]]:
    """Read every `*.jsonl` (one card a line) and `*.json` (one card) of the directory."""
    require(directory.is_dir(), "shared_dir_missing")
    cards: list[dict[str, Any]] = []
    for path in sorted(directory.iterdir()):
        if path.suffix == ".jsonl":
            cards += _load_jsonl_dicts(path)
        elif path.suffix == ".json":
            cards.append(_load_json_dict(path))
    return cards


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m scripts.atlas.learner_view_survival",
        description=(
            "Report which of the 27 lexical field groups survive from the shared word card to the A1 learner view.\n"
            "Use it on one pair of builds of the same commit; it builds nothing and decides nothing about publication."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  .venv/bin/python -m scripts.atlas.learner_view_survival --shared-dir $TMPDIR/shared "
            "--site-dir $TMPDIR/site\n"
            "  .venv/bin/python -m scripts.atlas.learner_view_survival --shared-dir $TMPDIR/shared "
            "--site-json $TMPDIR/site/a1-v9-word-cards.json --out $TMPDIR/survival.json\n\n"
            "Outputs: canonical JSON (counts, codes, hashes and card ids, no dictionary text) on stdout, or in --out. "
            "The inputs are only read.\n"
            "Exit codes: 0 report written, whatever it found; 2 refused input (stderr `refused: <reason>`) or usage "
            "error.\n"
            "Related: docs/atlas/word-cards/field-survival.md, scripts/atlas/a1_v9/shared_card.py (makes --shared-dir), "
            "`scripts.atlas.a1_v9 site-export` (makes --site-dir), #15285."
        ),
    )
    parser.add_argument(
        "--shared-dir",
        required=True,
        type=Path,
        help="directory of shared word cards: *.jsonl with one card a line, or *.json with one card (required)",
    )
    site = parser.add_mutually_exclusive_group(required=True)
    site.add_argument(
        "--site-dir", type=Path, help="directory that holds a1-v9-word-cards.json, e.g. site/src/data (no default)"
    )
    site.add_argument("--site-json", type=Path, help="the learner-view file itself, whatever its name (no default)")
    parser.add_argument(
        "--out", type=Path, default=None, help="file for the report, e.g. $TMPDIR/survival.json (default: stdout)"
    )
    args = parser.parse_args(argv)
    try:
        site_path = args.site_json or args.site_dir / Path(site_export.SITE_CARDS_FILE).name
        if args.out is not None:
            out = args.out.resolve()
            require(out != site_path.resolve() and out.parent != args.shared_dir.resolve(), "out_would_change_an_input")
        try:
            report = compare(load_shared(args.shared_dir), _load_json_dict(site_path))
        except Refusal:
            raise
        except MALFORMED_ERRORS as error:
            raise Refusal(f"malformed_input:{type(error).__name__}") from error
        report["learner_view_sha256"] = hashlib.sha256(site_path.read_bytes()).hexdigest()
        text = canonical(report) + "\n"
        if args.out is None:
            sys.stdout.write(text)
        else:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(text, encoding="utf-8")
        return 0
    except (Refusal, OSError) as refusal:
        print(f"refused: {refusal}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
