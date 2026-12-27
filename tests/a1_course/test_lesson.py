"""What a learner hears in a whole A1 lesson: each test plants one gap in a small page."""

from __future__ import annotations

from pathlib import Path

import pytest

from scripts.a1_course import lesson, sound
from scripts.a1_course.page import Page, read_page
from tests.a1_course.test_check import island, option

SITE = Path(__file__).resolve().parents[2] / "site"
NEW = 99  # a lesson without known gaps
IVAN = "Це Іва́н."


def play(name: str, text: str) -> dict[str, str]:
    return {"url": f"/audio/a1/lesson-99/{name}.mp3", "text": text}


def button(name: str, text: str) -> str:
    return f'<button data-say="/audio/a1/lesson-99/{name}.mp3">{text}</button>'


def built(tmp_path: Path, body: str, number: int = NEW) -> Page:
    path = tmp_path / "index.html"
    path.write_text(f"<main><h1>Photos</h1>{body}</main>", encoding="utf-8")
    return read_page(path, number)


def gaps(tmp_path: Path, body: str, **about: dict[str, str]) -> list[str]:
    return [fault.reason for fault in lesson.lesson_faults(built(tmp_path, body), about)]


def answer(name: str, whole: str, sound: dict[str, str] | None) -> str:
    """An exercise of this type whose right answer is ``whole``, with the sound that plays after it."""
    first, _, last = whole.partition(" ")
    return island(name, {
        "Quiz": {"questions": [{"question": "Who is it?", "options": [option(whole, True), option("Це не ма́ма.")],
                                "optionWhy": ["Yes.", "“Це не ма́ма.” is “It is not mum.”"], "sounds": [sound] if sound else []}]},
        "FillIn": {"items": [{"sentence": f"{first} ___", "answer": last, "options": [last], "sound": sound}]},
        "TrueFalseQuestion": {"statement": whole, "isTrue": True, "sound": sound},
        "UnjumbleQuestion": {"words": f"{last} / {first}", "answer": whole, "sound": sound},
        "DialogueBox": {"exchanges": [{"speaker": "Nina", "text": whole, "audioUrl": (sound or {}).get("url")}]},
    }[name])  # fmt: skip


@pytest.mark.parametrize("name", ["Quiz", "FillIn", "TrueFalseQuestion", "UnjumbleQuestion", "DialogueBox"])
def test_the_whole_right_answer_is_heard(name: str, tmp_path: Path) -> None:
    """Defect class: after a right answer the learner hears only a part of it, another recording, or nothing."""
    whole = play("tse-ivan", IVAN)
    assert gaps(tmp_path, answer(name, IVAN, whole), **{"tse-ivan": {"uk": IVAN}}) == []
    # The label is right, but the recording behind the address says less.
    assert any("says “Іва́н”" in why for why in gaps(tmp_path, answer(name, IVAN, whole), **{"tse-ivan": {"uk": "Іва́н"}}))
    assert any("nobody says" in why for why in gaps(tmp_path, answer(name, IVAN, None)))


@pytest.mark.parametrize(
    ("whole", "said", "fits"),
    [
        (IVAN, "Іва́н", False),
        (IVAN, "Іва́н це.", False),
        ("Це Іва́н?", IVAN, False),
        (IVAN, "Це Іва́н?", False),
        (IVAN, "Хто це? Це Іва́н.", True),
        ("мій кіт", "кіт", False),
        ("мій кіт", "Це мій кіт!", True),
        ("Іва́н", "Іва́н", True),
        ("А, О", "а", True),
        ("It is Іва́н.", "Іва́н", True),
    ],
)
def test_a_phrase_is_compared_whole_and_in_its_order(whole: str, said: str, fits: bool, tmp_path: Path) -> None:
    """Defect class: a part, another order or a statement for a question passes; or a word, letters or English fail."""
    found = gaps(tmp_path, answer("Quiz", whole, play("x", said)) + button("whole", whole))
    assert (found == []) == fits, found


