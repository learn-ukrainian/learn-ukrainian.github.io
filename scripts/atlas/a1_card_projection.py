"""Build and replay the host-only A1 word-card preview and parity ledger."""

import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
from collections import Counter, defaultdict
from contextlib import ExitStack, suppress
from dataclasses import asdict, dataclass
from html import escape
from pathlib import Path
from typing import Literal
from urllib.parse import quote

import yaml
from lu_machinery.storage.topology import store_data_dir

from scripts.atlas import a1_card_examples as examples
from scripts.atlas import word_card_assembly as assembly
from scripts.atlas import word_card_assertion_check as checker
from scripts.atlas import word_card_foundation as foundation
from scripts.atlas import word_card_meanings as meanings
from scripts.atlas import word_card_sources as src
from scripts.atlas.a1_card_capture import _entry_candidates, _group_text, _paradigm, _tag_list
from scripts.atlas.a1_card_receipts import Refusal, canonical, digest
from scripts.atlas.allocate_pilot_identities import is_proper_name, label_pos
from scripts.atlas.atlas_db import ENRICHMENT_SECTIONS
from scripts.lexicon.enrich_manifest import _slovnyk_ukreng_glosses
from scripts.lexicon.runner.ulif_dictua_parse import (
    normalize_ulif_spelling,
    parse_ulif_relation_groups,
)
from scripts.rag.word_identity import normalize_evidence_form
from scripts.wiki.sources_db import _fold_dict_key
from scripts.wiki.sum20_mirror import MIRROR_ATTRIBUTION_LABEL, MIRROR_ONLY, MIRROR_SOURCE_ID
from scripts.wiki.sum20_official import Sum20ParseError, parse_sum20_article

OWNER = "codex-atlas"
# things-have-gender lesson plan: recycled W-216 at line 82, L3 vocabulary
# at lines 376–396, and L4 vocabulary at lines 540–556. Use the nominative
# citation tag for each sense (W-216 takes its tag from the word evidence).
PILOT_CITATION_TAGS = {
    "W-013": "adj:m:v_naz:pron:pos",
    "W-014": "adj:m:v_naz:pron:pos",
    "W-015": "adj:m:v_naz:pron:pos",
    "W-211": "noun:inanim:m:v_naz",
    "W-216": "noun:inanim:m:v_naz",
    "W-230": "noun:inanim:m:v_naz",
    "W-232": "adj:m:v_naz:nv:pron:pos",
    "W-262": "noun:inanim:m:v_naz",
    "W-278": "adj:m:v_naz:nv:pron:pos",
}
GROUPS = ("synonyms", "antonyms", "phraseology")
REQUIRED = ("stress", "pos", "paradigm", "definition_uk", "gloss_en", "cefr", "examples")
VTS = "vts_busel_slovnyk_me"
VTS_NOT_CAPTURED = "ВТС not captured"
REGISTER_LABEL = object()
GAP_SOURCES = {
    "stress": ("ulif", "vesum", "sum20", MIRROR_SOURCE_ID),
    "pos": ("vesum",),
    "gender": ("vesum",),
    "aspect": ("vesum",),
    "paradigm": ("vesum", "ulif"),
    "definition_uk": ("sum20", MIRROR_SOURCE_ID, VTS),
    "gloss_en": ("dmklinger", "slovnyk_me"),
    "cefr": ("puls",),
    "examples": examples.SOURCES,
}
# These VESUM tags name displayed forms outside the core inflection
# signature. Do not use them to match a VESUM entry to a ULIF homonym.
VESUM_EXTRA_SLOTS = {"verb": {"impers"}, "adv": {"compc", "comps"}}
# Правопис 2019 § 158, Примітка 3 д): no comma before a як phrase meaning
# "у ролі кого, у функції чого". Mirror senses printing "Уживається, як …"
# carry that excluded comma.
MIRROR_ROLE_AS_COMMA = re.compile(r"\b[Уу]живається, як ")
UKRAINIAN_VOWELS = frozenset("аеєиіїоуюя")
UKRAINIAN_SINGLE_WORD = re.compile(r"^[а-яґєії'ʼ’]+$")


def is_monosyllabic(lemma: str) -> bool:
    """Return True when a non-acronym single-word Ukrainian lemma has one vowel letter."""
    raw = src.unstressed(lemma)
    if len(raw) > 1 and raw.isupper():
        return False
    plain = raw.casefold()
    return (bool(UKRAINIAN_SINGLE_WORD.fullmatch(plain))
            and sum(ch in UKRAINIAN_VOWELS for ch in plain) == 1)


@dataclass(frozen=True)
class EntryValue:
    field: str
    source_id: str
    source_label: str
    locator: str
    value: str | dict | list
    scope: Literal["entry", "source_sense", "source_group", "slot", "context"] = "entry"
    source_key: str | None = None


def bound_ulif(homonyms, vesum_entries, target):
    """Reuse the authenticated paradigm matcher, including unknown competitors."""
    winners = []
    for entry_id, candidate in homonyms.items():
        if target not in (candidate["candidates"] or ()):
            continue
        competing = {
            other_id: other for other_id, other in homonyms.items()
            if other["candidates"] is None or set(other["candidates"]).intersection(candidate["candidates"])
        }
        matches = {key: vesum_entries[key] for key in candidate["candidates"]}
        result = src.match_identity(entry_id, competing, matches)
        if result["confidence"] == "high" and result["vesum_entry"] == target:
            winners.append(entry_id)
    return winners[0] if len(winners) == 1 else None


def ulif_candidates(sources, lemma, vesum_rows):
    rows = sources.sources.execute(
        "SELECT * FROM ulif_dictua_entries WHERE normalized_query=? ORDER BY homonym_index,id",
        (normalize_ulif_spelling(lemma),),
    )
    out = {}
    observed = list(map(dict, rows))
    sources._use(f"projection:ulif_entries:{lemma}", observed)
    for row in observed:
        head = row["canonical_headword"]
        raw, forms, reason, replay = {}, None, "unverified_entry_identity", None
        if row["status"] == "ok" and row["homonym_checked"] == 1:
            try:
                raw_ref = row["raw_response_ref"]
                if not isinstance(raw_ref, str):
                    raise ValueError("invalid_ulif_raw_reference")
                raw = json.loads(sources._raw(raw_ref.removeprefix("sha256:"), "ulif:entry"))
                if not isinstance(raw, dict) or not isinstance(raw.get("paradigm"), str):
                    raise ValueError("invalid_ulif_raw_manifest")
                page = raw["paradigm"].removeprefix("sha256:")
                parsed = sources.parse_ulif_page(page, row["homonym_index"], "ulif:paradigm", strict_utf8=True)
                forms = sources.forms(row["id"])
                if any(parsed[key] != row[key] for key in ("canonical_headword", "grammatical_label", "sense_gloss")):
                    forms, reason = None, "ulif_raw_identity_mismatch"
                else:
                    replay = parsed
                    reason = sources.forms_status(row["id"]) or sources.forms_failed(row["id"])
                    if reason == "stale_source_snapshot":
                        stored = list(map(dict, sources.sources.execute(
                            "SELECT * FROM ulif_forms WHERE entry_id=? ORDER BY id", (row["id"],),
                        )))
                        if (all(form["source_page_sha256"] == page
                                and form["parser_version"] == src.FORMS_PARSER_VERSION for form in stored)
                                and list(map(src._comparable, stored)) == list(map(src._comparable, parsed["forms"]))):
                            forms, reason = stored, None
            except (src.SourceAuthenticityError, KeyError, ValueError):
                replay, reason = None, "ulif_raw_capture_unavailable"
        # Only the raw replay can show that the entry is lemma-only and
        # explicitly invariable.
        invariable = bool(replay and replay["is_invariable"] and len(replay["forms"]) == 1
                          and replay["forms"][0]["is_lemma"])
        # An authenticated competitor for another spelling or class cannot
        # steal a match. An empty or unverified head can.
        candidates = (_entry_candidates(row, vesum_rows, lemma, a1_classes=True, invariable=invariable)
                      if src.unstressed(head) == lemma
                      else [] if head and src.unstressed(head).casefold() == lemma.casefold() else None)
        if reason and not candidates:
            candidates = None
        paradigm = None
        if forms and reason is None and candidates is not None:
            paradigm = src.ulif_paradigm(forms, pronoun=row["grammatical_label"].startswith("займенник"),
                                         numeral=row["grammatical_label"] == "числівник кількісний")
        out[row["id"]] = {
            "row": row, "head": head, "aspect": assembly.parse_aspect(row["grammatical_label"]),
            "paradigm": paradigm, "forms": forms, "raw": raw, "candidates": candidates, "replay": replay,
            "reason": reason or (None if paradigm is not None else "ulif_paradigm_missing"),
        }
    return out


def _replayed_headword_ok(entry):
    """Prove the stored headword directly from the authenticated raw HTML replay."""
    replay = entry.get("replay")
    head = entry.get("head")
    if replay is None or not isinstance(head, str) or not head:
        return False
    return (replay.get("canonical_headword") == head
            and [form["form_stressed"] for form in replay.get("forms", ()) if form.get("is_lemma")] == [head])


def anchored_entry(homonyms, anchor, lemma):
    """Return the card's frozen ULIF entry ID when a raw replay proves its stressed head.

    Every frozen column must equal the live row, including the article and raw
    manifest digests. The replayed article must give the same digest and one
    lemma row with that exact, case-sensitive and explicitly stressed head.
    """
    if anchor is None or anchor["id"] not in homonyms:
        return None
    live = homonyms[anchor["id"]]
    replay, head = live["replay"], anchor["canonical_headword"]
    if (any(live["row"].get(key) != value for key, value in anchor.items()) or replay is None
            or replay["content_sha256"] != anchor["content_sha256"] or replay["canonical_headword"] != head
            or src.ACUTE not in head or src.unstressed(head) != lemma
            or [form["form_stressed"] for form in replay["forms"] if form["is_lemma"]] != [head]):
        return None
    return anchor["id"]


def headword_ulif_stress(homonyms, target, lemma, vesum_stress, foreign_ulif, *, anchor_id=None):
    """Resolve headword stress from the card's frozen ULIF anchor or matching-POS ULIF entries.

    Whole-paradigm equality with VESUM is not required for headword stress.
    Paradigm-form stress keeps its existing stricter ``bound_ulif`` rule.
    Every branch fails closed on any unauthenticated competitor, and two
    matching-POS ULIF homonyms with different stresses stay held.
    """
    if not homonyms:
        return None, "capture_absent", ()
    unauthenticated = [uid for uid, entry in homonyms.items() if not _replayed_headword_ok(entry)]
    if unauthenticated:
        return None, "ulif_competitor_unauthenticated", tuple(unauthenticated)
    if anchor_id is not None:
        head = homonyms[anchor_id]["head"]
        if vesum_stress and not vesum_stress.intersection(
            reading.casefold() for reading in src.stress_forms(head)
        ):
            return None, "frozen_entry_stress_conflicts_with_vesum", (anchor_id,)
        if src.ACUTE not in head:
            return None, "bound_headword_has_no_explicit_stress", (anchor_id,)
        return (head, f"ulif_dictua_entries:{anchor_id}/canonical_headword"), None, ()
    if target is None:
        return None, "no_bound_vesum_entry", ()
    matched, owned_blocked, unknown_pos = [], [], []
    for uid, entry in homonyms.items():
        candidates = entry["candidates"]
        if candidates is None:
            if src.unstressed(entry["head"]) == lemma:
                unknown_pos.append((uid, entry))
        elif target in candidates:
            if uid in foreign_ulif:
                owned_blocked.append(uid)
            else:
                matched.append((uid, entry))
    if not matched and owned_blocked:
        return None, "ulif_entry_owned_by_other_card", tuple(owned_blocked)
    if not matched:
        return None, "ulif_headword_pos_unresolved", ()
    if vesum_stress:
        narrowed = [
            (uid, entry) for uid, entry in matched
            if vesum_stress.intersection(reading.casefold() for reading in src.stress_forms(entry["head"]))
        ]
        if not narrowed:
            return None, "headword_stress_conflicts_with_vesum", tuple(uid for uid, _ in matched)
        matched = narrowed
    heads = {src.nfc(entry["head"]) for _, entry in matched}
    if len(heads) > 1:
        return None, "ulif_homonym_stress_ambiguous", tuple(uid for uid, _ in matched)
    canonical_head = next(iter(heads))
    head = matched[0][1]["head"]
    if any(src.nfc(other["head"]) != canonical_head for _, other in unknown_pos):
        return None, "ulif_competitor_pos_unmapped", tuple(uid for uid, _ in unknown_pos)
    if src.ACUTE not in head:
        return None, "bound_headword_has_no_explicit_stress", tuple(uid for uid, _ in matched)
    locator = f"ulif_dictua_entries:{','.join(str(uid) for uid, _ in matched)}/canonical_headword"
    return (head, locator), None, ()


