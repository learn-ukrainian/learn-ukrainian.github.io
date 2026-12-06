"""Design v9 §6.A example admission: whole-passage classification, recorded pick, independent review.

An example reaches the learner card only when all of these hold:

1. Its passage is a whole chunk of a school textbook (grades 1–11) or of the beginner ULP lesson
   notes (seasons 1–3).
2. The whole chunk is classified, not just the sentence. A chunk with any exercise mark is out of
   scope as a whole: an error-correction instruction (the chunk contains deliberate mistakes), a task
   line opening with an imperative (also after a dash, quote or icon), an answer gap, a numbered
   item, a rule or a model pattern. Uncertain exercise boundaries therefore fail closed (design
   §6.A.1).
3. The sentence is the exact source substring at the recorded offsets, and the chunk digest still
   matches the store.
4. The sentence is A1-readable: it uses a form of the lexeme, and every other word is a VESUM form of a
   PULS A1/A2 lemma or a function word. A question put to the pupil (a second-person verb outside a
   dialogue line) is a prompt, not an example.
5. A recorded pick names the card sense it illustrates, and an independent review from another model
   family approved exactly that value (design §6.A.3). The review binds the digest of the example
   text, its passage locator, the card and the sense definition; any change reopens it.

Choosing the example is editorial (a model may pick it); admission is this code.
"""

from __future__ import annotations

import re
from typing import Any

from . import dictionary as dic
from .paradigm import is_clean, tag_parts
from .sources import digest, text_sha256

ADMISSIONS = "registry/atlas/a1-v9/example-admissions.json"
ADMISSIONS_SCHEMA = "a1-v9-example-admissions.v1"
SCHOOL_GRADES = ("1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11")
A1_LESSON_NOTES = ("ulp-1-00-lesson-notes", "ulp-2-00-lesson-notes", "ulp-3-00-lesson-notes")
MAX_WORDS = 10
# Ukrainian-language review seats outside the contributor's family (rules core P2).
UKRAINIAN_REVIEWERS = {"gpt-6.2-sol": "openai", "gemini-4-neon-high": "google", "claude-opus-5-5": "anthropic"}
# The owner's standing order: never take an example from an activity where the learner fixes
# errors. Instructions appear in Ukrainian (school textbooks) and in English (ULP notes).
# Case-insensitive: textbooks also print these marks in capitals («НЕПРАВИЛЬНИМ є твердження»).
ERROR_CORRECTION = re.compile(
    r"виправ|помилк|відредаг|редагу|неправильн|перевір(?:те|)\s+(?:чи|себе)|\b(?:correct|mistake|error|wrong|fix)",
    re.IGNORECASE,
)
ENGLISH_TASK = re.compile(
    r"(?im)^\s*(?:\d+[.)]\s*)?(?:translate|fill|choose|complete|answer|listen|repeat|read|write|match|put|make"
    r"|use|find|insert|open|look|say|practi[cs]e|try|conjugate|decline|form|change|replace|underline|circle)\b"
)
GAP = re.compile(r"_{2,}|\.{3}|…|\(\s*\)|\[\s*\]|→|зразок|\bexample\b|\S {5,}\S", re.IGNORECASE)
NUMBERED = re.compile(r"(?m)^\s*\d+\s*[.)]\s")
RULE = re.compile(r"§|правило|запам['’]ятай", re.IGNORECASE)
# The first word of a line or sentence, after any dash, quote, bullet or textbook icon.
LINE_START = re.compile(r"(?:^|(?<=[.!?:])|\n)[^\w\n]*([А-ЯІЇЄҐа-яіїєґ'’]+)")
DIALOGUE_LINE = re.compile(r"[ \t]*[—–-]")
SENTENCE = re.compile(r"[А-ЯІЇЄҐ][^.!?\n]*[.!?]")
LATIN = re.compile(r"[A-Za-z]")
FUNCTION_POS = frozenset({"prep", "conj", "part", "intj"})


def has_error_correction(text: str) -> bool:
    """The owner's error-correction marks, also under a stress mark (U+0301)."""
    return bool(ERROR_CORRECTION.search(text.replace("\u0301", "")))


def classify_passage(readers: Any, text: str) -> list[str]:
    """Excluded-scope kinds of one whole chunk; [] means the chunk is admissible prose."""
    # Stress marks never hide a mark: «Ви́правте» is still «Виправте».
    text = text.replace("\u0301", "")
    kinds = set()
    if has_error_correction(text):
        kinds.add("error_correction")
    if ENGLISH_TASK.search(text):
        kinds.add("task")
    for match in LINE_START.finditer(text):
        word = match.group(1).lower().replace("’", "'")
        if any(is_clean(row["tags"]) and "impr" in tag_parts(row["tags"]) for row in readers.analyses(word)):
            kinds.add("task")
            break
    if GAP.search(text):
        kinds.add("exercise_gap")
    if NUMBERED.search(text):
        kinds.add("numbered_item")
    if RULE.search(text):
        kinds.add("rule_or_heading")
    return sorted(kinds)


