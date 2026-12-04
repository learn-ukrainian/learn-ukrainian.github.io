"""Compile the frozen A1 v5 pilot into canonical `word-card.v2` records.

Mechanical facts (identity, POS, slot order, forms, stress, dictionary partition, passage
type, offsets) come from read-only source readers. Editorial choices (sense, gloss, example)
come only from the fresh decisions file. Contract: docs/atlas/word-cards/certification-spec-v5.md.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Iterable
from pathlib import Path
from typing import Any, Protocol

ROOT = Path(__file__).resolve().parents[3]
PILOT = "registry/atlas/a1-v5/pilot.json"
DECISIONS = "registry/atlas/a1-v5/decisions.json"
RECORDS = "registry/atlas/a1-v5/records.jsonl"
LEDGER = "registry/atlas/a1-v5/ledger.jsonl"
RECEIPT = "registry/atlas/a1-v5/receipt.json"

RECORD_SCHEMA = "word-card.v2"
DISPOSITION_SCHEMA = "a1-disposition-evidence.v1"
LEDGER_SCHEMA = "a1-word-record.v1"
ACUTE = "́"
VOWELS = frozenset("аеєиіїоуюяАЕЄИІЇОУЮЯ")
WORD = re.compile(r"[А-Яа-яЄєІіЇїҐґ'ʼ’]+(?:-[А-Яа-яЄєІіЇїҐґ'ʼ’]+)*")
CASES = (("v_naz", "називний"), ("v_rod", "родовий"), ("v_dav", "давальний"), ("v_zna", "знахідний"),
         ("v_oru", "орудний"), ("v_mis", "місцевий"), ("v_kly", "кличний"))
PERSONS = (("s1", "я"), ("s2", "ти"), ("s3", "він / вона / воно"), ("p1", "ми"), ("p2", "ви"), ("p3", "вони"))
COLUMN_LABELS = {"s": "Однина", "p": "Множина", "m": "Чоловічий", "f": "Жіночий", "n": "Середній",
                 "x": "Форма", "refl": "Обидва числа", "futr": "Простий майбутній час",
                 "pres": "Теперішній час", "form": "Written spelling"}
POS_LABELS = {"noun": "іменник", "pron": "займенник", "adj": "прикметник", "numr": "числівник",
              "verb": "дієслово", "prep": "прийменник", "conj": "сполучник", "adv": "прислівник",
              "part": "частка", "intj": "вигук", "name": "власне ім’я", "expression": "вислів"}
# Design §2: optional A1 slots by teaching POS; every other applicable slot is required.
OPTIONAL_SLOTS = {"noun": {"v_kly"}, "pron": {"v_kly"}, "adj": {"v_kly"}, "numr": {"v_kly"}}
# VESUM marks outside the A1 teaching paradigm; such forms are kept as withheld variants.
WITHHELD_TAGS = ("arch", "subst", "short", "long", "alt", "rare", "bad", "slang", "vulg", "coll")
NAME_TAGS = ("fname", "lname", "patr")
GENDERS = ("m", "f", "n")
MISSING_ATLAS_FIELDS = (
    "route_correspondence", "ipa", "audio_disposition", "full_definitions_and_source_partitions",
    "additional_translations", "example_translations", "register_and_constructions", "word_families",
    "aspect_partners", "verbal_derivatives", "expression_components", "homonyms", "paronyms", "synonyms",
    "antonyms", "collocations", "idioms", "proverbs", "etymology", "orthography", "form_notes", "style",
    "heritage", "soviet_colonization_context", "historical_contrasts", "other_attestations", "wikimedia",
    "other_references", "search", "availability", "practice")
TASK_OPENER = re.compile(r"^\s*(?:\d+\s*[.)]\s|Завдання|Вправа|[•▪●■◆►]\s)")
GAP = re.compile(r"_{2,}|\.{4,}|\(\s*\)|\[\s*\]")
PUPIL_LEMMAS = frozenset({"ти", "ви", "твій", "ваш"})
EXCLUDED_PASSAGES = ("heading", "rule_table", "task", "exercise_gap", "pupil_prompt")


class Refusal(ValueError):
    """A fail-closed refusal with a typed reason."""


def require(condition: object, reason: str) -> None:
    if not condition:
        raise Refusal(reason)


def canonical(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def digest(value: Any) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def text_sha256(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def syllables(word: str) -> int:
    return sum(1 for char in word if char in VOWELS)


class Readers(Protocol):
    """Read-only source access. `SourceReaders` binds the Sources and VESUM stores."""

    def pins(self) -> dict[str, Any]: ...
    def entry_forms(self, entry_id: int) -> list[dict[str, Any]]: ...
    def analyses(self, form: str) -> list[dict[str, Any]]: ...
    def stress(self, form: str, tags: str | None, lemma: str | None) -> dict[str, Any]: ...
    def mirror_article(self, article_id: int) -> dict[str, Any]: ...
    def mirror_lookup(self, key: str) -> list[int]: ...
    def chunk(self, table: str, row_id: int) -> dict[str, Any]: ...
    def ordered_rows(self, table: str, source_file: str, *, work_id: str | None = None,
                     first_chunk: str | None = None, last_chunk: str | None = None) -> list[list[Any]]: ...
    def puls(self, word: str) -> list[dict[str, Any]]: ...


# ---------------------------------------------------------------- identity and grammar


def tag_parts(tags: str) -> list[str]:
    return tags.split(":")


def teaching_pos(tags: str) -> str:
    """Design §3: nominal and adjectival `pron` readings teach as pronouns; names route by subtype."""
    parts = tag_parts(tags)
    if "prop" in parts and any(tag in parts for tag in NAME_TAGS):
        return "name"
    if parts[0] in ("noun", "adj") and "pron" in parts:
        return "pron"
    return parts[0]


def citation_form(forms: list[dict[str, Any]], lemma: str) -> dict[str, Any]:
    usable = [form for form in forms if form["form"] == lemma and not withheld_tag(form["tags"])]
    require(usable, "vesum_citation_form_missing")
    return usable[0]


def withheld_tag(tags: str) -> str | None:
    parts = tag_parts(tags)
    return next((tag for tag in WITHHELD_TAGS if tag in parts), None)


def grammar(forms: list[dict[str, Any]], lemma: str) -> dict[str, Any]:
    """Teaching grammar from the full VESUM analysis of the citation form, never the inventory bucket."""
    citation = citation_form(forms, lemma)
    parts = tag_parts(citation["tags"])
    pos = teaching_pos(citation["tags"])
    features = [tag for tag in parts[1:] if tag not in ("v_naz", "inf", "pron")]
    return {"pos": pos, "label": POS_LABELS[pos], "stored_pos": parts[0], "features": features,
            "vesum": vesum_ref(citation)}


def vesum_ref(form: dict[str, Any]) -> list[Any]:
    return [form["id"], form["entry_id"], form["form"], form["lemma"], form["pos"], form["tags"]]


def allocation(selection: dict[str, Any], forms: list[dict[str, Any]]) -> dict[str, Any]:
    """Ledger allocation from the frozen identity registry and the VESUM proper-name subtype."""
    if selection["status"] == "held":
        reason = {"ambiguous_mapping": "stable_lexeme_correspondence_unresolved",
                  "unsupported_formula": "attested_course_formula"}.get(selection["reason"])
        require(reason, "selection_hold_reason_unknown:" + selection["reason"])
        return {"disposition": "held" if selection["reason"] == "ambiguous_mapping" else "expression",
                "reason": reason}
    require(selection["status"] == "selected" and selection.get("card_id"), "selection_not_allocated")
    require(forms, "vesum_entry_missing")
    pos = teaching_pos(citation_form(forms, selection["text"])["tags"])
    if pos == "name":
        subtype = next(tag for tag in NAME_TAGS if tag in tag_parts(forms[0]["tags"]))
        return {"disposition": "lesson_context", "reason": "vesum_prop_" + subtype}
    return {"card_id": selection["card_id"]}


# ---------------------------------------------------------------- forms and stress


def stress_helper(form: str, tags: str | None, lemma: str | None, readers: Readers) -> dict[str, Any]:
    """Design §2: a monosyllable carries no mark; a polysyllable gets one source-backed mark or pending."""
    if syllables(form) <= 1:
        return {"state": "none", "reason": "one_syllable_or_vowelless", "readings": []}
    result = readers.stress(form.lower(), tags, lemma)
    if result["state"] != "marked":
        return {"state": "pending", "reason": result.get("reason") or "no_source_reading", "readings": []}
    readings = [{"reading": transfer_marks(item["reading"], form), "evidence": item["evidence"]}
                for item in result["readings"]]
    return {"state": "marked", "reason": result.get("reason"), "readings": readings}


def transfer_marks(marked: str, plain: str) -> str:
    """Apply the acute positions of a lower-case source reading to the displayed spelling."""
    bare = marked.replace(ACUTE, "")
    require(bare == plain.lower(), "stress_reading_base_mismatch")
    out, index = [], 0
    for char in marked:
        if char == ACUTE:
            out.append(ACUTE)
            continue
        out.append(plain[index])
        index += 1
    return "".join(out)


def layout(tags: str) -> tuple[str, str] | None:
    """Return the (slot, column) key of a VESUM form in the A1 table, or None when not displayed."""
    parts = tag_parts(tags)
    stored = parts[0]
    if stored == "verb":
        tense = "futr" if "futr" in parts else "pres" if "pres" in parts else None
        if tense is None:
            return None
        number = "s" if "s" in parts else "p"
        person = next(tag for tag in ("1", "2", "3") if tag in parts)
        return number + person, tense
    case = next((tag for tag in parts if tag.startswith("v_")), None)
    if case is None:
        return ("inv", "form")
    if stored in ("adj", "numr"):
        return case, next(tag for tag in (*GENDERS, "p") if tag in parts)
    if "refl" in parts:
        return case, "refl"
    if "p" in parts:
        return case, "p"
    if "s" in parts:
        return case, "s"
    if any(tag in parts for tag in ("int", "rel", "neg", "def", "gen")):
        return case, "x"
    # Ukrainian distinguishes gender only in the singular.
    return case, "s" if any(tag in parts for tag in GENDERS) else "x"


def condition(form: dict[str, Any]) -> str | None:
    parts = tag_parts(form["tags"])
    if "ranim" in parts:
        return "with animate nouns"
    if "rinanim" in parts:
        return "with inanimate nouns"
    return None


HEAD_END = re.compile(r"займ\.|числ\.|спол\.|прийм\.,|\b[чжс]\.|\s1\.\s")


def sum20_head_genitives(article: dict[str, Any], partition: str, sense_start: int) -> dict[str, dict[str, Any]]:
    """Typed СУМ-20 headword witnesses for the genitive slot (design §3, used only on a ULIF miss).

    In a СУМ-20 noun or pronoun head the first full form after the headword is the genitive
    singular; a «(з прийм. …)» group gives its after-preposition forms. Phraseology and sense
    text are never read. A spelling with two different marked readings is not used.
    """
    text = article["text"]
    start = text.find(partition.split(" / ")[0])
    if start < 0:
        return {}
    match = HEAD_END.search(text, start + len(partition), sense_start)
    end = match.start() if match else sense_start
    paren = re.search(r"\(з прийм\.[^)]*\)", text[start:end])
    found: dict[str, list[dict[str, Any]]] = {}
    genitive_seen = False
    for token in re.finditer(r"[А-Яа-яЄєІіЇїҐґ'ʼ’́]+", text[start:end]):
        word = token.group()
        if word.count(ACUTE) != 1 or not word[0].islower():
            continue
        in_paren = bool(paren and paren.start() <= token.start() < paren.end())
        if not in_paren and genitive_seen:
            continue
        genitive_seen = genitive_seen or not in_paren
        found.setdefault(word.replace(ACUTE, ""), []).append(
            {"reading": word, "evidence": [["sum20_mirror_head", article["id"], article["sha256"],
                                            [start + token.start(), start + token.end()]]]})
    return {bare: items[0] for bare, items in found.items() if len({item["reading"] for item in items}) == 1}


def build_forms(forms: list[dict[str, Any]], pos: str, readers: Readers,
                head_genitives: dict[str, dict[str, Any]] | None = None) -> dict[str, Any]:
    """Labelled slot table (design §2) with one helper per form; never a flat list."""
    cells: dict[tuple[str, str], list[dict[str, Any]]] = {}
    withheld = []
    for form in forms:
        key = layout(form["tags"])
        if key is None:
            continue
        tag = withheld_tag(form["tags"])
        if tag:
            withheld.append({"plain": form["form"], "slot": key[0], "column": key[1],
                             "disposition": "withheld", "reason": "vesum_" + tag, "vesum": vesum_ref(form)})
            continue
        bucket = cells.setdefault(key, [])
        if any(item["plain"] == form["form"] for item in bucket):
            continue
        stress = stress_helper(form["form"], form["tags"], form["lemma"], readers)
        witness = (head_genitives or {}).get(form["form"])
        if stress["state"] == "pending" and key[0] == "v_rod" and witness and tag_parts(form["tags"])[0] == "noun":
            stress = {"state": "marked", "reason": "ulif_miss_sum20_head",
                      "readings": [{"reading": transfer_marks(witness["reading"], form["form"]),
                                    "evidence": witness["evidence"]}]}
        bucket.append({"plain": form["form"], "condition": condition(form), "variant": False,
                       "vesum": vesum_ref(form), "stress": stress})
    for bucket in cells.values():
        # A third-person н- form beside its bare sibling in one slot is the after-preposition form
        # (його / нього); a slot holding only н- forms (ним, нім) carries no such label.
        bare = [item for item in bucket if not item["plain"].startswith("н")]
        for item in bucket:
            parts = tag_parts(item["vesum"][5])
            if bare and item["plain"].startswith("н") and "pers" in parts and "3" in parts:
                item["condition"] = "after a preposition"
        unconditioned = [item for item in bucket if item["condition"] is None]
        for item in unconditioned[1:]:
            item["variant"] = True
    if not cells:
        return {"status": "no_inflection_slots", "columns": [], "rows": [], "other_variants": withheld}
    columns = [key for key in ("s", *GENDERS, "p", "x", "refl", "futr", "pres", "form")
               if any(column == key for _, column in cells)]
    if any(slot.startswith("v_") for slot, _ in cells):
        slots = list(CASES)
    elif any(slot in dict(PERSONS) for slot, _ in cells):
        slots = list(PERSONS)
    else:
        slots = [("inv", "Invariable")]
    optional = OPTIONAL_SLOTS.get(pos, set())
    rows = []
    for slot, label in slots:
        row_cells = []
        for column in columns:
            items = cells.get((slot, column))
            # A pronoun or numeral paradigm lacking a slot is structurally absent; elsewhere it is a gap.
            state = "attested" if items else "absent" if pos in ("pron", "numr") else "missing"
            row_cells.append({"column": column, "state": state, "required": slot not in optional,
                              "forms": items or []})
        rows.append({"slot": slot, "label": label, "cells": row_cells})
    return {"status": "declines_or_conjugates" if slots != [("inv", "Invariable")] else "invariable",
            "columns": [{"key": key, "label": COLUMN_LABELS[key]} for key in columns],
            "rows": rows, "other_variants": withheld}


def required_pending(forms: dict[str, Any]) -> list[list[str]]:
    return [[row["slot"], cell["column"]] for row in forms["rows"] for cell in row["cells"]
            if cell["required"] and cell["state"] == "attested"
            and any(item["stress"]["state"] == "pending" for item in cell["forms"])]


def required_missing(forms: dict[str, Any]) -> list[list[str]]:
    return [[row["slot"], cell["column"]] for row in forms["rows"] for cell in row["cells"]
            if cell["required"] and cell["state"] == "missing"]


# ---------------------------------------------------------------- passages


def lines_with_offsets(text: str) -> Iterable[tuple[int, int, str]]:
    start = 0
    for line in text.split("\n"):
        yield start, start + len(line), line
        start += len(line) + 1


def speech_spans(text: str) -> list[tuple[int, int]]:
    """Character speech introduced by a dialogue dash, closed by the next dash or a proven line break."""
    spans: list[tuple[int, int]] = []
    marks = [match.start() for match in re.finditer(r"[–—](?= )", text)]

    def before(position: int) -> str:
        return text[:position].rstrip(" ")[-1:]

    for position in marks:
        following = text[position + 1:].lstrip(" ")
        # A turn opens at a line start or after a sentence end, with a capital letter.
        if not following[:1].isupper() or before(position) not in ("", "\n", ".", "!", "?", "…", ":"):
            continue
        # It closes at a dash after punctuation (narrator attribution or the next turn),
        # never at an in-sentence dash such as «кіт – он крадеться».
        end = next((mark for mark in marks if mark > position and before(mark) in (",", ".", "!", "?", "…")),
                   len(text))
        paragraph = re.search(r"\n\s*\n", text[position:end])
        if paragraph:
            end = position + paragraph.start()
        for match in re.finditer(r"([.!?…:])[ \t]*\n\s*(\S)", text[position:end]):
            if match.group(2).isupper() and match.group(2) not in "–—":
                end = position + match.start(1) + 1
                break
        spans.append((position, end))
    return spans


def sentence_spans(text: str) -> list[tuple[int, int]]:
    return [(match.start(), match.end()) for match in re.finditer(r"[^.!?…]+(?:[.!?…]+|$)", text)
            if match.group().strip()]


def pupil_address(token: str, readers: Readers) -> bool:
    for analysis in readers.analyses(token) or readers.analyses(token.lower()):
        parts = tag_parts(analysis["tags"])
        if analysis["lemma"] in PUPIL_LEMMAS:
            return True
        if parts[0] == "verb" and ("impr" in parts or "2" in parts):
            return True
    return False


def exclusion_scopes(text: str, readers: Readers, *, textbook: bool) -> list[dict[str, Any]]:
    """Design §4: headings, rule tables, tasks, gaps and pupil prompts are excluded block scopes."""
    scopes = []
    for start, end, line in lines_with_offsets(text):
        letters = [char for char in line if char.isalpha()]
        if len(letters) >= 3 and all(char.isupper() for char in letters):
            scopes.append({"offsets": [start, end], "kind": "heading"})
        if "|" in line or "\t" in line:
            scopes.append({"offsets": [start, end], "kind": "rule_table"})
        if textbook and TASK_OPENER.match(line):
            # Flattened text never proves where a task ends: the scope runs to the chunk end.
            scopes.append({"offsets": [start, len(text)], "kind": "task"})
    if not textbook:
        return scopes
    speech = speech_spans(text)
    sentences = sentence_spans(text)
    index = 0
    while index < len(sentences):
        start, end = sentences[index]
        if GAP.search(text[start:end]):
            scopes.append({"offsets": [start, end], "kind": "exercise_gap"})
        address = any(
            not any(a <= match.start() < b for a, b in speech) and pupil_address(match.group(), readers)
            for match in WORD.finditer(text, start, end))
        if address:
            while index + 1 < len(sentences) and text[sentences[index + 1][0]:sentences[index + 1][1]].rstrip().endswith("?"):
                index += 1
                end = sentences[index][1]
            # Reading resumes only at a proven block boundary: a line ending in terminal
            # punctuation or a paragraph break. The interrupted sentence tail stays excluded.
            boundary = re.compile(r"[.!?…:][ \t]*\n|\n\s*\n").search(text, end)
            end = boundary.start() + 1 if boundary else len(text)
            scopes.append({"offsets": [start, end], "kind": "pupil_prompt"})
        index += 1
    return scopes


def classify_example(row: dict[str, Any], offsets: list[int], value: dict[str, Any],
                     readers: Readers) -> dict[str, Any]:
    """Recompute the passage type of an example span from its whole source chunk; fail closed."""
    text = row["text"]
    start, end = offsets
    require(0 <= start < end <= len(text), "example_offsets_out_of_chunk")
    textbook = row["table"] == "textbooks"
    require(row["table"] in ("textbooks", "literary_texts"), "example_table_not_admitted")
    for scope in exclusion_scopes(text, readers, textbook=textbook):
        a, b = scope["offsets"]
        require(not (a < end and start < b), "example_in_excluded_scope:" + scope["kind"])
    if textbook:
        require(value.get("attribution"), "textbook_reading_unattributed")
        return {"passage_type": "textbook_reading", "scope": "textbook_atlas_only"}
    require(row.get("language_period") == "modern", "example_not_modern")
    in_speech = any(a <= start and end <= b for a, b in speech_spans(text))
    genre = (value.get("effective_genre") or {}).get("genre")
    if genre == "play":
        window = text[start:end]
        require("(" not in window and ")" not in window, "example_in_stage_direction")
        passage_type = "literary_play_dialogue"
    elif genre == "memoir":
        passage_type = "literary_memoir"
    else:
        passage_type = "literary_dialogue" if in_speech else "literary_narration"
    return {"passage_type": passage_type, "scope": "literary_source_allowed"}


# ---------------------------------------------------------------- decisions


def decisions_by_id(doc: dict[str, Any]) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for decision in doc["decisions"]:
        require(decision["decision_id"] not in out, "duplicate_decision:" + decision["decision_id"])
        require(decision["value_sha256"] == digest(decision["value"]), "decision_value_digest:" + decision["decision_id"])
        out[decision["decision_id"]] = decision
    return out


def decision_status(decision: dict[str, Any], table: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Design §5 item 3: independence, value binding, dependency reopening and typed pending states."""
    deps = [table[ref]["value_sha256"] for ref in decision["depends_on"]]
    if decision["dependency_sha256"] != digest(deps):
        return {"state": "reopened", "reason": "dependency_changed"}
    review = decision.get("review")
    if review is not None:
        # A reviewer who contributed the choice (or its family) cannot review it; a verdict
        # binds the exact value it saw.
        families = {item["family"] for item in decision["contributors"]}
        require(review["reviewer"]["family"] not in families, "reviewer_not_independent:" + decision["decision_id"])
        require(review["value_sha256"] == decision["value_sha256"], "review_value_mismatch:" + decision["decision_id"])
    if decision["state"] == "held":
        confirmed = review is not None and review["verdict"] == "APPROVE"
        return {"state": "held", "reason": decision["value"].get("reason", "held")
                + (":hold_confirmed_by_review" if confirmed else ":hold_unreviewed")}
    if review is None:
        return {"state": "pending_independent", "reason": "independent_review_pending"}
    verdict = review["verdict"]
    if verdict == "APPROVE":
        require(review.get("sources") not in (None, "", "none"),
                "approval_without_source_receipts:" + decision["decision_id"])
        if decision["facet"] == "example" and review.get("passage_type") != decision["value"]["passage_type"]:
            return {"state": "open", "reason": "reviewer_passage_type_disagreement"}
        return {"state": "approved", "reason": None}
    if verdict == "REQUEST_CHANGES":
        return {"state": "open", "reason": "reviewer_requested_changes"}
    return {"state": "pending_independent", "reason": "review_" + verdict.lower()}