EXTRA_PROPER_GLOSS_MARKERS = (
    "область", "озеро", "псевдонім", "місцевість", "супутник", "друга назва",
)


def separate_proper_name(homonym, lemma):
    """A different-case ULIF name with no candidate VESUM entry for this spelling."""
    head, row = homonym["head"], homonym["row"]
    if not (lemma.islower() and homonym["candidates"] == [] and not homonym["reason"]
            and src.unstressed(head) != lemma):
        return False
    gloss = row.get("sense_gloss") or ""
    return (is_proper_name(row["grammatical_label"], head, gloss)
            or (head[:1].isupper() and any(marker in gloss for marker in EXTRA_PROPER_GLOSS_MARKERS)))


def same_target_ulif_entries(homonyms, target, lemma, vesum_stress, foreign_ulif):
    """Return all authenticated ULIF entries when every target match is a same-stress division of one VESUM entry."""
    if not homonyms or target is None:
        return frozenset()
    if any(not _replayed_headword_ok(entry) for entry in homonyms.values()):
        return frozenset()
    if any(entry["candidates"] is None for entry in homonyms.values()):
        return frozenset()
    matched = [uid for uid, entry in homonyms.items() if target in entry["candidates"]]
    if len(matched) < 2:
        return frozenset()
    if any(uid in foreign_ulif or homonyms[uid]["candidates"] != [target] for uid in matched):
        return frozenset()
    heads = {src.nfc(homonyms[uid]["head"]) for uid in matched}
    positions = {meanings._ulif_pos(homonyms[uid]["row"]["grammatical_label"]) for uid in matched}
    if len(heads) != 1 or len(positions) != 1 or None in positions:
        return frozenset()
    head = next(iter(heads))
    if src.unstressed(head) != lemma:
        return frozenset()
    if vesum_stress and not vesum_stress.intersection(
        reading.casefold() for reading in src.stress_forms(head)
    ):
        return frozenset()
    return frozenset(matched)


def definition_ulif_entry(homonyms, target, lemma, vesum_stress, foreign_ulif):
    """Return the unique authenticated ULIF entry matching lemma and VESUM target for definition binding.

    Whole-paradigm slot equality is not required when exactly one authenticated,
    raw-replayed ULIF entry uniquely matches the card's VESUM entry. Fails closed
    on any unauthenticated or unmapped competitor, competing same-target homonyms,
    or foreign frozen-anchor ownership.
    """
    if not homonyms or target is None:
        return None
    if any(not _replayed_headword_ok(entry) for entry in homonyms.values()):
        return None
    if any(entry["candidates"] is None for entry in homonyms.values()):
        return None
    matched = [uid for uid, entry in homonyms.items() if target in entry["candidates"]]
    if len(matched) != 1:
        return None
    uid = matched[0]
    if uid in foreign_ulif or homonyms[uid]["candidates"] != [target]:
        return None
    head = homonyms[uid]["head"]
    if src.unstressed(head) != lemma:
        return None
    if vesum_stress and not vesum_stress.intersection(
        reading.casefold() for reading in src.stress_forms(head)
    ):
        return None
    return uid


def genitive_attested(part, target_rows, ulif_forms):
    """A ВТС header's printed singular genitive must agree with the bound entry.

    A hyphenated ending must end a singular genitive of the bound VESUM entry.
    A retried implicit head needs its full form in both bound paradigms.
    """
    genitive = part["genitive"]
    vesum = {row["word_form"].casefold() for row in target_rows
             if "v_rod" in (tags := row["tags"].split(":")) and "p" not in tags}
    if genitive.startswith("-"):
        return any(form.endswith(genitive[1:]) for form in vesum)
    ulif = {form["form_unstressed"].casefold() for form in ulif_forms or []
            if not form["is_lemma"] and "v_rod" in (tags := _tag_list(form, "grammatical_tags")) and "p" not in tags}
    return genitive in vesum and (not part.get("implicit_head") or genitive in ulif)


def ulif_groups(sources, entry_id, identity, add, report):
    rows = list(map(dict, sources.sources.execute(
        "SELECT * FROM ulif_dictua_sections WHERE entry_id=? ORDER BY source_order,id", (entry_id,),
    )))
    sources._use(f"projection:ulif_sections:{entry_id}", rows)
    for kind in GROUPS:
        stored = [row for row in rows if row["kind"] == kind]
        ref = identity["raw"].get(kind)
        if not ref:
            report(kind, "ulif", "missing_capture" if not stored else "group_raw_capture_missing", len(stored))
            continue
        if not isinstance(ref, str):
            report(kind, "ulif", "malformed_group_capture", len(stored))
            continue
        try:
            raw = sources._raw(ref.removeprefix("sha256:"), f"ulif:{kind}")
            groups = [_group_text(group) for group in parse_ulif_relation_groups(raw.decode(), kind)]
        except (src.SourceAuthenticityError, ValueError):
            report(kind, "ulif", "group_raw_capture_refused", len(stored))
            continue
        projected = [_group_text(json.loads(row["payload_json"])) for row in stored]
        keys = [row["sense_or_group_id"] for row in stored]
        order = [(row["id"], row["source_order"]) for row in stored]
        if (group_structure(groups) != group_structure(projected) or len(set(keys)) != len(keys)
                or any((group["sense_or_group_id"], group["source_order"]) != (key, slot)
                       for group, key, (_, slot) in zip(groups, keys, order, strict=True))):
            report(kind, "ulif", "group_replay_mismatch", max(len(groups), len(stored)))
            continue
        if not groups:
            report(kind, "ulif", "checked_none")
        for group, row in zip(groups, stored, strict=True):
            add(kind, "ulif", f"ulif_dictua_sections:{row['id']}", group, scope="source_group",
                source_key=group["sense_or_group_id"])


def group_structure(value):
    """Ignore parser-version differences in the spacing around HTML tags."""
    if isinstance(value, dict):
        return {key: group_structure(child) for key, child in value.items()}
    if isinstance(value, list):
        return [group_structure(child) for child in value]
    return "".join(value.split()) if isinstance(value, str) else value


def mirror_definitions(part):
    """Locate staged definitions verbatim inside the bound mirror partition."""
    row = part["row"]
    try:
        parsed = json.loads(row["senses_json"])
    except (TypeError, ValueError):
        return []
    if not isinstance(parsed, dict):
        return []
    head = parsed.get("headword", "")
    if not isinstance(head, str):
        return []
    if part["partition"] == "article":
        if head and src.nfc(head.lower()) != part["head"]:
            return []
    else:
        same_partition = bool(head) and src.nfc(head.lower()) == src.nfc(part["partition"].lower())
        unnumbered_same_lemma = (
            bool(head)
            and not any(ch in meanings.SUPERSCRIPTS for ch in part["partition"])
            and src.unstressed(head).casefold() == src.unstressed(part["head"]).casefold()
        )
        if not (same_partition or unnumbered_same_lemma):
            return []
    senses = parsed.get("senses")
    if not isinstance(senses, list):
        return []
    definitions = []
    cursor = 0
    for order, sense in enumerate(senses, 1):
        if not isinstance(sense, dict) or type(sense.get("sense_num")) is not int or sense["sense_num"] != order:
            return []
        raw = sense.get("raw_text")
        definition = sense.get("definition")
        if not isinstance(raw, str) or not isinstance(definition, str) or not definition.strip():
            return []
        # The staged parse sometimes carries the sense number's full stop
        # into the definition. Advance the quotation past that delimiter.
        if definition.startswith(". ") and raw.startswith(f"{order}{definition}"):
            definition = definition.removeprefix(". ")
        start = part["text"].find(raw, cursor)
        within = raw.find(definition)
        if start < 0 or within < 0:
            return []
        cursor = start + len(raw)
        first = part["span"][0] + start + within
        definitions.append((order, definition, first, first + len(definition)))
    return definitions