@pytest.mark.parametrize(
    ("question", "word", "whole"),
    [
        ("This isn’t juice. **Це … сік.**", "не", "Це не сік."),
        ("No, this is Nina. **…, це Ні́на.**", "Ні", "Ні, це Ні́на."),
        ("**Це ... сік.**", "не", "Це не сік."),
        ("How does Mariia finish **Я живу́ в …**?", "Ки́єві", "Я живу́ в Ки́єві."),
    ],
)
def test_a_gap_may_stand_anywhere_in_a_question(question: str, word: str, whole: str, tmp_path: Path) -> None:
    """Defect class: the sentence of a gap at its start or in its middle is lost, and the word alone is enough."""
    props = {"questions": [{"question": question, "options": [option(word, True)], "sounds": [play("a", word)]}]}
    found = gaps(tmp_path, island("Quiz", props))
    assert f"question 1: the right answer is “{whole}”, but the sound after it says “{word}”" in found
    props["questions"][0]["sounds"] = [play("a", whole)]
    assert gaps(tmp_path, island("Quiz", props)) == []


@pytest.mark.parametrize("question", ["Він ___.", "How does he finish “Він …?”"])
def test_an_answer_that_completes_a_sentence_is_heard_as_the_sentence(question: str, tmp_path: Path) -> None:
    """Defect class: the learner completes a sentence and hears only the word from the button."""
    props = {"questions": [{"question": question, "options": [option("тут", True)], "sounds": [play("tut", "тут")]}]}
    assert any("“Він тут" in why and "says “тут”" in why for why in gaps(tmp_path, island("Quiz", props)))
    props["questions"][0]["sounds"] = [play("vin-tut", "Він тут.")]
    assert gaps(tmp_path, island("Quiz", props)) == []


@pytest.mark.parametrize(("says", "fits"), [("Я з Кана́ди.", True), ("Я з По́льщі.", False), ("Кана́ди", False)])
def test_the_whole_answer_of_a_pair_has_its_right_side(says: str, fits: bool, tmp_path: Path) -> None:
    """Defect class: a right pair plays the whole answer of another pair, and nothing on the page shows it."""
    pairs = [{"left": "Marko", "right": "з Кана́ди"}, {"left": "кіт", "right": "the cat"}]
    whole = {"з Кана́ди": play("a", "")["url"], "the cat": play("b", "")["url"]}
    found = gaps(tmp_path, island("MatchUpAloud", {"pairs": pairs, "whole": whole}), a={"uk": says}, b={"uk": "Це кіт."})
    assert (found == []) == fits, found


@pytest.mark.parametrize(
    ("body", "silent"),
    [
        ("<p>Look at the photo. А де Іва́н? He is late.</p>", ["А де Іва́н?"]),
        ("<h2>Хто там?</h2>", ["Хто там?"]),
        (island("Order", {"items": [IVAN]}), [IVAN]),
        (f"<p>{IVAN}</p>{button('ivan', 'Іва́н')}", [IVAN]),
        (f"<p>{IVAN}</p>{button('ivan', IVAN)}", []),
        (f"<p>{IVAN}</p>{button('both', 'Хто це? Це Іва́н.')}", []),
        ("<p>The word кіт means cat. А, О. Say Добра́ніч! The letters а and о.</p>", []),
        ("<p>Мене́ зва́ти …</p>", []),
        ("<p>Ні́на Ковале́нко.</p>", []),
        ("<p>НЕ КУРИТИ!</p>", ["НЕ КУРИТИ!"]),
        (island("TrueFalseQuestion", {"statement": IVAN, "isTrue": False, "sound": play("kit", "кіт")}), []),
        (island("Quiz", {"questions": [{"question": "Who?", "options": [option("Ivan", True), option(IVAN)],
                                        "optionWhy": ["Yes.", f"“{IVAN}” is no English."]}]}), []),
    ],
)  # fmt: skip
def test_each_whole_sentence_has_a_sound(body: str, silent: list[str], tmp_path: Path) -> None:
    """Defect class: a Ukrainian sentence that nobody says passes because each of its words has a recording; or words,
    letters, open sentences and wrong answers are taken for sentences."""
    found = [why for why in gaps(tmp_path, body) if "whole sentence" in why]
    assert found == [f"“{text}” is a whole sentence, and no recording says it" for text in silent]


