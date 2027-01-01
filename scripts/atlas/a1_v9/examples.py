"""Design v9 §6.A example admission (2026-12-16 council-approved rule).

An example reaches a learner card only when all of these hold:

1. Whole page out for defective text: a textbook page (grades 1–11; ULP seasons 1–3) is excluded as
   a whole if it contains any mark of error correction or defective text — error correction,
   criticism of wrong or surzhyk usage, restoring removed punctuation or sentence boundaries, drills
   on wrong forms, choices or gaps, substitution in brackets, or jumbled words — whatever the
   heading. `textbooks:54195` and `textbooks:72422` stay as regression fixtures.
2. Sentence by sentence on all other textbook pages: verbatim substring at the recorded place
   (`chunk_id`, `chunk_sha256`, `span`), complete sentence boundaries, 3 to 10 words, no gaps,
   brackets, slash choices, Latin letters or scanning noise; not a heading, rule table, answer key /
   worked answer, or instruction or question to the pupil outside character dialogue; clean VESUM
   forms at the card's level (A1: target form plus PULS A1/A2 words, function words and pronouns).
3. Dictionary and modern literature: verbatim literal-sense quotation from `sum20_articles`
   (unquarantined), `sum20_mirror_articles` (labelled as mirror) or `slovnyk_me_entries`
   (`vts`, `reference`, `sovietization_risk = 0`), printed with a named Ukrainian-language author
   (work title recorded when printed, not required), excluding text after `//` or `||`, idioms after
   `◇`, `Образно.`, `У порівн.`, ellipses `..`, editorial `[...]`, verse line breaks, archaic,
   dialectal or Sovietized wording, Latin lookalikes, СУМ-11, Russian-language authors, translations
   from Russian (`пер. з тв. ...`) and anonymous sources (`з газ.`, `з навч. літ.`, `з наук. літ.`,
   `із журн.`, `з усн. мови`, `прислів'я`). After that, `literary_texts` with
   `language_period = 'modern'`, `genre IN ('prose', 'fable')`, a named Ukrainian author and work,
   and modern standard spelling.
4. Level: the first example must be readable at the card's level. A harder dictionary or literary
   quotation may appear only as a second example beside a readable first one, labelled as
   literature.
5. Independent review: approved by a Ukrainian review seat outside the picker's model family,
   binding `value_sha256` and either a Git head (`pinned_head`) or the answer file digest
   (`review_sha256`). Any rewrite reopens it.

Code decides only what it can prove; semantic judgement stays with the independent reviewer.
"""

from __future__ import annotations

import itertools
import re
import unicodedata
from typing import Any

from scripts.audit.llm_reviewer_dispatch import catalog_claude_reviewer

from .paradigm import NONSTD, is_clean, nonstandard, tag_parts
from .sources import checked_tatoeba, digest, text_sha256

ADMISSIONS = "registry/atlas/a1-v9/example-admissions.json"
ADMISSIONS_SCHEMA = "a1-v9-example-admissions.v1"
SCHOOL_GRADES = ("1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11")
A1_LESSON_NOTES = ("ulp-1-00-lesson-notes", "ulp-2-00-lesson-notes", "ulp-3-00-lesson-notes")
# Closed list of published Anna Ohoiko (Ukrainian Lessons) learner books approved 2026-12-16 02:49Z.
# `owned-fmu-1-premium` stays excluded (damaged text layer); `private-teacher-*` and `owned-teacher-*` stay refused.
LEARNER_BOOKS = frozenset(
    {
        *A1_LESSON_NOTES,
        "ulp-4-00-lesson-notes",
        "ulp-5-00-lesson-notes",
        "ulp-6-00-lesson-notes",
        "anna-ohoiko-1000-words-2nd-ed",
        "anna-ohoiko-500-verbs",
        "owned-oho-a1-workbook",
    }
)
PRIVATE_SOURCE_PREFIXES = ("private-teacher-", "owned-teacher-")
DICT_TABLES = frozenset({"sum20_articles", "sum20_mirror_articles", "slovnyk_me_entries"})
SUPPORTED_TABLES = frozenset({"textbooks", "literary_texts", "tatoeba"}) | DICT_TABLES
LITERARY_GENRES = frozenset({"prose", "fable"})
SOURCE_LABELS = {
    "sum20_articles": "СУМ-20",
    "sum20_mirror_articles": "СУМ-20 (дзеркало slovnyk.me)",
    "slovnyk_me_entries": "ВТС (slovnyk.me)",
}
MIN_WORDS = 3
MAX_WORDS = 10
# Closed model-to-family map for A1 v9 pickers and Ukrainian-language reviewers (rules core P2).
# Recorded 5.5 identities stay so earlier records still verify; the catalog's current native Claude reviewer
# joins them, whichever Claude model it names (#14203).
_CLAUDE_REVIEWER = catalog_claude_reviewer()
MODEL_FAMILIES = {
    "gemini-4-neon-high": "google",
    "gemini-4-hydrogen-medium": "google",
    "gpt-6.2-sol": "openai",
    "gpt-6.3-astra": "openai",
    "claude-opus-5-5": "anthropic",
    "claude-sonnet-5-5": "anthropic",
    _CLAUDE_REVIEWER: "anthropic",
}
# Ukrainian-language review seats outside the contributor's family (rules core P2).
UKRAINIAN_REVIEWERS = {
    "gpt-6.2-sol": "openai",
    "gemini-4-neon-high": "google",
    "claude-opus-5-5": "anthropic",
    _CLAUDE_REVIEWER: "anthropic",
}
FUNCTION_POS = frozenset({"prep", "conj", "part", "intj"})
MEASURE_SIGNS = frozenset({"г", "кг", "л", "мл", "см", "м", "км", "грн"})
ULIF_GLOSS = "ulif_dictua_entries"
WORD = re.compile(r"[А-Яа-яЄєІіЇїҐґ'ʼ’]+")
SHA256_HEX = re.compile(r"[0-9a-f]{64}")

# ---------------------------------------------------------------------- Rule 1: whole-page defective text

# Error correction and criticism of wrong, unnatural, calque or surzhyk usage.
ERROR_CORRECTION = re.compile(
    r"виправ\w*|помилк\w*|відредаг\w*|редагу\w*|неправильн\w*|перевір(?:те)?\s+(?:чи|себе)"
    r"|\b(?:correct|mistake|error|wrong|fix)"
    r"|суржик\w*"
    r"|кальк(?:а|и|у|ою|ок|ам|ами|ах|уван\w*)"
    r"|(?:росіянізм|русизм)\w*"
    r"|норм\w*[^.!?\n]{0,45}поруш\w*|поруш\w*[^.!?\n]{0,45}норм\w*"
    r"|недотриман\w*[^.!?\n]{0,35}норм\w*"
    r"|не\s+відповіда\w*[^.!?\n]{0,25}норм\w*"
    r"|(?:усун|усув)\w*[^.!?\n]{0,45}(?:недолік|повтор|тавтолог|поруш|кальк|суржик|помилк|хиб|росіянізм|русизм)"
    r"|(?:мовн\w*|мовленнєв\w*|лексичн\w*|граматичн\w*|стилістичн\w*)\s+(?:недолік|поруш|хиб|неточн)"
    r"|(?:нелітературн|ненормативн|неприпустим|недоречн|помилков)\w*"
    r"|не\s+(?:можна|слід|варто|треба)\s+(?:вжива|ужива|каза|говори|писа)"
    r"|звучить\s+неприродн\w*|ми\s+так\s+не\s+(?:говорим\w*|кажем\w*)"
    r"|(?:слід\s+уникати|уникайте)"
    r"|не\s+[ув]\s+властив\w*\s+значенн"
    r"|допущен\w*"
    r"|тавтологі\w*|плеоназм\w*"
    r"|чи\s+правильно\s+(?:вжит|ужит|побудован|написан|сказано|перекладен)"
    r"|замін\w*[^.!?\n]{0,45}(?:нормативн|правильн|літературн|власне\s+українськ|українськ\w*\s+відповідник)",
    re.IGNORECASE,
)

# Restoring removed punctuation or sentence boundaries (allows intervening phrases such as «, де потрібно,»).
PUNCTUATION_RESTORATION = re.compile(
    r"(?:розстав\w*|\bпостав(?:те|ити|лячи)?\b|\bстав(?:те)?\b|\bвстав(?:те|ити|ляючи)?\b|\bдостав(?:те|ляючи)?\b)"
    r"[^.!?\n]{0,45}розділов\w*\s+знак\w*"
    r"|розділов\w*\s+знак\w*[^.!?\n]{0,30}пропущен\w*"
    r"|пропущен\w*[^.!?\n]{0,30}розділов\w*\s+знак\w*"
    r"|(?:[ув]станов\w*|визнач\w*|познач\w*|віднов\w*)[^.!?\n]{0,35}меж[іу]\s+речен\w*"
    r"|речен\w*[^.!?\n]{0,35}(?:[ув]станов\w*|визнач\w*|познач\w*|віднов\w*)[^.!?\n]{0,20}меж[іу]"
    r"|поділ\w*[^.!?\n]{0,30}на\s+речення",
    re.IGNORECASE,
)

