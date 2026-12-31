"""Each check of the A1 lessons must catch the fault it is there for: one planted fault for each, in a small lesson."""

from __future__ import annotations

import copy
import hashlib
import html
import json
import re
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from scripts.a1_course import check, course, sound, text, ukrainian
from scripts.a1_course.exercises import RULES, exercise_faults
from scripts.a1_course.page import ACUTE, Fault, Line, Page, plain, read_page

SOUND = "/audio/a1/lesson-01/x.mp3"
ATTRIBUTION = {
    "x": {"source": sound.ANNA, "uk": "До́брий день!"},
    "ok": {"source": sound.ANNA + "a", "voice": "anna", "uk": "кіт"},
}
CARD = {"upper": "К", "lower": "к", "key_word": "ка́ва", "note": "coffee", "sound": SOUND, "video": "J7sGEI4-xJo",
        "handwriting": "data:image/svg+xml,x"}  # fmt: skip


@pytest.fixture(autouse=True)
def _made_up_pages_have_no_known_gaps(monkeypatch: pytest.MonkeyPatch) -> None:
    """The pages here carry the number of a real lesson, but not its gaps."""
    monkeypatch.setattr("scripts.a1_course.lesson.KNOWN_GAPS", {})
    monkeypatch.setattr("scripts.a1_course.conversation.KNOWN_FAULTS", {})


def said(text: str) -> dict:
    return {"url": SOUND, "text": text}


def option(text: str, correct: bool = False) -> dict:
    return {"text": text, "correct": correct}


PARTS: dict[str, dict] = {
    "Quiz": {"englishOnly": True, "questions": [{
        "question": "Which word means “cat”?", "options": [option("кіт", True), option("кит")],
        "optionWhy": ["кіт has і in the middle.", "кит means “whale”."], "sounds": [said("кіт"), said("кит")]}]},
    "FillIn": {"englishOnly": True, "items": [
        {"sentence": "с___р", "answer": "и", "options": ["і", "и"], "sound": said("сир"), "explanation": "сир: cheese"}]},
    "MarkTheWordsActivity": {"text": "Б В З в", "correctWords": ["В", "в"], "sound": said("вона́")},
    "ImageToLetter": {"isUkrainian": False, "items": [
        {"answer": "т", "distractors": ["м"], "optionWhy": ["Two arches.", "Two peaks."], "sound": said("та́то")}]},
    "CountSyllables": {"isUkrainian": False, "items": [{"word": "ка́ва", "correct": 2, "sound": said("ка́ва")}]},
    "DivideWords": {"isUkrainian": False, "items": [
        {"word": "ка́ва", "answer": "ка́·ва", "explanation": "Both end in а.", "sound": said("ка́ва")}]},
    "StressWords": {"sounds": [said("вода́")]},
    "Anagram": {"isUkrainian": False, "items": [{"scrambled": "т і к", "answer": "кіт", "sound": said("кіт")}]},
    "Order": {"isUkrainian": False, "items": ["Мене́ зва́ти …", "До́брий день!"], "correct_order": [1, 0],
              "explanation": "The greeting comes first.", "sounds": {"Мене́ зва́ти …": SOUND, "До́брий день!": SOUND}},
    "MatchUpAloud": {"pairs": [{"left": "так", "right": "yes", "why": "так is “yes”."},
                               {"left": "ні", "right": "no", "why": "ні is “no”."}], "sounds": {"так": SOUND, "ні": SOUND}},
    "GroupSort": {"englishOnly": True, "groups": {"Family": [{"text": "ма́ма", "why": "ма́ма is “mum”."}],
                                                  "Drinks": [{"text": "ка́ва", "why": "ка́ва is “coffee”."}]},
                  "sounds": {"ма́ма": SOUND, "ка́ва": SOUND}},
    "TypeWords": {"rows": [["н", "і"]], "items": [{"answers": ["ні"], "sound": said("ні")}]},
    "DialogueBox": {"isUkrainian": False, "exchanges": [{"text": "До́брий день!", "translationEn": "Hello!", "audioUrl": SOUND}]},
    "WatchAndRepeat": {"isUkrainian": False, "items": [{"video": "https://www.youtube.com/watch?v=hvB3VpcR3ZE", "letter": "А"}]},
    "Handwriting": {"guided": True, "lines": ["К к", "мама", "так"], "copy": "так"},
    "TrueFalseQuestion": {"isUkrainian": False, "statement": "Я кіт.", "isTrue": True, "explanation": "It is a cat.", "sound": said("кіт"),
                          "image": {"src": "data:image/svg+xml,x", "alt": "An animal with whiskers"}},
    "UnjumbleQuestion": {"isUkrainian": False, "words": "кіт. / Я", "answer": "Я кіт.", "hint": "I am a cat.",
                         "explanation": "The animal comes last.", "sound": said("Я кіт.")},
}  # fmt: skip
TAUGHT_LETTERS = {
    "letters": [{"capital": "К", "small": "к", "next": "а", "joinText": "It runs up to а."}],
    "words": ["мама", "так"],
}


def encoded(value: object) -> list:
    if isinstance(value, list):
        return [1, [encoded(item) for item in value]]
    return [0, {key: encoded(item) for key, item in value.items()} if isinstance(value, dict) else value]


def island(name: str, props: dict, shown: str = "") -> str:
    data = json.dumps({key: encoded(value) for key, value in props.items()}, ensure_ascii=False)
    return f"<astro-island opts='{json.dumps({'name': name})}' props=\"{html.escape(data)}\">{shown}</astro-island>"


def lesson(parts: dict[str, dict], *, title: str = "Hello!", number: str = "Lesson 1", text: str = "", letters: str = "",
           after: str = "", shown: str = "", guide: str | None = None) -> str:  # fmt: skip
    guide = f"<h3>How к is written</h3>{island('HandwritingGuide', TAUGHT_LETTERS) if guide is None else guide}"
    exercises = "".join(
        f"{guide if name == 'Handwriting' else ''}<h3>Exercise {n}. {name}</h3>{island(name, {'instruction': 'Choose one.', **props}, shown)}"
        for n, (name, props) in enumerate(parts.items(), 1)
    )
    return (
        f"<html><body><main><p>{number}</p><h1>{title}</h1><p>Ukrainian has no articles.</p>"
        f"<p id='main-text'>{'кіт ' * 15}</p>{text}{letters}{exercises}{after}"
        "<section id='words'><h2>Words from this lesson</h2><ul><li><button>кіт</button><span>cat</span></li></ul></section>"
        "</main></body></html>"
    )


ALL_LETTERS = island("LetterGrid", {"letters": [
    {**CARD, "upper": c.upper(), "lower": c, "key_word": c, "video": f"{ord(c):011d}"} for c in "абвгґдеєжзиіїйклмнопрстуфхцчшщьюя"
]})  # fmt: skip


ROW = {"lesson": 1, "unit": 1, "title": "Hello!", "kind": "lesson", "teaches": "letters", "closed_set": ""}
TAUGHT = "кіт кит сир вона́ та́то ка́ва вода́ я зва́ти до́брий день так ні ма́ма"
TABLE = [
    {"lesson": 1, "word": plain(word), "lemma": plain(word), "stressed": word, "also": "", "first_met": "read"}
    for word in TAUGHT.split()
]
TABLE += [{**TABLE[0], "lesson": 0, "word": plain(word), "lemma": plain(word), "stressed": word}
          for word in ("ба́чу", "дім", "не", "сір", "Ки́їв", "молоко́", "алфа́ві́т", "вай-фай", "за́мок", "замо́к")]  # fmt: skip


BOTH = {"алфавіт": ["алфа́ві́т"]}  # so ULIF writes that either stress is right
NAMES = {"роман": {"name": "always"}, "зима": {"name": "perhaps"}, "коваль": {"name": "perhaps"}}


def facts(path: Path) -> dict:
    """A receipt in which the dictionaries agree with every word of the page; the real ones are not in CI."""
    page = read_page(path, 1)
    said = [word.lower() for text, _ in ukrainian.phrases(page) for word in ukrainian.words(text)]
    found = {
        plain(word): {
            "lemmas": ["я" if plain(word) == "мене" else plain(word)],
            "stress": BOTH.get(plain(word))
            or [other for other in said if other.count(ACUTE) == 1 and plain(other) == plain(word)],
            **NAMES.get(plain(word), {}),
        }
        for word in said
    }
    return {"sha256": ukrainian.digest(page), "words": found, "russianisms": []}


def run(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    page: str | None,
    folder: str = "a1-lesson-01",
    change: Callable[[dict], object] = lambda _: None,
    table: list[dict] = TABLE,
    row: dict = ROW,
    whole: bool = False,
) -> tuple[int, str]:
    (tmp_path / "data/lesson-01").mkdir(parents=True)
    (tmp_path / "dist/preview" / folder).mkdir(parents=True)
    (tmp_path / "dist/index.html").write_text("", encoding="utf-8")
    if page is not None:
        path = tmp_path / "dist/preview" / folder / "index.html"
        path.write_text(page, encoding="utf-8")
        receipt = {"ukrainian": facts(path)}
        (tmp_path / "lesson-01").mkdir()
        change(receipt)
        (tmp_path / "lesson-01/receipt.json").write_text(json.dumps(receipt), encoding="utf-8")
    course = SimpleNamespace(table={"lessons.tsv": [row], "words.tsv": table}.__getitem__, LETTERS=["маотук"])
    places = ["--dist", str(tmp_path / "dist"), "--data", str(tmp_path / "data"), "--receipt-dir", str(tmp_path)]
    names = [] if whole else ["sound_faults", "lesson_faults", "conversation_faults", "link_faults"]  # they have own tests
    elsewhere = {name: lambda *_, **_options: [] for name in names}
    # The exercise fixtures all use the same stand-in URL. Keep any credit supplied by the test.
    read_sources = check.sources
    elsewhere["sources"] = lambda *args: ATTRIBUTION | read_sources(*args)
    with patch.multiple(check, tables=lambda: course, **elsewhere):
        code = check.main(places)
    return code, capsys.readouterr().out