@pytest.mark.parametrize(
    ("body", "named"),
    [
        ("You might say <b lang='uk'>Це ма́ма</b> as you show a photo, or <b lang='uk'>Це ма́ма</b> again.", ["Це ма́ма"]),
        (f"Say <b lang='uk'>Це ма́ма</b> to him.{button('a', 'Це ма́ма, а це та́то.')}", []),
        ("<b lang='uk'>Там, де банк</b> is “there”. He says: Він там, де банк.", ["Він там, де банк.", "Там, де банк"]),
        ("Compare <b lang='uk'>в Ки́єві</b>, “in Kyiv”, and <b lang='uk'>га́рний кіт</b>, “a nice cat”.", []),
        ("He begins <b lang='uk'>Я живу́</b>. The whole: Я живу́ в Ки́єві. Not <b lang='uk'>Я живу́ в Ки́єві</b>.",
         ["Я живу́ в Ки́єві.", "Я живу́"]),
        (f"<b lang='uk'>А де</b> {button('a', 'магази́н?')} he asks.", ["А де магази́н?"]),
        ("On her badge stands <b lang='uk'>Ні́на Ковале́нко</b>. It is <b lang='uk'>мій друг</b>.", []),
        ("On the photo stands <b lang='uk'>Це Іва́н</b>. It is a badge.", ["Це Іва́н"]),
        (f"{button('a', 'Кана́да')} {button('b', 'Я з Кана́ди.')}", []),
        ("Nobody talks.</p><footer><h2>Voices</h2><p>Anna reads: Я тут, Зві́дки ти?</p></footer><p>", []),
        ('No text.</p><nav><span><span lang="uk">Пишемо наступний урок.</span></span><p>Я тут.</p></nav><p>', []),
        ("The words <b lang='uk'>будь ла́ска</b>, <b lang='uk'>Іва́н</b> and <b lang='uk'>Мене́ зва́ти …</b>", []),
    ],
)
def test_a_sentence_in_prose_needs_a_sound_without_its_last_mark(body: str, named: list[str], tmp_path: Path) -> None:
    """Defect class: a sentence inside an English one has no full stop, and nobody misses its sound; or one gap is
    named twice, or a phrase from the word list counts as a sentence."""
    found = gaps(tmp_path, f"<p>{body}</p>")
    assert [why.split("”")[0][1:] for why in found] == named


def test_a_line_that_waits_for_its_recording_may_stay_in_print(tmp_path: Path) -> None:
    """Defect class: a lesson cannot come out although voices.tsv says why a line has no sound yet; or a row without a
    reason, or one for another line, excuses it; or the row excuses a sound that says only a part."""
    body = f"<p>{IVAN}</p>{answer('Quiz', IVAN, None)}"

    def found(silent: list[tuple[str, str]], body: str = body) -> int:
        return len(lesson.lesson_faults(built(tmp_path, body), {}, silent))

    assert found([]) == 2
    assert found([(IVAN, "no good take")]) == 0
    assert found([(IVAN, "")]) == found([("Іва́н", "no good take")]) == 2
    assert found([(IVAN, "no good take")], answer("Quiz", IVAN, play("ivan", "Іва́н"))) == 1
    cell = f"<table><tr><td>Nina</td><td>{button('a', 'Хто там?')} {IVAN}</td><td>English</td></tr></table>"
    assert found([], cell) == found([(f"Хто там? {IVAN}", "")], cell) == 1
    assert found([(f"Хто там? {IVAN}", "a new take is ordered")], cell) == 0


def test_a_written_reason_counts_for_one_last_mark(tmp_path: Path) -> None:
    """Defect class: the reason for “It is open.” also excuses the silent “It is open!”, which is another reading."""
    body, reasons = "<p>Кафе́ відчи́нено? Кафе́ відчи́нено! Кафе́ відчи́нено.</p>", "no take in one voice"
    texts = ("Кафе́ відчи́нено?", "Кафе́ відчи́нено!", "Кафе́ відчи́нено.")
    for left in texts:
        silent = [(text, reasons) for text in texts if text != left]
        found = [fault.reason for fault in lesson.lesson_faults(built(tmp_path, body), {}, silent)]
        assert found == [f"“{left}” is a whole sentence, and no recording says it"]
    assert lesson.lesson_faults(built(tmp_path, body), {}, [(" ".join(texts), reasons)]) == []


@pytest.mark.parametrize(("printed", "silent"), [("Він там!", 0), ("Він там! Він там.", 1), ("Він там! Він там?", 1)])
def test_two_readings_on_a_page_need_two_recordings(printed: str, silent: int, tmp_path: Path) -> None:
    """Defect class: the page compares “He is there!” with “He is there.”, and one recording passes for both; or a
    line that stands alone fails for another last mark in the data."""
    body = f"<p>{printed}</p>{button('a', 'Він там.' if silent == 0 else 'Він там!')}"
    assert len(gaps(tmp_path, body)) == silent