# v5 §Passage admission scopes, read over the whole chunk before any span is judged.
SPEECH_OPEN = re.compile(r"(?:^|(?<=[.!?…]))[ \t]*[—–-][ \t]+(?=[А-ЯІЇЄҐ])", re.MULTILINE)
SPEECH_CLOSE = re.compile(r"[,.!?…][ \t]+[—–-][ \t]|\n[ \t]*\n|[.!?…»][ \t]*(?=\n)")
BLOCK_BREAK = re.compile(r"\n[ \t]*\n")
SENTENCE_SPAN = re.compile(r"[^.!?…]+[.!?…]+[»\"”)]*", re.DOTALL)
TOKEN = re.compile(r"[А-ЯІЇЄҐа-яіїєґ'’́]+")


def _marked_word(word: str) -> str:
    """A literal that also matches with a stress mark (U+0301) after any letter, so offsets stay those
    of the unmodified chunk."""
    return "".join(re.escape(letter) + "\u0301?" for letter in word) + r"(?!\w)"


# Case-insensitive: textbooks print «ЗАВДАННЯ» and «ВПРАВА» in capitals too.
TASK_LINE = re.compile(
    r"^[ \t]*(?:\d+[.)]|" + _marked_word("завдання") + "|" + _marked_word("вправа") + r"|[•▪●◦►*·])",
    re.MULTILINE | re.IGNORECASE,
)
PUPIL_LEMMAS = frozenset({"ти", "ви", "твій", "ваш"})


def _speech_spans(text: str) -> list[tuple[int, int]]:
    """Character speech: from a dialogue dash at a line start or sentence end, followed by a capital,
    to a narrator dash after punctuation, a paragraph break or a sentence-final line break."""
    spans = []
    for opening in SPEECH_OPEN.finditer(text):
        close = SPEECH_CLOSE.search(text, opening.end())
        spans.append((opening.end(), close.start() + 1 if close else len(text)))
    return spans


def _addresses_pupil(readers: Any, sentence: str) -> bool:
    """Ти, ви, твій, ваш or a second-person or imperative verb (v5 `pupil_prompt`)."""
    for token in TOKEN.findall(sentence):
        word = token.replace("́", "").lower().replace("’", "'")
        for row in readers.analyses(word):
            if not is_clean(row["tags"]):
                continue
            parts = tag_parts(row["tags"])
            if row["lemma"] in PUPIL_LEMMAS or (parts[0] == "verb" and ("2" in parts or "impr" in parts)):
                return True
    return False


def excluded_scopes(readers: Any, text: str) -> list[dict[str, Any]]:
    """Every excluded scope of one chunk, with offsets into the unmodified text (v5 §Passage admission).

    `heading`: a line whose letters are all capitals. `rule_table`: a line with a table separator.
    `task`: from a line opening with an exercise number, «Завдання», «Вправа» or a bullet to the chunk
    end. `pupil_prompt`: a sentence outside character speech that addresses the pupil, with what follows
    it up to the next paragraph break; with no proven break the scope runs to the chunk end.
    """
    scopes: list[dict[str, Any]] = []
    offset = 0
    for line in text.split("\n"):
        letters = [c for c in line.replace("́", "") if c.isalpha()]
        if len(letters) >= 2 and all(c.isupper() for c in letters):
            scopes.append({"kind": "heading", "start": offset, "end": offset + len(line)})
        if "|" in line or "\t" in line.strip():
            scopes.append({"kind": "rule_table", "start": offset, "end": offset + len(line)})
        offset += len(line) + 1
    task = TASK_LINE.search(text)
    if task:
        scopes.append({"kind": "task", "start": task.start(), "end": len(text)})
    speech = _speech_spans(text)
    for match in SENTENCE_SPAN.finditer(text):
        start = match.start() + len(match.group(0)) - len(match.group(0).lstrip())
        if any(a <= start < b for a, b in speech):
            continue
        if _addresses_pupil(readers, match.group(0)):
            block = BLOCK_BREAK.search(text, match.end())
            scopes.append({"kind": "pupil_prompt", "start": start, "end": block.start() if block else len(text)})
    return scopes


def scope_hits(readers: Any, text: str, start: int, end: int) -> list[str]:
    """Kinds of the excluded scopes a span intersects."""
    return sorted({s["kind"] for s in excluded_scopes(readers, text) if s["start"] < end and start < s["end"]})


def in_example_corpus(row: dict[str, Any]) -> bool:
    return row["grade"] in SCHOOL_GRADES or row["source_file"] in A1_LESSON_NOTES