def modern_meanings(sources, lemma, homonyms, entry_id, vesum_stress, add, report, *,
                    common=False, vts_anchor=None, definition_entry=None, target_rows=(),
                    same_target_entries=frozenset(), pronoun_bound=False, singleton_vesum=False):
    """Bind dictionary partitions to the established ULIF entry.

    For ВТС on a common card, a separate proper-name homonym does not compete
    when the incoming ВТС partition preserves exact lowercase spelling.
    ``definition_entry`` is the unique raw-replay-verified ULIF entry matching
    lemma and VESUM target when paradigm slot variants differ.
    ``same_target_entries`` holds all authenticated same-stress, same-POS ULIF
    divisions mapping solely to the card's VESUM entry.
    ``pronoun_bound`` permits binding a unique explicit ``pron`` partition for
    a singleton VESUM closed-class pronoun when ULIF has no authenticated entry.
    ``vts_anchor`` is the card's replay-verified frozen ULIF entry. It can bind
    a single ВТС partition whose explicit stress and grammar agree with it.
    """
    candidates = meanings.candidates(sources, lemma, a1_rules=True)
    vts_pron_heads = set()
    if pronoun_bound:
        vts_prons = [
            p for p in candidates.get(VTS, ())
            if not p["reason"] and p["pos"] == "pron" and src.unstressed(p["head"]).casefold() == lemma.casefold()
        ]
        if len(vts_prons) == 1 and src.ACUTE in vts_prons[0]["head"] and len(src.stress_forms(vts_prons[0]["head"])) == 1:
            vts_pron_heads.add(src.nfc(vts_prons[0]["head"]).casefold())
    for source, parts in candidates.items():
        field = "definition_uk"
        if source == MIRROR_SOURCE_ID and candidates["sum20"]:
            for facet in (field, "stress"):
                report(facet, source, "preferred_official_article_present")
            continue
        if not parts:
            report(field, source, VTS_NOT_CAPTURED if source == VTS else "capture_absent")
            if source == MIRROR_SOURCE_ID:
                report("stress", source, "capture_absent")
            continue
        if source == MIRROR_SOURCE_ID and len({part["row"]["id"] for part in parts}) != 1:
            for facet in (field, "stress"):
                report(facet, source, "mirror_article_not_unique", len(parts))
            continue
        # Unknown competitors prevent a unique partition match.
        competing = {key: value for key, value in homonyms.items() if value["head"]}
        headless = len(competing) != len(homonyms)
        bound = entry_id if entry_id is not None else definition_entry
        if bound is None and same_target_entries:
            bound = min(same_target_entries)
        if source == VTS and bound is None and vts_anchor is not None and len(parts) == 1 and src.ACUTE in parts[0]["head"]:
            bound = vts_anchor
        pronoun_parts = [
            p for p in parts
            if not p["reason"] and p["pos"] == "pron" and src.unstressed(p["head"]).casefold() == lemma.casefold()
        ]
        allow_stress_variant = bool(singleton_vesum and len(parts) == 1 and bound is not None and not same_target_entries)
        seen = set()
        for part in parts:
            locator = part["locator"]
            if locator in seen:
                raise Refusal("duplicate_dictionary_partition")
            seen.add(locator)
            reason = part["reason"]
            if source == VTS and reason == "full_source_unavailable":
                reason = VTS_NOT_CAPTURED
            identities = competing
            if source == VTS and common and src.unstressed(part["head"]) == lemma:
                identities = {key: value for key, value in competing.items()
                              if key in {entry_id, definition_entry, vts_anchor} | set(same_target_entries)
                              or not separate_proper_name(value, lemma)}
            # The VESUM comment is correspondence evidence only. Its stress
            # spelling cannot itself become a learner-facing stress value.
            if (bound in identities and src.ACUTE not in identities[bound]["head"]
                    and part["head"] in vesum_stress):
                identities = {**identities, bound: {**identities[bound], "head": part["head"]}}
            # A retried implicit head stays a parser refusal until both bound
            # paradigms attest its printed genitive. Any other printed
            # genitive must agree with the bound entry.
            if not reason and "genitive" in part and (bound is None or not genitive_attested(
                    part, target_rows, homonyms[bound]["forms"])):
                reason = ("source_partition_unresolved" if part.get("implicit_head")
                          else "vts_header_genitive_conflicts_with_bound_entry" if bound is not None
                          else None)
            pronoun_match = bool(
                pronoun_bound and bound is None and not same_target_entries
                and len(pronoun_parts) == 1 and part is pronoun_parts[0]
            )
            if not reason and not pronoun_match and (
                bound is None or headless
                or not meanings.correspondence(
                    part, identities, bound,
                    allow_stress_variant=allow_stress_variant,
                    allowed_entries=same_target_entries or None,
                )
            ):
                reason = "unbound_partition"
            if reason:
                report(field, source, reason, 1, locator)
                if source == MIRROR_SOURCE_ID:
                    report("stress", source, reason, 1, locator)
                continue
            row = part["row"]
            if source == "sum20":
                try:
                    parsed = parse_sum20_article(row["article_html"], row["wordid"])
                except Sum20ParseError:
                    report(field, source, "official_article_replay_refused", 1, locator)
                    continue
                sense_rows = [
                    (item["sense_order"], item["definition"], json.loads(item["register_labels"]))
                    for item in sources.sources.execute(
                        "SELECT * FROM sum20_senses WHERE article_id=? ORDER BY sense_order,id", (row["id"],))
                ]
                citations = [
                    (item["sense_ref"], item["order"], item["citation_text"])
                    for item in sources.sources.execute(
                        'SELECT * FROM sum20_citations WHERE article_id=? ORDER BY "order",id', (row["id"],))
                ]
                expected_senses = [(item.sense_order, item.definition, item.register_labels) for item in parsed.senses]
                expected_citations = [(item.sense_ref, item.citation_order, item.citation_text) for item in parsed.citations]
                if (parsed.content_sha256 != row["content_sha256"] or parsed.article_text != part["text"]
                        or parsed.stressed_headword != row["stressed_headword"] or parsed.grammar != row["grammar"]
                        or sense_rows != expected_senses or citations != expected_citations):
                    report(field, source, "official_article_replay_mismatch", 1, locator)
                    continue
                if (bound in competing and src.ACUTE not in competing[bound]["head"]
                        and part["head"] in vesum_stress and src.ACUTE in parsed.stressed_headword):
                    add("stress", source, f"{locator}/stressed_headword", parsed.stressed_headword)
                definitions = [item for item in parsed.senses if item.definition]
                if not definitions or len(definitions) != len(parsed.senses):
                    report(field, source, "definition_sense_missing", 1, locator)
                for sense in definitions:
                    add(field, source, f"{locator}/sense/{sense.sense_order}", sense.definition,
                        scope="source_sense", source_key=f"{row['wordid']}:{sense.sense_order}")
                    for index, label in enumerate(sense.register_labels):
                        add("register", source, f"{locator}/sense/{sense.sense_order}/register/{index}", label,
                            scope="source_sense", source_key=f"{row['wordid']}:{sense.sense_order}")
                for citation in parsed.citations:
                    if not any(sense.sense_order == citation.sense_ref for sense in definitions):
                        report("examples", source, "illustration_without_bound_sense", 1, locator)
                        continue
                    add("examples", source, f"{locator}/citation/{citation.citation_order}", citation.citation_text,
                        scope="source_sense", source_key=f"{row['wordid']}:{citation.sense_ref}")
            elif source == MIRROR_SOURCE_ID:
                if part["relation"] != MIRROR_ONLY:
                    for facet in (field, "stress"):
                        report(facet, source, "mirror_article_not_fallback", 1, locator)
                    continue
                if hashlib.sha256(row["article_text"].encode()).hexdigest() != row["content_sha256"]:
                    for facet in (field, "stress"):
                        report(facet, source, "mirror_body_digest_mismatch", 1, locator)
                    continue
                # A doubly stressed head displays each reading (stress_readings),
                # so every reading needs the bound ULIF head or VESUM entry
                # (or exact VTS corroboration for ULIF-unavailable pronouns).
                attested = set(vesum_stress)
                if bound in homonyms and src.ACUTE in homonyms[bound]["head"]:
                    attested |= {reading.casefold() for reading in src.stress_forms(homonyms[bound]["head"])}
                if pronoun_match and not attested:
                    attested |= vts_pron_heads
                if src.ACUTE not in part["head"]:
                    report("stress", source, "bound_headword_has_no_explicit_stress", 1, locator)
                elif not {reading.casefold() for reading in src.stress_forms(part["head"])} <= attested:
                    report("stress", source, "mirror_stress_reading_unattested", 1, locator)
                else:
                    start = part["span"][0]
                    # The comma also follows any source-local homonym number.
                    end = start + len(part["text"].partition(",")[0].rstrip(meanings.SUPERSCRIPTS))
                    add("stress", source, f"sum20_mirror_articles:{row['id']} [article_text:{start}:{end}]",
                        part["head"], label=MIRROR_ATTRIBUTION_LABEL)
                definitions = mirror_definitions(part)
                if not definitions:
                    report(field, source, "mirror_definition_unresolved", 1, locator)
                for order, definition, start, end in definitions:
                    sense_locator = f"sum20_mirror_articles:{row['id']} [article_text:{start}:{end}]"
                    # The staged parse stops a sense at the semicolon before a
                    # subordinate sense (//) or a following phrase, so a
                    # definition ending in a semicolon is incomplete.
                    if definition.rstrip().endswith(";"):
                        report(field, source, "mirror_definition_truncated", 1, sense_locator)
                        continue
                    if MIRROR_ROLE_AS_COMMA.search(definition):
                        report(field, source, "mirror_definition_punctuation_erratum", 1, sense_locator)
                        continue
                    add(field, source, sense_locator, definition, label=MIRROR_ATTRIBUTION_LABEL,
                        scope="source_sense", source_key=f"{row['id']}:{order}")
            else:
                add(field, source, locator, part["text"], label=row["dictionary_label"],
                    source_key=part["partition"])


def possessive_genitive_subentry(sources, lemma, target_rows, add):
    """Bind Mirror stress and possessive sense from the parent personal pronoun for nv:pron:pos lemmas."""
    if not target_rows or target_rows[0]["pos"] != "adj":
        return
    if not all({"nv", "pron", "pos"} <= set(row["tags"].split(":")) for row in target_rows):
        return
    parents = list(map(dict, sources.vesum.execute(
        "SELECT DISTINCT entry_id, lemma, pos, tags FROM forms_all "
        "WHERE word_form_folded=? AND word_form=? AND tags LIKE '%:v_rod:pron:pers:%' ORDER BY entry_id",
        (normalize_evidence_form(lemma), lemma),
    )))
    sources._use(f"projection:possessive_genitive_parents:{lemma}", parents)
    parent_lemmas = sorted({row["lemma"] for row in parents})
    if not parent_lemmas:
        return
    stresses, defs = [], []
    for parent in parent_lemmas:
        served = meanings.sum20_mirror.served_rows(sources.sources, meanings.sum20_mirror.mirror_key(parent))
        sources._use(f"projection:possessive_genitive_mirror:{parent}", [[r, rel] for r, rel in served])
        for row, relation in served:
            if relation != MIRROR_ONLY:
                continue
            if hashlib.sha256(row["article_text"].encode()).hexdigest() != row["content_sha256"]:
                continue
            parts = [p for p in meanings.mirror_partitions(row, parent, a1_rules=True) if p["pos"] == "pron"]
            if len(parts) != 1:
                continue
            part = parts[0]
            header_zone = part["text"].split(" 1. ", 1)[0]
            for match in re.finditer(r"[\ẃ]+", header_zone):
                tok = match.group(0)
                if src.ACUTE in tok and src.unstressed(tok).casefold() == lemma.casefold():
                    start = part["span"][0] + match.start()
                    end = part["span"][0] + match.end()
                    stresses.append((src.nfc(tok), f"sum20_mirror_articles:{row['id']} [article_text:{start}:{end}]"))
                    break
            try:
                parsed = json.loads(row["senses_json"])
            except (TypeError, ValueError):
                continue
            if not isinstance(parsed, dict) or not isinstance(parsed.get("senses"), list):
                continue
            senses_meta = {
                s["sense_num"]: s for s in parsed["senses"]
                if isinstance(s, dict) and type(s.get("sense_num")) is int
            }
            for order, definition, start, end in mirror_definitions({**part, "row": row}):
                meta = senses_meta.get(order, {})
                if meta.get("labels") == "тільки род. в." and "присвійного займенника" in definition:
                    defs.append((
                        f"sum20_mirror_articles:{row['id']} [article_text:{start}:{end}]",
                        definition,
                        f"{row['id']}:{order}",
                    ))
    if stresses and len({form.casefold() for form, _ in stresses}) == 1:
        form, locator = stresses[0]
        add("stress", MIRROR_SOURCE_ID, locator, form, label=MIRROR_ATTRIBUTION_LABEL)
    for locator, definition, source_key in defs:
        add("definition_uk", MIRROR_SOURCE_ID, locator, definition, label=MIRROR_ATTRIBUTION_LABEL,
            scope="source_sense", source_key=source_key)
    return bool(defs)


def soviet_context(row):
    """Project the historical article with an unconditional context marker."""
    keywords = row["sovietization_keywords"]
    risk = row["sovietization_risk"]
    if not isinstance(keywords, str) or type(risk) is not int:
        raise Refusal("malformed_soviet_context")
    return {
        "text": row["definition"], "red_flag": True,
        "sovietization_risk": risk,
        "sovietization_keywords": keywords,
        "ideological_markers": row.get("ideological_markers") or [
            marker.strip() for marker in keywords.split(",") if marker.strip()
        ],
    }


def entry_witnesses(sources, lemma, unambiguous, gloss_bound, pos, add, report):
    specs = (
        ("esum_etymology", "lemma", "etymology_text", "etymology", "esum"),
        ("grinchenko", "word", "word", "heritage", "grinchenko"),
        ("dmklinger_uk_en", "word", "translations", "gloss_en", "dmklinger"),
        ("sum11", "word", "definition", "soviet_colonization_context", "sum11"),
    )
    allowed_pos = {"pron", "pronoun"} if pos == "pron" else {pos}
    for table, key, column, field, source in specs:
        # The table and column identifiers are fixed by the source contracts above.
        if table == "esum_etymology":
            rows = sources.esum_rows(lemma)
        else:
            # The word indexes on grinchenko, dmklinger_uk_en and sum11 use COLLATE NOCASE.
            # Pair the indexed NOCASE probe with an exact match for identical results.
            rows = list(map(dict, sources.sources.execute(
                f"SELECT rowid AS record_id,* FROM {table} WHERE {key}=? COLLATE NOCASE AND {key}=? ORDER BY rowid",
                (lemma, lemma),
            )))
        sources._use(f"projection:{table}:{lemma}", rows)
        if not rows:
            report(field, source, "checked_none")
        for row in rows:
            locator = f"{table}:{row['record_id']}"
            if not row[column]:
                report(field, source, "empty_source_value", 1, locator)
            elif field == "soviet_colonization_context":
                # Context describes the spelling, including historical dictionary divisions.
                add(field, source, locator, soviet_context(row), scope="context", label=row["source"])
            elif (not (gloss_bound if field == "gloss_en" else unambiguous)
                  or (row.get("pos") and not ({label_pos(row["pos"]), row["pos"]} & allowed_pos))):
                report(field, source, "entry_witness_unbound", 1, locator)
            else:
                value = row[column]
                label = row.get("source")
                if field == "gloss_en":
                    value = json.loads(value)
                    if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
                        report(field, source, "malformed_gloss_capture", 1, locator)
                        continue
                if field == "etymology":
                    label = f"ЕСУМ, т. {row['vol']}, с. {row['page']}"
                add(field, source, locator, value, label=label)
    wiktionary = list(map(dict, sources.sources.execute(
        "SELECT word,source FROM wiktionary WHERE word=? COLLATE NOCASE AND word=? ORDER BY id", (lemma, lemma),
    )))
    sources._use(f"projection:wiktionary:{lemma}", wiktionary)
    if wiktionary and unambiguous:
        add("wiki_reference", "wiktionary", "wiktionary:word:" + lemma,
            "https://uk.wiktionary.org/wiki/" + quote(lemma), label=wiktionary[0]["source"])
    else:
        report("wiki_reference", "wiktionary", "entry_witness_unbound" if wiktionary else "checked_none",
               len(wiktionary))


