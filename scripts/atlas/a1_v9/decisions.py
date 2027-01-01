"""Editorial sense and example decisions for the full A1 v9 build.

`decide` merges one picks file and one independent review file into a verified
`a1-v9-decisions.v1` JSON document under `registry/atlas/a1-v9/decisions/`,
re-reading every approved example substring from the store and computing digests.
At build time, `apply_decision` re-verifies every digest against the compiled
card and store and calls `examples.admit` for example admission.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from pathlib import Path
from typing import Any

from scripts.curriculum.evidence.lock import atomic_write

from .examples import (
    MODEL_FAMILIES,
    SUPPORTED_TABLES,
    UKRAINIAN_REVIEWERS,
    above_level_flag,
    meaning_form_link,
    review_value,
)
from .sources import Refusal, digest, text_sha256
from .words import ALPHABET, PILOT, ROOT, normalize_key

SCHEMA = "a1-v9-decisions.v1"
DECISIONS_DIR = "registry/atlas/a1-v9/decisions"
ASCII_DIGITS_RE = re.compile(r"^[0-9]+$")
AT_RE = re.compile(r"^([a-zA-Z0-9_]+):([^\s]+)\s+\[([^\s:]+):([^\s\]]+)\]$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
MAX_ID = (1 << 63) - 1
MAX_ID_DIGITS = 19


class _BadJsonNumber:
    """Placeholder for a JSON integer beyond 64-bit id range or a non-standard/non-finite numeric token."""

    __slots__ = ("raw",)

    def __init__(self, raw: str) -> None:
        self.raw = raw

    def __repr__(self) -> str:
        preview = self.raw if len(self.raw) <= 32 else f"{self.raw[:16]}...({len(self.raw)} chars)"
        return f"_BadJsonNumber({preview!r})"


def _parse_safe_int(text: str) -> int | _BadJsonNumber:
    digits = text[1:] if text.startswith("-") else text
    if len(digits) > MAX_ID_DIGITS:
        return _BadJsonNumber(text)
    return int(text)


def _parse_safe_float(text: str) -> float | _BadJsonNumber:
    if len(text) > 64:
        return _BadJsonNumber(text)
    val = float(text)
    return val if math.isfinite(val) else _BadJsonNumber(text)


def load_json_safe(raw: bytes | str) -> Any:
    """Parse JSON while turning >19-digit integers, NaN/Infinity, and non-finite floats into values `parse_id` refuses."""
    return json.loads(
        raw,
        parse_int=_parse_safe_int,
        parse_float=_parse_safe_float,
        parse_constant=_BadJsonNumber,
    )


def parse_id(value: Any) -> int | None:
    """Parse a non-negative integer id up to `2**63 - 1` from an `int` (not `bool`) or <=19 ASCII digits, else None."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value if 0 <= value <= MAX_ID else None
    if isinstance(value, str):
        text = value.strip()
        if len(text) <= MAX_ID_DIGITS and ASCII_DIGITS_RE.fullmatch(text):
            parsed = int(text)
            return parsed if parsed <= MAX_ID else None
    return None


def _opt_str(value: Any) -> tuple[str | None, bool]:
    """Return `(stripped_or_None, ok)`; `ok` is False when `value` is neither None nor str."""
    if value is None:
        return None, True
    if isinstance(value, str):
        return value.strip(), True
    return None, False


def _opt_bool(value: Any) -> tuple[bool, bool]:
    """Return `(flag, ok)`; `ok` is False when `value` is neither None nor bool."""
    if value is None:
        return False, True
    if isinstance(value, bool):
        return value, True
    return False, False


def model_family(model: str) -> str:
    """Resolve model family strictly from the closed map `examples.MODEL_FAMILIES`, or '' if unknown."""
    return MODEL_FAMILIES.get((model or "").strip(), "")


def two_family_decided(raw_deciders: Any) -> bool:
    """True when `raw_deciders` lists at least two valid actors from two distinct model families."""
    if not isinstance(raw_deciders, list) or len(raw_deciders) < 2:
        return False
    families: set[str] = set()
    for item in raw_deciders:
        if isinstance(item, str):
            parts = item.strip().split(None, 1)
            if len(parts) < 2 or not parts[0] or not parts[1]:
                return False
            fam = model_family(parts[0])
        elif isinstance(item, dict):
            actor = _normalize_actor(item)
            if not (actor["model"] and actor["task"]):
                return False
            fam = model_family(actor["model"])
        else:
            return False
        if not fam:
            return False
        families.add(fam)
    return len(families) >= 2


def parse_at(locator: Any) -> tuple[str, int, list[int]] | None:
    """Parse `'textbooks:123 [10:40]'` into `('textbooks', 123, [10, 40])`, or None."""
    if not isinstance(locator, str):
        return None
    match = AT_RE.fullmatch(locator.strip())
    if not match:
        return None
    table = match.group(1)
    row_id = parse_id(match.group(2))
    start = parse_id(match.group(3))
    end = parse_id(match.group(4))
    if row_id is None or start is None or end is None or end <= start:
        return None
    return table, row_id, [start, end]


def canonical_passage(passage: dict[str, Any]) -> dict[str, Any]:
    return {
        "table": passage["table"],
        "id": int(passage["id"]),
        "span": [int(passage["span"][0]), int(passage["span"][1])],
        "chunk_sha256": passage["chunk_sha256"],
    }


def decision_example_digest(
    card_id: str,
    entry: int,
    sense_id: str,
    definition_sha256: str,
    text: str,
    passage: dict[str, Any],
    meaning_form_link_sha256: str,
    above_level: dict[str, Any] | None = None,
) -> str:
    """Digest binding one approved decision example to its card, sense, link, text, passage and marked word."""
    return digest(
        {
            **({"above_level": above_level} if above_level is not None else {}),
            "card_id": card_id,
            "entry": int(entry),
            "sense_id": sense_id,
            "definition_sha256": definition_sha256,
            "meaning_form_link_sha256": meaning_form_link_sha256,
            "text": text,
            "passage": canonical_passage(passage),
        }
    )


def _read_passage(readers: Any, table: str, row_id: int) -> dict[str, Any] | None:
    if table == "tatoeba" or hasattr(readers, "sources"):
        from . import examples

        row = examples.passage_row(readers, row_id, table)
        if row is not None or table == "tatoeba":
            return row
    if hasattr(readers, "read_passage"):
        found: dict[str, Any] | None = readers.read_passage(table, row_id)
        return found
    return None


def _extract_rows(doc: Any, keys: tuple[str, ...]) -> list[Any]:
    if isinstance(doc, list):
        return list(doc)
    if isinstance(doc, dict):
        for key in keys:
            val = doc.get(key)
            if isinstance(val, list):
                return list(val)
    raise Refusal("decisions_input_malformed")


def _normalize_actor_strict(actor: Any) -> tuple[dict[str, str] | None, bool]:
    if not isinstance(actor, dict):
        return None, False
    model, m_ok = _opt_str(actor.get("model"))
    if not m_ok:
        return None, False
    task_s, t_ok = _opt_str(actor.get("task"))
    id_s, i_ok = _opt_str(actor.get("id"))
    if not t_ok or not i_ok:
        return None, False
    m = model or ""
    t = task_s or id_s or ""
    return {"model": m, "family": MODEL_FAMILIES.get(m, ""), "task": t}, True


def _normalize_actor(actor: dict[str, Any] | None) -> dict[str, str]:
    parsed, ok = _normalize_actor_strict(actor)
    if not ok or parsed is None:
        return {"model": "", "family": "", "task": ""}
    return parsed


def _actor_from_doc(doc: Any, field: str) -> tuple[dict[str, str], bool]:
    empty = {"model": "", "family": "", "task": ""}
    if not isinstance(doc, dict):
        return empty, True
    raw: Any = None
    for key in (field, "by", "actor"):
        if key in doc and doc[key] is not None:
            raw = doc[key]
            break
    base: dict[str, str] = {}
    if raw is not None:
        if isinstance(raw, dict):
            parsed, ok = _normalize_actor_strict(raw)
            if not ok or parsed is None:
                return empty, False
            base["model"] = parsed["model"]
            base["task"] = parsed["task"]
        elif isinstance(raw, str):
            if raw.strip():
                base["model"] = raw.strip()
        else:
            return empty, False
    for key in ("model", "task"):
        val = doc.get(key)
        if val is not None:
            if not isinstance(val, str):
                return empty, False
            if not base.get(key) and val.strip():
                base[key] = val.strip()
    m = base.get("model", "")
    t = base.get("task", "")
    return {"model": m, "family": MODEL_FAMILIES.get(m, ""), "task": t}, True


def _resolve_row_actor(
    row_raw: Any,
    doc_declared: dict[str, str],
    doc_ok: bool,
    cli_model: str,
    cli_task: str,
    mismatch_reason: str,
) -> tuple[dict[str, str] | None, str | None]:
    """Check declared doc/row identity against CLI attestation; disagreeing or malformed rows are skipped."""
    if not doc_ok:
        return None, mismatch_reason
    if doc_declared["model"] and doc_declared["model"] != cli_model:
        return None, mismatch_reason
    row_task = ""
    if row_raw is not None:
        row_actor, row_ok = _normalize_actor_strict(row_raw)
        if not row_ok or row_actor is None:
            return None, mismatch_reason
        if row_actor["model"] and row_actor["model"] != cli_model:
            return None, mismatch_reason
        row_task = row_actor["task"]
    task = cli_task or row_task or doc_declared["task"]
    return {"model": cli_model, "family": MODEL_FAMILIES[cli_model], "task": task}, None


def validate_attestation(
    picked_by_override: dict[str, str] | None,
    approved_by_override: dict[str, str] | None,
    picks_sha256: str | None,
) -> tuple[str, str, str, str, str]:
    """Validate required CLI attestation before reading any answer file."""
    cli_picked_model = str((picked_by_override or {}).get("model") or "").strip()
    cli_picked_task = str((picked_by_override or {}).get("task") or "").strip()
    cli_approved_model = str((approved_by_override or {}).get("model") or "").strip()
    cli_approved_task = str((approved_by_override or {}).get("task") or "").strip()
    expected_picks_sha = str(picks_sha256 or "").strip().lower()

    if not cli_picked_model:
        raise Refusal("missing_picked_by_model")
    if not cli_approved_model:
        raise Refusal("missing_approved_by_model")
    if not expected_picks_sha:
        raise Refusal("missing_picks_sha256")
    if not SHA256_RE.fullmatch(expected_picks_sha):
        raise Refusal("picks_sha256_mismatch")
    if cli_picked_model not in MODEL_FAMILIES:
        raise Refusal(f"unknown_picker_model:{cli_picked_model}")
    if cli_approved_model not in UKRAINIAN_REVIEWERS:
        raise Refusal(f"unknown_reviewer_model:{cli_approved_model}")
    if MODEL_FAMILIES[cli_picked_model] == UKRAINIAN_REVIEWERS[cli_approved_model]:
        raise Refusal(f"same_family_review:{MODEL_FAMILIES[cli_picked_model]}")
    return cli_picked_model, cli_picked_task, cli_approved_model, cli_approved_task, expected_picks_sha