# Standalone PDF horizontal divider lines (e.g. `______________________________` under chapter headers).
HORIZONTAL_RULE_LINE = re.compile(r"(?m)^[ \t]*_{15,}[ \t]*$")

# Drills on wrong/uninflected forms, slash choices or fill-in-the-blank gaps.
# Trailing narrative ellipses attached to a word (e.g. «відчуття́...»), uppercase hesitation
# («— ...Не тисне?»), and list-continuation «, … .» are NOT gaps.
FORM_CHOICE_OR_GAP = re.compile(
    r"_{2,}|\(\s*\)|\[\s*\]"
    r"|[А-ЯІЇЄҐа-яіїєґ']+[ ]{15,}[.,(]"
    r"|[А-ЯІЇЄҐа-яіїєґ'](?:\.{2,}|…)[А-ЯІЇЄҐа-яіїєґ']"
    r"|[А-ЯІЇЄҐа-яіїєґ']\.{4,}"
    r"|(?<!\S)(?:\.{2,}|…)(?-i:[а-яіїєґ'])"
    r"|[А-ЯІЇЄҐа-яіїєґ']+\s+(?:\.{3}|…)\s+(?-i:[а-яіїєґ'])"
    r"|пропущен\w*\s+(?:букв\w*|літер\w*|буквосполучен\w*|слово|слова|слів|закінчен\w*|склад\w*|префікс\w*|суфікс\w*)"
    r"|(?:допис\w*|встав\w*|впиш\w*)[^.!?\n]{0,35}пропущен\w*"
    r"|доповн\w*[^.!?\n]{0,25}(?:речен\w*|текст\w*|прислів\w*|діалог\w*)"
    r"|щоб[^.!?\n]{0,35}слова[^.!?\n]{0,35}пов'язан\w*"
    r"|(?:постав\w*|встав\w*|вжи\w*|ужи\w*|запиш\w*|змін\w*)[^.!?\n]{0,55}"
    r"(?:[ув]\s+(?:потрібн|відповідн|правильн)\w*\s+форм|початков\w*\s+форм)"
    r"|(?:вибер\w*|обер\w*)[^.!?\n]{0,35}"
    r"(?:правильн\w*\s+(?:варіант|форм|слово|відповід)|потрібн\w*\s+(?:форм|слово|варіант|букв|літер|закінчен))"
    r"|[А-ЯІЇЄҐа-яіїєґ']+(?:\s*/\s*[А-ЯІЇЄҐа-яіїєґ']+){2,}",
    re.IGNORECASE,
)
NUMBERED_SLASH_CHOICE = re.compile(r"(?m)^\s*\d+[.)]\s+[^\n]*[А-ЯІЇЄҐа-яіїєґ']+\s*/\s*[А-ЯІЇЄҐа-яіїєґ']+")
NUMBERED_SLASH_CHOICE_SINGLE = re.compile(
    r"(?m)^[ \t]*\d+[.)][ \t]+(?:"
    r"[^\n]*\b[А-ЯІЇЄҐа-яіїєґ']{2,}[ \t]+/[ \t]+[А-ЯІЇЄҐа-яіїєґ']{2,}\b"
    r"|[А-ЯІЇЄҐа-яіїєґ']{2,}/[А-ЯІЇЄҐа-яіїєґ']{2,}[.,!?;:]?[ \t]*$"
    r")"
)

# Substitution in brackets (e.g. «замінюючи пояснення в дужках», «розкрийте дужки»).
# Arithmetic parentheses («використовуючи знаки арифметичних дій ... і дужки») are excluded.
BRACKET_SUBSTITUTION = re.compile(
    r"розкри\w*[^.!?\n]{0,30}дужки"
    r"|(?:замін\w*|постав\w*|змін\w*|вибер\w*|обер\w*|використ\w*)[^.!?\n]{0,55}"
    r"(?:[ув]\s+дужках|з\s+дужок|із\s+дужок)"
    r"|(?:подан\w*|слова|поясненн\w*|дієслов\w*|іменник\w*|прикметник\w*)\s+[ув]\s+дужках",
    re.IGNORECASE,
)

# Jumbled words (e.g. «розсипані прислів'я», «Склади речення зі слів», «Поставте слова у правильному порядку»).
JUMBLED_WORDS = re.compile(
    r"розсипан\w*"
    r"|переплутан\w*"
    r"|(?:склад\w*|утвор\w*|збер\w*|побуду\w*)[^.!?\n]{0,30}"
    r"(?:зі\s+слів|із\s+слів|з\s+(?:поданих|окремих|розсипаних)\s+слів|із\s+(?:поданих|окремих|розсипаних)\s+слів)"
    r"|віднов\w*[^.!?\n]{0,30}порядок\s+слів"
    r"|(?:постав\w*|розташу\w*|розміст\w*|запиш\w*)[^.!?\n]{0,30}правильн\w*\s+порядк"
    r"|\bunscramble\b|put\s+the\s+words\s+in\s+(?:the\s+)?correct\s+order",
    re.IGNORECASE,
)


def _normalize_for_marks(text: str) -> str:
    """Strip stress marks, normalize apostrophes and rejoin Cyrillic line-break hyphens."""
    cleaned = text.replace("\u0301", "").replace("’", "'").replace("ʼ", "'")
    return re.sub(r"([А-ЯІЇЄҐа-яіїєґ])-[ \t]*\n[ \t]*([а-яіїєґ])", r"\1\2", cleaned)


def defective_page_marks(text: str) -> list[str]:
    """Rule 1 whole-page exclusion kinds for one textbook chunk; [] means the page stays."""
    norm = _normalize_for_marks(text)
    no_rules = HORIZONTAL_RULE_LINE.sub("", norm)
    flat = re.sub(r"(?<!\n)\n(?!\s*\n)", " ", no_rules)
    kinds: set[str] = set()
    if ERROR_CORRECTION.search(flat):
        kinds.add("error_correction")
    if PUNCTUATION_RESTORATION.search(flat):
        kinds.add("punctuation_or_boundary_restoration")
    if (
        FORM_CHOICE_OR_GAP.search(flat)
        or NUMBERED_SLASH_CHOICE_SINGLE.search(norm)
        or len(NUMBERED_SLASH_CHOICE.findall(norm)) >= 2
    ):
        kinds.add("form_choice_or_gap_drill")
    if BRACKET_SUBSTITUTION.search(flat):
        kinds.add("bracket_substitution")
    if JUMBLED_WORDS.search(flat):
        kinds.add("jumbled_words")
    return sorted(kinds)


def has_error_correction(text: str) -> bool:
    """True when a textbook chunk carries any Rule 1 defective-text or error-correction mark."""
    return bool(defective_page_marks(text))


def classify_passage(readers: Any, text: str) -> list[str]:
    """Whole-page Rule 1 exclusion kinds (kept for certifier import compatibility)."""
    return defective_page_marks(text)


# ---------------------------------------------------------------------- Rule 2: scopes inside a textbook page

SPEECH_OPEN = re.compile(r"(?:^|(?<=[.!?…]))[ \t]*[—–―-][ \t]+(?=[А-ЯІЇЄҐ])", re.MULTILINE)
SPEECH_CLOSE = re.compile(r"[,.!?…][ \t]+[—–―-][ \t]|\n[ \t]*\n|[.!?…»][ \t]*(?=\n)")
SPEAKER_LINE = re.compile(r"^[ \t]*[А-ЯІЇЄҐ][а-яіїєґ'’]+:[ \t]+")
SPEAKER_REPLY_AFTER = re.compile(r"[ \t]+[—–―][ \t]+[А-ЯІЇЄҐ]")
SENTENCE_SPAN = re.compile(r"[^.!?…]+[.!?…]+[»\"”)]*", re.DOTALL)
TOKEN = re.compile(r"[А-ЯІЇЄҐа-яіїєґ'’́]+")
# Closed list of Ukrainian textbook task verbs whose imperative instructs the pupil.
TASK_VERB_LEMMAS = frozenset(
    {
        "прочитати",
        "записати",
        "списати",
        "переписати",
        "дописати",
        "вписати",
        "виписати",
        "підкреслити",
        "обвести",
        "позначити",
        "визначити",
        "виконати",
        "виконувати",
        "поставити",
        "вставити",
        "розставити",
        "доповнити",
        "замінити",
        "вибрати",
        "обрати",
        "виправити",
        "відредагувати",
        "редагувати",
        "перевірити",
        "порівняти",
        "пояснити",
        "обґрунтувати",
        "довести",
        "обговорити",
        "переказати",
        "скласти",
        "утворити",
        "побудувати",
        "перекласти",
        "відповісти",
        "поділити",
        "розподілити",
        "згрупувати",
        "поєднати",
        "зіставити",
        "проаналізувати",
        "розібрати",
        "провідміняти",
        "прослухати",
        "повторити",
        "запам'ятати",
        "з'ясувати",
        "поміркувати",
        "описати",
        "навести",
        "оцінити",
        "опрацювати",
        "розв'язати",
        "обчислити",
        "пригадати",
        "сформулювати",
        "прокоментувати",
        "переглянути",
        "розглянути",
        "виділити",
        "установити",
        "встановити",
        "відновити",
    }
)

