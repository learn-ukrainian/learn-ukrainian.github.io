"""Build every published A1 word card in one isolated run (`python -m scripts.atlas.a1_v9 build`).

Each row in `registry/atlas/a1-v9/words.json` is compiled independently so a `Refusal`,
hold, blocker, or unexpected exception concerns that word alone. Approved decisions from
`registry/atlas/a1-v9/decisions/*.json` fill `views.a1.sense_id` and run `examples.admit`.
Outputs: `cards.jsonl`, `waiting.jsonl`, `summary.json`, and `index.html`.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

from scripts.curriculum.evidence.lock import atomic_write

from . import sense_identity
from .decisions import (
    DECISIONS_DIR,
    apply_decision,
    core_government_digest,
    load_bindings,
    load_decisions,
    load_pilot_homonyms,
    multi_entry_word_row,
    parse_id,
    validate_binding,
)
from .examples import meaning_form_link
from .paradigm import AuxForms, is_clean, resolve_phrase_stress
from .preview import render_browse_page
from .sources import ACUTE, Refusal, canonical, digest, require, text_sha256
from .words import WORDS_FILE, normalize_key, parse_plan_word_order

SUMMARY_SCHEMA = "a1-v9-build-summary.v1"
LESSON_PART_RE = re.compile(r"^(\d+)(?:-(\d+))?$")
CROSS_REF_RE = re.compile(
    r"^\s*(?:(?:те\s+саме|те\s+ж(?:\s+саме)?),\s*що|"
    r"(присл|прикм|вищ\.\s*ст|найвищ\.\s*ст|підсил|зменш(?:\.-пестл|-пестл)?|пестл|збірн|жін|док|недок|пас|див)\.\s*(?:до\s+)?)"
    r"\s*([А-ЯІЇЄҐа-яіїєґ'’`\u0301-]+)(.*)$",
    re.IGNORECASE,
)
_REF_WORD = r"[А-ЯІЇЄҐа-яіїєґ'’`\u0301-]+"
_REF_NUM = r"\d{1,2}\)?(?:\s*[—–-]\s*\d{1,2}\)?)?"
_REF_NUMS = rf"{_REF_NUM}(?:\s*,\s*{_REF_NUM})*"
REF_IN_SENSES_RE = re.compile(rf"\s*\(\s*[ув]\s+({_REF_NUMS})\s+знач\.\)?", re.IGNORECASE)
REF_BARE_NUMS_RE = re.compile(rf"\s*({_REF_NUMS})(?=\s*(?:[;,.(—–-]|[ій]\s|$))")
REF_HOM_SUP_RE = re.compile(r"([¹²³⁴⁵⁶⁷⁸⁹])$")
# «гурт I.», «коли́1 1.», «ба́ба 1 1, 2.»: a homonym number stands before the meaning numbers.
REF_TAIL_HOMONYM_RE = re.compile(r"\s+([IVX]+)(?=[\s,).;—–-]|$)|(\d)(?=\s|[.;(]|$)|\s+(\d)(?=\s+\d)")
REF_ALSO_RE = re.compile(rf"\s*[ій]\s+({_REF_WORD}[¹²³⁴⁵⁶⁷⁸⁹]?)(.*)$", re.IGNORECASE)
REF_NUMBERED_WORD = rf"({_REF_WORD})\s*(?:\(\s*[ув]\s+({_REF_NUMS})\s+знач\.\)|({_REF_NUMS}))"
REF_SYNONYM_RE = re.compile(rf"\s*;\s*(?:{REF_NUMBERED_WORD}|({_REF_WORD}))\s*\.?\s*$", re.IGNORECASE)
# «Поїзд (у 1 знач.).», «Місцевість (у 1 знач.), місце (у 2 знач.).»: numbered words and nothing else.
REF_IN_SENSES_WORD = rf"{_REF_WORD}\s*\(\s*[ув]\s+{_REF_NUMS}\s+знач\.\)"
REF_ONLY_NUMBERED_RE = re.compile(
    rf"\s*{REF_IN_SENSES_WORD}(?:\s*[,;]\s*{REF_IN_SENSES_WORD})*\s*\.?\s*", re.IGNORECASE
)
REF_PHRASE_RE = re.compile(r"\s+(?![ій]\s)[а-яіїєґ]", re.IGNORECASE)
REF_SEE_RE = re.compile(rf"\s*\(див\.\s+({_REF_WORD})\s*({_REF_NUMS})?\s*\)", re.IGNORECASE)
REF_MULTIWORD_PHRASE_RE = re.compile(r"^\s+\[?[а-яіїєґ'’`\u0301-]+\b.*\(\s*див\.", re.IGNORECASE)
INTRA_ARTICLE_DIV_RE = re.compile(r"^\s*див\.\s+(?:[ув]\s+)?(?:\d+\s+)?знач\.", re.IGNORECASE)
DIV_OPEN_RE = re.compile(r"^\s*див\.\s+", re.IGNORECASE)


def _reference_numbers(text: str) -> list[int]:
    """«1–3, 9, 10» and «1 — 3, 9, 10» -> [1, 2, 3, 9, 10]; «1), 3)» -> [1, 3]."""
    numbers: list[int] = []
    for part in text.replace(")", "").split(","):
        first, _, last = (p.strip() for p in re.sub("[—–]", "-", part).partition("-"))
        numbers += [n for n in range(int(first), int(last or first) + 1) if n not in numbers]
    return numbers


def _reference_word(raw: str, tail: str) -> tuple[dict[str, Any] | None, str]:
    """The word a pointer names, with its homonym and meaning numbers (None: no number), and the rest of the text."""
    homonym: str | None = None
    if sup := REF_HOM_SUP_RE.search(raw):
        homonym, raw = sup.group(1), raw[: sup.start()]
    elif tail[:1] and tail[0] in "¹²³⁴⁵⁶⁷⁸⁹":
        homonym, tail = tail[0], tail[1:]
    elif match := REF_TAIL_HOMONYM_RE.match(tail):
        homonym, tail = next(g for g in match.groups() if g), tail[match.end() :]
    numbers: list[int] | None = None
    if match := REF_IN_SENSES_RE.match(tail) or REF_BARE_NUMS_RE.match(tail):
        numbers, tail = _reference_numbers(match.group(1)), tail[match.end() :]
    spelled = raw.replace("’", "'").replace("ʼ", "'").strip("-").lower()
    target = spelled.replace(ACUTE, "").replace("`", "")
    if not target:
        return None, tail
    readings: list[str] = []
    if ACUTE in raw:
        from . import dictionary as dic

        readings = dic.split_stress_readings(spelled)
    return {"target": target, "homonym": homonym, "numbers": numbers, "head_readings": readings}, tail


def parse_cross_reference_detail(definition: str, own_pos: str | None) -> dict[str, Any] | None:
    """Parse a cross-reference definition («Те саме, що фотогра́фія 2.», «Зменш.-пестл. до дід 1), 2).»,
    «Те саме, що гриф².», «Зменш. до гурт I.») into target, POS, meaning numbers, homonym, and stressed readings.

    `also` holds the further words the pointer names: «сіть 1; мережа (у 1 знач.)», «помара́нча і помара́нч»."""
    if INTRA_ARTICLE_DIV_RE.match(definition or ""):
        return None
    match = CROSS_REF_RE.match(definition or "")
    if not match:
        return None
    prefix = (match.group(1) or "").lower()
    raw_target = match.group(2)
    tail = match.group(3) or ""
    # Skip multi-word explanatory phrase definitions like «Те саме, що Маршру́тне таксі́ (див. таксі́).»
    # where the phrase itself is already explained and only has a parenthetical «(див. ...)».
    if not prefix and raw_target[:1].isupper() and REF_MULTIWORD_PHRASE_RE.match(tail):
        return None
    if see := REF_SEE_RE.match(tail):
        # «Те саме, що кі́гті (див. кі́готь 2).»: the article of the word stands under another headword.
        raw_target, tail = see.group(1), f" {see.group(2) or ''}{tail[see.end() :]}"
    word, rest = _reference_word(raw_target, tail)
    if word is None:
        return None
    if prefix == "присл":
        preferred_pos: str | None = "adj"
    elif prefix in ("док", "недок", "пас"):
        preferred_pos = "verb"
    elif prefix in ("зменш", "зменш.-пестл", "зменш-пестл", "пестл"):
        # A diminutive keeps the part of speech: «старенький» comes from the adjective «старий».
        preferred_pos = own_pos or "noun"
    elif prefix in ("збірн", "жін"):
        preferred_pos = "noun"
    else:
        preferred_pos = own_pos
    also: list[dict[str, Any]] = []
    while more := REF_ALSO_RE.match(rest):
        named, rest = _reference_word(more.group(1), more.group(2))
        if named is not None:
            also.append({**named, "preferred_pos": preferred_pos})
    # «Те саме, що вуглеки́слий газ.»: the last named word opens a phrase that has no article.
    last = also[-1] if also else word
    if not prefix and last["numbers"] is None and REF_PHRASE_RE.match(rest):
        last["unread"] = "phrase_without_article"
    # After «;» a word with a number is a second pointer; without one it explains («іноді; часом»).
    if not prefix and (synonym := REF_SYNONYM_RE.match(rest)):
        plain_word = synonym.group(4)
        named, _ = _reference_word(
            plain_word or synonym.group(1), "." if plain_word else f" {synonym.group(2) or synonym.group(3)}."
        )
        if named is not None:
            unread = "explains_without_number" if plain_word else None
            also.append({**named, "preferred_pos": preferred_pos, "unread": unread})
    return {
        **word,
        "preferred_pos": preferred_pos,
        "also": also,
        # «Підсил. до цей; ось цей.» points and then explains.
        "explained": bool(re.search(r";\s*\w", tail)),
    }


def parse_cross_reference(definition: str, own_pos: str | None) -> tuple[str, str | None, int | None] | None:
    """If `definition` only points to another article («Те саме, що кав'ярня», «Присл. до добрий»),
    return `(target_lemma, preferred_pos, optional_sense_number)`; else None."""
    detail = parse_cross_reference_detail(definition, own_pos)
    if detail is None:
        return None
    return detail["target"], detail["preferred_pos"], (detail["numbers"] or [None])[0]


def named_references(definition: str, own_pos: str | None) -> tuple[list[dict[str, Any]], bool]:
    """Every word that a definition points to, in print order, and whether the definition is nothing but
    numbered synonyms («Поїзд (у 1 знач.).»)."""
    if REF_ONLY_NUMBERED_RE.fullmatch(definition or ""):
        words = [
            _reference_word(m.group(1), f" {m.group(2)}.")[0] for m in re.finditer(REF_NUMBERED_WORD, definition, re.I)
        ]
        return [{**w, "preferred_pos": own_pos} for w in words if w is not None], True
    detail = parse_cross_reference_detail(definition, own_pos)
    return ([], False) if detail is None else ([detail, *detail["also"]], False)


def _named_meanings(
    readers: Any, named: dict[str, Any], depth: int, visited: set[str]
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """`(meanings, not_shown)` of one named word, in the order of its article (up to 2 bounded hops).

    No number names every numbered meaning. A number that the article does not have refuses the whole article: it is
    another homonym or another edition. The program never chooses between meanings.
    """
    target, numbers = named["target"], named["numbers"]
    if named.get("unread"):
        return [], [{"target": target, "reason": named["unread"]}]
    if depth > 1 or target in visited:
        return [], [{"target": target, "reason": "points_back" if target in visited else "pointer_chain_too_long"}]
    visited = visited | {target}

    from . import compiler
    from . import dictionary as dic

    reason = "article_missing"
    lost: list[dict[str, Any]] = []
    for pos in dict.fromkeys(p for p in (named["preferred_pos"], "noun", "adj", "verb", "adv", "pron", "numr") if p):
        unprinted: dict[str, str] = {}
        if named["homonym"] is not None:
            src, part, _reason = compiler.choose_partition(
                readers, target, pos, named["head_readings"], homonym=named["homonym"]
            )
            if src is not None and part is not None and not dic.redirect_target(src):
                block = {**dic.senses(src, part), "state": "bound"}
            else:
                # «захід I»: the stored article may print no homonym number at all. The card keeps it and says so.
                src, part, _reason = compiler.choose_partition(readers, target, pos, named["head_readings"])
                if (
                    src is None
                    or part is None
                    or dic.redirect_target(src)
                    or compiler._partition_homonym_index(src, part)
                ):
                    continue
                block = {**dic.senses(src, part), "state": "bound"}
                unprinted = {"homonym_not_printed": named["homonym"]}
        else:
            block = compiler.dictionary_block(readers, target, pos, named["head_readings"])
        senses = block.get("senses") or []
        if block.get("state") == "unresolved:dictionary_homonym_unbound" and pos == named["preferred_pos"]:
            # Several articles of this part of speech: a word of another one is not what the pointer names.
            reason = "homonym_not_named"
            break
        if block.get("state") != "bound" or not senses:
            continue
        # Shades (1.1, 1.2) belong to their meaning: they are counted, not named.
        numbered = [s for s in senses if isinstance(s.get("number"), int)] or senses
        if numbers is not None:
            printed = {s.get("number") for s in numbered}
            if not set(numbers) <= printed:
                # One missing number: another homonym or another edition, so the numbers it has prove nothing either.
                reason = "number_not_in_article"
                lost = lost or [
                    {
                        "target": target,
                        "sense_number": n,
                        **({"reason": "another_number_missing"} if n in printed else {}),
                    }
                    for n in numbers
                ]
                break
            numbered = [s for s in numbered if s.get("number") in numbers]
        meanings: list[dict[str, Any]] = []
        not_shown: list[dict[str, Any]] = []
        for sense in numbered:
            number, definition = sense.get("number"), sense.get("definition") or ""
            nested = named_references(definition, pos)[0]
            if nested:
                # A meaning that is itself a bare pointer (спекотно → спекотний → спекотливий) gives what it names.
                for further in nested:
                    hopped, missing = _named_meanings(readers, further, depth + 1, visited)
                    meanings += [{**m, "via": target, "via_number": number} for m in hopped]
                    not_shown += [{**m, "via": target, "via_number": number} for m in missing]
                continue
            if not definition:
                not_shown.append({"target": target, "sense_number": number, "reason": "definition_missing"})
                continue
            meanings.append(
                {
                    "target": target,
                    "sense_number": number,
                    "shades": sum(str(s.get("number")).startswith(f"{number}.") for s in senses),
                    "definition": definition,
                    "definition_locator": sense.get("definition_locator") or "",
                    "definition_sha256": text_sha256(definition),
                    "source": block["source"],
                    "source_label": block["source_label"],
                    "id": block["id"],
                    **unprinted,
                }
            )
        if meanings:
            return meanings, not_shown
        reason, lost = "pointer_without_meaning", lost or not_shown
    return [], [{"reason": reason, **item} for item in lost] or [{"target": target, "reason": reason}]


def resolve_cross_reference(
    definition: str, own_pos: str | None, own_lemma: str, readers: Any
) -> dict[str, Any] | None:
    """What a definition that only points to other words names, or None.

    `meanings` holds every named meaning with its number, place and digest; `not_shown` says what is missing and why.
    `choice` is `only` for a single meaning, else `not_chosen` until a decision of the readers names one.
    """
    named, synonyms_only = named_references(definition, own_pos)
    if not named or named[0]["target"] == own_lemma:
        return None
    meanings: list[dict[str, Any]] = []
    not_shown: list[dict[str, Any]] = []
    for word in named:
        found, missing = _named_meanings(readers, word, 0, {own_lemma})
        meanings += found
        not_shown += missing
    out: dict[str, Any] = {
        "status": "resolved" if meanings else "missing",
        "named": [{"target": w["target"], "numbers": w["numbers"]} for w in named],
        "meanings": meanings,
    }
    if meanings:
        out["choice"] = "only" if len(meanings) == 1 else "not_chosen"
    if len(meanings) > 1:
        # A reader who names one meaning signs the list that was offered.
        offered = [[m["definition_locator"], m["definition_sha256"]] for m in meanings]
        out["meanings_sha256"] = text_sha256(json.dumps(offered, ensure_ascii=False))
    if not_shown:
        out["not_shown"] = not_shown
    if synonyms_only:
        out["synonyms_only"] = True
    return out


def resolve_cross_references(record: dict[str, Any], readers: Any) -> None:
    """Attach `sense['cross_reference']` for any sense whose definition only refers to another word."""
    if not all(hasattr(readers, attr) for attr in ("sum20_official", "sum20_mirror", "vts")):
        return
    own_pos = (record.get("grammar") or {}).get("pos")
    own_lemma = normalize_key(record.get("headword") or "")
    for sense in record.get("senses") or []:
        reference = resolve_cross_reference(sense.get("definition") or "", own_pos, own_lemma, readers)
        if reference is not None:
            sense["cross_reference"] = reference


def parse_lesson_spec(spec: str) -> set[int]:
    """Parse `'1-8'` or `'1-3,7,10-12'` into a set of 1-based lesson numbers."""
    lessons: set[int] = set()
    for part in (spec or "").split(","):
        token = part.strip()
        if not token:
            continue
        match = LESSON_PART_RE.fullmatch(token)
        if not match:
            raise Refusal(f"invalid_lessons_spec:{spec}")
        start = int(match.group(1))
        end = int(match.group(2)) if match.group(2) is not None else start
        if start < 1 or end < start:
            raise Refusal(f"invalid_lessons_spec:{spec}")
        lessons.update(range(start, end + 1))
    if not lessons:
        raise Refusal(f"invalid_lessons_spec:{spec}")
    return lessons


def filter_words(
    rows: list[dict[str, Any]],
    *,
    lessons: set[int] | None = None,
    words: list[str] | None = None,
) -> list[dict[str, Any]]:
    """Filter word-list rows by lesson set and/or word/card_id list."""
    selected = list(rows)
    if lessons is not None:
        selected = [row for row in selected if row.get("lesson") in lessons]
    if words:
        wanted_keys = {normalize_key(w) for w in words if w.strip()}
        wanted_raw = {w.strip() for w in words if w.strip()}
        selected = [
            row for row in selected if normalize_key(row["word"]) in wanted_keys or row["card_id"] in wanted_raw
        ]
    return selected


STALE_EXAMPLE_REASONS = frozenset(
    {
        "decision_passage_missing",
        "decision_passage_changed",
        "example_admission_passage_missing",
        "example_admission_passage_changed",
    }
)


def evaluate_card(record: dict[str, Any], decision_outcome: dict[str, Any]) -> tuple[bool, list[str]]:
    """Return `(is_finished, waiting_reasons)` for one compiled card.

    Finished means: publication status `ready`, a chosen sense approved by another model
    family (`views.a1.sense_id` filled and verified), at least one admitted example, no
    approved example invalidated by missing/changed stored passage text, and if the chosen
    sense is a cross-reference («Те саме, що …», «Присл. до …»), its target article
    definition was found.
    """
    pub = record["publication"]
    if record.get("card_kind") == "name":
        # A name needs no meaning and no example, only its forms and stress with their sources.
        return pub["status"] == "ready", list(dict.fromkeys([*(pub.get("blockers") or []), *(pub.get("holds") or [])]))
    sense_id = (record.get("views") or {}).get("a1", {}).get("sense_id")
    has_sense = bool(decision_outcome.get("sense_approved") and sense_id)
    chosen_sense = (
        next((s for s in record.get("senses") or [] if s.get("sense_id") == sense_id), None) if has_sense else None
    )
    chosen_ref = (chosen_sense.get("cross_reference") or {}) if chosen_sense is not None else {}
    ref_missing = bool(chosen_ref.get("status") == "missing")
    if not ref_missing and chosen_sense is not None and DIV_OPEN_RE.match(chosen_sense.get("definition") or ""):
        parsed_div = parse_cross_reference(
            chosen_sense.get("definition") or "",
            (record.get("grammar") or {}).get("pos"),
        )
        if (
            parsed_div is not None
            and parsed_div[0] != normalize_key(record.get("headword") or "")
            and (chosen_ref.get("status") != "resolved" or not chosen_ref.get("meanings"))
        ):
            ref_missing = True
    has_admitted_example = any(ex.get("state") == "admitted" for ex in record.get("examples") or [])
    has_stale_example = any(code in STALE_EXAMPLE_REASONS for code in decision_outcome.get("reasons") or [])
    if pub["status"] == "ready" and has_sense and not ref_missing and has_admitted_example and not has_stale_example:
        return True, []

    reasons: list[str] = []

    def add(code: str) -> None:
        if code and code not in reasons:
            reasons.append(code)

    for code in pub.get("blockers") or []:
        add(code)
    for code in pub.get("holds") or []:
        add(code)
    for code in decision_outcome.get("reasons") or []:
        add(code)
    if not has_sense:
        add("sense_not_chosen")
    if ref_missing:
        add("sense_reference_missing")
    if not has_admitted_example:
        has_example_reason = any(r.startswith(("example_", "decision_example_", "decision_passage_")) for r in reasons)
        if not has_example_reason:
            example_notices = [
                n
                for n in pub.get("notices") or []
                if n.startswith("example_") and n != "example_candidate_pending_admission"
            ]
            if example_notices:
                for note in example_notices:
                    add(note)
            else:
                add("example_unavailable")
    return False, reasons


def _uncompiled_reasons(row: dict[str, Any]) -> list[str]:
    if row.get("reason"):
        return [str(row["reason"])]
    kind = row.get("kind")
    if kind == "phrase":
        return ["phrase_no_vesum_entry"]
    if kind == "name":
        return ["proper_name_no_vesum_entry"]
    return ["no_vesum_entry"]


_UNAMBIGUOUS_POS = frozenset({"pron", "numr", "verb", "adv", "prep", "conj", "part", "intj"})


def _waiting_teaching_pos(readers: Any, entry_id: int | None, raw_pos: str | None) -> str | None:
    """Resolve the teaching POS for a waiting item, or None when raw VESUM POS may differ."""
    if entry_id is not None and hasattr(readers, "entry_forms"):
        try:
            forms = readers.entry_forms(int(entry_id))
        except Exception:
            forms = []
        if forms:
            from . import compiler

            chosen = next((f for f in forms if is_clean(f["tags"])), forms[0])
            return compiler.teaching_pos(chosen["tags"])
    return raw_pos if raw_pos in _UNAMBIGUOUS_POS else None


SUPERSCRIPT_TO_ASCII = str.maketrans("¹²³⁴⁵⁶⁷⁸⁹", "123456789")


def _homonym_key_for_partition(partition: str, explicit_key: Any = None) -> str:
    if explicit_key is not None and str(explicit_key).strip():
        return str(explicit_key).strip()
    trailing = re.search(r"([¹²³⁴⁵⁶⁷⁸⁹]+)$", partition)
    if trailing:
        return trailing.group(1).translate(SUPERSCRIPT_TO_ASCII)
    return partition


def _binding_decided_by_text(binding: dict[str, Any]) -> str:
    parts: list[str] = []
    for item in binding.get("decided_by") or []:
        if isinstance(item, str):
            parts.append(item.strip())
        elif isinstance(item, dict):
            model = str(item.get("model") or "").strip()
            task = str(item.get("task") or item.get("id") or "").strip()
            parts.append(f"{model} {task}".strip())
    return ", ".join(p for p in parts if p)


def _vesum_entry_lemma(word: str, entry_id: int, readers: Any) -> str:
    """Return VESUM's own clean citation lemma for `entry_id` when it matches `word` after key normalization."""
    if not hasattr(readers, "entry_forms"):
        return word
    forms = readers.entry_forms(entry_id)
    if not forms:
        return word
    if any(f.get("form") == word and is_clean(f.get("tags") or "") for f in forms):
        return word
    key = normalize_key(word)
    for form in forms:
        lemma = str(form.get("lemma") or "").strip()
        if lemma and form.get("form") == lemma and normalize_key(lemma) == key and is_clean(form.get("tags") or ""):
            return lemma
    return word


def _binding_lemma(row_word: str, entry_id: int, readers: Any) -> str:
    """Resolve the VESUM lemma for a bound entry when `words.json` recorded an inflected form (e.g. `хочеш`, `друзі`)."""
    if not hasattr(readers, "entry_forms"):
        return row_word
    forms = readers.entry_forms(entry_id)
    if not forms:
        return row_word
    key = normalize_key(row_word)
    if any(normalize_key(f.get("form") or "") == key and normalize_key(f.get("lemma") or "") == key for f in forms):
        return row_word
    if any(normalize_key(f.get("form") or "") == key for f in forms):
        lemma = str(forms[0].get("lemma") or "").strip()
        if lemma:
            return lemma
    return row_word


def _binding_dictionary_source(
    readers: Any, lemma: str, binding: dict[str, Any]
) -> tuple[dict[str, Any] | None, str | None, str | None]:
    """Verify and resolve a binding's dictionary article + partition against allowlisted stores.

    Returns `(source, partition_label, error_reason)`.
    """
    dict_spec = binding.get("dictionary")
    partition = binding.get("partition")
    if dict_spec is None and not partition:
        return None, None, None
    if not all(hasattr(readers, attr) for attr in ("sum20_official", "sum20_mirror", "vts")):
        part_label = str((dict_spec or {}).get("partition") if isinstance(dict_spec, dict) else partition or "")
        return (
            None,
            None,
            f"binding_partition_missing:{part_label}" if part_label else "binding_dictionary_entry_missing",
        )

    from . import dictionary as dic

    pool = readers.sum20_official(lemma) + readers.sum20_mirror(lemma) + readers.vts(lemma)
    if isinstance(dict_spec, dict):
        table = dict_spec.get("table")
        source_id = parse_id(dict_spec.get("id"))
        part_label = str(dict_spec.get("partition") or partition or "")
        expected_sha = dict_spec.get("sha256") or binding.get("dictionary_sha256")
        if source_id is None:
            return None, None, "binding_dictionary_entry_missing"
        src = next((s for s in pool if s["table"] == table and s["id"] == source_id), None)
        if src is None:
            return None, None, "binding_dictionary_entry_missing"
        if "article" in (partition, part_label):
            if partition and partition != part_label:
                return None, None, "binding_malformed"
            if not expected_sha or binding.get("dictionary_sha256", expected_sha) != expected_sha:
                return None, None, "binding_dictionary_digest_mismatch"
        if expected_sha and src["sha256"] != expected_sha:
            return None, None, "binding_dictionary_digest_mismatch"
        if part_label and dic.explicit_partition(src, lemma, part_label) is None:
            return None, None, f"binding_partition_missing:{part_label}"
        return src, part_label, None

    # A whole article has no distinguishing printed label. Never search the pool by label alone.
    if partition == "article":
        return None, None, "binding_dictionary_entry_missing"
    part_label = str(partition)
    expected_sha = binding.get("dictionary_sha256")
    for src in pool:
        if dic.explicit_partition(src, lemma, part_label) is not None:
            if expected_sha and src["sha256"] != expected_sha:
                return None, None, "binding_dictionary_digest_mismatch"
            return src, part_label, None
    return None, None, f"binding_partition_missing:{part_label}"


def _resolve_verified_binding(
    binding: dict[str, Any],
    card_id: str,
    word_key: str,
    row_word: str,
    row_entry: int | None,
    readers: Any,
) -> tuple[dict[str, Any] | None, str | None]:
    """Validate a two-family binding against independence and live store entries/digests.

    Returns `(resolved_bundle, None)` when valid, or `(None, reason)` when the binding must be ignored.
    """
    ok_bind, err_bind = validate_binding(binding)
    if not ok_bind:
        return None, err_bind

    expected_vesum_build = binding.get("vesum_build_sha256")
    if (
        expected_vesum_build
        and hasattr(readers, "pins")
        and (readers.pins() or {}).get("vesum_build_sha256") != expected_vesum_build
    ):
        return None, "binding_store_digest_mismatch"

    raw_bound_entry = binding.get("entry")
    bound_entry: int | None = None
    if raw_bound_entry is not None:
        bound_entry = parse_id(raw_bound_entry)
        if bound_entry is None:
            return None, "binding_vesum_entry_missing"
    effective_entry = bound_entry if bound_entry is not None else row_entry
    vesum_entry_sha: str | None = None
    if bound_entry is not None and hasattr(readers, "entry_forms"):
        forms = readers.entry_forms(bound_entry)
        if not forms:
            return None, "binding_vesum_entry_missing"
        vesum_entry_sha = digest(forms)
        expected_entry_sha = binding.get("vesum_entry_sha256") or binding.get("entry_sha256")
        if expected_entry_sha and vesum_entry_sha != expected_entry_sha:
            return None, "binding_store_digest_mismatch"

    lemma_text = (
        _binding_lemma(row_word, effective_entry, readers)
        if (bound_entry is not None and effective_entry is not None)
        else row_word
    )

    ulif_picks: list[dict[str, Any]] = []
    for raw_u in binding.get("ulif") or []:
        if not isinstance(raw_u, dict):
            return None, "binding_ulif_entry_missing"
        uid = parse_id(raw_u.get("ulif_entry_id"))
        if uid is None:
            return None, "binding_ulif_entry_missing"
        pick: dict[str, Any] = {
            "ulif_entry_id": uid,
            "sense_gloss": str(raw_u.get("sense_gloss") or ""),
        }
        if raw_u.get("headword"):
            pick["headword"] = str(raw_u["headword"])
        if raw_u.get("sha256"):
            pick["sha256"] = str(raw_u["sha256"])
        ulif_picks.append(pick)

    verified_ulif: list[dict[str, Any]] = []
    if ulif_picks and hasattr(readers, "ulif_entries"):
        ok_by_id = {e["id"]: e for e in readers.ulif_entries(lemma_text.lower()) if e.get("status") == "ok"}
        for pick in ulif_picks:
            live = ok_by_id.get(pick["ulif_entry_id"])
            if live is None:
                return None, "binding_ulif_entry_missing"
            if pick.get("sha256") and live.get("sha256") != pick["sha256"]:
                return None, "binding_ulif_digest_mismatch"
            if pick.get("headword") and live.get("headword") and live["headword"] != pick["headword"]:
                return None, "binding_ulif_entry_missing"
            if live.get("gloss") and pick.get("sense_gloss") != live["gloss"]:
                return None, "binding_ulif_entry_missing"
            verified_pick = dict(pick)
            if live.get("headword") and not verified_pick.get("headword"):
                verified_pick["headword"] = str(live["headword"])
            if live.get("sha256") and not verified_pick.get("sha256"):
                verified_pick["sha256"] = str(live["sha256"])
            verified_ulif.append(verified_pick)
    else:
        verified_ulif = list(ulif_picks)

    src, part_label, dict_err = _binding_dictionary_source(readers, lemma_text, binding)
    if dict_err is not None:
        return None, dict_err

    decided_by_str = _binding_decided_by_text(binding)
    homonym: dict[str, Any] | None = None
    h_decisions: dict[str, dict[str, Any]] | None = None
    if src is not None and part_label:
        homonym = {
            "card_id": card_id,
            "homonym_key": _homonym_key_for_partition(part_label, binding.get("homonym_key")),
            "a1_view": True,
            "ulif": verified_ulif,
            "dictionary": {
                "table": src["table"],
                "id": src["id"],
                "sha256": src["sha256"],
                "partition": part_label,
            },
            "decided_by": decided_by_str,
        }
    elif verified_ulif:
        h_decisions = {
            word_key: {
                **verified_ulif[0],
                "decided_by": decided_by_str,
            }
        }

    return {
        "effective_entry": effective_entry,
        "bound_entry": bound_entry,
        "vesum_entry_sha256": vesum_entry_sha,
        "lemma_text": lemma_text,
        "partition": part_label,
        "verified_ulif": verified_ulif,
        "decided_by": list(binding["decided_by"]),
        "homonym": homonym,
        "h_decisions": h_decisions,
    }, None


def _resolve_verified_binding_isolated(
    binding: dict[str, Any],
    card_id: str,
    word_key: str,
    row_word: str,
    row_entry: int | None,
    readers: Any,
) -> tuple[dict[str, Any] | None, str | None]:
    """Run `_resolve_verified_binding` while isolating any store exception to that card alone."""
    try:
        return _resolve_verified_binding(binding, card_id, word_key, row_word, row_entry, readers)
    except Refusal as refusal:
        return None, f"refusal:{refusal}"
    except Exception as exc:
        return None, f"error:{type(exc).__name__}:{exc}"


def resolve_word_binding_context(
    row: dict[str, Any],
    resolved_binding: dict[str, Any] | None,
    a1_homonyms: dict[str, dict[str, Any]],
    homonym_decisions: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Combine a word row, an optional verified binding, and pilot homonym maps for `build` and `decide`."""
    card_id = row["card_id"]
    word_key = row.get("word_id") or card_id
    effective_entry = resolved_binding["effective_entry"] if resolved_binding is not None else row.get("entry")
    lemma_text = resolved_binding["lemma_text"] if resolved_binding is not None else row["word"]
    word_id = row.get("word_id")
    homonym = a1_homonyms.get(word_id) if word_id else None
    h_decisions = homonym_decisions if (homonym is None and word_id in homonym_decisions) else None
    if resolved_binding is not None:
        if resolved_binding["homonym"] is not None:
            homonym = resolved_binding["homonym"]
            h_decisions = None
        elif resolved_binding["h_decisions"] is not None:
            h_decisions = resolved_binding["h_decisions"]
    return {
        "card_id": card_id,
        "word_key": word_key,
        "effective_entry": effective_entry,
        "lemma_text": lemma_text,
        "homonym": homonym,
        "h_decisions": h_decisions,
    }


_COMPILE_CARD_ATTRS = (
    "entry_forms",
    "lemma_entries",
    "ulif_entries",
    "ulif_forms",
    "stress",
    "sum20_official",
    "sum20_mirror",
    "vts",
)
_VERB_COMPILE_ATTRS = ("anna_pairs",)


def _word_compile_inputs(
    row: dict[str, Any],
    resolved_binding: dict[str, Any] | None,
    a1_homonyms: dict[str, dict[str, Any]],
    homonym_decisions: dict[str, dict[str, Any]],
    readers: Any = None,
    *,
    entry_override: int | None = None,
) -> tuple[dict[str, Any] | None, str | None, dict[str, Any] | None, dict[str, dict[str, Any]] | None]:
    """Build `(selection, display_word, homonym, h_decisions)` identically for `build_course` and `decide`."""
    ctx = resolve_word_binding_context(row, resolved_binding, a1_homonyms, homonym_decisions)
    effective_entry = ctx["effective_entry"] if ctx["effective_entry"] is not None else entry_override
    if effective_entry is None:
        return None, None, ctx["homonym"], ctx["h_decisions"]
    display_word = str(ctx["lemma_text"])
    lemma_text = _vesum_entry_lemma(display_word, int(effective_entry), readers)
    if row.get("stressed"):
        ctx["h_decisions"] = _stressed_row_ulif(row, resolved_binding, ctx, lemma_text, readers)
    entry_payload: dict[str, Any] = {"entry_id": int(effective_entry), "source": "vesum"}
    if resolved_binding is not None and resolved_binding["bound_entry"] is not None:
        entry_payload["decided_by"] = resolved_binding["decided_by"]
    selection = {
        "word_id": ctx["word_key"],
        "card_id": ctx["card_id"],
        "text": lemma_text,
        "pos": row.get("pos"),
        "entry": entry_payload,
    }
    if row.get("kind") == "name":
        selection["kind"] = "name"
        bound = resolved_binding or {}
        require(int(effective_entry) in (row.get("entry"), bound.get("bound_entry")), "proper_name_identity_mismatch")
        entry_payload["ulif"] = [u["ulif_entry_id"] for u in bound.get("verified_ulif") or []]
    return selection, display_word, ctx["homonym"], ctx["h_decisions"]


def _stressed_row_ulif(
    row: dict[str, Any], resolved_binding: dict[str, Any] | None, ctx: dict[str, Any], lemma: str, readers: Any
) -> dict[str, dict[str, Any]] | None:
    """The ULIF entry of a row that the word list tells apart by its stress (о́рган and орга́н, one VESUM entry).

    A binding must name the entry of that stress. Without one the single ULIF entry with this headword is taken.
    """
    stressed = str(row["stressed"])
    bound = (resolved_binding or {}).get("verified_ulif") or []
    if bound:
        require(all(u.get("headword") == stressed for u in bound), f"row_stress_not_of_bound_ulif_entry:{stressed}")
        h_decisions: dict[str, dict[str, Any]] | None = ctx["h_decisions"]
        return h_decisions
    fits = [e for e in readers.ulif_entries(lemma) if e.get("status") == "ok" and e.get("headword") == stressed]
    require(len(fits) == 1, f"row_stress_not_in_ulif:{stressed}")
    pick = {"ulif_entry_id": fits[0]["id"], "sense_gloss": fits[0]["gloss"], "headword": stressed}
    return {ctx["word_key"]: {**pick, "decided_by": f"{WORDS_FILE} stressed {stressed}"}}


def make_aux_loader(readers: Any) -> Any:
    """Return a lazy `AuxForms` loader that caches both success and failure as `Refusal`."""
    aux: Any = None
    aux_checked = False
    aux_error: str | None = None

    def get_aux() -> Any:
        nonlocal aux, aux_checked, aux_error
        if not aux_checked:
            aux_checked = True
            try:
                aux = AuxForms(readers)
            except Exception as exc:  # isolated so non-verb words still compile
                aux_error = f"{type(exc).__name__}:{exc}"
        if aux is None:
            raise Refusal(f"aux_unavailable:{aux_error or 'unknown'}")
        return aux

    return get_aux


def _entry_is_verb(readers: Any, entry_id: int, lemma: str) -> bool:
    """Decide from the compiled VESUM entry whether `compile_card` needs `AuxForms`."""
    if not hasattr(readers, "entry_forms"):
        return False
    forms = readers.entry_forms(entry_id)
    if not forms:
        return False
    from . import compiler

    try:
        cite = compiler.citation(forms, lemma)
    except Refusal:
        return False
    return compiler.teaching_pos(cite["tags"]) == "verb"


def compile_word_card(
    readers: Any,
    row: dict[str, Any],
    resolved_binding: dict[str, Any] | None,
    a1_homonyms: dict[str, dict[str, Any]],
    homonym_decisions: dict[str, dict[str, Any]],
    *,
    entry_override: int | None = None,
    selection_ids: dict[str, str] | None = None,
    get_aux: Any = None,
    compile_fn: Any = None,
) -> dict[str, Any] | None:
    """Compile one word card through the single shared path used by both `build_course` and `decide`."""
    selection, display_word, homonym, h_decisions = _word_compile_inputs(
        row,
        resolved_binding,
        a1_homonyms,
        homonym_decisions,
        readers,
        entry_override=entry_override,
    )
    if selection is None:
        return None
    using_default = compile_fn is None
    if compile_fn is None:
        from .compiler import compile_card

        compile_fn = compile_card
    effective_entry = int(selection["entry"]["entry_id"])
    lemma = str(selection["text"])
    want_aux = using_default and get_aux is not None and _entry_is_verb(readers, effective_entry, lemma)
    card_aux = get_aux() if want_aux else None
    record: dict[str, Any] = compile_fn(
        selection,
        readers,
        card_aux,
        selection_ids or {},
        h_decisions,
        homonym,
        None,
    )
    if (
        display_word is not None
        and display_word != record.get("headword")
        and normalize_key(display_word) == normalize_key(str(record.get("headword") or ""))
    ):
        record["headword"] = display_word
    return record


def resolve_bound_sense_block(
    readers: Any,
    word_row: dict[str, Any],
    entry: int,
    *,
    resolved_binding: dict[str, Any] | None = None,
    a1_homonyms: dict[str, dict[str, Any]] | None = None,
    homonym_decisions: dict[str, dict[str, Any]] | None = None,
    get_aux: Any = None,
) -> tuple[dict[str, Any] | None, str | None]:
    """Resolve one word's dictionary senses, meaning-form link, and teaching POS through the `build_course` path."""
    if not all(hasattr(readers, attr) for attr in ("sum20_official", "sum20_mirror", "vts")):
        return None, None
    from . import compiler
    from .decisions import two_family_decided
    from .paradigm import StressContext, tag_parts, verb_aspect

    selection, _display_word, homonym, h_decisions = _word_compile_inputs(
        word_row,
        resolved_binding,
        a1_homonyms or {},
        homonym_decisions or {},
        readers,
        entry_override=entry,
    )
    if selection is None:
        return None, None
    effective_entry = int(selection["entry"]["entry_id"])
    lemma = str(selection["text"])
    forms = readers.entry_forms(effective_entry) if hasattr(readers, "entry_forms") else []
    cite: dict[str, Any] | None = None
    if forms:
        try:
            cite = compiler.citation(forms, lemma)
        except Refusal:
            cite = None
    cite_parts = tag_parts(cite["tags"]) if cite is not None else []
    teaching = compiler.teaching_pos(cite["tags"]) if cite is not None else str(word_row.get("pos") or "noun")
    if (
        (cite is not None or selection.get("kind") == "name")
        and all(hasattr(readers, attr) for attr in _COMPILE_CARD_ATTRS)
        and (teaching != "verb" or all(hasattr(readers, attr) for attr in _VERB_COMPILE_ATTRS))
    ):
        aux_loader = get_aux if get_aux is not None else make_aux_loader(readers)
        record = compile_word_card(
            readers,
            word_row,
            resolved_binding,
            a1_homonyms or {},
            homonym_decisions or {},
            entry_override=entry,
            get_aux=aux_loader,
        )
        if record is None:
            return None, teaching
        senses = record.get("senses") or []
        if not senses:
            return None, teaching
        link = meaning_form_link(record["identity"])
        vesum_ids = list(record.get("identity", {}).get("vesum_entry_ids") or [])
        return {
            "state": "bound",
            "senses": senses,
            "header": record.get("dictionary_header"),
            "grammar": record.get("grammar"),
            "dictionary": (record.get("identity") or {}).get("dictionary"),
            "meaning_form_link_sha256": link,
            "vesum_entry_ids": vesum_ids,
        }, teaching

    hold_identity = False
    is_biaspectual = False
    if cite is not None and hasattr(readers, "lemma_entries") and hasattr(readers, "entry_forms"):
        stored = cite_parts[0]
        entries = compiler.clean_entries(readers, lemma, stored)
        link_decided = bool(
            resolved_binding is not None
            and resolved_binding.get("bound_entry") is not None
            and two_family_decided(resolved_binding.get("decided_by"))
        )
        if teaching == "verb":
            aspects = {verb_aspect(compiler.citation(readers.entry_forms(e), lemma)["tags"]): e for e in entries}
            biaspectual_ulif = (
                [
                    e
                    for e in readers.ulif_entries(lemma)
                    if e["label"].startswith("дієслово") and compiler._aspect_label(e["label"]) == {"imperf", "perf"}
                ]
                if hasattr(readers, "ulif_entries")
                else []
            )
            if len(entries) == 2 and set(aspects) == {"imperf", "perf"} and len(biaspectual_ulif) == 1:
                is_biaspectual = True
            else:
                hold_identity = len(entries) > 1 and not link_decided
        else:
            hold_identity = len(entries) > 1 and not link_decided

    aspect = verb_aspect(cite["tags"]) if (teaching == "verb" and cite is not None) else None
    decision = (h_decisions or {}).get(selection["word_id"])
    binding: dict[str, Any] = {"state": "unresolved:ulif_entry_missing", "decided_by": None, "candidates": []}
    head_readings: list[str] = []
    try:
        if homonym is not None:
            require(decision is None, f"homonym_card_unsupported:{selection['word_id']}")
            if hasattr(readers, "ulif_entries"):
                if homonym["ulif"]:
                    binding = compiler.decided_ulif_binding(
                        readers, lemma, teaching, homonym["ulif"], homonym["decided_by"]
                    )
                elif homonym.get("a1_view") and cite is not None:
                    auto = compiler.ulif_binding(readers, lemma, teaching, aspect, None, cite["tags"])
                    binding = (
                        auto
                        if auto["state"] == "bound"
                        else compiler.decided_ulif_binding(readers, lemma, teaching, [], homonym["decided_by"])
                    )
                else:
                    binding = compiler.decided_ulif_binding(readers, lemma, teaching, [], homonym["decided_by"])
        elif cite is not None and hasattr(readers, "ulif_entries"):
            binding = compiler.ulif_binding(readers, lemma, teaching, aspect, decision, cite["tags"])
        if cite is not None and hasattr(readers, "stress"):
            stress = StressContext(readers, lemma, binding)
            headword_stress = stress.helper(lemma, cite["tags"])
            head_readings = [r["reading"].lower() for r in headword_stress["readings"]]
        if hold_identity:
            block: dict[str, Any] = {"state": "held_identity", "senses": []}
        elif homonym is not None:
            block, _ = compiler.decided_dictionary_block(
                readers,
                lemma,
                {**homonym["dictionary"], "vesum_entry_id": effective_entry},
                binding,
                teaching=teaching,
                head_readings=head_readings,
                is_plural_only=("ns" in cite_parts),
            )
        else:
            block = compiler.dictionary_block(
                readers,
                lemma,
                teaching,
                head_readings,
                aspect=aspect if not is_biaspectual else None,
                allow_pron=("pron" in cite_parts),
                is_plural_only=("ns" in cite_parts),
                is_feminine=("f" in cite_parts),
            )
    except Refusal:
        return None, teaching
    if block.get("state") == "bound":
        dict_identity = {k: block.get(k) for k in ("source", "id", "sha256", "partition")}
        block = {
            **block,
            "meaning_form_link_sha256": meaning_form_link(
                {
                    "vesum_entry_ids": [effective_entry],
                    "ulif": binding,
                    "dictionary": dict_identity,
                }
            ),
            "vesum_entry_ids": [effective_entry],
        }
    return block, teaching


def _multi_entry_candidates(
    readers: Any,
    row: dict[str, Any],
    a1_homonyms: dict[str, dict[str, Any]],
    homonym_decisions: dict[str, dict[str, Any]],
    reserved_ids: set[str],
    minted_ids: dict[tuple[int, str], str],
    *,
    get_aux: Any = None,
    compile_fn: Any = None,
) -> list[dict[str, Any]]:
    """Compute candidate `meaning_form_link_sha256` entries for a `several_dictionary_entries` waiting row."""
    if not hasattr(readers, "analyses"):
        return []
    word = str(row["word"])
    word_key = normalize_key(word)
    try:
        analyses = readers.analyses(word)
    except Exception:
        return []
    entries_by_id: dict[int, str | None] = {}
    for form_row in analyses:
        lemma = str(form_row.get("lemma") or "")
        form_text = str(form_row.get("form") or "")
        tags = str(form_row.get("tags") or "")
        if not is_clean(tags) or form_text != lemma or normalize_key(lemma) != word_key:
            continue
        eid = parse_id(form_row.get("entry_id"))
        if eid is None or eid in entries_by_id:
            continue
        entries_by_id[eid] = str(form_row.get("pos") or "") or None
    out: list[dict[str, Any]] = []
    for eid in sorted(entries_by_id):
        cand_pos = entries_by_id[eid]
        try:
            cand_row = multi_entry_word_row(row, eid, readers, reserved_ids, minted_ids)
            cand_pos = cand_row.get("pos") or cand_pos
            record = compile_word_card(
                readers,
                cand_row,
                None,
                a1_homonyms,
                homonym_decisions,
                get_aux=get_aux,
                compile_fn=compile_fn,
            )
            require(record is not None, "compile_word_card_missing_entry")
            assert record is not None
            link_sha = meaning_form_link(record["identity"])
        except Refusal as refusal:
            out.append({"entry": eid, "pos": cand_pos, "reason": f"refusal:{refusal}"})
            continue
        except Exception as exc:  # isolate per-candidate compile failure so waiting build never aborts
            out.append({"entry": eid, "pos": cand_pos, "reason": f"error:{type(exc).__name__}:{exc}"})
            continue
        out.append({"entry": eid, "pos": cand_pos, "meaning_form_link_sha256": link_sha})
    return out


def build_course(
    root: Path,
    readers: Any,
    out_dir: Path,
    *,
    lessons: set[int] | None = None,
    words: list[str] | None = None,
    words_path: Path | None = None,
    decisions_dir: Path | None = None,
    compile_fn: Any = None,
    admit_fn: Any = None,
) -> dict[str, Any]:
    """Compile every selected A1 word independently and write `cards.jsonl`, `waiting.jsonl`,
    `summary.json`, and `index.html` into `out_dir`."""
    using_default_compiler = compile_fn is None
    if compile_fn is None:
        from .compiler import compile_card

        compile_fn = compile_card
    w_path = words_path or (root / WORDS_FILE)
    if not w_path.exists():
        raise Refusal(f"words_list_missing:{w_path}")
    words_doc = json.loads(w_path.read_text())
    all_rows: list[dict[str, Any]] = words_doc["rows"]
    all_by_id = {row["card_id"]: row for row in all_rows}
    selected_raw = filter_words(all_rows, lessons=lessons, words=words)

    d_dir = decisions_dir or (root / DECISIONS_DIR)
    decisions_by_card, decision_files = load_decisions(d_dir)
    bindings_by_card = load_bindings(d_dir)
    homonym_decisions, a1_homonyms = load_pilot_homonyms(root)

    # Resolve verified bindings once so bindings that name another row's headword entry (e.g.
    # `хочеш` -> `хотіти`) link to that headword card like `form_of` instead of compiling a duplicate
    # card, or wait with `binding_headword_missing` when the headword has no row in the word list.
    resolved_bindings: dict[str, tuple[dict[str, Any] | None, str | None]] = {}
    for row in all_rows:
        if row.get("form_of"):
            continue
        cid = row["card_id"]
        binding = bindings_by_card.get(cid)
        if binding is None:
            continue
        word_key = row.get("word_id") or cid
        resolved_bindings[cid] = _resolve_verified_binding_isolated(
            binding, cid, word_key, row["word"], row.get("entry"), readers
        )

    # An entry belongs to the row whose own entry it is. A row that only a binding leads there takes the
    # place when no such row exists, whatever the order of the list (`сім'я` 359285 bound to 359284).
    head_by_key_entry: dict[tuple[str, int], dict[str, Any]] = {}
    heads_by_key: dict[str, list[dict[str, Any]]] = {}
    stressed_heads: dict[tuple[str, int, str], dict[str, Any]] = {}
    bound_heads: list[tuple[tuple[str, int], dict[str, Any]]] = []
    for row in all_rows:
        if row.get("form_of"):
            continue
        rkey = normalize_key(row["word"])
        heads_by_key.setdefault(rkey, []).append(row)
        own_entry = parse_id(row.get("entry"))
        res_b = resolved_bindings.get(row["card_id"], (None, None))[0]
        bound_to = res_b["bound_entry"] if res_b is not None else None
        if own_entry is not None and bound_to in (None, own_entry):
            head_by_key_entry.setdefault((rkey, own_entry), row)
            if row.get("stressed"):
                stressed_heads[(rkey, own_entry, row["stressed"])] = row
        elif res_b is not None and bound_to is not None and normalize_key(res_b["lemma_text"]) == rkey:
            bound_heads.append(((rkey, int(bound_to)), row))
    for head_key, row in bound_heads:
        head_by_key_entry.setdefault(head_key, row)

    bound_form_target: dict[str, dict[str, Any]] = {}
    bound_headword_missing: set[str] = set()
    for row in all_rows:
        if row.get("form_of"):
            continue
        cid = row["card_id"]
        res_b = resolved_bindings.get(cid, (None, None))[0]
        if res_b is None or res_b["bound_entry"] is None:
            continue
        bound_eid = int(res_b["bound_entry"])
        lemma_key = normalize_key(res_b["lemma_text"])
        row_key = normalize_key(row["word"])
        printed = next((u["headword"] for u in res_b["verified_ulif"] if u.get("headword")), "")
        target = stressed_heads.get((lemma_key, bound_eid, row.get("stressed") or printed))
        target = target or head_by_key_entry.get((lemma_key, bound_eid))
        if target is not None and target["card_id"] == cid:
            target = None
        if lemma_key != row_key:
            if target is None:
                cands = [
                    h
                    for h in heads_by_key.get(lemma_key, [])
                    if h["card_id"] != cid and (h.get("entry") is None or int(h["entry"]) == bound_eid)
                ]
                if len(cands) == 1:
                    target = cands[0]
            if target is not None:
                bound_form_target[cid] = target
            else:
                bound_headword_missing.add(cid)
        elif target is not None:
            bound_form_target[cid] = target

    # Separate headword rows from linked rows (`form_of` and binding-linked forms).
    # Include the headword of every selected linked row whether the filter came from `--lessons`
    # or `--word`, and count each selected linked form once.
    selected_raw_ids = {row["card_id"] for row in selected_raw}
    headword_rows: list[dict[str, Any]] = []
    seen_head_ids: set[str] = set()
    pulled_in_head_ids: set[str] = set()
    broken_form_rows: list[tuple[dict[str, Any], str]] = []
    linked_rows_by_head: dict[str, list[tuple[dict[str, Any], int | None, str]]] = {}
    seen_linked_ids: set[str] = set()
    for row in selected_raw:
        cid = row["card_id"]
        target_row: dict[str, Any] | None = None
        linked_entry: int | None = None
        missing_reason = "form_target_missing"
        if row.get("form_of"):
            raw_target = all_by_id.get(str(row["form_of"]))
            if raw_target is None or raw_target.get("form_of"):
                broken_form_rows.append((row, "form_target_missing"))
                continue
            target_row = bound_form_target.get(raw_target["card_id"], raw_target)
            linked_entry = parse_id(row.get("entry"))
        elif cid in bound_form_target:
            target_row = bound_form_target[cid]
            res_b = resolved_bindings.get(cid, (None, None))[0]
            linked_entry = parse_id(res_b.get("bound_entry")) if res_b is not None else parse_id(row.get("entry"))
            missing_reason = "binding_headword_missing"

        if target_row is not None:
            target_cid = target_row["card_id"]
            if target_cid not in seen_head_ids:
                headword_rows.append(target_row)
                seen_head_ids.add(target_cid)
                if target_cid not in selected_raw_ids:
                    pulled_in_head_ids.add(target_cid)
            if cid not in seen_linked_ids:
                seen_linked_ids.add(cid)
                linked_rows_by_head.setdefault(target_cid, []).append((row, linked_entry, missing_reason))
            continue

        if cid not in seen_head_ids:
            headword_rows.append(row)
            seen_head_ids.add(cid)

    selected_rows = headword_rows

    # Expand `several_dictionary_entries` rows when verified decisions name explicit VESUM entries
    # for that word (e.g. `коли` 170386 adv and 170387 conj).
    known_card_ids = {row["card_id"] for row in all_rows}
    extra_dec_by_word: dict[str, list[tuple[str, int, dict[str, Any]]]] = {}
    for cid, dec in decisions_by_card.items():
        dec_entry = parse_id(dec.get("entry"))
        dec_word = dec.get("word")
        if cid in known_card_ids or dec_entry is None or not isinstance(dec_word, str) or not dec_word:
            continue
        extra_dec_by_word.setdefault(normalize_key(dec_word), []).append((cid, dec_entry, dec))
    for items in extra_dec_by_word.values():
        items.sort(key=lambda item: (item[1], item[0]))

    occupied_by_word: dict[str, set[int]] = {}
    for row in selected_rows:
        wkey = normalize_key(row["word"])
        r_entry = parse_id(row.get("entry"))
        if r_entry is not None:
            occupied_by_word.setdefault(wkey, set()).add(r_entry)
        res_b = resolved_bindings.get(row["card_id"], (None, None))[0]
        if res_b is not None and res_b.get("effective_entry") is not None:
            occupied_by_word.setdefault(wkey, set()).add(int(res_b["effective_entry"]))

    expanded_rows: list[dict[str, Any]] = []
    fallback_decisions: dict[str, tuple[str, dict[str, Any]]] = {}
    for row in selected_rows:
        old_cid = row["card_id"]
        wkey = normalize_key(row["word"])
        extras = extra_dec_by_word.get(wkey) if row.get("entry") is None else None
        if extras:
            has_saved_binding = old_cid in bindings_by_card
            res_b = resolved_bindings.get(old_cid, (None, None))[0] if has_saved_binding else None
            bound_entry = (
                int(res_b["effective_entry"])
                if res_b is not None and res_b.get("effective_entry") is not None
                else None
            )
            expanded_by_entry: dict[int, str] = {}
            word_occupied = occupied_by_word.setdefault(wkey, set())
            added_extras: list[dict[str, Any]] = []
            if has_saved_binding:
                expanded_rows.append(row)
                if bound_entry is not None:
                    expanded_by_entry[bound_entry] = old_cid
                    word_occupied.add(bound_entry)
                    if (
                        old_cid not in decisions_by_card
                        and res_b is not None
                        and normalize_key(res_b["lemma_text"]) == wkey
                    ):
                        matching_extras = [(cid, dec) for cid, dec_entry, dec in extras if dec_entry == bound_entry]
                        if len(matching_extras) == 1:
                            fallback_decisions[old_cid] = matching_extras[0]
                        elif len(matching_extras) > 1:
                            fallback_decisions[old_cid] = (
                                matching_extras[0][0],
                                {**matching_extras[0][1], "_conflict": True},
                            )
            for cid, dec_entry, dec in extras:
                if dec_entry in expanded_by_entry or dec_entry in word_occupied:
                    continue
                expanded_by_entry[dec_entry] = cid
                word_occupied.add(dec_entry)
                added_extras.append(
                    {
                        "card_id": cid,
                        "word": dec["word"],
                        "pos": dec.get("pos"),
                        "entry": dec_entry,
                        "kind": row.get("kind", "word"),
                        "lesson": row.get("lesson"),
                        "word_id": None,
                        "reason": None,
                    }
                )
            if not has_saved_binding and not added_extras:
                expanded_rows.append(row)
                continue
            expanded_rows.extend(added_extras)
            for linked_row, linked_entry, missing_reason in linked_rows_by_head.pop(old_cid, []):
                if linked_entry is not None and linked_entry in expanded_by_entry:
                    linked_rows_by_head.setdefault(expanded_by_entry[linked_entry], []).append(
                        (linked_row, linked_entry, missing_reason)
                    )
                elif has_saved_binding and bound_entry is None:
                    linked_rows_by_head.setdefault(old_cid, []).append((linked_row, linked_entry, missing_reason))
                else:
                    seen_linked_ids.discard(linked_row["card_id"])
                    broken_form_rows.append((linked_row, missing_reason))
        else:
            expanded_rows.append(row)
    expansion_delta = len(expanded_rows) - len(selected_rows)
    selected_rows = expanded_rows

    linked_forms_by_head: dict[str, list[dict[str, Any]]] = {
        head_cid: [
            {
                "word": lrow["word"],
                "card_id": lrow["card_id"],
                "lesson": lrow.get("lesson"),
            }
            for lrow, _le, _mr in items
        ]
        for head_cid, items in linked_rows_by_head.items()
        if items
    }

    # Map lemma spelling -> card_id across headword rows so aspect partners can cross-link.
    selection_ids: dict[str, str] = {}
    for row in all_rows:
        if not row.get("form_of") and row.get("entry") is not None and row.get("word_id"):
            selection_ids.setdefault(row["word"], row["card_id"])
    for row in all_rows:
        if not row.get("form_of") and row.get("entry") is not None:
            selection_ids.setdefault(row["word"], row["card_id"])
    for row in selected_rows:
        if row.get("entry") is not None:
            selection_ids.setdefault(row["word"], row["card_id"])

    sense_registry = sense_identity.load(root)
    get_aux = make_aux_loader(readers)
    reserved_ids = set(known_card_ids)
    minted_ids: dict[tuple[int, str], str] = {}

    compiled_cards: list[dict[str, Any]] = []
    waiting_rows: list[dict[str, Any]] = []
    lessons_by_card: dict[str, int | None] = {}
    finished_ids: set[str] = set()

    for broken, broken_reason in broken_form_rows:
        lessons_by_card[broken["card_id"]] = broken.get("lesson")
        waiting_rows.append(
            {
                "card_id": broken["card_id"],
                "word": broken["word"],
                "pos": broken.get("pos"),
                "teaching_pos": _waiting_teaching_pos(readers, broken.get("entry"), broken.get("pos")),
                "kind": broken.get("kind", "word"),
                "lesson": broken.get("lesson"),
                "entry": broken.get("entry"),
                "status": "uncompiled",
                "reasons": [broken_reason],
            }
        )

    for row in selected_rows:
        card_id = row["card_id"]
        lesson = row.get("lesson")
        lessons_by_card[card_id] = lesson
        word_key = row.get("word_id") or card_id

        if card_id in bound_headword_missing:
            waiting_rows.append(
                {
                    "card_id": card_id,
                    "word": row["word"],
                    "pos": row.get("pos"),
                    "teaching_pos": _waiting_teaching_pos(readers, None, row.get("pos")),
                    "kind": row.get("kind", "word"),
                    "lesson": lesson,
                    "entry": None,
                    "status": "uncompiled",
                    "reasons": ["binding_headword_missing"],
                }
            )
            continue

        binding = bindings_by_card.get(card_id)
        binding_ignore_reason: str | None = None
        resolved_binding: dict[str, Any] | None = None
        if binding is not None:
            cached = resolved_bindings.get(card_id)
            if cached is not None:
                resolved_binding, binding_ignore_reason = cached
            else:
                resolved_binding, binding_ignore_reason = _resolve_verified_binding_isolated(
                    binding, card_id, word_key, row["word"], row.get("entry"), readers
                )

        word_ctx = resolve_word_binding_context(row, resolved_binding, a1_homonyms, homonym_decisions)
        effective_entry = word_ctx["effective_entry"]

        if effective_entry is None:
            reasons_uncomp = _uncompiled_reasons(row)
            if binding_ignore_reason and binding_ignore_reason not in reasons_uncomp:
                reasons_uncomp.append(binding_ignore_reason)
            waiting_item: dict[str, Any] = {
                "card_id": card_id,
                "word": row["word"],
                "pos": row.get("pos"),
                "teaching_pos": _waiting_teaching_pos(readers, None, row.get("pos")),
                "kind": row.get("kind", "word"),
                "lesson": lesson,
                "entry": None,
                "status": "uncompiled",
                "reasons": reasons_uncomp,
            }
            if row.get("kind") == "phrase":
                waiting_item["stress"] = resolve_phrase_stress(readers, row["word"])
            if "several_dictionary_entries" in reasons_uncomp:
                waiting_item["candidates"] = _multi_entry_candidates(
                    readers,
                    row,
                    a1_homonyms,
                    homonym_decisions,
                    reserved_ids,
                    minted_ids,
                    get_aux=get_aux if using_default_compiler else None,
                    compile_fn=None if using_default_compiler else compile_fn,
                )
            waiting_rows.append(waiting_item)
            continue

        try:
            record = compile_word_card(
                readers,
                row,
                resolved_binding,
                a1_homonyms,
                homonym_decisions,
                selection_ids=selection_ids,
                get_aux=get_aux if using_default_compiler else None,
                compile_fn=None if using_default_compiler else compile_fn,
            )
            require(record is not None, "compile_word_card_missing_entry")
            assert record is not None
            record["meaning_form_link_sha256"] = meaning_form_link(record["identity"])
            for sense in record.get("senses") or []:
                sense["government_sha256"] = core_government_digest(record.get("dictionary_header"), sense)
            record.setdefault("views", {}).setdefault("a1", {"sense_id": None})["lesson"] = lesson
            resolve_cross_references(record, readers)
            sense_identity.attach(sense_registry, record)
            own_forms = {
                f["form"].lower()
                for eid in record.get("identity", {}).get("vesum_entry_ids") or []
                for f in readers.entry_forms(eid)
                if is_clean(f["tags"])
            }
            direct_decision = decisions_by_card.get(card_id)
            if direct_decision is not None:
                card_decision: dict[str, Any] | None = direct_decision
                decision_card_id: str | None = card_id
            elif card_id in fallback_decisions:
                decision_card_id, card_decision = fallback_decisions[card_id]
            else:
                card_decision = None
                decision_card_id = None
            decision_outcome = apply_decision(
                record,
                card_decision,
                readers,
                own_forms,
                admit_fn=admit_fn,
                decision_card_id=decision_card_id,
            )
            is_finished, reasons = evaluate_card(record, decision_outcome)
            if binding_ignore_reason and binding_ignore_reason not in reasons:
                is_finished = False
                reasons.append(binding_ignore_reason)
        except Refusal as refusal:
            ref_reasons = [f"refusal:{refusal}"]
            if binding_ignore_reason and binding_ignore_reason not in ref_reasons:
                ref_reasons.append(binding_ignore_reason)
            waiting_rows.append(
                {
                    "card_id": card_id,
                    "word": row["word"],
                    "pos": row.get("pos"),
                    "teaching_pos": _waiting_teaching_pos(readers, int(effective_entry), row.get("pos")),
                    "kind": row.get("kind", "word"),
                    "lesson": lesson,
                    "entry": int(effective_entry),
                    "status": "refused",
                    "reasons": ref_reasons,
                }
            )
            continue
        except Exception as exc:  # isolate per-word compiler, cross-ref, and decision failures
            waiting_rows.append(
                {
                    "card_id": card_id,
                    "word": row["word"],
                    "pos": row.get("pos"),
                    "teaching_pos": _waiting_teaching_pos(readers, int(effective_entry), row.get("pos")),
                    "kind": row.get("kind", "word"),
                    "lesson": lesson,
                    "entry": int(effective_entry),
                    "status": "error",
                    "reasons": [f"error:{type(exc).__name__}:{exc}"],
                }
            )
            continue

        compiled_cards.append(record)
        if is_finished:
            finished_ids.add(card_id)
        else:
            waiting_rows.append(
                {
                    "card_id": card_id,
                    "word": record["headword"],
                    "pos": record["grammar"]["pos"],
                    "teaching_pos": record["grammar"]["pos"],
                    "kind": row.get("kind", "word"),
                    "lesson": lesson,
                    "entry": int(effective_entry),
                    "status": record["publication"]["status"],
                    "reasons": reasons,
                }
            )

    reason_counts: Counter[str] = Counter()
    for item in waiting_rows:
        for reason in item["reasons"]:
            reason_counts[reason] += 1

    waiting_ids = {w["card_id"] for w in waiting_rows}
    compiled_ids = {c["card_id"] for c in compiled_cards}
    page_card_ids = compiled_ids | waiting_ids
    require(set(linked_forms_by_head) <= page_card_ids, "build_linked_forms_orphan_headword")
    linked_forms_count = sum(len(items) for items in linked_forms_by_head.values())
    selected_rows_count = len(selected_raw) + len(pulled_in_head_ids) + expansion_delta
    uncompiled_waiting_count = sum(1 for w in waiting_rows if w["card_id"] not in compiled_ids)
    require(not (finished_ids & waiting_ids), "build_card_both_finished_and_waiting")
    require(linked_forms_count == len(seen_linked_ids), "build_linked_forms_count_mismatch")
    require(
        len(finished_ids) + linked_forms_count + len(waiting_rows) == selected_rows_count
        and len(compiled_cards) + linked_forms_count + uncompiled_waiting_count == selected_rows_count,
        f"build_row_count_mismatch:{len(finished_ids)}+{linked_forms_count}+{len(waiting_rows)}!={selected_rows_count}",
    )
    summary: dict[str, Any] = {
        "schema": SUMMARY_SCHEMA,
        "selected_rows": selected_rows_count,
        "total": len(selected_rows) + len(broken_form_rows),
        "compiled": len(compiled_cards),
        "finished": len(finished_ids),
        "waiting": len(waiting_rows),
        "linked_forms": linked_forms_count,
        "reasons": dict(sorted(reason_counts.items(), key=lambda kv: (-kv[1], kv[0]))),
        "pins": readers.pins(),
        "decisions": {
            "files": decision_files,
            "cards": len(decisions_by_card),
            "bindings": len(bindings_by_card),
        },
        "filters": {
            "lessons": sorted(lessons) if lessons is not None else None,
            "words": list(words or []),
        },
    }

    atomic_write(out_dir / "cards.jsonl", b"".join(canonical(c) + b"\n" for c in compiled_cards))
    atomic_write(out_dir / "waiting.jsonl", b"".join(canonical(w) + b"\n" for w in waiting_rows))
    atomic_write(out_dir / "summary.json", (json.dumps(summary, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    html = render_browse_page(
        compiled_cards,
        waiting_rows,
        summary,
        lessons=lessons_by_card,
        finished_ids=finished_ids,
        plan_order=parse_plan_word_order(root),
        linked_forms=linked_forms_by_head,
    )
    atomic_write(out_dir / "index.html", html.encode("utf-8"))
    return summary
