"""The answer key of each exercise: one right answer, a key that agrees with the recording, and feedback for each answer.

Every exercise type has a rule in RULES. A type without a rule is a fault, so a new type cannot come in unchecked.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass, replace
from typing import Any

from scripts.a1_course.immersion import uses_legacy_immersion
from scripts.a1_course.page import ACUTE, CYRILLIC, Component, Exercise, Fault, Page, letter_cards, plain, strings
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
            "DivideWords",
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
LEARNER = "You"
WITHOUT_KEY = {"DialogueBox", "WatchAndRepeat", "Handwriting"}  # may also stand in the text of the lesson
# The button above a conversation in a table. It belongs to the table, never to the exercise that stands before it: the
# exercises “talk” and “order” hold the recording of their conversation in their own data.
TABLE_BUTTON = "WholeConversation"
# What sends the learner to a recording. “How do you ask to hear the question again?” does not.
LISTENS = re.compile(r"\b(?:listen|recordings?|audio|play button|press play|you(?:[’']ll)?(?: \w+)? hear)\b", re.I)
HOLDS = ("questions", "items", "pairs", "groups", "exchanges", "lines", "sounds")  # what an exercise is made of
NUMBERED = re.compile(r"\W*(?:word|line|sentence|phrase|number|item)?\W*\d*\W*", re.I)  # “Word 3” names no meaning
Props = dict[str, Any]
Quiet = Callable[[str], bool]


@dataclass(frozen=True)
class PrintedOnly:
    """A missing word affects every line containing it. A missing sentence affects only that exact line."""

    missing_word: Quiet
    sentences: frozenset[str]

    def __call__(self, text: str) -> bool:
        return text in self.sentences or self.missing_word(text)


def _bare(text: str) -> str:
    return re.sub(r"[^\w’' -]", "", plain(text)).strip()


def _last_mark(text: str) -> str:
    return "".join(re.findall(r"[.!?…]", text))[-1:]


def _heard(item: Props) -> str:
    return _bare((item.get("sound") or {}).get("text", ""))


def _mute(item: Props) -> bool:
    return not (item.get("sound") or {}).get("url")


def _twice(texts: list[str]) -> list[str]:
    return sorted({text for text in texts if texts.count(text) > 1})


def _explained(reasons: list[Any] | None, options: list[Any]) -> bool:
    """Each option has its own feedback."""
    return len(reasons or []) == len(options) and all(str(reason or "").strip() for reason in reasons or [])


def _silent(name: str, sound: Any, text: str, quiet: Quiet) -> Iterator[str]:
    """An answer needs a recording unless voices.tsv covers its text."""
    if sound.get("url") if isinstance(sound, dict) else sound:
        return
    if not quiet(text):
        yield f"{name}: no recording plays after the answer"


def picture_text(alt: str) -> str:
    """Read the signs in order when English describes their positions in a picture."""
    if re.search("[A-Za-z]", alt) and not re.search("[!?]", alt):
        labels = re.findall(r"[\u0400-\u04ff\u0301’ʼ'-]+", alt)
        if len(labels) >= 2 and all(label.isupper() for label in labels):
            return " ".join(labels)
    return alt


def _answered(item: Props) -> str:
    """The Ukrainian that a question is about: its right answer, else the question or its picture. What stands only in
    the feedback comes too late: without a recording the learner could only guess."""
    right = next((option["text"] for option in item["options"] if option["correct"]), "")
    texts = [right, item["question"], picture_text((item.get("image") or {}).get("alt") or "")]
    return next((text for text in texts if text and CYRILLIC.search(text)), "")


def _quiz(props: Props, meanings: dict[str, str], quiet: Quiet) -> Iterator[str]:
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
        yield from _silent(name, sounds[0] if sounds else None, _answered(item), quiet)
        played = sounds[0]["text"] if sounds else ""
        spoken = [option["text"] for option in options if _bare(option["text"]) == _bare(played)]
        # Nobody hears a capital letter, so one recording may fit two options. A question sounds unlike a statement.
        spoken = [text for text in spoken if _last_mark(text) == _last_mark(played)] or spoken
        if spoken and right[0] not in spoken:
            yield f"{name}: the key says “{right[0]}”, but the recording says “{spoken[0]}”"
        if asked := re.search(r"\bmeans “([^”]+)”", item["question"]):
            means = [o["text"] for o in options if meanings.get(_bare(o["text"]), "").lower() == asked[1].lower()]
            if means and means != right:
                yield f"{name}: “{asked[1]}” is “{means[0]}” in the word list, but the key says “{right[0]}”"


def _around_gap(item: Props) -> list[str]:
    mode = item.get("mode")
    return (CHOICE_GAP if isinstance(mode, str) and mode in CHOICE_MODES else GAP).split(item["sentence"])


def completed(page: Page) -> list[tuple[str, str]]:
    """Each sentence of a FillIn with its key in the gap, and its place: the learner reads it after the answer."""
    return [
        (item["answer"].join(_around_gap(item)), part.place)
        for part in page.components if part.name == "FillIn"
        for item in part.props.get("items") or []
        if isinstance(item, dict) and isinstance(item.get("sentence"), str) and isinstance(item.get("answer"), str)
    ]  # fmt: skip


def _fill_in(props: Props, _: dict[str, str], quiet: Quiet) -> Iterator[str]:
    for item in props["items"]:
        name, options = f"“{item['sentence']}”", item.get("options") or []
        choice = item.get("mode") in CHOICE_MODES
        parts = _around_gap(item)
        if len(parts) != 2:
            yield f"{name}: needs one gap"
        if options.count(item["answer"]) != 1 or _twice(options):
            yield f"{name}: the options must hold “{item['answer']}” once and nothing twice"
        sentence = item["answer"].join(parts)
        whole = _bare(sentence)
        if _heard(item) != whole and not (_mute(item) and quiet(sentence)):
            yield f"{name}: with the answer it reads “{whole}”, but the recording says “{_heard(item)}”"
        # In a choice mode FillIn shows `optionWhy` as soon as it is there, even an empty one, and then no `explanation`.
        own = choice and item.get("optionWhy") is not None
        if not (_explained(item["optionWhy"], options) if own else str(item.get("explanation") or "").strip()):
            yield f"{name}: an answer has no feedback"
        yield from _silent(name, item.get("sound"), sentence, quiet)


def _mark(props: Props, _: dict[str, str], quiet: Quiet) -> Iterator[str]:
    marks, right = {_bare(word) for word in WORD.findall(props["text"])}, props["correctWords"]
    if not right:
        yield f"“{props['text']}”: the key is empty"
    if missing := [word for word in right if _bare(word) not in marks]:
        yield f"“{props['text']}”: the right answer “{missing[0]}” is not in the row"
    word = props["text"].replace(" ", "") if props.get("unit") == "letters" else props["text"]
    yield from _silent(f"“{props['text']}”", props.get("sound"), word, quiet)


def _image_to_letter(props: Props, _: dict[str, str], quiet: Quiet) -> Iterator[str]:
    for item in props["items"]:
        name, options = f"picture of “{item['answer']}”", [item["answer"], *item["distractors"]]
        if _twice(options):
            yield f"{name}: the same letter is offered twice"
        if not _explained(item.get("optionWhy"), options):
            yield f"{name}: an answer has no feedback"
        shows = " ".join([item["answer"], str(item.get("alt") or ""), *map(str, (item.get("optionWhy") or [])[:1])])
        text = item["answer"] if _mute(item) and quiet(item["answer"]) else shows
        yield from _silent(name, item.get("sound"), text, quiet)


def _syllables(props: Props, _: dict[str, str], quiet: Quiet) -> Iterator[str]:
    for item in props["items"]:
        if (count := len(VOWEL.findall(item["word"]))) != item["correct"]:
            yield f"“{item['word']}”: {count} syllables, but the key says {item['correct']}"
        if item["correct"] > props.get("maxCount", 6):
            yield f"“{item['word']}”: there is no button {item['correct']}"
        yield from _silent(f"“{item['word']}”", item.get("sound"), item["word"], quiet)
        if _heard(item) != _bare(item["word"]) and not (_mute(item) and quiet(item["word"])):
            yield f"“{item['word']}”: the recording says “{_heard(item)}”"


def _divide(props: Props, _: dict[str, str], quiet: Quiet) -> Iterator[str]:
    for item in props["items"]:
        name, parts = f"“{item['word']}”", re.split(r"[-\s·]", item["answer"])  # the marks that DivideWords.tsx reads
        if "".join(parts) != item["word"]:
            yield f"{name}: the parts {' '.join(parts)} do not make the word"
        if wrong := [part for part in parts if len(VOWEL.findall(part)) != 1]:
            yield f"{name}: “{wrong[0]}” is not a syllable, because it does not have exactly one vowel"
        if not str(item.get("explanation") or "").strip():
            yield f"{name}: no feedback"
        yield from _silent(name, item.get("sound"), item["word"], quiet)
        if _heard(item) != _bare(item["word"]) and not (_mute(item) and quiet(item["word"])):
            yield f"{name}: the recording says “{_heard(item)}”"


def _stress(props: Props, _: dict[str, str], quiet: Quiet) -> Iterator[str]:
    for sound in props["sounds"]:
        text, stressed = sound["text"], re.findall(f"(.){ACUTE}", sound["text"])
        if text.count(ACUTE) != 1 or not VOWEL.match("".join(stressed)) or len(VOWEL.findall(text)) < 2:
            yield f"“{text}”: needs two or more syllables and exactly one stress, on a vowel"
        yield from _silent(f"“{text}”", sound, "", quiet)  # nobody can find a stress in print, so the sound is a must


def _anagram(props: Props, _: dict[str, str], quiet: Quiet) -> Iterator[str]:
    for item in props["items"]:
        tiles, answer = item["scrambled"].lower().split(), plain(item["answer"])
        if sorted(tiles) != sorted(answer):
            yield f"“{answer}”: the tiles {' '.join(tiles)} do not make the word"
        if "".join(tiles) == answer:
            yield f"“{answer}”: the tiles already stand in the right order"
        yield from _silent(f"“{answer}”", item.get("sound"), answer, quiet)
        if _heard(item) != _bare(answer) and not (_mute(item) and quiet(answer)):
            yield f"“{answer}”: the recording says “{_heard(item)}”"


def _order(props: Props, _: dict[str, str], quiet: Quiet) -> Iterator[str]:
    lines, order = props["items"], props["correct_order"]
    if sorted(order) != list(range(len(lines))) or _twice(lines):
        yield "the key must name each line once, and no line may stand there twice"
    if order == sorted(order):
        yield "the lines already stand in the right order"
    if not props.get("explanation"):
        yield "no feedback after the answer"
    for line in lines:
        yield from _silent(f"“{line}”", (props.get("sounds") or {}).get(line), line, quiet)


def _match(props: Props, _: dict[str, str], quiet: Quiet) -> Iterator[str]:
    for text in _twice([pair["left"] for pair in props["pairs"]]):  # two words may share an answer, such as “she”
        yield f"“{text}” stands there twice, so two answers are right"
    for pair in props["pairs"]:
        if not pair.get("why"):
            yield f"“{pair['left']}”: no feedback"
        yield from _silent(f"“{pair['left']}”", (props.get("sounds") or {}).get(pair["left"]), pair["left"], quiet)


def _group_sort(props: Props, _: dict[str, str], quiet: Quiet) -> Iterator[str]:
    entries = [entry for group in props["groups"].values() for entry in group]
    for text in _twice([entry["text"] for entry in entries]):
        yield f"“{text}” stands in two groups or twice in one"
    for entry in entries:
        if not entry.get("why"):
            yield f"“{entry['text']}”: no feedback"
        yield from _silent(f"“{entry['text']}”", (props.get("sounds") or {}).get(entry["text"]), entry["text"], quiet)


def _type_words(props: Props, _: dict[str, str], quiet: Quiet) -> Iterator[str]:
    keys = {key for row in props["rows"] for key in row} | {" "}
    for item in props["items"]:
        answer, asked = item["answers"][0], str(item.get("prompt") or "")
        yield from _silent(f"“{answer}”", item.get("sound"), answer, quiet)
        if _mute(item) and quiet(answer):
            if NUMBERED.fullmatch(asked):
                yield f"“{answer}”: it has no recording, and “{asked}” does not tell the learner what to write"
        elif _heard(item) not in [_bare(answer) for answer in item["answers"]]:
            yield f"“{answer}”: the recording says “{_heard(item)}”"
        written = "".join(item["answers"])
        if missing := sorted({*_bare(written), *("?" if "?" in written else "")} - keys):  # a question needs its mark
            yield f"“{item['answers'][0]}”: the keyboard has no {' '.join(missing)}"


def _dialogue(props: Props, _: dict[str, str], quiet: Quiet) -> Iterator[str]:
    for line in props["exchanges"]:
        learner_turn = props.get("conversation") is False and line.get("speaker") == LEARNER
        if not ((learner_turn or line.get("audioUrl") or quiet(line["text"])) and line.get("translationEn")):
            yield f"“{line['text']}”: a line needs a recording and its English"


def _watch(props: Props, _: dict[str, str], __: Quiet) -> Iterator[str]:
    for item in props["items"]:
        if not re.search(r"(?:v=|/embed/|youtu\.be/)[\w-]{11}", item.get("video", "")):
            yield f"“{item.get('letter')}”: no video"


def _true_false(props: Props, _: dict[str, str], quiet: Quiet) -> Iterator[str]:
    """After the answer the learner hears a true sentence or the word of the picture, never a false sentence."""
    name, picture = f"“{props['statement']}”", props.get("image") or {}
    if not (picture.get("src") and picture.get("alt")):
        yield f"{name}: no picture, or no words for a learner who does not see it"
    if not str(props.get("explanation") or "").strip():
        yield f"{name}: no feedback"
    yield from _silent(name, props.get("sound"), "", quiet)
    statement, heard = _bare(props["statement"]), _heard(props)
    # Without a word in the data, the recording names the picture: “хліб” or “Це хліб.”
    noun = _bare(props["pictureWord"]) if "pictureWord" in props else heard.removeprefix("це ")
    if len(noun.split()) != 1 or not CYRILLIC.search(noun):
        yield f"{name}: the picture needs one Ukrainian word"
        return
    says = statement.split()
    true = (noun in says) != ("не" in says)
    if true != props["isTrue"]:
        yield f"{name}: the picture shows “{noun}”, so the key must be {true}"
    if heard not in {noun, f"це {noun}", *([statement] if true else [])}:
        yield f"{name}: the recording says “{heard}”, but the picture shows “{noun}”"


def _unjumble(props: Props, _: dict[str, str], quiet: Quiet) -> Iterator[str]:
    name, answer = f"“{props['answer']}”", _bare(props["answer"]).split()
    marks = " / " if props.get("wordsAreJumbled") else r"[/|,]\s*"  # the marks that Unjumble.tsx reads
    tiles = [_bare(tile) for tile in re.split(marks, props["words"])]
    if props.get("wordsAreJumbled") and sorted(props["words"].split(marks)) != sorted(props["answer"].split()):
        yield f"{name}: a tile has other punctuation than the sentence"
    if sorted(tiles) != sorted(answer):
        yield f"{name}: the tiles {' / '.join(tiles)} do not make the sentence"
    if tiles == answer:
        yield f"{name}: the tiles already stand in the right order"
    if not str(props.get("hint") or "").strip():
        yield f"{name}: the learner does not see the English"
    if not str(props.get("explanation") or "").strip():
        yield f"{name}: no feedback"
    yield from _silent(name, props.get("sound"), "", quiet)  # the learner checks the order by ear, so it is a must
    if _heard(props) != " ".join(answer):
        yield f"{name}: the recording says “{_heard(props)}”"


def _handwriting(props: Props, _: dict[str, str], __: Quiet) -> Iterator[str]:
    if props.get("copy") and props["copy"] not in props["lines"]:
        yield f"“{props['copy']}” is to be copied without help, but it was not traced before"


RULES: dict[str, Callable[[Props, dict[str, str], Quiet], Iterator[str]]] = {
    "Quiz": _quiz,
    "FillIn": _fill_in,
    "MarkTheWordsActivity": _mark,
    "ImageToLetter": _image_to_letter,
    "CountSyllables": _syllables,
    "DivideWords": _divide,
    "StressWords": _stress,
    "Anagram": _anagram,
    "Order": _order,
    "MatchUpAloud": _match,
    "GroupSort": _group_sort,
    "TypeWords": _type_words,
    "DialogueBox": _dialogue,
    "WatchAndRepeat": _watch,
    "Handwriting": _handwriting,
    "TrueFalseQuestion": _true_false,
    "UnjumbleQuestion": _unjumble,
}


def _part_faults(part: Component, legacy_english: bool, meanings: dict[str, str], quiet: Quiet) -> Iterator[str]:
    if part.name not in RULES:
        yield f"the exercise type {part.name} has no rule yet; add it to RULES in scripts/a1_course/exercises.py"
        return
    try:
        for key in HOLDS:
            if (held := part.props.get(key)) == [] or (key == "groups" and held is not None and not any(held.values())):
                yield f"{part.name}: its “{key}” are empty, so the learner has nothing to do"
        yield from RULES[part.name](part.props, meanings, quiet)
    except (AttributeError, IndexError, KeyError, TypeError) as error:
        yield f"{part.name}: its data has another shape than the rule expects ({error!r})"
    setting, value = IN_ENGLISH.get(part.name, ("", None))
    if legacy_english and setting and part.props.get(setting) is not value:
        yield f"{part.name}: without {setting}={value} its buttons and feedback can turn Ukrainian"
    shown = " ".join(part.html.get_text(" ").split())
    for key, text in strings(part.props):
        if key in FEEDBACK and len(text) > 5 and " ".join(text.split()) in shown:
            yield f"the answer stands on the page before the learner answers: “{text}”"


def _wrapped(exercise: Exercise) -> str:
    """Every text of an exercise: what its own wrapper holds, with the heading, and the data of its parts."""
    wrapper = exercise.parts[0].html.find_parent(attrs={"data-exercise": True})
    nodes = wrapper.find_all(string=True) if wrapper else [exercise.title, *exercise.text]
    # The “kind” of a clip is “audio”; nobody reads that.
    return "\n".join([*nodes, *(text for part in exercise.parts for key, text in strings(part.props) if key != "kind")])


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


def _native_questions(page: Page) -> Iterator[Fault]:
    """Check what is presented before an attempt. Native sets number their own questions."""
    expected = 1
    for i, question in enumerate(page.soup.select("main fieldset.question"), 1):
        place = f"question {i}"
        previous = question.find_previous_sibling()
        legend = question.find("legend")
        number = re.match(r"^(\d+)(?:\.|/)", legend.get_text(strip=True)) if legend else None
        # A new layout can start a set or carry on the same one in another column.
        if number and number[1] == "1" and not (previous and previous.css.match("fieldset.question")):
            expected = 1
        if legend and (not number or int(number[1]) != expected):
            yield Fault(page.lesson, place, f"expected number {expected} in this set")
        expected = int(number[1]) + 1 if number else 1
        if question.select_one('.feedback, [data-result="right"], [data-result="wrong"], [aria-pressed="true"]'):
            yield Fault(page.lesson, place, "shows feedback before an attempt")
        if question.css.match(".builder"):
            tiles = question.select(".tiles button:not([disabled]), .contact-list button[lang=uk]:not([disabled])")
            if not question.find("output") or len(tiles) < 2 or any(not t.get_text(strip=True) for t in tiles):
                yield Fault(page.lesson, place, "needs letter tiles and a place to build the word")
            continue
        choices = question.select("button.choice:not([disabled]), .stress-word button:not([disabled])")
        labels = []
        for option in choices:
            picture = option.select_one('[role="img"][aria-label], img[alt]')
            alt = (picture.get("aria-label") or picture.get("alt")) if picture else ""
            labels.append(str(option.get("aria-label") or option.get_text(strip=True) or alt or ""))
        positions = all(c.css.match(".stress-word button, .stress span[lang=uk] button") for c in choices)
        if len(choices) < 2 or not all(labels):
            yield Fault(page.lesson, place, "needs at least two labelled choices")
        elif not positions and len(set(labels)) != len(labels):
            yield Fault(page.lesson, place, "has indistinguishable choices")


def exercise_faults(page: Page, unit: int, meanings: dict[str, str], quiet: Quiet = lambda _: False) -> list[Fault]:
    """Check each exercise and count each one using a sentence row once, however many lines it has."""

    legacy_english = uses_legacy_immersion(page.lesson, root=page.root, edition=page.edition) and unit <= ENGLISH_UNTIL_UNIT
    words_of = {card["lower"]: card.get("key_word") or "" for card in letter_cards(page)}
    sentences = quiet.sentences if isinstance(quiet, PrintedOnly) else frozenset()
    in_print = 0
    exercises = [
        replace(exercise, parts=[part for part in exercise.parts if part.name != TABLE_BUTTON])
        for exercise in page.exercises
    ]

    def quiet_here(text: str) -> bool:
        """A letter is heard in the word of its card, so without that recording the letter has none either."""
        return quiet(text) or quiet(words_of.get(plain(text), ""))

    def of(exercise: Exercise) -> Iterator[str]:
        nonlocal in_print
        printed: list[str] = []  # each line that stays in print because it has no recording

        def noted(text: str) -> bool:
            if silent := quiet_here(text):
                printed.append(text)
            return silent

        if not exercise.parts:
            yield "a heading without an exercise"
        if not exercise.text and not any(part.props.get("instruction") for part in exercise.parts):
            yield "the learner is not told what to do"
        for part in exercise.parts:
            yield from _part_faults(part, legacy_english, meanings, noted)
        if not sentences.isdisjoint(printed):
            in_print += 1
        if printed and (listens := LISTENS.search(_wrapped(exercise))):
            yield f"“{printed[0]}” has no recording, but the exercise says “{listens[0]}”; no text in it may tell the learner to listen"

    faults = [Fault(page.lesson, exercise.title, reason) for exercise in exercises for reason in of(exercise)]
    aloud = RULES.keys() - {"WatchAndRepeat", "Handwriting"}
    total = sum(any(part.name in aloud for part in exercise.parts) for exercise in exercises)
    if 3 * in_print > total:
        reason = f"{in_print} of {total} exercises leave sentences in print; at most a third may"
        faults.append(Fault(page.lesson, "exercises", reason))
    if (numbers := [exercise.number for exercise in page.exercises]) != list(range(1, len(numbers) + 1)):
        faults.append(Fault(page.lesson, "exercises", f"must be numbered 1 to {len(numbers)} in order, not {numbers}"))
    if page.native:
        faults.extend(_native_questions(page))
    if not numbers and not (page.native and page.soup.select_one("main fieldset.question")):
        faults.append(Fault(page.lesson, "exercises", "the page has none"))
    inside = {id(part) for exercise in page.exercises for part in exercise.parts}
    faults += [
        Fault(page.lesson, part.name, "stands outside an exercise, so nothing checks its key")
        for part in page.components
        if part.name in RULES.keys() - WITHOUT_KEY and id(part) not in inside
    ]
    return [*faults, *_guide_faults(page)]
