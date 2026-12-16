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
import re
from pathlib import Path
from typing import Any

from .examples import MODEL_FAMILIES, UKRAINIAN_REVIEWERS
from .sources import Refusal, digest, text_sha256
from .words import ALPHABET, PILOT, ROOT, normalize_key

SCHEMA = "a1-v9-decisions.v1"
DECISIONS_DIR = "registry/atlas/a1-v9/decisions"
AT_RE = re.compile(r"^([a-zA-Z0-9_]+):(\d+)\s+\[(\d+):(\d+)\]$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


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


def parse_at(locator: str) -> tuple[str, int, list[int]] | None:
    """Parse `'textbooks:123 [10:40]'` into `('textbooks', 123, [10, 40])`, or None."""
    match = AT_RE.fullmatch((locator or "").strip())
    if not match:
        return None
    table, row_id, start, end = match.group(1), int(match.group(2)), int(match.group(3)), int(match.group(4))
    if start < 0 or end <= start:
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
) -> str:
    """Digest binding one approved decision example to its card, sense, text, and passage."""
    return digest(
        {
            "card_id": card_id,
            "entry": int(entry),
            "sense_id": sense_id,
            "definition_sha256": definition_sha256,
            "text": text,
            "passage": canonical_passage(passage),
        }
    )


def _read_passage(readers: Any, table: str, row_id: int) -> dict[str, Any] | None:
    if hasattr(readers, "sources"):
        from . import examples

        row = examples.passage_row(readers, row_id, table)
        if row is not None:
            return row
    if hasattr(readers, "read_passage"):
        found: dict[str, Any] | None = readers.read_passage(table, row_id)
        return found
    return None


def _extract_rows(doc: Any, keys: tuple[str, ...]) -> list[dict[str, Any]]:
    if isinstance(doc, list):
        return [row for row in doc if isinstance(row, dict)]
    if isinstance(doc, dict):
        for key in keys:
            val = doc.get(key)
            if isinstance(val, list):
                return [row for row in val if isinstance(row, dict)]
    raise Refusal("decisions_input_malformed")


def _normalize_actor(actor: dict[str, Any] | None) -> dict[str, str]:
    if not isinstance(actor, dict):
        return {"model": "", "family": "", "task": ""}
    model = str(actor.get("model") or "").strip()
    family = MODEL_FAMILIES.get(model, "")
    task = str(actor.get("task") or actor.get("id") or "").strip()
    return {"model": model, "family": family, "task": task}


def _actor_from_doc(doc: Any, field: str) -> dict[str, str]:
    base: dict[str, Any] = {}
    if isinstance(doc, dict):
        raw = doc.get(field) or doc.get("by") or doc.get("actor")
        if isinstance(raw, dict):
            base.update({k: raw[k] for k in ("model", "task", "id") if k in raw})
        elif isinstance(raw, str) and raw.strip():
            base["model"] = raw.strip()
        for key in ("model", "task"):
            if not base.get(key) and doc.get(key):
                base[key] = doc[key]
    return _normalize_actor(base)


def _resolve_row_actor(
    row_raw: Any,
    doc_declared: dict[str, str],
    cli_model: str,
    cli_task: str,
    mismatch_reason: str,
) -> tuple[dict[str, str] | None, str | None]:
    """Check declared doc/row identity against CLI attestation; disagreeing rows are skipped."""
    if doc_declared["model"] and doc_declared["model"] != cli_model:
        return None, mismatch_reason
    row_task = ""
    if row_raw is not None:
        if not isinstance(row_raw, dict):
            return None, mismatch_reason
        row_actor = _normalize_actor(row_raw)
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


def _load_reviewed_targets(path: Path | None) -> dict[str, dict[str, Any]]:
    if path is None:
        return {}
    try:
        raw = json.loads(path.read_bytes())
    except (OSError, json.JSONDecodeError) as exc:
        raise Refusal(f"reviewed_targets_malformed:{exc}") from exc
    if not isinstance(raw, dict):
        raise Refusal("reviewed_targets_malformed")
    out: dict[str, dict[str, Any]] = {}
    for key, val in raw.items():
        if not isinstance(val, dict):
            raise Refusal(f"reviewed_targets_malformed:{key}")
        out[str(key).strip()] = val
    return out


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