def passage_row(readers: Any, row_id: int) -> dict[str, Any] | None:
    row = readers.sources.execute(
        "SELECT id, chunk_id, source_file, grade, title, author, author_uk, text FROM textbooks WHERE id=?",
        (row_id,),
    ).fetchone()
    if row is None:
        return None
    keys = ("id", "chunk_id", "source_file", "grade", "title", "author", "author_uk", "text")
    return dict(zip(keys, row, strict=True))


def attribution(row: dict[str, Any]) -> str:
    author = row["author_uk"] or row["author"] or ""
    parts = [part for part in (author, row["source_file"], row["title"]) if part]
    return " · ".join(parts)


def a1_readable(readers: Any, words: list[str]) -> bool:
    for word in words:
        ok = False
        for row in readers.analyses(word):
            parts = tag_parts(row["tags"])
            if not is_clean(row["tags"]):
                continue
            if parts[0] in FUNCTION_POS or "pron" in parts or readers.puls_level(row["lemma"]) in ("A1", "A2"):
                ok = True
                break
        if not ok:
            return False
    return True


def at_sentence_boundaries(chunk: str, start: int, end: int) -> bool:
    """The span is a whole sentence: a boundary before it and after it, never a wrapped fragment.

    Before: the chunk start, a sentence end (.!?), or a line break whose previous line ends a
    sentence (.!?:) — a dialogue dash opening the line is allowed. A line break after any other
    character continues the previous sentence («Ми знайшли Край / Казки, ми прилетіли!»).
    After: the chunk end, a line break, or a capital, dash or quote opening the next sentence
    («Привіт! чи Добрий день! тощо» is a mention inside a sentence, not a sentence).
    """
    i = start - 1
    while i >= 0 and chunk[i] in " \t":
        i -= 1
    if i >= 0 and chunk[i] in "—–-":
        line_start = chunk.rfind("\n", 0, i) + 1
        if chunk[line_start:i].strip():
            return False
        i = line_start - 1
    if i >= 0 and chunk[i] == "\n":
        while i >= 0 and chunk[i].isspace():
            i -= 1
        if i >= 0 and chunk[i] not in ".!?:":
            return False
    elif i >= 0 and chunk[i] not in ".!?":
        return False
    after = chunk[end:].lstrip(" \t")
    return not after or after[0] == "\n" or after[0] in '—–-«"' or after[0].isupper()


def pupil_prompt(readers: Any, words: list[str]) -> bool:
    """A question with a second-person verb (любиш, бачив … ти) put to the reader."""
    for word in words:
        for row in readers.analyses(word):
            parts = tag_parts(row["tags"])
            if parts[0] == "verb" and "impr" not in parts and ("2" in parts or word in ("ти", "ви")):
                return True
        if word in ("ти", "ви", "тобі", "вам", "тебе", "вас", "твій", "твоя", "твоє", "твої", "ваш", "ваша"):
            return True
    return False


def sentence_problem(
    readers: Any, text: str, forms: set[str], *, chunk: str | None = None, start: int | None = None
) -> str | None:
    """Why a sentence cannot be an A1 example, or None. `chunk`/`start` locate its line."""
    if LATIN.search(text) or "  " in text:
        return "sentence_mixed_or_gapped"
    if not SENTENCE.fullmatch(text):
        return "sentence_incomplete"
    words = [w.lower().replace("’", "'") for w in dic.WORD.findall(text.replace("́", ""))]
    if len(words) > MAX_WORDS:
        return "sentence_too_long"
    if not set(words) & forms:
        return "sentence_without_lexeme_form"
    if not a1_readable(readers, [w for w in words if w not in forms]):
        return "sentence_not_a1_readable"
    if chunk is not None and start is not None and not at_sentence_boundaries(chunk, start, start + len(text)):
        return "sentence_fragment"
    if text.endswith("?") and chunk is not None and start is not None:
        line = chunk[chunk.rfind("\n", 0, start) + 1 : start]
        if not DIALOGUE_LINE.match(line) and pupil_prompt(readers, words):
            return "pupil_prompt"
    return None


def candidates(readers: Any, forms: set[str], limit: int = 40) -> list[dict[str, Any]]:
    """Admissible textbook sentences for a lexeme, shortest first (input to the editorial pick)."""
    out: list[dict[str, Any]] = []
    rows = readers.sources.execute(
        "SELECT id FROM textbooks WHERE grade IN (" + ",".join("?" * len(SCHOOL_GRADES)) + ") "
        "OR source_file IN (?,?,?) ORDER BY id",
        (*SCHOOL_GRADES, *A1_LESSON_NOTES),
    ).fetchall()
    for (row_id,) in rows:
        row = passage_row(readers, row_id)
        assert row is not None
        plain_text = row["text"].replace("́", "").lower().replace("’", "'")
        if not set(dic.WORD.findall(plain_text)) & forms:
            continue
        if classify_passage(readers, row["text"]):
            continue
        scopes = excluded_scopes(readers, row["text"])
        for match in SENTENCE.finditer(row["text"]):
            if any(sc["start"] < match.end() and match.start() < sc["end"] for sc in scopes):
                continue
            if sentence_problem(readers, match.group(0), forms, chunk=row["text"], start=match.start()) is None:
                out.append(
                    {
                        "text": match.group(0),
                        "passage": passage_ref(row, [match.start(), match.end()]),
                        "attribution": attribution(row),
                    }
                )
    out.sort(key=lambda c: (len(c["text"]), c["passage"]["id"]))
    return out[:limit]