def decision_entry(decision: dict[str, Any], table: dict[str, dict[str, Any]]) -> dict[str, Any]:
    status = decision_status(decision, table)
    review = decision.get("review")
    return {"decision_id": decision["decision_id"], "facet": decision["facet"], "state": status["state"],
            "reason": status["reason"], "value_sha256": decision["value_sha256"],
            "dependency_sha256": decision["dependency_sha256"],
            "contributors": [f"{c['model']} / {c['harness']} / {c['run']}" for c in decision["contributors"]],
            "reviewer": None if review is None else "{model} / {harness} / {run}".format(**review["reviewer"]),
            "review_receipt": None if review is None else digest(review)}


# ---------------------------------------------------------------- sense, gloss, example


def compile_sense(value: dict[str, Any], headword: str, readers: Readers) -> dict[str, Any]:
    if value["kind"] == "source":
        article = readers.mirror_article(value["article_id"])
        require(article["sha256"] == value["article_sha256"], "sense_article_drift")
        a, b = value["offsets"]
        require(article["text"][a:b] == value["text"], "sense_offsets_drift")
        # The selected partition is printed before the sense and names the headword (or its
        # bracketed variant, e.g. «В² (У)») in the same dictionary entry. An aspect-pair entry
        # is written «ПРИЛІТА́ТИ / ПРИЛЕТІ́ТИ»: every component must be printed.
        windows = []
        for component in (part.strip() for part in value["partition"].split(" / ")):
            start = article["text"].find(component)
            require(0 <= start < a, "sense_partition_not_printed")
            windows.append(article["text"][start:start + len(component) + 40].replace(ACUTE, "").upper())
        require(any(headword.upper() in window for window in windows), "sense_partition_not_headword")
        return {"sense_id": f"sense:{value['article_id']}:{value['sense']}", "source_disposition": "admitted",
                "selected_source": {"role": "sum20_slovnyk_mirror", "table": value["table"],
                                    "id": value["article_id"], "partition": value["partition"],
                                    "sense": value["sense"], "article_sha256": article["sha256"],
                                    "offsets": value["offsets"], "text": value["text"], "url": article["url"]},
                "hold_detail": None, "query_misses": []}
    if value["kind"] == "course_formula":
        return {"sense_id": "sense:formula", "source_disposition": "missing", "selected_source": None,
                "source_role": "course_formula", "hold_detail": None, "query_misses": []}
    require(value["kind"] == "held", "sense_kind_unknown")
    if value["reason"] == "a1_meaning_source_missing":
        misses = [key for key in value["query_keys"] if not readers.mirror_lookup(key)]
        require(misses == value["query_keys"], "held_claim_not_reproduced")
    else:
        require(value["reason"] == "a1_meaning_target_missing", "hold_reason_unknown")
        xref = value["xref"]
        article = readers.mirror_article(xref["article_id"])
        require(article["sha256"] == xref["article_sha256"], "sense_article_drift")
        a, b = xref["offsets"]
        require(article["text"][a:b] == xref["text"], "sense_offsets_drift")
        require(re.search(r"див\.\s+" + re.escape(xref["target"]), xref["text"]), "xref_target_not_printed")
        require(not readers.mirror_lookup(xref["target"]), "held_claim_not_reproduced")
    return {"sense_id": "sense:held", "source_disposition": "missing", "selected_source": None,
            "xref": value.get("xref"), "hold_detail": value["detail"], "query_misses": value["query_keys"]}


