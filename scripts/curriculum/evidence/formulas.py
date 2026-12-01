"""Fixed formula definitions and exact token-to-lexical-part evidence (#9582)."""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import unicodedata
from pathlib import Path

import yaml

from scripts.curriculum.resolver.tokenize import lookup_form, tokenize

from . import lock, publication, sources

METHOD = "formula_row.v1"
TERMINAL = frozenset("!.?…")
ATTESTATION_INVALID = "formula_attestation_invalid"
_BALLA_ENGLISH = r"[A-Za-z~][A-Za-z0-9~’'?!.,() -]*?"
# End at a printed section/sense marker, another pair, or the end of the definition.
_BALLA_PAIR = re.compile(
    rf"(?<!\S)({_BALLA_ENGLISH}) — "
    rf"([^A-Za-z0-9~\[\]—]+?)(?=$| ?\[m\d+\]| (?:\d+\)|{_BALLA_ENGLISH} — ))"
)
_BALLA_LABEL = re.compile(r"^(?:(?:[IVX]+|\d+\.|n\.?|v\.?|int\.?|interj\.?|розм\.|заст\.|діал\.)\s+)+")
_BALLA_ALTERNATIVES = re.compile(r"(?<=[.!?…])[,;]\s*")


def definition(word: dict) -> dict:
    """Canonical formula definition; aliases are evidence-free search keys."""
    return {"text": word["text"], "parts": word["parts"], "aliases": word.get("aliases", [])}