HEADING_LINE = re.compile(
    r"^\s*(?:§\s*\d+|(?:урок|розділ|тема|частина|параграф|заняття|дієслово\s+дня|словник|словничок"
    r"|unit|lesson|chapter|module|section|key\s+vocabulary)\b)",
    re.IGNORECASE,
)
BARE_SECTION_HEADER = re.compile(
    r"^\s*(?:§\s*\d+|(?:урок|розділ|тема|частина|параграф|заняття|unit|lesson|chapter|module|section)\s+\d+)"
    r"[.:—–\s]*$",
    re.IGNORECASE,
)
RULE_HEADER = re.compile(r"^\s*(?:правило|запам'ятайте?|зауважте)\b", re.IGNORECASE)
ANSWER_KEY_HEADER = re.compile(
    r"^\s*(?:"
    r"(?:відповіді|відповідь|ключі?)"
    r"(?:[ \t]+(?:до[ \t]+(?:вправ[аи]?|завдан(?:ь|ня))|на[ \t]+(?:за)?питання))?"
    r"(?:[ \t]*[:—–-]?[ \t]*(?:(?:вправ[аи]?|завдан(?:ь|ня)|урок(?:у|ів)?)[ \t]*)?(?:№[ \t]*)?\d+(?:[ \t]*[-–—,][ \t]*(?:№[ \t]*)?\d+)*)?"
    r"|(?:answer[ \t]+key|answers)"
    r"(?:[ \t]*[:—–-]?[ \t]*(?:(?:exercises?|tasks?|units?|lessons?)[ \t]*)?\d+(?:[ \t]*[-–—,][ \t]*\d+)*)?"
    r")[ \t.:—–-]*$",
    re.IGNORECASE,
)
WORKED_ANSWER = re.compile(
    r"^\s*(?:зразок(?:\s+(?:відповіді|виконання))?|model\s+answer)(?:[ \t.:—–-]|$)",
    re.IGNORECASE,
)
TASK_HEADER = re.compile(r"^\s*(?:завдання|вправа|вправи)\b", re.IGNORECASE)
ENGLISH_TASK = re.compile(
    r"^\s*(?:\d+[.)]?\s+)?(?:translate|fill|choose|complete|answer|listen|repeat|read|write|match|put|make"
    r"|use|find|insert|open|look|say|practi[cs]e|try|conjugate|decline|form|change|replace|underline|circle)\b",
    re.IGNORECASE,
)
LEADING_TASK_TAB = re.compile(r"^\s*\d+\*?[.)]?\t")
WIDE_COLUMN_SPLIT = re.compile(r" {5,}")
LATIN_LETTER = re.compile(r"[A-Za-z]")
# Lowercase or numbered vocabulary headword line in a learner book (e.g. `685. проєкт`, `норма́льно`).
LEARNER_HEADWORD_LINE = re.compile(r"^(?:\d+\.\s+)?[а-яіїєґ'`’ʼ\u0301-]+(?:[,;/=\s]+[а-яіїєґ'`’ʼ\u0301-]+){0,5}$")
DIALOGUE_LINE = re.compile(r"[ \t]*[—–―-]")
BLOCK_BREAK_LINE = re.compile(r"^\s*(?:\d+\*?[.)]?\s+|•|[—–―-]\s+)")


def _is_all_caps_line(plain_line: str) -> bool:
    letters = [c for c in plain_line if c.isalpha()]
    return len(letters) >= 2 and all(c.isupper() for c in letters)


def _is_rule_table_line(line: str) -> bool:
    """True for pipe tables, non-leading-number tabs, 3+ column tables, or 2-column Ukrainian tables.

    A two-column Ukrainian + English parallel layout (e.g. ULP notes) or a verbatim ULP parallel
    repeat is NOT a rule table.
    """
    if "|" in line:
        return True
    no_task_tab = LEADING_TASK_TAB.sub("", line)
    if "\t" in no_task_tab.strip():
        return True
    cols = WIDE_COLUMN_SPLIT.split(line.strip())
    if len(cols) >= 3:
        return True
    if len(cols) == 2:
        left, right = cols
        if LATIN_LETTER.search(right):
            return False
        return left.replace("\u0301", "") != right.replace("\u0301", "")
    return False


def _speech_spans(text: str) -> list[tuple[int, int]]:
    """Character speech: dialogue dashes, speaker-name lines (ULP dialogues), and turns followed by a reply dash."""
    spans: list[tuple[int, int]] = []
    for opening in SPEECH_OPEN.finditer(text):
        close = SPEECH_CLOSE.search(text, opening.end())
        spans.append((opening.end(), close.start() + 1 if close else len(text)))

    lines: list[tuple[int, int, str]] = []
    offset = 0
    for line in text.split("\n"):
        end = offset + len(line)
        lines.append((offset, end, line))
        offset = end + 1

    in_speaker = False
    for start, end, line in lines:
        stripped = line.strip()
        if not stripped:
            in_speaker = False
            continue
        plain_line = line.replace("\u0301", "").replace("’", "'").replace("ʼ", "'")
        if ANSWER_KEY_HEADER.match(plain_line) or HEADING_LINE.match(plain_line):
            in_speaker = False
            continue
        if SPEAKER_LINE.match(plain_line):
            in_speaker = True
            spans.append((start, end))
            continue
        if in_speaker:
            if line[0] in " \t":
                spans.append((start, end))
            else:
                in_speaker = False
    return spans


def _is_task_imperative(readers: Any, sentence: str) -> bool:
    """True only when the sentence contains an imperative of the closed list of textbook task verbs."""
    for token in TOKEN.findall(sentence):
        word = token.replace("\u0301", "").lower().replace("’", "'").replace("ʼ", "'")
        for row in readers.analyses(word):
            if not is_clean(row["tags"]):
                continue
            parts = tag_parts(row["tags"])
            if parts[0] == "verb" and "impr" in parts and row["lemma"] in TASK_VERB_LEMMAS:
                return True
    return False


def _block_end(lines: list[tuple[int, int, str]], index: int, total: int) -> int:
    """End offset of a rule or worked-answer block (stops at blank line, new task/heading/dialogue)."""
    for start, _end, line in lines[index + 1 :]:
        if not line.strip():
            return start
        plain_line = line.replace("\u0301", "").replace("’", "'").replace("ʼ", "'")
        if (
            _is_all_caps_line(plain_line)
            or HEADING_LINE.match(plain_line)
            or TASK_HEADER.match(plain_line)
            or BLOCK_BREAK_LINE.match(plain_line)
        ):
            return start
    return total


def _segment_spans(text: str) -> list[tuple[int, int]]:
    """Split text into sentence-scanning segments that never cross blank lines or dialogue-turn starts."""
    breaks = [0]
    for m in re.finditer(
        r"\n[ \t]*\n|(?<=\n)(?=[ \t]*[—–―-][ \t]+)|(?<=\n)(?=[ \t]*[А-ЯІЇЄҐ][а-яіїєґ'’]+:[ \t]+)|(?<=:)[ \t]*\n",
        text,
    ):
        breaks.append(m.start())
        breaks.append(m.end())
    breaks.append(len(text))
    uniq = sorted(set(breaks))
    return [(a, b) for a, b in itertools.pairwise(uniq) if a < b and text[a:b].strip()]