def token_stress(token: str, analyses: list[dict[str, Any]], readers: Readers) -> dict[str, Any]:
    """Stress a running-text token only when every VESUM analysis gives the same single source reading."""
    if syllables(token) <= 1:
        return stress_helper(token, None, None, readers)
    if not analyses:
        return {"state": "pending", "reason": "token_not_in_vesum", "readings": []}
    keys = sorted({(a["tags"], a["lemma"]) for a in analyses})
    results = [stress_helper(token, tags, lemma, readers) for tags, lemma in keys]
    if any(result["state"] != "marked" for result in results):
        return {"state": "pending", "reason": "analysis_without_source_reading", "readings": []}
    choices = {tuple(reading["reading"] for reading in result["readings"]) for result in results}
    if len(choices) != 1 or len(next(iter(choices))) != 1:
        return {"state": "pending", "reason": "homograph_readings_unresolved", "readings": []}
    return results[0]


def example_tokens(plain: str, entry_id: int | None, readers: Readers) -> tuple[list[dict[str, Any]], str]:
    tokens, helper, cursor = [], [], 0
    for match in WORD.finditer(plain):
        token = match.group()
        analyses = readers.analyses(token) or readers.analyses(token.lower())
        own = [a for a in analyses if a["entry_id"] == entry_id]
        stress = token_stress(token, own or analyses, readers)
        helper.append(plain[cursor:match.start()])
        helper.append(stress["readings"][0]["reading"] if stress["state"] == "marked" else token)
        cursor = match.end()
        tokens.append({"text": token, "offsets": [match.start(), match.end()], "target": bool(own),
                       "vesum": [vesum_ref(a) for a in analyses], "stress": stress})
    helper.append(plain[cursor:])
    return tokens, "".join(helper)