def secondary_witnesses(sources, lemma, bound, gloss_bound, add, report, *,
                        ukreng_partition_choice=None, require_pronoun_ukreng=False,
                        possessive_genitive=False):
    facets = {
        "synonyms": ("synonyms", "synonyms_dictionary"),
        "phraseology": ("phraseology", "frazeolohichnyi"),
        "proverbs": ("proverbs", "slovnyk_me"),
        "ukreng": ("gloss_en", "slovnyk_me"),
    }
    rows = defaultdict(list)
    for row in map(dict, sources.sources.execute(
        "SELECT * FROM slovnyk_me_entries WHERE normalized_word=? "
        "AND +dictionary_slug IN ('synonyms','phraseology','proverbs','ukreng') ORDER BY id", (lemma,),
    )):
        rows[row["dictionary_slug"]].append(row)
    sources._use(f"projection:slovnyk:{lemma}", dict(rows))
    for slug, (field, source) in facets.items():
        if not rows[slug]:
            report(field, source, "capture_absent")
        for row in rows[slug]:
            locator = f"slovnyk_me_entries:{row['id']}"
            if not (gloss_bound if slug == "ukreng" else bound) or row["use_role"] != "reference":
                report(field, source, "entry_witness_unbound", 1, locator)
                continue
            text, reason = meanings.full_slovnyk(row, sources.meaning_cache_root)
            sources._use(f"projection:slovnyk_full:{row['id']}", {"text": text, "reason": reason})
            if reason:
                report(field, source, reason, 1, locator)
            elif slug == "ukreng":
                choice = (
                    ukreng_partition_choice
                    if ukreng_partition_choice and ukreng_partition_choice["source_locator"] == locator
                    else None
                )
                found, reason = literal_ukreng_glosses(
                    row, text, lemma, partition_choice=choice, require_pronoun=require_pronoun_ukreng,
                    possessive_genitive=possessive_genitive,
                )
                if not found:
                    report(field, source, reason, 1, locator)
                for index, gloss in enumerate(found):
                    add(field, source, f"{locator}/gloss/{index}", gloss, label=row["dictionary_label"])
            else:
                add(field, source, locator, text, label=row["dictionary_label"])


def _slice_ukreng_roman_partition(body: str, partition: str) -> str | None:
    """Slice one verbatim Roman-numeral partition out of a ukreng article body."""
    markers = list(re.finditer(r"(?:^|\s)([IVX]+)(?=[.\s])", body))
    for idx, match in enumerate(markers):
        if match.group(1) == partition:
            start = match.end()
            end = markers[idx + 1].start() if idx + 1 < len(markers) else len(body)
            sliced = body[start:end].lstrip(". ").strip()
            return sliced or None
    return None


def literal_ukreng_glosses(row, text, lemma, *, partition_choice=None, require_pronoun=False,
                           possessive_genitive=False):
    """Read literal glosses only inside the exact captured, unsplit article (or reviewed Roman partition)."""
    article = meanings.SOURCE_TAIL.sub("", text)
    head, _, body = article.partition(" ")
    if (head != lemma or row["word"] != lemma
            or row["source_url"] != "https://slovnyk.me/dict/ukreng/" + quote(lemma, safe="")):
        return [], "bilingual_ukreng_article_mismatch"
    if require_pronoun and "займ." not in body:
        return [], "entry_witness_unbound"
    if re.match(r"\s*[IVX]+(?=[.\s])", body):
        if partition_choice is None:
            return [], "bilingual_homonym_partition_unresolved"
        sliced = _slice_ukreng_roman_partition(body, partition_choice["partition"])
        if sliced is None:
            return [], "bilingual_homonym_partition_unresolved"
        body = sliced
    # Normalize leading personal-pronoun label ("особ. займ."), split numbered
    # senses cleanly, and drop idiom translation clauses after "—" so they do
    # not leak as headword glosses. Every returned gloss is still verified
    # verbatim against the unmodified ``body`` below.
    clean_body = re.sub(r"^\s*(?:особ\.\s+)?займ\.\s+", "", body)
    clean_body = re.sub(r"\s+(?=\d+\)\s)", "; ", clean_body)
    filtered_segments = []
    in_idiom = False
    for segment in re.split(r";|\n", clean_body):
        seg = segment.strip()
        if not seg:
            continue
        if re.match(r"^(?:\d+\)|\([А-Яа-яЄєІіЇїҐґ])", seg):
            in_idiom = False
        if possessive_genitive and re.match(r"^\(знах\.\s*відм\.\)", seg):
            in_idiom = True
            continue
        if in_idiom:
            continue
        if "—" in seg:
            # Keep only the part before a Cyrillic phrase idiom; trailing "; ..."
            # clauses are alternate translations of that idiom, not headword glosses.
            before_dash = seg.split("—", 1)[0]
            if re.search(r"[A-Za-z]", before_dash):
                filtered_segments.append(before_dash.strip())
            in_idiom = True
            continue
        filtered_segments.append(seg)
    clean_article = f"{lemma} {'; '.join(filtered_segments)}"
    glosses = _slovnyk_ukreng_glosses({**row, "text": clean_article}, lemma, limit=len(clean_article))
    verified = []
    for gloss in glosses:
        # _slovnyk_ukreng_glosses strips a leading "(" from optional prefixes
        # such as "(tele)phone number"; restore the verbatim source substring
        # when present, and refuse any remaining unbalanced-parenthesis fragment.
        if gloss.count(")") == gloss.count("(") + 1:
            restored = "(" + gloss
            if re.search(rf"(?<![\w'’‐‑-]){re.escape(restored)}(?![\w'’‐‑-])", body):
                gloss = restored
        if gloss.count("(") != gloss.count(")"):
            continue
        if re.search(rf"(?<![\w'’‐‑-]){re.escape(gloss)}(?![\w'’‐‑-])", body):
            verified.append(gloss)
    return verified, "no_literal_bilingual_gloss"


def puls_witnesses(rows, lemma, bound, citation, add, report):
    """Use the exact headword fold of query_cefr_level and keep the bound class."""
    if not rows:
        report("cefr", "puls", "checked_none")
        return
    tags = {token for row in citation for token in row["tags"].split(":")}
    pos = "pron" if "pron" in tags else citation[0]["pos"] if citation else None
    proper = "prop" in tags
    aspect = assembly.vesum_aspect(citation)
    eligible = []
    for row in rows:
        label = row["pos"] or ""
        source_pos = label_pos(label) or {
            "займенник": "pron", "вигук": "intj", "частка": "part", "числівник": "numr",
        }.get(label)
        if source_pos == "numr" and row["guideword"] == "порядковий числівник" and "numr" in tags:
            source_pos = "adj"
        source_aspect = "imperf" if "(недок.)" in label else "perf" if "(док.)" in label else None
        locator = f"puls_cefr:{row['id']}"
        if not bound:
            report("cefr", "puls", "entry_witness_unbound", 1, locator)
        elif (source_pos != pos or not src.aspect_compatible(source_aspect, aspect)
              or not assembly.puls_matches_identity(row, lemma, proper)):
            report("cefr", "puls", "entry_witness_grammar_mismatch", 1, locator)
        elif row["level"] not in {"A1", "A2", "B1", "B2", "C1"}:
            report("cefr", "puls", "invalid_cefr_level", 1, locator)
        else:
            eligible.append((locator, row))
    conflicting = len({row["level"] for _, row in eligible}) > 1
    for locator, row in eligible:
        if conflicting:
            report("cefr", "puls", "conflicting_cefr_levels", 1, locator)
        else:
            add("cefr", "puls", locator, row["level"], label=row["source"])