def _is_independent(picked_by: dict[str, str], approved_by: dict[str, str]) -> bool:
    if not (picked_by.get("model") and picked_by.get("task")):
        return False
    if not (approved_by.get("model") and approved_by.get("task")):
        return False
    p_family = MODEL_FAMILIES.get(picked_by["model"])
    a_family = UKRAINIAN_REVIEWERS.get(approved_by["model"])
    if not p_family or not a_family:
        return False
    return p_family != a_family


def load_pilot_homonyms(root: Path | None) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    base = root or ROOT
    pilot_path = base / PILOT
    if not pilot_path.exists():
        return {}, {}
    pilot = load_json_safe(pilot_path.read_bytes())
    homonym_decisions = pilot.get("homonym_decisions") or {}
    a1_homonyms: dict[str, dict[str, Any]] = {}
    for word_id, group in (pilot.get("homonym_cards") or {}).items():
        for card in group.get("cards") or []:
            if card.get("a1_view"):
                a1_homonyms[word_id] = {**card, "decided_by": group.get("decided_by", "")}
                break
    return homonym_decisions, a1_homonyms


def _normalize_binding_input(raw: Any) -> tuple[dict[str, Any] | None, str | None]:
    """Parse one `binding` object from a pick or review row into a normalized shape."""
    if raw is None:
        return None, None
    if not isinstance(raw, dict):
        return None, "binding_malformed"
    entry_val = raw.get("entry")
    entry: int | None = None
    if entry_val is not None:
        entry = parse_id(entry_val)
        if entry is None:
            return None, "binding_malformed"

    raw_ulif = raw.get("ulif")
    ulif: list[dict[str, Any]] = []
    if raw_ulif is not None:
        if not isinstance(raw_ulif, list):
            return None, "binding_malformed"
        seen_uids: set[int] = set()
        for item in raw_ulif:
            if not isinstance(item, dict):
                return None, "binding_malformed"
            uid = parse_id(item.get("ulif_entry_id"))
            if uid is None or uid in seen_uids:
                return None, "binding_malformed"
            seen_uids.add(uid)
            raw_gloss = item.get("sense_gloss")
            if raw_gloss is not None and not isinstance(raw_gloss, str):
                return None, "binding_malformed"
            hw_s, hw_ok = _opt_str(item.get("headword"))
            if not hw_ok:
                return None, "binding_malformed"
            sha_s, sha_ok = _opt_str(item.get("sha256"))
            if not sha_ok:
                return None, "binding_malformed"
            u_entry: dict[str, Any] = {
                "ulif_entry_id": uid,
                "sense_gloss": raw_gloss or "",
            }
            if hw_s:
                u_entry["headword"] = hw_s
            if item.get("sha256") is not None:
                u_entry["sha256"] = sha_s or ""
            ulif.append(u_entry)

    raw_part = raw.get("partition")
    part_top, part_top_ok = _opt_str(raw_part)
    if not part_top_ok:
        return None, "binding_malformed"

    raw_dict = raw.get("dictionary")
    dictionary: dict[str, Any] | None = None
    partition: str | None = part_top or None
    if raw_dict is not None:
        if not isinstance(raw_dict, dict):
            return None, "binding_malformed"
        table, table_ok = _opt_str(raw_dict.get("table"))
        dict_id = parse_id(raw_dict.get("id"))
        dict_part, dict_part_ok = _opt_str(raw_dict.get("partition"))
        dict_sha, dict_sha_ok = _opt_str(raw_dict.get("sha256"))
        if not (table_ok and table and dict_id is not None and dict_part_ok and dict_sha_ok):
            return None, "binding_malformed"
        if dict_part and part_top and dict_part != part_top:
            return None, "binding_malformed"
        part_str = dict_part or part_top or ""
        if not part_str:
            return None, "binding_malformed"
        dictionary = {"table": table, "id": dict_id, "partition": part_str}
        if raw_dict.get("sha256") is not None:
            dictionary["sha256"] = dict_sha or ""
        partition = part_str

    dict_top_sha, dict_top_sha_ok = _opt_str(raw.get("dictionary_sha256"))
    vesum_sha, vesum_sha_ok = _opt_str(raw.get("vesum_entry_sha256"))
    entry_sha, entry_sha_ok = _opt_str(raw.get("entry_sha256"))
    build_sha, build_sha_ok = _opt_str(raw.get("vesum_build_sha256"))
    hom_key, hom_key_ok = _opt_str(raw.get("homonym_key"))
    if not (dict_top_sha_ok and vesum_sha_ok and entry_sha_ok and build_sha_ok and hom_key_ok):
        return None, "binding_malformed"

    # "article" alone cannot identify a row. Both inputs must pin it independently.
    if partition == "article" and (not dictionary or not (dictionary.get("sha256") or dict_top_sha)):
        return None, "binding_malformed"
    if entry is None and not ulif and partition is None:
        return None, "binding_malformed"

    out: dict[str, Any] = {"entry": entry, "ulif": ulif, "dictionary": dictionary, "partition": partition}
    if raw.get("dictionary_sha256") is not None:
        out["dictionary_sha256"] = dict_top_sha or ""
    if raw.get("vesum_entry_sha256") is not None:
        out["vesum_entry_sha256"] = vesum_sha or ""
    if raw.get("entry_sha256") is not None:
        out["entry_sha256"] = entry_sha or ""
    if raw.get("vesum_build_sha256") is not None:
        out["vesum_build_sha256"] = build_sha or ""
    if hom_key:
        out["homonym_key"] = hom_key
    return out, None


def _bindings_agree(pick_b: dict[str, Any], rev_b: dict[str, Any]) -> bool:
    """True when picker and reviewer name the same VESUM entry, ULIF id set, and dictionary partition."""
    if pick_b["entry"] != rev_b["entry"]:
        return False
    if {u["ulif_entry_id"] for u in pick_b["ulif"]} != {u["ulif_entry_id"] for u in rev_b["ulif"]}:
        return False
    if pick_b["partition"] != rev_b["partition"]:
        return False
    p_dict, r_dict = pick_b["dictionary"], rev_b["dictionary"]
    if (
        p_dict is not None
        and r_dict is not None
        and (p_dict["table"] != r_dict["table"] or p_dict["id"] != r_dict["id"])
    ):
        return False
    p_hk, r_hk = pick_b.get("homonym_key"), rev_b.get("homonym_key")
    return not (p_hk and r_hk and p_hk != r_hk)


def _verify_binding_digests(
    pick_b: dict[str, Any],
    rev_b: dict[str, Any],
    resolved_binding: dict[str, Any],
    readers: Any,
) -> str | None:
    """Verify every digest and ULIF label supplied by picker or reviewer against live store digests."""
    store_dict_sha = (
        resolved_binding["homonym"]["dictionary"].get("sha256") if resolved_binding.get("homonym") is not None else None
    )
    for side in (pick_b, rev_b):
        side_dict = side.get("dictionary")
        if (
            isinstance(side_dict, dict)
            and "sha256" in side_dict
            and (not store_dict_sha or side_dict["sha256"] != store_dict_sha)
        ):
            return "binding_store_changed"
        if "dictionary_sha256" in side and (not store_dict_sha or side["dictionary_sha256"] != store_dict_sha):
            return "binding_store_changed"

    store_ulif_by_id = {u["ulif_entry_id"]: u for u in resolved_binding.get("verified_ulif") or []}
    for side in (pick_b, rev_b):
        for item in side.get("ulif") or []:
            live_u = store_ulif_by_id.get(item["ulif_entry_id"])
            if "sha256" in item:
                store_u_sha = live_u.get("sha256") if live_u is not None else None
                if not store_u_sha or item["sha256"] != store_u_sha:
                    return "binding_store_changed"
            if live_u is not None:
                if item.get("headword") and live_u.get("headword") and item["headword"] != live_u["headword"]:
                    return "binding_ulif_entry_missing"
                if live_u.get("sense_gloss") and item.get("sense_gloss") != live_u["sense_gloss"]:
                    return "binding_ulif_entry_missing"

    store_vesum_sha = resolved_binding.get("vesum_entry_sha256")
    for side in (pick_b, rev_b):
        for key in ("vesum_entry_sha256", "entry_sha256"):
            if key in side and (not store_vesum_sha or side[key] != store_vesum_sha):
                return "binding_store_changed"
        if "vesum_build_sha256" in side:
            store_build_sha = (readers.pins() or {}).get("vesum_build_sha256") if hasattr(readers, "pins") else None
            if not store_build_sha or side["vesum_build_sha256"] != store_build_sha:
                return "binding_store_changed"
    return None


def _exc_reason(exc: Exception) -> str:
    return f"refusal:{exc}" if isinstance(exc, Refusal) else f"error:{type(exc).__name__}:{exc}"


def core_government_digest(header: dict[str, Any] | None, sense: dict[str, Any]) -> str:
    """Stable digest of a card's core government (header + selected sense)."""
    h_gov = [{"frame": g.get("frame"), "reading": g.get("reading")} for g in ((header or {}).get("government") or [])]
    s_gov = [{"frame": g.get("frame"), "reading": g.get("reading")} for g in (sense.get("government") or [])]
    return digest({"header": h_gov, "sense": s_gov})


_core_government_digest = core_government_digest


def _core_government_was_inflection_repaired(header: dict[str, Any] | None, sense: dict[str, Any]) -> bool:
    """True when the legacy government parser would have falsely extracted an inflection ending on this card."""
    from . import dictionary as dic

    hdr_text = str((header or {}).get("text") or "")
    if hdr_text and dic.stripped_inflection_government(hdr_text, 0, len(hdr_text), is_header=True):
        return True
    qual_text = str(sense.get("qualifier") or "")
    return bool(qual_text and dic.stripped_inflection_government(qual_text, 0, len(qual_text), is_header=False))


