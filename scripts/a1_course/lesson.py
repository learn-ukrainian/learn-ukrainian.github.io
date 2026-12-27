"""What a learner hears in a whole A1 lesson: every Ukrainian sentence, the whole right answer, and one voice for each
person of a conversation. The recordings themselves are checked in ``sound``.

A public lesson that is older than these rules stands in ``KNOWN_GAPS`` until somebody repairs it.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from itertools import combinations
from pathlib import Path
from typing import Any

from bs4.element import Tag

from scripts.a1_course.page import ACUTE, BLOCKS, CYRILLIC, HEADINGS, Component, Fault, Page
from scripts.a1_course.sound import GEMINI, conversations, labels
from scripts.a1_course.vowels import letters

TICKET = "#14882"
# Gaps of the lessons that were public before these rules, by rule. More gaps than here fail the lesson, and a repaired
# lesson leaves the list. The list only gets shorter: a new lesson has no gaps.
KNOWN_GAPS: dict[int, dict[str, int]] = {
    2: {"silent": 9, "part": 7},
    3: {"silent": 23, "part": 12, "joined": 5, "voice": 2},
    4: {"silent": 13, "part": 3, "joined": 4, "voice": 7},
    5: {"silent": 6, "part": 3, "voice": 2},
    6: {"silent": 6, "part": 4, "voice": 3},
    7: {"silent": 12, "part": 7},
}

LETTER = f"А-Яа-яЄєІіЇїҐґ{ACUTE}"
# Ukrainian words with the marks between them, up to and with the mark that ends the sentence.
RUN = re.compile(rf"[{LETTER}][{LETTER}'’ʼ,:;–—«»\- ]*(?:\.\.\.|[.!?…]+)?")
ENDS = ".!?…"
# Words in bold, and whether Ukrainian goes on after them, as in “**А де** магази́н?”
BOLD = re.compile(rf"\*\*([^*]+)\*\*(?=(\s*[{LETTER}])?)")
# “Це Іва́н” is a sentence, “Ні́на Ковале́нко” a name.
OPENERS = {"А", "Де", "Він", "Вона́", "Ні", "Так", "Там", "Тут", "Хто", "Це", "Я"}
GAP = re.compile(r"_{3,}|\[blank\]")
# “Це … сік.” and “…, кіт там.” leave a gap too, and so does “How does Mariia finish Я живу́ в …?”
INNER = re.compile(rf"(?:…|\.\.\.)(?=,? [{LETTER}])")
OPEN = re.compile(rf"(?<=[{LETTER}] )(?:…|\.\.\.)(?:\?|(?=[.!”]|$))")
# No sentence for the learner: tiles and choices of an exercise, whose right answer is looked at by itself.
NOT_READ = {"options", "words", "scrambled", "distractors", "video", "src", "url"}
# Who the people of the course are, and who speaks in our recordings. A person or a voice without an entry is not judged.
MEN = {"Andrii", "Dad", "Ivan", "Pavlo", "Dmytro", "Marko", "Denys", "Boy", "Man"}
WOMEN = {"Olena", "Mariia", "Nina", "Mum", "Vira", "Oksana", "Anna", "Girl", "Woman"}
READS = re.compile(r" (?:reads|says|asks|answers|writes)$")  # “Nina reads” in the place of a name is Nina
MEN_VOICES = {"computer-Puck", "computer-dad"}
WOMEN_VOICES = {"computer-Leda", "computer-Zephyr", "computer-olena", "computer-nina", "anna", "halia", "svitlana",
                "andriana", "female-mezzo-senior-warm"}  # fmt: skip
GOOGLE_VOICES = ("computer-Leda", "computer-Puck", "computer-Zephyr")


def _same(text: str) -> tuple[str, bool]:
    """What is heard: the words in their order, and whether the voice asks."""
    return letters(text), "?" in text


def _line(text: str) -> tuple[str, str]:
    """What is printed: the words in their order, and the last mark."""
    return letters(text), (re.search(rf"[{ENDS}]*(?=[^\w{ENDS}]*$)", text) or [""])[0]


def _long(text: str) -> bool:
    """A sentence or a phrase. “А, О.” are letters, and ``sound`` asks for a recording of each single word."""
    found = letters(text).split()
    return len(found) > 1 and any(len(word) > 1 for word in found)


def _whole(run: str) -> bool:
    """Whether Ukrainian words may be a sentence: they begin with a capital letter and are no name. “НЕ КУРИТИ!” is one,
    “Ні́на Ковале́нко” is none, “Це Іва́н” is one. A quoted part of a sentence, as “в Ки́єві”, is outside this rule."""
    words = re.findall(r"[\w'’ʼ\u0301-]+", run)
    name = all(word[0].isupper() and word[1:].islower() for word in words) and words[0] not in OPENERS
    return run[0].isupper() and _long(run) and not name


def sentences(text: str) -> list[str]:
    """The whole Ukrainian sentences in a text, most of which is English, and what stands there like one in bold."""
    found = []
    # A full stop after a phrase in bold belongs to the English sentence around it.
    text = BOLD.sub(lambda bold: bold[1] + ("" if bold[1][-1:] in ENDS or bold[2] or not _long(bold[1]) else "\n"), text)
    for match in RUN.finditer(text):
        run, end = match[0].strip(), text[match.end() : match.end() + 1]
        # After a gap stands only the rest of a sentence: the right answer has all of it.
        if re.search(r"(?:_{3,}|\[blank\])\s*$", text[: match.start()]) or re.search(r"…|\.\.\.", run):
            continue
        # “You might say **Це ма́ма** as you show it”: in bold it may lack its last mark.
        if (run[-1] in ENDS or end == "\n") and _whole(run):
            found.append(run)
    return found


def _place(tag: Tag) -> str:
    heading = tag if tag.name in HEADINGS else tag.find_previous(HEADINGS)
    return " ".join(heading.get_text().split()) if heading else "top of the page"


def _prose(page: Page) -> Iterator[tuple[str, str]]:
    """The place and the text of each block outside the exercises' data, the credits and the links to the next
    lesson. Bold Ukrainian stands in ** as in the data, and a play button with a whole line stands alone: the next button
    is another line."""
    for block in page.soup.select(",".join(f"main {name}" for name in BLOCKS)):
        if block.name in ("footer", "nav") or block.find_parent(["footer", "nav", "astro-island"]):
            continue
        text = ""
        for node in block.find_all(string=True):
            if node.find_parent([*BLOCKS, "astro-island"]) is not block:
                continue
            button = node.find_parent("button")
            line = button.get_text().strip() if button else ""
            if _long(line) and line[-1] in ENDS:
                text += f"\n{node}\n"
            else:
                text += f"**{node}**" if node.strip() and node.find_parent("b", lang="uk") else str(node)
        yield _place(block), re.sub(r" (?=[.,;:!?)])", "", re.sub(r"[^\S\n]+", " ", text))


def _read(value: Any) -> Iterator[str]:
    """The sentences in the data of an exercise that the learner reads as true: no wrong option, also where the feedback
    quotes it."""
    if isinstance(value, str):
        yield from sentences(value)
    elif isinstance(value, list):
        for item in value:
            yield from _read(item)
    elif isinstance(value, dict):
        options = [option for option in value.get("options") or [] if isinstance(option, dict)]
        wrong = {_same(str(option.get("text"))) for option in options if not option.get("correct")}
        for name, item in value.items():
            if name not in NOT_READ and not (name == "statement" and value.get("isTrue") is False):
                yield from (sentence for sentence in _read(item) if _same(sentence) not in wrong)


class _Sounds:
    """What each recording of a lesson says: by the lesson's data, else by its label on the page. A line that waits for
    its recording, with a reason in voices.tsv (``silent``), is ``printed`` and may have none. The row may also give
    the text of a whole table cell with more sentences."""

    def __init__(self, page: Page, about: dict[str, dict[str, str]], silent: list[tuple[str, str]]) -> None:
        self.about = about
        self.printed = {_line(part) for text, reason in silent if reason for part in (text, *sentences(text))}
        self.used = [*labels(page)]
        self.texts = [text for address, label in self.used for text in self.says(address, label)[:1]]
        parts = [part for text in self.texts for part in (text, *sentences(text))]
        self.heard, self.lines = {_same(part) for part in parts}, {_line(part) for part in parts}

    def says(self, address: str, label: str) -> list[str]:
        """The text of the recording behind the address, then the label. Each that is there must be right."""
        return [text for text in (self.about.get(Path(address).stem, {}).get("uk", ""), label) if text]


def _filled(text: str, answer: str) -> str:
    """The Ukrainian sentence or phrase around a gap, with the answer in it."""
    before, after = GAP.split(text, maxsplit=1)
    left = re.search(rf"[{LETTER}'’,—– ]*$", before)
    right = re.match(rf"[{LETTER}'’,—– ]*[.!?…]*", after)
    return f"{left[0] if left else ''}{answer}{right[0] if right else ''}".strip()


def _answers(part: Component) -> Iterator[tuple[str, str, dict[str, str], bool]]:
    """Each right answer: its place, all that the learner should hear, the sound that plays first after it, and whether
    a wrong option has the same words with another last mark."""
    props = part.props
    if part.name == "Quiz":
        for n, item in enumerate(props["questions"], 1):
            right = next((option["text"] for option in item["options"] if option["correct"]), "").replace("**", "")
            question = OPEN.sub("___.", INNER.sub("___", item["question"].replace("**", "")))
            if CYRILLIC.search(right) and not re.search("[A-Za-z]", right):  # else the answer is in English
                (words, mark), others = _line(right), [_line(option["text"].replace("**", "")) for option in item["options"]]
                twin = any(other[0] == words and other[1] != mark for other in others)
                yield f"question {n}", _filled(question, right) if GAP.search(question) else right, _first(item), twin
    elif part.name == "FillIn":
        for item in props["items"]:
            yield f"“{item['sentence']}”", GAP.sub(item["answer"], item["sentence"], count=1), _first(item), False
    elif part.name == "TrueFalseQuestion" and props["isTrue"]:
        yield f"“{props['statement']}”", props["statement"], _first(props), False
    elif part.name == "UnjumbleQuestion":
        yield f"“{props['answer']}”", props["answer"], _first(props), False
    elif part.name == "MatchUpAloud":  # the right side is a part of the whole answer, which has no label
        for right, address in (props.get("whole") or {}).items():
            yield f"“{right}”", right, {"url": address, "text": ""}, False
    elif part.name == "DialogueBox":
        for line in props["exchanges"]:
            yield f"“{line['text']}”", line["text"], {"url": line.get("audioUrl") or "", "text": line["text"]}, False


def _first(item: dict[str, Any]) -> dict[str, str]:
    return (item.get("sounds") or [item.get("sound")])[0] or {}


def _partly(whole: str, said: list[str], twin: bool = False) -> str:
    """The first text that says less than the whole, or asks what the whole states. With a ``twin`` among the wrong
    options it needs the same last mark."""
    want, asks = _same(whole)
    states = bool(re.search(r"[.!]\W*$", whole))

    def right(text: str) -> bool:
        if twin:
            return _line(whole) in {_line(part) for part in (text, *sentences(text))}
        found, question = _same(text)
        # “Хто це? Це Іва́н.” asks too, but not with the words of the answer alone.
        return f" {want} " in f" {found} " and (question if asks else not (question and states and found == want))

    return next((text for text in said if not right(text)), "")


def _answered(part: Component) -> list[tuple[str, str, dict[str, str], bool]]:
    """The same, but none for data of another shape than expected, which ``exercises`` reports."""
    try:
        return [*_answers(part)]
    except (AttributeError, IndexError, KeyError, TypeError, ValueError):
        return []


def _silent(page: Page, sounds: _Sounds) -> Iterator[tuple[str, str]]:
    read = [(place, one) for place, text in _prose(page) for one in sentences(text)]
    for part in page.components:
        answers = [one for _, answer, *_ in _answered(part) for one in sentences(answer)]
        read += [(part.place, one) for one in [*_read(part.props), *answers]]
    first = {_line(text): (place, text) for place, text in reversed(read) if text[-1] in ENDS}
    printed = [words for words, _ in first]
    silent = [
        (place, text)
        for line, (place, text) in reversed(first.items())
        # Where the page has “It is open.” and “It is open!”, each needs its own recording.
        if (line not in sounds.lines if printed.count(line[0]) > 1 else _same(text) not in sounds.heard)
        and line not in sounds.printed
    ]
    for place, sentence in silent:
        yield place, f"“{sentence}” is a whole sentence, and no recording says it"
    # Without a last mark nothing tells a sentence from a part of one, so it is enough that some recording has these
    # words in this order. The same words are named once.
    named = {letters(sentence) for _, sentence in silent}
    for place, text in read:
        if text[-1] in ENDS or _line(text) in sounds.printed or letters(text) in named:
            continue
        if all(_partly(text, [one]) for one in sounds.texts):
            named.add(letters(text))
            yield place, f"“{text}” stands there like a sentence, and no recording says it"


def _part(page: Page, sounds: _Sounds) -> Iterator[tuple[str, str]]:
    for part in page.components:
        for name, whole, sound, twin in _answered(part):
            if not _long(whole) and not (twin and sound.get("url")):
                continue
            if not sound.get("url"):
                if _line(whole) not in sounds.printed:
                    yield part.place, f"{name}: nobody says the right answer “{whole}”"
            elif less := _partly(whole, sounds.says(sound["url"], sound.get("text", "")), twin):
                yield part.place, f"{name}: the right answer is “{whole}”, but the sound after it says “{less}”"


def _joined(about: dict[str, dict[str, str]]) -> Iterator[tuple[str, str]]:
    for name, item in about.items():
        if item.get("joined"):
            yield name, "is joined from parts; one person must say the whole in one recording"


def _voices(page: Page, about: dict[str, dict[str, str]]) -> Iterator[tuple[str, str]]:
    for place, talk in conversations(page):
        voices: dict[str, dict[str, None]] = {}
        for turn in talk:
            if turn.speaker == "You":  # the learner's own line has no voice of its own
                continue
            known = (about.get(Path(address).stem, {}).get("voice", "") for address in turn.addresses)
            voices.setdefault(READS.sub("", turn.speaker), {}).update((voice, None) for voice in known if voice)
        for person, own in voices.items():
            if len(own) > 1:
                yield place, f"{person} speaks with {len(own)} voices: {', '.join(own)}"
            wrong = WOMEN_VOICES if person in MEN else MEN_VOICES if person in WOMEN else set()
            if unfit := wrong & own.keys():
                yield place, f"the voice {min(unfit)} does not fit {person}"
        for one, other in combinations(voices, 2):
            if both := voices[one].keys() & voices[other].keys():
                yield place, f"{one} and {other} speak with the same voice: {min(both)}"
    for name, item in about.items():
        if item.get("source") == GEMINI and item.get("voice") not in GOOGLE_VOICES:
            yield name, f"“{item.get('voice')}” is no voice of the course ({', '.join(GOOGLE_VOICES)})"


def lesson_faults(
    page: Page, about: dict[str, dict[str, str]], silent: list[tuple[str, str]] | None = None
) -> list[Fault]:
    """``about`` comes from ``sound.sources``, ``silent`` from ``sound.without_recording``. The known gaps of an old
    lesson are printed and fail nothing."""
    sounds = _Sounds(page, about, silent or [])
    found = {
        "silent": [*_silent(page, sounds)],
        "part": [*_part(page, sounds)],
        "joined": [*_joined(about)],
        "voice": [*_voices(page, about)],
    }
    known, faults = KNOWN_GAPS.get(page.lesson, {}), []
    for rule, gaps in found.items():
        rows = [Fault(page.lesson, place, reason) for place, reason in gaps]
        if len(rows) > known.get(rule, 0):
            faults += rows
        else:
            for row in rows:
                print(f"known gap, waits for {TICKET}: {row}")
    if known and not any(found.values()):
        faults.append(Fault(page.lesson, "KNOWN_GAPS", "the lesson has no gaps any more; take it off this list in scripts/a1_course/lesson.py"))
    return faults