@pytest.mark.parametrize("words", ["Кафе́ відчи́нено", "Відчи́нено"])
@pytest.mark.parametrize(("other", "uk", "fits"), [(".", "!", True), (".", ".", False), ("?", "?", False), ("", "!", True)])
def test_a_quiz_about_the_last_mark_hears_the_right_one(
    words: str, other: str, uk: str, fits: bool, tmp_path: Path
) -> None:
    """Defect class: the label shows the excited reading, but the recording behind it is the calm one, a wrong option."""
    options = [option(f"{words}!", True), option(f"{words}{other}"), option("За́раз зачи́нено.")]
    props = {"questions": [{"question": "Who calls?", "options": options, "sounds": [play("a", f"{words}!")]}]}
    found = gaps(tmp_path, island("Quiz", props), a={"uk": f"{words}{uk}"})
    # A recording that only asks also leaves the exclamation itself without a sound.
    assert found[-1:] == ([] if fits else [f"question 1: the right answer is “{words}!”, but the sound after it says “{words}{uk}”"])


def row(speaker: str, name: str, text: str, english: str = "<td>English</td>") -> str:
    return f"<tr><td>{speaker}</td><td>{button(name, text)}</td>{english}</tr>"


@pytest.mark.parametrize(
    ("voices", "reason"),
    [
        (("computer-Puck", "computer-Leda", "computer-Puck"), ""),
        (("tohaomg", "anna", "tohaomg"), ""),
        (("computer-Puck", "computer-Leda", "tohaomg"), "Andrii speaks with 2 voices: computer-Puck, tohaomg"),
        (("computer-Puck", "computer-Puck", "computer-Puck"), "Andrii and Nina speak with the same voice: computer-Puck"),
        (("anna", "halia", "anna"), "the voice anna does not fit Andrii"),
        (("tohaomg", "computer-Puck", "tohaomg"), "the voice computer-Puck does not fit Nina"),
    ],
)
@pytest.mark.parametrize("as_table", [True, False])
def test_each_person_of_a_conversation_has_one_fitting_voice(
    voices: tuple[str, ...], reason: str, as_table: bool, tmp_path: Path
) -> None:
    """Defect class: a man speaks with a woman's voice, one person with two voices, or two people with one."""
    lines = [("Andrii", "a", "Хто там?"), ("Nina", "b", "Це я!"), ("Andrii", "c", "Ти де?")]
    if as_table:  # the last row has its English elsewhere
        rows = [row(*line, *([""] if n == 2 else [])) for n, line in enumerate(lines)]
        body = f"<table>{''.join(rows)}</table>"
    else:
        body = island("DialogueBox", {"exchanges": [{"speaker": who, "text": text, "audioUrl": play(name, "")["url"]}
                                                    for who, name, text in lines]})  # fmt: skip
    about = {name: {"uk": text, "voice": voice} for (_, name, text), voice in zip(lines, voices, strict=True)}
    found = gaps(tmp_path, body, **about)
    assert found == [] if not reason else reason in found, found


def test_one_scene_in_several_tables_is_one_conversation(tmp_path: Path) -> None:
    """Defect class: a smaller heading inside a scene lets a person change the voice; or two exercises count as one."""
    first, second = (f"<table>{row('Mariia', name, text)}</table>" for name, text in (("a", "Хто там?"), ("b", "Ти де?")))
    about = {"a": {"uk": "Хто там?", "voice": "computer-Leda"}, "b": {"uk": "Ти де?", "voice": "computer-Zephyr"}}
    scene = f"<h2>To the table</h2><h3>At the exit</h3>{first}<h3>Inside</h3>{second}"
    assert gaps(tmp_path, scene, **about) == ["Mariia speaks with 2 voices: computer-Leda, computer-Zephyr"]
    for heads in (("<h2>Outside</h2>", "<h2>Inside</h2>"), ("<h3>Exercise 1. A</h3>", "<h3>Exercise 2. B</h3>")):
        assert gaps(tmp_path, f"<h2>All</h2>{heads[0]}{first}{heads[1]}{second}", **about) == []


