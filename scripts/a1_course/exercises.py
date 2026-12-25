"""The answer key of each exercise: one right answer, a key that agrees with the recording, and feedback for each answer.

Every exercise type has a rule in RULES. A type without a rule is a fault, so a new type cannot come in unchecked.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterator
from typing import Any

from scripts.a1_course.page import ACUTE, Component, Exercise, Fault, Page, plain, strings
from scripts.a1_course.text import ENGLISH_UNTIL_UNIT

VOWEL = re.compile("[аеєиіїоуюя]", re.I)
# As in FillIn.tsx: with one of these modes the learner presses a choice and reads its own feedback.
CHOICE_MODES, GAP, CHOICE_GAP = {"form-choice", "orthography"}, re.compile("_{3,}"), re.compile(r"_{3,}|\[blank\]")
WORD = re.compile(r"[\w'’ʼ\u0301-]+")  # as in MarkTheWords.tsx
FEEDBACK = {"optionWhy", "why", "explanation"}
# Without this property the buttons and the feedback follow the language of the site.
IN_ENGLISH = {
    **dict.fromkeys(("Quiz", "FillIn", "GroupSort"), ("englishOnly", True)),
    **dict.fromkeys(
        (
            "ImageToLetter",
            "WatchAndRepeat",
            "CountSyllables",
            "Anagram",
            "Order",
            "DialogueBox",
            "TrueFalseQuestion",
            "UnjumbleQuestion",
        ),
        ("isUkrainian", False),
    ),
}
GUIDE = "HandwritingGuide"  # teaches how the letters of a handwriting practice are written
WITHOUT_KEY = {"DialogueBox", "WatchAndRepeat", "Handwriting"}  # may also stand in the text of the lesson
Props = dict[str, Any]


def _bare(text: str) -> str:
    return re.sub(r"[^\w’' -]", "", plain(text)).strip()


def _heard(item: Props) -> str:
    return _bare((item.get("sound") or {}).get("text", ""))


def _twice(texts: list[str]) -> list[str]:
    return sorted({text for text in texts if texts.count(text) > 1})


def _explained(reasons: list[Any] | None, options: list[Any]) -> bool:
    """Each option has its own feedback."""
    return len(reasons or []) == len(options) and all(str(reason or "").strip() for reason in reasons or [])


def _silent(name: str, sound: Any) -> Iterator[str]:
    if not (sound.get("url") if isinstance(sound, dict) else sound):
        yield f"{name}: no recording plays after the answer"


def _quiz(props: Props, meanings: dict[str, str]) -> Iterator[str]:
    for n, item in enumerate(props["questions"], 1):
        name, options = f"question {n}", item["options"]
        right = [option["text"] for option in options if option["correct"]]
        if len(right) != 1:
            yield f"{name}: {len(right)} right answers, not 1"
            continue
        for text in _twice([option["text"] for option in options]):
            yield f"{name}: the option “{text}” stands there twice"
        if not _explained(item.get("optionWhy"), options):
            yield f"{name}: an answer has no feedback"
        sounds = item.get("sounds") or []
        yield from _silent(name, sounds[0] if sounds else None)
        played = _bare(sounds[0]["text"]) if sounds else ""
        spoken = [option["text"] for option in options if _bare(option["text"]) == played]
        if spoken and spoken != right:
            yield f"{name}: the key says “{right[0]}”, but the recording says “{spoken[0]}”"
        if asked := re.search(r"\bmeans “([^”]+)”", item["question"]):
            means = [o["text"] for o in options if meanings.get(_bare(o["text"]), "").lower() == asked[1].lower()]
            if means and means != right:
                yield f"{name}: “{asked[1]}” is “{means[0]}” in the word list, but the key says “{right[0]}”"


def _fill_in(props: Props, _: dict[str, str]) -> Iterator[str]:
    for item in props["items"]:
        name, options = f"“{item['sentence']}”", item.get("options") or []
        choice = item.get("mode") in CHOICE_MODES
        parts = (CHOICE_GAP if choice else GAP).split(item["sentence"])
        if len(parts) != 2:
            yield f"{name}: needs one gap"
        if options.count(item["answer"]) != 1 or _twice(options):
            yield f"{name}: the options must hold “{item['answer']}” once and nothing twice"
        if _heard(item) != (whole := _bare(item["answer"].join(parts))):
            yield f"{name}: with the answer it reads “{whole}”, but the recording says “{_heard(item)}”"
        # In a choice mode FillIn shows `optionWhy` as soon as it is there, even an empty one, and then no `explanation`.
        own = choice and item.get("optionWhy") is not None
        if not (_explained(item["optionWhy"], options) if own else str(item.get("explanation") or "").strip()):
            yield f"{name}: an answer has no feedback"
        yield from _silent(name, item.get("sound"))


def _mark(props: Props, _: dict[str, str]) -> Iterator[str]:
    marks, right = {_bare(word) for word in WORD.findall(props["text"])}, props["correctWords"]
    if not right:
        yield f"“{props['text']}”: the key is empty"
    if missing := [word for word in right if _bare(word) not in marks]:
        yield f"“{props['text']}”: the right answer “{missing[0]}” is not in the row"
    yield from _silent(f"“{props['text']}”", props.get("sound"))


def _image_to_letter(props: Props, _: dict[str, str]) -> Iterator[str]:
    for item in props["items"]:
        name, options = f"picture of “{item['answer']}”", [item["answer"], *item["distractors"]]
        if _twice(options):
            yield f"{name}: the same letter is offered twice"
        if not _explained(item.get("optionWhy"), options):
            yield f"{name}: an answer has no feedback"
        yield from _silent(name, item.get("sound"))


def _syllables(props: Props, _: dict[str, str]) -> Iterator[str]:
    for item in props["items"]:
        if (count := len(VOWEL.findall(item["word"]))) != item["correct"]:
            yield f"“{item['word']}”: {count} syllables, but the key says {item['correct']}"
        if item["correct"] > props.get("maxCount", 6):
            yield f"“{item['word']}”: there is no button {item['correct']}"
        yield from _silent(f"“{item['word']}”", item.get("sound"))
        if _heard(item) != _bare(item["word"]):
            yield f"“{item['word']}”: the recording says “{_heard(item)}”"


def _stress(props: Props, _: dict[str, str]) -> Iterator[str]:
    for sound in props["sounds"]:
        text, stressed = sound["text"], re.findall(f"(.){ACUTE}", sound["text"])
        if text.count(ACUTE) != 1 or not VOWEL.match("".join(stressed)) or len(VOWEL.findall(text)) < 2:
            yield f"“{text}”: needs two or more syllables and exactly one stress, on a vowel"
        yield from _silent(f"“{text}”", sound)


def _anagram(props: Props, _: dict[str, str]) -> Iterator[str]:
    for item in props["items"]:
        tiles, answer = item["scrambled"].lower().split(), plain(item["answer"])
        if sorted(tiles) != sorted(answer):
            yield f"“{answer}”: the tiles {' '.join(tiles)} do not make the word"
        if "".join(tiles) == answer:
            yield f"“{answer}”: the tiles already stand in the right order"
        yield from _silent(f"“{answer}”", item.get("sound"))
        if _heard(item) != _bare(answer):
            yield f"“{answer}”: the recording says “{_heard(item)}”"


def _order(props: Props, _: dict[str, str]) -> Iterator[str]:
    lines, order = props["items"], props["correct_order"]
    if sorted(order) != list(range(len(lines))) or _twice(lines):
        yield "the key must name each line once, and no line may stand there twice"
    if order == sorted(order):
        yield "the lines already stand in the right order"
    if not props.get("explanation"):
        yield "no feedback after the answer"
    for line in lines:
        yield from _silent(f"“{line}”", (props.get("sounds") or {}).get(line))


def _match(props: Props, _: dict[str, str]) -> Iterator[str]:
    for text in _twice([pair["left"] for pair in props["pairs"]]):  # two words may share an answer, such as “she”
        yield f"“{text}” stands there twice, so two answers are right"
    for pair in props["pairs"]:
        if not pair.get("why"):
            yield f"“{pair['left']}”: no feedback"
        yield from _silent(f"“{pair['left']}”", (props.get("sounds") or {}).get(pair["left"]))


def _group_sort(props: Props, _: dict[str, str]) -> Iterator[str]:
    entries = [entry for group in props["groups"].values() for entry in group]
    for text in _twice([entry["text"] for entry in entries]):
        yield f"“{text}” stands in two groups or twice in one"
    for entry in entries:
        if not entry.get("why"):
            yield f"“{entry['text']}”: no feedback"
        yield from _silent(f"“{entry['text']}”", (props.get("sounds") or {}).get(entry["text"]))


def _type_words(props: Props, _: dict[str, str]) -> Iterator[str]:
    keys = {key for row in props["rows"] for key in row} | {" "}
    for item in props["items"]:
        yield from _silent(f"“{item['answers'][0]}”", item.get("sound"))
        if _heard(item) not in [_bare(answer) for answer in item["answers"]]:
            yield f"“{item['answers'][0]}”: the recording says “{_heard(item)}”"
        written = "".join(item["answers"])
        if missing := sorted({*_bare(written), *("?" if "?" in written else "")} - keys):  # a question needs its mark
            yield f"“{item['answers'][0]}”: the keyboard has no {' '.join(missing)}"


def _dialogue(props: Props, _: dict[str, str]) -> Iterator[str]:
    for line in props["exchanges"]:
        if not (line.get("audioUrl") and line.get("translationEn")):
            yield f"“{line['text']}”: a line needs a recording and its English"


def _watch(props: Props, _: dict[str, str]) -> Iterator[str]:
    for item in props["items"]:
        if not re.search(r"(?:v=|/embed/|youtu\.be/)[\w-]{11}", item.get("video", "")):
            yield f"“{item.get('letter')}”: no video"


def _odd_one_out(props: Props, _: dict[str, str]) -> Iterator[str]:
    urls = {sound["text"]: sound["url"] for sound in props.get("sounds") or []}
    for n, item in enumerate(props["items"], 1):
        name, choices, key = f"row {n}", item["words"], item["correct"]
        if not 0 <= key < len(choices):
            yield f"{name}: the key names no word of the row"
            continue
        for text in _twice(choices):
            yield f"{name}: “{text}” stands there twice"
        if not str(item.get("explanation") or "").strip():
            yield f"{name}: no feedback"
        for word in choices:
            yield from _silent(f"“{word}”", urls.get(word))
        if len(letter := plain(item.get("prompt") or "")) == 1:  # the row asks for the word without this letter
            without = [word for word in choices if letter not in plain(word)]
            if without != [choices[key]]:
                yield f"{name}: the key says “{choices[key]}”, but without {letter} there is {without or 'no word'}"


def _true_false(props: Props, _: dict[str, str]) -> Iterator[str]:
    """“Це (не) …” beside a picture. The recording names what the picture shows."""
    name, picture = f"“{props['statement']}”", props.get("image") or {}
    if not (picture.get("src") and picture.get("alt")):
        yield f"{name}: no picture, or no words for a learner who does not see it"
    if not str(props.get("explanation") or "").strip():
        yield f"{name}: no feedback"
    yield from _silent(name, props.get("sound"))
    says = _bare(props["statement"]).split()
    true = (_heard(props) in says) != ("не" in says)
    if true != props["isTrue"]:
        yield f"{name}: the picture shows “{_heard(props)}”, so the key must be {true}"


def _unjumble(props: Props, _: dict[str, str]) -> Iterator[str]:
    name, answer = f"“{props['answer']}”", _bare(props["answer"]).split()
    tiles = [_bare(tile) for tile in re.split(r"[/|,]\s*", props["words"])]  # the marks that Unjumble.tsx reads
    if sorted(tiles) != sorted(answer):
        yield f"{name}: the tiles {' / '.join(tiles)} do not make the sentence"
    if tiles == answer:
        yield f"{name}: the tiles already stand in the right order"
    if not str(props.get("hint") or "").strip():
        yield f"{name}: the learner does not see the English"
    if not str(props.get("explanation") or "").strip():
        yield f"{name}: no feedback"
    yield from _silent(name, props.get("sound"))
    if _heard(props) != " ".join(answer):
        yield f"{name}: the recording says “{_heard(props)}”"


def _handwriting(props: Props, _: dict[str, str]) -> Iterator[str]:
    if props.get("copy") and props["copy"] not in props["lines"]:
        yield f"“{props['copy']}” is to be copied without help, but it was not traced before"


RULES: dict[str, Callable[[Props, dict[str, str]], Iterator[str]]] = {
    "Quiz": _quiz,
    "FillIn": _fill_in,
    "MarkTheWordsActivity": _mark,
    "ImageToLetter": _image_to_letter,
    "CountSyllables": _syllables,
    "StressWords": _stress,
    "Anagram": _anagram,
    "Order": _order,
    "MatchUpAloud": _match,
    "GroupSort": _group_sort,
    "TypeWords": _type_words,
    "DialogueBox": _dialogue,
    "WatchAndRepeat": _watch,
    "Handwriting": _handwriting,
    "OddOneOut": _odd_one_out,
    "TrueFalseQuestion": _true_false,
    "UnjumbleQuestion": _unjumble,
}


def _part_faults(part: Component, unit: int, meanings: dict[str, str]) -> Iterator[str]:
    if part.name not in RULES:
        yield f"the exercise type {part.name} has no rule yet; add it to RULES in scripts/a1_course/exercises.py"
        return
    try:
        yield from RULES[part.name](part.props, meanings)
    except (AttributeError, IndexError, KeyError, TypeError) as error:
        yield f"{part.name}: its data has another shape than the rule expects ({error!r})"
    setting, value = IN_ENGLISH.get(part.name, ("", None))
    if unit <= ENGLISH_UNTIL_UNIT and setting and part.props.get(setting) is not value:
        yield f"{part.name}: without {setting}={value} its buttons and feedback can turn Ukrainian"
    shown = " ".join(part.html.get_text(" ").split())
    for key, text in strings(part.props):
        if key in FEEDBACK and len(text) > 5 and " ".join(text.split()) in shown:
            yield f"the answer stands on the page before the learner answers: “{text}”"


def _guide_faults(page: Page) -> Iterator[Fault]:
    """A learner is taught how a letter is written by hand before the learner practises it: the teaching part stands
    directly before the practice and has each letter that is practised on its own."""
    taught: set[str] = set()
    before = ""
    for part in page.components:
        if part.name == GUIDE:
            taught |= {guide["small"] for guide in part.props.get("letters") or []}
            if not 2 <= len(part.props.get("words") or []) <= 3:
                yield Fault(page.lesson, GUIDE, "needs two or three joined words after its letters")
        elif part.name == "Handwriting" and not part.props.get("print"):
            if before != GUIDE:
                yield Fault(
                    page.lesson, "Handwriting", f"no teaching part ({GUIDE}) stands directly before the practice"
                )
            elif not part.props.get("guided"):
                yield Fault(page.lesson, "Handwriting", "does not link back to its teaching part (set guided)")
            alone = {
                plain(letter) for line in part.props.get("lines") or [] for letter in line.split() if len(letter) == 1
            }
            if missing := sorted(alone - taught):
                yield Fault(page.lesson, "Handwriting", f"practises letters that nothing teaches: {' '.join(missing)}")
        before = part.name


def exercise_faults(page: Page, unit: int, meanings: dict[str, str]) -> list[Fault]:
    """``meanings`` gives the English of each word in the lesson's own word list."""

    def of(exercise: Exercise) -> Iterator[str]:
        if not exercise.parts:
            yield "a heading without an exercise"
        if not exercise.text and not any(part.props.get("instruction") for part in exercise.parts):
            yield "the learner is not told what to do"
        for part in exercise.parts:
            yield from _part_faults(part, unit, meanings)

    faults = [Fault(page.lesson, exercise.title, reason) for exercise in page.exercises for reason in of(exercise)]
    if (numbers := [exercise.number for exercise in page.exercises]) != list(range(1, len(numbers) + 1)):
        faults.append(Fault(page.lesson, "exercises", f"must be numbered 1 to {len(numbers)} in order, not {numbers}"))
    if not numbers:
        faults.append(Fault(page.lesson, "exercises", "the page has none"))
    inside = {id(part) for exercise in page.exercises for part in exercise.parts}
    faults += [
        Fault(page.lesson, part.name, "stands outside an exercise, so nothing checks its key")
        for part in page.components
        if part.name in RULES.keys() - WITHOUT_KEY and id(part) not in inside
    ]
    return [*faults, *_guide_faults(page)]