def excluded_scopes(readers: Any, text: str) -> list[dict[str, Any]]:
    """Every excluded Rule 2 scope inside one textbook chunk, with offsets into the unmodified text."""
    scopes: list[dict[str, Any]] = []
    lines: list[tuple[int, int, str]] = []
    offset = 0
    for line in text.split("\n"):
        end = offset + len(line)
        lines.append((offset, end, line))
        offset = end + 1

    expect_subtitle = False
    for index, (start, end, line) in enumerate(lines):
        plain_line = line.replace("\u0301", "").replace("’", "'").replace("ʼ", "'")
        stripped = plain_line.strip()
        if expect_subtitle:
            expect_subtitle = False
            if stripped and not DIALOGUE_LINE.match(line):
                scopes.append({"kind": "heading", "start": start, "end": end})
        if _is_all_caps_line(plain_line):
            scopes.append({"kind": "heading", "start": start, "end": end})
        if HEADING_LINE.match(plain_line):
            scopes.append({"kind": "heading", "start": start, "end": end})
            if BARE_SECTION_HEADER.match(plain_line):
                expect_subtitle = True
        if _is_rule_table_line(line):
            scopes.append({"kind": "rule_table", "start": start, "end": end})
        if RULE_HEADER.match(plain_line):
            scopes.append({"kind": "rule_table", "start": start, "end": _block_end(lines, index, len(text))})
        if ANSWER_KEY_HEADER.match(plain_line):
            scopes.append({"kind": "answer_key", "start": start, "end": len(text)})
        elif WORKED_ANSWER.match(plain_line):
            scopes.append({"kind": "answer_key", "start": start, "end": _block_end(lines, index, len(text))})
        if TASK_HEADER.match(plain_line) or ENGLISH_TASK.match(plain_line):
            scopes.append({"kind": "task", "start": start, "end": end})

    speech = _speech_spans(text)
    for seg_start, seg_end in _segment_spans(text):
        for match in SENTENCE_SPAN.finditer(text, seg_start, seg_end):
            raw = match.group(0)
            start = match.start() + len(raw) - len(raw.lstrip())
            content_start = match.start() + len(raw) - len(raw.lstrip(" \t\r\n—–―-"))
            if any(a <= content_start < b for a, b in speech):
                continue
            if SPEAKER_REPLY_AFTER.match(text, match.end()):
                continue
            if raw.rstrip('»"”) \t').endswith("?") or _is_task_imperative(readers, raw):
                scopes.append({"kind": "pupil_prompt", "start": start, "end": match.end()})
    return scopes


def scope_hits(readers: Any, text: str, start: int, end: int) -> list[str]:
    """Kinds of the excluded scopes a span intersects."""
    return sorted({s["kind"] for s in excluded_scopes(readers, text) if s["start"] < end and start < s["end"]})


# ---------------------------------------------------------------------- Rule 3: dictionary & literature

DICT_EXCLUDED_MARKER = re.compile(r"//|\|\||[◇♦]|образно\.|[ув]\s+порівн\.", re.IGNORECASE)
DICT_REGISTER_EXCLUDE = re.compile(
    r"(?<![\w-])(?:діал|діялект|заст|арх|старовин|обл|церк|жарг|вульг|лайл)\.",
    re.IGNORECASE,
)
DICT_ATTRIBUTION = re.compile(r"\s*\(([^()]{1,120})\)")
DICT_RUSSIAN_TRANSLATION = re.compile(
    r"(?<![А-ЯІЇЄҐа-яіїєґ])(?:пер(?:екл)?\.|переклад(?:ач\w*)?(?![А-ЯІЇЄҐа-яіїєґ]))"
    r"|(?<![А-ЯІЇЄҐа-яіїєґ])з\s+рос\.",
    re.IGNORECASE,
)
DICT_ANONYMOUS_SOURCE = re.compile(
    r"^(?:і?з\s+(?:газ\.|навч\.\s*літ\.|наук\.\s*літ\.|журн\.|усн\.\s*мови|нар\.|фольк|інтернет|словн\.|розм\.|підруч|літоп)"
    r"|прислів'я|приказк|нар\.\s*(?:тв\.|пісн|казк)|укр\.\s*нар\.|фольк\.|пор\.|див\.)",
    re.IGNORECASE,
)
RUSSIAN_OR_SOVIET_AUTHOR = re.compile(
    r"(?<![А-ЯІЇЄҐа-яіїєґ])(?:"
    r"пушкін[а-яіїєґ]{0,3}|толст(?:ой|ого|ому|им|ім)|горьк[а-яіїєґ]{1,4}|чехов[а-яіїєґ]{0,3}"
    r"|лермонтов[а-яіїєґ]{0,3}|тургенєв[а-яіїєґ]{0,3}|достоєвськ[а-яіїєґ]{1,3}|маяковськ[а-яіїєґ]{1,3}"
    r"|некрасов[а-яіїєґ]{0,3}|крилов[а-яіїєґ]{0,3}|шолохов[а-яіїєґ]{0,3}|бєлінськ[а-яіїєґ]{1,3}"
    r"|чернишевськ[а-яіїєґ]{1,3}|добролюбов[а-яіїєґ]{0,3}|герцен[а-яіїєґ]{0,3}|салтиков[а-яіїєґ]{0,3}"
    r"|гончаров[а-яіїєґ]{0,3}|фадєєв[а-яіїєґ]{0,3}|твардовськ[а-яіїєґ]{1,3}"
    r"|к\.\s*симонов[а-яіїєґ]{0,3}|(?<!м\.\s)симонов[а-яіїєґ]{0,3}|блок(?:а|у|ом|ові)?|єсенін[а-яіїєґ]{0,3}"
    r"|паустовськ[а-яіїєґ]{1,3}|гогол[ьяеюі][а-яіїєґ]{0,2}|(?:[мо]\.\s*)?островськ[а-яіїєґ]{1,3}"
    r"|фурманов[а-яіїєґ]{0,3}|лихоносов[а-яіїєґ]{0,3}|драбкін[а-яіїєґ]{1,3}|богучаров[а-яіїєґ]{0,3}"
    r"|в\.\s*добровольськ[а-яіїєґ]{1,3}|воскобойников[а-яіїєґ]{0,3}|с\.\s*іванов(?:а|у|ом|ові|и)?"
    r"|(?:б\.\s*)?камов[а-яіїєґ]{0,3}|м\.\s*колесников[а-яіїєґ]{0,3}|стаднюк[а-яіїєґ]{0,3}"
    r"|в\.\s*попов(?:а|у|ом|ові|и)?|панфьоров[а-яіїєґ]{0,3}"
    r"|лен[іi]н[а-яіїєґ]{0,3}|стал[іi]н[а-яіїєґ]{0,3}|маркс[а-яіїєґ]{0,3}|енгельс[а-яіїєґ]{0,3}"
    r"|кпрс|рад\.\s*україн[аиіуою]|комуніст\s+україни"
    r")(?![А-ЯІЇЄҐа-яіїєґ])",
    re.IGNORECASE,
)
BIBLIO_PART = re.compile(
    r"^(?:[IVXLCDM]+|\d[\d\s–-]*|(?:т|вип|ч|кн|с|вид|зібр|тв)\.\s*\d*)$",
    re.IGNORECASE,
)
VERSE_CAP = re.compile(r"[,;:]\s+([А-ЯІЇЄҐ][а-яіїєґ'’]+)")
VTS_HOMONYM_MARK = re.compile(r"(?<!\S)[IVX]+\s+")
VTS_SENSE_MARK = re.compile(r"(?<!\S)\d{1,2}》\s*")
SUM20_HOMONYM_MARK = re.compile(r"(?:^|\s)[А-ЯІЇЄҐ][А-ЯІЇЄҐ'’\u0301-]+[¹²³⁴⁵⁶⁷⁸⁹]")
SUM20_SENSE_MARK = re.compile(r"(?<![\w.])\d{1,2}\.\s+")


def _parse_dict_attribution(raw_attr: str) -> tuple[str | None, str | None]:
    """Extract (author, optional_work) from a dictionary parenthetical attribution."""
    parts = [part.strip() for part in raw_attr.split(",") if part.strip()]
    if not parts:
        return None, None
    author = parts[0]
    if len(author) < 3 or not author[0].isupper() or not WORD.search(author):
        return None, None
    work = None
    if len(parts) >= 2:
        candidate = parts[1]
        if not BIBLIO_PART.match(candidate) and WORD.search(candidate):
            work = candidate
    return author, work


def _has_verse_break(readers: Any, text: str) -> bool:
    """A capitalized non-proper word right after a comma, semicolon or colon marks a verse line break."""
    plain = text.replace("\u0301", "")
    for match in VERSE_CAP.finditer(plain):
        word = match.group(1)
        lower = word.lower().replace("’", "'").replace("ʼ", "'")
        proper = any("prop" in tag_parts(r["tags"]) for r in readers.analyses(word))
        common = any(is_clean(r["tags"]) for r in readers.analyses(lower))
        if common or not proper:
            return True
    return False


# ---------------------------------------------------------------------- Store readers & corpus gates


