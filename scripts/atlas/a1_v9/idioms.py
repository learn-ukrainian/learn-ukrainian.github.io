"""Give each exported A1 v9 card the idioms of its own ULIF entry (#14568).

Reads the build of `scripts.atlas.ulif_idioms` (`ulif_idioms.json`). A card takes only the links marked `card`
under the numbered ULIF entry that the card names, never by spelling. All variants with one dictionary article are
one idiom. It stands once in its own file; every card of its words names it by key. A link that cannot be placed is
counted under its reason and never holds a card back.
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
from .sources import Refusal, require

SITE_IDIOMS_SCHEMA = "a1-v9-site-idioms.v1"
SITE_IDIOMS_NAME = "a1-v9-word-idioms.json"
SOURCE_LABELS = {
    ULIF_SOURCE_ID: SOURCE_NAMES["ulif_dictua_entries"],
    FRAZ_2003_SOURCE_ID: "Словник фразеологізмів української мови (2003)",
}
# The dictionaries begin a meaning with a capital letter: «Дуже швидко», «[Не] підходити один одному».
MEANING_START = re.compile(r"\[?[А-ЯІЇЄҐ]")
# An example that the build left inside a meaning: quotation marks, two full stops, speech after a dash, a speaker
# «[Саня:]», an author «(Леся Українка)», or a sentence that follows without a space.
QUOTATION = re.compile(
    r"[“”„]|\.\.|[.!?…,]\s?[—–]|^[—–]|\[[^\]]*:\]|\([А-ЯІЇЄҐ][^()]*\)|[а-яіїєґ\u0301][.!?…][А-ЯІЇЄҐ]"
)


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


def _senses(article: dict[str, Any]) -> list[dict[str, Any]]:
    return [sense for sense in article["senses"] if sense["sense"].strip()]


def _withheld(idiom: dict[str, Any]) -> str | None:
    """Why the meaning may not be printed: there is none, or the build cut it wrongly out of the article."""
    articles = [_senses(article) for article in idiom["articles"]]
    if not articles or not all(articles):
        return "no_meaning"
    for senses in articles:
        lone_number = len(senses) == 1 and senses[0]["number"] is not None
        if lone_number or any(not MEANING_START.match(s["sense"]) or QUOTATION.search(s["sense"]) for s in senses):
            return "meaning_damaged"
    return None


def _record_id(idiom: dict[str, Any]) -> str:
    """Variants are one idiom only when the same source gives them the identical article."""
    article = json.dumps([idiom["source_id"], *(a["clean_text"] for a in idiom["articles"])], ensure_ascii=False)
    return hashlib.sha256(article.encode()).hexdigest()[:16]


def _project_article(idiom: dict[str, Any]) -> dict[str, Any]:
    """What the page prints of the article that all variants of an idiom share."""
    require(idiom["source_id"] in SOURCE_LABELS, f"idiom_source_unknown:{idiom['idiom_key']}")
    return {
        "articles": [
            {
                "note": _printed(article["grammar_note"], "."),
                "senses": [
                    {"number": s["number"], "note": _printed(s["grammar_note"], "."), "text": _printed(s["sense"])}
                    for s in _senses(article)
                ],
            }
            for article in idiom["articles"]
        ],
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


def collect_idioms(entry_ids: set[int], readers: Any, build_path: Path) -> dict[str, Any]:
    """Collect placed and waiting idiom links for a set of ULIF entry ids without dropping per-entry wait reasons."""
    require(build_path.is_file(), f"idioms_build_missing:{build_path.name}")
    loc = ["file"]
    try:
        return _collect_idioms_body(entry_ids, readers, build_path, loc)
    except Refusal:
        raise
    except (OSError, TypeError, AttributeError, KeyError, IndexError, ValueError) as exc:
        raise Refusal(f"malformed_input:{build_path.name}:{loc[0]}") from exc


def _collect_idioms_body(entry_ids: set[int], readers: Any, build_path: Path, loc: list[str]) -> dict[str, Any]:
    raw = build_path.read_bytes()
    build = json.loads(raw.decode("utf-8"))
    require(build.get("schema_version") == BUILD_SCHEMA, "idioms_build_schema_mismatch")

    entry_of: dict[int, tuple[str, str]] = {}
    for entry_id in sorted(entry_ids):
        loc[0] = f"entry:{entry_id}"
        row = readers.sources.execute(
            "SELECT normalized_query, homonym_index, canonical_headword, grammatical_label, sense_gloss "
            "FROM ulif_dictua_entries WHERE id = ?",
            (entry_id,),
        ).fetchone()
        require(row is not None, f"idioms_ulif_entry_missing:{entry_id}")
        key = f"{row[0]}#{row[1]}"
        loc[0] = key
        word = build["words"].get(key)
        # A renumbered homonym would silently hand its idioms to the other word.
        if word is not None:
            printed = (word["canonical_headword"], word["grammatical_label"], word["sense_gloss"])
            require(printed == tuple(row[2:]), f"idioms_build_stale:{key}")
        entry_of[entry_id] = (row[0], key)

    owned = {key for _spelling, key in entry_of.values()}
    placed: dict[str, list[str]] = defaultdict(list)
    waiting_by_entry: dict[str, list[dict[str, Any]]] = defaultdict(list)
    idioms: dict[str, dict[str, Any]] = {}
    variants: dict[str, dict[str, dict[str, Any]]] = defaultdict(dict)
    waiting: Counter[str] = Counter()
    spellings = sorted({spelling for spelling, _key in entry_of.values()})
    for spelling in spellings:
        loc[0] = spelling
        keys = build["words_by_spelling"].get(spelling, [])
        if not isinstance(keys, list):
            raise TypeError(f"words_by_spelling[{spelling}]: expected list")
        for key in keys:
            loc[0] = str(key)
            word = build["words"][key]
            if not isinstance(word["idioms"], list):
                raise TypeError(f"word[{key}].idioms: expected list")
            undecided = _undecided_by_form(readers, word) if key in owned else set()
            for link in word["idioms"]:
                idiom_key = link["idiom_key"]
                loc[0] = f"{key}:{idiom_key}"
                idiom = build["idioms"][idiom_key]
                if key not in owned:
                    reason = "entry_has_no_card"
                elif link["place"] != "card":
                    reason = str(link["wait_reason"])
                elif withheld := _withheld(idiom):
                    reason = withheld
                elif idiom_key in undecided:
                    reason = "homonym_undecided"
                else:
                    record_id = _record_id(idiom)
                    if record_id not in idioms:
                        idioms[record_id] = _project_article(idiom)
                    variant = {"text": idiom["display_name"], "entries": [], "uses": idiom["corpus_chunks"]}
                    variants[record_id].setdefault(idiom_key, variant)["entries"].append(key)
                    placed[key].append(record_id)
                    continue
                waiting[reason] += 1
                if key in owned:
                    waiting_by_entry[key].append({
                        "entry": key, "idiom_key": idiom_key, "display_name": idiom["display_name"],
                        "source": idiom["source_id"], "wait_reason": reason,
                    })

    loc[0] = "sources"
    for record_id, record in idioms.items():
        by_use = sorted(variants[record_id].values(), key=lambda variant: (-variant.pop("uses"), variant["text"]))
        record["variants"] = by_use
    return {
        "build_sha256": hashlib.sha256(raw).hexdigest(),
        "sources": {source: {"label": label, "citation": build["sources"][source]} for source, label in SOURCE_LABELS.items()},
        "entry_of": entry_of, "placed": dict(placed), "waiting_by_entry": dict(waiting_by_entry),
        "waiting": waiting, "idioms": idioms, "variants": variants,
    }


def attach_idioms(cards: list[dict[str, Any]], readers: Any, build_path: Path) -> dict[str, Any]:
    """Set `idioms` on every card that has some and return the document that holds each idiom once."""
    entry_ids = {entry["ulif_entry_id"] for card in cards for entry in card["provenance"]["ulif_entries"]}
    collected = collect_idioms(entry_ids, readers, build_path)
    entry_of, placed = collected["entry_of"], collected["placed"]
    for card in cards:
        # The build lists the variants of an entry by how often our texts use them, so the first one ranks the idiom.
        entries = [entry_of[entry["ulif_entry_id"]][1] for entry in card["provenance"]["ulif_entries"]]
        if links := {record_id: key for key in entries for record_id in placed.get(key, [])}:
            card["idioms"] = [{"key": record_id, "entry": key} for record_id, key in links.items()]
    return {
        "schema": SITE_IDIOMS_SCHEMA,
        "build": {"schema": BUILD_SCHEMA, "sha256": collected["build_sha256"]},
        "sources": collected["sources"],
        "counts": {
            "cards_with_idioms": sum("idioms" in card for card in cards),
            "links_placed": sum(map(len, placed.values())),
            "links_waiting": dict(sorted(collected["waiting"].items())),
            "idioms": len(collected["idioms"]),
            "variants": sum(map(len, collected["variants"].values())),
        },
        "idioms": collected["idioms"],
    }