def _perfective_sense_rejected(
    readers: Any,
    lemma: str,
    grammar: dict[str, Any] | None,
    header: dict[str, Any] | None,
    dict_info: dict[str, Any] | None,
    vesum_ids: list[int],
    sense: dict[str, Any],
) -> bool:
    """True when `sense` cannot serve as a perfective lesson meaning for a perfective verb card."""
    if (grammar or {}).get("pos") != "verb" or (grammar or {}).get("aspect") != "perf":
        return False
    from . import dictionary as dic

    hdr_text = str((header or {}).get("text") or "")
    fake_source = {
        "table": str((dict_info or {}).get("source") or "sum20_mirror_articles"),
        "id": (dict_info or {}).get("id") or 0,
        "article_text": hdr_text,
    }
    redir = (dict_info or {}).get("redirect")
    shared_pair = (header or {}).get("shared_aspect_pair")
    default_head = (shared_pair.get("imperf") if isinstance(shared_pair, dict) else None) or (
        redir.get("to") if isinstance(redir, dict) else None
    )
    a_heads = dic.aspect_heads(fake_source, (0, len(hdr_text)), default_head=default_head) if hdr_text else []
    partner_ref = sense.get("partner_ref")
    has_partner_ref = bool(
        isinstance(partner_ref, dict)
        and partner_ref.get("target")
        and partner_ref.get("from_locator")
        and partner_ref.get("target_locator")
    )
    is_comb = dic.is_combined_aspect_article(a_heads, redir, lemma) or has_partner_ref
    pair_names_both = (dic.shared_aspect_partner(a_heads, lemma) is not None) or has_partner_ref
    fit = dic.classify_perfective_sense(
        sense,
        analyses=getattr(readers, "analyses", None),
        ulif_entries=getattr(readers, "ulif_entries", None),
        is_combined_article=is_comb,
        pair_names_both=pair_names_both,
        own_entries={int(e) for e in vesum_ids},
    )
    return fit not in ("perfective", "shared_pair")


def _read_store_sense(
    readers: Any,
    word_row: dict[str, Any],
    entry: int,
    sense_id: str,
    *,
    resolved_binding: dict[str, Any] | None = None,
    a1_homonyms: dict[str, dict[str, Any]] | None = None,
    homonym_decisions: dict[str, dict[str, Any]] | None = None,
    get_aux: Any = None,
) -> tuple[dict[str, Any] | None, str | None, str | None, list[int], dict[str, Any] | None]:
    """Re-read one sense, its meaning-form link, compiled VESUM entry IDs, and block metadata through `build`."""
    from . import build as build_mod

    block, teaching = build_mod.resolve_bound_sense_block(
        readers,
        word_row,
        entry,
        resolved_binding=resolved_binding,
        a1_homonyms=a1_homonyms,
        homonym_decisions=homonym_decisions,
        get_aux=get_aux,
    )
    if block is None or block.get("state") != "bound":
        return None, teaching, None, [], None
    link_sha = block.get("meaning_form_link_sha256")
    if not isinstance(link_sha, str) or not link_sha:
        return None, teaching, None, [], None
    raw_entries = block.get("vesum_entry_ids")
    compiled_entries = [int(e) for e in raw_entries] if isinstance(raw_entries, list) else []
    sense = next((s for s in block.get("senses") or [] if s.get("sense_id") == sense_id), None)
    return sense, teaching, link_sha, compiled_entries, block


def _word_index(
    words_doc: dict[str, Any],
) -> tuple[
    dict[str, dict[str, Any]],
    dict[tuple[int, str], dict[str, Any]],
    dict[int, list[dict[str, Any]]],
    dict[str, list[dict[str, Any]]],
    set[str],
]:
    by_card_id: dict[str, dict[str, Any]] = {}
    by_entry_word: dict[tuple[int, str], dict[str, Any]] = {}
    by_entry: dict[int, list[dict[str, Any]]] = {}
    by_word: dict[str, list[dict[str, Any]]] = {}
    used_card_ids: set[str] = set()
    for row in words_doc.get("rows") or []:
        cid = row.get("card_id")
        if cid:
            cid_s = str(cid)
            used_card_ids.add(cid_s)
            by_card_id[cid_s] = row
        if row.get("form_of"):
            continue
        norm = normalize_key(row["word"])
        by_word.setdefault(norm, []).append(row)
        eid = parse_id(row.get("entry"))
        if eid is None:
            continue
        by_entry_word[(eid, norm)] = row
        by_entry.setdefault(eid, []).append(row)
    return by_card_id, by_entry_word, by_entry, by_word, used_card_ids


def _deterministic_card_id(entry: int, word: str, reserved: set[str], minted: dict[tuple[int, str], str]) -> str:
    """Mint a deterministic opaque `wc_` card ID for a multi-entry pick not pinned in `words.json`."""
    norm = normalize_key(word)
    key = (entry, norm)
    if key in minted:
        return minted[key]
    salt = 0
    while True:
        seed = f"a1-v9:entry:{entry}:{norm}" if salt == 0 else f"a1-v9:entry:{entry}:{norm}:{salt}"
        raw = hashlib.sha256(seed.encode()).digest()
        candidate = "wc_" + "".join(ALPHABET[b % len(ALPHABET)] for b in raw[:12])
        if candidate not in reserved:
            reserved.add(candidate)
            minted[key] = candidate
            return candidate
        salt += 1


def multi_entry_word_row(
    ambig: dict[str, Any],
    entry: int,
    readers: Any,
    reserved: set[str],
    minted: dict[tuple[int, str], str],
) -> dict[str, Any]:
    """Build the synthetic word row `decide` uses for one explicit VESUM entry of a multi-entry word."""
    pos: str | None = None
    if readers is not None and hasattr(readers, "entry_forms"):
        forms = readers.entry_forms(entry)
        if forms:
            pos = str(forms[0].get("pos") or "") or None
    return {
        "card_id": _deterministic_card_id(entry, ambig["word"], reserved, minted),
        "word": ambig["word"],
        "entry": entry,
        "pos": pos,
        "lesson": ambig.get("lesson"),
    }


def _resolve_word_row(
    entry: int,
    word: str,
    by_entry_word: dict[tuple[int, str], dict[str, Any]],
    by_entry: dict[int, list[dict[str, Any]]],
    by_word: dict[str, list[dict[str, Any]]],
    reserved: set[str],
    minted: dict[tuple[int, str], str],
    readers: Any = None,
    bound_by_entry_word: dict[tuple[int, str], dict[str, Any]] | None = None,
    overridden_entries: dict[str, int] | None = None,
) -> dict[str, Any] | None:
    norm = normalize_key(word)
    overridden = overridden_entries or {}
    if bound_by_entry_word is not None:
        bound = bound_by_entry_word.get((entry, norm))
        if bound is not None:
            return bound
    direct = by_entry_word.get((entry, norm))
    if direct is not None and overridden.get(direct["card_id"], entry) == entry:
        return direct
    matches = [r for r in by_entry.get(entry, []) if overridden.get(r["card_id"], entry) == entry]
    if len(matches) == 1:
        return matches[0]
    word_rows = by_word.get(norm, [])
    # A pick naming an explicit VESUM entry for a word marked `several_dictionary_entries`
    # (e.g. `коли` 170386 adv and 170387 conj) gets its own deterministic card for that entry.
    ambig = next((r for r in word_rows if r.get("entry") is None), None)
    if ambig is None:
        return None
    return multi_entry_word_row(ambig, entry, readers, reserved, minted)