def passage_binding(row: dict[str, Any], value: dict[str, Any], readers: Readers) -> dict[str, Any]:
    if row["table"] == "literary_texts":
        rows = readers.ordered_rows("literary_texts", row["source_file"], work_id=row["work_id"])
        return {"kind": "literary_work_section", "table": row["table"], "source_file": row["source_file"],
                "work_id": row["work_id"], "first_chunk": rows[0][1], "last_chunk": rows[-1][1],
                "chunk_count": len(rows), "ordered_rows_sha256": digest(rows)}
    attribution = value["attribution"]
    source = readers.chunk("textbooks", attribution["row_id"])
    require(source["chunk_id"] == attribution["chunk_id"], "attribution_chunk_mismatch")
    require(text_sha256(source["text"]) == attribution["chunk_sha256"], "attribution_chunk_drift")
    require(source["source_file"] == row["source_file"], "attribution_outside_source")
    require(source["chunk_id"] <= row["chunk_id"], "attribution_after_example")
    for part in ("author", "work"):
        a, b = attribution[part]["offsets"]
        require(source["text"][a:b] == attribution[part]["text"], "attribution_text_drift:" + part)
    rows = readers.ordered_rows("textbooks", row["source_file"], first_chunk=source["chunk_id"],
                                last_chunk=row["chunk_id"])
    return {"kind": "textbook_reading_section", "table": "textbooks", "source_file": row["source_file"],
            "first_chunk": rows[0][1], "last_chunk": rows[-1][1], "chunk_count": len(rows),
            "ordered_rows_sha256": digest(rows), "section_id": row.get("parent_section_id"),
            "attribution": {"author": attribution["author"]["text"], "work": attribution["work"]["text"],
                            "chunk_id": source["chunk_id"], "container_compiler": row.get("author_uk")}}


