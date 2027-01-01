"""Convert A1 v9 cards (`word-card.v3`) into shared word cards (`schemas/word-card-v1.schema.json`).

Runs right after A1 decisions and example admission, before page selection. Preserves `wc_` ids,
lasting `ws_` sense ids (never promoting local `s1`/`s2` numbers), decisions, source locators,
holds, other senses, unshown/withheld forms, waiting idioms, and outcomes across all 27 v10 groups.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from contextlib import ExitStack
from pathlib import Path
from typing import Any

from scripts.atlas import word_card_fields as fields_mod
from scripts.atlas import word_card_resolver as resolver
from scripts.atlas.a1_v9 import build as a1_build
from scripts.atlas.a1_v9 import idioms as a1_idioms
from scripts.atlas.a1_v9 import preview as a1_preview
from scripts.atlas.a1_v9 import sense_identity
from scripts.atlas.a1_v9.examples import MODEL_FAMILIES, display_text
from scripts.atlas.a1_v9.sources import Refusal, SourceReaders, digest, require, text_sha256
from scripts.atlas.a1_v9.words import ROOT, WORDS_FILE, normalize_key

RULES_VERSION = "a1-v9-shared-card.v1"
CARD_ID_RE = re.compile(r"^wc_[0-9a-hjkmnp-tv-z]{12}$")
SENSE_ID_RE = re.compile(r"^ws_[0-9a-hjkmnp-tv-z]{12}$")
REF_ID_RE = re.compile(r"^w[al]_[0-9a-f]{24}$")
REGIONAL_RE = re.compile(r"(?<![\w-])(?:діал|обл)\.", re.IGNORECASE)
STYLE_RE = re.compile(
    r"(?<![\w-])(?:(?:розм|книжн|заст|перен|жарт|ірон|зневажл|поет|фольк|уроч|вульг|лайл|архт|арх|іст|офіц"
    r"|канц|фам|пестл|згруб|евф|церк|жарг|прост|спец|бот|зоол|анат|мед|хім|фізл|фіз|грам|лінгв|муз|військ|юр"
    r"|техн|мор|спорт|мат|біол|геогр|геол|ек|етн|міф|політ|психол|рел|театр|філос|фін|фото|шах)\."
    r"|рідко(?:\.|(?=\s*(?:[,;.]|$))))",
    re.IGNORECASE,
)
TABLE_TO_SOURCE = {
    "sum20_articles": "sum20", "sum20_mirror_articles": "sum20_slovnyk_mirror",
    "slovnyk_me_entries": "vts_busel_slovnyk_me", "sum20": "sum20",
    "sum20_mirror": "sum20_slovnyk_mirror", "vts": "vts_busel_slovnyk_me",
    "textbooks": "textbooks", "literary_texts": "literary_corpus",
    "tatoeba": "tatoeba", "ulif": "ulif", "frazeolohichnyi_2003": "frazeolohichnyi",
}
LINEAGE: dict[str, tuple[str, int, list[str]]] = {
    "vesum": ("G-VESUM", 1, ["internal", "site", "dataset"]),
    "ulif": ("G-ULIF", 1, ["internal", "site", "dataset"]),
    "sum20": ("G-ULIF", 1, ["internal", "site", "dataset"]),
    "sum20_slovnyk_mirror": ("G-ULIF", 2, ["internal", "site"]),
    "vts_busel_slovnyk_me": ("G-VTS?", 2, ["internal", "site"]),
    "pravopys_2019": ("G-PRAVOPYS", 1, ["internal", "site", "dataset"]),
    "frazeolohichnyi": ("G-ULIF", 1, ["internal", "site", "dataset"]),
    "textbooks": ("G-TEXTBOOKS", 2, ["internal", "site", "dataset"]),
    "literary_corpus": ("G-LITERARY", 2, ["internal", "site"]),
    "tatoeba": ("G-TATOEBA", 2, ["internal", "site"]),
    "course_authored": ("G-PROJECT", 3, ["internal", "site", "dataset"]),
}
FAMILY_LANE = {"google": "gemini-agy", "openai": "gpt-codex", "anthropic": "claude"}
GENDER_CODE = {"чоловічий рід": "m", "жіночий рід": "f", "середній рід": "n"}
NOT_IN_INPUTS = ("collocations", "proverbs", "heritage_status", "etymology", "spelling_variants", "audio", "picture")
UNFINISHED = ("gloss_en", "synonyms", "antonyms", "paronyms", "word_family", "component_of")
NAME_NA = (
    "definition_uk", "examples", "government", "collocations", "synonyms", "antonyms",
    "proverbs", "style", "regional", "paronyms", "job_names", "diminutives", "word_family",
)
REASON_ORDER = ("sources_disagree", "does_not_apply", "no_evidence", "source_not_available", "extraction_not_finished")
ALL_DICT_SOURCES = ("sum20", "sum20_slovnyk_mirror", "vts_busel_slovnyk_me")
UNRESOLVED_HOLDS = frozenset({
    "held:meaning_form_link_unreviewed", "held:meaning_form_link_unresolved",
    "held:homonym_ulif_entry_missing", "held:ulif_homonyms_unseparated",
})


def _norm(text: str) -> str:
    return " ".join(unicodedata.normalize("NFC", text).split())


def _nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _ulif_entries(ulif: Any) -> list[dict[str, Any]]:
    if not isinstance(ulif, dict):
        return []
    raw = ulif.get("by_aspect") or ulif.get("entries") or ([ulif] if ulif.get("ulif_entry_id") else [])
    return [
        {"ulif_entry_id": int(x["ulif_entry_id"]), "headword": str(x["headword"]),
         "label": str(x.get("label") or ""), "sha256": str(x["sha256"])}
        for x in raw
        if isinstance(x, dict) and isinstance(x.get("ulif_entry_id"), int) and x["ulif_entry_id"] > 0
        and _nonempty(x.get("sha256")) and _nonempty(x.get("headword"))
    ]


def _source_from_evidence(ev: str) -> tuple[str, str]:
    require(_nonempty(ev), "value_without_source:evidence")
    if ev.startswith(("ulif_forms:", "ulif_dictua_entries:", "ulif_paradigm")):
        return "ulif", ev
    if ev == "stress_overrides":
        return "course_authored", "stress_overrides:reviewed"
    if ev.startswith("pravopys_2019"):
        return "pravopys_2019", ev
    for prefix, src in (
        ("sum20_mirror_head:", "sum20_slovnyk_mirror"), ("sum20_mirror_phrase:", "sum20_slovnyk_mirror"),
        ("sum20_head:", "sum20"), ("sum20_phrase:", "sum20"),
        ("vts_head:", "vts_busel_slovnyk_me"), ("vts_phrase:", "vts_busel_slovnyk_me"),
    ):
        if ev.startswith(prefix):
            return src, ev.removeprefix(prefix)
    table = ev.split(":", 1)[0]
    if table in TABLE_TO_SOURCE:
        return TABLE_TO_SOURCE[table], ev
    raise Refusal(f"value_without_source:unknown_evidence:{ev}")


def _form_display(form: dict[str, Any]) -> str:
    stress = form.get("stress") or {}
    if stress.get("state") == "marked" and stress.get("readings"):
        return " / ".join(str(r["reading"]) for r in stress["readings"])
    return str(form["plain"])


def _canonical_link(
    link_type: str, endpoints: list[dict[str, Any]], basis: str, assertion_ids: list[str], *, derived_by: str | None = None
) -> dict[str, Any]:
    symmetric = link_type in {"aspect_pair", "homograph_of", "stress_variant_of", "synonym", "antonym"}
    rank = {"imperfective": 0, "perfective": 1}
    ordered = sorted(endpoints, key=lambda e: (rank.get(e.get("role", ""), 9), e["id"])) if symmetric else endpoints
    key = "|".join(f"{e['id']}:{e['role']}" if e.get("role") else e["id"] for e in ordered)
    link: dict[str, Any] = {
        "link_id": "wl_" + hashlib.sha256(f"{link_type}|{key}".encode()).hexdigest()[:24],
        "type": link_type, "endpoints": ordered, "basis": basis,
        "assertion_ids": sorted(set(assertion_ids)), "state": "active" if assertion_ids else "suppressed",
    }
    if derived_by:
        link["derived_by"] = derived_by
    return link


def _expect_dict(val: Any, label: str, *, allow_none: bool = True) -> dict[str, Any]:
    if val is None and allow_none:
        return {}
    require(isinstance(val, dict), f"malformed_{label}:expected_object")
    assert isinstance(val, dict)
    return val


def _expect_list(val: Any, label: str, *, allow_none: bool = True) -> list[Any]:
    if val is None and allow_none:
        return []
    require(isinstance(val, list), f"malformed_{label}:expected_list")
    assert isinstance(val, list)
    return val


def validate_outcomes(card: dict[str, Any]) -> None:
    """Refuse any shared card that leaves any expected subject/field/slot or group without an outcome."""
    outcomes = card.get("field_outcomes")
    require(isinstance(outcomes, list) and len(outcomes) >= len(fields_mod.FIELD_GROUPS), "field_without_outcome:empty")
    assert isinstance(outcomes, list)
    covered: set[str] = set()
    actual_keys: set[tuple[str, str, str | None]] = set()
    for row in outcomes:
        require(isinstance(row, dict) and _nonempty(row.get("subject")) and _nonempty(row.get("field")), "field_without_outcome:malformed")
        field = str(row["field"])
        require(field in fields_mod.GROUP_OF, f"field_without_outcome:unknown:{field}")
        if "reason" in row:
            require(_nonempty(row.get("reason")), f"field_without_outcome:blank_reason:{field}")
        else:
            refs = row.get("evidence_refs")
            require(isinstance(refs, list) and bool(refs) and all(REF_ID_RE.fullmatch(str(r)) for r in refs), f"field_without_outcome:no_evidence_refs:{field}")
        covered.add(fields_mod.GROUP_OF[field])
        actual_keys.add((str(row["subject"]), field, str(row["slot"]) if row.get("slot") is not None else None))
    missing = sorted(set(fields_mod.FIELD_GROUPS) - covered)
    require(not missing, "field_without_outcome:" + ",".join(missing))
    expected_keys = {(str(r["subject"]), str(r["field"]), str(r["slot"]) if r.get("slot") is not None else None) for r in fields_mod.field_outcomes(card)}
    missing_rows = sorted(f"{s}:{f}" + (f":{sl}" if sl is not None else "") for s, f, sl in expected_keys - actual_keys)
    require(not missing_rows, "field_without_outcome:" + ",".join(missing_rows))


def _check_lasting_id(raw: Any, label: str) -> str | None:
    if raw is None:
        return None
    require(isinstance(raw, str) and SENSE_ID_RE.fullmatch(raw), f"local_sense_id_as_lasting:{label}:{raw}")
    return str(raw)


def _validate_supplied_lasting_ids(record: dict[str, Any], sense_ids: dict[str, str] | None = None) -> None:
    """Validate any caller-supplied lasting sense IDs before sense-registry attachment can overwrite them."""
    require(isinstance(record, dict), "card_malformed")
    if sense_ids is not None:
        require(isinstance(sense_ids, dict), "malformed_sense_ids:expected_object")
        for local_sid, raw_ws in sense_ids.items():
            _check_lasting_id(raw_ws, str(local_sid))
    for idx, sense in enumerate(_expect_list(record.get("senses"), "senses"), 1):
        s_obj = _expect_dict(sense, f"senses[{idx}]", allow_none=False)
        local_sid = str(s_obj.get("sense_id") or f"index:{idx}")
        lasting = _expect_dict(s_obj.get("lasting"), f"senses[{idx}].lasting")
        _check_lasting_id(lasting.get("sense_id"), local_sid)
        _check_lasting_id(lasting.get("parent_sense_id"), f"{local_sid}:parent")


def _validate_cross_reference(xref: Any, local_sid: str) -> dict[str, Any]:
    obj = _expect_dict(xref, f"cross_reference:{local_sid}", allow_none=False)
    if obj.get("status") == "resolved":
        require(
            str(obj.get("source") or "") in TABLE_TO_SOURCE and isinstance(obj.get("id"), int) and obj["id"] > 0
            and _nonempty(obj.get("definition")) and _nonempty(obj.get("definition_locator")) and _nonempty(obj.get("definition_sha256")),
            f"value_without_source:cross_reference:{local_sid}",
        )
    return obj


def to_shared_card(
    record: dict[str, Any], *, pins: dict[str, Any] | None = None, idioms: dict[str, Any] | None = None,
    linked_forms: list[dict[str, Any]] | None = None, decision_file_sha256: str | None = None, sense_ids: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Convert one finished or held `word-card.v3` record into a `word-card-v1.schema.json` card."""
    require(isinstance(record, dict), "card_malformed")
    raw_cid = record.get("card_id")
    require(isinstance(raw_cid, str) and CARD_ID_RE.fullmatch(raw_cid), f"card_id_invalid:{raw_cid}")
    assert isinstance(raw_cid, str)
    card_id: str = raw_cid
    raw_hw = record.get("headword")
    grammar = _expect_dict(record.get("grammar"), "grammar")
    raw_pos = grammar.get("pos")
    require(_nonempty(raw_hw) and _nonempty(raw_pos), "headword_or_pos_missing")
    assert isinstance(raw_hw, str) and isinstance(raw_pos, str)
    headword, pos = raw_hw, raw_pos
    _validate_supplied_lasting_ids(record, sense_ids)

    is_name = record.get("card_kind") == "name"
    card_kind = "proper_name" if is_name else ("mwe" if record.get("card_kind") == "phrase" else "lexeme")
    identity_in = _expect_dict(record.get("identity"), "identity")
    vesum_ids = [int(e) for e in _expect_list(identity_in.get("vesum_entry_ids"), "vesum_entry_ids") if isinstance(e, int) and e > 0]
    citation = identity_in.get("vesum_citation")
    ulif_list = _ulif_entries(identity_in.get("ulif"))
    dict_in = _expect_dict(identity_in.get("dictionary"), "identity.dictionary")
    dict_table = dict_in.get("source")
    dict_src = TABLE_TO_SOURCE.get(str(dict_table)) if dict_table else None
    dict_id, dict_sha = dict_in.get("id"), dict_in.get("sha256")
    dict_has_row = dict_src is not None and isinstance(dict_id, int) and dict_id > 0
    require(bool(vesum_ids) or bool(ulif_list) or dict_has_row, "value_without_source:spelling")

    pins = pins or {}
    v_sha = str(pins.get("vesum_build_sha256") or digest({"vesum": vesum_ids}))
    s_gen = str(pins.get("sources_generation") or "a1-v9-sources")
    v_snap, s_snap = f"vesum@{v_sha[:16]}", f"sources@{s_gen}"
    assertions: dict[str, dict[str, Any]] = {}

    def add(
        kind: str, subject_id: str, field: str, value: Any, value_norm: str, source_id: str, locator: str,
        *, snapshot: str | None = None, producer: dict[str, Any] | None = None,
        review: dict[str, Any] | None = None, mapping: dict[str, Any] | None = None,
    ) -> str:
        require(source_id in LINEAGE, f"value_without_source:unknown_source:{field}:{source_id}")
        require(_nonempty(locator), f"value_without_source:{field}")
        snap = snapshot or (v_snap if source_id == "vesum" else ("pravopys_2019@2019" if source_id == "pravopys_2019" else s_snap))
        group, tier, appears_in = LINEAGE[source_id]
        subj = {"kind": kind, "id": subject_id}
        aid = resolver.aid(source_id, snap, locator, subj, field, value_norm, RULES_VERSION)
        row: dict[str, Any] = {
            "assertion_id": aid, "subject": subj, "field": field, "value": value, "value_norm": value_norm,
            "source_id": source_id, "snapshot_id": snap, "locator": locator,
            "extraction_version": RULES_VERSION, "extraction_confidence": "high",
            "producer": producer or {"kind": "source_extract", "name": f"{source_id} a1_v9", "version": RULES_VERSION},
            "review": review or {"status": "none"},
            "licence_ref": {"register_source_id": source_id, "register_version": 2, "appears_in": list(appears_in)},
            "independence_group": group, "tier": tier, "status": "active",
        }
        if mapping:
            row["mapping"] = mapping
        assertions.setdefault(aid, row)
        return aid

    # Source keys, holds, notes
    cite_note = f"citation:{citation[0]}:{citation[1]}" if isinstance(citation, list) and len(citation) == 2 else ""
    source_keys: list[dict[str, Any]] = [
        {"source_id": "vesum", "key": f"vesum:entry:{eid}", "snapshot_id": v_snap, **({"match_note": cite_note} if cite_note else {})}
        for eid in vesum_ids
    ] + [
        {"source_id": "ulif", "key": f"ulif:entry:{u['ulif_entry_id']}", "snapshot_id": f"ulif@sha256:{u['sha256'][:16]}",
         "match_note": f"{u['headword']}|{u['label']}"}
        for u in ulif_list
    ]
    dict_snap = f"{dict_src}@sha256:{str(dict_sha)[:16]}" if dict_src and _nonempty(dict_sha) else None
    if dict_has_row:
        assert dict_src is not None
        source_keys.append({"source_id": dict_src, "key": f"{dict_table}:{dict_id}:{dict_in.get('partition') or 'article'}", **({"snapshot_id": dict_snap} if dict_snap else {})})
    dict_redirect = dict_in.get("redirect")
    if dict_redirect is not None:
        redir_obj = _expect_dict(dict_redirect, "dictionary.redirect", allow_none=False)
        require(_nonempty(redir_obj.get("from")) and _nonempty(redir_obj.get("to")), "value_without_source:dictionary_redirect")
        r_src, r_loc = _source_from_evidence(str(redir_obj["from"]))
        r_row_key = r_loc.split()[0]
        source_keys.append({"source_id": r_src, "key": f"{r_row_key}:redirect", "match_note": f"redirect_to:{redir_obj['to']}"})

    pub = _expect_dict(record.get("publication"), "publication")
    holds = list(_expect_list(pub.get("holds"), "publication.holds"))
    blockers = list(_expect_list(pub.get("blockers"), "publication.blockers"))
    notices = list(_expect_list(pub.get("notices"), "publication.notices"))
    notes = [f"publication_status:{pub.get('status') or 'unknown'}", *(f"hold:{h}" for h in holds), *(f"blocker:{b}" for b in blockers), *(f"notice:{n}" for n in notices)]
    if hom := record.get("homonym"):
        hom_obj = _expect_dict(hom, "homonym", allow_none=False)
        notes.append(f"homonym:{hom_obj.get('key')}:{hom_obj.get('label')}")
        if hom_obj.get("meaning_form_conflict"):
            notes.append("meaning_form_conflict:" + json.dumps(hom_obj["meaning_form_conflict"], ensure_ascii=False, sort_keys=True))
    if link_sha := record.get("meaning_form_link_sha256"):
        notes.append(f"meaning_form_link_sha256:{link_sha}")

    ledger_fields: dict[str, dict[str, Any]] = {}
    ledger_held: list[dict[str, Any]] = []
    overlays: list[dict[str, Any]] = []

    # 1. Spelling
    sp_norm = headword if is_name else headword.lower()
    if vesum_ids:
        add("card", card_id, "spelling", headword, sp_norm, "vesum", f"vesum:entry:{vesum_ids[0]} [lemma]")
    for u in ulif_list:
        add("card", card_id, "spelling", headword, sp_norm, "ulif", f"ulif_dictua_entries:{u['ulif_entry_id']} [canonical_headword]", snapshot=f"ulif@sha256:{u['sha256'][:16]}")
    if not vesum_ids and not ulif_list and dict_has_row:
        assert dict_src is not None
        add("card", card_id, "spelling", headword, sp_norm, dict_src, f"{dict_table}:{dict_id} [headword]", snapshot=dict_snap)
    if dict_redirect is not None:
        redir_obj = _expect_dict(dict_redirect, "dictionary.redirect", allow_none=False)
        r_src, r_loc = _source_from_evidence(str(redir_obj["from"]))
        add("card", card_id, "definition_uk", {"kind": "dictionary_redirect", "from": str(redir_obj["from"]), "to": str(redir_obj["to"])}, _norm(f"redirect:{redir_obj['to']}"), r_src, r_loc, mapping={"confidence": "high", "basis": "entry", "note": "dictionary_redirect"})

    # 2. Stress
    stress = _expect_dict(record.get("stress"), "stress")
    stress_state = str(stress.get("state") or "")
    stress_patterns: list[str] = []
    if stress_state == "marked":
        readings = stress.get("readings") or []
        require(bool(readings), "value_without_source:stress")
        by_src: dict[str, list[tuple[str, str]]] = defaultdict(list)
        for rd in readings:
            txt, evs = str(rd.get("reading") or ""), rd.get("evidence") or []
            require(_nonempty(txt) and bool(evs), "value_without_source:stress")
            stress_patterns.append(txt)
            for ev in evs:
                s_key, s_loc = _source_from_evidence(str(ev))
                by_src[s_key].append((txt, s_loc))
        for src_id, s_items in by_src.items():
            uniq = list(dict.fromkeys(r for r, _ in s_items))
            val = {"readings": [{"reading": r, "evidence": [ev for x in readings if x["reading"] == r for ev in x["evidence"]]} for r in uniq]}
            add("card", card_id, "stress", val, "|".join(sorted({r if is_name else r.lower() for r in uniq})), src_id, s_items[0][1])
    elif stress_state == "none":
        ledger_fields["stress"] = {"disposition": "not_applicable"}
    elif stress_state == "unresolved:dictionary_stress_conflict":
        conflicts = stress.get("conflicts") or []
        require(len(conflicts) >= 2, "value_without_source:stress_conflict")
        for c_item in conflicts:
            evs = c_item.get("evidence") or []
            require(_nonempty(c_item.get("reading")) and bool(evs), "value_without_source:stress_conflict")
            src_id, loc = _source_from_evidence(str(evs[0]))
            rd_s = str(c_item["reading"])
            add("card", card_id, "stress", rd_s, rd_s if is_name else rd_s.lower(), src_id, loc)
    else:
        ledger_fields["stress"] = {"disposition": "held"}
        if stress_state:
            notes.append(f"stress_unresolved:{stress_state}")

    # 3. POS & grammar
    if vesum_ids:
        primary_src = "vesum"
        primary_loc = (
            f"vesum:entry:{vesum_ids[0]} [{citation[0]} {citation[1]}]" if isinstance(citation, list) and len(citation) == 2
            else f"vesum:entry:{vesum_ids[0]}"
        )
    elif ulif_list:
        primary_src = "ulif"
        primary_loc = f"ulif_dictua_entries:{ulif_list[0]['ulif_entry_id']} [grammatical_label]"
    else:
        assert dict_src is not None
        primary_src, primary_loc = dict_src, f"{dict_table}:{dict_id} [pos]"
    add("card", card_id, "pos", pos, pos, primary_src, primary_loc)
    for u in ulif_list:
        if _nonempty(u["label"]):
            add("card", card_id, "grammatical_label", u["label"], _norm(u["label"]), "ulif", f"ulif_dictua_entries:{u['ulif_entry_id']} [grammatical_label]", snapshot=f"ulif@sha256:{u['sha256'][:16]}")
    if is_name:
        nk = _expect_dict(record.get("name_kind"), "name_kind")
        if nk.get("label") is not None:
            require(_nonempty(nk.get("label")) and _nonempty(nk.get("source")), "value_without_source:name_kind")
            add("card", card_id, "grammatical_label", {"name_kind": nk["label"]}, _norm(nk["label"]), "vesum", str(nk["source"]))
        if nk.get("note") is not None:
            require(_nonempty(nk.get("note")) and _nonempty(nk.get("note_source")), "value_without_source:name_kind")
            add("card", card_id, "grammatical_label", {"name_note": nk["note"]}, _norm(nk["note"]), "ulif", str(nk["note_source"]))
    if g_label := grammar.get("gender"):
        g_code = GENDER_CODE.get(str(g_label), str(g_label))
        add("card", card_id, "gender", {"code": g_code, "label": g_label}, g_code, primary_src, primary_loc)
    if asp := grammar.get("aspect"):
        add("card", card_id, "aspect", {"code": asp, "label": grammar.get("aspect_label")}, str(asp), primary_src, primary_loc)
    paradigm = _expect_dict(record.get("paradigm"), "paradigm")
    dict_citation = (
        {
            "table": str(dict_table), "label": a1_preview._human_source_label(str(dict_table)),
            "id": int(dict_id), "sha256": str(dict_sha or ""), "partition": str(dict_in.get("partition") or "article"),
        }
        if dict_has_row and isinstance(dict_id, int) else None
    )
    gram_val: dict[str, Any] = {
        **grammar, "profile": paradigm.get("profile"), "vesum_entry_ids": vesum_ids,
        "vesum_citation": citation, "ulif_entries": ulif_list,
        **({"meaning_form_link_sha256": str(record["meaning_form_link_sha256"])} if _nonempty(record.get("meaning_form_link_sha256")) else {}),
        **({"dictionary_citation": dict_citation} if dict_citation is not None else {}),
        **({"paradigm_number": paradigm["number"]} if paradigm.get("number") is not None else {}),
        **({"plural_note": paradigm["plural_note"]} if paradigm.get("plural_note") else {}),
        **({"restrictions": record["restrictions"]} if record.get("restrictions") else {}),
        **({"name_kind": record["name_kind"]} if is_name and record.get("name_kind") else {}),
    }
    add("card", card_id, "grammar", gram_val, _norm(json.dumps(grammar, sort_keys=True, ensure_ascii=False)), primary_src, primary_loc)

    # 4. Paradigm (slots, synthesized components, conflicts, empty slot reasons, unshown/withheld forms)
    def _emit_cell(slot_key: str, cell: dict[str, Any], col_meta: dict[str, Any] | None = None, section: str | None = None) -> None:
        fstate = str(cell.get("form_state") or "")
        if fstate.startswith("structurally_absent:"):
            ledger_held.append({"kind": "paradigm_absent", "slot": slot_key, "reason": fstate})
            return
        if fstate.startswith("unresolved:"):
            ledger_held.append({"kind": "paradigm_slot", "slot": slot_key, "reason": fstate})
            return
        forms = cell.get("forms") or []
        require(bool(forms), f"value_without_source:paradigm:{slot_key}")
        v_forms = [f for f in forms if f.get("origin") == "vesum"]
        u_forms = [f for f in forms if f.get("origin") == "ulif"]
        s_forms = [f for f in forms if f.get("origin") == "synthesized"]
        require(len(v_forms) + len(u_forms) + len(s_forms) == len(forms), f"value_without_source:paradigm_origin:{slot_key}")
        buckets: list[tuple[str, list[dict[str, Any]]]] = []
        if v_forms:
            buckets.append((slot_key, v_forms))
        if u_forms:
            buckets.append((f"{slot_key}:ulif" if v_forms else slot_key, u_forms))
        for idx, sf in enumerate(s_forms):
            buckets.append(((f"{slot_key}:prep" if idx == 0 else f"{slot_key}:prep:{idx}") if (v_forms or u_forms) else slot_key, [sf]))
        for b_slot, b_forms in buckets:
            for f in b_forms:
                require(_nonempty(f.get("plain")), f"value_without_source:paradigm:{b_slot}")
                if f["origin"] == "vesum":
                    require(isinstance(f.get("vesum_form_id"), int) and f["vesum_form_id"] > 0, f"value_without_source:paradigm:{b_slot}")
                elif f["origin"] == "ulif":
                    require(isinstance(f.get("ulif_form_id"), int) and f["ulif_form_id"] > 0, f"value_without_source:paradigm:{b_slot}")
                else:
                    require(_nonempty(f.get("rule")), f"value_without_source:paradigm:{b_slot}")
                if (f.get("stress") or {}).get("state") == "marked":
                    rds = f["stress"].get("readings") or []
                    require(bool(rds) and all(_nonempty(r.get("reading")) and bool(r.get("evidence")) for r in rds), f"value_without_source:paradigm_stress:{b_slot}")
            val: dict[str, Any] = {
                "slot": b_slot, "raw_slot": cell["slot"], "label": cell.get("label"),
                "obligation": cell.get("obligation"), "form_state": fstate, "stress_state": cell.get("stress_state"),
                "forms": b_forms, **({"column": col_meta} if col_meta else {}), **({"section": section} if section else {}),
                **({"unshown_ulif_forms": cell["unshown_ulif_forms"]} if b_slot == slot_key and cell.get("unshown_ulif_forms") else {}),
            }
            disagree = next((f["stress"]["source_disagreement"] for f in b_forms if (f.get("stress") or {}).get("source_disagreement")), None)
            if disagree:
                norm_id, norm_rd = str(disagree["norm"]), str(disagree["norm_reading"])
                u_rds, u_evs = list(disagree.get("ulif_readings") or []), list(disagree.get("ulif_evidence") or [])
                require(bool(u_rds) and bool(u_evs), f"value_without_source:paradigm_disagreement:{b_slot}")
                prod = {"kind": "generator", "method": "rule", "name": norm_id, "version": "1"} if b_forms[0]["origin"] == "synthesized" else None
                add("card", card_id, "paradigm", val, f"{b_slot}={norm_rd}", "pravopys_2019", f"pravopys_2019:{norm_id}:{b_slot}", producer=prod)
                add("card", card_id, "paradigm", {**val, "disagreement_side": "ulif", "ulif_readings": u_rds, "ulif_evidence": u_evs}, f"{b_slot}=" + "|".join(sorted(u_rds)), "ulif", str(u_evs[0]))
                continue
            first = b_forms[0]
            if first["origin"] == "vesum":
                src_id, loc, prod = "vesum", "vesum:forms:" + ",".join(str(f["vesum_form_id"]) for f in b_forms), None
            elif first["origin"] == "ulif":
                src_id, loc, prod = "ulif", "ulif_forms:" + ",".join(str(f["ulif_form_id"]) for f in b_forms), None
            else:
                rule = str(first["rule"])
                src_id = "pravopys_2019" if rule.startswith("pravopys_2019") or rule == "analytical_3p_nekhai" else "ulif"
                evs = [ev for r in (first.get("stress") or {}).get("readings") or [] for ev in r.get("evidence") or []]
                loc = f"{rule}:{b_slot}:" + (",".join(evs) if evs else "+".join(first.get("components") or [first["plain"]]))
                prod = {"kind": "generator", "method": "rule", "name": rule, "version": "1"}
            add("card", card_id, "paradigm", val, f"{b_slot}=" + "|".join(sorted({_form_display(f) for f in b_forms})), src_id, loc, producer=prod)
        for uf in cell.get("unshown_ulif_forms") or []:
            require(isinstance(uf.get("ulif_form_id"), int) and uf["ulif_form_id"] > 0, f"value_without_source:unshown_ulif:{slot_key}")
            add("card", card_id, "paradigm", {"slot": slot_key, "unshown_ulif_form": uf}, f"{slot_key}:unshown:{uf['ulif_form_id']}={uf['plain']}", "ulif", f"ulif_forms:{uf['ulif_form_id']}", mapping={"confidence": "low", "basis": "entry", "note": f"unshown_ulif:{uf.get('note') or 'secondary'}"})

    profile = paradigm.get("profile")
    if profile == "verb_paired":
        for role, cols in (("own", paradigm.get("own_columns") or []), ("partner", paradigm.get("partner_columns") or [])):
            for col in cols:
                cmeta = {"role": role, "aspect": col["aspect"], "lemma": col["lemma"], "vesum_entry_id": col["vesum_entry_id"], "conjugation": col.get("conjugation")}
                for sec_key, sec_cells in (col.get("sections") or {}).items():
                    for cell in sec_cells:
                        _emit_cell(f"{col['aspect']}:{cell['slot']}", cell, cmeta, sec_key)
    elif profile == "nominal":
        table = paradigm.get("table") or {}
        for idx, col_def in enumerate(table.get("columns") or []):
            cmeta = {"key": col_def["key"], "label": col_def["label"], "order": idx}
            for cell in (table.get("cells") or {}).get(col_def["key"]) or []:
                _emit_cell(cell["slot"], cell, cmeta)
    elif profile in ("invariable", "indeclinable"):
        for cell in paradigm.get("cells") or []:
            _emit_cell(cell["slot"], cell, {"profile": profile, "label": paradigm.get("label")})
    elif profile == "withheld":
        ledger_fields["paradigm"] = {"disposition": "held"}
        notes.append(f"paradigm_withheld:{paradigm.get('reason') or 'unknown'}")
    else:
        raise Refusal(f"forms_profile_unsupported:{profile}")

    for p_item in paradigm.get("unshown_plural") or []:
        require(isinstance(p_item.get("vesum_form_id"), int) and p_item["vesum_form_id"] > 0, "value_without_source:unshown_plural")
        add("card", card_id, "paradigm", {"unshown_plural": p_item, "note": paradigm.get("plural_note")}, f"p:{p_item['case']}:unshown:{p_item['vesum_form_id']}={p_item['plain']}", "vesum", f"vesum:form:{p_item['vesum_form_id']}", mapping={"confidence": "low", "basis": "entry", "note": "unshown_plural:ulif_no_plural"})
    for tag, w_items in (("withheld_form", record.get("withheld") or []), ("omitted_variant", record.get("omitted_variants") or [])):
        for w_item in w_items:
            require(isinstance(w_item.get("vesum_form_id"), int) and w_item["vesum_form_id"] > 0, f"value_without_source:{tag}")
            vn = f"{w_item.get('slot', 'withheld')}:{w_item['vesum_form_id']}={w_item['plain']}"
            add("card", card_id, "paradigm", {tag: w_item}, vn, "vesum", f"vesum:form:{w_item['vesum_form_id']}", mapping={"confidence": "low", "basis": "entry", "note": str(w_item.get("reason") or tag)})

    # 5. Linked forms
    for lf in linked_forms or []:
        require(_nonempty(lf.get("card_id")) and _nonempty(lf.get("word")), "value_without_source:linked_forms")
        add("card", card_id, "linked_forms", lf, f"{lf['card_id']}:{normalize_key(lf['word'])}", primary_src, f"{primary_loc}#linked:{lf['card_id']}")

    # 9, 16, 17. Header text/note, government, style/dialect labels, and shared aspect pair
    header = _expect_dict(record.get("dictionary_header"), "dictionary_header")
    if dict_src and header:
        hdr_note = str(header["source_note"]) if _nonempty(header.get("source_note")) else None
        if _nonempty(header.get("text")):
            require(_nonempty(header.get("locator")), "value_without_source:dictionary_header")
            add("card", card_id, "grammar", {"kind": "dictionary_header", "text": str(header["text"]), **({"source_note": hdr_note} if hdr_note else {})}, _norm(str(header["text"])), dict_src, str(header["locator"]), snapshot=dict_snap)
        elif hdr_note is not None:
            add("card", card_id, "grammar", {"kind": "dictionary_header", "source_note": hdr_note}, _norm(hdr_note), dict_src, str(header.get("locator") or f"{dict_table}:{dict_id} [header]"), snapshot=dict_snap)
        for gov in _expect_list(header.get("government"), "dictionary_header.government"):
            gov_obj = _expect_dict(gov, "dictionary_header.government", allow_none=False)
            require(_nonempty(gov_obj.get("frame")) and _nonempty(gov_obj.get("locator")), "value_without_source:government")
            add("card", card_id, "government", {**gov_obj, "scope": "header"}, _norm(gov_obj["frame"]), dict_src, str(gov_obj["locator"]), snapshot=dict_snap)
        for lbl in _expect_list(header.get("labels"), "dictionary_header.labels"):
            lbl_obj = _expect_dict(lbl, "dictionary_header.labels", allow_none=False)
            require(_nonempty(lbl_obj.get("label")) and _nonempty(lbl_obj.get("locator")), "value_without_source:style")
            fname = "regional" if REGIONAL_RE.search(str(lbl_obj["label"])) else "style"
            add("card", card_id, fname, {**lbl_obj, "scope": "header"}, _norm(lbl_obj["label"]), dict_src, str(lbl_obj["locator"]), snapshot=dict_snap)
        if sap := header.get("shared_aspect_pair"):
            sap_obj = _expect_dict(sap, "dictionary_header.shared_aspect_pair", allow_none=False)
            require(_nonempty(sap_obj.get("locator")) and _nonempty(sap_obj.get("imperf")) and _nonempty(sap_obj.get("perf")), "value_without_source:aspect_pair")
            sap_src, sap_loc = _source_from_evidence(str(sap_obj["locator"]))
            add("card", card_id, "aspect_pair", {"scope": "header", "kind": "shared_aspect_pair", **sap_obj}, f"shared_pair:{sap_obj['imperf']}:{sap_obj['perf']}", sap_src, sap_loc, snapshot=dict_snap)

    # 10. Aspect partners
    links: list[dict[str, Any]] = []
    if pos == "verb":
        if grammar.get("aspect") == "biaspectual":
            ledger_fields["aspect_pair"] = {"disposition": "not_applicable"}
        for partner in record.get("aspect_partners") or []:
            p_state, p_lemma = str(partner.get("state") or ""), str(partner.get("lemma") or "")
            if p_state == "bound":
                require(_nonempty(partner.get("evidence")), "value_without_source:aspect_pair")
                p_src, p_loc = _source_from_evidence(str(partner["evidence"]))
                aid_p = add("card", card_id, "aspect_pair", partner, f"{partner.get('aspect')}:{p_lemma}", p_src, p_loc)
                if isinstance(partner.get("card_id"), str) and CARD_ID_RE.fullmatch(partner["card_id"]):
                    own_role = "imperfective" if grammar.get("aspect") == "imperf" else "perfective"
                    links.append(_canonical_link("aspect_pair", [{"id": card_id, "role": own_role}, {"id": partner["card_id"], "role": "perfective" if own_role == "imperfective" else "imperfective"}], "asserted", [aid_p]))
            else:
                if _nonempty(partner.get("evidence")):
                    p_src, p_loc = _source_from_evidence(str(partner["evidence"]))
                else:
                    secs = partner.get("anna_500_cross_check") or []
                    require(bool(secs), "value_without_source:aspect_pair")
                    p_src, p_loc = "textbooks", f"textbook:anna-ohoiko-500-verbs::section:{secs[0]}"
                add("card", card_id, "aspect_pair", partner, f"{partner.get('aspect')}:{p_lemma}", p_src, p_loc, mapping={"confidence": "unresolved", "basis": "entry", "note": p_state or "held"})

    # 14. Idioms (placed + waiting with exact reason)
    if idioms:
        i_snap = f"ulif_idioms@sha256:{str(idioms.get('build_sha256') or '0' * 16)[:16]}"
        for placed in idioms.get("placed") or []:
            i_src = TABLE_TO_SOURCE.get(str(placed.get("source") or ""), str(placed.get("source") or ""))
            require(i_src in LINEAGE and _nonempty(placed.get("key")) and _nonempty(placed.get("entry")), "value_without_source:idioms")
            add("card", card_id, "idioms", placed, f"{placed['entry']}:{placed['key']}", i_src, f"ulif_idioms:{placed['entry']}:{placed['key']}", snapshot=i_snap)
        for wait in idioms.get("waiting") or []:
            i_src = TABLE_TO_SOURCE.get(str(wait.get("source") or ""), str(wait.get("source") or ""))
            require(i_src in LINEAGE and _nonempty(wait.get("idiom_key")) and _nonempty(wait.get("wait_reason")), "value_without_source:idioms")
            add("card", card_id, "idioms", wait, f"waiting:{wait['entry']}:{wait['idiom_key']}", i_src, f"ulif_idioms:{wait['entry']}:{wait['idiom_key']}", snapshot=i_snap, mapping={"confidence": "unresolved", "basis": "entry", "note": f"idiom_waiting:{wait['wait_reason']}"})

    # 6, 8, 9, 16, 17, 21, 22. Senses & examples
    views_a1 = _expect_dict(_expect_dict(record.get("views"), "views").get("a1"), "views.a1")
    chosen_local, decision_in = views_a1.get("sense_id"), _expect_dict(views_a1.get("decision"), "views.a1.decision")
    sense_rows: list[dict[str, Any]] = []
    local_to_ws: dict[str, str] = {}
    unallocated: list[dict[str, Any]] = []
    for idx, raw_sense in enumerate(_expect_list(record.get("senses"), "senses"), 1):
        sense = _expect_dict(raw_sense, f"senses[{idx}]", allow_none=False)
        local_sid = str(sense.get("sense_id") or "")
        lasting = _expect_dict(sense.get("lasting"), f"senses[{idx}].lasting")
        raw_ws = sense_ids.get(local_sid) if (sense_ids and local_sid in sense_ids) else lasting.get("sense_id")
        ws = _check_lasting_id(raw_ws, local_sid or f"index:{idx}")
        _check_lasting_id(lasting.get("parent_sense_id"), f"{local_sid}:parent")
        pref = _expect_dict(sense.get("partner_ref"), f"senses[{idx}].partner_ref") if sense.get("partner_ref") is not None else None
        s_table = str((pref or {}).get("target_source") or dict_table or "")
        s_src = TABLE_TO_SOURCE.get(s_table) if s_table else None
        s_id = (pref or {}).get("target_id") if pref else dict_id
        s_sha = (pref or {}).get("target_sha256") if pref else dict_sha
        s_part = str((pref or {}).get("target_partition") or dict_in.get("partition") or "article")
        if pref is not None:
            require(_nonempty(s_sha), f"value_without_source:partner_ref:{local_sid}")
        s_snap_l = f"{s_src}@sha256:{str(s_sha)[:16]}" if s_src and _nonempty(s_sha) else None
        def_text, def_loc = sense.get("definition"), sense.get("definition_locator")
        require(_nonempty(def_text) and _nonempty(def_loc) and s_src is not None and isinstance(s_id, int) and s_id > 0, f"value_without_source:definition_uk:{local_sid}")
        assert s_src is not None and isinstance(def_text, str) and isinstance(def_loc, str) and isinstance(s_id, int)
        xref_obj = _validate_cross_reference(sense["cross_reference"], local_sid) if sense.get("cross_reference") is not None else None
        alloc_reason = str(lasting.get("reason") or "not_allocated")
        subj_kind, subj_id = ("sense", ws) if ws is not None else ("card", card_id)
        unalloc_map = None if ws is not None else {"confidence": "low", "basis": "sense", "note": f"unallocated_sense:{local_sid}:{alloc_reason}"}
        def_val: dict[str, Any] = {
            "definition": def_text, "number": sense.get("number"), "local_sense_id": local_sid,
            "selected_for_a1": local_sid == chosen_local, "source_table": s_table, "source_id_int": s_id,
            "partition": s_part,
            **({"source_sha256": str(s_sha)} if _nonempty(s_sha) else {}),
            **({"cross_reference": xref_obj} if xref_obj is not None else {}),
            **{k: sense[k] for k in ("candidate_only", "aspect_scope", "partner_ref", "illustrations", "singular_only", "plural_only") if sense.get(k)},
            **({"parent_sense_id": lasting["parent_sense_id"]} if lasting.get("parent_sense_id") else {}),
            **({"allocation_reason": alloc_reason} if ws is None else {}),
        }
        add(subj_kind, subj_id, "definition_uk", def_val, _norm(def_text), s_src, def_loc, snapshot=s_snap_l, mapping=unalloc_map)
        if qual := str(sense.get("qualifier") or ""):
            qloc = sense.get("qualifier_locator")
            require(_nonempty(qloc), f"value_without_source:sense_label:{local_sid}")
            assert isinstance(qloc, str)
            add(subj_kind, subj_id, "sense_label", qual, _norm(qual), s_src, qloc, snapshot=s_snap_l, mapping=unalloc_map)
            if reg_hits := REGIONAL_RE.findall(qual):
                add(subj_kind, subj_id, "regional", reg_hits, _norm(", ".join(reg_hits)), s_src, qloc, snapshot=s_snap_l, mapping=unalloc_map)
            if sty_hits := STYLE_RE.findall(qual):
                add(subj_kind, subj_id, "style", sty_hits, _norm(", ".join(sty_hits)), s_src, qloc, snapshot=s_snap_l, mapping=unalloc_map)
        for gov in _expect_list(sense.get("government"), f"senses[{idx}].government"):
            gov_obj = _expect_dict(gov, f"senses[{idx}].government", allow_none=False)
            require(_nonempty(gov_obj.get("frame")) and _nonempty(gov_obj.get("locator")), f"value_without_source:government:{local_sid}")
            add(subj_kind, subj_id, "government", {**gov_obj, "scope": "sense", **({"local_sense_id": local_sid} if ws is None else {})}, _norm(gov_obj["frame"]), s_src, str(gov_obj["locator"]), snapshot=s_snap_l, mapping=unalloc_map)
        if xref_m := a1_build.CROSS_REF_RE.match(def_text):
            prefix = (xref_m.group(1) or "").lower()
            detail = a1_build.parse_cross_reference_detail(def_text, pos)
            if detail and prefix == "жін":
                add(subj_kind, subj_id, "job_names", {"relation": "жін.", "target": detail["target"], "cross_reference": xref_obj}, _norm(detail["target"]), s_src, def_loc, snapshot=s_snap_l, mapping=unalloc_map)
            elif detail and prefix in ("зменш", "зменш.-пестл", "зменш-пестл", "пестл"):
                add(subj_kind, subj_id, "diminutives", {"relation": f"{prefix}.", "target": detail["target"], "cross_reference": xref_obj}, _norm(detail["target"]), s_src, def_loc, snapshot=s_snap_l, mapping=unalloc_map)
        if ws is None:
            unallocated.append({"local_sense_id": local_sid, "locator": def_loc, "reason": alloc_reason})
            continue
        local_to_ws[local_sid] = ws
        sense_rows.append({
            "sense_id": ws, "order": len(sense_rows) + 1, "state": "active", "merged_into": None,
            "sense_map": [{"source_id": s_src, "source_sense_key": f"{s_table}:{s_id}/{local_sid}", "mapped_by": f"rules:{RULES_VERSION}"}],
            "fields": {}, "seeded_from": f"{s_src}:{s_table}:{s_id}",
        })
    notes += ["omitted_sense:" + json.dumps(om, ensure_ascii=False, sort_keys=True) for om in _expect_list(record.get("omitted_senses"), "omitted_senses")]
    if unallocated:
        notes.append("unallocated_senses:" + json.dumps(unallocated, ensure_ascii=False, sort_keys=True))

    for ex_idx, raw_ex in enumerate(_expect_list(record.get("examples"), "examples"), 1):
        ex = _expect_dict(raw_ex, f"examples[{ex_idx}]", allow_none=False)
        ex_local, ex_text, passage = str(ex.get("sense_id") or ""), ex.get("text"), _expect_dict(ex.get("passage"), f"examples[{ex_idx}].passage")
        require(_nonempty(ex_text), "value_without_source:examples")
        assert isinstance(ex_text, str)
        if passage:
            p_table, p_id, span = str(passage.get("table") or ""), passage.get("id"), passage.get("span")
            require(p_table in TABLE_TO_SOURCE and isinstance(p_id, int) and p_id > 0 and isinstance(span, list) and len(span) == 2, "value_without_source:examples")
            assert isinstance(span, list)
            ex_src, ex_loc = TABLE_TO_SOURCE[p_table], f"{p_table}:{p_id} [{span[0]}:{span[1]}]"
            ex_snap = f"{ex_src}@sha256:{str(passage.get('chunk_sha256') or '0' * 16)[:16]}"
        else:
            p_table, ex_loc = str(ex.get("source") or ""), str(ex.get("locator") or "")
            require(p_table in TABLE_TO_SOURCE and _nonempty(ex_loc), "value_without_source:examples")
            ex_src, ex_snap = TABLE_TO_SOURCE[p_table], f"{TABLE_TO_SOURCE[p_table]}@sha256:{str(ex.get('source_sha256') or '0' * 16)[:16]}"
        ex_ws = local_to_ws.get(ex_local)
        rev = _expect_dict(ex.get("review"), f"examples[{ex_idx}].review")
        rm = str(rev.get("reviewer_model") or "")
        rev_obj = {"status": "reviewed" if rev.get("verdict") == "APPROVE" else "none", "lane": FAMILY_LANE.get(MODEL_FAMILIES.get(rm, ""), rm or "unknown"), "record": str(rev.get("id") or "")} if ex.get("state") == "admitted" else {"status": "none"}
        if ex_ws is None:
            notes.append(f"unattached_example:{ex_local}:{ex_loc}:{ex.get('state') or 'candidate'}")
            add("card", card_id, "examples", ex, _norm(display_text(ex_text)), ex_src, ex_loc, snapshot=ex_snap, review=rev_obj, mapping={"confidence": "low", "basis": "sense", "note": f"unallocated_sense:{ex_local}:{ex.get('state') or 'candidate'}"})
        elif ex.get("state") == "admitted":
            add("sense", ex_ws, "examples", ex, _norm(display_text(ex_text)), ex_src, ex_loc, snapshot=ex_snap, review=rev_obj)
        else:
            ex_reason = str(rev.get("reason") or ex.get("reason") or "pending_admission")
            add("sense", ex_ws, "examples", ex, _norm(display_text(ex_text)), ex_src, ex_loc, snapshot=ex_snap, mapping={"confidence": "low", "basis": "sense", "note": f"candidate:{ex_reason}"})

    if decision_in and _nonempty(decision_in.get("source_file")):
        picked, approved = decision_in.get("picked_by") or {}, decision_in.get("approved_by") or {}
        overlays.append({
            "overlay_id": f"a1-decision:{decision_in['source_file']}:{card_id}", "kind": "sense_map",
            "author": str(picked.get("model") or ""), "lane": str(approved.get("model") or ""),
            "evidence": json.dumps({"source_file": decision_in["source_file"], "file_sha256": decision_file_sha256, "local_sense_id": chosen_local, "lasting_sense_id": local_to_ws.get(str(chosen_local or "")), "picked_by": picked, "approved_by": approved, "meaning_form_link_sha256": record.get("meaning_form_link_sha256")}, ensure_ascii=False, sort_keys=True),
        })
    ulif_raw = _expect_dict(identity_in.get("ulif"), "identity.ulif")
    if _nonempty(ulif_raw.get("decided_by")):
        overlays.append({"overlay_id": f"a1-binding:{card_id}", "kind": "identity", "evidence": str(ulif_raw["decided_by"])})
    for b_idx, b_item in enumerate(_expect_list(ulif_raw.get("by_aspect"), "identity.ulif.by_aspect")):
        if isinstance(b_item, dict) and _nonempty(b_item.get("decided_by")):
            tag = str(b_item.get("aspect") or b_item.get("ulif_entry_id") or b_idx)
            overlays.append({"overlay_id": f"a1-binding:{card_id}:{tag}", "kind": "identity", "evidence": str(b_item["decided_by"])})

    if is_name:
        for fname in NAME_NA:
            ledger_fields.setdefault(fname, {"disposition": "not_applicable"})
    elif not sense_rows:
        ledger_fields["definition_uk"] = (
            {"disposition": "source_absent", "sources": {s: {"has": False, "used": False, "reason": "source_absent"} for s in ALL_DICT_SOURCES}}
            if "held:dictionary_entry_missing" in holds else {"disposition": "held"}
        )
    for fname in NOT_IN_INPUTS:
        ledger_fields.setdefault(fname, {"disposition": "not_in_frozen_inputs"})
    for fname in UNFINISHED:
        ledger_fields.setdefault(fname, {"disposition": "held"})

    id_conf = "unresolved" if (set(holds) & UNRESOLVED_HOLDS or pub.get("status") == "blocked") else ("medium" if holds else "high")
    id_method = "unresolved" if id_conf == "unresolved" else ("overlay" if overlays else "unique_match")
    approved_by = (decision_in.get("approved_by") or {}) if decision_in else {}
    ling_rev = (
        {"status": "reviewed", "lane": FAMILY_LANE.get(MODEL_FAMILIES.get(str(approved_by.get("model") or ""), ""), str(approved_by.get("model") or "unknown")), "record": str(decision_in.get("source_file") or "")}
        if approved_by.get("model") else {"status": "none"}
    )
    build_inputs = {
        "S": {"consumed": {"ref": f"a1_v9 sources ({s_gen})", "content_sha256": digest({"pins": pins, "card_id": card_id, "identity": identity_in, "holds": holds})}},
        "V": {"vesum": {"ref": "vesum_build_metadata.canonical_jsonl_sha256", "content_sha256": v_sha}},
        "I": {"a1_v9": {"ref": WORDS_FILE, "content_sha256": digest({"card_id": card_id, "senses": local_to_ws})}},
        "O": {"decisions": {"ref": str(decision_in.get("source_file") or "none"), "content_sha256": decision_file_sha256 or digest(overlays)}},
        "R": {"adapter": {"ref": "scripts/atlas/a1_v9/shared_card.py", "version": RULES_VERSION}},
    }
    card: dict[str, Any] = {
        "schema_version": "1", "card_id": card_id, "card_kind": card_kind, "state": "active",
        "merged_into": None, "split_into": None,
        "key_at_creation": {
            "spelling": headword, "pos": pos, "source_keys": source_keys,
            **({"stress_patterns": list(dict.fromkeys(stress_patterns))} if stress_patterns else {}),
            **({"paradigm_key": f"vesum:entry:{vesum_ids[0]}"} if vesum_ids else {}),
        },
        "identity": {"confidence": id_conf, "method": id_method, "source_keys": source_keys, "notes": notes},
        "senses": sense_rows, "links": links, "fields": {},
        "assertions": sorted(assertions.values(), key=lambda a: (a["field"], a["assertion_id"])),
        "quality": {
            "identity_confidence": id_conf,
            "extraction_confidence_min": max((a["extraction_confidence"] for a in assertions.values()), key=resolver.CONF_ORDER.index, default="high"),
            "linguistic_review": ling_rev, "practice_eligibility": [],
        },
        "overlay_applied": overlays,
        "build": {"build_id": f"{RULES_VERSION}@sha256:{digest(build_inputs)}", "rules_version": RULES_VERSION, "inputs": build_inputs, "card_version": "cv_" + "0" * 24},
    }
    resolver._recompute(card, ledger={"fields": ledger_fields, "held": ledger_held})
    validate_outcomes(card)
    card["build"]["card_version"] = resolver.card_version(resolver._project(card))
    return card