def card_values(sources, lemma, target, register, puls_rows, unique_card, ulif_anchor=None,
                foreign_ulif=frozenset(), *, ukreng_partition_choice=None):
    values, decisions = [], []

    def report(field, source, reason, count=0, locator=None):
        decisions.append({"field": field, "source": source, "status": "withheld" if count else "missing",
                          "reason": reason, "count": count, "locator": locator, "owner": OWNER})

    def add(field, source, locator, value, *, label=REGISTER_LABEL, scope="entry", source_key=None):
        source_label = label
        if label is REGISTER_LABEL:
            spec = checker.canonical_source(source, register)
            source_label = spec.get("name") if spec else None
        decision = checker.check_entry_projection(field, source, scope, register, source_label=source_label)
        if decision not in {"supported", "context_only"}:
            report(field, source, decision, 1, locator)
        elif value:
            values.append(asdict(EntryValue(field, source, source_label, locator, value, scope, source_key)))
        else:
            report(field, source, "empty_source_value", 1, locator)

    vesum_rows = src.group_by(sources.vesum_forms(lemma), lambda row: row["entry_id"])
    homonyms = ulif_candidates(sources, lemma, vesum_rows)
    if target is None and ulif_anchor is not None:
        frozen_id = ulif_anchor["id"]
        live = homonyms.get(frozen_id, {}).get("row", {})
        identity_columns = ("normalized_query", "canonical_headword", "grammatical_label", "homonym_index")
        if all(live.get(key) == ulif_anchor[key] for key in identity_columns):
            entries = src.vesum_paradigm(
                [row for rows in vesum_rows.values() for row in rows],
                label_pos(ulif_anchor["grammatical_label"]) in {"adj", "verb"},
            )
            matches = [key for key in entries if bound_ulif(homonyms, entries, key) == frozen_id]
            if len(matches) == 1:
                target = matches[0]
    entry_id = None
    # The card's own frozen ULIF entry can supply its explicit stress when
    # the cross-source correspondence stays unresolved.
    anchor_id = anchored_entry(homonyms, ulif_anchor, lemma)
    target_rows = vesum_rows.get(target, [])
    citation = [row for row in target_rows if row["word_form"] == lemma]
    vesum_stress = set()
    if citation:
        pos = target_rows[0]["pos"]
        candidates = {key: row for key, row in homonyms.items()
                      if row["candidates"] is None or target in row["candidates"]
                      or set(row["candidates"]).intersection(vesum_rows)}
        keep_gender = pos in {"verb", "adj"} or any(
            any(tag in _tag_list(form, "grammatical_tags") for tag in src.GENDERS)
            for candidate in candidates.values() for form in candidate["forms"] or [] if not form["is_lemma"]
        )
        entry_paradigms = src.vesum_paradigm([row for rows in vesum_rows.values() for row in rows], keep_gender)
        # An adjectival sibling can set the shared gender axis. A noun entry
        # whose every possible ULIF competitor is authenticated and genderless
        # is compared by case and number only.
        for key, rows in vesum_rows.items() if keep_gender else ():
            relevant = [candidate for candidate in candidates.values()
                        if candidate["candidates"] is None or key in candidate["candidates"]]
            if rows[0]["pos"] == "noun" and relevant and all(
                candidate["paradigm"] is not None and not any(
                    tag in _tag_list(form, "grammatical_tags") for tag in src.GENDERS
                    for form in candidate["forms"] if not form["is_lemma"])
                for candidate in relevant
            ):
                entry_paradigms[key] = src.vesum_paradigm(rows, False)[key]
        entry_id = bound_ulif(candidates, entry_paradigms, target)
        owned = entry_id in foreign_ulif
        if owned:
            entry_id = None
        vesum_stress = {reading.casefold() for reading in entry_paradigms[target]["stress"]}
        add("pos", "vesum", f"forms_all:entry:{target}/pos", pos)
        for gender in assembly.vesum_gender(citation):
            add("gender", "vesum", f"forms_all:entry:{target}/gender/{gender}", gender)
        aspect = assembly.vesum_aspect(target_rows)
        if aspect:
            add("aspect", "vesum", f"forms_all:entry:{target}/aspect", aspect)
        forms = homonyms[entry_id]["forms"] if entry_id is not None else []
        _, paradigm = _paradigm(forms, target_rows, {"ulif": "", "vesum": ""}, None, "paradigm_page")
        for slot in paradigm["slots"]:
            for source in ("vesum", "ulif"):
                for item in slot[source]:
                    slot_name = slot["slot"]
                    if slot_name is None and source == "vesum":
                        tags = set(item["value"]["tags"].split(":"))
                        explicit = tags & VESUM_EXTRA_SLOTS.get(pos, set())
                        if len(explicit) == 1:
                            slot_name, = explicit
                    ulif_hold = source == "ulif" and (
                        slot["reason"] or item["value"]["marked_asterisk"] or item["value"]["preposition"]
                    )
                    if slot_name is None or ulif_hold:
                        report("paradigm", source, slot["reason"] or "qualified_form", 1, item["receipt"]["locator"])
                    else:
                        add("paradigm", source, item["receipt"]["locator"], item["value"]["form"],
                            scope="slot", source_key=slot_name)
        if entry_id is not None:
            ulif_groups(sources, entry_id, homonyms[entry_id], add, report)
        else:
            identity_reason = "ulif_entry_owned_by_other_card" if owned else "ulif_vesum_correspondence_unresolved"
            report("identity", "ulif", identity_reason)
    else:
        pos = None
        target = None
        report("identity", "vesum", "inventory_entry_unavailable")
        for field in ("pos", "gender", "aspect", "paradigm", "stress"):
            report(field, "vesum", "inventory_entry_unavailable")
    resolved, stress_reason, entry_ids = headword_ulif_stress(
        homonyms, target, lemma, vesum_stress, foreign_ulif, anchor_id=anchor_id,
    )
    if resolved is not None:
        add("stress", "ulif", resolved[1], resolved[0])
    elif entry_ids:
        for uid in entry_ids:
            report("stress", "ulif", stress_reason, 1, f"ulif_dictua_entries:{uid}/canonical_headword")
    else:
        report("stress", "ulif", stress_reason)
    for other_id, entry in homonyms.items():
        if other_id != entry_id:
            reason = entry["reason"] or "entry_not_bound"
            report("identity", "ulif", reason, 1, f"ulif_dictua_entries:{other_id}")
            for row in sources.sources.execute(
                "SELECT id,kind FROM ulif_dictua_sections WHERE entry_id=? ORDER BY id", (other_id,)
            ):
                report(row["kind"], "ulif", reason, 1, f"ulif_dictua_sections:{row['id']}")
            for row in sources.sources.execute("SELECT id FROM ulif_forms WHERE entry_id=? ORDER BY id", (other_id,)):
                report("paradigm", "ulif", reason, 1, f"ulif_forms:{row['id']}")

    common_target = bool(citation) and not any("prop" in row["tags"].split(":") for row in citation)
    is_pronoun_target = bool(citation) and any("pron" in row["tags"].split(":") for row in citation)
    ulif_unavailable = all(entry["row"].get("status") in {"parse_error", "not_found"} for entry in homonyms.values())
    pronoun_bound = bool(unique_card and len(vesum_rows) == 1 and is_pronoun_target and ulif_unavailable)
    vts_anchor = None
    if (entry_id is None and anchor_id is not None and common_target and target in (homonyms[anchor_id]["candidates"] or ())
            and label_pos(homonyms[anchor_id]["row"]["grammatical_label"]) == pos):
        vts_anchor = anchor_id
    definition_entry = (
        definition_ulif_entry(homonyms, target, lemma, vesum_stress, foreign_ulif)
        if entry_id is None else None
    )
    same_target_entries = (
        same_target_ulif_entries(homonyms, target, lemma, vesum_stress, foreign_ulif)
        if entry_id is None and definition_entry is None else frozenset()
    )
    modern_meanings(sources, lemma, homonyms, entry_id, vesum_stress, add, report,
                    common=common_target, vts_anchor=vts_anchor, definition_entry=definition_entry,
                    target_rows=target_rows, same_target_entries=same_target_entries,
                    pronoun_bound=pronoun_bound, singleton_vesum=len(vesum_rows) == 1)
    possessive_genitive = False
    if not any(value["field"] == "definition_uk" for value in values):
        possessive_genitive = bool(possessive_genitive_subentry(sources, lemma, target_rows, add))
    if not any(value["field"] == "stress" and value["source_id"] == "sum20" for value in values):
        report("stress", "sum20", "no_bound_stressed_headword")
    unambiguous = len(vesum_rows) == len(homonyms) == 1 and entry_id is not None
    # Spelling-keyed evidence can describe a singleton VESUM lexeme. ULIF
    # provides a competing-entry check here. Its own values still need the
    # independent paradigm, aspect and stress match above.
    competing = [homonym for homonym in homonyms.values() if not separate_proper_name(homonym, lemma)]
    singleton = competing[0] if len(competing) == 1 else None
    same_target_spelling = bool(
        unique_card and len(vesum_rows) == 1 and citation and competing and same_target_entries
        and {entry["row"]["id"] for entry in competing} == same_target_entries
        and all(entry["forms"] and not entry["reason"] for entry in competing)
        and ulif_anchor is None
    )
    spelling_bound = bool(
        (unique_card and len(vesum_rows) == 1 and citation and singleton
         and singleton["forms"] and not singleton["reason"]
         and singleton["candidates"] == [target]
         and (not vesum_stress or any(
             reading.casefold() in vesum_stress for reading in src.stress_forms(singleton["head"])
         ))
         and (ulif_anchor is None or singleton["row"]["id"] == ulif_anchor["id"]))
        or same_target_spelling
        or pronoun_bound
    )
    common = not any("prop" in row["tags"].split(":") for row in citation)
    sources._use(f"projection:puls:{lemma}", puls_rows)
    puls_witnesses(puls_rows, lemma, spelling_bound, citation, add, report)
    entry_witnesses(sources, lemma, unambiguous,
                    (spelling_bound and not same_target_spelling) if common else unambiguous,
                    "pron" if is_pronoun_target else pos, add, report)
    if ukreng_partition_choice or pronoun_bound or possessive_genitive:
        secondary_witnesses(sources, lemma, unambiguous, spelling_bound and common, add, report,
                            ukreng_partition_choice=ukreng_partition_choice,
                            require_pronoun_ukreng=pronoun_bound,
                            possessive_genitive=possessive_genitive)
    else:
        secondary_witnesses(sources, lemma, unambiguous, spelling_bound and common, add, report)
    keys = [(value["field"], value["source_id"], value["locator"], value["source_key"]) for value in values]
    if len(keys) != len(set(keys)):
        raise Refusal("duplicate_projection_receipt")
    available = {value["field"] for value in values if value["scope"] != "context"}
    monosyllabic = is_monosyllabic(lemma)
    if monosyllabic and "stress" not in available:
        decisions.append({"field": "stress", "source": "ulif", "status": "not_applicable",
                          "reason": "monosyllabic_word", "count": 0, "locator": None, "owner": None})
    required = [field for field in REQUIRED if field != "stress" or not monosyllabic]
    if pos == "noun" and any({"m", "f", "n"}.intersection(row["tags"].split(":")) for row in target_rows):
        required.append("gender")
    if pos == "verb":
        required.append("aspect")
    holds = [f"required_{field}" for field in required if field not in available]
    if any(item["reason"] == "definition_sense_missing" for item in decisions):
        holds.append("required_definition_per_sense")
    if any(item["field"] == "paradigm" and item["source"] == "vesum" and item["reason"] == "unmapped_slot"
           for item in decisions):
        holds.append("required_paradigm_unmapped_slots")
    return target, values, decisions, holds


LEGACY_FIELDS = {
    "meaning": "definition_uk", "definition_cards": "definition_uk", "morphology": "paradigm",
    "literary_attestation": "examples", "translation": "gloss_en", "idioms": "phraseology",
    "heritage_status": "heritage",
}
SECTION_ORDER = (
    ("definition_uk", "Meaning"),
    ("examples", "Examples and citations"), ("pos", "Part of speech"), ("gender", "Gender"),
    ("aspect", "Aspect"), ("paradigm", "Forms"), ("synonyms", "Synonyms"),
    ("antonyms", "Antonyms"), ("phraseology", "Idioms"), ("proverbs", "Proverbs"),
    ("etymology", "Etymology"), ("heritage", "Pre-Soviet attestation"),
    ("gloss_en", "English gloss, entry-level"), ("cefr", "CEFR"), ("register", "Register labels"),
    ("wiki_reference", "References"),
)


def leaves(value, pointer="", label=None):
    """Enumerate the literal payload positions, including empty containers."""
    if isinstance(value, dict) and value:
        label = value.get("source", label)
        for key, child in value.items():
            yield from leaves(child, pointer + "/" + key.replace("~", "~0").replace("/", "~1"), label)
    elif isinstance(value, list) and value:
        for index, child in enumerate(value):
            yield from leaves(child, f"{pointer}/{index}", label)
    else:
        yield pointer, label, value


def _atlas_slugs_by_lemma(atlas):
    """Index Atlas articles.slug by exact lemma once per run (articles.lemma is unindexed)."""
    by_lemma = defaultdict(set)
    for row in atlas.execute("SELECT lemma, slug FROM articles"):
        by_lemma[row[0]].add(row[1])
    return dict(by_lemma)


def legacy_payloads(atlas, lemma, frozen_slugs, *, slugs_by_lemma=None):
    lemma_slugs = (
        slugs_by_lemma.get(lemma, set())
        if slugs_by_lemma is not None
        else {row[0] for row in atlas.execute("SELECT slug FROM articles WHERE lemma=?", (lemma,))}
    )
    slugs = sorted(lemma_slugs | set(frozen_slugs))
    for slug in slugs:
        for table, labels in (("articles", "NULL"), ("article_provenance", "source_family")):
            rows = atlas.execute(f"SELECT *,{labels} AS parity_label FROM {table} WHERE slug=? ORDER BY rowid", (slug,))
            for index, row in enumerate(rows):
                record = dict(row)
                yield slug, f"{table}:{index}", "header", record.pop("parity_label"), record
        for row in atlas.execute(
            "SELECT alias,kind,source,visibility FROM aliases WHERE target_slug=? ORDER BY alias,kind", (slug,)
        ):
            yield slug, f"aliases:{row['kind']}:{row['alias']}", "aliases", row["source"], dict(row)
        for row in atlas.execute("SELECT section,source,payload_json FROM enrichment WHERE slug=? ORDER BY section",
                                 (slug,)):
            yield slug, "enrichment", row["section"], row["source"], json.loads(row["payload_json"])
        for row in atlas.execute(
            "SELECT related_slug,entry_type,relation,component_role,provenance "
            "FROM related_entries WHERE slug=? ORDER BY related_slug,relation,provenance", (slug,),
        ):
            locator = f"related_entries:{row['related_slug']}:{row['relation']}:{row['provenance']}"
            yield slug, locator, "related_entries", None, dict(row)
        for row in atlas.execute("SELECT payload_json FROM article_payloads WHERE slug=?", (slug,)):
            payload = json.loads(row["payload_json"])
            if not isinstance(payload, dict) or not isinstance(payload.get("sections", {}), dict):
                raise Refusal("malformed_atlas_payload")
            sections = payload.get("sections", {})
            for section, value in sorted(sections.items()):
                label = value.get("source") if isinstance(value, dict) else None
                yield slug, "article_payloads/sections", section, label, value
            yield slug, "article_payloads", "header", None, {
                key: value for key, value in payload.items() if key != "sections"
            }


def parity(payloads, values, bound_slug):
    """Conserve all Atlas payload paths, even when they are ineligible to render."""
    published = defaultdict(set)
    for value in values:
        key = value["field"], value["source_label"]
        published[key].update(digest(leaf) for _, _, leaf in leaves(value["value"]))
    out = []
    for slug, table, section, label, payload in payloads:
        field = LEGACY_FIELDS.get(section, section)
        counts = Counter()
        value_rows = []
        for pointer, leaf_label, leaf in leaves(payload, label=label):
            leaf_digest = digest(leaf)
            status = "withheld"
            reason = "legacy_value_provenance_unverified"
            if slug != bound_slug:
                reason = "atlas_slug_unbound"
            elif leaf is None or leaf == "" or isinstance(leaf, (dict, list)):
                status, reason = "missing", "empty_legacy_value"
            elif "wordnet" in str(leaf_label).casefold():
                reason = "source_facet_not_permitted"
            elif isinstance(leaf_label, str) and leaf_digest in published[field, leaf_label]:
                status, reason = "admitted", "exact_bound_value_and_label"
            counts[status] += 1
            value_rows.append({"pointer": pointer, "label": leaf_label, "sha256": leaf_digest,
                               "status": status, "reason": reason,
                               "owner": None if status == "admitted" else OWNER})
        out.append({"slug": slug, "table": table, "section": section, "label": label, "counts": dict(counts),
                    "values": value_rows})
    return out