def passage_row(readers: Any, row_id: int, table: str = "textbooks") -> dict[str, Any] | None:
    """Load one passage row from an admitted table."""
    if table == "tatoeba":
        selected: dict[str, Any] | None = readers.tatoeba.get(row_id)
        return selected
    if table == "textbooks":
        row = readers.sources.execute(
            "SELECT id, chunk_id, source_file, grade, title, author, author_uk, text FROM textbooks WHERE id=?",
            (row_id,),
        ).fetchone()
        if row is None:
            return None
        tb_keys = ("id", "chunk_id", "source_file", "grade", "title", "author", "author_uk", "text")
        return {"table": "textbooks", **dict(zip(tb_keys, row, strict=True))}
    if table == "sum20_articles":
        row = readers.sources.execute(
            "SELECT id, headword, article_text, quarantine_reason FROM sum20_articles WHERE id=?",
            (row_id,),
        ).fetchone()
        if row is None:
            return None
        return {
            "table": "sum20_articles",
            "id": row[0],
            "headword": row[1],
            "text": row[2],
            "quarantine_reason": row[3] or "",
        }
    if table == "sum20_mirror_articles":
        row = readers.sources.execute(
            "SELECT id, headword, article_text FROM sum20_mirror_articles WHERE id=?",
            (row_id,),
        ).fetchone()
        if row is None:
            return None
        return {"table": "sum20_mirror_articles", "id": row[0], "headword": row[1], "text": row[2]}
    if table == "slovnyk_me_entries":
        row = readers.sources.execute(
            "SELECT id, word, dictionary_slug, use_role, sovietization_risk, text FROM slovnyk_me_entries WHERE id=?",
            (row_id,),
        ).fetchone()
        if row is None:
            return None
        vts_keys = ("id", "word", "dictionary_slug", "use_role", "sovietization_risk", "text")
        return {"table": "slovnyk_me_entries", **dict(zip(vts_keys, row, strict=True))}
    if table == "literary_texts":
        row = readers.sources.execute(
            "SELECT id, chunk_id, source_file, author, work, genre, language_period, text "
            "FROM literary_texts WHERE id=?",
            (row_id,),
        ).fetchone()
        if row is None:
            return None
        lit_keys = ("id", "chunk_id", "source_file", "author", "work", "genre", "language_period", "text")
        return {"table": "literary_texts", **dict(zip(lit_keys, row, strict=True))}
    return None


def in_example_corpus(row: dict[str, Any]) -> bool:
    table = row.get("table", "textbooks")
    if table == "tatoeba":
        return checked_tatoeba({k: v for k, v in row.items() if k != "table"})
    if table == "textbooks":
        sf = row.get("source_file") or ""
        if sf.startswith(PRIVATE_SOURCE_PREFIXES):
            return False
        return row["grade"] in SCHOOL_GRADES or sf in LEARNER_BOOKS
    if table == "sum20_articles":
        return not (row.get("quarantine_reason") or "")
    if table == "sum20_mirror_articles":
        return True
    if table == "slovnyk_me_entries":
        return (
            row.get("dictionary_slug") == "vts"
            and row.get("use_role") == "reference"
            and row.get("sovietization_risk") == 0
        )
    if table == "literary_texts":
        author = (row.get("author") or "").strip()
        work = (row.get("work") or "").strip()
        return (
            row.get("language_period") == "modern"
            and row.get("genre") in LITERARY_GENRES
            and bool(author)
            and bool(work)
            and not RUSSIAN_OR_SOVIET_AUTHOR.search(author)
        )
    return False


def attribution(row: dict[str, Any], *, author: str | None = None, work: str | None = None) -> str:
    table = row.get("table", "textbooks")
    if table == "tatoeba":
        return f"Tatoeba, речення {row['id']}, {row['contributor']}, {row['license']}"
    if table in DICT_TABLES:
        head = f"{author}, {work}" if author and work else (author or "")
        parts = [part for part in (head, SOURCE_LABELS[table]) if part]
        return " · ".join(parts)
    if table == "literary_texts":
        parts = [part for part in ((row.get("author") or "").strip(), (row.get("work") or "").strip()) if part]
        return " · ".join(parts)
    tb_author = row["author_uk"] or row["author"] or ""
    parts = [part for part in (tb_author, row["source_file"], row["title"]) if part]
    return " · ".join(parts)


# ---------------------------------------------------------------------- Sentence & level checks

SENTENCE = re.compile(r"[А-ЯІЇЄҐ][^.!?\n]*[.!?]")
DICT_SENTENCE = re.compile(r"[А-ЯІЇЄҐ][^.!?\n]+[.!?]?")
SENTENCE_NOISE = re.compile(
    r"[A-Za-z]"  # Latin letters / lookalikes
    r"|  "  # double space (gap or column break)
    r"|/|_{2,}|\.{2,}|…"  # slash choices, blank gaps, ellipses
    r"|[()\[\]{}]"  # brackets / editorial insertions / parentheticals
    r"|[•▪●◦►*·■□◆◇♦@#^~|\\<>+=№§®©™\x00-\x08\x0b\x0c\x0e-\x1f\x7f\ufffd]"  # scanning noise / icons / control chars
    r"|[а-яіїєґ][А-ЯІЇЄҐ]|[А-ЯІЇЄҐ]{2}[а-яіїєґ]"  # OCR mixed-case noise (УкрАЇНА, ПРостого)
    r"|[0-9][А-ЯІЇЄҐа-яіїєґ]|[А-ЯІЇЄҐа-яіїєґ][0-9]"  # digits glued to letters
)
TWO_SPEAKERS_LINE = re.compile(r"[.!?][ \t]+[—–―-][ \t]*[А-ЯІЇЄҐ]")
NEWLINE_SPEAKER_TURN = re.compile(r"\n[ \t]*[—–―-][ \t]*")
INLINE_SPEAKER_LABEL = re.compile(r"[А-ЯІЇЄҐ][а-яіїєґ'’]+:[ \t]+")


def display_text(text: str) -> str:
    """Render a verbatim stored sentence with printed line wraps collapsed to one space."""
    joined = re.sub(r"([А-ЯІЇЄҐа-яіїєґ])-[ \t]*\r?\n[ \t]*([а-яіїєґ])", r"\1\2", text)
    return re.sub(r"[ \t]*\r?\n[ \t]*", " ", joined).strip()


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


def _blocks_subject_name(readers: Any, then: str) -> bool:
    """True when `then` marks a sentence-initial word as a head noun or non-subject rather than a
    singular subject name: an oblique-only non-pronoun noun («Роман Франка», «Том поезій»,
    «Слава Україні») or a plural-only verb («Роман купили», «Том відкрили»)."""
    if not then:
        return False
    analyses = [r for r in readers.analyses(then) if not nonstandard(r["tags"])]
    if not analyses:
        return False
    if all(
        tag_parts(r["tags"])[0] == "noun" and "pron" not in tag_parts(r["tags"]) and "v_naz" not in tag_parts(r["tags"])
        for r in analyses
    ):
        return True
    return all(
        tag_parts(r["tags"])[0] == "verb" and "p" in tag_parts(r["tags"]) and "s" not in tag_parts(r["tags"])
        for r in analyses
    )


def _is_name(
    readers: Any,
    written: str,
    *,
    opens: bool,
    number: bool = False,
    then: str = "",
    after_numeral: bool = False,
) -> bool:
    """A name: VESUM prints the capitalised spelling with a `prop` tag, or knows the word in neither case.

    A word VESUM does not know is no name after a number («800 Н») or in capitals only.
    Where any word takes a capital (`opens`), an ordinary reading of the spelling wins («Віра», «Риби»),
    unless:
    - the ordinary reading is only an oblique noun form while the name stands in its citation form
      («Київ» / кий, «Адамі» / адам);
    - a first name in its nominative citation form stands before the next name in the nominative
      («Мері Кей»); or
    - a first name in its nominative citation form («Том», «Мері») has only non-pronoun noun ordinary
      readings and is not followed by a numeral («Том 2», «Том II»), an oblique-only noun modifier
      («Роман Франка», «Том поезій», «Слава Україні»), or a plural-only verb («Роман купили»).
    """
    lower = written.lower()
    if written == lower:
        return False
    capital, ordinary = readers.analyses(written), [r for r in readers.analyses(lower) if is_clean(r["tags"])]
    names = [r for r in capital if "prop" in tag_parts(r["tags"]) and not nonstandard(r["tags"])]
    if not opens:
        unknown = not (capital or readers.analyses(lower))
        return bool(names) or (unknown and not number and written[1:].islower())
    if not ordinary:
        return bool(names)
    fnames = [r for r in names if r["lemma"] == written and {"prop", "fname", "v_naz"} <= set(tag_parts(r["tags"]))]
    if fnames:
        if then[:1].isupper():
            following = readers.analyses(then)
            if not following or any({"prop", "v_naz"} <= set(tag_parts(r["tags"])) for r in following):
                return True
        if (
            not after_numeral
            and all(tag_parts(r["tags"])[0] == "noun" and "pron" not in tag_parts(r["tags"]) for r in ordinary)
            and not _blocks_subject_name(readers, then)
        ):
            return True
    oblique = all(
        tag_parts(r["tags"])[0] == "noun" and not {"pron", "v_naz"} & set(tag_parts(r["tags"])) for r in ordinary
    )
    return oblique and any(r["lemma"] == written for r in names)