def convert_build(
    records: list[dict[str, Any]], *, pins: dict[str, Any] | None = None, idioms_collected: dict[str, Any] | None = None,
    linked_forms_by_card: dict[str, list[dict[str, Any]]] | None = None, decision_shas: dict[str, str] | None = None, sense_registry: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Convert a batch of `word-card.v3` records and attach cross-card `homograph_of` links."""
    cards: list[dict[str, Any]] = []
    entry_of = (idioms_collected or {}).get("entry_of") or {}
    placed_map, waiting_map = (idioms_collected or {}).get("placed") or {}, (idioms_collected or {}).get("waiting_by_entry") or {}
    idiom_docs, idiom_sha = (idioms_collected or {}).get("idioms") or {}, (idioms_collected or {}).get("build_sha256")
    for rec in records:
        _validate_supplied_lasting_ids(rec)
        raw_cid = rec.get("card_id")
        require(isinstance(raw_cid, str) and CARD_ID_RE.fullmatch(raw_cid), f"card_id_invalid:{raw_cid}")
        assert isinstance(raw_cid, str)
        work = json.loads(json.dumps(rec)) if sense_registry is not None else rec
        if sense_registry is not None:
            sense_identity.attach(sense_registry, work)
        card_idioms = None
        if idioms_collected is not None:
            ident_u = _expect_dict(work.get("identity"), "identity").get("ulif")
            entries = [entry_of[u["ulif_entry_id"]][1] for u in _ulif_entries(ident_u) if u["ulif_entry_id"] in entry_of]
            seen = {rid: {"key": rid, "entry": ek, **idiom_docs[rid]} for ek in entries for rid in placed_map.get(ek, [])}
            waits = [w for ek in entries for w in waiting_map.get(ek, [])]
            card_idioms = {"build_sha256": idiom_sha, "placed": list(seen.values()), "waiting": waits}
        cards.append(to_shared_card(work, pins=pins, idioms=card_idioms, linked_forms=(linked_forms_by_card or {}).get(raw_cid), decision_file_sha256=(decision_shas or {}).get(raw_cid)))

    by_spelling: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for card in cards:
        by_spelling[normalize_key(card["key_at_creation"]["spelling"])].append(card)
    touched: set[str] = set()
    for group in by_spelling.values():
        if len(group) < 2:
            continue
        group.sort(key=lambda c: c["card_id"])
        for i, left in enumerate(group):
            for right in group[i + 1 :]:
                ev = sorted(a["assertion_id"] for c in (left, right) for a in c["assertions"] if a["field"] == "spelling" and a["status"] == "active")
                link = _canonical_link("homograph_of", [{"id": left["card_id"]}, {"id": right["card_id"]}], "derived", ev, derived_by="rules:homograph_of equal key_at_creation.spelling ignoring case, distinct identity")
                left["links"].append(link)
                right["links"].append(json.loads(json.dumps(link)))
                touched.update((left["card_id"], right["card_id"]))
    for card in cards:
        if card["card_id"] in touched:
            resolver._recompute(card)
            validate_outcomes(card)
            card["build"]["card_version"] = resolver.card_version(resolver._project(card))
    return cards


def coverage_table(cards: list[dict[str, Any]]) -> dict[str, dict[str, int]]:
    """Count populated cards vs each missing reason across all 27 field groups (AC-01)."""
    table = {g: {"value": 0, **{r: 0 for r in REASON_ORDER}} for g in fields_mod.FIELD_GROUPS}
    for card in cards:
        by_group: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for row in card["field_outcomes"]:
            by_group[fields_mod.GROUP_OF[row["field"]]].append(row)
        for g in fields_mod.FIELD_GROUPS:
            rows = by_group.get(g) or []
            if any("reason" not in r for r in rows):
                table[g]["value"] += 1
            else:
                reasons = {r["reason"] for r in rows if "reason" in r}
                table[g][next((r for r in REASON_ORDER if r in reasons), "extraction_not_finished")] += 1
    return table


# Fields written by site_export that are intentionally omitted from shared-card value parity, with reason.
SITE_EXPORT_EXCLUDED_FIELDS: dict[str, str] = {
    "schema": "export_envelope:site_export_format_id",
    "decisions_dir": "export_envelope:site_export_config_path",
    "decision_files": "export_envelope:derived_from_card_provenance_decisions",
    "refused": "export_envelope:build_refusal_summary_not_a_card_value",
    "cards[].lesson": "policy:v10_excluded",
}


def project_page_values(card: dict[str, Any]) -> dict[str, Any]:
    """Reconstruct every page-exported value from one shared card in site-export shape (AC-02)."""
    from scripts.atlas.a1_v9.site_export import STRESS_NOT_ATTESTED, _project_marked_word, _project_name_kind

    by_f: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for a in card["assertions"]:
        if a["status"] == "active":
            by_f[(a["subject"]["kind"], a["subject"]["id"], a["field"])].append(a)
    cid, headword = card["card_id"], card["key_at_creation"]["spelling"]
    gv = next(a["value"] for a in by_f[("card", cid, "grammar")] if "pos" in a["value"])

    seen_r: dict[str, list[str]] = {}
    for a in by_f.get(("card", cid, "stress")) or []:
        val = a["value"]
        for r_item in val["readings"] if isinstance(val, dict) and "readings" in val else [{"reading": val, "evidence": [a["locator"]]}]:
            seen_r.setdefault(r_item["reading"], []).extend(ev for ev in r_item["evidence"] if ev not in seen_r.get(r_item["reading"], []))
    stress_obj = {"state": "marked", "readings": [{"reading": r, "evidence": evs} for r, evs in seen_r.items()]} if seen_r else {"state": "none", "readings": []}
    disp_hw, _, _ = a1_preview._headword_display(headword, stress_obj)

    profile = gv.get("profile")
    forms_map: dict[str, list[dict[str, Any]]] = defaultdict(list)
    cell_meta: dict[str, tuple[str, str | None]] = {}
    for a in by_f.get(("card", cid, "paradigm"), []):
        if a.get("mapping", {}).get("confidence", "high") not in ("high", "medium") or a["value"].get("disagreement_side") == "ulif":
            continue
        v, col = a["value"], a["value"].get("column") or {}
        col_id = f"{col.get('role')}:{col.get('aspect')}" if profile == "verb_paired" else str(col.get("key") or "")
        slot_id = f"{col_id}:{v['raw_slot']}" if col_id else v["raw_slot"]
        cell_meta.setdefault(slot_id, (str(v.get("form_state") or ""), str(v["obligation"]) if v.get("obligation") is not None else None))
        for f in v["forms"]:
            forms_map[slot_id].append({
                "plain": str(f["plain"]), "display": _form_display(f), "origin": str(f["origin"]),
                "stress_state": str(f["stress"]["state"]),
                "stress_evidence": [ev for r in (f["stress"].get("readings") or []) for ev in r.get("evidence") or []],
                **({"vesum_form_id": int(f["vesum_form_id"])} if f.get("vesum_form_id") is not None else {}),
                **({"ulif_form_id": int(f["ulif_form_id"])} if f.get("ulif_form_id") is not None else {}),
                **({"rule": str(f["rule"])} if f.get("rule") else {}), **({"condition": str(f["condition"])} if f.get("condition") else {}),
            })
    forms_cells = {
        slot_id: {"state": cell_meta[slot_id][0], "forms": slot_forms, **({"obligation": cell_meta[slot_id][1]} if any(f["stress_state"] == STRESS_NOT_ATTESTED for f in slot_forms) and cell_meta[slot_id][1] is not None else {})}
        for slot_id, slot_forms in forms_map.items()
    }

    dict_cit = gv.get("dictionary_citation")
    prov: dict[str, Any] = {
        "vesum_entry_ids": list(gv.get("vesum_entry_ids") or []), "vesum_citation": gv.get("vesum_citation"),
        "ulif_entries": list(gv.get("ulif_entries") or []),
        **({"meaning_form_link_sha256": gv["meaning_form_link_sha256"]} if gv.get("meaning_form_link_sha256") is not None else {}),
    }
    out: dict[str, Any] = {
        "card_id": cid, "slug": normalize_key(headword), "headword": headword, "display_headword": disp_hw,
        "grammar": {k: (list(gv.get(k) or []) if k == "conjugation" else gv.get(k)) for k in ("pos", "pos_label", "aspect", "aspect_label", "conjugation", "gender", "gender_label", "animacy")},
        "stress": {**stress_obj, "source_label": a1_preview._stress_source_label(stress_obj)},
        "forms": {"profile": profile, "vesum_entry_ids": list(gv.get("vesum_entry_ids") or []), "vesum_citation": gv.get("vesum_citation"), "cells": forms_cells, "absent_slots": list((card.get("field_ledger") or {}).get("absent_slots") or [])},
        "provenance": prov,
    }
    if card["card_kind"] == "proper_name":
        out["card_kind"], out["name_kind"] = "name", _project_name_kind(gv["name_kind"])
    else:
        if dict_cit is not None:
            prov["dictionary"] = dict_cit
        chosen_sense, chosen_ws, other_senses = None, None, []
        for sense in card["senses"]:
            ws = sense["sense_id"]
            def_a = by_f[("sense", ws, "definition_uk")][0]
            dv = def_a["value"]
            qual = (by_f.get(("sense", ws, "sense_label")) or [{}])[0].get("value", "")
            gov_as = sorted(by_f.get(("sense", ws, "government"), []), key=lambda a: (int(m.group(1)) if (m := re.search(r"\[(\d+):", a["locator"])) else 0, a["locator"]))
            gov_text = a1_preview.sense_government_text({"government": [a["value"] for a in gov_as], "qualifier": qual})
            if dv.get("selected_for_a1"):
                chosen_ws, ref = ws, dv.get("cross_reference")
                src_block = dict_cit or {"table": dv["source_table"], "label": a1_preview._human_source_label(dv["source_table"]), "id": dv["source_id_int"], "sha256": dv.get("source_sha256", ""), "partition": dv.get("partition", "article")}
                chosen_sense = {
                    "sense_id": dv["local_sense_id"], "number": dv.get("number"), "qualifier": qual,
                    "government": gov_text, "definition": dv["definition"], "definition_locator": def_a["locator"],
                    "definition_sha256": text_sha256(dv["definition"]), "source": src_block,
                    **({"reference": {"target": ref["target"], **({"via": ref["via"]} if "via" in ref else {}), "number": ref.get("sense_number"), "definition": ref["definition"], "definition_locator": ref["definition_locator"], "definition_sha256": ref["definition_sha256"], "source": {"table": ref["source"], "label": a1_preview._human_source_label(ref["source"]), "id": int(ref["id"])}}} if ref and ref.get("status") == "resolved" else {}),
                }
            elif not dv.get("candidate_only"):
                other_senses.append({"sense_id": dv["local_sense_id"], "number": dv.get("number"), "qualifier": qual, "definition": dv["definition"], "definition_locator": def_a["locator"]})
        if chosen_sense is not None:
            chosen_sense["other_senses"] = other_senses
            out["meaning"] = chosen_sense
        out["examples"] = [
            {
                "text": display_text(ex["text"]), "sense_id": ex["sense_id"],
                "source_label": a1_preview._human_example_source(ex), "attribution": ex["attribution"],
                "passage": {"table": ex["passage"]["table"], "id": int(ex["passage"]["id"]), "chunk_id": str(ex["passage"].get("chunk_id") or ""), "source_file": str(ex["passage"].get("source_file") or ""), "span": [int(ex["passage"]["span"][0]), int(ex["passage"]["span"][1])], "chunk_sha256": str(ex["passage"]["chunk_sha256"])},
                "value_sha256": str(ex["value_sha256"]),
                "review": {k: str(ex["review"][k]) for k in ("id", "reviewer_model", "verdict")},
                **({"above_level": _project_marked_word(ex["above_level"], display_text(ex["text"]))} if ex.get("above_level") else {}),
                **({"tatoeba": {k: ex["tatoeba"][k] for k in ("contributor", "license")}} if ex.get("tatoeba") else {}),
            }
            for a in by_f.get(("sense", chosen_ws or "", "examples"), [])
            if a.get("mapping", {}).get("confidence", "high") in ("high", "medium")
            for ex in (a["value"],)
        ]
        if dec_ov := next((ov for ov in card.get("overlay_applied") or [] if ov["kind"] == "sense_map"), None):
            try:
                ev = json.loads(dec_ov["evidence"])
            except (TypeError, json.JSONDecodeError) as exc:
                raise Refusal(f"malformed_overlay_evidence:{cid}") from exc
            require(isinstance(ev, dict) and all(k in ev for k in ("source_file", "file_sha256", "picked_by", "approved_by")), f"malformed_overlay_evidence:{cid}")
            prov["decision"] = {k: ev[k] for k in ("source_file", "file_sha256", "picked_by", "approved_by")}
            if ev.get("meaning_form_link_sha256") is not None:
                prov["meaning_form_link_sha256"] = ev["meaning_form_link_sha256"]
    if idiom_as := [a for a in by_f.get(("card", cid, "idioms"), []) if a.get("mapping", {}).get("confidence", "high") in ("high", "medium")]:
        out["idioms"] = sorted([{"key": a["value"]["key"], "entry": a["value"]["entry"]} for a in idiom_as], key=lambda x: (x["key"], x["entry"]))
    return out


def compare_with_site_export(shared_cards: list[dict[str, Any]], site_export_doc: dict[str, Any]) -> dict[str, Any]:
    """Walk every field written by `site_export_doc` and compare against values projected from `shared_cards` (AC-02)."""
    require(isinstance(site_export_doc, dict), "malformed_site_export:expected_object")
    exp_cards = site_export_doc.get("cards")
    require(isinstance(exp_cards, list), "malformed_site_export:cards_not_list")
    assert isinstance(exp_cards, list)
    by_id = {c["card_id"]: c for c in shared_cards}
    diffs: list[dict[str, Any]] = []
    policy_excluded: list[dict[str, Any]] = []
    compared = 0

    def form_sig(f: dict[str, Any]) -> tuple[Any, ...]:
        return (f["plain"], f["display"], f["origin"], f["stress_state"], tuple(sorted(f["stress_evidence"])), f.get("vesum_form_id"), f.get("ulif_form_id"), f.get("rule"), f.get("condition"))

    def cell_sig(c: dict[str, Any]) -> tuple[Any, ...]:
        return (str(c.get("state") or ""), c.get("obligation"), tuple(sorted(form_sig(f) for f in c.get("forms") or [])))

    def _walk_card(cid: str, headword: str, exp_val: Any, proj_val: Any, path: str) -> None:
        if f"cards[].{path}" in SITE_EXPORT_EXCLUDED_FIELDS:
            if exp_val is not None:
                policy_excluded.append({"card_id": cid, "field": path, "exported": exp_val, "reason": SITE_EXPORT_EXCLUDED_FIELDS[f"cards[].{path}"]})
            return
        if path == "stress.readings":
            er = sorted((r["reading"], sorted(r["evidence"])) for r in (exp_val or []))
            pr = sorted((r["reading"], sorted(r["evidence"])) for r in (proj_val or []))
            if er != pr:
                diffs.append({"card_id": cid, "headword": headword, "field": path, "exported": exp_val, "shared": proj_val})
            return
        if path == "examples":
            if sorted(exp_val or [], key=lambda e: e["value_sha256"]) != sorted(proj_val or [], key=lambda e: e["value_sha256"]):
                diffs.append({"card_id": cid, "headword": headword, "field": path})
            return
        if path == "idioms":
            if sorted(exp_val or [], key=lambda x: (x["key"], x["entry"])) != sorted(proj_val or [], key=lambda x: (x["key"], x["entry"])):
                diffs.append({"card_id": cid, "headword": headword, "field": path})
            return
        if path == "forms":
            ef = _expect_dict(exp_val, "site_export.forms", allow_none=False)
            pf = _expect_dict(proj_val, "shared.forms", allow_none=False)
            for k in sorted(ef):
                if k == "tables":
                    exp_cells = [c for t in _expect_list(ef["tables"], "site_export.forms.tables", allow_none=False) for r in t.get("rows") or [] for c in r.get("cells") or []]
                    exp_pop = Counter(cell_sig(c) for c in exp_cells if c.get("state") not in ("empty", "absent"))
                    prj_pop = Counter(cell_sig(c) for c in (pf.get("cells") or {}).values())
                    if missing := list((exp_pop - prj_pop).elements()):
                        diffs.append({"card_id": cid, "headword": headword, "field": "forms.cells", "missing_in_shared": missing})
                    exp_abs = sum(1 for c in exp_cells if c.get("state") == "absent")
                    if exp_abs > len(pf.get("absent_slots") or []):
                        diffs.append({"card_id": cid, "headword": headword, "field": "forms.absent", "exported": exp_abs, "shared": len(pf.get("absent_slots") or [])})
                else:
                    _walk_card(cid, headword, ef[k], pf.get(k), f"forms.{k}")
            return
        if isinstance(exp_val, dict):
            if not isinstance(proj_val, dict):
                diffs.append({"card_id": cid, "headword": headword, "field": path, "exported": exp_val, "shared": proj_val})
                return
            for k in sorted(set(exp_val) | set(proj_val)):
                sub = f"{path}.{k}" if path else k
                _walk_card(cid, headword, exp_val.get(k), proj_val.get(k), sub)
            return
        if exp_val != proj_val:
            diffs.append({"card_id": cid, "headword": headword, "field": path, "exported": exp_val, "shared": proj_val})

    for top_key in sorted(site_export_doc):
        if top_key in SITE_EXPORT_EXCLUDED_FIELDS:
            continue
        if top_key == "cards":
            for idx, exp in enumerate(exp_cards, 1):
                require(isinstance(exp, dict) and _nonempty(exp.get("card_id")) and _nonempty(exp.get("headword")), f"malformed_site_export:card_{idx}")
                cid, sc = str(exp["card_id"]), by_id.get(str(exp["card_id"]))
                if sc is None:
                    diffs.append({"card_id": cid, "headword": exp["headword"], "field": "card", "detail": "missing_in_shared"})
                    continue
                compared += 1
                _walk_card(cid, str(exp["headword"]), exp, project_page_values(sc), "")
        elif top_key == "linked_forms":
            exp_lfs = _expect_list(site_export_doc["linked_forms"], "site_export.linked_forms", allow_none=False)
            shared_lfs = {
                (str(a["value"]["card_id"]), normalize_key(str(a["value"]["word"])), str(a["value"]["word"]), card["card_id"])
                for card in shared_cards for a in card["assertions"] if a["status"] == "active" and a["field"] == "linked_forms"
            }
            for idx, lf in enumerate(exp_lfs, 1):
                lf_obj = _expect_dict(lf, f"site_export.linked_forms[{idx}]", allow_none=False)
                require(all(_nonempty(lf_obj.get(k)) for k in ("card_id", "slug", "word", "target_card_id")), f"malformed_site_export:linked_form_{idx}")
                tup = (str(lf_obj["card_id"]), str(lf_obj["slug"]), str(lf_obj["word"]), str(lf_obj["target_card_id"]))
                if tup not in shared_lfs:
                    diffs.append({"card_id": str(lf_obj["target_card_id"]), "field": "linked_forms", "exported": lf_obj, "detail": "missing_in_shared"})
        else:
            diffs.append({"field": top_key, "detail": "unexpected_exported_field", "exported": site_export_doc[top_key]})
    return {"compared": compared, "diff_count": len(diffs), "diffs": diffs, "policy_excluded_count": len(policy_excluded), "excluded_fields": dict(SITE_EXPORT_EXCLUDED_FIELDS)}


def _load_json_dict(path: Path, label: str) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise Refusal(f"unreadable_{label}:{path.name}") from exc
    require(isinstance(data, dict), f"malformed_{label}:expected_object")
    assert isinstance(data, dict)
    return data


def _load_jsonl_dicts(path: Path, label: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    try:
        with path.open(encoding="utf-8", newline="\n") as fh:
            for idx, line in enumerate(fh, start=1):
                if not line.strip():
                    continue
                try:
                    obj = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise Refusal(f"malformed_{label}:line_{idx}") from exc
                require(isinstance(obj, dict), f"malformed_{label}:line_{idx}_expected_object")
                rows.append(obj)
    except (OSError, UnicodeDecodeError) as exc:
        raise Refusal(f"unreadable_{label}:{path.name}") from exc
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m scripts.atlas.a1_v9.shared_card",
        description="Convert compiled A1 v9 cards into shared word cards (word-card-v1.schema.json), validate them, "
        "and report 27-field coverage and site-export value parity.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--build", required=True, type=Path, help="directory containing cards.jsonl and summary.json")
    parser.add_argument("--idioms", type=Path, default=None, help="optional ulif_idioms.json build path")
    parser.add_argument("--site-export", type=Path, default=None, help="optional site-export JSON to compare values against")
    parser.add_argument("--out", type=Path, default=None, help="optional output JSONL path for shared cards")
    parser.add_argument("--allocate-senses", action="store_true", help="allocate lasting ws_ ids in memory when no sense registry exists")
    args = parser.parse_args(argv)
    try:
        from jsonschema import Draft202012Validator

        from scripts.atlas.a1_v9.decisions import DECISIONS_DIR, load_decisions

        records = _load_jsonl_dicts(args.build / "cards.jsonl", "cards_jsonl")
        for idx, rec in enumerate(records, 1):
            _validate_supplied_lasting_ids(rec)
            raw_cid = rec.get("card_id")
            require(isinstance(raw_cid, str) and CARD_ID_RE.fullmatch(raw_cid), f"card_id_invalid:row_{idx}:{raw_cid}")
        summary = _load_json_dict(args.build / "summary.json", "summary_json") if (args.build / "summary.json").exists() else {}
        pins = _expect_dict(summary.get("pins"), "summary.pins") if summary.get("pins") is not None else None
        site_doc = _load_json_dict(args.site_export, "site_export") if args.site_export is not None else None
        sense_reg = sense_identity.load(ROOT) or (sense_identity.update(sense_identity.empty(), records) if args.allocate_senses else None)
        dec_shas = {cid: str(dec["_file_sha256"]) for cid, dec in load_decisions(ROOT / DECISIONS_DIR)[0].items()}
        lf_by_card: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for row in _expect_list(_load_json_dict(ROOT / WORDS_FILE, "words_file").get("rows"), "words_file.rows"):
            if isinstance(row, dict) and (target := row.get("form_of")):
                lf_by_card[str(target)].append({"card_id": row["card_id"], "word": row["word"], "lesson": row.get("lesson")})
        idioms_collected = None
        if args.idioms is not None:
            uids = {u["ulif_entry_id"] for rec in records for u in _ulif_entries(_expect_dict(rec.get("identity"), "identity").get("ulif"))}
            with ExitStack() as stack:
                idioms_collected = a1_idioms.collect_idioms(uids, SourceReaders(ROOT, stack), args.idioms)
        shared = convert_build(records, pins=pins, idioms_collected=idioms_collected, linked_forms_by_card=lf_by_card, decision_shas=dec_shas, sense_registry=sense_reg)
        validator = Draft202012Validator(_load_json_dict(ROOT / "schemas/word-card-v1.schema.json", "schema_file"))
        errors = [(c["card_id"], err.message, list(err.path)) for c in shared for err in validator.iter_errors(c)]
        require(not errors, f"schema_validation_failed:{len(errors)}:{errors[:3]}")
        report: dict[str, Any] = {"cards": len(shared), "schema_errors": 0, "coverage": coverage_table(shared)}
        if site_doc is not None:
            report["site_export_comparison"] = compare_with_site_export(shared, site_doc)
        if args.out is not None:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text("\n".join(json.dumps(c, ensure_ascii=False, sort_keys=True) for c in shared) + "\n", encoding="utf-8")
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0
    except Refusal as refusal:
        print(f"refused: {refusal}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