def population(root, inventory):
    """Preserve every frozen ID and inventory row without minting release identities."""
    def read(relative):
        obj = foundation.load(root / relative)
        if not isinstance(obj, dict):
            raise Refusal("malformed_frozen_registry")
        return obj

    if not isinstance(inventory, dict) or not isinstance(inventory.get("rows"), list):
        raise Refusal("malformed_inventory")

    base = read("registry/atlas/identity/registry.json")
    by_id = {item["card_id"]: item for item in base["entries"]}
    row_cards = defaultdict(set)
    slices = defaultdict(set)
    for number in range(2, 7):
        manifest = read(f"registry/atlas/a1-v1-slice{number}.json")
        if manifest["inventory_sha256"] != digest(inventory):
            raise Refusal("slice_inventory_digest_mismatch")
        companion = read(f"registry/atlas/identity/a1-v1-slice{number}.json")
        by_id.update((item["card_id"], item) for item in companion.get("entries", []))
        for card_id in manifest["card_ids"]:
            slices[card_id].add(number)
        bindings = manifest.get("row_card_ids", {})
        if not isinstance(bindings, dict):
            raise Refusal("malformed_frozen_registry")
        for row_id, card_id in bindings.items():
            row_cards[row_id].add(card_id)
    # Read the approved pilot pairing whether or not the release files are checked out.
    path = "data/datasets/word-cards/releases/v0.1.0-pilot/pairing-atlas0.json"
    try:
        pairing_bytes = subprocess.check_output(["git", "-C", str(root), "show", f"HEAD:{path}"], timeout=30)
    except subprocess.SubprocessError as error:
        raise Refusal("frozen_pilot_pairing_unavailable") from error
    pairing = json.loads(pairing_bytes)
    if not isinstance(pairing, dict) or not isinstance(pairing.get("entries"), list):
        raise Refusal("malformed_frozen_pairing")
    pilot = read("registry/atlas/pilot/pilot-v1.json")["selection"]
    pilot_rows = {record["locator"]: record["raw_row"] for record in pilot["source_records"]
                  if record["table"] == "ulif_dictua_entries"}
    by_slug = {}
    for row in pairing["entries"]:
        if not isinstance(row, dict):
            raise Refusal("malformed_frozen_pairing")
        card_id = row["card_id"]
        slices[card_id].add(1)
        if row["status"] == "paired":
            locator = row.get("atlas0_slug")
            if not isinstance(locator, str) or not locator.startswith("atlas0:slug:"):
                raise Refusal("malformed_frozen_pairing")
            by_slug[card_id] = locator.removeprefix("atlas0:slug:")
    cards = {}
    for card_id, numbers in sorted(slices.items()):
        if re.fullmatch(r"wc_[a-z0-9]{12}", card_id) is None:
            raise Refusal("invalid_frozen_card_id")
        key = by_id[card_id]["key_at_creation"]
        source_keys = key["source_keys"]
        if not isinstance(key["spelling"], str) or not isinstance(source_keys, list) or any(
            not isinstance(item, dict) or not isinstance(item.get("key"), str) for item in source_keys
        ):
            raise Refusal("malformed_frozen_registry")
        entry_ids = [item["key"].removeprefix("vesum:entry:") for item in source_keys
                     if item["source_id"] == "vesum" and item["key"].startswith("vesum:entry:")]
        anchors = [pilot_rows[item["key"]] for item in source_keys if item["key"] in pilot_rows]
        cards[card_id] = {"lemma": key["spelling"], "entry_ids": {int(item) for item in entry_ids},
                          "ulif_anchor": anchors[0] if len(anchors) == 1 else None,
                          "slices": sorted(numbers), "rows": [],
                          "frozen_slug": by_slug.get(card_id)}
    by_entry = defaultdict(list)
    for card_id, card in cards.items():
        for entry in card["entry_ids"]:
            by_entry[card["lemma"], entry].append(card_id)
    gaps = defaultdict(list)
    for row in inventory["rows"]:
        if not isinstance(row, dict) or not isinstance(row.get("mapping"), dict):
            raise Refusal("malformed_inventory_row")
        mapping = row["mapping"]
        lemma = mapping.get("lemma") or row["key"]
        if not isinstance(lemma, str) or not isinstance(row["key"], str):
            raise Refusal("malformed_inventory_row")
        entry = mapping.get("entry_id")
        ids = row_cards[row["id"]].copy()
        pilot_mapping = mapping.get("pilot", {})
        if not isinstance(pilot_mapping, dict):
            raise Refusal("malformed_inventory_row")
        pilot_id = pilot_mapping.get("card_id")
        if not ids and pilot_id in cards:
            ids.add(pilot_id)
        if not ids and entry is not None:
            ids.update(by_entry[lemma, entry])
        if len(ids) == 1:
            card_id, = ids
            card = cards[card_id]
            if entry is not None and card["lemma"] == lemma:
                card["entry_ids"].add(entry)
            group = card["rows"]
        elif not ids and entry is not None:
            card_id = "candidate-" + digest((lemma, entry))[:20]
            card = cards.setdefault(card_id, {"lemma": lemma, "entry_ids": {entry}, "ulif_anchor": None,
                                              "slices": [], "rows": [], "frozen_slug": None})
            group = card["rows"]
        else:
            group = gaps[row["key"]]
        group.append({"id": row["id"], "disposition": mapping["kind"],
                      "reason": "multiple_card_bindings" if len(ids) > 1 else mapping["reason"],
                      "entry_id": entry})
    covered = Counter(row["id"] for rows in [*(card["rows"] for card in cards.values()), *gaps.values()] for row in rows)
    if covered != Counter(row["id"] for row in inventory["rows"]):
        raise Refusal("inventory_conservation_failed")
    return cards, dict(gaps)


def add_pilot_candidates(targets, words, inputs):
    """Project the pilot's planned senses alongside the frozen legacy rows."""
    if not isinstance(words, list) or any(
        not isinstance(word, dict) or not isinstance(word.get("id"), str) for word in words
    ):
        raise Refusal("malformed_pilot_word_evidence")
    planned = [word for word in words if word["id"] in PILOT_CITATION_TAGS]
    if Counter(word["id"] for word in planned) != Counter(PILOT_CITATION_TAGS.keys()):
        raise Refusal("pilot_word_evidence_missing_or_duplicate")
    existing = Counter((card["lemma"], entry) for card in targets.values() for entry in card["entry_ids"])
    for word in planned:
        word_id, lemma = word["id"], word.get("lemma")
        source = word.get("entry")
        if not isinstance(lemma, str) or not lemma or not isinstance(source, dict):
            raise Refusal(f"malformed_pilot_word_evidence:{word_id}")
        entry = source.get("entry_id")
        matches = {
            row["entry_id"] for row in inputs.vesum_forms(lemma)
            if row["word_form"] == lemma and row["tags"] == PILOT_CITATION_TAGS[word_id]
        }
        if source.get("source") != "vesum" or type(entry) is not int or matches != {entry}:
            raise Refusal(f"pilot_word_entry_mismatch:{word_id}")
        if existing[lemma, entry] > 1:
            raise Refusal(f"pilot_word_card_ambiguous:{word_id}")
        if not existing[lemma, entry]:
            card_id = "candidate-" + digest((lemma, entry))[:20]
            targets[card_id] = {"lemma": lemma, "entry_ids": {entry}, "ulif_anchor": None,
                                "slices": [], "rows": [], "frozen_slug": None}
            existing[lemma, entry] += 1


PILOT_SENSE_CHOICES_REL = "registry/atlas/pilot/a1-pilot-sense-choices.json"
PILOT_SENSE_CHOICES_SCHEMA = "atlas-a1-pilot-sense-choices.v1"


def load_pilot_sense_choices(root):
    """Load and validate reviewed pilot sense, ukreng-partition, and reading disambiguation data."""
    path = root / PILOT_SENSE_CHOICES_REL
    try:
        raw = (
            path.read_bytes() if path.is_file()
            else subprocess.check_output(["git", "-C", str(root), "show", f"HEAD:{PILOT_SENSE_CHOICES_REL}"], timeout=30)
        )
        doc = json.loads(raw)
    except (OSError, subprocess.SubprocessError, ValueError) as error:
        raise Refusal("pilot_sense_choices_unreadable") from error
    if not isinstance(doc, dict) or doc.get("schema_version") != PILOT_SENSE_CHOICES_SCHEMA:
        raise Refusal("malformed_pilot_sense_choices")
    sense_by_card = {}
    ukreng_by_card = {}
    readings_by_card = defaultdict(dict)
    raw_senses = doc.get("sense_choices")
    raw_ukreng = doc.get("ukreng_partition_choices")
    raw_readings = doc.get("example_reading_choices")
    if not all(isinstance(section, list) for section in (raw_senses, raw_ukreng, raw_readings)):
        raise Refusal("malformed_pilot_sense_choices")
    for item in raw_senses:
        if (not isinstance(item, dict)
                or not all(isinstance(item.get(k), str) and item[k] for k in (
                    "card_id", "lemma", "source_id", "source_entry", "source_key", "definition_prefix"))
                or type(item.get("vesum_entry_id")) is not int
                or type(item.get("sense_number")) is not int or item["sense_number"] < 1):
            raise Refusal("malformed_pilot_sense_choice")
        if "example_choices" in item:
            ex_choices = item["example_choices"]
            if (not isinstance(ex_choices, list) or not ex_choices or len(ex_choices) > examples.MAX_EXAMPLES):
                raise Refusal("malformed_pilot_example_choice")
            seen_locs = set()
            for ex_item in ex_choices:
                if (not isinstance(ex_item, dict)
                        or not all(isinstance(ex_item.get(k), str) and ex_item[k] for k in ("locator", "expected_text"))
                        or ex_item["locator"] in seen_locs):
                    raise Refusal("malformed_pilot_example_choice")
                seen_locs.add(ex_item["locator"])
        key = (item["card_id"], item["lemma"], item["vesum_entry_id"])
        if key in sense_by_card:
            raise Refusal(f"duplicate_pilot_sense_choice:{item['card_id']}")
        sense_by_card[key] = item
    for item in raw_ukreng:
        if (not isinstance(item, dict)
                or not all(isinstance(item.get(k), str) and item[k] for k in (
                    "card_id", "lemma", "source_locator", "partition", "evidence"))
                or type(item.get("vesum_entry_id")) is not int):
            raise Refusal("malformed_pilot_ukreng_choice")
        key = (item["card_id"], item["lemma"], item["vesum_entry_id"])
        if key in ukreng_by_card:
            raise Refusal(f"duplicate_pilot_ukreng_choice:{item['card_id']}")
        ukreng_by_card[key] = item
    for item in raw_readings:
        if (not isinstance(item, dict)
                or not all(isinstance(item.get(k), str) and item[k] for k in (
                    "card_id", "lemma", "example_locator", "expected_text"))
                or type(item.get("vesum_entry_id")) is not int
                or not isinstance(item.get("token_readings"), list) or not item["token_readings"]):
            raise Refusal("malformed_pilot_reading_choice")
        for tok in item["token_readings"]:
            if (not isinstance(tok, dict) or type(tok.get("token_index")) is not int or tok["token_index"] < 0
                    or type(tok.get("vesum_entry_id")) is not int
                    or not all(isinstance(tok.get(k), str) and tok[k] for k in ("surface", "lemma", "pos"))):
                raise Refusal("malformed_pilot_reading_token")
        card_key = (item["card_id"], item["lemma"], item["vesum_entry_id"])
        if item["example_locator"] in readings_by_card[card_key]:
            raise Refusal(f"duplicate_pilot_reading_choice:{item['card_id']}")
        readings_by_card[card_key][item["example_locator"]] = item
    return {"sense": sense_by_card, "ukreng": ukreng_by_card, "readings": dict(readings_by_card), "doc": doc}