def test_a_person_who_reads_is_the_same_person(tmp_path: Path) -> None:
    """Defect class: “Nina reads” counts as a second person with the voice of Nina, or may have another voice."""
    body = f"<table>{row('Nina', 'a', 'Хто там?')}{row('Nina reads', 'b', 'Ти де?')}</table>"
    zephyr, leda = {"voice": "computer-Zephyr"}, {"voice": "computer-Leda"}
    assert gaps(tmp_path, body, a=zephyr, b=zephyr) == []
    assert gaps(tmp_path, body, a=zephyr, b=leda) == ["Nina speaks with 2 voices: computer-Zephyr, computer-Leda"]


def test_the_learners_own_line_may_have_any_voice(tmp_path: Path) -> None:
    """Defect class: the learner repeats the line of a person, and the check asks for a voice of their own."""
    body = f"<table>{row('Nina', 'a', 'Хто там?')}{row('You', 'a', 'Хто там?')}{row('Olena', 'b', 'Це я!')}</table>"
    zephyr = {"voice": "computer-Zephyr"}
    assert gaps(tmp_path, body, a=zephyr, b={"voice": "computer-Leda"}) == []
    assert gaps(tmp_path, body, a=zephyr, b=zephyr) == ["Nina and Olena speak with the same voice: computer-Zephyr"]


def test_a_table_of_words_is_no_conversation(tmp_path: Path) -> None:
    """Defect class: a table that compares words is judged as people who speak with one voice."""
    head = "<tr><th>Who</th><th>Ukrainian</th><th>English</th></tr>"
    body = f"<table>{head}{row('He', 'a', 'він')}{row('She', 'b', 'вона́')}</table><table>{row('One', 'a', 'він', '')}</table>"
    assert gaps(tmp_path, body, a={"voice": "anna"}, b={"voice": "anna"}) == []


def test_only_the_three_google_voices_of_the_course_speak(tmp_path: Path) -> None:
    """Defect class: a lesson brings a fourth Google voice that no other lesson has."""
    found = gaps(tmp_path, "", a={"source": sound.GEMINI, "voice": "computer-Kore"})
    assert found == ["“computer-Kore” is no voice of the course (computer-Leda, computer-Puck, computer-Zephyr)"]
    assert gaps(tmp_path, "", a={"source": sound.GEMINI, "voice": "computer-Leda"}) == []


@pytest.mark.site_toolchain
@pytest.mark.parametrize("parts", ["['a', 'b']", "[]", "null", "undefined"])
@pytest.mark.parametrize("reused", [False, True])
def test_a_recording_joined_from_parts_is_refused(parts: str, reused: bool, tmp_path: Path) -> None:
    """Defect class: a sentence glued together from words of several people passes as a recording of the sentence."""
    entry = f"{{ uk: 'Хто там?', parts: {parts} }}"
    code = f"const old = {{ a: {entry} }};\nexport const lesson = {{ parts: ['one', 'two'] }};\n"
    code += f"export const recordings = {{ joined: {'{ ...old.a }' if reused else entry}, good: {{ source: 'x' }} }};"
    (tmp_path / "lesson.ts").write_text(code, encoding="utf-8")
    page = built(tmp_path, button("joined", "Хто там?"))
    found = lesson.lesson_faults(page, sound.sources(page, tmp_path / "lesson.ts", SITE))
    assert [(fault.place, fault.reason.split(";")[0]) for fault in found] == [("joined", "is joined from parts")]


def test_known_gaps_are_printed_until_there_are_more_or_none(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Defect class: an old lesson gets a new gap unseen, a repaired one stays on the list, or a new one is excused."""
    monkeypatch.setattr(lesson, "KNOWN_GAPS", {3: {"silent": 1}})
    one, two = "<p>Хто там?</p>", "<p>Хто там?</p><p>Це Іва́н.</p>"
    assert lesson.lesson_faults(built(tmp_path, one, 3), {}) == []
    assert "known gap, waits for #14882: lesson 3: Photos: “Хто там?”" in capsys.readouterr().out
    assert len(lesson.lesson_faults(built(tmp_path, two, 3), {})) == 2
    assert "take it off this list" in str(lesson.lesson_faults(built(tmp_path, "", 3), {})[0])
    assert len(lesson.lesson_faults(built(tmp_path, one, 4), {})) == 1


def test_the_list_of_known_gaps_gets_no_new_lesson() -> None:
    """Defect class: a new lesson without its sounds is waved through by a new entry instead of being repaired."""
    assert set(lesson.KNOWN_GAPS) <= set(range(2, 8)), "only lessons from before these rules may stand here"