def definition_digest(word: dict) -> str:
    return hashlib.sha256(
        json.dumps(definition(word), ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def headword(text: str) -> str:
    # Candidate equality preserves internal spelling; lookup_form is only for VESUM.
    stripped = unicodedata.normalize("NFD", text).replace("\u0301", "").replace("\u0300", "")
    return " ".join(unicodedata.normalize("NFC", stripped).casefold().split())


def printed_headword(text: str) -> str:
    return headword(text.rstrip().rstrip("".join(sorted(TERMINAL))))


def _printed_variants(text: str) -> tuple[str, str]:
    # A parenthetical word immediately after another word can print an alternative.
    alternate = r"[^\W\d_]+\s+\(([^\W\d_]+)\)"
    return re.sub(r"\s+\([^\W\d_]+\)", "", text), re.sub(alternate, r"\1", text)


def _balla_gloss(form: str, quote: str, row: dict) -> str | None:
    """Use a whole printed translation item or a whole bilingual example."""
    name, definition = row["word"], row["definition"]
    if not isinstance(name, str) or not isinstance(definition, str):
        return None
    text = " ".join(definition.split())
    quote = " ".join(quote.split())
    pairs = list(_BALLA_PAIR.finditer(text))
    if " — " in quote:
        pair = next((match for match in pairs if match[0].strip() == quote), None)
        if pair is None:
            return None
        english, ukrainian = pair.groups()
        gloss = english.replace("~", name)
    else:
        # A headword translation sits in the definitions before the first example.
        primary = text[: pairs[0].start()] if pairs else text
        items = re.split(r"\[m\d+\]|\b\d+\)|(?<=[.!?…])[,;]", primary)
        if quote not in {_BALLA_LABEL.sub("", item.strip()) for item in items}:
            return None
        ukrainian, gloss = quote, name
    if any(
        printed_headword(variant) == form
        for item in _BALLA_ALTERNATIVES.split(ukrainian)
        for variant in _printed_variants(item)
    ):
        return gloss
    return None


def attestation_ref(
    word: dict, receipt: dict, api: sources.Sources, level: str, evidence_dir: Path | None, repo_root: Path | None
) -> dict:
    """Replay a formula attestation on the pinned Sources snapshot and the locked evidence pack."""
    if not isinstance(receipt, dict) or not all(isinstance(value, str) and value.strip() for value in receipt.values()):
        raise ValueError(ATTESTATION_INVALID)
    eid = receipt.get("evidence_id", "")
    kind, _, key = eid.partition(":")
    fields = {"evidence_id", "row_sha256", "quote", "gloss"}
    if kind == "textbook":
        fields |= {"pack", "text_id"}
    if (
        kind not in {"vts", "balla", "textbook"}
        or set(receipt) != fields
        or not re.fullmatch(r"[0-9a-f]{64}", receipt["row_sha256"])
        or not sources.is_learner_gloss(receipt["gloss"])
        or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_:-]*", key)
    ):
        raise ValueError(ATTESTATION_INVALID)

    quote = receipt["quote"]
    form = printed_headword(word["text"])
    if kind != "balla" and not any(sources.contains_evidence_form(text, form) for text in _printed_variants(quote)):
        raise ValueError(ATTESTATION_INVALID)

    if kind == "textbook":
        row = _dialogue_row(receipt, key, api, level, evidence_dir, repo_root)
    else:
        rows = api.resolve_evidence_ids([eid]).raw[eid]
        if len(rows) != 1:
            raise ValueError(ATTESTATION_INVALID)
        row = rows[0]
        if kind == "vts" and (
            row.get("use_role") != "reference"
            or row.get("is_modern") != 1
            or row.get("is_russianism") != 0
            or row.get("sovietization_risk") != 0
        ):
            raise ValueError(ATTESTATION_INVALID)
        if kind == "balla":
            expected_gloss = _balla_gloss(form, quote, row)
            if expected_gloss is None or headword(receipt["gloss"]) != headword(expected_gloss):
                raise ValueError(ATTESTATION_INVALID)
        else:
            text = row["text"]
            if not isinstance(text, str) or " ".join(quote.split()) not in " ".join(text.split()):
                raise ValueError(ATTESTATION_INVALID)

    if sources.row_digest(row) != receipt["row_sha256"]:
        raise ValueError(ATTESTATION_INVALID)
    return {"evidence_id": eid, "row_sha256": receipt["row_sha256"], "span": receipt["gloss"]}


def _dialogue_row(
    receipt: dict, chunk: str, api: sources.Sources, level: str, evidence_dir: Path | None, repo_root: Path | None
) -> dict:
    slug = receipt["pack"]
    if (
        evidence_dir is None
        or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug)
        or not re.fullmatch(r"T-[0-9]+", receipt["text_id"])
    ):
        raise ValueError(ATTESTATION_INVALID)
    path = evidence_dir / f"{slug}.yaml"
    lock.require(path)
    pack = yaml.safe_load(path.read_text(encoding="utf-8"))
    if pack["module"] != f"{level}/{slug}":
        raise ValueError(ATTESTATION_INVALID)
    texts = [record for record in pack["texts"] if record["id"] == receipt["text_id"]]
    if len(texts) != 1:
        raise ValueError(ATTESTATION_INVALID)
    record = texts[0]
    source = record["source"]
    row = api.get_textbook_chunk(chunk)
    quote = receipt["quote"]
    pack_quote = record["quote"]
    if (
        row is None
        or source["kind"] != "textbook"
        or source["chunk_id"] != chunk
        or source["file"] != row["source_file"]
        or source["page"] != row["page"]
        or source["row_sha256"] != receipt["row_sha256"]
        or not isinstance(pack_quote, str)
        or not isinstance(row["text"], str)
        or hashlib.sha256(pack_quote.encode()).hexdigest() != record["sha256"]
        or " ".join(quote.split()) not in " ".join(pack_quote.split())
        or " ".join(quote.split()) not in " ".join(row["text"].split())
    ):
        raise ValueError(ATTESTATION_INVALID)
    publication.quote_attribution({**record, "quote": quote}, repo_root=repo_root)
    return row


def tokens(text: str) -> list:
    """Permit whitespace between original Cyrillic tokens, closed terminal marks."""
    result = tokenize(text)
    if not result or any(t.kind != "cyrillic" for t in result):
        raise ValueError("formula_tokens_invalid")
    cursor = 0
    for token in result:
        if any(not c.isspace() for c in text[cursor : token.start]):
            raise ValueError("formula_punctuation_invalid")
        cursor = token.end
    if any(not c.isspace() and c not in TERMINAL for c in text[cursor:]):
        raise ValueError("formula_punctuation_invalid")
    return result