def _load_pilot_homonyms(root: Path | None) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    base = root or ROOT
    pilot_path = base / PILOT
    if not pilot_path.exists():
        return {}, {}
    pilot = json.loads(pilot_path.read_text())
    homonym_decisions = pilot.get("homonym_decisions") or {}
    a1_homonyms: dict[str, dict[str, Any]] = {}
    for word_id, group in (pilot.get("homonym_cards") or {}).items():
        for card in group.get("cards") or []:
            if card.get("a1_view"):
                a1_homonyms[word_id] = {**card, "decided_by": group.get("decided_by", "")}
                break
    return homonym_decisions, a1_homonyms


def _read_store_sense(
    readers: Any,
    word_row: dict[str, Any],
    entry: int,
    sense_id: str,
    *,
    homonym: dict[str, Any] | None = None,
    homonym_decisions: dict[str, dict[str, Any]] | None = None,
) -> tuple[dict[str, Any] | None, str | None]:
    """Re-read one sense directly from the dictionary store for `(word_row, entry, sense_id)`."""
    if not all(hasattr(readers, attr) for attr in ("sum20_official", "sum20_mirror", "vts")):
        return None, None
    from . import compiler
    from .paradigm import StressContext, verb_aspect

    lemma = str(word_row["word"])
    forms = readers.entry_forms(entry) if hasattr(readers, "entry_forms") else []
    cite: dict[str, Any] | None = None
    if forms:
        try:
            cite = compiler.citation(forms, lemma)
        except Refusal:
            cite = None
    teaching = compiler.teaching_pos(cite["tags"]) if cite is not None else str(word_row.get("pos") or "noun")
    head_readings: list[str] = []
    binding: dict[str, Any] | None = None
    if cite is not None and hasattr(readers, "ulif_entries") and hasattr(readers, "stress"):
        aspect = verb_aspect(cite["tags"]) if teaching == "verb" else None
        word_id = word_row.get("word_id")
        decision = (homonym_decisions or {}).get(word_id) if word_id else None
        try:
            if homonym is not None:
                binding = compiler.decided_ulif_binding(
                    readers, lemma, teaching, homonym["ulif"], homonym["decided_by"]
                )
            else:
                binding = compiler.ulif_binding(readers, lemma, teaching, aspect, decision, cite["tags"])
            stress = StressContext(readers, lemma, binding)
            headword_stress = stress.helper(lemma, cite["tags"])
            head_readings = [r["reading"].lower() for r in headword_stress["readings"]]
        except Refusal:
            binding = None
            head_readings = []

    if homonym is not None and binding is not None:
        try:
            block, _ = compiler.decided_dictionary_block(
                readers, lemma, {**homonym["dictionary"], "vesum_entry_id": entry}, binding
            )
        except Refusal:
            return None, teaching
    else:
        block = compiler.dictionary_block(readers, lemma, teaching, head_readings)
    if block.get("state") != "bound":
        return None, teaching
    sense = next((s for s in block.get("senses") or [] if s.get("sense_id") == sense_id), None)
    return sense, teaching


def _word_index(
    words_doc: dict[str, Any],
) -> tuple[
    dict[tuple[int, str], dict[str, Any]],
    dict[int, list[dict[str, Any]]],
    dict[str, list[dict[str, Any]]],
    set[str],
]:
    by_entry_word: dict[tuple[int, str], dict[str, Any]] = {}
    by_entry: dict[int, list[dict[str, Any]]] = {}
    by_word: dict[str, list[dict[str, Any]]] = {}
    used_card_ids: set[str] = set()
    for row in words_doc.get("rows") or []:
        cid = row.get("card_id")
        if cid:
            used_card_ids.add(str(cid))
        norm = normalize_key(row["word"])
        by_word.setdefault(norm, []).append(row)
        entry = row.get("entry")
        if entry is None:
            continue
        eid = int(entry)
        by_entry_word[(eid, norm)] = row
        by_entry.setdefault(eid, []).append(row)
    return by_entry_word, by_entry, by_word, used_card_ids


def _deterministic_card_id(entry: int, word: str, reserved: set[str]) -> str:
    """Mint a deterministic opaque `wc_` card ID for a multi-entry pick not pinned in `words.json`."""
    norm = normalize_key(word)
    salt = 0
    while True:
        seed = f"a1-v9:entry:{entry}:{norm}" if salt == 0 else f"a1-v9:entry:{entry}:{norm}:{salt}"
        raw = hashlib.sha256(seed.encode()).digest()
        candidate = "wc_" + "".join(ALPHABET[b % len(ALPHABET)] for b in raw[:12])
        if candidate not in reserved:
            reserved.add(candidate)
            return candidate
        salt += 1