def decide(
    picks_path: Path,
    review_path: Path,
    out_path: Path,
    readers: Any,
    words_doc: dict[str, Any],
    *,
    picked_by_override: dict[str, str] | None = None,
    approved_by_override: dict[str, str] | None = None,
    picks_sha256: str | None = None,
    decisions_dir: Path | None = None,
    root: Path | None = None,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Turn a picks file and a review file into a verified `a1-v9-decisions.v1` file.

    Requires CLI attestation (`picked_by_override['model']`, `approved_by_override['model']`,
    and `picks_sha256`) before reading any answer file. Returns `(decision_doc, skipped_reports)`.
    Any row, binding, or example failing a check is recorded in `skipped_reports` and omitted;
    it never stops processing the rest.
    """
    from . import build as build_mod

    cli_picked_model, cli_picked_task, cli_approved_model, cli_approved_task, expected_picks_sha = validate_attestation(
        picked_by_override, approved_by_override, picks_sha256
    )

    picks_bytes = picks_path.read_bytes()
    actual_picks_sha = hashlib.sha256(picks_bytes).hexdigest()
    if actual_picks_sha != expected_picks_sha:
        raise Refusal("picks_sha256_mismatch")

    review_bytes = review_path.read_bytes()

    picks_doc = load_json_safe(picks_bytes)
    review_doc = load_json_safe(review_bytes)

    picks_rows = _extract_rows(picks_doc, ("rows", "picks", "items"))
    review_rows = _extract_rows(review_doc, ("rows", "reviews", "items"))
    doc_picked_declared, doc_picked_ok = _actor_from_doc(picks_doc, "picked_by")
    doc_approved_declared, doc_approved_ok = _actor_from_doc(review_doc, "approved_by")
    homonym_decisions, a1_homonyms = load_pilot_homonyms(root)
    d_dir = decisions_dir if decisions_dir is not None else ((root or ROOT) / DECISIONS_DIR)
    existing_bindings = load_bindings(d_dir, exclude=out_path)

    by_card_id, by_entry_word, by_entry, by_word, reserved_ids = _word_index(words_doc)
    verified_existing_bindings: dict[str, tuple[dict[str, Any] | None, str | None]] = {}

    def _get_verified_existing_binding(cid: str, wrow: dict[str, Any]) -> tuple[dict[str, Any] | None, str | None]:
        if cid in verified_existing_bindings:
            return verified_existing_bindings[cid]
        existing_b = existing_bindings.get(cid)
        if existing_b is None:
            res: tuple[dict[str, Any] | None, str | None] = (None, None)
        else:
            wkey = wrow.get("word_id") or cid
            try:
                res = build_mod._resolve_verified_binding(
                    existing_b, cid, wkey, wrow["word"], wrow.get("entry"), readers
                )
            except Exception as exc:
                res = (None, _exc_reason(exc))
        verified_existing_bindings[cid] = res
        return res

    bound_by_entry_word: dict[tuple[int, str], dict[str, Any]] = {}
    bound_key_counts: dict[tuple[int, str], int] = {}
    overridden_entries: dict[str, int] = {}
    for b_cid, b_item in existing_bindings.items():
        b_row = by_card_id.get(b_cid)
        if b_row is None or b_item.get("_conflict"):
            continue
        res_b, b_err = _get_verified_existing_binding(b_cid, b_row)
        if b_err is not None or res_b is None or res_b.get("effective_entry") is None:
            continue
        b_eid = int(res_b["effective_entry"])
        row_eid = parse_id(b_row.get("entry"))
        if row_eid is not None and b_eid != row_eid:
            overridden_entries[b_cid] = b_eid
        if row_eid is not None and b_eid == row_eid:
            continue
        b_key = (b_eid, normalize_key(b_row["word"]))
        bound_key_counts[b_key] = bound_key_counts.get(b_key, 0) + 1
        if bound_key_counts[b_key] == 1:
            bound_by_entry_word[b_key] = b_row
        else:
            bound_by_entry_word.pop(b_key, None)
    minted_ids: dict[tuple[int, str], str] = {}
    get_aux = build_mod.make_aux_loader(readers)

    cards: dict[str, dict[str, Any]] = {}
    bindings: dict[str, dict[str, Any]] = {}
    skipped: list[dict[str, Any]] = []

    reviews_by_card_id: dict[str, dict[str, Any]] = {}
    duplicate_review_card_ids: set[str] = set()
    reviews_by_entry: dict[int, dict[str, Any]] = {}
    duplicate_review_entries: set[int] = set()

    for rrow in review_rows:
        if not isinstance(rrow, dict):
            skipped.append({"card_id": None, "entry": None, "word": "", "reason": "review_row_malformed"})
            continue
        rcid, rcid_ok = _opt_str(rrow.get("card_id"))
        r_has_binding = rrow.get("binding") is not None
        raw_rentry = rrow.get("entry")
        rentry = parse_id(raw_rentry) if raw_rentry is not None else None
        rword_s, _ = _opt_str(rrow.get("word"))

        if not rcid_ok:
            skipped.append({"card_id": None, "entry": rentry, "word": rword_s or "", "reason": "card_id_malformed"})
            continue

        if rcid:
            # A review row with a `card_id` counts only for that card, never by entry.
            if rcid in duplicate_review_card_ids:
                continue
            if rcid in reviews_by_card_id:
                del reviews_by_card_id[rcid]
                duplicate_review_card_ids.add(rcid)
            else:
                reviews_by_card_id[rcid] = rrow
            continue

        if r_has_binding:
            # A review row carrying a `binding` must carry a `card_id` from `words.json`.
            skipped.append(
                {"card_id": None, "entry": rentry, "word": rword_s or "", "reason": "binding_card_id_missing"}
            )
            continue

        if raw_rentry is not None and rentry is None:
            skipped.append({"card_id": None, "entry": None, "word": rword_s or "", "reason": "entry_malformed"})
            continue

        if rentry is not None:
            if rentry in duplicate_review_entries:
                continue
            if rentry in reviews_by_entry:
                del reviews_by_entry[rentry]
                duplicate_review_entries.add(rentry)
            else:
                reviews_by_entry[rentry] = rrow

    # Pass 1: resolve each pick row's target card_id and effective entry to detect duplicates and ambiguity.
    pre_picks: list[dict[str, Any]] = []
    pick_card_counts: dict[str, int] = {}
    pick_entry_counts: dict[int, int] = {}

    for pick in picks_rows:
        if not isinstance(pick, dict):
            pre_picks.append({"err": "row_malformed", "card_id": None, "entry": None, "word": ""})
            continue
        raw_pick_binding = pick.get("binding")
        has_pick_binding = raw_pick_binding is not None
        pick_card_id, cid_ok = _opt_str(pick.get("card_id"))
        word, word_ok = _opt_str(pick.get("word"))
        raw_entry = pick.get("entry")
        parsed_entry = parse_id(raw_entry) if raw_entry is not None else None
        entry_ok = (raw_entry is None) or (parsed_entry is not None)
        pick_doubt, doubt_ok = _opt_bool(pick.get("doubt"))

        if cid_ok and pick_card_id and pick_card_id in by_card_id:
            pick_card_counts[pick_card_id] = pick_card_counts.get(pick_card_id, 0) + 1

        if not cid_ok:
            pre_picks.append({"err": "card_id_malformed", "card_id": None, "entry": parsed_entry, "word": word or ""})
            continue
        if not word_ok:
            pre_picks.append(
                {"err": "word_malformed", "card_id": pick_card_id or None, "entry": parsed_entry, "word": ""}
            )
            continue
        if not entry_ok:
            pre_picks.append(
                {"err": "entry_malformed", "card_id": pick_card_id or None, "entry": None, "word": word or ""}
            )
            continue
        if not doubt_ok:
            pre_picks.append(
                {"err": "doubt_malformed", "card_id": pick_card_id or None, "entry": parsed_entry, "word": word or ""}
            )
            continue

        word_row: dict[str, Any] | None = None
        if has_pick_binding:
            if not pick_card_id:
                pre_picks.append(
                    {"err": "binding_card_id_missing", "card_id": None, "entry": parsed_entry, "word": word or ""}
                )
                continue
            word_row = by_card_id.get(pick_card_id)
            if word_row is None:
                pre_picks.append(
                    {"err": "unknown_word_entry", "card_id": pick_card_id, "entry": parsed_entry, "word": word or ""}
                )
                continue
            resolved_word = word or str(word_row["word"])
            row_entry = parse_id(word_row.get("entry"))
            bind_entry = parse_id(raw_pick_binding.get("entry")) if isinstance(raw_pick_binding, dict) else None
            entry_for_pick = parsed_entry if parsed_entry is not None else row_entry
            count_entry = (
                parsed_entry if parsed_entry is not None else (bind_entry if bind_entry is not None else row_entry)
            )
        elif pick_card_id:
            word_row = by_card_id.get(pick_card_id)
            if word_row is None:
                pre_picks.append(
                    {"err": "unknown_word_entry", "card_id": pick_card_id, "entry": parsed_entry, "word": word or ""}
                )
                continue
            resolved_word = word or str(word_row["word"])
            row_entry = parse_id(word_row.get("entry"))
            res_ex_b, ex_b_err = _get_verified_existing_binding(pick_card_id, word_row)
            expected_entry = (
                parse_id(res_ex_b.get("effective_entry")) if (res_ex_b is not None and ex_b_err is None) else row_entry
            )
            if parsed_entry is not None and expected_entry is not None and parsed_entry != expected_entry:
                pre_picks.append(
                    {"err": "entry_mismatch", "card_id": pick_card_id, "entry": parsed_entry, "word": resolved_word}
                )
                continue
            entry_for_pick = parsed_entry if parsed_entry is not None else expected_entry
            count_entry = entry_for_pick
        else:
            if parsed_entry is None or not word:
                pre_picks.append(
                    {"err": "missing_entry_or_word", "card_id": None, "entry": parsed_entry, "word": word or ""}
                )
                continue
            try:
                word_row = _resolve_word_row(
                    parsed_entry,
                    word,
                    by_entry_word,
                    by_entry,
                    by_word,
                    reserved_ids,
                    minted_ids,
                    readers,
                    bound_by_entry_word,
                    overridden_entries,
                )
            except Exception as exc:
                pre_picks.append({"err": _exc_reason(exc), "card_id": None, "entry": parsed_entry, "word": word})
                continue
            if word_row is None:
                pre_picks.append({"err": "unknown_word_entry", "card_id": None, "entry": parsed_entry, "word": word})
                continue
            resolved_word = word
            entry_for_pick = parsed_entry
            count_entry = parsed_entry
            cid_resolved = word_row["card_id"]
            pick_card_counts[cid_resolved] = pick_card_counts.get(cid_resolved, 0) + 1

        if count_entry is not None:
            pick_entry_counts[count_entry] = pick_entry_counts.get(count_entry, 0) + 1

        pre_picks.append(
            {
                "err": None,
                "pick": pick,
                "word_row": word_row,
                "card_id": word_row["card_id"],
                "word": resolved_word,
                "parsed_entry": parsed_entry,
                "entry": entry_for_pick,
                "has_pick_binding": has_pick_binding,
                "pick_doubt": pick_doubt,
            }
        )

    # Pass 2: validate each resolved pick row against its review and the live store.
    for info in pre_picks:
        if info["err"] is not None:
            skipped.append(
                {"card_id": info["card_id"], "entry": info["entry"], "word": info["word"], "reason": info["err"]}
            )
            continue

        pick = info["pick"]
        word_row = info["word_row"]
        card_id = info["card_id"]
        word_key = word_row.get("word_id") or card_id
        word = info["word"]
        parsed_entry = info["parsed_entry"]
        entry: int | None = info["entry"]
        has_pick_binding = info["has_pick_binding"]
        raw_pick_binding = pick.get("binding")

        if pick_card_counts.get(card_id, 0) > 1:
            skipped.append({"card_id": card_id, "entry": entry, "word": word, "reason": "duplicate_row"})
            continue

        if info["pick_doubt"]:
            skipped.append({"card_id": card_id, "entry": entry, "word": word, "reason": "pick_doubt"})
            continue

        if card_id in duplicate_review_card_ids:
            skipped.append({"card_id": card_id, "entry": entry, "word": word, "reason": "duplicate_row"})
            continue

        review = reviews_by_card_id.get(card_id)
        if review is not None:
            if (
                not has_pick_binding
                and entry is not None
                and pick_entry_counts.get(entry, 0) == 1
                and (entry in reviews_by_entry or entry in duplicate_review_entries)
            ):
                skipped.append({"card_id": card_id, "entry": entry, "word": word, "reason": "duplicate_row"})
                continue
        elif has_pick_binding:
            skipped.append({"card_id": card_id, "entry": entry, "word": word, "reason": "review_missing"})
            continue
        elif entry is not None:
            if entry in duplicate_review_entries:
                skipped.append({"card_id": card_id, "entry": entry, "word": word, "reason": "duplicate_row"})
                continue
            cand_rev = reviews_by_entry.get(entry)
            if cand_rev is not None:
                if pick_entry_counts.get(entry, 0) != 1:
                    skipped.append({"card_id": card_id, "entry": entry, "word": word, "reason": "review_ambiguous"})
                    continue
                review = cand_rev

        if review is None:
            skipped.append({"card_id": card_id, "entry": entry, "word": word, "reason": "review_missing"})
            continue

        raw_rev_entry = review.get("entry")
        rev_entry = parse_id(raw_rev_entry) if raw_rev_entry is not None else None
        if raw_rev_entry is not None and rev_entry is None:
            skipped.append({"card_id": card_id, "entry": entry, "word": word, "reason": "entry_malformed"})
            continue
        _, rev_word_ok = _opt_str(review.get("word"))
        if not rev_word_ok:
            skipped.append({"card_id": card_id, "entry": entry, "word": word, "reason": "word_malformed"})
            continue
        if word_row.get("kind") == "name" and (word != word_row["word"] or review.get("word", word) != word):
            skipped.append(
                {"card_id": card_id, "entry": entry, "word": word, "reason": "proper_name_identity_mismatch"}
            )
            continue
        rev_doubt, rev_doubt_ok = _opt_bool(review.get("doubt"))
        if not rev_doubt_ok:
            skipped.append({"card_id": card_id, "entry": entry, "word": word, "reason": "doubt_malformed"})
            continue
        if rev_doubt:
            skipped.append({"card_id": card_id, "entry": entry, "word": word, "reason": "review_doubt"})
            continue

        picked_by, p_err = _resolve_row_actor(
            pick.get("picked_by"),
            doc_picked_declared,
            doc_picked_ok,
            cli_picked_model,
            cli_picked_task,
            "picker_model_mismatch",
        )
        if p_err or picked_by is None:
            skipped.append(
                {"card_id": card_id, "entry": entry, "word": word, "reason": p_err or "picker_model_mismatch"}
            )
            continue
        approved_by, a_err = _resolve_row_actor(
            review.get("approved_by"),
            doc_approved_declared,
            doc_approved_ok,
            cli_approved_model,
            cli_approved_task,
            "reviewer_model_mismatch",
        )
        if a_err or approved_by is None:
            skipped.append(
                {"card_id": card_id, "entry": entry, "word": word, "reason": a_err or "reviewer_model_mismatch"}
            )
            continue

        raw_rev_binding = review.get("binding")
        has_rev_binding = raw_rev_binding is not None
        resolved_binding: dict[str, Any] | None = None
        try:
            if has_pick_binding or has_rev_binding:
                pick_b: dict[str, Any] | None = None
                rev_b: dict[str, Any] | None = None
                if has_pick_binding:
                    pick_b, pb_err = _normalize_binding_input(raw_pick_binding)
                    if pb_err or pick_b is None:
                        skipped.append(
                            {
                                "card_id": card_id,
                                "entry": entry,
                                "word": word,
                                "reason": pb_err or "binding_malformed",
                            }
                        )
                        continue
                if has_rev_binding:
                    rev_b, rb_err = _normalize_binding_input(raw_rev_binding)
                    if rb_err or rev_b is None:
                        skipped.append(
                            {
                                "card_id": card_id,
                                "entry": entry,
                                "word": word,
                                "reason": rb_err or "binding_malformed",
                            }
                        )
                        continue
                if not (has_pick_binding and has_rev_binding) or pick_b is None or rev_b is None:
                    reason = "binding_review_missing" if has_pick_binding else "binding_mismatch"
                    skipped.append({"card_id": card_id, "entry": entry, "word": word, "reason": reason})
                    continue
                if parsed_entry is not None and pick_b["entry"] is not None and parsed_entry != pick_b["entry"]:
                    skipped.append(
                        {"card_id": card_id, "entry": entry, "word": word, "reason": "binding_entry_mismatch"}
                    )
                    continue
                if rev_entry is not None and rev_b["entry"] is not None and rev_entry != rev_b["entry"]:
                    skipped.append(
                        {"card_id": card_id, "entry": entry, "word": word, "reason": "binding_entry_mismatch"}
                    )
                    continue
                if not _bindings_agree(pick_b, rev_b):
                    skipped.append({"card_id": card_id, "entry": entry, "word": word, "reason": "binding_mismatch"})
                    continue
                if not picked_by["task"] or not approved_by["task"]:
                    skipped.append({"card_id": card_id, "entry": entry, "word": word, "reason": "binding_task_missing"})
                    continue
                binding_deciders = [
                    {"model": cli_picked_model, "family": MODEL_FAMILIES[cli_picked_model], "task": picked_by["task"]},
                    {
                        "model": cli_approved_model,
                        "family": MODEL_FAMILIES[cli_approved_model],
                        "task": approved_by["task"],
                    },
                ]
                candidate_ulif = [{k: v for k, v in u.items() if k != "sha256"} for u in pick_b["ulif"]]
                candidate_binding: dict[str, Any] = {
                    "entry": pick_b["entry"],
                    "ulif": candidate_ulif,
                    "partition": pick_b["partition"],
                    "decided_by": binding_deciders,
                }
                raw_dict_spec = pick_b["dictionary"] or rev_b["dictionary"]
                if raw_dict_spec is not None:
                    candidate_binding["dictionary"] = {k: v for k, v in raw_dict_spec.items() if k != "sha256"}
                    if pick_b["partition"] == "article":
                        candidate_binding["dictionary_sha256"] = raw_dict_spec.get("sha256") or pick_b.get(
                            "dictionary_sha256"
                        )
                hom_key = pick_b.get("homonym_key") or rev_b.get("homonym_key")
                if hom_key:
                    candidate_binding["homonym_key"] = hom_key
                resolved_binding, bind_err = build_mod._resolve_verified_binding(
                    candidate_binding, card_id, word_key, word_row["word"], word_row.get("entry"), readers
                )
                if bind_err is not None or resolved_binding is None:
                    skipped.append(
                        {"card_id": card_id, "entry": entry, "word": word, "reason": bind_err or "binding_invalid"}
                    )
                    continue
                digest_err = _verify_binding_digests(pick_b, rev_b, resolved_binding, readers)
                if digest_err is not None:
                    skipped.append({"card_id": card_id, "entry": entry, "word": word, "reason": digest_err})
                    continue
                if resolved_binding["effective_entry"] is not None:
                    bound_eff = int(resolved_binding["effective_entry"])
                    if (parsed_entry is not None and parsed_entry != bound_eff) or (
                        rev_entry is not None and rev_entry != bound_eff
                    ):
                        skipped.append(
                            {"card_id": card_id, "entry": entry, "word": word, "reason": "binding_entry_mismatch"}
                        )
                        continue
                    entry = bound_eff
                binding_record: dict[str, Any] = {
                    "entry": resolved_binding["bound_entry"],
                    "ulif": resolved_binding["verified_ulif"],
                    "partition": resolved_binding["partition"],
                    "decided_by": binding_deciders,
                }
                if resolved_binding["homonym"] is not None:
                    binding_record["dictionary"] = resolved_binding["homonym"]["dictionary"]
                if resolved_binding.get("vesum_entry_sha256"):
                    binding_record["vesum_entry_sha256"] = resolved_binding["vesum_entry_sha256"]
                supplied_build_sha = pick_b.get("vesum_build_sha256") or rev_b.get("vesum_build_sha256")
                if supplied_build_sha:
                    binding_record["vesum_build_sha256"] = supplied_build_sha
                if hom_key:
                    binding_record["homonym_key"] = hom_key
                bindings[card_id] = binding_record
            else:
                existing_b = existing_bindings.get(card_id)
                if existing_b is not None:
                    resolved_binding, bind_err = _get_verified_existing_binding(card_id, word_row)
                    if bind_err is not None or resolved_binding is None:
                        skipped.append(
                            {
                                "card_id": card_id,
                                "entry": entry,
                                "word": word,
                                "reason": bind_err or "binding_invalid",
                            }
                        )
                        continue
                    saved_eff = parse_id(resolved_binding.get("effective_entry"))
                    if saved_eff is not None:
                        if parsed_entry is not None and parsed_entry != saved_eff:
                            skipped.append(
                                {"card_id": card_id, "entry": entry, "word": word, "reason": "entry_mismatch"}
                            )
                            continue
                        entry = saved_eff
                else:
                    list_entry = parse_id(word_row.get("entry"))
                    if list_entry is not None:
                        if parsed_entry is not None and parsed_entry != list_entry:
                            skipped.append(
                                {"card_id": card_id, "entry": entry, "word": word, "reason": "entry_mismatch"}
                            )
                            continue
                        if entry is None:
                            entry = list_entry
                if rev_entry is not None and entry is not None and rev_entry != entry:
                    skipped.append(
                        {"card_id": card_id, "entry": entry, "word": word, "reason": "review_entry_mismatch"}
                    )
                    continue

            sense_id_opt, pick_sense_ok = _opt_str(pick.get("sense_id"))
            def_sha_opt, pick_def_ok = _opt_str(pick.get("definition_sha256"))
            pick_link_opt, pick_link_ok = _opt_str(pick.get("meaning_form_link_sha256"))
            pick_gov_opt, pick_gov_ok = _opt_str(pick.get("government_sha256"))
            raw_pick_examples = pick.get("examples")
            pick_ex_ok = raw_pick_examples is None or isinstance(raw_pick_examples, list)
            rev_sense_opt, rev_sense_ok = _opt_str(review.get("sense_id"))
            rev_def_opt, rev_def_ok = _opt_str(review.get("definition_sha256"))
            rev_link_opt, rev_link_ok = _opt_str(review.get("meaning_form_link_sha256"))
            rev_gov_opt, rev_gov_ok = _opt_str(review.get("government_sha256"))
            raw_rev_examples = review.get("examples")
            rev_ex_ok = raw_rev_examples is None or isinstance(raw_rev_examples, list)

            if not pick_sense_ok or not rev_sense_ok:
                skipped.append({"card_id": card_id, "entry": entry, "word": word, "reason": "sense_id_malformed"})
                continue
            if not pick_def_ok or not rev_def_ok:
                skipped.append(
                    {"card_id": card_id, "entry": entry, "word": word, "reason": "definition_sha256_malformed"}
                )
                continue
            if not pick_gov_ok or not rev_gov_ok:
                skipped.append(
                    {"card_id": card_id, "entry": entry, "word": word, "reason": "government_sha256_malformed"}
                )
                continue
            if not pick_ex_ok or not rev_ex_ok:
                skipped.append({"card_id": card_id, "entry": entry, "word": word, "reason": "examples_malformed"})
                continue

            sense_id = sense_id_opt or ""
            def_sha = def_sha_opt or ""
            pick_link_sha = pick_link_opt or ""
            pick_examples: list[Any] = raw_pick_examples or []
            rev_examples: list[Any] = raw_rev_examples or []

            if (
                has_pick_binding
                and not sense_id
                and not def_sha
                and not pick_link_sha
                and not pick_examples
                and pick.get("cross_reference") is None
                and review.get("cross_reference") is None
            ):
                continue

            sense_verdict = review.get("sense")
            if sense_verdict != "approve":
                label = (
                    sense_verdict
                    if isinstance(sense_verdict, str) and sense_verdict
                    else ("missing" if sense_verdict is None else "invalid")
                )
                skipped.append(
                    {
                        "card_id": card_id,
                        "entry": entry,
                        "word": word,
                        "reason": f"sense_not_approved:{label}",
                    }
                )
                continue
            if not _is_independent(picked_by, approved_by):
                skipped.append({"card_id": card_id, "entry": entry, "word": word, "reason": "review_not_independent"})
                continue

            if not sense_id or not SHA256_RE.fullmatch(def_sha):
                skipped.append({"card_id": card_id, "entry": entry, "word": word, "reason": "missing_sense_or_digest"})
                continue
            if not pick_link_ok or not SHA256_RE.fullmatch(pick_link_sha):
                skipped.append(
                    {"card_id": card_id, "entry": entry, "word": word, "reason": "meaning_form_link_missing"}
                )
                continue
            if entry is None:
                skipped.append({"card_id": card_id, "entry": entry, "word": word, "reason": "missing_entry_or_word"})
                continue

            if rev_sense_opt and rev_sense_opt != sense_id:
                skipped.append({"card_id": card_id, "entry": entry, "word": word, "reason": "review_sense_mismatch"})
                continue
            if rev_def_opt and rev_def_opt != def_sha:
                skipped.append(
                    {"card_id": card_id, "entry": entry, "word": word, "reason": "review_definition_digest_mismatch"}
                )
                continue
            if not rev_link_ok or (rev_link_opt and rev_link_opt != pick_link_sha):
                skipped.append(
                    {"card_id": card_id, "entry": entry, "word": word, "reason": "review_meaning_form_link_mismatch"}
                )
                continue

            store_sense, store_pos, link_sha, compiled_entries, store_block = _read_store_sense(
                readers,
                word_row,
                entry,
                sense_id,
                resolved_binding=resolved_binding,
                a1_homonyms=a1_homonyms,
                homonym_decisions=homonym_decisions,
                get_aux=get_aux,
            )
            if store_sense is None or not store_sense.get("definition") or not link_sha:
                skipped.append({"card_id": card_id, "entry": entry, "word": word, "reason": "store_sense_missing"})
                continue
            if entry not in compiled_entries:
                skipped.append({"card_id": card_id, "entry": entry, "word": word, "reason": "entry_mismatch"})
                continue
            if link_sha != pick_link_sha:
                skipped.append(
                    {"card_id": card_id, "entry": entry, "word": word, "reason": "meaning_form_link_mismatch"}
                )
                continue
            if text_sha256(store_sense["definition"]) != def_sha:
                skipped.append(
                    {"card_id": card_id, "entry": entry, "word": word, "reason": "definition_digest_mismatch"}
                )
                continue

            cross_reference: dict[str, Any] | None = None
            parsed_ref = build_mod.parse_cross_reference_detail(store_sense["definition"], store_pos)
            if parsed_ref is not None and parsed_ref["target"] != normalize_key(word_row["word"]):
                resolved = build_mod._lookup_reference_sense(
                    readers,
                    parsed_ref["target"],
                    parsed_ref["preferred_pos"],
                    parsed_ref["sense_num"],
                    homonym=parsed_ref["homonym"],
                    head_readings=parsed_ref["head_readings"],
                )
                if resolved is None:
                    skipped.append(
                        {"card_id": card_id, "entry": entry, "word": word, "reason": "cross_reference_target_missing"}
                    )
                    continue
                cross_reference = {
                    "target": resolved["target"],
                    "source": resolved["source"],
                    "id": int(resolved["id"]),
                    "sense_number": int(resolved["sense_number"]),
                    "locator": str(resolved.get("definition_locator") or ""),
                    "definition_sha256": text_sha256(resolved["definition"]),
                }
                ref_mismatch_reason: str | None = None
                target_reviewed = False
                for side_name, declared_ref, satisfies_review in (
                    ("pick", pick.get("cross_reference"), True),
                    ("review", review.get("cross_reference"), False),
                ):
                    if declared_ref is None:
                        continue
                    if not isinstance(declared_ref, dict):
                        ref_mismatch_reason = f"{side_name}_cross_reference_mismatch"
                        break
                    decl_sha, sha_ok = _opt_str(declared_ref.get("definition_sha256"))
                    decl_loc, loc_ok = _opt_str(declared_ref.get("locator"))
                    decl_target, target_ok = _opt_str(declared_ref.get("target"))
                    if not (sha_ok and loc_ok and target_ok):
                        ref_mismatch_reason = f"{side_name}_cross_reference_mismatch"
                        break
                    if (
                        (decl_sha and decl_sha != cross_reference["definition_sha256"])
                        or (decl_loc and decl_loc != cross_reference["locator"])
                        or (decl_target and normalize_key(decl_target) != normalize_key(cross_reference["target"]))
                    ):
                        ref_mismatch_reason = f"{side_name}_cross_reference_mismatch"
                        break
                    if (
                        satisfies_review
                        and decl_sha == cross_reference["definition_sha256"]
                        and bool(decl_loc)
                        and decl_loc == cross_reference["locator"]
                    ):
                        target_reviewed = True
                if ref_mismatch_reason is not None:
                    skipped.append({"card_id": card_id, "entry": entry, "word": word, "reason": ref_mismatch_reason})
                    continue
                if not target_reviewed:
                    skipped.append(
                        {
                            "card_id": card_id,
                            "entry": entry,
                            "word": word,
                            "reason": "cross_reference_target_not_reviewed",
                        }
                    )
                    continue
            else:
                if pick.get("cross_reference") is not None:
                    skipped.append(
                        {"card_id": card_id, "entry": entry, "word": word, "reason": "pick_cross_reference_mismatch"}
                    )
                    continue
                if review.get("cross_reference") is not None:
                    skipped.append(
                        {"card_id": card_id, "entry": entry, "word": word, "reason": "review_cross_reference_mismatch"}
                    )
                    continue

            review_ex_by_at: dict[str, dict[str, Any]] = {}
            duplicate_rev_ex_at: set[str] = set()
            for rex in rev_examples:
                if not isinstance(rex, dict):
                    continue
                rat = rex.get("at")
                if not isinstance(rat, str) or not rat.strip():
                    continue
                rat_key = rat.strip()
                if rat_key in duplicate_rev_ex_at:
                    continue
                if rat_key in review_ex_by_at:
                    del review_ex_by_at[rat_key]
                    duplicate_rev_ex_at.add(rat_key)
                else:
                    review_ex_by_at[rat_key] = rex

            verified_examples: list[dict[str, Any]] = []
            stale_example_reasons: set[str] = set()
            seen_verified_at: set[str] = set()
            for ex in pick_examples:
                if not isinstance(ex, dict):
                    skipped.append({"card_id": card_id, "entry": entry, "word": word, "reason": "example_malformed"})
                    continue
                raw_at = ex.get("at")
                raw_text = ex.get("text")
                if not isinstance(raw_at, str) or not raw_at.strip() or not isinstance(raw_text, str) or not raw_text:
                    skipped.append({"card_id": card_id, "entry": entry, "word": word, "reason": "example_malformed"})
                    continue
                at = raw_at.strip()
                text = raw_text
                parsed = parse_at(at)
                if parsed is None:
                    skipped.append(
                        {"card_id": card_id, "entry": entry, "word": word, "at": at, "reason": "invalid_locator"}
                    )
                    continue
                if at in duplicate_rev_ex_at:
                    skipped.append(
                        {"card_id": card_id, "entry": entry, "word": word, "at": at, "reason": "duplicate_row"}
                    )
                    continue
                verdict_row = review_ex_by_at.get(at)
                if verdict_row is None or verdict_row.get("verdict") != "approve":
                    skipped.append(
                        {
                            "card_id": card_id,
                            "entry": entry,
                            "word": word,
                            "at": at,
                            "reason": "example_not_approved",
                        }
                    )
                    continue
                rev_ex_text = verdict_row.get("text")
                if rev_ex_text is not None and (not isinstance(rev_ex_text, str) or rev_ex_text != text):
                    skipped.append(
                        {
                            "card_id": card_id,
                            "entry": entry,
                            "word": word,
                            "at": at,
                            "reason": "review_example_text_mismatch",
                        }
                    )
                    continue
                pick_chunk_sha, pick_chunk_ok = _opt_str(ex.get("chunk_sha256"))
                if not pick_chunk_ok or not pick_chunk_sha or not SHA256_RE.fullmatch(pick_chunk_sha):
                    skipped.append(
                        {
                            "card_id": card_id,
                            "entry": entry,
                            "word": word,
                            "at": at,
                            "reason": "example_chunk_sha256_missing",
                        }
                    )
                    continue
                rev_ex_sha = verdict_row.get("chunk_sha256")
                if rev_ex_sha is not None and (not isinstance(rev_ex_sha, str) or rev_ex_sha != pick_chunk_sha):
                    skipped.append(
                        {
                            "card_id": card_id,
                            "entry": entry,
                            "word": word,
                            "at": at,
                            "reason": "review_example_chunk_sha256_mismatch",
                        }
                    )
                    continue
                above = above_level_flag(ex.get("above_level"))
                if (ex.get("above_level"), verdict_row.get("above_level")) != (above, above):
                    # Both readers name the same word above the level and the same meaning of it, or neither does.
                    skipped.append(
                        {
                            "card_id": card_id,
                            "entry": entry,
                            "word": word,
                            "at": at,
                            "reason": "example_above_level_not_approved",
                        }
                    )
                    continue
                table, row_id, span = parsed
                if (table == "tatoeba" or word_row.get("kind") == "name") and (
                    rev_ex_text != text
                    or rev_ex_sha != pick_chunk_sha
                    or rev_sense_opt != sense_id
                    or rev_def_opt != def_sha
                    or rev_link_opt != pick_link_sha
                    or ex.get("pair")
                    or verdict_row.get("pair")
                    or ex.get("doubt")
                    or verdict_row.get("doubt")
                ):
                    skipped.append(
                        {
                            "card_id": card_id,
                            "entry": entry,
                            "word": word,
                            "at": at,
                            "reason": "example_review_incomplete",
                        }
                    )
                    continue
                try:
                    passage_data = _read_passage(readers, table, row_id)
                except Exception as exc:
                    skipped.append(
                        {"card_id": card_id, "entry": entry, "word": word, "at": at, "reason": _exc_reason(exc)}
                    )
                    continue
                if not isinstance(passage_data, dict) or not isinstance(passage_data.get("text"), str):
                    skipped.append(
                        {"card_id": card_id, "entry": entry, "word": word, "at": at, "reason": "passage_missing"}
                    )
                    if table in SUPPORTED_TABLES:
                        stale_example_reasons.add("decision_passage_missing")
                    continue
                chunk_text = passage_data["text"]
                if text_sha256(chunk_text) != pick_chunk_sha:
                    skipped.append(
                        {
                            "card_id": card_id,
                            "entry": entry,
                            "word": word,
                            "at": at,
                            "reason": "example_chunk_sha256_mismatch",
                        }
                    )
                    if table in SUPPORTED_TABLES:
                        stale_example_reasons.add("decision_passage_changed")
                    continue
                start, end = span
                if table == "tatoeba" and span != [0, len(chunk_text)]:
                    skipped.append(
                        {
                            "card_id": card_id,
                            "entry": entry,
                            "word": word,
                            "at": at,
                            "reason": "tatoeba_whole_sentence_required",
                        }
                    )
                    continue
                if end > len(chunk_text):
                    skipped.append(
                        {"card_id": card_id, "entry": entry, "word": word, "at": at, "reason": "span_out_of_bounds"}
                    )
                    continue
                if chunk_text[start:end] != text:
                    skipped.append(
                        {"card_id": card_id, "entry": entry, "word": word, "at": at, "reason": "text_not_verbatim"}
                    )
                    continue
                if at in seen_verified_at:
                    skipped.append(
                        {"card_id": card_id, "entry": entry, "word": word, "at": at, "reason": "duplicate_row"}
                    )
                    continue
                seen_verified_at.add(at)
                passage = {
                    "table": table,
                    "id": row_id,
                    "span": span,
                    "chunk_sha256": pick_chunk_sha,
                }
                flag = {} if above is None else {"above_level": above}
                val_sha = decision_example_digest(
                    card_id, entry, sense_id, def_sha, text, passage, pick_link_sha, **flag
                )
                verified_examples.append({"text": text, "passage": passage, **flag, "value_sha256": val_sha})

            resolved_ref_def = resolved["definition"] if cross_reference is not None and resolved is not None else None
            if _perfective_sense_rejected(
                readers,
                word_row["word"],
                (store_block or {}).get("grammar"),
                (store_block or {}).get("header"),
                (store_block or {}).get("dictionary"),
                compiled_entries,
                {
                    **store_sense,
                    "cross_reference": {"status": "resolved", "definition": resolved_ref_def, **cross_reference},
                }
                if cross_reference is not None
                else store_sense,
            ):
                skipped.append(
                    {"card_id": card_id, "entry": entry, "word": word, "reason": "decision_sense_aspect_mismatch"}
                )
                continue

            if store_sense.get("candidate_only"):
                # An imported «Док. до X» candidate sense requires at least one verified example containing
                # a form of the perfective verb itself from an allowed source (dictionary, textbook, or library).
                from . import examples

                own_perf_forms: set[str] = set()
                if hasattr(readers, "entry_forms"):
                    for eid in compiled_entries or [entry]:
                        for frow in readers.entry_forms(eid):
                            f_txt = (
                                str(frow.get("form") or "")
                                .replace("\u0301", "")
                                .lower()
                                .replace("’", "'")
                                .replace("ʼ", "'")
                                .strip()
                            )
                            if f_txt:
                                own_perf_forms.add(f_txt)
                has_perf_ex = bool(verified_examples) and (
                    not own_perf_forms
                    or any(
                        bool(
                            set(examples._words(examples.display_text(raw_ex) if "\n" in raw_ex else raw_ex))
                            & own_perf_forms
                        )
                        for ex in verified_examples
                        for raw_ex in (str(ex.get("text") or ""),)
                    )
                )
                if not has_perf_ex:
                    skipped.append(
                        {
                            "card_id": card_id,
                            "entry": entry,
                            "word": word,
                            "reason": "decision_partner_sense_requires_perfective_example",
                        }
                    )
                    continue

            live_gov_sha = _core_government_digest((store_block or {}).get("header"), store_sense)
            if pick_gov_opt is not None and (not SHA256_RE.fullmatch(pick_gov_opt) or pick_gov_opt != live_gov_sha):
                skipped.append(
                    {"card_id": card_id, "entry": entry, "word": word, "reason": "government_digest_mismatch"}
                )
                continue
            if rev_gov_opt is not None and (
                not SHA256_RE.fullmatch(rev_gov_opt)
                or rev_gov_opt != live_gov_sha
                or (pick_gov_opt is not None and rev_gov_opt != pick_gov_opt)
            ):
                skipped.append(
                    {"card_id": card_id, "entry": entry, "word": word, "reason": "review_government_digest_mismatch"}
                )
                continue
            gov_repaired = _core_government_was_inflection_repaired((store_block or {}).get("header"), store_sense)
            if gov_repaired and not (pick_gov_opt == live_gov_sha and rev_gov_opt == live_gov_sha):
                skipped.append(
                    {"card_id": card_id, "entry": entry, "word": word, "reason": "decision_government_reopened"}
                )
                continue

            card_entry: dict[str, Any] = {
                "word": word_row["word"],
                "entry": entry,
                "sense_id": sense_id,
                "definition_sha256": def_sha,
                "meaning_form_link_sha256": pick_link_sha,
                "picked_by": picked_by,
                "approved_by": approved_by,
                "examples": verified_examples,
            }
            if pick_gov_opt == live_gov_sha and rev_gov_opt == live_gov_sha:
                card_entry["government_sha256"] = live_gov_sha
            if word_row.get("pos"):
                card_entry["pos"] = word_row["pos"]
            if cross_reference is not None:
                card_entry["cross_reference"] = cross_reference
            if stale_example_reasons:
                card_entry["waiting_reasons"] = sorted(stale_example_reasons)
            cards[card_id] = card_entry
        except Exception as exc:
            skipped.append({"card_id": card_id, "entry": entry, "word": word, "reason": _exc_reason(exc)})
            continue

    doc: dict[str, Any] = {
        "schema": SCHEMA,
        "picks_sha256": actual_picks_sha,
        "review_sha256": hashlib.sha256(review_bytes).hexdigest(),
        "cards": dict(sorted(cards.items())),
        "bindings": dict(sorted(bindings.items())),
    }
    atomic_write(out_path, (json.dumps(doc, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    return doc, skipped


def load_decisions(decisions_dir: Path) -> tuple[dict[str, dict[str, Any]], list[str]]:
    """Read every `*.json` file in `decisions_dir`. Returns `(by_card_id, filenames)`."""
    if not decisions_dir.is_dir():
        return {}, []
    loaded: dict[str, dict[str, Any]] = {}
    files: list[str] = []
    for path in sorted(decisions_dir.glob("*.json")):
        raw = path.read_bytes()
        file_sha = hashlib.sha256(raw).hexdigest()
        doc = load_json_safe(raw)
        if not isinstance(doc, dict):
            raise Refusal(f"decision_file_malformed:{path.name}")
        cards = doc.get("cards")
        bindings = doc.get("bindings")
        if doc.get("schema") != SCHEMA or (cards is not None and not isinstance(cards, dict)):
            raise Refusal(f"decision_file_malformed:{path.name}")
        if cards is None and not isinstance(bindings, dict):
            raise Refusal(f"decision_file_malformed:{path.name}")
        files.append(path.name)
        for card_id, card_dec in (cards or {}).items():
            if not isinstance(card_dec, dict):
                raise Refusal(f"decision_file_malformed:{path.name}")
            if card_id in loaded:
                loaded[card_id] = {**loaded[card_id], "_conflict": True}
                continue
            loaded[card_id] = {**card_dec, "_file_sha256": file_sha, "_source_file": path.name}
    return loaded, files


def load_bindings(decisions_dir: Path, *, exclude: Path | None = None) -> dict[str, dict[str, Any]]:
    """Read optional top-level `bindings` maps from `decisions_dir/*.json`."""
    if not decisions_dir.is_dir():
        return {}
    excluded = exclude.resolve() if exclude is not None else None
    loaded: dict[str, dict[str, Any]] = {}
    for path in sorted(decisions_dir.glob("*.json")):
        if excluded is not None and path.resolve() == excluded:
            continue
        raw = path.read_bytes()
        file_sha = hashlib.sha256(raw).hexdigest()
        doc = load_json_safe(raw)
        if not isinstance(doc, dict) or doc.get("schema") != SCHEMA:
            raise Refusal(f"decision_file_malformed:{path.name}")
        bindings = doc.get("bindings")
        if bindings is None:
            continue
        if not isinstance(bindings, dict):
            raise Refusal(f"decision_file_malformed:{path.name}")
        for card_id, item in bindings.items():
            if not isinstance(item, dict):
                raise Refusal(f"decision_file_malformed:{path.name}")
            if card_id in loaded:
                loaded[card_id] = {**loaded[card_id], "_conflict": True}
                continue
            loaded[card_id] = {**item, "_file_sha256": file_sha, "_source_file": path.name}
    return loaded


def validate_binding(binding: dict[str, Any]) -> tuple[bool, str | None]:
    """Require no duplicate file conflict and two distinct model families in `binding['decided_by']`."""
    if binding.get("_conflict"):
        return False, "binding_duplicate_card"
    if not two_family_decided(binding.get("decided_by")):
        return False, "binding_review_not_independent"
    return True, None


def apply_decision(
    record: dict[str, Any],
    decision: dict[str, Any] | None,
    readers: Any,
    own_forms: set[str],
    *,
    admit_fn: Any = None,
    decision_card_id: str | None = None,
) -> dict[str, Any]:
    """Verify a card's decision against the compiled record and store, and run `examples.admit`.

    Mutates `record` in place (filling `views.a1.sense_id` and admitted examples when valid).
    A decision whose digest no longer matches the store is ignored and reported in `reasons`.
    """
    if decision is None:
        return {"sense_approved": False, "admitted_examples": 0, "reasons": []}
    if record.get("card_kind") == "name" and (
        decision.get("word") != record["headword"] or (decision_card_id and decision_card_id != record["card_id"])
    ):
        return {"sense_approved": False, "admitted_examples": 0, "reasons": ["decision_entry_mismatch"]}
    if decision.get("_conflict"):
        return {"sense_approved": False, "admitted_examples": 0, "reasons": ["decision_duplicate_card"]}

    picked_by = _normalize_actor(decision.get("picked_by"))
    approved_by = _normalize_actor(decision.get("approved_by"))
    if not _is_independent(picked_by, approved_by):
        return {"sense_approved": False, "admitted_examples": 0, "reasons": ["decision_review_not_independent"]}

    entry = parse_id(decision.get("entry"))
    vesum_ids = record.get("identity", {}).get("vesum_entry_ids") or []
    if entry is None or entry not in vesum_ids:
        return {"sense_approved": False, "admitted_examples": 0, "reasons": ["decision_entry_mismatch"]}

    live_link = meaning_form_link(record["identity"])
    dec_link = decision.get("meaning_form_link_sha256")
    if not isinstance(dec_link, str) or dec_link != live_link:
        return {"sense_approved": False, "admitted_examples": 0, "reasons": ["decision_meaning_form_link_changed"]}

    # The printed number may have moved since the decision: its definition hash finds the meaning, never the number.
    decided_id = str(decision.get("sense_id") or "")
    def_sha = str(decision.get("definition_sha256") or "")
    defined = [s for s in record.get("senses") or [] if s.get("definition")]
    same_text = [s for s in defined if text_sha256(s["definition"]) == def_sha]
    if not decided_id or not (same_text or any(s.get("sense_id") == decided_id for s in defined)):
        return {"sense_approved": False, "admitted_examples": 0, "reasons": ["decision_sense_missing"]}
    if len(same_text) != 1:
        reason = "decision_sense_ambiguous" if same_text else "decision_definition_digest_mismatch"
        return {"sense_approved": False, "admitted_examples": 0, "reasons": [reason]}
    sense = same_text[0]
    sense_id = str(sense["sense_id"])

    if _perfective_sense_rejected(
        readers,
        str(record.get("headword") or ""),
        record.get("grammar"),
        record.get("dictionary_header"),
        (record.get("identity") or {}).get("dictionary"),
        vesum_ids,
        sense,
    ):
        return {"sense_approved": False, "admitted_examples": 0, "reasons": ["decision_sense_aspect_mismatch"]}

    live_gov_sha = _core_government_digest(record.get("dictionary_header"), sense)
    dec_gov_sha = decision.get("government_sha256")
    if dec_gov_sha is not None:
        if not isinstance(dec_gov_sha, str) or dec_gov_sha != live_gov_sha:
            return {"sense_approved": False, "admitted_examples": 0, "reasons": ["decision_government_changed"]}
    elif _core_government_was_inflection_repaired(record.get("dictionary_header"), sense):
        return {"sense_approved": False, "admitted_examples": 0, "reasons": ["decision_government_reopened"]}

    live_ref = sense.get("cross_reference")
    dec_ref = decision.get("cross_reference")
    if live_ref is not None:
        if live_ref.get("status") != "resolved" or not live_ref.get("definition"):
            return {"sense_approved": False, "admitted_examples": 0, "reasons": ["sense_reference_missing"]}
        if not isinstance(dec_ref, dict):
            return {"sense_approved": False, "admitted_examples": 0, "reasons": ["decision_cross_reference_unbound"]}
        live_sha = text_sha256(live_ref["definition"])
        live_loc = str(live_ref.get("definition_locator") or "")
        dec_loc = str(dec_ref.get("locator") or "")
        if (
            dec_ref.get("source") != live_ref.get("source")
            or dec_ref.get("id") != live_ref.get("id")
            or dec_ref.get("sense_number") != live_ref.get("sense_number")
            or dec_ref.get("definition_sha256") != live_sha
            or ((live_loc or dec_loc) and dec_loc != live_loc)
        ):
            return {"sense_approved": False, "admitted_examples": 0, "reasons": ["decision_cross_reference_changed"]}
    elif dec_ref is not None:
        return {"sense_approved": False, "admitted_examples": 0, "reasons": ["decision_cross_reference_changed"]}

    # Approved cross-family sense matches the live store definition and meaning-form link.
    # For candidate-only senses imported from «Док. до X», acceptance is deferred until at least one
    # approved example containing a form of the perfective verb itself is admitted below.
    prev_views_a1 = dict((record.get("views") or {}).get("a1") or {})
    prev_pub = {
        "status": (record.get("publication") or {}).get("status"),
        "holds": list((record.get("publication") or {}).get("holds") or []),
    }
    pub = record.get("publication") or {}
    holds_list = pub.get("holds")
    if isinstance(holds_list, list) and "held:perfective_sense_missing" in holds_list:
        pub["holds"] = [h for h in holds_list if h != "held:perfective_sense_missing"]
        if not pub.get("blockers") and not pub["holds"]:
            pub["status"] = "ready"
    record.setdefault("views", {}).setdefault("a1", {})["sense_id"] = sense_id
    record["views"]["a1"]["decision"] = {
        "picked_by": picked_by,
        "approved_by": approved_by,
        "source_file": decision.get("_source_file"),
    }

    reasons: list[str] = []
    raw_waiting_reasons = decision.get("waiting_reasons")
    if isinstance(raw_waiting_reasons, list):
        for wcode in raw_waiting_reasons:
            if isinstance(wcode, str) and wcode.strip():
                reasons.append(wcode.strip())
    admitted_readable: list[dict[str, Any]] = []
    admitted_literature: list[dict[str, Any]] = []
    pending_list: list[dict[str, Any]] = []
    deferred_literature: list[dict[str, Any]] = []
    above_level: list[dict[str, Any]] = []
    fallback: list[dict[str, Any]] = []
    card_id = record["card_id"]
    digest_card_id = decision_card_id or card_id
    card_ready = record["publication"]["status"] == "ready"
    file_sha = decision.get("_file_sha256") or ""

    def _call_admit(payload: dict[str, Any]) -> dict[str, Any]:
        fn = admit_fn
        if fn is None:
            from . import examples

            fn = examples.admit
        kwargs = {}
        if any(not e.get("above_level") for e in admitted_readable):
            kwargs["has_readable_first"] = True
        if payload["passage"]["table"] == "tatoeba" and admitted_readable:
            kwargs["has_approved_book"] = True
        result: dict[str, Any] = fn(readers, payload, card_id, record["senses"], own_forms, live_link, **kwargs)
        return result

    def _record_verdict(verdict: dict[str, Any]) -> None:
        if verdict["state"] == "admitted":
            if verdict.get("label") == "literature":
                if admitted_literature:
                    reasons.append("example_literature_example_limit")
                    pending_list.append(
                        {
                            **verdict,
                            "state": "pending_admission",
                            "reason": "literature_example_limit",
                            "review": {"state": "pending_admission", "reason": "literature_example_limit"},
                        }
                    )
                else:
                    admitted_literature.append(verdict)
            else:
                admitted_readable.append(verdict)
        else:
            code = (verdict.get("reason") or "admission_failed").split(":")[0]
            reasons.append(code if code.startswith("example_") else f"example_{code}")
            pending_list.append({**verdict, "review": {"state": "pending_admission", "reason": verdict["reason"]}})

    for ex in decision.get("examples") or []:
        if not isinstance(ex, dict):
            reasons.append("decision_passage_malformed")
            continue
        text = ex.get("text")
        passage = ex.get("passage")
        if (
            not isinstance(text, str)
            or not text
            or not isinstance(passage, dict)
            or not isinstance(passage.get("table"), str)
            or not isinstance(passage.get("chunk_sha256"), str)
            or "id" not in passage
            or "span" not in passage
        ):
            reasons.append("decision_passage_malformed")
            continue
        pid = parse_id(passage.get("id"))
        span = passage.get("span")
        if (
            pid is None
            or not isinstance(span, list)
            or len(span) != 2
            or parse_id(span[0]) is None
            or parse_id(span[1]) is None
        ):
            reasons.append("decision_passage_malformed")
            continue
        if passage["table"] == "tatoeba" and (
            ex.get("pair")
            or digest_card_id != card_id
            or type(passage["id"]) is not int
            or any(type(n) is not int for n in span)
        ):
            reasons.append("decision_passage_malformed")
            continue
        above = ex.get("above_level")
        expected_val = decision_example_digest(digest_card_id, entry, decided_id, def_sha, text, passage, dec_link, above)
        if ex.get("value_sha256") != expected_val:
            reasons.append("decision_example_digest_mismatch")
            continue

        row = _read_passage(readers, passage["table"], pid)
        if row is None:
            reasons.append("decision_passage_missing")
            continue
        if text_sha256(row["text"]) != passage["chunk_sha256"]:
            reasons.append("decision_passage_changed")
            continue

        if not card_ready:
            reasons.append("example_card_not_ready")
            continue

        passage_for_admit = canonical_passage(passage)
        if passage["table"] in ("textbooks", "literary_texts"):
            passage_for_admit["chunk_id"] = row.get("chunk_id") or ""
            passage_for_admit["source_file"] = row.get("source_file") or ""
        admission_payload = {
            "text": text,
            "passage": passage_for_admit,
            "sense_id": sense_id,
            "above_level": above,
            "contributor": {"model": picked_by["model"], "family": picked_by["family"]},
            "review": {
                "id": approved_by["task"],
                "reviewer_model": approved_by["model"],
                "verdict": "APPROVE",
                "value_sha256": review_value(card_id, text, passage_for_admit, sense, dec_link, above),
                "pinned_head": file_sha,
                "recorded_at": "",
            },
        }
        if passage["table"] == "tatoeba":
            fallback.append(admission_payload)
            continue
        if above is not None:
            above_level.append(admission_payload)
            continue
        verdict = _call_admit(admission_payload)
        if verdict["state"] != "admitted" and verdict.get("reason") == "literature_example_requires_readable_first":
            deferred_literature.append(admission_payload)
        else:
            _record_verdict(verdict)

    # Order on a card, whatever the input order: a readable sentence from a book, one with a word above
    # the level, Tatoeba. An earlier exact admission counts as a book.
    if above_level or fallback:
        earlier = [
            e
            for e in record.get("examples") or []
            if e.get("state") == "admitted"
            and e.get("sense_id") == sense_id
            and (e.get("passage") or {}).get("table") != "tatoeba"
            and e.get("label") != "literature"
        ]
        for previous in earlier:
            if previous not in admitted_readable:
                admitted_readable.append(previous)
    for payload in [*above_level, *fallback, *deferred_literature]:
        _record_verdict(_call_admit(payload))

    # Readable first example stands first; at most one harder literature quotation takes second place.
    admitted_list = (
        admitted_readable[:1] + admitted_literature[:1] + admitted_readable[1:]
        if admitted_readable
        else list(admitted_literature[:1])
    )

    if sense.get("candidate_only") and not admitted_list:
        # Imported «Док. до X» candidate senses are accepted only together with an admitted example
        # sentence in which the perfective verb itself stands in this meaning.
        if prev_views_a1:
            record["views"]["a1"] = prev_views_a1
        else:
            record.setdefault("views", {})["a1"] = {"sense_id": None}
        if isinstance(pub, dict):
            pub["status"] = prev_pub["status"]
            pub["holds"] = prev_pub["holds"]
        all_reasons = sorted(set(["decision_partner_sense_requires_perfective_example", *reasons]))
        return {"sense_approved": False, "admitted_examples": 0, "reasons": all_reasons}

    if admitted_list:
        record["examples"] = admitted_list + pending_list
        notices = [
            n
            for n in record["publication"].get("notices") or []
            if n not in ("example_unavailable", "example_candidate_pending_admission")
        ]
        if pending_list and "example_candidate_pending_admission" not in notices:
            notices.append("example_candidate_pending_admission")
        record["publication"]["notices"] = sorted(set(notices))
    elif pending_list:
        record["examples"] = pending_list + [e for e in record.get("examples") or [] if e.get("state") != "admitted"]
        notices = list(record["publication"].get("notices") or [])
        notices.extend(reasons)
        if "example_candidate_pending_admission" not in notices:
            notices.append("example_candidate_pending_admission")
        record["publication"]["notices"] = sorted(set(notices))

    return {
        "sense_approved": True,
        "admitted_examples": len(admitted_list),
        "reasons": sorted(set(reasons)),
    }