def test_neighbour_labels_cannot_change_lesson_receipts_or_hide_broken_links(tmp_path: Path) -> None:
    path = tmp_path / "index.html"
    content = "<p>Lesson 1</p><nav>Parts</nav><h3>Exercise 1. Read</h3><p>урок</p>"
    path.write_text(f"<main>{content}</main>", encoding="utf-8")
    original = read_page(path, 1)
    top = '<nav class="lesson-next-prev" aria-label="урок">Lesson 2</nav>'
    end = '<nav class="lesson-next-prev"><a href="/missing/"><span>Далі</span></a></nav>'
    path.write_text(f"<main>{top}{content}{end}</main>", encoding="utf-8")
    page = read_page(path, 1)

    assert page.lines == original.lines
    assert ukrainian.digest(page) == ukrainian.digest(original)
    assert page.exercises[0].text == ["урок"]
    assert any(line.text == "Parts" for line in page.lines)
    assert any("/missing/" in fault.reason for fault in check.link_faults(page, tmp_path, {}))


def test_a_good_lesson_passes(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Defect class: a check that fails on good text, or an exercise type with a rule that no test covers."""
    assert PARTS.keys() == RULES.keys()
    code, out = run(tmp_path, capsys, lesson(PARTS, letters=ALL_LETTERS))
    advice, result = out.splitlines()
    assert "% Ukrainian" in advice and (code, result) == (0, "0 fault(s) in 1 lesson(s)")


@pytest.mark.parametrize("orders", [
    "<p>Listen. Repeat. Compare.</p>",
    "<p>Listen. Say “Hello!” Repeat.</p>",
    "<p>Listen!</p><p>Now repeat.</p><p>Compare.</p>",
    "<p>Listen. Repeat.</p><p>Compare. Try again.</p>",
])
def test_three_orders_warn_at_their_place_without_failing_the_lesson(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], orders: str
) -> None:
    code, out = run(tmp_path, capsys, lesson(PARTS, letters=ALL_LETTERS, text="<h2>Two vowels</h2>" + orders))
    assert code == 0 and "0 fault(s)" in out, out
    assert out.count("warning") == 1 and "lesson 1: Two vowels: warning" in out, out


SORRY = "Sorry, I don't understand"
PAGE_FAULTS = [
    ({"title": "The alphabet"}, "title: is “The alphabet”, but the outline says “Hello!”"),
    ({"number": "Lesson 2"}, "number: the page must say “Lesson 1” first"),
    ({"text": "<p>About 55 minutes.</p>"}, "a note about the making of the lesson, “55 minutes”"),
    ({"text": "<p>▶ marks a recording</p>"}, "a note about the making of the lesson"),
    ({"text": "<p>See plans/a1 and cto-opus56-a1l1page.</p>"}, "a note about the making of the lesson"),
    ({"text": "<h2>Нові слова</h2>"}, "only in Ukrainian: “Нові слова”"),
    ({"text": "<img alt='Кіт на столі'>"}, "only in Ukrainian: “Кіт на столі”"),
    ({"text": "<p>As an AI I like this.</p>"}, "AI persona disclaimer"),
    ({"text": "<p>Apologies, I misunderstood the request.</p>"}, "AI apology text"),
    ({"title": SORRY, "text": f"<p>кіт is “cat”. {SORRY}. Sorry, I misunderstood.</p>"}, "AI apology text"),
    ({"text": "<p>Here is кавa.</p>"}, "Latin letters inside «кавa»"),
    ({"letters": ""}, "has letters not taught yet"),
    ({"letters": ALL_LETTERS + island("LetterGrid", {"letters": [{**CARD, "key_word": "сир"}]})}, "does not have the letter"),
    ({"letters": ALL_LETTERS + island("LetterGrid", {"letters": [{**CARD, "sound": ""}]})}, "letter card К: has no sound"),
    ({"letters": ALL_LETTERS + island("LetterGrid", {"letters": [CARD, CARD]})}, "has the video of another letter"),
    ({"letters": ALL_LETTERS + island("LetterGrid", {"letters": [{**CARD, "lower": "л"}]})}, "are not one letter"),
    ({"after": "<h3>Exercise 18. Empty</h3><p>Choose.</p>"}, "Exercise 18. Empty: a heading without an exercise"),
    ({"after": f"<h3>Exercise 26. Late</h3>{island('StressWords', PARTS['StressWords'])}"}, "must be numbered 1 to 18"),
    ({"after": f"<h3>Exercise 18. Mute</h3>{island('StressWords', PARTS['StressWords'])}"}, "is not told what to do"),
    ({"after": f"<h3>Exercise 18. New</h3>{island('Crossword', {})}"}, "the exercise type Crossword has no rule yet"),
    ({"after": f"<h2>More</h2>{island('Quiz', PARTS['Quiz'])}"}, "stands outside an exercise"),
    ({"text": "<p>That greeting has two beats.</p>"}, "calls a syllable a beat, “two beats”"),
    ({"text": "<p>Each beat in a word has a vowel.</p>"}, "calls a syllable a beat"),
    ({"text": island("Quiz", {"questions": [{"optionWhy": ["The stronger beat is the last."]}]})}, "calls a syllable a beat"),
    ({"guide": ""}, "no teaching part (HandwritingGuide) stands directly before the practice"),
    ({"guide": island("HandwritingGuide", TAUGHT_LETTERS) + island("DialogueBox", PARTS["DialogueBox"])}, "no teaching part"),
    ({"guide": island("HandwritingGuide", {**TAUGHT_LETTERS, "letters": []})}, "letters that nothing teaches: к"),
    ({"guide": island("HandwritingGuide", {**TAUGHT_LETTERS, "words": []})}, "needs two or three joined words"),
    ({"parts": {**PARTS, "Handwriting": {"lines": ["мама"]}}}, "does not link back to its teaching part"),
    ({"shown": "кіт has і in the middle."}, "the answer stands on the page before the learner answers"),
]  # fmt: skip


@pytest.mark.parametrize(("change", "reason"), PAGE_FAULTS)
def test_a_fault_on_the_page_is_caught(
    change: dict, reason: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Defect class: a text, course or numbering fault reaches the reader."""
    code, out = run(tmp_path, capsys, lesson(**{"parts": PARTS, "letters": ALL_LETTERS, **change}))
    assert (code, reason in out) == (1, True), out


KEY_FAULTS = [
    ("Quiz", "questions.0.options.1.correct", True, "2 right answers"),
    ("Quiz", "questions.0.options.1.text", "кіт", "stands there twice"),
    ("Quiz", "questions.0.optionWhy.1", " ", "no feedback"),
    ("Quiz", "questions.0.sounds", [], "no recording"),
    ("Quiz", "questions.0.sounds.0", said("кит"), "but the recording says “кит”"),
    ("Quiz", "questions.0.options", [option("кіт"), option("кит", True)], "is “кіт” in the word list"),
    ("Quiz", "questions.0.options", None, "another shape"),
    ("Quiz", "englishOnly", False, "can turn Ukrainian"),
    ("FillIn", "items.0.answer", "і", "but the recording says “сир”"),
    ("FillIn", "items.0.options", ["і", "у"], "must hold “и” once"),
    ("FillIn", "items.0.explanation", "", "no feedback"),
    ("FillIn", "items.0.options", [], "must hold “и” once"),
    ("FillIn", "items.0.sentence", "с[blank]р", "needs one gap"),
    ("MarkTheWordsActivity", "correctWords", ["В", "в", "Г"], "is not in the row"),
    ("MarkTheWordsActivity", "correctWords", [], "the key is empty"),
    ("MarkTheWordsActivity", "sound", None, "no recording"),
    ("ImageToLetter", "items.0.distractors", ["т"], "offered twice"),
    ("ImageToLetter", "items.0.optionWhy", ["Two arches."], "no feedback"),
    ("ImageToLetter", "items.0.optionWhy", ["Two arches.", " "], "no feedback"),
    ("ImageToLetter", "items.0.sound", None, "no recording"),
    ("CountSyllables", "items.0.correct", 3, "2 syllables, but the key says 3"),
    ("CountSyllables", "items.0.sound", said("вода́"), "the recording says “вода”"),
    ("CountSyllables", "maxCount", 1, "there is no button 2"),
    ("DivideWords", "items.0.answer", "ка́·в", "the parts ка́ в do not make the word"),
    ("DivideWords", "items.0.answer", "к·а́ва", "“к” is not a syllable"),
    ("DivideWords", "items.0.answer", "ка́ва", "“ка́ва” is not a syllable"),
    ("DivideWords", "items.0.explanation", "", "no feedback"),
    ("DivideWords", "items.0.sound", said("вода́"), "the recording says “вода”"),
    ("DivideWords", "isUkrainian", None, "can turn Ukrainian"),
    ("StressWords", "sounds.0.text", "вода", "exactly one stress"),
    ("StressWords", "sounds.0.text", "вод\u0301а", "on a vowel"),
    ("StressWords", "sounds.0.text", "\u0301вода\u0301", "exactly one stress"),
    ("Anagram", "items.0.scrambled", "т и к", "do not make the word"),
    ("Anagram", "items.0.scrambled", "к і т", "already stand in the right order"),
    ("Anagram", "items.0.sound", said("кит"), "the recording says “кит”"),
    ("Order", "correct_order", [1, 1], "must name each line once"),
    ("Order", "correct_order", [0, 1], "already stand in the right order"),
    ("Order", "explanation", "", "no feedback"),
    ("Order", "sounds", {}, "no recording"),
    ("MatchUpAloud", "pairs.1.left", "так", "two answers are right"),
    ("MatchUpAloud", "pairs.1.why", "", "no feedback"),
    ("MatchUpAloud", "sounds", {}, "no recording"),
    ("GroupSort", "groups.Drinks.0.text", "ма́ма", "in two groups"),
    ("GroupSort", "groups.Drinks.0.why", "", "no feedback"),
    ("GroupSort", "sounds", {}, "no recording"),
    ("TypeWords", "items.0.sound", said("так"), "the recording says “так”"),
    ("TypeWords", "rows", [["н"]], "the keyboard has no і"),
    ("TypeWords", "items.0.answers", ["ні?"], "the keyboard has no ?"),
    ("DialogueBox", "exchanges.0.audioUrl", "", "needs a recording"),
    ("DialogueBox", "exchanges.0.translationEn", "Sorry, I cannot help with that.", "AI refusal text"),
    ("WatchAndRepeat", "items.0.video", "https://example.org/", "no video"),
    ("Handwriting", "copy", "тато", "was not traced before"),
    ("TrueFalseQuestion", "isTrue", False, "the key must be True"),
    ("TrueFalseQuestion", "statement", "Я не кіт.", "the key must be False"),
    ("TrueFalseQuestion", "sound", said("сир"), "the picture shows “сир”, so the key must be False"),
    ("TrueFalseQuestion", "image", None, "no picture"),
    ("TrueFalseQuestion", "image.alt", "", "no words for a learner who does not see it"),
    ("TrueFalseQuestion", "explanation", "", "no feedback"),
    ("TrueFalseQuestion", "isUkrainian", None, "can turn Ukrainian"),
    ("UnjumbleQuestion", "words", "кит. / Я", "do not make the sentence"),
    ("UnjumbleQuestion", "words", "кіт, / Я", "do not make the sentence"),
    ("UnjumbleQuestion", "words", "Я / кіт.", "already stand in the right order"),
    ("UnjumbleQuestion", "hint", "", "does not see the English"),
    ("UnjumbleQuestion", "explanation", "", "no feedback"),
    ("UnjumbleQuestion", "sound", said("кіт"), "the recording says “кіт”"),
    ("UnjumbleQuestion", "isUkrainian", None, "can turn Ukrainian"),
    *((name, place, "", "no recording") for name, place in [
        ("FillIn", "items.0.sound.url"), ("CountSyllables", "items.0.sound.url"), ("DivideWords", "items.0.sound.url"), ("StressWords", "sounds.0.url"),
        ("Anagram", "items.0.sound.url"), ("TypeWords", "items.0.sound.url"),
        ("TrueFalseQuestion", "sound.url"), ("UnjumbleQuestion", "sound.url")]),
]  # fmt: skip


@pytest.mark.parametrize(("name", "place", "value", "reason"), KEY_FAULTS)
def test_a_wrong_key_is_caught(
    name: str, place: str, value: object, reason: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Defect class: a wrong key, a second right answer, missing feedback or a silent answer."""
    parts = copy.deepcopy(PARTS)
    *path, last = [int(step) if step.isdigit() else step for step in place.split(".")]
    target: object = parts[name]
    for step in path:
        target = target[step]  # type: ignore[index]
    target[last] = value  # type: ignore[index]
    code, out = run(tmp_path, capsys, lesson(parts, letters=ALL_LETTERS))
    assert (code, f". {name}: " in out, reason in out) == (1, True, True), out


def test_a_sentence_tile_without_its_comma_is_caught(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Defect class: the learner builds a sentence whose comma is missing, although the answer beside it has one."""
    parts = copy.deepcopy(PARTS)
    parts["UnjumbleQuestion"] |= {"wordsAreJumbled": True, "words": "кіт. / Я", "answer": "Я, кіт."}
    code, out = run(tmp_path, capsys, lesson(parts, letters=ALL_LETTERS))
    assert (code, "a tile has other punctuation than the sentence" in out) == (1, True), out


@pytest.mark.parametrize(
    ("page", "folder", "reason"),
    [
        (None, "a1-lesson-01", "lesson 1: page: the site has 0 pages"),
        (lesson(PARTS), "a1-lesson-115", "lesson 115: number: the outline has no such lesson"),
        ("<html><body></body></html>", "a1-lesson-01", "exercises: the page has none"),
    ],
)
def test_a_lesson_is_found_by_itself(
    page: str | None, folder: str, reason: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Defect class: a lesson without a page, or a page nobody registered, passes unseen."""
    code, out = run(tmp_path, capsys, page, folder)
    assert (code, reason in out) == (1, True), out


@pytest.mark.parametrize(
    ("name", "changes"),
    [
        ("MarkTheWordsActivity", {"text": "Я ба́чу дім.", "correctWords": ["дім"]}),
        ("Handwriting", {"copy": None}),
        ("Handwriting", {"print": True, "guided": None, "lines": ["Т т"], "copy": None}),  # printed letters need no teaching part
        ("DialogueBox", {"exchanges": [{**PARTS["DialogueBox"]["exchanges"][0], "translationEn": "Two beats of music. My heart beats."}]}),
        ("FillIn", {"items": [{**PARTS["FillIn"]["items"][0], "mode": "orthography", "sentence": "с[blank]р",
                               "explanation": "", "optionWhy": ["No: сір.", "Yes: сир."]}]}),
        ("MatchUpAloud", {"pairs": [{**pair, "right": "a short word"} for pair in PARTS["MatchUpAloud"]["pairs"]]}),
        ("Anagram", {"items": [{"scrambled": "и ї в К", "answer": "Ки́їв", "sound": said("Ки́їв")}]}),
        ("WatchAndRepeat", {"items": [{"video": "https://youtu.be/hvB3VpcR3ZE?t=3", "letter": "А"}]}),
        ("TrueFalseQuestion", {"statement": "Я не кіт.", "isTrue": False}),
        ("TrueFalseQuestion", {"statement": "Я не кит.", "isTrue": True}),
        ("UnjumbleQuestion", {"wordsAreJumbled": True, "words": "кіт. / Я,", "answer": "Я, кіт."}),
    ],
)  # fmt: skip
def test_what_an_exercise_accepts_passes(
    name: str, changes: dict, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Defect class: a rule refuses data that the exercise on the site can show."""
    code, out = run(tmp_path, capsys, lesson({**PARTS, name: {**PARTS[name], **changes}}, letters=ALL_LETTERS))
    assert code == 0, out


def test_the_whole_outline_can_pass() -> None:
    """Defect class: a rule refuses a title of the outline, a word the table teaches, or a phrase to learn by ear."""
    tables = course.tables()
    words = tables.table("words.tsv")
    page = Page(2, Path(), None)  # type: ignore[arg-type]
    page.lines = [Line(f"{word['stressed']} {word['english']}", "words", "text", False) for word in words]
    faults = text.text_faults(page, 20)
    for row in tables.table("lessons.tsv"):
        page.title, page.lines = row["title"], [Line(row["title"], "title", "heading", False)]
        faults += text.text_faults(page, 20)
    assert faults == []

    page.lines = [Line(line, "talk", "text", False) for line in ("Lesson 2", "Дя́кую! Будь ла́ска!")]
    page.passage = ["кіт"] * 15
    assert course.course_faults(page, {**ROW, "lesson": 2, "title": page.title}, words, tables.LETTERS) == []


def test_the_word_list_gives_the_meaning(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Defect class: an earlier list hides the meaning of a word, and a wrong key passes."""
    parts = copy.deepcopy(PARTS)
    parts["Quiz"]["questions"][0].update(options=[option("кіт"), option("кит", True)], sounds=[said("кава")])
    places = "<ul><li><button>кіт</button> at the end</li></ul>"
    code, out = run(tmp_path, capsys, lesson(parts, letters=ALL_LETTERS, text=places))
    assert (code, "“cat” is “кіт” in the word list" in out) == (1, True), out


@pytest.mark.parametrize(
    "item",
    [
        {"explanation": "", "optionWhy": ["No: сір.", "Yes: сир."]},
        {"mode": "orthography", "optionWhy": []},
        {"mode": "form-choice", "optionWhy": ["No: сір."]},
        {"mode": "form-choice", "explanation": " "},
    ],
)
def test_feedback_the_exercise_does_not_show_is_no_feedback(
    item: dict, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Defect class: feedback that FillIn ignores in the mode of the item counts as feedback."""
    item = {**PARTS["FillIn"]["items"][0], **item}
    code, out = run(tmp_path, capsys, lesson({**PARTS, "FillIn": {"englishOnly": True, "items": [item]}}))
    assert (code, "an answer has no feedback" in out) == (1, True), out


def test_a_missing_build_or_lesson_is_an_error(tmp_path: Path) -> None:
    """Defect class: the check reads nothing and reports success."""
    assert check.main(["--dist", str(tmp_path)]) == 2
    (tmp_path / "index.html").write_text("", encoding="utf-8")
    assert check.main(["7", "--dist", str(tmp_path), "--data", str(tmp_path)]) == 2


def test_the_command_refuses_a_computer_recording_of_an_unnamed_model(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    with patch.object(check, "sources", lambda *_: {"x": {"source": sound.GEMINI}}):
        code, out = run(tmp_path, capsys, lesson(PARTS, letters=ALL_LETTERS))
    assert code == 1
    assert f"{SOUND}: is in a computer-made voice and has no row" in out


@pytest.mark.site_toolchain
def test_every_word_aloud_checks_phrases_and_only_excuses_named_words(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """The same words heard elsewhere cannot excuse a silent phrase, even with a print-only sentence in voices.tsv."""
    data = tmp_path / "data/lesson-01"
    source = data / "lesson.ts"
    lesson_data = """
        export const lesson = {
          number: 1, everyWordAloud: true, sounds: {},
          cover: { lead: 'Це сік.', text: ['мак'] }, parts: []
        };
    """

    def prepare(receipt: dict) -> None:
        source.write_text(lesson_data, encoding="utf-8")
        (tmp_path / "lesson-01/voices.tsv").write_text(
            "file\ttext\tspeaker\toriginal\n\tмак\tno recording\twrong stress\n\tЦе сік.\tno recording\tno take\n",
            encoding="utf-8",
        )

    code, out = run(tmp_path, capsys, lesson(PARTS, letters=ALL_LETTERS), change=prepare)
    assert code == 1 and "Це сік." in out and "cover" in out
    assert "1 fault(s)" in out and "cover, text: “мак”" not in out
    source.write_text(lesson_data.replace("everyWordAloud: true", "everyWordAloud: false"), encoding="utf-8")
    page = read_page(tmp_path / "dist/preview/a1-lesson-01/index.html", 1)
    silent: list[dict] = []
    sound.sources(page, source, check.SITE, silent)
    assert not silent


def test_the_command_checks_sound_and_links(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Defect class: the checks of sound and links exist, but the command does not use them."""
    code, out = run(tmp_path, capsys, lesson(PARTS, letters=ALL_LETTERS), whole=True)
    assert code == 1
    assert f"{SOUND}: the file is not on the site" in out
    assert "nobody has opened https://www.youtube.com/watch?v=hvB3VpcR3ZE" in out


def test_the_command_checks_the_conversations(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Defect class: the check of the conversations exists, but the command does not use it."""
    silent = {"DialogueBox": {**PARTS["DialogueBox"], "exchanges": [{"text": "До́брий день!", "translationEn": "Hello!"}]}}
    code, out = run(tmp_path, capsys, lesson(PARTS | silent, letters=ALL_LETTERS), whole=True)
    assert (code, "DialogueBox: “До́брий день!” has no recording" in out) == (1, True), out


def test_the_command_checks_the_order_of_a_conversation(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Defect class: the rules about lines before the whole exist, but the command does not run them."""
    text = f"<div data-lines-first>{island('WholeConversation', said('До́брий день!'))}</div>"
    code, out = run(tmp_path, capsys, lesson(PARTS, letters=ALL_LETTERS, text=text))
    assert code == 1 and "“До́брий день!” is not in a table before the button of its whole conversation" in out


def test_the_command_prints_each_word_without_a_recording(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Defect class: a word stays without its sound, and the command asks for it all the same, also in an exercise or on a
    letter card, or says nothing."""

    def voices(_: dict) -> None:
        rows = "file\ttext\tspeaker\toriginal\n\tви́хід\tno recording\tthe и sounds like і\n\tка́ва\tno recording\tnoisy\n"
        (tmp_path / "lesson-01/voices.tsv").write_text(rows, encoding="utf-8")

    silent = {"CountSyllables": {**copy.deepcopy(PARTS["CountSyllables"]), "items": [{"word": "ви́хід", "correct": 2}]}}
    card = island("LetterGrid", {"letters": [{**CARD, "sound": None}]})
    page = lesson(PARTS | silent, letters=card, text="<p>Ви́хід, вхід</p>")
    (tmp_path / "before").mkdir()
    _, before = run(tmp_path / "before", capsys, page, whole=True)
    assert "has no sound" in before and "“ви́хід”: no recording plays" in before
    _, out = run(tmp_path, capsys, page, change=voices, whole=True)
    assert "has no sound" not in out and "“ви́хід”: no recording plays" not in out
    assert "lesson 1: note, “ви́хід” has no recording: the и sounds like і" in out
    assert "“вхід” has no recording" in out and "“вихід” has no recording" not in out


SILENT = [  # an item of each type, with a line that has a word without a recording
    ("Quiz", {"questions": [{"question": "**ВИХІД**", "options": [option("Exit", True), option("Entrance")],
                             "optionWhy": ["Ви́хід is the way out.", "That is вхід."], "sounds": None}]}, "questions.0.question", "What do you hear? ВИХІД"),
    ("Quiz", {"questions": [{"question": "Which door has ВИХІД?", "options": [option("Door B", True), option("Door A")],
                             "optionWhy": ["Ви́хід is the way out.", "That is the way in."]}]}, "questions.0.question", "Listen. Which door has ВИХІД?"),
    ("Quiz", {"questions": [{"question": "Ask if it is the exit.", "options": [option("Це ви́хід?", True), option("Це ви́хід.")],
                             "optionWhy": ["You ask.", "You tell."], "sounds": []}]}, "questions.0.question", "Press play."),
    ("FillIn", {"items": [{"sentence": "Це ___.", "answer": "ви́хід", "options": ["вхід", "ви́хід"], "explanation": "Out."}]},
     "items.0.sentence", "(Play the recording) Це ___."),
    ("MarkTheWordsActivity", {"text": "в и х і д", "unit": "letters", "correctWords": ["х"], "sound": None}, "", ""),
    ("ImageToLetter", {"items": [{"answer": "к", "distractors": ["м"], "optionWhy": ["Two arms.", "Two peaks."], "sound": None}]},
     "items.0.alt", "The letter you hear"),
    ("CountSyllables", {"items": [{"word": "ви́хід", "correct": 2}]}, "", ""),
    ("DivideWords", {"items": [{"word": "ви́хід", "answer": "ви́·хід", "explanation": "Both have и or і."}]}, "", ""),
    ("Anagram", {"items": [{"scrambled": "д и х і в", "answer": "ви́хід", "sound": None}]}, "", ""),
    ("Order", {"items": ["Це ви́хід.", "До́брий день!"], "sounds": {"До́брий день!": SOUND}}, "", ""),
    ("MatchUpAloud", {"pairs": [{"left": "ви́хід", "right": "exit", "why": "The way out."}], "sounds": {}}, "", ""),
    ("GroupSort", {"groups": {"Doors": [{"text": "ви́хід", "why": "The way out."}]}, "sounds": {}}, "", ""),
    ("TypeWords", {"rows": [[*"вихідце"]], "items": [{"prompt": "This is the exit.", "answers": ["Це ви́хід"]}]},
     "items.0.prompt", "Listen and type."),
    ("TypeWords", {"rows": [[*"вихідце"]], "items": [{"prompt": "This is the exit.", "answers": ["Це ви́хід"]}]}, "items.0.prompt", "Word 3"),
    ("DialogueBox", {"exchanges": [{"text": "Це ви́хід?", "translationEn": "Is it the exit?", "audioUrl": None}]}, "", ""),
]  # fmt: skip


def _print_faults(tmp_path: Path, parts: dict[str, dict], *lines: str) -> list[Fault]:
    path = tmp_path / "index.html"
    path.write_text(lesson(parts), encoding="utf-8")
    page = read_page(path, 1)
    silent = [(line, "no whole take") for line in lines]
    return [
        *exercise_faults(page, 1, {}, sound.printed_only(silent)),
        *(Fault(1, place, reason) for place, reason in sound._silent_faults(page, silent, {})),
    ]


def test_each_final_mark_needs_its_own_row_but_the_quiz_counts_once(tmp_path: Path) -> None:
    lines = ["Кафе́ відчи́нено?", "Кафе́ відчи́нено!", "Кафе́ відчи́нено."]
    questions = [
        {
            "question": prompt,
            "options": [option(line, line == answer) for line in lines],
            "optionWhy": ["Ask.", "Call out.", "Tell."],
        }
        for answer, prompt in zip(lines, ["Ask.", "Call out.", "Tell."], strict=True)
    ]
    quiz = {"englishOnly": True, "questions": questions}
    parts = {"Quiz": quiz, "StressWords": PARTS["StressWords"], "Anagram": PARTS["Anagram"]}
    assert _print_faults(tmp_path, parts, *lines) == []
    for missing in lines:
        faults = _print_faults(tmp_path, parts, *(line for line in lines if line != missing))
        assert [fault.place for fault in faults] == ["Exercise 1. Quiz"]
    quiz["instruction"] = "Listen and choose."
    assert _print_faults(tmp_path, parts, *lines)


def test_door_labels_in_the_other_order_need_another_row(tmp_path: Path) -> None:
    lines = ["ВХІД ВИХІД", "ВИХІД ВХІД"]
    questions = [
        {
            "question": "Which door?",
            "options": [option("A", True), option("B")],
            "optionWhy": ["Yes.", "No."],
            "image": {"alt": f"Door A on the left reads {left}. Door B on the right reads {right}."},
        }
        for left, right in (line.split() for line in lines)
    ]
    parts = {
        "Quiz": {"englishOnly": True, "questions": questions},
        "Anagram": PARTS["Anagram"],
        "StressWords": PARTS["StressWords"],
    }
    assert _print_faults(tmp_path, parts, *lines) == []
    assert [f.place for f in _print_faults(tmp_path, parts, lines[0])] == ["Exercise 1. Quiz"]


def test_a_printed_answer_needs_its_exact_completed_sentence(tmp_path: Path) -> None:
    line = "Це ви́хід."
    fill = {
        "englishOnly": True,
        "items": [{"sentence": "Це ___.", "answer": "ви́хід", "options": ["ви́хід", "вхід"], "explanation": "Out."}],
    }
    typed = {"rows": [[*"вихідце"]], "items": [{"prompt": "This is the exit.", "answers": [line]}]}
    for name, props in (("FillIn", fill), ("TypeWords", typed)):
        parts = {name: props, "StressWords": PARTS["StressWords"], "Anagram": PARTS["Anagram"]}
        assert _print_faults(tmp_path, parts, line) == []
        for rows in ([], ["Це ви́хід?"], ["це вихід."]):
            assert any(f.place == f"Exercise 1. {name}" for f in _print_faults(tmp_path, parts, *rows))


def test_video_and_handwriting_cannot_raise_the_third_allowed_in_print(tmp_path: Path) -> None:
    line = "Це ви́хід."
    parts = {
        "TypeWords": {"rows": [[*"вихідце"]], "items": [{"prompt": "This is the exit.", "answers": [line]}]},
        "Anagram": PARTS["Anagram"],
        "WatchAndRepeat": PARTS["WatchAndRepeat"],
        "Handwriting": PARTS["Handwriting"],
    }
    assert [f.place for f in _print_faults(tmp_path, parts, line)] == ["exercises"]
    assert _print_faults(tmp_path, {**parts, "StressWords": PARTS["StressWords"]}, line) == []


def _item_faults(tmp_path: Path, name: str, props: dict, *silent: str) -> list[str]:
    """The faults of one exercise when these words have no recording."""
    cards = island("LetterGrid", {"letters": [{**CARD, "key_word": "ви́хід"}]})
    path = tmp_path / "index.html"
    path.write_text(lesson({name: {**copy.deepcopy(PARTS[name]), **props}}, letters=cards), encoding="utf-8")
    quiet = sound.printed_only([(word, "no good take") for word in silent])
    return [fault.reason for fault in exercise_faults(read_page(path, 1), 1, {}, quiet)]


CAPITALS = ("Це украї́нська мо́ва.", "Це Украї́нська мо́ва.", "Це англі́йська мо́ва.")
MARKS = ("Кафе́ відчи́нено.", "Кафе́ відчи́нено?", "Кафе́ відчи́нено!")


@pytest.mark.parametrize(
    ("texts", "plays", "fits"),
    [
        (CAPITALS, "Це украї́нська мо́ва.", True),
        (CAPITALS, "Це украї́нська мо́ва", True),
        (CAPITALS, "Це англі́йська мо́ва.", False),
        (MARKS, "Кафе́ відчи́нено.", True),
        (MARKS, "Кафе́ відчи́нено?", False),
        (MARKS[::-1], "Кафе́ відчи́нено.", False),
    ],
)
def test_a_recording_fits_options_that_sound_like_it(texts: tuple[str, ...], plays: str, fits: bool, tmp_path: Path) -> None:
    """Defect class: nobody can hear a capital letter, but the check calls the right key wrong; or it misses that the
    recording says a wrong option, such as the question for the statement. The first option is right."""
    options = [option(text, n == 0) for n, text in enumerate(texts)]
    question = {"question": "Which is right?", "options": options, "optionWhy": ["a", "b", "c"], "sounds": [said(plays)]}
    found = _item_faults(tmp_path, "Quiz", {"questions": [question]})
    assert any("but the recording says" in reason for reason in found) != fits, found


@pytest.mark.parametrize(("name", "props", "place", "asks"), SILENT)
def test_an_item_without_a_recording_must_be_solvable_from_print(
    name: str, props: dict, place: str, asks: str, tmp_path: Path
) -> None:
    """Defect class: a word that nobody has recorded well stops its exercise; or any item may lose its recording; or the
    learner is sent to a recording that is not there."""
    assert _item_faults(tmp_path, name, props, "ви́хід") == []
    assert _item_faults(tmp_path, name, props)  # without the row it is a fault, as before
    assert _item_faults(tmp_path, name, props, "вхід", "ви́ходу")
    told = _item_faults(tmp_path, name, {**props, "instruction": "Listen and choose."}, "ви́хід")
    assert len(told) == 1 and "has no recording, but the exercise says “Listen”" in told[0]
    if place:
        changed = copy.deepcopy(props)
        *path, last = [int(step) if step.isdigit() else step for step in place.split(".")]
        target: object = changed
        for step in path:
            target = target[step]  # type: ignore[index]
        target[last] = asks  # type: ignore[index]
        found = _item_faults(tmp_path, name, changed, "ви́хід")
        assert len(found) == 1 and re.search("has no recording, but the exercise says|does not tell the learner what to write", found[0]), found


@pytest.mark.parametrize(
    ("name", "place"),
    [
        *(("Quiz", place) for place in ("heading", "task", "title", "question", "image", "host", "options", "optionWhy")),
        ("FillIn", "sentence"),
        *(("ImageToLetter", place) for place in ("question", "alt", "note", "cue_image")),
        ("CountSyllables", "translation"),
        ("Anagram", "hint"),
        ("TypeWords", "prompt"),
        ("DialogueBox", "title"),
        ("GroupSort", "groups"),
    ],
)
def test_no_text_of_an_exercise_with_a_silent_item_says_listen(name: str, place: str, tmp_path: Path) -> None:
    """Defect class: one of the texts of an exercise sends the learner to a recording that is not there, and the check reads
    only another; or it reads a text that stands outside the exercise."""
    props = {"instruction": "Choose one.", **copy.deepcopy(PARTS[name]), **copy.deepcopy(next(p for kind, p, *_ in SILENT if kind == name))}
    said = "Listen to the word."

    def found(told: dict[str, str]) -> list[str]:
        path = tmp_path / "index.html"
        path.write_text(
            f"<main><p>{said}</p><div data-exercise='1'><h3>Exercise 1. {told.get('heading', 'Doors')}</h3>"
            f"<p class='task'>{told.get('task', 'Read.')}</p>{island(name, props)}</div><p>{said}</p></main>",
            encoding="utf-8",
        )
        return [fault.reason for fault in exercise_faults(read_page(path, 1), 1, {}, sound.printed_only([("ви́хід", "no good take")]))]

    if name == "ImageToLetter":
        props["items"][0]["answer"] = "ви́хід"  # this page has no letter cards
    before = found({})
    assert not [reason for reason in before if "but the exercise says" in reason]
    item = (props.get("questions") or props.get("items") or [props])[0]
    match place:
        case "title":
            props["title"] = said
        case "groups":
            props["groups"][said] = props["groups"].pop("Doors")
        case "options" | "optionWhy":
            item[place] = [*item[place][:-1], {"text": said, "correct": False} if name == "Quiz" and place == "options" else said]
        case "image" | "cue_image" | "host":
            item[place] = {"label" if place == "host" else "alt": said}
        case "heading" | "task":
            pass
        case _:
            item[place] = f"{item.get(place) or ''} {said}"
    after = [reason for reason in found({place: said}) if reason not in before]
    assert len(after) == 1 and "has no recording, but the exercise says “Listen”" in after[0], after


@pytest.mark.parametrize(
    ("name", "key", "empty"),
    [
        ("Quiz", "questions", []),
        *((name, "items", []) for name in ("FillIn", "ImageToLetter", "CountSyllables", "Anagram", "TypeWords", "WatchAndRepeat")),
        ("StressWords", "sounds", []),
        ("Order", "items", []),
        ("MatchUpAloud", "pairs", []),
        ("GroupSort", "groups", {}),
        ("GroupSort", "groups", {"Doors": []}),
        ("DialogueBox", "exchanges", []),
        ("Handwriting", "lines", []),
    ],
)
def test_an_exercise_without_items_is_refused(name: str, key: str, empty: object, tmp_path: Path) -> None:
    """Defect class: the last question is removed, and the learner reads “Listen and choose.” above nothing."""
    found = _item_faults(tmp_path, name, {key: empty, "instruction": "Listen and choose."})
    assert f"{name}: its “{key}” are empty, so the learner has nothing to do" in found


def test_a_silent_question_has_its_word_before_the_answer(tmp_path: Path) -> None:
    """Defect class: the word that nobody can hear stands only in the feedback, so the learner has to guess."""
    question = {"question": "Which door?", "options": [option("Door B", True), option("Door A")], "optionWhy": ["Ви́хід.", "Вхід."]}
    found = _item_faults(tmp_path, "Quiz", {"questions": [question]}, "ви́хід")
    assert found == ["question 1: no recording plays after the answer"]
    seen = {**question, "image": {"url": "/door.webp", "alt": "A door with the sign ВИХІД"}}
    assert _item_faults(tmp_path, "Quiz", {"questions": [seen]}, "ви́хід") == []


def test_a_silent_question_beside_others_that_play_is_not_for_listening(tmp_path: Path) -> None:
    """Defect class: “Listen” above the exercise is true for one question and sends the learner to nothing in another."""
    silent = {"question": "**ВИХІД**", "options": [option("Exit", True), option("Entrance")], "optionWhy": ["Yes.", "No."]}
    questions = [*copy.deepcopy(PARTS["Quiz"]["questions"]), silent]
    assert _item_faults(tmp_path, "Quiz", {"questions": questions, "instruction": "Read and choose."}, "ви́хід") == []
    found = _item_faults(tmp_path, "Quiz", {"questions": questions, "instruction": "Listen and choose."}, "ви́хід")
    assert found == ["“**ВИХІД**” has no recording, but the exercise says “Listen”; no text in it may tell the learner to listen"]


def test_an_exercise_about_stress_needs_its_recordings(tmp_path: Path) -> None:
    """Defect class: the learner must find a stress that nobody pronounces and that the page may not show."""
    found = _item_faults(tmp_path, "StressWords", {"sounds": [{"text": "ви́хід", "url": None}]}, "ви́хід")
    assert found == ["“ви́хід”: no recording plays after the answer"]


def test_a_recorded_answer_beside_a_silent_word_keeps_its_recording(tmp_path: Path) -> None:
    """Defect class: one silent word in a question excuses the missing recording of another answer."""
    question = {"question": "Це **ВИХІД**. Is it?", "options": [option("Так", True), option("Ні")], "optionWhy": ["Yes.", "No."]}
    found = _item_faults(tmp_path, "Quiz", {"questions": [question]}, "ви́хід")
    assert found == ["question 1: no recording plays after the answer"]


def test_a_letter_card_with_a_silent_word_needs_no_sound(tmp_path: Path) -> None:
    """Defect class: the card of a letter waits for a recording that nobody has made; or any card may lose its sound."""
    path = tmp_path / "index.html"
    path.write_text(lesson(PARTS, letters=island("LetterGrid", {"letters": [{**CARD, "sound": None}]})), encoding="utf-8")
    page = read_page(path, 1)
    for silent, count in (([("ка́ва", "no good take")], 0), ([("ка́ву", "no good take")], 1), ([], 1)):
        found = course.course_faults(page, ROW, TABLE, [], sound.printed_only(silent))
        assert sum("has no sound" in fault.reason for fault in found) == count


def fact(word: str, **values: object) -> Callable[[dict], object]:
    return lambda receipt: receipt["ukrainian"]["words"][word].update(values)


CALQUE = {"form": "кушать", "place": "Talk"}


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        (lambda receipt: receipt.clear(), "receipt: the dictionary receipt is missing"),
        (lambda receipt: receipt["ukrainian"].update(sha256="0"), "receipt: the dictionary receipt is old"),
        (lambda receipt: receipt["ukrainian"]["russianisms"].append(CALQUE), "Talk: Russianism “кушать”"),
        (fact("кит", lemmas=[]), "VESUM has no form “кит”"),
        (fact("мене", stress=["ме́не"]), "the stress of “Мене́” is wrong: ме́не"),
        (fact("мене", stress=[]), "no dictionary gives the stress of “Мене́”"),
    ],
)
def test_what_the_dictionaries_say_is_used(
    change: Callable[[dict], object], reason: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Defect class: a wrong form, stress or Russianism, or Ukrainian no dictionary has seen, reaches the reader."""
    code, out = run(tmp_path, capsys, lesson(PARTS, letters=ALL_LETTERS), change=change)
    assert (code, reason in out) == (1, True), out


def entry(word: str, number: int = 1) -> dict:
    return {**TABLE[0], "word": plain(word), "lemma": plain(word), "stressed": word, "lesson": number}


SHOWN = "<ul><li><button>стіл</button> table</li></ul>"
OTHER_STRESS = [{**row, "stressed": row["stressed"].replace("ка́ва", "кава́")} for row in TABLE]


@pytest.mark.parametrize(
    ("text", "table", "kind", "reason"),
    [
        ("<p>ка́ва́</p>", TABLE, "lesson", "“ка́ва́” has two stress marks"),
        ("<p>молоко</p>", TABLE, "lesson", "“молоко” never has a stress mark in the lesson"),
        ("<p>стіл</p>", TABLE, "lesson", "“стіл” is not in the word table, and the lesson does not present it as new"),
        ("<p>стіл</p>", [*TABLE, entry("стіл", 38)], "lesson", "“стіл” comes in lesson 38"),
        (SHOWN, TABLE, "review", "“стіл” is not in the word table"),
        ("", [*TABLE, entry("мак")], "lesson", "“мак” is new in this lesson"),
        ("", OTHER_STRESS, "lesson", "“ка́ва” is “кава́” in the table"),
        (SHOWN, TABLE, "lesson", ""),
        ("<p>рома́н</p>", TABLE, "lesson", "“роман” is not in the word table"),
        ("<p>Рома́н</p>", TABLE, "lesson", ""),  # a man's name
        ("<p>Зима́</p>", [*TABLE, entry("зима́", 60)], "lesson", "“зима” comes in lesson 60"),  # also a surname
        ("<p>Кова́ль</p>", TABLE, "lesson", ""),  # a surname
        ("<p>сыр</p>", TABLE, "lesson", "“сыр” is not in the word table"),  # Russian letters do not hide a word
        ("<p>зв’я́зок</p>", [*TABLE, entry("зв'язо́к")], "lesson", "“зв'я́зок” is “зв'язо́к” in the table"),
        ("<p>сімʼя́ сім’я́</p>", [*TABLE, entry("сім'я́")], "lesson", ""),  # three ways to write one letter
        ("<p>мол[blank]ко</p>", TABLE, "lesson", ""),  # a gap to fill in
        ("<p>алфа́віт алфаві́т</p>", TABLE, "lesson", ""),  # both stresses are right
        ("<p>за́мок замо́к</p>", TABLE, "lesson", ""),  # a castle and a lock
        ("<p>ка́ · ва</p>", TABLE, "lesson", ""),  # a word shown in syllables is the word itself
        ("<p>ка · ва́</p>", TABLE, "lesson", "“кава́” is “ка́ва” in the table"),
        ("<p>вай-фай</p>", TABLE, "lesson", ""),  # no source has its stress
        ("", [*TABLE, entry("з")], "lesson", ""),  # one letter is not looked for
        ("<svg><text>кіт</text><text>кит</text></svg>", TABLE, "lesson", ""),  # two signs in a drawing
    ],
)
def test_the_words_follow_the_word_table(
    text: str, table: list[dict], kind: str, reason: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Defect class: a lesson uses words the learner has not met, or leaves out its own."""
    page = lesson(PARTS, letters=ALL_LETTERS, text=text)
    row = {**ROW, "kind": kind, "teaches": "review" if kind == "review" else "letters"}
    code, out = run(tmp_path, capsys, page, table=table, row=row)
    assert (code, reason in out) == (1 if reason else 0, True), out


WORD_CARD = "{ words: [{ url: '', text: 'до́брий', en: 'good'%s }] }"


@pytest.mark.site_toolchain
@pytest.mark.parametrize(
    ("teaches", "block", "word", "met"),
    [
        ("letters", "{ list: [{ url: '', text: 'до́брий', en: 'good' }] }", "до́брий", True),
        ("letters", WORD_CARD % "", "до́брий", True),
        ("letters", "{ vowels: [{ letter: 'и', words: [{ url: '', text: 'до́брий', en: 'good' }] }] }", "до́брий", True),
        ("letters", "{ alphabet: [{ key_word: 'до́брий', note: 'good' }] }", "до́брий", True),
        ("letters", "{ list: [{ url: '', text: 'До́брий!', en: 'Good!' }] }", "до́брий", True),
        ("letters", "{ list: [{ url: '', text: 'ім’я́', en: 'name' }] }", "ім’я́", True),
        ("letters", "{ list: [{ url: '', text: 'До́брий день!', en: 'Good day!' }] }", "до́брий", False),
        ("letters", "{ list: [{ url: '', text: 'Я до́брий.', en: 'I am kind.' }] }", "до́брий", False),
        ("letters", "{ alphabet: [{ key_word: 'до́брий' }] }", "до́брий", False),
        ("letters", WORD_CARD % ", place: 'at the end'", "до́брий", False),
        ("letters", "{ p: 'до́брий' }", "до́брий", False),
        ("conversation", WORD_CARD % "", "до́брий", False),
        ("letters", WORD_CARD % "", "до́бре", False),  # the course has them in two rows
    ],
)  # fmt: skip
def test_a_word_of_an_earlier_letters_lesson_is_met(
    teaches: str, block: str, word: str, met: bool, tmp_path: Path
) -> None:
    """Defect class: a lesson is refused for a word that a letters lesson gave with its meaning, or a word passes that
    was only printed there, stood beside a position or is another word of the same family."""
    for number in (1, 2):
        (tmp_path / f"data/lesson-{number:02d}").mkdir(parents=True)
        path = tmp_path / f"a1/lesson-{number:02d}/index.html"
        path.parent.mkdir(parents=True)
        # what the page prints for a position looks like a meaning
        shown = f"<p>{word}</p>" if number == 2 else "<ul><li><button>до́брий</button> <span>at the end</span></li></ul>"
        path.write_text(lesson(PARTS, letters=ALL_LETTERS, text=shown), encoding="utf-8")
    source = f"export const lesson = {{ parts: [{{ blocks: [{block}] }}] }};"
    (tmp_path / "data/lesson-01/lesson.ts").write_text(source, encoding="utf-8")
    receipt = facts(path)
    # the dictionary's answer in the receipt of lesson 4
    form = plain(word).replace("’", "'")
    receipt["words"][form]["lemmas"] = {"добре": ["добре", "добрий"], "добрий": ["добрий", "добрити"]}.get(form, [form])
    (tmp_path / "lesson-02").mkdir()
    (tmp_path / "lesson-02/receipt.json").write_text(json.dumps({"ukrainian": receipt}), encoding="utf-8")
    rows = [{**ROW, "teaches": teaches}, {**ROW, "lesson": 2, "teaches": "conversation"}]
    words = [row for row in TABLE if row["word"] != "добрий"]
    table = {"lessons.tsv": rows, "words.tsv": [*words, entry("до́брий", 4), entry("до́бре", 4), entry("ім'я́", 4)]}
    course = SimpleNamespace(table=table.__getitem__, LETTERS=["маотук"])
    found = check.check_lesson(2, [path], course, tmp_path, tmp_path / "data", tmp_path)
    assert any(f"“{form}” comes in lesson 4" in fault.reason for fault in found) is not met


def test_middle_dots_join_syllables_without_fusing_paired_job_titles(tmp_path: Path) -> None:
    path = tmp_path / "index.html"
    path.write_text("<main><p>мо · ло · ко́, журналі́ст · журналі́стка, сім’я́ · кіт</p></main>", encoding="utf-8")
    assert set(ukrainian.page_words(read_page(path, 14))) == {"молоко́", "журналі́ст", "журналі́стка", "сім'я́", "кіт"}


def test_the_receipt_lists_printed_sentences_and_drops_stale_ones(tmp_path: Path) -> None:
    folder = tmp_path / "lesson-01"
    folder.mkdir()
    path = tmp_path / "index.html"
    line = "Це ви́хід."
    path.write_text(lesson({}, text=f"<p>{line}</p>"), encoding="utf-8")
    receipt = folder / "receipt.json"
    receipt.write_text(json.dumps({"ukrainian": {**facts(path), "phrases": []}}), encoding="utf-8")
    course_data = SimpleNamespace(table={"lessons.tsv": [ROW], "words.tsv": TABLE}.__getitem__, LETTERS=[])
    header = "file\ttext\tspeaker\toriginal\n"
    for rows, expected in [(f"\t{line}\tno recording\tjoined\n", {line: "joined"}), ("", {})]:
        (folder / "voices.tsv").write_text(header + rows, encoding="utf-8")
        check.check_lesson(1, [path], course_data, tmp_path, tmp_path, tmp_path, write=True)
        assert json.loads(receipt.read_text()).get("in_print", {}) == expected


def test_receipts_renew_sound_time_only_when_recording_changes(tmp_path: Path) -> None:
    """Reusing a sound time after replacement would leave old teacher approvals in force."""
    folder = tmp_path / "lesson-01"
    folder.mkdir()
    page = tmp_path / "dist/a1/lesson-01/index.html"
    page.parent.mkdir(parents=True)
    page.write_text(lesson({}), encoding="utf-8")
    receipt = folder / "receipt.json"
    old = "2001-01-01T00:00:00Z"
    sound = {SOUND: {"sha256": "a" * 64, "loudness": -18}}
    receipt.write_text(json.dumps({"ukrainian": {**facts(page), "phrases": []}, "sound": sound, "sound_recorded_at": old}))
    course_data = SimpleNamespace(table={"lessons.tsv": [ROW], "words.tsv": TABLE}.__getitem__, LETTERS=[])
    with patch.object(check, "listen", return_value=sound):
        check.check_lesson(1, [page], course_data, tmp_path / "dist", tmp_path, tmp_path, write=True)
        assert json.loads(receipt.read_text())["sound_recorded_at"] == old
        sound[SOUND]["sha256"] = "b" * 64
        check.check_lesson(1, [page], course_data, tmp_path / "dist", tmp_path, tmp_path, write=True)
    renewed = json.loads(receipt.read_text())
    assert renewed["sound"] == sound
    timestamp = datetime.fromisoformat(renewed["sound_recorded_at"])
    assert timestamp.tzinfo == UTC and timestamp > datetime.fromisoformat(old)


def test_a_receipt_holds_what_the_dictionaries_say(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Defect class: a receipt that loses a second stress, asks for a name as if it were a common word, or is written
    again although nothing changed; dictionaries that CI does not have are asked there."""
    asked: list[str] = []
    vesum = {
        "замок": [{"lemma": "замок", "tags": "noun"}],
        "Олена": [{"lemma": "Олена", "tags": "noun:prop:fname"}],
        "зима": [{"lemma": "зима", "tags": "noun"}],
        "Зима": [{"lemma": "Зима", "tags": "noun:prop:lname"}],
    }
    vesum |= {"роман": [{"lemma": "роман", "tags": "noun"}], "Роман": [{"lemma": "Роман", "tags": "noun:prop:fname"}]}
    stress = {"замок": ["За́мок", "замо́к"], "Олена": ["Оле́на"], "роман": ["рома́н"], "Роман": ["Ро́ман"]}

    def stresses(forms: list[str]) -> dict:
        asked.extend(forms)
        return {"words": [{"input": w, "readings": [{"stressed_form": x} for x in stress.get(w, [])]} for w in forms]}

    (tmp_path / "lesson-01").mkdir()
    folder = tmp_path / "dist/a1-lesson-01"
    folder.mkdir(parents=True)
    (tmp_path / "dist/index.html").write_text("", encoding="utf-8")
    (folder / "index.html").write_text(lesson({}, text="<p>За́мок, Оле́на, Рома́н, зима́ and кушать</p>"), encoding="utf-8")
    places = ["--dist", str(tmp_path / "dist"), "--data", str(tmp_path), "--receipt-dir", str(tmp_path)]
    course = SimpleNamespace(table={"lessons.tsv": [ROW], "words.tsv": []}.__getitem__, LETTERS=["маотук"])
    problem = {"problems": [{"form": "кушать", "locations": [[1, 0, 6]]}]}
    moved = {"word": "брати́", "phrase": "два брати́", "expected": ["бра́ти"]}
    with (
        patch.object(check, "tables", lambda: course),
        patch("scripts.verification.vesum.verify_words", lambda _: vesum),
        patch("scripts.verification.stress.verify_stresses", stresses),
        patch("scripts.verification.check_text.check_text", lambda **_: problem),
        patch("scripts.verification.stress.check_sentence_stress", lambda text: [moved] if "брати" in text else []),
    ):
        old = json.dumps({"ukrainian": {**facts(folder / "index.html")}})  # written before phrases were checked
        (tmp_path / "lesson-01/receipt.json").write_text(old, encoding="utf-8")
        check.main([*places, "--receipts"])
        out = capsys.readouterr().out
        check.main([*places, "--receipts"])
        check.main(places)
    receipt = json.loads((tmp_path / "lesson-01/receipt.json").read_text(encoding="utf-8"))["ukrainian"]
    assert sorted(asked) == ["Олена", "Роман", "замок", "зима", "кушать", "кіт", "роман"]
    assert receipt["words"]["замок"] == {"lemmas": ["замок"], "stress": ["за́мок", "замо́к"]}
    assert receipt["words"]["олена"] == {"lemmas": ["Олена"], "stress": ["оле́на"], "name": "always"}
    assert receipt["words"]["роман"] == {"lemmas": ["Роман", "роман"], "stress": ["ро́ман", "рома́н"], "name": "always"}
    assert receipt["words"]["зима"]["name"] == "perhaps"
    assert receipt["phrases"] == []
    assert receipt["russianisms"] == [{"form": "кушать", "place": "Hello!"}]
    assert "for a person: no dictionary has the stress of “кушать”" in out
    assert "for a person: “за́мок” can also be “замо́к”" in out


def test_find_lessons_reads_public_a1_lesson_and_skips_preview_redirect(tmp_path: Path) -> None:
    """Defect class: preview_redirect_collides_with_public_lesson_check."""
    data = tmp_path / "data"
    (data / "lesson-01").mkdir(parents=True)
    dist = tmp_path / "dist"
    public_page = dist / "a1/lesson-01/index.html"
    public_page.parent.mkdir(parents=True)
    public_page.write_text("<html><body><main><h1>Hello!</h1></main></body></html>", encoding="utf-8")
    redirect_stub = dist / "preview/a1-lesson-01/index.html"
    redirect_stub.parent.mkdir(parents=True)
    redirect_stub.write_text(
        '<!doctype html><meta http-equiv="refresh" content="0;url=/a1/lesson-01/">', encoding="utf-8"
    )
    assert check.find_lessons(dist, data) == {1: [public_page]}


def test_known_bad_recording_hash_refused_in_other_lessons(tmp_path: Path) -> None:
    """Defect class: a recording known to be wrong (dym.mp3 or kyiv.mp3) is copied under another name into lesson 4."""
    bad_sha = next(iter(check.BAD_RECORDING_HASHES))
    folder = tmp_path / "lesson-04"
    folder.mkdir()
    page = tmp_path / "dist/a1/lesson-04/index.html"
    page.parent.mkdir(parents=True)
    page.write_text(lesson(PARTS, letters=ALL_LETTERS, number="Lesson 4"), encoding="utf-8")
    audio = tmp_path / "dist/audio/a1/lesson-04/renamed.mp3"
    audio.parent.mkdir(parents=True)
    audio.write_bytes(b"fake-audio")
    receipt = folder / "receipt.json"
    sound = {
        "/audio/a1/lesson-04/renamed.mp3": {
            "text": "кіт",
            "sha256": bad_sha,
            "seconds": 0.6,
            "wait": 0.05,
            "loudness": -18.0,
            "edge": -50.0,
            "word": "кіт",
            "said": "кіт",
            "instead": "",
            "by": -3.0,
            "away": 0.1,
            "vowels": [],
            "stress": [],
        }
    }
    receipt.write_text(json.dumps({"ukrainian": facts(page), "sound": sound}), encoding="utf-8")
    row4 = {**ROW, "lesson": 4}
    course_data = SimpleNamespace(table={"lessons.tsv": [row4], "words.tsv": TABLE}.__getitem__, LETTERS=[])
    faults = check.check_lesson(4, [page], course_data, tmp_path / "dist", tmp_path, tmp_path)
    assert any("known bad recording" in f.reason for f in faults), faults


def test_case_3a_receipts_writes_sound_check_run_and_hand_typed_receipt_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Defect class (case 3a): a hand-typed receipt.json without --receipts sound_check_run provenance passes a1_course.check."""
    monkeypatch.setenv("LEARN_UKRAINIAN_SERVER_ROLE", "main-server")
    folder = tmp_path / "lesson-04"
    folder.mkdir()
    page = tmp_path / "dist/a1/lesson-04/index.html"
    page.parent.mkdir(parents=True)
    page.write_text(lesson(PARTS, letters=ALL_LETTERS, number="Lesson 4"), encoding="utf-8")
    audio = tmp_path / "dist/audio/a1/lesson-04/ok.mp3"
    audio.parent.mkdir(parents=True)
    audio.write_bytes(b"ok-audio")
    receipt = folder / "receipt.json"
    sound = {
        "/audio/a1/lesson-04/ok.mp3": {
            "text": "кіт",
            "sha256": "b" * 64,
            "seconds": 0.6,
            "wait": 0.05,
            "loudness": -18.0,
            "edge": -50.0,
            "word": "кіт",
            "said": "кіт",
            "instead": "",
            "by": -3.0,
            "away": 0.1,
            "vowels": [],
            "stress": [],
        }
    }
    row4 = {**ROW, "lesson": 4}
    course_data = SimpleNamespace(table={"lessons.tsv": [row4], "words.tsv": TABLE}.__getitem__, LETTERS=[])

    # 1. Hand-typed receipt lacking sound_check_run is refused.
    receipt.write_text(json.dumps({"ukrainian": {**facts(page), "phrases": []}, "sound": sound}), encoding="utf-8")
    faults_hand = check.check_lesson(4, [page], course_data, tmp_path / "dist", tmp_path, tmp_path)
    assert any("sound_check_run" in f.reason for f in faults_hand), faults_hand

    # 2. Running check_lesson(..., write=True) writes valid sound_check_run provenance matching sound_sha256.
    with (
        patch.object(check, "listen", return_value=sound),
        patch.object(check, "sources", return_value=ATTRIBUTION),
        patch.object(check, "ask_links", return_value={}),
        patch.object(check, "link_faults", return_value=[]),
        patch.object(check, "sound_verdicts", return_value=([], [])),
        patch.object(check, "doubts", return_value=[]),
        patch.object(check, "sound_faults", return_value=[]),
        patch.object(check, "said_faults", return_value=[]),
    ):
        faults_written = check.check_lesson(
            4,
            [page],
            course_data,
            tmp_path / "dist",
            tmp_path,
            tmp_path,
            write=True,
            runner="final-reviewer-sol",
            run_id="run-12345678",
        )
    assert faults_written == [], faults_written
    written = json.loads(receipt.read_text(encoding="utf-8"))
    run_meta = written["sound_check_run"]
    assert run_meta["runner"] == "final-reviewer-sol"
    assert run_meta["run_id"] == "run-12345678"
    assert run_meta["host"] == "main-server"
    assert run_meta["sound_sha256"].startswith("sha256-b64:")
    assert "Yehor/w2v-xls-r-uk" in run_meta["models"]


def test_round1_f3_f7_receipts_rehears_hand_typed_refuses_non_main_and_preserves_valid_unchanged(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Defect class (PR C F3 & F7): --receipts stamps hand-typed sound without calling hear_all, stamps on non-main host, or churns run_id on unchanged valid receipts."""
    from scripts.a1_course import sound as sound_mod
    from scripts.a1_course import vowels as vowels_mod

    folder = tmp_path / "lesson-04"
    folder.mkdir()
    (folder / "lesson.ts").write_text(
        'export const recordings = { ok: { source: "https://www.ukrainianlessons.com/a", voice: "anna", uk: "кіт" } };',
        encoding="utf-8",
    )
    page = tmp_path / "dist/a1/lesson-04/index.html"
    page.parent.mkdir(parents=True)
    page.write_text(
        lesson(PARTS, letters=ALL_LETTERS, number="Lesson 4").replace(
            "</main>",
            '<p>Anna Ohoiko</p><button data-say="/audio/a1/lesson-04/ok.mp3">кіт</button></main>',
        ),
        encoding="utf-8",
    )
    audio = tmp_path / "dist/audio/a1/lesson-04/ok.mp3"
    audio.parent.mkdir(parents=True)
    audio.write_bytes(b"ok-audio-bytes")
    audio_sha = hashlib.sha256(audio.read_bytes()).hexdigest()
    receipt = folder / "receipt.json"
    hand_sound = {
        "/audio/a1/lesson-04/ok.mp3": {
            "text": "кіт",
            "sha256": audio_sha,
            "seconds": 0.6,
            "wait": 0.05,
            "loudness": -18.0,
            "edge": -50.0,
            "word": "кіт",
            "said": "кіт",
            "instead": "",
            "by": -3.0,
            "away": 0.1,
            "vowels": [],
            "stress": [],
        }
    }
    row4 = {**ROW, "lesson": 4}
    course_data = SimpleNamespace(table={"lessons.tsv": [row4], "words.tsv": TABLE}.__getitem__, LETTERS=[])

    # F3 part 1: hand-typed receipt (no sound_check_run) MUST trigger measure + hear_all rather than reusing invented entries.
    receipt.write_text(
        json.dumps({"ukrainian": {**facts(page), "phrases": []}, "sound": hand_sound}), encoding="utf-8"
    )
    hear_calls: list[list[tuple[Path, str]]] = []

    def _fake_hear_all(items):
        batch = list(items)
        hear_calls.append(batch)
        return [
            {"said": "кіт", "instead": "", "by": -3.0, "away": 0.1, "vowels": [], "stress": []}
            for _ in batch
        ]

    monkeypatch.setenv("LEARN_UKRAINIAN_SERVER_ROLE", "main-server")
    with (
        patch.object(sound_mod, "measure", return_value={"seconds": 0.6, "wait": 0.05, "loudness": -18.0, "edge": -50.0}),
        patch.object(vowels_mod, "hear_all", side_effect=_fake_hear_all),
        patch.object(check, "sources", return_value=ATTRIBUTION),
        patch.object(check, "ask_links", return_value={}),
        patch.object(check, "link_faults", return_value=[]),
        patch.object(check, "sound_verdicts", return_value=([], [])),
        patch.object(check, "doubts", return_value=[]),
        patch.object(check, "sound_faults", return_value=[]),
        patch.object(check, "said_faults", return_value=[]),
    ):
        faults_reheard = check.check_lesson(
            4, [page], course_data, tmp_path / "dist", tmp_path, tmp_path,
            write=True, runner="final-reviewer-sol", run_id="run-reheard-1234",
        )
    assert hear_calls and len(hear_calls[0]) == 1, "expected vowels.hear_all to run on hand-typed receipt"
    assert faults_reheard == [], faults_reheard
    first_written = json.loads(receipt.read_text(encoding="utf-8"))
    assert first_written["sound_check_run"]["run_id"] == "run-reheard-1234"

    # F7: rerunning --receipts when sound is unchanged and already has valid sound_check_run preserves run_id & skips hear_all.
    hear_calls.clear()
    with (
        patch.object(sound_mod, "measure", side_effect=AssertionError("should not re-measure unchanged valid receipt")),
        patch.object(vowels_mod, "hear_all", side_effect=AssertionError("should not re-hear unchanged valid receipt")),
        patch.object(check, "sources", return_value=ATTRIBUTION),
        patch.object(check, "ask_links", return_value={}),
        patch.object(check, "link_faults", return_value=[]),
        patch.object(check, "sound_verdicts", return_value=([], [])),
        patch.object(check, "doubts", return_value=[]),
        patch.object(check, "sound_faults", return_value=[]),
        patch.object(check, "said_faults", return_value=[]),
    ):
        faults_rerun = check.check_lesson(
            4, [page], course_data, tmp_path / "dist", tmp_path, tmp_path,
            write=True, runner="another-reviewer", run_id="run-different-9999",
        )
    assert faults_rerun == [], faults_rerun
    second_written = json.loads(receipt.read_text(encoding="utf-8"))
    assert second_written["sound_check_run"] == first_written["sound_check_run"]

    # F3 part 2: running --receipts on an unconfigured/non-main host must refuse to stamp main-server provenance.
    receipt.write_text(
        json.dumps({"ukrainian": {**facts(page), "phrases": []}, "sound": hand_sound}), encoding="utf-8"
    )
    monkeypatch.delenv("LEARN_UKRAINIAN_SERVER_ROLE", raising=False)
    monkeypatch.delenv("LEARN_UKRAINIAN_MAIN_SERVER_HOST", raising=False)
    with (
        patch.object(sound_mod, "measure", return_value={"seconds": 0.6, "wait": 0.05, "loudness": -18.0, "edge": -50.0}),
        patch.object(vowels_mod, "hear_all", side_effect=_fake_hear_all),
        patch.object(check, "sources", return_value=ATTRIBUTION),
        patch.object(check, "ask_links", return_value={}),
        patch.object(check, "link_faults", return_value=[]),
        patch.object(check, "sound_verdicts", return_value=([], [])),
        patch.object(check, "doubts", return_value=[]),
        patch.object(check, "sound_faults", return_value=[]),
        patch.object(check, "said_faults", return_value=[]),
    ):
        faults_non_main = check.check_lesson(
            4, [page], course_data, tmp_path / "dist", tmp_path, tmp_path,
            write=True, runner="laptop-user", run_id="run-laptop-1234",
        )
    assert any("main-server" in f.reason or "sound_check_run" in f.reason for f in faults_non_main), faults_non_main
    non_main_written = json.loads(receipt.read_text(encoding="utf-8"))
    assert "sound_check_run" not in non_main_written or non_main_written["sound_check_run"].get("host") != "main-server"

    # F3 part 3: non-audio file (seconds=0.0, no model output) must NOT be stamped with sound_check_run.
    receipt.write_text(
        json.dumps({"ukrainian": {**facts(page), "phrases": []}, "sound": hand_sound}), encoding="utf-8"
    )
    monkeypatch.setenv("LEARN_UKRAINIAN_SERVER_ROLE", "main-server")
    with (
        patch.object(sound_mod, "measure", return_value={"seconds": 0.0, "wait": 0.0, "loudness": -180.0, "edge": -180.0}),
        patch.object(vowels_mod, "hear_all", side_effect=AssertionError("empty audio has no spoken items")),
        patch.object(check, "sources", return_value=ATTRIBUTION),
        patch.object(check, "ask_links", return_value={}),
        patch.object(check, "link_faults", return_value=[]),
        patch.object(check, "sound_verdicts", return_value=([], [])),
        patch.object(check, "doubts", return_value=[]),
        patch.object(check, "sound_faults", return_value=[]),
        patch.object(check, "said_faults", return_value=[]),
    ):
        faults_nonaudio = check.check_lesson(
            4, [page], course_data, tmp_path / "dist", tmp_path, tmp_path,
            write=True, runner="final-reviewer-sol", run_id="run-nonaudio-1234",
        )
    assert any("sound_check_run" in f.reason for f in faults_nonaudio), faults_nonaudio
    nonaudio_written = json.loads(receipt.read_text(encoding="utf-8"))
    assert "sound_check_run" not in nonaudio_written


def test_round2_r2_1_receipts_preserves_listened_mark_on_doubtful_recording(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Defect class (PR C R2-1): re-running --receipts after setting listened=true on a doubtful recording deletes listened."""
    from scripts.a1_course import sound as sound_mod
    from scripts.a1_course import vowels as vowels_mod

    folder = tmp_path / "lesson-04"
    folder.mkdir()
    page = tmp_path / "dist/a1/lesson-04/index.html"
    page.parent.mkdir(parents=True)
    page.write_text(
        lesson(PARTS, letters=ALL_LETTERS, number="Lesson 4").replace(
            "</main>",
            '<p>Anna Ohoiko</p><button data-say="/audio/a1/lesson-04/ok.mp3">кіт</button></main>',
        ),
        encoding="utf-8",
    )
    audio = tmp_path / "dist/audio/a1/lesson-04/ok.mp3"
    audio.parent.mkdir(parents=True)
    audio.write_bytes(b"doubtful-audio-bytes")
    receipt = folder / "receipt.json"
    receipt.write_text(json.dumps({"ukrainian": {**facts(page), "phrases": []}}), encoding="utf-8")
    row4 = {**ROW, "lesson": 4}
    course_data = SimpleNamespace(table={"lessons.tsv": [row4], "words.tsv": TABLE}.__getitem__, LETTERS=[])

    # Model reports a doubtful recording (away=0.9 triggers a doubt until listened=True).
    def _fake_hear_all(items):
        return [
            {"said": "кіт", "instead": "", "by": -2.0, "away": 0.9, "vowels": [], "stress": []}
            for _ in items
        ]

    monkeypatch.setenv("LEARN_UKRAINIAN_SERVER_ROLE", "main-server")
    with (
        patch.object(sound_mod, "measure", return_value={"seconds": 0.6, "wait": 0.05, "loudness": -18.0, "edge": -50.0}),
        patch.object(vowels_mod, "hear_all", side_effect=_fake_hear_all),
        patch.object(check, "sources", return_value=ATTRIBUTION),
        patch.object(check, "ask_links", return_value={}),
        patch.object(check, "link_faults", return_value=[]),
        patch.object(check, "doubts", return_value=[]),
        patch.object(check, "sound_faults", return_value=[]),
    ):
        # 1. First --receipts flags the recording as doubtful.
        faults1 = check.check_lesson(
            4, [page], course_data, tmp_path / "dist", tmp_path, tmp_path,
            write=True, runner="final-reviewer-sol", run_id="run-doubt-0001",
        )
        assert any('set "listened"' in f.reason for f in faults1), faults1

        # 2. Person listens and adds "listened": true to receipt.json (invalidating sound_sha256).
        rdata = json.loads(receipt.read_text(encoding="utf-8"))
        rdata["sound"]["/audio/a1/lesson-04/ok.mp3"].update(listened=True, listener="listener-A")
        receipt.write_text(json.dumps(rdata, ensure_ascii=False, indent=2), encoding="utf-8")

        # 3. Re-running --receipts re-hears the recording, preserves listened=True, and renews sound_check_run.
        faults2 = check.check_lesson(
            4, [page], course_data, tmp_path / "dist", tmp_path, tmp_path,
            write=True, runner="final-reviewer-sol", run_id="run-doubt-0002",
        )
        assert faults2 == [], faults2
        updated = json.loads(receipt.read_text(encoding="utf-8"))
        assert updated["sound"]["/audio/a1/lesson-04/ok.mp3"].get("listened") is True

        # 4. Plain check passes with zero doubts and valid sound_check_run.
        faults3 = check.check_lesson(4, [page], course_data, tmp_path / "dist", tmp_path, tmp_path)
        assert faults3 == [], faults3

        assert updated["sound"]["/audio/a1/lesson-04/ok.mp3"]["listener"] == "listener-A"
        # 5. Replacing the audio file drops "listened" so the new recording must be listened to again.
        audio.write_bytes(b"replaced-audio-bytes")
        faults4 = check.check_lesson(
            4, [page], course_data, tmp_path / "dist", tmp_path, tmp_path,
            write=True, runner="final-reviewer-sol", run_id="run-doubt-0003",
        )
        assert any('set "listened"' in f.reason for f in faults4), faults4
        replaced = json.loads(receipt.read_text(encoding="utf-8"))
        assert "listened" not in replaced["sound"]["/audio/a1/lesson-04/ok.mp3"]