def compile_example(decision: dict[str, Any], status: dict[str, Any], entry_id: int | None,
                    readers: Readers) -> dict[str, Any]:
    value = decision["value"]
    row = readers.chunk(value["table"], value["row_id"])
    require(row["chunk_id"] == value["chunk_id"], "example_chunk_mismatch")
    require(text_sha256(row["text"]) == value["chunk_sha256"], "example_chunk_drift")
    a, b = value["offsets"]
    require(row["text"][a:b] == value["plain"], "example_offsets_drift")
    classified = classify_example(row, value["offsets"], value, readers)
    genre = value.get("effective_genre")
    if genre:
        evidence = genre["evidence"]
        witness = readers.chunk(evidence["table"], evidence["row_id"])
        require(text_sha256(witness["text"]) == evidence["chunk_sha256"], "genre_evidence_drift")
        if "offsets" in evidence:
            require(evidence["offsets"][1] <= len(witness["text"]), "genre_evidence_offsets")
        else:
            require(evidence["text"] in witness["text"], "genre_evidence_text_missing")
    review_state = status["state"]
    if classified["passage_type"] != value["passage_type"] and review_state != "held":
        review_state = "open_classifier_disagreement"
    tokens, helper = example_tokens(value["plain"], entry_id, readers)
    return {"example_id": "example:1", "plain": value["plain"], "stress_helper": helper,
            "passage_type": classified["passage_type"], "declared_passage_type": value["passage_type"],
            "scope": classified["scope"], "why": value["why"],
            "source": {"table": row["table"], "source_file": row["source_file"], "chunk_id": row["chunk_id"],
                       "row_id": row["row_id"], "chunk_sha256": value["chunk_sha256"],
                       "length": len(row["text"]), "offsets": value["offsets"]},
            "work": {"author": row.get("author"), "title": row.get("work") or row.get("title"),
                     "language_period": row.get("language_period"), "corpus_genre": row.get("genre"),
                     "effective_genre": genre},
            "passage": passage_binding(row, value, readers),
            "tokens": tokens, "review_status": review_state, "source_disposition": "admitted"}