def _stream_build(root, inventory, register, *, on_card, on_gap):
    store_paths = {name: assembly.store_path(name, None) for name in ("sources", "vesum", "atlas")}
    targets, gaps = population(root, inventory)
    with ExitStack() as stack:
        sources, vesum, atlas = (foundation.readonly(stack, store_paths[name]) for name in ("sources", "vesum", "atlas"))
        raw = foundation.readonly(stack, assembly.raw_cache_path(store_paths["sources"]))
        inputs = src.PilotSources(sources, vesum, raw, store_data_dir(store_paths["sources"]).parent)
        actual = dict(vesum.execute("SELECT key,value FROM vesum_build_metadata"))
        expected = inventory["sources"]["vesum_pipeline_identity"]
        if not isinstance(expected, dict) or not expected or any(
            actual.get(key) != value for key, value in expected.items()
        ):
            raise Refusal("vesum_import_drift")
        word_evidence_rel = "curriculum/l2-uk-en/evidence/a1/_words.yaml"
        word_evidence = root / word_evidence_rel
        try:
            raw_words = (
                word_evidence.read_bytes() if word_evidence.is_file()
                else subprocess.check_output(["git", "-C", str(root), "show", f"HEAD:{word_evidence_rel}"], timeout=30)
            )
            document = yaml.safe_load(raw_words)
        except (OSError, subprocess.SubprocessError, yaml.YAMLError) as error:
            raise Refusal("pilot_word_evidence_unreadable") from error
        add_pilot_candidates(targets, document.get("words") if isinstance(document, dict) else None, inputs)
        pilot_choices = load_pilot_sense_choices(root)
        inputs._use("projection:pilot_sense_choices", pilot_choices["doc"])
        books = foundation.load_register(root / "docs/l2-uk-direct/textbook-selection.yaml")["sources"]
        return _stream_population(
            targets, gaps, inputs, atlas, register, digest(inventory), books,
            pilot_choices=pilot_choices, on_card=on_card, on_gap=on_gap,
        )


def build(root, inventory, register):
    cards, inventory_gaps = [], []
    meta = _stream_build(root, inventory, register, on_card=cards.append, on_gap=inventory_gaps.append)
    return {
        "schema_version": "atlas-a1-word-card-preview.v2",
        "inventory_sha256": meta["inventory_sha256"],
        "source_reads_sha256": meta["source_reads_sha256"],
        "cards": cards,
        "inventory_gaps": inventory_gaps,
        "counts": meta["counts"],
    }


def field_ledger(values, observations, holds):
    """Account for each checked field, including incomplete sets of values."""
    rows = {}
    for field, sources in GAP_SOURCES.items():
        admitted = [value for value in values if value["field"] == field]
        field_holds = {f"required_{field}"}
        if field == "definition_uk":
            field_holds.add("required_definition_per_sense")
        if field == "paradigm":
            field_holds.add("required_paradigm_unmapped_slots")
        reasons = [reason for reason in holds if reason in field_holds]
        if field == "examples" and reasons:
            observed = {item["reason"] for item in observations if item["field"] == field}
            if examples.SENSE_UNDECIDABLE in observed:
                reasons.append(examples.SENSE_UNDECIDABLE)
        if not admitted and not reasons:
            continue
        rows[field] = {
            "outcome": "held" if reasons else "filled",
            "reasons": reasons,
            "sources_searched": {
                source: {
                    "admitted": sum(value["source_id"] == source for value in admitted),
                    "reasons": dict(Counter(item["reason"] for item in observations
                                            if item["field"] == field and item["source"] == source)),
                }
                for source in sources
            },
        }
    return rows


def _stream_population(
    targets, gaps, inputs, atlas, register, inventory_sha256, books, *,
    pilot_choices=None, on_card, on_gap,
):
    sense_choices = pilot_choices["sense"] if pilot_choices else {}
    ukreng_choices = pilot_choices["ukreng"] if pilot_choices else {}
    reading_choices = pilot_choices["readings"] if pilot_choices else {}
    datasets = Counter()
    # PULS is small. Index every exact folded hit once so a result limit
    # cannot conceal a conflicting row for the same spelling.
    puls_by_word = defaultdict(list)
    example_puls_by_word = defaultdict(list)
    for row in map(dict, inputs.sources.execute("SELECT * FROM puls_cefr ORDER BY id")):
        word = _fold_dict_key(row["word"])
        puls_by_word[word].append(row)
        variants = word.split(",") if row["pos"] in examples.FUNCTION_LABELS else (word,)
        keys = {normalize_evidence_form(variant.strip()) for variant in variants}
        if all(examples.UK_TOKEN_RE.fullmatch(key) for key in keys):
            for key in sorted(keys):
                example_puls_by_word[key].append(row)
    inputs._use("projection:examples:puls", example_puls_by_word)
    atlas_slugs_by_lemma = _atlas_slugs_by_lemma(atlas)
    by_spelling = Counter(_fold_dict_key(card["lemma"]) for card in targets.values())
    # A frozen ULIF anchor belongs to its own card. No other card may bind it.
    anchors = Counter(card["ulif_anchor"]["id"] for card in targets.values() if card["ulif_anchor"])
    if any(count > 1 for count in anchors.values()):
        raise Refusal("frozen_ulif_anchor_not_unique")
    example_gaps = {}
    cards_count = 0
    card_inventory_rows = 0
    holds_counts = Counter()
    obs_counts = Counter()
    assertion_counts = Counter()
    slices_counts = Counter()
    legacy_counts = Counter()
    legacy_by_reason = Counter()
    legacy_sections_count = 0
    atlas_enrichment_rows = 0

    def record_legacy(ledger):
        nonlocal legacy_sections_count, atlas_enrichment_rows
        legacy_sections_count += len(ledger)
        for section in ledger:
            if section["table"] == "enrichment":
                atlas_enrichment_rows += 1
            for item in section["values"]:
                legacy_counts[item["status"]] += 1
                legacy_by_reason[item["reason"]] += 1

    # Spill pass-1 rows through an anonymous unlinked file so memory stays flat
    # across the corpus example search regardless of population size.
    with tempfile.TemporaryFile(mode="w+b") as stage_file:
        for card_id, card in targets.items():
            lemma = card["lemma"]
            spelling = _fold_dict_key(lemma)
            entries = sorted(card["entry_ids"])
            target = entries[0] if len(entries) == 1 else None
            ukreng_choice = ukreng_choices.get((card_id, lemma, target)) if target is not None else None
            target, values, observations, holds = card_values(
                inputs, lemma, target, register, puls_by_word.get(spelling, []), by_spelling[spelling] == 1,
                card["ulif_anchor"], frozenset(anchors) - {card["ulif_anchor"]["id"] if card["ulif_anchor"] else None},
                ukreng_partition_choice=ukreng_choice,
            )
            if target is not None and target not in entries:
                entries.append(target)
            if target is None:
                holds.append("inventory_entry_unbound")
            vesum_rows = inputs.vesum_forms(lemma)
            singleton_vesum = len({row["entry_id"] for row in vesum_rows}) == 1
            choice_key = (card_id, lemma, target) if target is not None else None
            sense_choice = sense_choices.get(choice_key) if choice_key is not None else None
            if holds == ["required_examples"]:
                target_rows = [row for row in vesum_rows if row["entry_id"] == target]
                ex_choices = (
                    {item["locator"]: item["expected_text"] for item in sense_choice.get("example_choices", ())}
                    if sense_choice is not None else {}
                )
                example_gaps[card_id] = examples.ExampleGap(
                    lemma, target, target_rows[0]["pos"],
                    frozenset(normalize_evidence_form(row["word_form"]) for row in target_rows),
                    examples.bound_senses(values, VTS, inputs, sense_choice=sense_choice),
                    reading_choices=reading_choices.get(choice_key, {}),
                    example_choices=ex_choices,
                )
            elif sense_choice is not None and sense_choice.get("example_choices"):
                raise Refusal(f"pilot_example_choice_not_applied:{card_id}")
            stage_file.write(canonical([card_id, target, entries, values, observations, holds, singleton_vesum]) + b"\n")

        examples.search_corpora(list(example_gaps.values()), inputs, register, books, example_puls_by_word)
        example_fill = {
            "eligible": len(example_gaps),
            "filled": sum(bool(gap.values) for gap in example_gaps.values()),
            "literary_cards_filled": sum(any(row["source_id"] == examples.LITERARY for row in gap.values)
                                         for gap in example_gaps.values()),
        }

        stage_file.seek(0)
        for line in stage_file:
            card_id, target, entries, values, observations, holds, singleton_vesum = json.loads(line)
            card = targets[card_id]
            lemma = card["lemma"]
            if "required_examples" in holds:
                official = [item for item in observations if item["field"] == "definition_uk" and item["source"] == "sum20"]
                refusals = [("sum20", item["reason"], item["count"], item["locator"]) for item in official]
                if not refusals:
                    refusals = [("sum20", "no bound sense illustration", 0, None)]
                gap = example_gaps.pop(card_id, None)
                if gap is None:
                    refusals.extend((source, "other required sections are held", 0, None)
                                    for source in (examples.TEXTBOOKS, examples.LITERARY))
                else:
                    refusals.extend((source, reason, count, locator)
                                    for (source, reason), (count, locator) in gap.attempts.items())
                    if gap.values:
                        values.extend(gap.values)
                        holds.remove("required_examples")
                observations.extend({"field": "examples", "source": source, "status": "withheld" if locator else "missing",
                                     "reason": reason, "count": count, "locator": locator, "owner": OWNER}
                                    for source, reason, count, locator in refusals)
            frozen_slug = card["frozen_slug"]
            payloads = list(legacy_payloads(
                atlas, lemma, [frozen_slug] if frozen_slug else [], slugs_by_lemma=atlas_slugs_by_lemma,
            ))
            lemma_slugs = atlas_slugs_by_lemma.get(lemma, set())
            slug = None
            if frozen_slug and frozen_slug in lemma_slugs:
                slug = frozen_slug
            elif len(lemma_slugs) == 1 and target is not None and singleton_vesum:
                slug, = lemma_slugs
            if slug is None:
                observations.append({"field": "atlas", "source": "atlas", "status": "missing", "count": 0,
                                     "reason": "atlas_slug_unbound", "locator": None, "owner": OWNER})
            ledger = parity(payloads, values, slug)
            observed_sections = {section["section"] for section in ledger}
            observations.extend(
                {"field": section, "source": "atlas", "status": "missing", "count": 0,
                 "reason": "legacy_section_absent", "locator": None, "owner": OWNER}
                for section in sorted(ENRICHMENT_SECTIONS - observed_sections)
            )
            status = "held" if holds else "complete"
            datasets[status] += 1
            fields = field_ledger(values, observations, holds)
            datasets["code_fields_complete"] += not any(row["outcome"] == "held" for name, row in fields.items()
                                                         if name != "examples")
            card_holds = [{"reason": reason, "owner": OWNER} for reason in holds]
            card_obj = {
                "card_id": card_id, "lemma": lemma, "entry_ids": entries, "atlas_slug": slug,
                "slices": card["slices"], "inventory_rows": card["rows"], "status": status,
                "version": digest({"lemma": lemma, "entry_ids": entries, "values": values}),
                "values": values, "legacy": ledger, "observations": observations, "gap_ledger": fields,
                "holds": card_holds,
            }
            cards_count += 1
            card_inventory_rows += len(card["rows"])
            for row in card_holds:
                holds_counts[row["reason"]] += 1
            for row in observations:
                obs_counts[row["reason"]] += 1
            for row in values:
                assertion_counts["context_only" if row["scope"] == "context" else "supported"] += 1
            for number in card["slices"]:
                slices_counts[number] += 1
            record_legacy(ledger)
            on_card(card_obj)

    for key, rows in sorted(gaps.items()):
        gap_ledger = parity(legacy_payloads(atlas, key, [], slugs_by_lemma=atlas_slugs_by_lemma), [], None)
        record_legacy(gap_ledger)
        on_gap({"key": key, "rows": rows, "owner": OWNER, "legacy": gap_ledger})

    gap_rows_total = sum(map(len, gaps.values()))
    counts = {
        "cards": cards_count,
        "inventory_rows": card_inventory_rows + gap_rows_total,
        "inventory_gap_keys": len(gaps),
        "inventory_gap_rows": gap_rows_total,
        "complete": datasets["complete"],
        "held": datasets["held"],
        "code_fields_complete": datasets["code_fields_complete"],
        "example_fill": example_fill,
        "holds": dict(holds_counts),
        "source_observations": dict(obs_counts),
        "assertions": dict(assertion_counts),
        "legacy_values": dict(legacy_counts),
        "legacy_sections": legacy_sections_count,
        "atlas_enrichment_rows": atlas_enrichment_rows,
        "legacy_by_reason": dict(legacy_by_reason),
        "slices": dict(slices_counts),
    }
    return {
        "inventory_sha256": inventory_sha256,
        "source_reads_sha256": inputs.consumed_digest(),
        "counts": counts,
    }