def _words_to_know(readers: Any, text: str, forms: set[str]) -> list[str]:
    """The words the reader must know: all but the card's own forms, measure signs and names."""
    plain_text = text.replace("\u0301", "")
    out = []
    for m in WORD.finditer(plain_text):
        [written] = _written(m[0])
        before = plain_text[: m.start()].rstrip(" —–-")
        opens = not before or before[-1] in '.!?:«"“„'
        rest = plain_text[m.end() :]
        after = WORD.match(plain_text, m.end() + 1) if rest.startswith(" ") else None
        then = _written(after[0])[0] if after else ""
        after_numeral = bool(re.match(r"\s+(?:\d|[IVXLCDM]+\b)", rest))
        if {written, written.lower()} & forms or written in MEASURE_SIGNS:
            continue
        if _is_name(
            readers,
            written,
            opens=opens,
            number=before[-1:].isdigit(),
            then=then,
            after_numeral=after_numeral,
        ):
            continue
        out.append(written.lower())
    return out


def above_level_flag(raw: Any) -> dict[str, Any] | None:
    """The recorded one word above the level, `{word, recognisable[, meaning]}`, or None when malformed.

    `meaning` is `{lemma, locator, definition_sha256[, pointer]}`. Where the article of the word only points to
    another word («див. прилітати»), `pointer` is the place of that note and `locator` lies in the other article.
    """
    if not isinstance(raw, dict) or not set(raw) <= {"word", "recognisable", "meaning"}:
        return None
    word, meaning = raw.get("word"), raw.get("meaning")
    if not isinstance(word, str) or _words(word) != [word] or type(raw.get("recognisable")) is not bool:
        return None
    if meaning is not None:
        if not isinstance(meaning, dict):
            return None
        place = {"locator", "definition_sha256"}
        pointer = meaning.get("pointer", dict.fromkeys(place, "-"))
        named = {k: v for k, v in meaning.items() if k != "pointer"}
        if not isinstance(pointer, dict) or set(pointer) != place or set(named) != {"lemma", *place}:
            return None
        if not all(isinstance(v, str) and v for v in [*named.values(), *pointer.values()]):
            return None
    return {k: v for k, v in raw.items() if v is not None}


def level_problem(readers: Any, words: list[str], above: dict[str, Any] | None = None) -> str | None:
    """Why `words` are too hard for A1, or None. `above` names the one word both readers let through."""
    unknown = [w for w in words if not a1_readable(readers, [w])]
    if above is None:
        return "sentence_not_a1_readable" if unknown else None
    if unknown != [above["word"]]:
        return "above_level_word_mismatch"
    lemmas = {r["lemma"] for r in readers.analyses(unknown[0]) if is_clean(r["tags"])}
    if not lemmas:
        return "sentence_not_standard_ukrainian"
    # The level belongs to the word whose meaning was approved: «діє» is діяти (B2) there, not дія (B1).
    approved = lemmas & {above.get("meaning", {}).get("lemma")} or lemmas
    if not above["recognisable"] and "B1" not in {readers.puls_level(lemma) for lemma in approved}:
        return "above_level_too_hard"
    return None


def _printed(readers: Any, lemma: str, place: dict[str, str]) -> tuple[str, str] | None:
    """`(source, text)` that УМІФ, СУМ-20 or ВТС print at `place` in an article of `lemma`, if unchanged."""
    from .decisions import parse_at

    locator, source, text = place["locator"], ULIF_GLOSS, ""
    if locator.startswith(f"{ULIF_GLOSS}:"):
        for entry in readers.ulif_entries(lemma):
            if locator == f"{ULIF_GLOSS}:{entry['id']} sense_gloss" and entry["status"] == "ok":
                text = entry["gloss"]
    elif (parsed := parse_at(locator)) and parsed[0] in DICT_TABLES:
        source, row_id, (start, end) = parsed
        row = passage_row(readers, row_id, source)
        if row and in_example_corpus(row) and _words(row.get("headword") or row.get("word") or "") == [lemma]:
            text = row["text"][start:end]
    return (source, text) if text and text_sha256(text) == place["definition_sha256"] else None


def marked_word_gloss(readers: Any, above: dict[str, Any]) -> dict[str, Any] | None:
    """The approved meaning of the marked word as the dictionaries print it today, or None.

    Another word explains it only where its own article points there; a note that only points explains nothing.
    """
    from .build import parse_cross_reference_detail

    meaning = above["meaning"]
    lemma = head = meaning["lemma"]
    if lemma not in {r["lemma"] for r in readers.analyses(above["word"]) if is_clean(r["tags"])}:
        return None
    pointer = None
    if "pointer" in meaning:
        note = _printed(readers, lemma, meaning["pointer"])
        target = parse_cross_reference_detail(note[1], None) if note else None
        if note is None or target is None:
            return None
        head = target["target"]
        pointer = {"source": note[0], "text": note[1], "locator": meaning["pointer"]["locator"], "target": head}
    found = _printed(readers, head, meaning)
    bare = parse_cross_reference_detail(found[1], None) if found else None
    if found is None or (bare and not bare["explained"]):
        return None
    return {
        "lemma": lemma,
        "definition": found[1],
        "definition_locator": meaning["locator"],
        "source": found[0],
        **({"pointer": pointer} if pointer else {}),
    }


def _vesum_known(readers: Any, text: str) -> bool:
    """VESUM has every word as written or in lower case (catches cut-short words like `проєк`, `клієн`)."""
    return all(readers.analyses(word) or readers.analyses(word.lower()) for word in _written(text))


def _standard_spelling(readers: Any, words: list[str]) -> bool:
    """Every word has a modern standard VESUM reading (no archaic, dialectal or nonstandard tag)."""
    for word in words:
        rows = readers.analyses(word)
        if not any(not (set(tag_parts(r["tags"])) & NONSTD) for r in rows):
            return False
    return True


def _left_column_tail(line: str) -> str:
    """For a two-column Ukrainian + English line, return the Ukrainian left column; else the line."""
    cols = WIDE_COLUMN_SPLIT.split(line.strip())
    if len(cols) == 2 and LATIN_LETTER.search(cols[1]):
        return cols[0].rstrip()
    return line.rstrip()


def at_sentence_boundaries(chunk: str, start: int, end: int, *, learner_book: bool = False) -> bool:
    """The span is a whole sentence: a boundary before it and after it, never a wrapped fragment.

    In the closed list of learner books (`learner_book=True`), a sentence that fills its own line(s)
    (ending at the line break or before a parallel English translation column) may follow an English
    translation line or a headword line without end punctuation.
    """
    raw_after = chunk[end:]
    after_line = raw_after.split("\n", 1)[0]
    two_col_english_after = raw_after.startswith("     ") and bool(LATIN_LETTER.search(after_line))
    fills_line_end = not after_line.strip() or two_col_english_after

    i = start - 1
    while i >= 0 and chunk[i] in " \t":
        i -= 1
    if i >= 0 and chunk[i] in "—–―-":
        line_start = chunk.rfind("\n", 0, i) + 1
        if chunk[line_start:i].strip():
            return False
        i = line_start - 1
    if i >= 0 and chunk[i] == "\n":
        nl_count = 0
        prev_nl = i
        while prev_nl >= 0 and chunk[prev_nl] in "\n\r \t":
            if chunk[prev_nl] == "\n":
                nl_count += 1
            prev_nl -= 1
        # A blank line (`\n\n`) opens a new paragraph (e.g. prose after a heading without punctuation).
        if nl_count < 2 and prev_nl >= 0:
            prev_line_start = chunk.rfind("\n", 0, prev_nl) + 1
            prev_tail = _left_column_tail(chunk[prev_line_start : prev_nl + 1])
            if prev_tail and prev_tail[-1] not in ".!?:":
                learner_header_or_english = (
                    learner_book
                    and fills_line_end
                    and (
                        bool(LATIN_LETTER.search(prev_tail)) or bool(LEARNER_HEADWORD_LINE.fullmatch(prev_tail.strip()))
                    )
                )
                if not learner_header_or_english:
                    return False
    elif i >= 0 and chunk[i] not in ".!?:":
        return False
    if two_col_english_after:
        return True
    after = raw_after.lstrip(" \t")
    return not after or after[0] == "\n" or after[0] in '—–―-«"' or after[0].isupper()


def _written(text: str) -> list[str]:
    return [w.replace("’", "'").replace("ʼ", "'") for w in WORD.findall(text.replace("\u0301", ""))]


def _words(text: str, forms: set[str] | None = None) -> list[str]:
    # Proper-name targets carry their source case. Other tokens keep the ordinary vocabulary checks.
    return [w if forms and w in forms else w.lower() for w in _written(text)]