def _resolve_word_row(
    entry: int,
    word: str,
    by_entry_word: dict[tuple[int, str], dict[str, Any]],
    by_entry: dict[int, list[dict[str, Any]]],
    by_word: dict[str, list[dict[str, Any]]],
    reserved: set[str],
    readers: Any = None,
) -> dict[str, Any] | None:
    norm = normalize_key(word)
    direct = by_entry_word.get((entry, norm))
    if direct is not None:
        return direct
    matches = by_entry.get(entry, [])
    if len(matches) == 1:
        return matches[0]
    # A pick naming an explicit VESUM entry for a word marked `several_dictionary_entries`
    # (e.g. `коли` 170386 adv and 170387 conj) gets its own deterministic card for that entry.
    word_rows = by_word.get(norm, [])
    ambig = next((r for r in word_rows if r.get("entry") is None), None)
    if ambig is None:
        return None
    pos: str | None = None
    if readers is not None and hasattr(readers, "entry_forms"):
        forms = readers.entry_forms(entry)
        if forms:
            pos = str(forms[0].get("pos") or "") or None
    return {
        "card_id": _deterministic_card_id(entry, ambig["word"], reserved),
        "word": ambig["word"],
        "entry": entry,
        "pos": pos,
        "lesson": ambig.get("lesson"),
    }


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
    reviewed_targets_path: Path | None = None,
    root: Path | None = None,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Turn a picks file and a review file into a verified `a1-v9-decisions.v1` file.

    Requires CLI attestation (`picked_by_override['model']`, `approved_by_override['model']`,
    and `picks_sha256`) before reading any answer file. Returns `(decision_doc, skipped_reports)`.
    Any row or example failing a check is recorded in `skipped_reports` and omitted; it never
    stops processing the rest.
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
    reviewed_targets = _load_reviewed_targets(reviewed_targets_path)

    picks_doc = json.loads(picks_bytes)
    review_doc = json.loads(review_bytes)

    picks_rows = _extract_rows(picks_doc, ("rows", "picks", "items"))
    review_rows = _extract_rows(review_doc, ("rows", "reviews", "items"))
    doc_picked_declared = _actor_from_doc(picks_doc, "picked_by")
    doc_approved_declared = _actor_from_doc(review_doc, "approved_by")
    homonym_decisions, a1_homonyms = _load_pilot_homonyms(root)

    reviews_by_entry: dict[int, dict[str, Any]] = {}
    for rrow in review_rows:
        if rrow.get("entry") is not None:
            reviews_by_entry[int(rrow["entry"])] = rrow

    by_entry_word, by_entry, by_word, reserved_ids = _word_index(words_doc)
    cards: dict[str, dict[str, Any]] = {}
    skipped: list[dict[str, Any]] = []

    for pick in picks_rows:
        entry_raw = pick.get("entry")
        word = str(pick.get("word") or "").strip()
        if entry_raw is None or not word:
            skipped.append({"entry": entry_raw, "word": word, "reason": "missing_entry_or_word"})
            continue
        entry = int(entry_raw)
        if pick.get("doubt"):
            skipped.append({"entry": entry, "word": word, "reason": "pick_doubt"})
            continue
        review = reviews_by_entry.get(entry)
        if review is None:
            skipped.append({"entry": entry, "word": word, "reason": "review_missing"})
            continue
        if review.get("sense") != "approve":
            skipped.append(
                {
                    "entry": entry,
                    "word": word,
                    "reason": f"sense_not_approved:{review.get('sense') or 'missing'}",
                }
            )
            continue

        picked_by, p_err = _resolve_row_actor(
            pick.get("picked_by"), doc_picked_declared, cli_picked_model, cli_picked_task, "picker_model_mismatch"
        )
        if p_err or picked_by is None:
            skipped.append({"entry": entry, "word": word, "reason": p_err or "picker_model_mismatch"})
            continue
        approved_by, a_err = _resolve_row_actor(
            review.get("approved_by"),
            doc_approved_declared,
            cli_approved_model,
            cli_approved_task,
            "reviewer_model_mismatch",
        )
        if a_err or approved_by is None:
            skipped.append({"entry": entry, "word": word, "reason": a_err or "reviewer_model_mismatch"})
            continue
        if not _is_independent(picked_by, approved_by):
            skipped.append({"entry": entry, "word": word, "reason": "review_not_independent"})
            continue

        sense_id = str(pick.get("sense_id") or "").strip()
        def_sha = str(pick.get("definition_sha256") or "").strip()
        if not sense_id or not SHA256_RE.fullmatch(def_sha):
            skipped.append({"entry": entry, "word": word, "reason": "missing_sense_or_digest"})
            continue

        review_sense_id = str(review.get("sense_id") or "").strip()
        if review_sense_id and review_sense_id != sense_id:
            skipped.append({"entry": entry, "word": word, "reason": "review_sense_mismatch"})
            continue
        review_def_sha = str(review.get("definition_sha256") or "").strip()
        if review_def_sha and review_def_sha != def_sha:
            skipped.append({"entry": entry, "word": word, "reason": "review_definition_digest_mismatch"})
            continue

        word_row = _resolve_word_row(entry, word, by_entry_word, by_entry, by_word, reserved_ids, readers)
        if word_row is None:
            skipped.append({"entry": entry, "word": word, "reason": "unknown_word_entry"})
            continue
        card_id = word_row["card_id"]

        word_id = word_row.get("word_id")
        homonym = a1_homonyms.get(word_id) if word_id else None
        h_decisions = homonym_decisions if (homonym is None and word_id in homonym_decisions) else None
        store_sense, store_pos = _read_store_sense(
            readers, word_row, entry, sense_id, homonym=homonym, homonym_decisions=h_decisions
        )
        if store_sense is None or not store_sense.get("definition"):
            skipped.append({"entry": entry, "word": word, "reason": "store_sense_missing"})
            continue
        if text_sha256(store_sense["definition"]) != def_sha:
            skipped.append({"entry": entry, "word": word, "reason": "definition_digest_mismatch"})
            continue

        cross_reference: dict[str, Any] | None = None
        parsed_ref = build_mod.parse_cross_reference(store_sense["definition"], store_pos)
        if parsed_ref is not None and parsed_ref[0] != normalize_key(word_row["word"]):
            target, preferred_pos, sense_num = parsed_ref
            resolved = build_mod._lookup_reference_sense(readers, target, preferred_pos, sense_num)
            if resolved is None:
                skipped.append({"entry": entry, "word": word, "reason": "cross_reference_target_missing"})
                continue
            cross_reference = {
                "target": resolved["target"],
                "source": resolved["source"],
                "id": int(resolved["id"]),
                "sense_number": int(resolved["sense_number"]),
                "locator": str(resolved.get("definition_locator") or ""),
                "definition_sha256": text_sha256(resolved["definition"]),
            }
            cli_ref = reviewed_targets.get(str(entry)) or reviewed_targets.get(card_id)
            ref_mismatch_reason: str | None = None
            target_reviewed = False
            for side_name, declared_ref, satisfies_review in (
                ("pick", pick.get("cross_reference"), True),
                ("reviewed_target", cli_ref, True),
                ("review", review.get("cross_reference"), False),
            ):
                if declared_ref is None:
                    continue
                if not isinstance(declared_ref, dict):
                    ref_mismatch_reason = f"{side_name}_cross_reference_mismatch"
                    break
                decl_sha = str(declared_ref.get("definition_sha256") or "").strip()
                decl_loc = str(declared_ref.get("locator") or "").strip()
                if (decl_sha and decl_sha != cross_reference["definition_sha256"]) or (
                    decl_loc and decl_loc != cross_reference["locator"]
                ):
                    ref_mismatch_reason = f"{side_name}_cross_reference_mismatch"
                    break
                if (
                    satisfies_review
                    and decl_sha == cross_reference["definition_sha256"]
                    and (not cross_reference["locator"] or decl_loc == cross_reference["locator"])
                ):
                    target_reviewed = True
            if ref_mismatch_reason is not None:
                skipped.append({"entry": entry, "word": word, "reason": ref_mismatch_reason})
                continue
            if not target_reviewed:
                skipped.append({"entry": entry, "word": word, "reason": "cross_reference_target_not_reviewed"})
                continue

        review_ex_by_at = {
            str(ex.get("at") or "").strip(): ex
            for ex in (review.get("examples") or [])
            if isinstance(ex, dict) and ex.get("at")
        }
        verified_examples: list[dict[str, Any]] = []
        for ex in pick.get("examples") or []:
            if not isinstance(ex, dict):
                skipped.append({"entry": entry, "word": word, "reason": "example_malformed"})
                continue
            at = str(ex.get("at") or "").strip()
            text = str(ex.get("text") or "")
            verdict_row = review_ex_by_at.get(at)
            if verdict_row is None or verdict_row.get("verdict") != "approve":
                skipped.append(
                    {
                        "entry": entry,
                        "word": word,
                        "at": at,
                        "reason": "example_not_approved",
                    }
                )
                continue
            parsed = parse_at(at)
            if parsed is None:
                skipped.append({"entry": entry, "word": word, "at": at, "reason": "invalid_locator"})
                continue
            table, row_id, span = parsed
            passage_data = _read_passage(readers, table, row_id)
            if passage_data is None:
                skipped.append({"entry": entry, "word": word, "at": at, "reason": "passage_missing"})
                continue
            chunk_text = passage_data["text"]
            start, end = span
            if end > len(chunk_text):
                skipped.append({"entry": entry, "word": word, "at": at, "reason": "span_out_of_bounds"})
                continue
            if chunk_text[start:end] != text:
                skipped.append({"entry": entry, "word": word, "at": at, "reason": "text_not_verbatim"})
                continue
            passage = {
                "table": table,
                "id": row_id,
                "span": span,
                "chunk_sha256": text_sha256(chunk_text),
            }
            val_sha = decision_example_digest(card_id, entry, sense_id, def_sha, text, passage)
            verified_examples.append({"text": text, "passage": passage, "value_sha256": val_sha})

        card_entry: dict[str, Any] = {
            "word": word_row["word"],
            "entry": entry,
            "sense_id": sense_id,
            "definition_sha256": def_sha,
            "picked_by": picked_by,
            "approved_by": approved_by,
            "examples": verified_examples,
        }
        if word_row.get("pos"):
            card_entry["pos"] = word_row["pos"]
        if cross_reference is not None:
            card_entry["cross_reference"] = cross_reference
        cards[card_id] = card_entry

    doc: dict[str, Any] = {
        "schema": SCHEMA,
        "picks_sha256": actual_picks_sha,
        "review_sha256": hashlib.sha256(review_bytes).hexdigest(),
        "cards": dict(sorted(cards.items())),
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n")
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
        doc = json.loads(raw)
        cards = doc.get("cards")
        bindings = doc.get("bindings")
        if doc.get("schema") != SCHEMA or (cards is not None and not isinstance(cards, dict)):
            raise Refusal(f"decision_file_malformed:{path.name}")
        if cards is None and not isinstance(bindings, dict):
            raise Refusal(f"decision_file_malformed:{path.name}")
        files.append(path.name)
        for card_id, card_dec in (cards or {}).items():
            if card_id in loaded:
                loaded[card_id] = {**loaded[card_id], "_conflict": True}
                continue
            loaded[card_id] = {**card_dec, "_file_sha256": file_sha, "_source_file": path.name}
    return loaded, files


def load_bindings(decisions_dir: Path) -> dict[str, dict[str, Any]]:
    """Read optional top-level `bindings` maps from `decisions_dir/*.json`."""
    if not decisions_dir.is_dir():
        return {}
    loaded: dict[str, dict[str, Any]] = {}
    for path in sorted(decisions_dir.glob("*.json")):
        raw = path.read_bytes()
        file_sha = hashlib.sha256(raw).hexdigest()
        doc = json.loads(raw)
        if doc.get("schema") != SCHEMA:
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


def _meaning_form_link(identity: dict[str, Any]) -> str:
    dictionary = identity["dictionary"]
    return digest(
        {
            "vesum_entry_ids": identity["vesum_entry_ids"],
            "ulif": identity["ulif"],
            "dictionary": {k: dictionary.get(k) for k in ("source", "id", "sha256", "partition")},
        }
    )


def _review_value(card_id: str, text: str, passage: dict[str, Any], sense: dict[str, Any], link: str) -> str:
    return digest(
        {
            "card_id": card_id,
            "meaning_form_link_sha256": link,
            "text": text,
            "passage": passage,
            "sense_id": sense["sense_id"],
            "definition_sha256": text_sha256(sense["definition"]),
        }
    )


def apply_decision(
    record: dict[str, Any],
    decision: dict[str, Any] | None,
    readers: Any,
    own_forms: set[str],
    *,
    admit_fn: Any = None,
) -> dict[str, Any]:
    """Verify a card's decision against the compiled record and store, and run `examples.admit`.

    Mutates `record` in place (filling `views.a1.sense_id` and admitted examples when valid).
    A decision whose digest no longer matches the store is ignored and reported in `reasons`.
    """
    if decision is None:
        return {"sense_approved": False, "admitted_examples": 0, "reasons": []}
    if decision.get("_conflict"):
        return {"sense_approved": False, "admitted_examples": 0, "reasons": ["decision_duplicate_card"]}

    picked_by = _normalize_actor(decision.get("picked_by"))
    approved_by = _normalize_actor(decision.get("approved_by"))
    if not _is_independent(picked_by, approved_by):
        return {"sense_approved": False, "admitted_examples": 0, "reasons": ["decision_review_not_independent"]}

    entry = decision.get("entry")
    vesum_ids = record.get("identity", {}).get("vesum_entry_ids") or []
    if entry is None or int(entry) not in vesum_ids:
        return {"sense_approved": False, "admitted_examples": 0, "reasons": ["decision_entry_mismatch"]}

    sense_id = str(decision.get("sense_id") or "")
    def_sha = str(decision.get("definition_sha256") or "")
    sense = next((s for s in record.get("senses") or [] if s.get("sense_id") == sense_id), None)
    if sense is None or not sense.get("definition"):
        return {"sense_approved": False, "admitted_examples": 0, "reasons": ["decision_sense_missing"]}
    if text_sha256(sense["definition"]) != def_sha:
        return {"sense_approved": False, "admitted_examples": 0, "reasons": ["decision_definition_digest_mismatch"]}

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

    # Approved cross-family sense matches the live store definition.
    record.setdefault("views", {}).setdefault("a1", {})["sense_id"] = sense_id
    record["views"]["a1"]["decision"] = {
        "picked_by": picked_by,
        "approved_by": approved_by,
        "source_file": decision.get("_source_file"),
    }

    reasons: list[str] = []
    admitted_readable: list[dict[str, Any]] = []
    admitted_literature: list[dict[str, Any]] = []
    pending_list: list[dict[str, Any]] = []
    deferred_literature: list[dict[str, Any]] = []
    card_id = record["card_id"]
    card_ready = record["publication"]["status"] == "ready"
    link = _meaning_form_link(record["identity"])
    file_sha = decision.get("_file_sha256") or ""

    def _call_admit(payload: dict[str, Any], *, has_readable_first: bool) -> dict[str, Any]:
        fn = admit_fn
        if fn is None:
            from . import examples

            fn = examples.admit
        if has_readable_first:
            res: dict[str, Any] = fn(
                readers, payload, card_id, record["senses"], own_forms, link, has_readable_first=True
            )
            return res
        res_plain: dict[str, Any] = fn(readers, payload, card_id, record["senses"], own_forms, link)
        return res_plain

    for ex in decision.get("examples") or []:
        text = ex.get("text") or ""
        passage = ex.get("passage") or {}
        if not all(k in passage for k in ("table", "id", "span", "chunk_sha256")):
            reasons.append("decision_passage_malformed")
            continue
        expected_val = decision_example_digest(card_id, int(entry), sense_id, def_sha, text, passage)
        if ex.get("value_sha256") != expected_val:
            reasons.append("decision_example_digest_mismatch")
            continue

        row = _read_passage(readers, passage["table"], int(passage["id"]))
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
            "contributor": {"model": picked_by["model"], "family": picked_by["family"]},
            "review": {
                "id": approved_by["task"],
                "reviewer_model": approved_by["model"],
                "verdict": "APPROVE",
                "value_sha256": _review_value(card_id, text, passage_for_admit, sense, link),
                "pinned_head": file_sha,
                "recorded_at": "",
            },
        }
        verdict = _call_admit(admission_payload, has_readable_first=bool(admitted_readable))
        if verdict["state"] == "admitted":
            if verdict.get("label") == "literature":
                admitted_literature.append(verdict)
            else:
                admitted_readable.append(verdict)
        elif verdict.get("reason") == "literature_example_requires_readable_first":
            deferred_literature.append(admission_payload)
        else:
            code = (verdict.get("reason") or "admission_failed").split(":")[0]
            reasons.append(code if code.startswith("example_") else f"example_{code}")
            pending_list.append({**verdict, "review": {"state": "pending_admission", "reason": verdict["reason"]}})

    for payload in deferred_literature:
        verdict = _call_admit(payload, has_readable_first=bool(admitted_readable))
        if verdict["state"] == "admitted":
            admitted_literature.append(verdict)
        else:
            code = (verdict.get("reason") or "admission_failed").split(":")[0]
            reasons.append(code if code.startswith("example_") else f"example_{code}")
            pending_list.append({**verdict, "review": {"state": "pending_admission", "reason": verdict["reason"]}})

    # Readable examples always stand first on the card; harder literature examples follow.
    admitted_list = admitted_readable + admitted_literature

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