# ---------------------------------------------------------------- records


def lesson_evidence(root: Path, inventory: list[dict[str, Any]], text: str, entry_id: int | None) -> list[dict[str, Any]]:
    out = []
    for row in inventory:
        mapping = row.get("mapping") or {}
        if row["key"] != text and (entry_id is None or mapping.get("entry_id") != entry_id):
            continue
        path, _, pointer = row["id"].partition("#")
        file = root / path
        require(file.is_file(), "lesson_file_unavailable:" + path)
        out.append({"path": path, "pointer": "#" + pointer, "file_sha256": file_sha256(file),
                    "row": row["source"]})
    return out


def compile_item(wid: str, selection: dict[str, Any], decisions: dict[str, dict[str, Any]],
                 inventory: list[dict[str, Any]], readers: Readers, pins: dict[str, Any],
                 root: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    entry_id = (selection.get("entry") or {}).get("entry_id")
    forms: list[dict[str, Any]] = readers.entry_forms(entry_id) if entry_id is not None else []
    alloc = allocation(selection, forms)
    ledger = {"schema": LEDGER_SCHEMA, "id": wid, "inventory_row_sha256": selection["word_sha256"], **alloc}
    own = {d["facet"]: d for d in decisions.values() if d["item"] == wid}
    entries = [decision_entry(d, decisions) for d in sorted(own.values(), key=lambda d: d["decision_id"])]
    states = {d["facet"]: d for d in entries}
    text = selection["text"]
    record: dict[str, Any] = {"schema": RECORD_SCHEMA if "card_id" in alloc else DISPOSITION_SCHEMA,
                              "card_id": alloc.get("card_id"), "course_ids": [wid],
                              "disposition": None if "card_id" in alloc else
                              {"kind": alloc["disposition"], "reason": alloc["reason"]},
                              "source_pins": pins, "course_level": "A1"}
    if forms:
        gram = grammar(forms, text)
        citation = citation_form(forms, text)
        record["identity"] = {"kind": "lexeme", "vesum": gram["vesum"],
                              "selection_mapping": selection.get("mapping")}
        record["grammar"] = {key: gram[key] for key in ("pos", "label", "stored_pos", "features")}
        record["headword"] = {"plain": text, "stress": stress_helper(text, citation["tags"], text, readers)}
        sense_value: dict[str, Any] = own["sense"]["value"] if "sense" in own else {"kind": None}
        heads = {}
        if sense_value["kind"] == "source":
            heads = sum20_head_genitives(readers.mirror_article(sense_value["article_id"]),
                                         sense_value["partition"], sense_value["offsets"][0])
        record["forms"] = (build_forms(forms, gram["pos"], readers, heads) if gram["pos"] != "name"
                           else {"status": "name_route", "columns": [], "rows": [], "other_variants": []})
    else:
        tokens, helper = example_tokens(text, None, readers)
        record["identity"] = {"kind": "formula", "vesum": None, "selection_mapping": None}
        record["grammar"] = {"pos": "expression", "label": POS_LABELS["expression"], "stored_pos": None,
                             "features": []}
        record["headword"] = {"plain": text, "stress_helper": helper, "formula_parts": tokens}
        record["forms"] = {"status": "no_inflection_slots", "columns": [], "rows": [], "other_variants": []}
    record["puls_exact"] = readers.puls(text)
    record["lesson_evidence"] = lesson_evidence(root, inventory, text, entry_id)
    if "sense" in own:
        record["sense"] = {**compile_sense(own["sense"]["value"], text, readers),
                           "review_state": states["sense"]["state"]}
    if "gloss" in own:
        gloss = own["gloss"]["value"]
        record["gloss"] = {"gloss_id": "gloss:en", "en": gloss["en"], "status": states["gloss"]["state"]}
        record["usage"] = gloss["usage"]
    record["examples"] = ([compile_example(own["example"], states["example"], entry_id, readers)]
                          if "example" in own else [])
    record["decisions"] = entries
    reasons, pending_slots = [], []
    if "card_id" in alloc:
        held = record["sense"]["sense_id"] == "sense:held"
        record["a1"] = {"sense_id": record["sense"]["sense_id"], "reviewed_gloss_id": "gloss:en",
                        "example_id": "example:1",
                        "highlighted_slots": [[row["slot"], cell["column"]] for row in record["forms"]["rows"]
                                              for cell in row["cells"] if cell["state"] == "attested"]}
        if held:
            record["a1"]["state"] = "held"
            reasons.append(own["sense"]["value"]["reason"])
        pending_slots = required_pending(record["forms"])
        if pending_slots:
            reasons.insert(0, "required_stress_pending")
        if required_missing(record["forms"]):
            reasons.append("required_slot_missing")
        if record["headword"]["stress"]["state"] == "pending":
            reasons.append("headword_stress_pending")
        if any(e["review_status"] == "open_classifier_disagreement" for e in record["examples"]):
            reasons.append("example_classifier_disagreement")
        reasons.extend(f"{entry['facet']}_decision_{entry['state']}" for entry in entries
                       if entry["state"] in ("open", "reopened"))
    else:
        reasons.append(alloc["reason"])
    approved = all(entry["state"] == "approved" for entry in entries)
    state = ("blocked" if reasons and "card_id" in alloc else
             "context_only" if "card_id" not in alloc else "ready" if approved else "pending_review")
    record["publication"] = {"state": state, "reasons": reasons, "required_pending_slots": pending_slots}
    record["review"] = {"state": "decisions_approved" if approved else "pending_independent",
                        "certification_receipt": None}
    record["atlas_sections"] = {"missing": {"disposition": "missing", "reason": "non_a1_family_unpopulated_in_pilot",
                                            "fields": list(MISSING_ATLAS_FIELDS)}}
    return record, ledger


def load_json(root: Path, path: str) -> Any:
    return json.loads((root / path).read_text(encoding="utf-8"))


def compile_pilot(root: Path, readers: Readers) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    pilot = load_json(root, PILOT)
    for name in ("selection", "inventory"):
        ref = pilot[name]
        require(file_sha256(root / ref["path"]) == ref["sha256"], name + "_input_drift")
    pins = readers.pins()
    require(pins["sources_generation"] == pilot["sources_generation"], "sources_generation_drift")
    require(pins["vesum_build_sha256"] == pilot["vesum_build_sha256"], "vesum_build_drift")
    selection = {row["word_id"]: row for row in load_json(root, pilot["selection"]["path"])["records"]}
    inventory = load_json(root, pilot["inventory"]["path"])["rows"]
    decisions = decisions_by_id(load_json(root, DECISIONS))
    require(len(set(pilot["items"])) == len(pilot["items"]), "duplicate_inventory_id")
    require({d["item"] for d in decisions.values()} <= set(pilot["items"]), "decision_outside_pilot")
    records, ledger = [], []
    for wid in pilot["items"]:
        require(wid in selection, "inventory_id_missing:" + wid)
        try:
            record, row = compile_item(wid, selection[wid], decisions, inventory, readers, pins, root)
        except Refusal as error:
            raise Refusal(f"{wid}:{error}") from error
        records.append(record)
        ledger.append(row)
    return records, ledger


def jsonl(rows: list[dict[str, Any]]) -> bytes:
    return b"".join(canonical(row) + b"\n" for row in rows)