def validate(word: dict, records: dict[str, dict], api: sources.Sources) -> None:
    """Verify live paradigms without altering forms or learner-state permissions."""

    def check_cycles(current: dict, visiting: set[str]) -> None:
        for part in current.get("parts", []):
            wid = part["word"]
            if wid in visiting:
                raise ValueError("formula_part_cycle")
            child = records.get(wid)
            if child and child.get("kind") == "formula":
                check_cycles(child, visiting | {wid})

    check_cycles(word, {word["id"]} if word.get("id") else set())
    run = tokens(word["text"])
    if [t.text for t in run] != [p["form"] for p in word["parts"]]:
        raise ValueError("formula_token_parts_mismatch")
    for token, part in zip(run, word["parts"], strict=True):
        if part["word"] == word.get("id"):
            raise ValueError("formula_part_cycle")
        record = records.get(part["word"])
        if record is None or record.get("retired"):
            raise ValueError("formula_part_missing_or_retired")
        if record.get("kind") == "formula":
            raise ValueError("formula_part_non_lexical")
        entry = record.get("entry")
        if not isinstance(entry, dict) or entry.get("source") not in {"vesum", "ulif"}:
            raise ValueError("formula_part_ambiguous")
        try:
            groups = api.inspect_lemma_forms(record["lemma"], record["pos"]).forms_by_entry
            if entry["source"] == "vesum":
                forms = groups.get(entry["entry_id"], [])
            else:
                ulif = api.ulif_entries([record["lemma"]]).raw.get(record["lemma"], [])
                checked = sorted(ulif, key=lambda r: r["homonym_index"])
                if not api.ulif_group_checked(checked) or len(checked) != len(groups):
                    raise ValueError("formula_part_entry_invalid")
                position = next(
                    (i for i, r in enumerate(checked) if [r["canonical_headword"], r["homonym_index"]] == entry["key"]),
                    None,
                )
                if position is None:
                    raise ValueError("formula_part_entry_invalid")
                forms = groups[sorted(groups)[position]]
        except (OSError, sqlite3.Error) as exc:
            raise ValueError("formula_vesum_unavailable") from exc
        except ValueError as exc:
            if "source_unavailable" in str(exc):
                raise ValueError("formula_vesum_unavailable") from exc
            raise
        if not forms:
            raise ValueError("formula_part_entry_invalid")
        if not any(lookup_form(f["word_form"]).casefold() == token.lookup.casefold() for f in forms):
            raise ValueError("formula_part_form_invalid")
    for alias in word.get("aliases", []):
        try:
            result = api.verify_words([lookup_form(alias).casefold()]).raw
        except (OSError, ValueError, sqlite3.Error) as exc:
            raise ValueError("formula_vesum_unavailable") from exc
        item = result.get(lookup_form(alias).casefold(), [])
        if not item:
            raise ValueError("formula_alias_unattested")
        if len(tokens(alias)) != 1 or headword(alias) != headword(tokens(alias)[0].text):
            raise ValueError("formula_alias_invalid")
    if word.get("definition_sha256") != definition_digest(word):
        raise ValueError("formula_definition_invalid")


def resolve_request(request: dict, records: dict[str, dict]) -> dict:
    run = tokens(request["text"])
    if len(run) != len(request["parts"]):
        raise ValueError("formula_token_parts_mismatch")
    parts = []
    for token, part in zip(run, request["parts"], strict=True):
        hits = [
            w
            for w in records.values()
            if w.get("kind") != "formula"
            and not w.get("retired")
            and w.get("lemma") == sources.normalize_spelling(part["lemma"])
            and w.get("pos") == part["pos"]
        ]
        pin = part.get("entry")
        if pin:
            hits = [
                w
                for w in hits
                if w.get("entry") == pin
                or (
                    pin.get("source") == "ulif"
                    and isinstance(w.get("entry"), dict)
                    and w["entry"].get("source") == "ulif"
                    and w["entry"]["key"][1] == pin.get("homonym_index")
                )
            ]
        if not hits:
            raise ValueError("formula_part_entry_invalid" if pin else "formula_part_missing_or_retired")
        if len(hits) != 1:
            raise ValueError("formula_part_ambiguous")
        parts.append({"word": hits[0]["id"], "form": token.text})
    word = {"kind": "formula", "text": request["text"], "parts": parts, "entry": {"source": "formula"}}
    if "aliases" in request:
        word["aliases"] = request["aliases"]
    if request.get("note"):
        word["note"] = request["note"]
    word["definition_sha256"] = definition_digest(word)
    return word
