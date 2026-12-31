"""Give each exported A1 v9 card the idioms of its own ULIF entry (#14568).

Reads the build of `scripts.atlas.ulif_idioms` (`ulif_idioms.json`). A card takes only the links marked `card`
under the numbered ULIF entry that the card names, never by spelling. The idiom stands once in its own file;
every card of its words names it by key. A link that cannot be placed is counted under its reason and never
holds a card back.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from scripts.atlas.ulif_idioms.build import SCHEMA_VERSION as BUILD_SCHEMA
from scripts.atlas.ulif_idioms.clean import FRAZ_2003_SOURCE_ID, ULIF_SOURCE_ID
from scripts.atlas.ulif_idioms.extract import FormStresses, _fit, _idiom_words, _lower_stressed, _split_stress

from .preview import SOURCE_NAMES
from .sources import require

SITE_IDIOMS_SCHEMA = "a1-v9-site-idioms.v1"
SITE_IDIOMS_NAME = "a1-v9-word-idioms.json"
SOURCE_LABELS = {
    ULIF_SOURCE_ID: SOURCE_NAMES["ulif_dictua_entries"],
    FRAZ_2003_SOURCE_ID: "Словник фразеологізмів української мови (2003)",
}


def _coarse_marks(article: dict[str, Any]) -> set[str]:
    """Labels «вульгарне», «лайливе», «грубо» anywhere in the article, also beside one variant of the idiom.

    «вульг» and «лайл» occur only as labels. «грубо» is also a plain adverb, so it counts only where labels stand.
    """
    senses, text = article["senses"], article["clean_text"]
    labels = [article["headword_formula"], article["grammar_note"], *(s["grammar_note"] for s in senses)]
    labels += [variant.get("variant_headword") or "" for s in senses for variant in s["sub_variants"]]
    labels += re.findall(r"//\s*(грубо)\b", text)
    return {f"{mark}." for mark in re.findall(r"\b(вульг|лайл)\b", text)} | set(
        re.findall(r"\bгрубо\b", " ".join(labels))
    )


def _printed(text: str, end: str = "") -> str:
    """As the dictionaries print it: the store has two hyphens for a dash and cuts the full stop after a note."""
    return text.replace("--", "—") + end if text else ""


def _project_idiom(idiom: dict[str, Any]) -> dict[str, Any] | None:
    """One idiom for the page, or None when it has no meaning."""
    articles = [
        {
            "note": _printed(article["grammar_note"], "."),
            "senses": [
                {"number": s["number"], "note": _printed(s["grammar_note"], "."), "text": _printed(s["sense"])}
                for s in article["senses"]
                if s["sense"].strip()
            ],
        }
        for article in idiom["articles"]
    ]
    if not articles or not all(article["senses"] for article in articles):
        return None
    require(idiom["source_id"] in SOURCE_LABELS, f"idiom_source_unknown:{idiom['idiom_key']}")
    return {
        "text": idiom["display_name"],
        "articles": articles,
        "marks": sorted(set().union(*(_coarse_marks(article) for article in idiom["articles"]))),
        "source": idiom["source_id"],
    }


def _undecided_by_form(readers: Any, word: dict[str, Any]) -> set[str]:
    """Idioms whose forms fit another homonym as well, in an entry where other links speak against ULIF's choice.

    ULIF puts «свої́ хліба́» under хліб (печений) although only the other хліб has that stress. So its choice is
    no proof for «свій хліб» either, and a reader has to decide.
    """
    if not any(link["wait_reason"] == "several_entries" for link in word["idioms"]):
        return set()
    forms: dict[int, FormStresses] = defaultdict(lambda: defaultdict(set))
    for homonym, form in readers.sources.execute(
        "SELECT e.homonym_index, f.form_stressed FROM ulif_forms f "
        "JOIN ulif_dictua_entries e ON e.id = f.entry_id WHERE e.normalized_query = ?",
        (word["spelling"],),
    ):
        for part in _lower_stressed(form).split():
            plain, stressed = _split_stress(part)
            forms[homonym][plain].add(stressed)
    own = forms.pop(word["homonym_index"], {})
    words = {link["idiom_key"]: _idiom_words(link["display_name"]) for link in word["idioms"]}
    return {
        key for key, found in words.items() if max(_fit(found, f) for f in [{}, *forms.values()]) >= _fit(found, own)
    }


def attach_idioms(cards: list[dict[str, Any]], readers: Any, build_path: Path) -> dict[str, Any]:
    """Set `idioms` on every card that has some and return the document that holds each idiom once."""
    require(build_path.is_file(), f"idioms_build_missing:{build_path.name}")
    raw = build_path.read_bytes()
    build = json.loads(raw)
    require(build.get("schema_version") == BUILD_SCHEMA, "idioms_build_schema_mismatch")

    entry_of: dict[int, tuple[str, str]] = {}
    for entry_id in {entry["ulif_entry_id"] for card in cards for entry in card["provenance"]["ulif_entries"]}:
        row = readers.sources.execute(
            "SELECT normalized_query, homonym_index, canonical_headword, grammatical_label, sense_gloss "
            "FROM ulif_dictua_entries WHERE id = ?",
            (entry_id,),
        ).fetchone()
        require(row is not None, f"idioms_ulif_entry_missing:{entry_id}")
        key = f"{row[0]}#{row[1]}"
        word = build["words"].get(key)
        # A renumbered homonym would silently hand its idioms to the other word.
        printed = word and (word["canonical_headword"], word["grammatical_label"], word["sense_gloss"])
        require(not word or printed == tuple(row[2:]), f"idioms_build_stale:{key}")
        entry_of[entry_id] = (row[0], key)

    owned = {key for _spelling, key in entry_of.values()}
    placed: dict[str, list[str]] = defaultdict(list)
    idioms: dict[str, dict[str, Any]] = {}
    waiting: Counter[str] = Counter()
    spellings = sorted({spelling for spelling, _key in entry_of.values()})
    for key in (key for spelling in spellings for key in build["words_by_spelling"].get(spelling, [])):
        word = build["words"][key]
        undecided = _undecided_by_form(readers, word) if key in owned else set()
        for link in word["idioms"]:
            idiom_key = link["idiom_key"]
            record = _project_idiom(build["idioms"][idiom_key])
            if key not in owned:
                reason = "entry_has_no_card"
            elif link["place"] != "card":
                reason = str(link["wait_reason"])
            elif record is None:
                reason = "no_meaning"
            elif idiom_key in undecided:
                reason = "homonym_undecided"
            else:
                idioms[idiom_key] = record
                placed[key].append(idiom_key)
                continue
            waiting[reason] += 1

    for card in cards:
        # The build lists the idioms of an entry by how often our texts use them.
        entries = [entry_of[entry["ulif_entry_id"]][1] for entry in card["provenance"]["ulif_entries"]]
        if links := {idiom_key: key for key in entries for idiom_key in placed.get(key, [])}:
            card["idioms"] = [{"key": idiom_key, "entry": key} for idiom_key, key in links.items()]
    return {
        "schema": SITE_IDIOMS_SCHEMA,
        "build": {"schema": BUILD_SCHEMA, "sha256": hashlib.sha256(raw).hexdigest()},
        "sources": {
            source: {"label": label, "citation": build["sources"][source]} for source, label in SOURCE_LABELS.items()
        },
        "counts": {
            "cards_with_idioms": sum("idioms" in card for card in cards),
            "links_placed": sum(map(len, placed.values())),
            "links_waiting": dict(sorted(waiting.items())),
        },
        "idioms": idioms,
    }