def passage_ref(row: dict[str, Any], span: list[int]) -> dict[str, Any]:
    return {
        "table": "textbooks",
        "id": row["id"],
        "chunk_id": row["chunk_id"],
        "source_file": row["source_file"],
        "chunk_sha256": text_sha256(row["text"]),
        "span": span,
    }


def meaning_form_link(identity: dict[str, Any]) -> str:
    """Digest of the card's meaning-to-forms decision: VESUM entries, ULIF binding, dictionary partition."""
    dictionary = identity["dictionary"]
    return digest(
        {
            "vesum_entry_ids": identity["vesum_entry_ids"],
            "ulif": identity["ulif"],
            "dictionary": {k: dictionary.get(k) for k in ("source", "id", "sha256", "partition")},
        }
    )


def review_value(card_id: str, text: str, passage: dict[str, Any], sense: dict[str, Any], link: str) -> str:
    """The digest an independent review approves: example, passage, card, sense and the meaning-to-forms
    link together (design §6.A.3: an example depends on its sense and on the meaning-to-forms link)."""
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


def admit(
    readers: Any,
    admission: dict[str, Any],
    card_id: str,
    senses: list[dict[str, Any]],
    forms: set[str],
    link: str,
) -> dict[str, Any]:
    """Check one recorded pick against the stores; `admitted` only when every gate holds."""
    text, passage = admission["text"], admission["passage"]
    sense = next((s for s in senses if s["sense_id"] == admission["sense_id"]), None)
    base = {
        "text": text,
        "passage": passage,
        "sense_id": admission["sense_id"],
        "contributor": admission["contributor"],
    }

    def pending(reason: str, kinds: list[str] | None = None) -> dict[str, Any]:
        return {**base, "state": "pending_admission", "reason": reason, "excluded_scope": kinds or []}

    if passage["table"] != "textbooks":
        return pending("admission_passage_table_unsupported")
    row = passage_row(readers, passage["id"])
    if row is None:
        return pending("admission_passage_missing")
    if text_sha256(row["text"]) != passage["chunk_sha256"] or row["chunk_id"] != passage["chunk_id"]:
        return pending("admission_passage_changed")
    start, end = passage["span"]
    if row["text"][start:end] != text:
        return pending("admission_text_not_verbatim")
    if not in_example_corpus(row):
        return pending("example_outside_corpus")
    kinds = classify_passage(readers, row["text"])
    if kinds:
        return pending("example_in_excluded_scope:" + ",".join(kinds), kinds)
    hits = scope_hits(readers, row["text"], start, end)
    if hits:
        return pending("example_in_excluded_scope:" + ",".join(hits), hits)
    problem = sentence_problem(readers, text, forms, chunk=row["text"], start=start)
    if problem:
        return pending(problem)
    if sense is None or not sense["definition"]:
        return pending("admission_sense_missing")
    value = review_value(card_id, text, passage, sense, link)
    review = admission.get("review") or {}
    contributor_family = UKRAINIAN_REVIEWERS.get(admission["contributor"]["model"], admission["contributor"]["family"])
    if review.get("id") and review.get("verdict") in ("REQUEST_CHANGES", "BLOCKED"):
        # A recorded rejection keeps the pick in the audit with the reviewer's finding.
        return {**pending("admission_review_rejected"), "finding": review.get("finding")}
    if not review.get("id") or review.get("verdict") != "APPROVE" or not review.get("pinned_head"):
        # An approval counts only with its task id and the exact head the reviewer saw.
        return pending("admission_review_missing")
    if UKRAINIAN_REVIEWERS.get(review.get("reviewer_model", "")) in (None, contributor_family):
        return pending("admission_review_not_independent")
    if review.get("value_sha256") != value:
        # A rewrite after review reopens the decision (design §6.A.3).
        return pending("admission_review_reopened")
    return {
        **base,
        "state": "admitted",
        "reason": None,
        "excluded_scope": [],
        "attribution": attribution(row),
        "meaning_form_link_sha256": link,
        "value_sha256": value,
        "review": {
            k: review[k] for k in ("id", "reviewer_model", "verdict", "value_sha256", "pinned_head", "recorded_at")
        },
    }