def _wrap_problem(readers: Any, text: str) -> str | None:
    """Validate single-paragraph printed line wraps; reject blank lines, two speakers, or verse.

    A control, format or private-use character left by a scan (a soft hyphen in «де|які») is refused too.
    """
    if any(unicodedata.category(c).startswith("C") for c in text.replace("\n", "")):
        return "sentence_mixed_or_gapped"
    if "\n" not in text:
        return None
    if text.count("\n") > 2 or re.search(r"\n[ \t]*\n", text):
        return "sentence_incomplete"
    if NEWLINE_SPEAKER_TURN.search(text):
        return "sentence_incomplete"
    raw_lines = text.split("\n")
    for idx, line in enumerate(raw_lines):
        if "  " in line.strip() or "\t" in line.strip():
            return "sentence_mixed_or_gapped"
        if idx > 0:
            first_word = WORD.match(line.lstrip().replace("\u0301", ""))
            if first_word and first_word.group(0)[0].isupper():
                word = first_word.group(0)
                lower = word.lower().replace("’", "'").replace("ʼ", "'")
                proper = any("prop" in tag_parts(r["tags"]) for r in readers.analyses(word))
                common = any(is_clean(r["tags"]) for r in readers.analyses(lower))
                if common or not proper:
                    return "sentence_incomplete"
    return None


def sentence_problem(
    readers: Any,
    text: str,
    forms: set[str],
    *,
    chunk: str | None = None,
    start: int | None = None,
    require_a1: bool = True,
    require_vesum_all: bool = False,
    allow_non_dialogue_question: bool = False,
    learner_book: bool = False,
    above: dict[str, Any] | None = None,
) -> str | None:
    """Why a sentence cannot be an example, or None. `chunk`/`start` locate its position."""
    wrap_err = _wrap_problem(readers, text)
    if wrap_err:
        return wrap_err
    normalized = display_text(text) if "\n" in text else text
    plain = normalized.replace("\u0301", "")
    if SENTENCE_NOISE.search(plain):
        return "sentence_mixed_or_gapped"
    if TWO_SPEAKERS_LINE.search(plain) or len(INLINE_SPEAKER_LABEL.findall(plain)) >= 2:
        return "sentence_incomplete"
    if not SENTENCE.fullmatch(normalized):
        return "sentence_incomplete"
    words = _words(normalized, forms)
    if len(words) < MIN_WORDS:
        return "sentence_too_short"
    if len(words) > MAX_WORDS:
        return "sentence_too_long"
    if not set(words) & forms:
        return "sentence_without_lexeme_form"
    if require_vesum_all and not _vesum_known(readers, normalized):
        return "sentence_unknown_vesum_word"
    to_know = _words_to_know(readers, normalized, forms)
    if require_a1:
        level = level_problem(readers, to_know, above)
        if level:
            return level
    elif not _standard_spelling(readers, to_know):
        return "sentence_not_standard_ukrainian"
    if chunk is not None and start is not None:
        if not at_sentence_boundaries(chunk, start, start + len(text), learner_book=learner_book):
            return "sentence_fragment"
        if normalized.endswith("?") and not allow_non_dialogue_question:
            speech = _speech_spans(chunk)
            line = chunk[chunk.rfind("\n", 0, start) + 1 : start]
            in_speech = (
                bool(DIALOGUE_LINE.match(line))
                or any(a <= start < b for a, b in speech)
                or bool(SPEAKER_REPLY_AFTER.match(chunk, start + len(text)))
            )
            if not in_speech:
                return "pupil_prompt"
    return None


def _dictionary_check(
    readers: Any, row: dict[str, Any], text: str, start: int, end: int, forms: set[str]
) -> tuple[str | None, str | None, str | None, bool]:
    """Validate a dictionary quotation span. Returns `(problem, author, work, is_a1)`."""
    article = row["text"]
    table = row["table"]
    # Boundary before the quotation: start of article or after sentence/sense/list punctuation.
    i = start - 1
    while i >= 0 and article[i] in " \t":
        i -= 1
    if i >= 0 and article[i] not in ".!?;:—–-*»)\n":
        return "sentence_fragment", None, None, False

    homonym_re = VTS_HOMONYM_MARK if table == "slovnyk_me_entries" else SUM20_HOMONYM_MARK
    sense_re = VTS_SENSE_MARK if table == "slovnyk_me_entries" else SUM20_SENSE_MARK
    homonym_matches = list(homonym_re.finditer(article, 0, start))
    homonym_start = homonym_matches[-1].start() if homonym_matches else 0
    sense_matches = list(sense_re.finditer(article, homonym_start, start))
    sense_start = sense_matches[-1].end() if sense_matches else homonym_start
    first_sense_start = sense_matches[0].start() if sense_matches else homonym_start

    homonym_prefix = article[homonym_start:start]
    sense_prefix = article[sense_start:start]
    header_prefix = article[homonym_start:first_sense_start]

    if "◇" in homonym_prefix or "♦" in homonym_prefix or "◇" in text or "♦" in text:
        return "dictionary_excluded_marker", None, None, False
    if DICT_EXCLUDED_MARKER.search(sense_prefix) or DICT_EXCLUDED_MARKER.search(text):
        return "dictionary_excluded_marker", None, None, False
    if DICT_REGISTER_EXCLUDE.search(header_prefix) or DICT_REGISTER_EXCLUDE.search(sense_prefix):
        return "dictionary_archaic_or_dialect", None, None, False

    # Reject a dictionary quotation cut in the middle (e.g. taking only the second sentence of a
    # two-sentence quotation after a previous attribution such as `... (М. Коцюбинський); Ніколи досі...`).
    prev_attrs = list(DICT_ATTRIBUTION.finditer(article, sense_start, start))
    if prev_attrs:
        between = article[prev_attrs[-1].end() : start].strip(" \t\n;.,–—-*")
        if between:
            return "sentence_fragment", None, None, False

    attr_match = DICT_ATTRIBUTION.match(article, end)
    if not attr_match:
        return "dictionary_author_missing", None, None, False
    after_attr = article[attr_match.end() :].lstrip(" \t")
    if text[-1] not in ".!?" and after_attr and after_attr[0] not in ".;\n" and not after_attr.startswith(("//", "||")):
        return "sentence_fragment", None, None, False

    raw_attr = attr_match.group(1).strip()
    attr_norm = raw_attr.replace("\u0301", "").replace("’", "'").replace("ʼ", "'")
    if DICT_RUSSIAN_TRANSLATION.search(attr_norm):
        return "dictionary_russian_translation", None, None, False
    if DICT_ANONYMOUS_SOURCE.search(attr_norm):
        return "dictionary_anonymous_source", None, None, False
    if RUSSIAN_OR_SOVIET_AUTHOR.search(attr_norm):
        return "dictionary_russian_or_soviet_author", None, None, False
    author, work = _parse_dict_attribution(raw_attr)
    if not author:
        return "dictionary_author_missing", None, None, False

    wrap_err = _wrap_problem(readers, text)
    if wrap_err:
        return wrap_err, author, work, False
    normalized = display_text(text) if "\n" in text else text
    plain = normalized.replace("\u0301", "")
    if SENTENCE_NOISE.search(plain):
        return "sentence_mixed_or_gapped", author, work, False
    if not DICT_SENTENCE.fullmatch(normalized) or normalized.rstrip()[-1] in ",;:-–—":
        return "sentence_incomplete", author, work, False
    if _has_verse_break(readers, normalized):
        return "dictionary_verse_line_break", author, work, False

    words = _words(normalized, forms)
    if len(words) < MIN_WORDS:
        return "sentence_too_short", author, work, False
    if len(words) > MAX_WORDS:
        return "sentence_too_long", author, work, False
    if not set(words) & forms:
        return "sentence_without_lexeme_form", author, work, False
    to_know = _words_to_know(readers, normalized, forms)
    if not _standard_spelling(readers, to_know):
        return "sentence_not_standard_ukrainian", author, work, False
    return None, author, work, a1_readable(readers, to_know)


# ---------------------------------------------------------------------- Candidates & admission


def candidates(readers: Any, forms: set[str], limit: int = 40) -> list[dict[str, Any]]:
    """Admissible textbook sentences for a lexeme, shortest first (input to the editorial pick)."""
    out: list[dict[str, Any]] = []
    learner_list = tuple(sorted(LEARNER_BOOKS))
    rows = readers.sources.execute(
        "SELECT id FROM textbooks WHERE grade IN (" + ",".join("?" * len(SCHOOL_GRADES)) + ") "
        "OR source_file IN (" + ",".join("?" * len(learner_list)) + ") ORDER BY id",
        (*SCHOOL_GRADES, *learner_list),
    ).fetchall()
    for (row_id,) in rows:
        row = passage_row(readers, row_id)
        assert row is not None
        if not set(_words(row["text"], forms)) & forms:
            continue
        if defective_page_marks(row["text"]):
            continue
        scopes = excluded_scopes(readers, row["text"])
        is_learner_book = (row.get("source_file") or "") in LEARNER_BOOKS
        for match in SENTENCE.finditer(row["text"]):
            if any(sc["start"] < match.end() and match.start() < sc["end"] for sc in scopes):
                continue
            if (
                sentence_problem(
                    readers,
                    match.group(0),
                    forms,
                    chunk=row["text"],
                    start=match.start(),
                    require_vesum_all=is_learner_book,
                    learner_book=is_learner_book,
                )
                is None
            ):
                ref = passage_ref(row, [match.start(), match.end()])
                out.append(
                    {
                        "text": match.group(0),
                        "chunk_sha256": ref["chunk_sha256"],
                        "passage": ref,
                        "attribution": attribution(row),
                    }
                )
    out.sort(key=lambda c: (len(c["text"]), c["passage"]["id"]))
    return out[:limit]