def assemble_population(targets, gaps, inputs, atlas, register, inventory_sha256, books, *, pilot_choices=None):
    cards, inventory_gaps = [], []
    meta = _stream_population(
        targets, gaps, inputs, atlas, register, inventory_sha256, books,
        pilot_choices=pilot_choices, on_card=cards.append, on_gap=inventory_gaps.append,
    )
    return {
        "schema_version": "atlas-a1-word-card-preview.v2",
        "inventory_sha256": meta["inventory_sha256"],
        "source_reads_sha256": meta["source_reads_sha256"],
        "cards": cards,
        "inventory_gaps": inventory_gaps,
        "counts": meta["counts"],
    }


def render_value(value):
    if isinstance(value, str):
        return escape(value)
    if isinstance(value, list):
        return "<ul>" + "".join(f"<li>{render_value(item)}</li>" for item in value) + "</ul>"
    if isinstance(value, dict):
        # Display only source text. Structural group numbers and extraction metadata stay in the ledger.
        if "rows" in value:
            return render_value(value["rows"])
        if "left" in value and "right" in value:
            return render_value([value["left"], value["right"]])
        if "text" in value:
            return render_value(value["text"])
        return render_value(list(value.values()))
    return escape(str(value))


def stress_readings(value):
    """Display each accepted reading of a doubly stressed headword."""
    return " / ".join(src.stress_forms(value))


def render_card(card):
    head = card["lemma"]
    values = defaultdict(list)
    for value in card["values"]:
        values[value["field"]].append(value)
    stress = values["stress"]
    if stress:
        head = stress_readings(stress[0]["value"])

    def render_item(item):
        # A doubly stressed dictionary head shows each attested reading.
        # The ledger keeps the exact source spelling.
        body = escape(stress_readings(item["value"])) if item["field"] == "stress" else render_value(item["value"])
        if item["field"] == "wiki_reference":
            body = f'<a href="{body}" rel="noreferrer">{escape(item["source_label"])}</a>'
        label = escape(item["source_label"])
        if item.get("source_id") == examples.LITERARY:
            body = f"<q>{body}</q>"
            label += f' · <a href="{examples.UKRLIB_URL}" rel="noreferrer">УкрЛіб</a>'
        if item["scope"] == "slot":
            label += f" · {escape(item['source_key'])}"
        return (f'<li data-value="{digest(item)}" data-scope="{item["scope"]}">'
                f'<div class="quote">{body}</div><small>{label}</small></li>')

    sections = []
    if stress:
        sections.append("<section><h2>Stress</h2><ul>" + "".join(map(render_item, stress)) + "</ul></section>")
    for field, title in SECTION_ORDER:
        if values[field]:
            sections.append(f"<section><h2>{title}</h2><ul>" + "".join(map(render_item, values[field])) + "</ul></section>")
    for item in values["soviet_colonization_context"]:
        risk = item["value"]["sovietization_risk"]
        badge = (f"<p><strong>Risk {risk}</strong> · Soviet ideological framing present.</p>" if risk > 0 else "")
        sections.append(
            '<details class="occupation-context"><summary>СУМ-11 · Soviet-era dictionary, occupation context</summary>'
            + badge + "<ul>" + render_item(item) + "</ul></details>"
        )
    displayed = {"stress", "soviet_colonization_context", *(field for field, _ in SECTION_ORDER)}
    if {value["field"] for value in card["values"]} - displayed:
        raise Refusal("unrendered_source_section")
    notice = ""
    if card.get("status") == "held":
        reasons = "".join(f"<li>{escape(hold['reason'].replace('_', ' '))}</li>" for hold in card["holds"])
        definition = card.get("gap_ledger", {}).get("definition_uk", {})
        if (definition.get("outcome") == "held"
                and VTS_NOT_CAPTURED in definition["sources_searched"][VTS]["reasons"]):
            reasons += f"<li>{VTS_NOT_CAPTURED}</li>"
        notice = f'<aside aria-label="Card status"><strong>Held · incomplete card</strong><ul>{reasons}</ul></aside>'
    return render_page(head, '<p><a href="./index.html">A1 word cards</a></p>' + notice + "".join(sections))


def render_page(title, body):
    title = escape(title)
    return (
        '<!doctype html><html lang="en"><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex">'
        f'<title>{title}</title><style>'
        'html{color-scheme:light dark}body{font:1rem/1.6 system-ui;max-width:65ch;margin:2rem auto;padding:0 1rem}'
        'section,details{border-top:1px solid #8886;padding:.5rem 0}small{display:block;margin-bottom:.85rem}'
        '.quote{white-space:pre-wrap;overflow-wrap:anywhere}summary{cursor:pointer}'
        'aside{border:1px solid currentColor;border-radius:.5rem;padding:1rem;margin:1rem 0}</style>'
        f'<main><h1>{title}</h1>{body}</main></html>'
    )


def projections(result):
    complete = [card for card in result["cards"] if card["status"] == "complete"]
    held = [card for card in result["cards"] if card["status"] == "held"]
    descriptions = []
    for card in held:
        reasons = ", ".join(row["reason"].removeprefix("required_").replace("_", " ") for row in card["holds"])
        descriptions.append(f'<li><a href="./held-{card["card_id"]}.html">{escape(card["lemma"])}</a>'
                            f' · {escape(reasons)}</li>')
    links = [f'<li><a href="./{card["card_id"]}.html">{escape(card["lemma"])}</a></li>' for card in complete]
    return {
        "index.html": render_page("A1 word cards", f"<p>{len(complete)} complete · {len(held)} held</p><ul>"
                                  + "".join(links) + "</ul><details><summary>Held cards</summary><ul>"
                                  + "".join(descriptions) + "</ul></details>"),
        **{card["card_id"] + ".html": render_card(card) for card in complete},
        **{"held-" + card["card_id"] + ".html": render_card(card) for card in held},
    }


def _write_private_bytes(path: Path, data: bytes) -> None:
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())


def run(root, args):
    if args.sources.suffix != ".json" or args.output.suffix != ".json":
        raise Refusal("source_pin_and_output_must_be_json")
    if not args.check:
        assembly.require_host_only([args.output, args.site_output, *([args.sources] if args.capture_sources else [])])
    inventory = foundation.load(root / "registry/atlas/a1-v1-inventory.json")
    register = foundation.load_register(root / "docs/sources/permissions-register.yaml")

    output_hash = hashlib.sha256()
    output_mismatch = False
    page_mismatch = False
    missing_paths: list[Path] = []
    expected_pages: set[Path] = set()
    page_names: list[str] = []
    links: list[str] = []
    descriptions: list[str] = []
    first_card = True
    first_gap = True

    tmp_output: Path | None = None
    tmp_site: Path | None = None
    site_existed = args.site_output.exists()

    try:
        with ExitStack() as stack:
            gaps_spool = stack.enter_context(tempfile.TemporaryFile(mode="w+b"))
            if args.check:
                compare_stream = (
                    stack.enter_context(args.output.open("rb"))
                    if args.output.is_file() else None
                )
                if compare_stream is None:
                    missing_paths.append(args.output)
                out_stream = None
            else:
                args.output.parent.mkdir(parents=True, exist_ok=True)
                fd, raw_tmp = tempfile.mkstemp(prefix=f".{args.output.name}.", dir=args.output.parent)
                tmp_output = Path(raw_tmp)
                out_stream = stack.enter_context(os.fdopen(fd, "wb"))
                os.fchmod(out_stream.fileno(), 0o600)
                args.site_output.mkdir(parents=True, exist_ok=True)
                tmp_site = Path(tempfile.mkdtemp(prefix=".preview-staging.", dir=args.site_output))
                compare_stream = None

            def emit_json(chunk: bytes) -> None:
                nonlocal output_mismatch
                output_hash.update(chunk)
                if out_stream is not None:
                    out_stream.write(chunk)
                elif compare_stream is not None and not output_mismatch:
                    existing_chunk = compare_stream.read(len(chunk))
                    if existing_chunk != chunk:
                        output_mismatch = True

            def handle_page(name: str, html_bytes: bytes) -> None:
                nonlocal page_mismatch
                target = args.site_output / name
                if target in expected_pages:
                    raise Refusal("projection_paths_overlap")
                expected_pages.add(target)
                page_names.append(name)
                if args.check:
                    if not target.is_file():
                        missing_paths.append(target)
                    elif not page_mismatch and target.read_bytes() != html_bytes:
                        page_mismatch = True
                else:
                    assert tmp_site is not None
                    _write_private_bytes(tmp_site / name, html_bytes)

            def on_card(card: dict) -> None:
                nonlocal first_card
                if not first_card:
                    emit_json(b",")
                first_card = False
                emit_json(canonical(card))
                if card["status"] == "complete":
                    name = card["card_id"] + ".html"
                    links.append(f'<li><a href="./{card["card_id"]}.html">{escape(card["lemma"])}</a></li>')
                else:
                    name = "held-" + card["card_id"] + ".html"
                    reasons = ", ".join(row["reason"].removeprefix("required_").replace("_", " ")
                                        for row in card["holds"])
                    descriptions.append(
                        f'<li><a href="./held-{card["card_id"]}.html">{escape(card["lemma"])}</a>'
                        f' · {escape(reasons)}</li>'
                    )
                handle_page(name, render_card(card).encode("utf-8"))

            def on_gap(gap: dict) -> None:
                nonlocal first_gap
                if not first_gap:
                    gaps_spool.write(b",")
                first_gap = False
                gaps_spool.write(canonical(gap))

            emit_json(b'{"cards":[')
            meta = _stream_build(root, inventory, register, on_card=on_card, on_gap=on_gap)
            emit_json(b'],"counts":' + canonical(meta["counts"]) + b',"inventory_gaps":[')
            gaps_spool.seek(0)
            while chunk := gaps_spool.read(65_536):
                emit_json(chunk)
            emit_json(
                b'],"inventory_sha256":' + canonical(meta["inventory_sha256"])
                + b',"schema_version":' + canonical("atlas-a1-word-card-preview.v2")
                + b',"source_reads_sha256":' + canonical(meta["source_reads_sha256"])
                + b"}\n"
            )
            if compare_stream is not None and not output_mismatch and compare_stream.read(1):
                output_mismatch = True
            if out_stream is not None:
                out_stream.flush()
                os.fsync(out_stream.fileno())

            index_html = render_page(
                "A1 word cards",
                f"<p>{len(links)} complete · {len(descriptions)} held</p><ul>"
                + "".join(links) + "</ul><details><summary>Held cards</summary><ul>"
                + "".join(descriptions) + "</ul></details>",
            ).encode("utf-8")
            handle_page("index.html", index_html)

        file_paths = [args.output, *expected_pages]
        if len(set(file_paths)) != len(expected_pages) + 1 or args.sources.resolve() in {
            path.resolve() for path in file_paths
        }:
            raise Refusal("projection_paths_overlap")
        # The freeze pins the exact result of store replay, including absences and refusals.
        pin = canonical({
            "inventory_sha256": meta["inventory_sha256"],
            "source_reads_sha256": meta["source_reads_sha256"],
            "projection_sha256": output_hash.hexdigest(),
        }) + b"\n"
        if args.capture_sources:
            if args.sources.exists() and args.sources.read_bytes() != pin:
                raise Refusal("frozen_source_pin_already_exists")
        elif args.sources.read_bytes() != pin:
            raise Refusal("frozen_source_replay_mismatch")
        existing = set(args.site_output.glob("*.html"))
        if existing - expected_pages:
            raise Refusal("unexpected_preview_pages_use_fresh_directory")
        if args.check:
            if missing_paths:
                missing_paths[0].read_bytes()
            if output_mismatch or page_mismatch:
                raise Refusal("delivered_output_mismatch")
        else:
            assembly.require_host_only([*file_paths, *([args.sources] if args.capture_sources else [])])
            assert tmp_output is not None and tmp_site is not None
            os.replace(tmp_output, args.output)
            tmp_output = None
            for name in page_names:
                os.replace(tmp_site / name, args.site_output / name)
            if args.capture_sources:
                foundation.atomic_write(args.sources, pin, mode=0o600)
        return meta["counts"]
    finally:
        if tmp_output is not None and tmp_output.exists():
            tmp_output.unlink()
        if tmp_site is not None and tmp_site.exists():
            shutil.rmtree(tmp_site, ignore_errors=True)
        if not args.check and not site_existed and args.site_output.exists():
            with suppress(OSError):
                args.site_output.rmdir()