def passage_ref(row: dict[str, Any], span: list[int]) -> dict[str, Any]:
    table = row.get("table", "textbooks")
    ref: dict[str, Any] = {
        "table": table,
        "id": row["id"],
        "chunk_sha256": text_sha256(row["text"]),
        "span": span,
    }
    if table in ("textbooks", "literary_texts"):
        ref["chunk_id"] = row["chunk_id"]
        ref["source_file"] = row["source_file"]
    return ref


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


def review_value(
    card_id: str,
    text: str,
    passage: dict[str, Any],
    sense: dict[str, Any],
    link: str,
    above_level: dict[str, Any] | None = None,
) -> str:
    """The digest an independent review approves: example, passage, card, sense and the meaning-to-forms
    link together (design §6.A.5: an example depends on its sense and on the meaning-to-forms link).
    The word above the level joins only when there is one, so earlier approvals keep their digest."""
    return digest(
        {
            **({"above_level": above_level} if above_level is not None else {}),
            "card_id": card_id,
            "meaning_form_link_sha256": link,
            "text": text,
            "passage": passage,
            "sense_id": sense["sense_id"],
            "definition_sha256": text_sha256(sense["definition"]),
        }
    )


def _passage_digest(passage: dict[str, Any]) -> str | None:
    for key in ("chunk_sha256", "article_sha256", "sha256"):
        val = passage.get(key)
        if isinstance(val, str) and val:
            return val
    return None


def admit(
    readers: Any,
    admission: dict[str, Any],
    card_id: str,
    senses: list[dict[str, Any]],
    forms: set[str],
    link: str,
    *,
    has_readable_first: bool = False,
    has_approved_book: bool = False,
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

    table = passage.get("table")
    if table not in SUPPORTED_TABLES:
        return pending("admission_passage_table_unsupported")
    if table == "tatoeba" and (
        type(passage.get("id")) is not int or set(passage) != {"table", "id", "span", "chunk_sha256"}
    ):
        return pending("admission_passage_changed")
    row = passage_row(readers, passage["id"], table)
    if row is None:
        return pending("admission_passage_missing")
    expected_sha = _passage_digest(passage)
    if expected_sha is None or text_sha256(row["text"]) != expected_sha:
        return pending("admission_passage_changed")
    if table in ("textbooks", "literary_texts") and row["chunk_id"] != passage.get("chunk_id"):
        return pending("admission_passage_changed")
    span = passage.get("span")
    if not isinstance(span, list) or len(span) != 2 or not all(isinstance(x, int) for x in span):
        return pending("admission_text_not_verbatim")
    start, end = span
    if start < 0 or end <= start or end > len(row["text"]) or row["text"][start:end] != text:
        return pending("admission_text_not_verbatim")
    if not in_example_corpus(row):
        return pending("example_outside_corpus")

    dict_author: str | None = None
    dict_work: str | None = None
    literature_second = False
    above: dict[str, Any] | None = None
    if admission.get("above_level") is not None:
        above = above_level_flag(admission["above_level"])
        if above is None:
            return pending("above_level_malformed")
        if has_readable_first:
            return pending("above_level_not_needed")

    if table == "tatoeba":
        if has_approved_book:
            return pending("tatoeba_not_needed_approved_book")
        if admission.get("pair") or span != [0, len(row["text"])] or any(type(x) is not int for x in span):
            return pending("tatoeba_whole_sentence_required")
        problem = sentence_problem(readers, text, forms, require_vesum_all=True, above=above)
        if problem:
            return pending(problem)
    elif table == "textbooks":
        kinds = defective_page_marks(row["text"])
        if kinds:
            return pending("example_in_excluded_scope:" + ",".join(kinds), kinds)
        hits = scope_hits(readers, row["text"], start, end)
        if hits:
            return pending("example_in_excluded_scope:" + ",".join(hits), hits)
        is_learner_book = (row.get("source_file") or "") in LEARNER_BOOKS
        problem = sentence_problem(
            readers,
            text,
            forms,
            chunk=row["text"],
            start=start,
            require_vesum_all=is_learner_book,
            learner_book=is_learner_book,
            above=above,
        )
        if problem:
            return pending(problem)
    elif table in DICT_TABLES:
        problem, dict_author, dict_work, is_a1 = _dictionary_check(readers, row, text, start, end, forms)
        if problem:
            return pending(problem)
    else:
        # literary_texts (modern prose/fable with named Ukrainian author and work).
        if _has_verse_break(readers, text):
            return pending("dictionary_verse_line_break")
        problem = sentence_problem(
            readers, text, forms, chunk=row["text"], start=start, require_a1=False, allow_non_dialogue_question=True
        )
        if problem:
            return pending(problem)
        is_a1 = a1_readable(readers, _words_to_know(readers, display_text(text), forms))
    if table not in ("textbooks", "tatoeba"):
        if above is not None:
            problem = level_problem(readers, _words_to_know(readers, display_text(text), forms), above)
            if problem:
                return pending(problem)
        elif not is_a1:
            if not has_readable_first:
                return pending("literature_example_requires_readable_first")
            literature_second = True
    gloss = None
    if above is not None:
        if "meaning" not in above:
            return pending("marked_word_meaning_missing")
        gloss = marked_word_gloss(readers, above)
        if gloss is None:
            return pending("marked_word_meaning_changed")

    if sense is None or not sense["definition"]:
        return pending("admission_sense_missing")
    value = review_value(card_id, text, passage, sense, link, above)
    review = admission.get("review") or {}
    contributor = admission.get("contributor") or {}
    contributor_model = str(contributor.get("model") or "").strip()
    contributor_family = MODEL_FAMILIES.get(contributor_model)
    reviewer_model = str(review.get("reviewer_model") or "").strip()
    reviewer_family = UKRAINIAN_REVIEWERS.get(reviewer_model)
    if review.get("id") and review.get("verdict") in ("REQUEST_CHANGES", "BLOCKED"):
        # A recorded rejection keeps the pick in the audit with the reviewer's finding.
        return {**pending("admission_review_rejected"), "finding": review.get("finding")}
    has_head = bool(review.get("pinned_head"))
    raw_review_sha = review.get("review_sha256")
    has_review_sha = isinstance(raw_review_sha, str) and bool(SHA256_HEX.fullmatch(raw_review_sha))
    if raw_review_sha is not None and not has_review_sha:
        return pending("admission_review_missing")
    if not review.get("id") or review.get("verdict") != "APPROVE" or not (has_head or has_review_sha):
        # An approval counts only with its task id and either a Git head or the answer file SHA-256.
        return pending("admission_review_missing")
    if not contributor_family or reviewer_family is None or reviewer_family == contributor_family:
        return pending("admission_review_not_independent")
    if review.get("value_sha256") != value:
        # A rewrite after review reopens the decision (design §6.A.5).
        return pending("admission_review_reopened")

    review_out: dict[str, Any] = {
        k: review.get(k) for k in ("id", "reviewer_model", "verdict", "value_sha256", "recorded_at")
    }
    if has_head:
        review_out["pinned_head"] = review["pinned_head"]
    if has_review_sha:
        review_out["review_sha256"] = raw_review_sha

    out: dict[str, Any] = {
        **base,
        "state": "admitted",
        "reason": None,
        "excluded_scope": [],
        "attribution": attribution(row, author=dict_author, work=dict_work),
        "meaning_form_link_sha256": link,
        "value_sha256": value,
        "review": review_out,
    }
    if table == "tatoeba":
        out["tatoeba"] = {k: v for k, v in row.items() if k not in ("text", "table")}
    elif table in DICT_TABLES:
        out["author"] = dict_author
        out["work"] = dict_work
        out["source_label"] = SOURCE_LABELS[table]
        if table == "sum20_mirror_articles":
            out["mirror"] = True
    elif table == "literary_texts":
        out["author"] = row["author"].strip()
        out["work"] = row["work"].strip()
    if above is not None:
        out["above_level"] = {**above, "gloss": gloss}
    if literature_second:
        out["label"] = "literature"
    return out
