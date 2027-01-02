"""The check of the sounds must stop a recording that says something else, and must not stop a good one. The model is
replaced by answers written here, and the vowels are made from their resonances."""

from __future__ import annotations

import base64
import hashlib
import json
from pathlib import Path
from typing import Any

import numpy
import pytest

from scripts.a1_course import vowels
from scripts.a1_course.sound import GEMINI
from scripts.a1_course.vowels import (
    centres,
    hear,
    hear_stress,
    judge,
    judge_pair,
    letters,
    main,
    one_sound_away,
    stressed,
    told_apart,
)
from tests.a1_course.test_sound import says, tone

BLANK = 0
VOCABULARY = {"[PAD]": BLANK, "|": 1} | {letter: n for n, letter in enumerate("абвгґдеєжзиіїйклмнопрстуфхцчшщьюя'-", 2)}
VOCABULARY |= {"[UNK]": len(VOCABULARY), "+": len(VOCABULARY) + 1}  # “+” stands before the stressed vowel
STRESS_SIGNS = {{"'": "’"}.get(sign, sign): number for sign, number in VOCABULARY.items() if sign != "-"}
HALIA, ANNA = vowels.VOICES["halia"], vowels.VOICES["anna"]


def answers(said: str, unsure: dict[int, tuple[str, float]] | None = None) -> Any:
    """What the model answers for a recording that says ``said``: each letter for one moment, silence around it.
    ``unsure`` gives a letter a rival with its share of the probability; “?” is a sound the model does not know."""
    signs = {" ": "|", "?": "[UNK]"}
    rows, silence = [], numpy.eye(len(VOCABULARY))[BLANK] + 1e-4
    for i, letter in enumerate(said):
        shares = numpy.full(len(VOCABULARY), 1e-4)
        rival, share = (unsure or {}).get(i, (letter, 0.0))
        shares[VOCABULARY[signs.get(letter, letter)]] = 1 - share
        shares[VOCABULARY[signs.get(rival, rival)]] += share
        quiet = numpy.full(len(VOCABULARY), 1e-4)
        quiet[BLANK] = 1
        rows += [quiet] * 4 + [shares]
    rows += [quiet] * 4 if said else [silence] * 40
    table = numpy.array(rows)
    return numpy.log(table / table.sum(1, keepdims=True))


def fact(said: str, text: str, /, **change: Any) -> dict[str, Any]:
    """The facts about a recording that says ``said`` and is given for ``text``; its sound is silence."""
    return hear(answers(said), numpy.zeros(16000), text, VOCABULARY, BLANK) | {"stress": []} | change


def vowel(first: float, second: float, seconds: float = 0.4) -> Any:
    """A voice of 150 Hz with two resonances, as in a vowel."""
    from scipy.signal import lfilter

    rate = vowels.RATE
    sound = numpy.zeros(int(seconds * rate))
    sound[:: rate // 150] = 1
    sound = lfilter([1], [1, -1.9, 0.9025], sound)  # a real voice is weaker in its high tones
    for hertz, width in ((first, 60), (second, 90), (3400, 150), (4300, 200)):
        size = numpy.exp(-numpy.pi * width / rate)
        sound = lfilter([1], [1, -2 * size * numpy.cos(2 * numpy.pi * hertz / rate), size**2], sound)
    return sound / abs(sound).max()


@pytest.mark.parametrize(
    ("said", "text"),
    [
        ("кіт", "кит"),
        ("кит", "кіт"),
        ("нибо", "не́бо"),
        ("дєнь", "день"),
        ("вада", "вода́"),
        ("ґора", "гора́"),
        ("рис", "рись"),
        ("грип", "гриб"),
        ("молок", "молоко́"),
        ("ода", "вода́"),
        ("дорога", "друг"),
        ("задоволений я задоволений", "я задово́лений"),
    ],
)
def test_a_recording_that_says_something_else_is_wrong(said: str, text: str) -> None:
    """Defect class: a recording with one wrong sound, a missing end or quite another word passes as its word."""
    wrong, _ = judge(text, fact(said, text), None)
    assert len(wrong) == 1
    assert f"not “{letters(text)}”" in wrong[0]
    assert judge(said, fact(said, said), ANNA) == ([], [])
    wrong, doubtful = judge(said, fact(said, said), None)
    assert not wrong and bool(doubtful) == ("и" in letters(said))


def test_another_word_is_wrong_even_when_it_is_also_near() -> None:
    """Defect class: a small doubt about one sound hides that the recording says quite another word."""
    wrong, doubtful = judge("бу́ти", fact("бути", "бу́ти", said="вчитель", by=1.0, away=6.0), None)
    assert (wrong, doubtful) == (["says “вчитель”, not “бути”"], [])


def test_a_recording_shorter_than_its_text_is_wrong() -> None:
    """Defect class: a cut file stops the whole run with an error, so nothing is known about any recording."""
    text = "Добрий день, дуже приємно познайомитись!"
    short = hear(answers("добр"), vowel(400, 2000, 0.2), text, VOCABULARY, BLANK) | {"stress": []}
    assert judge(text, short, None) == (["says “добр”, not “" + letters(text) + "”"], [])


def test_a_pause_between_words_hides_nothing() -> None:
    """Defect class: a pause gives two spaces, or the model an unknown sign, and another text is only doubtful."""
    for said in ("вчитель  добрий", "вчитель ? добрий"):
        assert judge("мама", fact(said, "мама"), None) == (["says “вчитель добрий”, not “мама”"], [])


def test_silence_is_wrong() -> None:
    """Defect class: an empty or broken file passes, because no wrong sound is heard in it."""
    assert judge("кит", fact("", "кит"), None) == (["says nothing, not “кит”"], [])


def test_a_single_word_without_y_or_i_still_gets_vowel_measurements() -> None:
    """The computer-word receipt needs measured vowels even when the word has neither и nor і."""
    measured = hear(answers("кава"), vowel(600, 1500), "ка́ва", VOCABULARY, BLANK)
    assert [position for position, *_ in measured["vowels"]] == [1, 3]


def test_an_unclear_sound_goes_to_a_person() -> None:
    """Defect class: a recording between two words stops the lesson, or nobody hears of it."""
    unclear = hear(answers("лист", {1: ("і", 0.7)}), numpy.zeros(16000), "лист", VOCABULARY, BLANK) | {"stress": []}
    assert judge("лист", unclear, None) == ([], ["says “ліст”, not “лист”"])


def test_weak_vowels_may_come_near_each_other() -> None:
    """Defect class: a good recording is stopped because “е” and “и” sound alike without stress, as they should."""
    weak, strong = one_sound_away("метро", {4}), one_sound_away("небо", {1})
    assert "митро" not in weak
    assert "нибо" in strong
    assert "дожка" not in one_sound_away("дошка", {1})  # beside another consonant a voice may change by rule


@pytest.mark.parametrize(
    ("text", "other", "wrong"),
    [
        ("я з канади", "я с канади", False),
        ("з польщі", "с польщі", False),
        ("я з америки", "я с америки", True),  # before a vowel or a voiced sound it stays voiced
        ("я з німеччини", "я с німеччини", True),
        ("мороз", "морос", True),
        ("мороз кусає", "морос кусає", True),  # the end of a whole word does not lean on the next one
    ],
)
def test_the_preposition_may_lose_its_voice_before_a_voiceless_sound(text: str, other: str, wrong: bool) -> None:
    """Defect class: a person must listen to each good “з Кана́ди”; or “с” passes for “з” where the voice must stay."""
    assert (other in one_sound_away(text, set())) is wrong


@pytest.mark.parametrize(
    ("text", "places"),
    [("вода́", {3}), ("кит", {1}), ("До́брий день!", {1, 8}), ("Мене́ зва́ти …", {3, 7}), ("ім’я́", {3}), ("вода", set())],
)
def test_the_stress_is_found_in_the_letters(text: str, places: set[int]) -> None:
    """Defect class: the measured vowel of a phrase is judged by the stress of another letter."""
    assert stressed(text) == places
    assert all(letters(text)[place] in vowels.VOWELS for place in places)


def test_the_vowel_is_measured_and_not_guessed() -> None:
    """Defect class: the resonances of “и” and “і” are mixed up or lie far from the real ones."""
    for first, second in ((300, 2700), (420, 1900)):
        measured = vowels._formants(vowel(first, second), 0.05, 0.3)
        assert measured == pytest.approx((vowels.bark(first), vowels.bark(second)), abs=0.3)
    assert vowels._formants(numpy.zeros(8000), 0.1, 0.12) is None
    assert vowels._formants(numpy.zeros(0), 0.1, 0.4) is None  # a broken file


@pytest.mark.parametrize(
    ("text", "place", "distance", "result"),
    [
        ("дим", 1, 0.5, "wrong"),
        ("дим", 1, 0.8, "doubtful"),
        ("дим", 1, 1.6, "good"),
        ("кни́га", 2, 0.3, "wrong"),
        ("мо́рити", 3, 0.3, "doubtful"),  # without stress
        ("легки́й", 4, 0.3, "doubtful"),  # beside й the vowel comes near і by itself
        ("ми є", 1, 0.3, "doubtful"),
        ("Ми ро́бимо", 1, 0.4, "doubtful"),  # in a phrase
        ("дім", 1, 0.0, "good"),
    ],
)
def test_the_letter_y_must_not_sound_like_i(text: str, place: int, distance: float, result: str) -> None:
    """Defect class: “дим” by a speaker whose и is nearly і passes, because every recogniser writes “дим”; or a vowel
    that its neighbours changed stops a good recording."""
    heard = fact(letters(text), text, vowels=[[place, HALIA[0], HALIA[1] - distance]])
    wrong, doubtful = judge(text, heard, HALIA)
    assert ("wrong" if wrong else "doubtful" if doubtful else "good") == result
    wrong, doubtful = judge(text, heard, None)
    assert not wrong and bool(doubtful) == (letters(text)[place] == "и")


def test_each_speaker_is_judged_by_their_own_voice() -> None:
    """Defect class: a man's or a stranger's и is compared with the і of another person."""
    low = [2.5, 12.6]
    heard = [("Taras", word, fact(word, word, vowels=[[1, *low]])) for word in ("дім", "кіт", "ліс")]
    middle = centres([*heard, ("Olia", "сік", heard[0][2]), (None, "сік", heard[0][2])])
    assert middle["Taras"] == pytest.approx(tuple(low))
    assert middle["anna"] == ANNA
    assert not {"Olia", None} & middle.keys()  # one word is too little to know a voice


def test_a_listener_can_settle_only_the_vowel_they_confirmed() -> None:
    text = "Три, два, оди́н! А де кіт? Він там!"
    reference = centres([("computer-Leda and computer-Gacrux", text, {"vowels": []})])
    middle = reference["computer-Leda and computer-Gacrux"]
    heard = says(
        letters(text),
        sha256="d0e4cdb45417818fbbb4ecc823f7c07f0f30ea5296c159cdf883aa5718132024",
        vowels=[[2, 3.88, 15.24], [10, 4.28, 13.32]],
    )
    notes: list[str] = []
    assert judge(text, heard, middle, computer=True, notes=notes) == ([], [])
    assert len(notes) == 1
    assert judge(text, heard | {"sha256": "0" * 64}, middle, computer=True)[1]
    assert judge(text, heard | {"vowels": [[2, 3.88, 15.24], [10, 3.88, 15.24]]}, middle, computer=True)[1]


def test_two_misheard_stresses_of_one_conversation_are_settled_and_a_third_is_not(monkeypatch: pytest.MonkeyPatch) -> None:
    """Defect class: a right conversation waits for a person because one file can have only one row, or its rows excuse
    another stress or another file."""
    text = (
        "До́брий день! Як вас зва́ти? До́брий день! Повторі́ть, будь ла́ска. Як вас зва́ти? Мене́ зва́ти Марі́я. "
        "Де ви живете́? Я живу́ в Ки́єві. Дя́кую! Ось журна́л. Ду́же дя́кую! До поба́чення! До поба́чення!"
    )
    word, recording = letters(text), "1" * 64  # rows of its own, so no new take of a lesson changes this test
    monkeypatch.setitem(vowels.MISHEARD, recording, ("дя́кую", "дяку́ю"))
    monkeypatch.setattr(vowels, "MISHEARD_ALSO", {(recording, "живете́", "живе́те")})
    monkeypatch.setitem(vowels.NEAR_Y, recording, word)
    live, first, second = word.index("живете"), word.index("дякую"), word.rindex("дякую")
    middle = centres([("computer-Leda and computer-Gacrux", text, {"vowels": []})])["computer-Leda and computer-Gacrux"]
    heard = says(
        word,
        sha256=recording,
        stress=[[live + 5, live + 3, 9.0], [first + 1, first + 3, 20.0], [second + 1, second + 3, 20.0]],
        vowels=[[word.index("києві") + 1, *middle[0]]],
    )
    assert judge(text, heard, middle, computer=True) == ([], [])
    assert len(judge(text, heard | {"sha256": "0" * 64}, middle, computer=True)[1]) == 4
    other = heard["stress"] + [[word.index("журнал") + 4, word.index("журнал") + 1, 9.0]]
    assert len(judge(text, heard | {"stress": other}, middle, computer=True)[1]) == 1


def test_a_sure_verdict_is_settled_only_for_its_own_file_and_mistake() -> None:
    """Defect class: a recording that a listener heard as right stays refused, or a sure verdict on another file passes."""
    text = "Ду́же приє́мно!"
    for recording in vowels.MISHEARD_SURE:
        heard = says(letters(text), sha256=recording, instead="дуже приємна", by=5.0)
        assert judge(text, heard, HALIA) == ([], [])
        assert judge(text, heard | {"sha256": "0" * 64}, HALIA)[0]
        assert judge(text, heard | {"instead": "дуже приємне"}, HALIA)[0]
    ordinary = "8f96fa4859f0ce6de134163cadee0d42586895951b35e84ff76896f70d0cc4e5"  # settled only while the model is unsure
    assert judge(text, heard | {"sha256": ordinary, "by": 1.0}, HALIA) == ([], [])
    assert judge(text, heard | {"sha256": ordinary}, HALIA)[0]


def test_an_unwritten_vowel_still_needs_its_own_listening_proof(monkeypatch: pytest.MonkeyPatch) -> None:
    recording = "1" * 64
    monkeypatch.setitem(vowels.MISHEARD_SOUND, recording, ("и", ""))
    heard = says("", sha256=recording, vowels=[[0, 4.03, 12.57]])
    assert judge("и", heard, HALIA) == ([], [])
    assert judge("и", heard | {"sha256": "2" * 64}, HALIA)[0]
    assert judge("и", heard | {"said": "і", "instead": "і", "by": 8.0}, HALIA)[0]


def test_a_whole_end_proof_belongs_to_the_file_and_its_fade(monkeypatch: pytest.MonkeyPatch) -> None:
    recording = "1" * 64
    monkeypatch.setattr(vowels, "WHOLE_ENDS", {recording: ("о", 40)}, raising=False)
    heard = says("о", sha256=recording, fall_ms=40, rest_ms=140)
    notes: list[str] = []
    assert judge("о", heard, HALIA, computer=True, notes=notes) == ([], [])
    assert len(notes) == 1
    assert judge("о", heard | {"sha256": "2" * 64}, HALIA, computer=True)[1]
    assert judge("о", heard | {"fall_ms": 20}, HALIA, computer=True)[1]
    assert judge("о", heard | {"said": "е", "instead": "е", "by": 8.0}, HALIA, computer=True)[0]


def test_each_google_voice_of_the_course_is_known_without_words_of_its_own() -> None:
    """Defect class: a lesson with few lines of a Google voice sends each of its sentences with “и” to a person."""
    voices = ("Achernar", "Autonoe", "Gacrux", "Leda", "Puck", "Sulafat", "Zephyr")
    assert {f"computer-{name}" for name in voices} <= centres([]).keys()


def test_an_unmeasured_voice_is_named_in_the_doubt_about_a_vowel() -> None:
    """Defect class: a listener cannot tell whose vowel needs measuring, or a new voice borrows another's values."""
    for speaker in ("computer-Kore", "computer-Leda and computer-Puck and computer-Kore"):
        # Even three stressed і in mixed audio cannot establish whose і they are.
        text = "Ні. Ні. Ні. Ми."
        heard = fact(letters(text), text, vowels=[[1, 3.2, 15.6], [4, 3.1, 15.7], [7, 3.0, 15.2], [10, 4.4, 13.74]])
        middle = centres([(speaker, text, heard)] if " and " in speaker else [])
        wrong, doubtful = judge(text, heard, middle.get(speaker), computer=True, speaker=speaker)
        assert not wrong and len(doubtful) == 1 and speaker in doubtful[0]


def test_the_command_of_the_doubt_measures_a_new_voice_from_its_single_lines(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Defect class: the doubt names no way out, or a whole conversation or two words give a voice its values."""
    pair, new = "computer-Gacrux and computer-Aoede", "computer-Aoede"
    [doubt] = judge("ми", says("ми"), None, computer=True, speaker=pair)[1]
    assert f"to measure {new}, " in doubt and doubt.endswith(f"run: {vowels.MEASURE}")
    assert "to measure" not in judge("ми", says("ми"), None, speaker="Olha of Commons")[1][0]

    lines = [("ні", new, 3.2), ("сік", new, 3.0), ("кіт", new, 3.6), ("дім", pair, 9.0), ("ліс", "computer-Laomedeia", 3.1)]
    for text, *_ in lines:
        (tmp_path / f"{text}.mp3").write_bytes(text.encode())
    table = tmp_path / "list.tsv"
    table.write_text("".join(f"{text}.mp3\t{text}\t{speaker}\t\n" for text, speaker, _ in lines), encoding="utf-8")
    monkeypatch.setattr(vowels, "hear_all", lambda rows: (
        says(text, vowels=[[1, first, 15.5]]) for (_, text), (*_, first) in zip(rows, lines, strict=True)))
    monkeypatch.setattr("scripts.a1_course.sound.measure", lambda path: {"wait": 0.1, "edge": -40.0, "loudness": -20.0, "seconds": 1.0})
    main([str(table), "--centres"])
    assert capsys.readouterr().out.splitlines()[-2:] == [
        f'    "{new}": (3.20, 15.50),  # 3 stressed і',
        "computer-Laomedeia: 1 stressed і measured, at least 3 are needed",
    ]


def test_only_words_that_differ_in_a_near_sound_are_a_pair() -> None:
    """Defect class: any two short words count as a pair, or a real one such as “рис” and “рись” is missed."""
    pairs = [("дім", "дим"), ("Рис", "рись"), ("гриб", "грип"), ("коза́", "коса́"), ("не", "ні"), ("го́ри", "хо́ри")]
    assert [told_apart(*pair) for pair in pairs] == [1, 3, 3, 2, 1, 0]
    assert [told_apart(*pair[::-1]) for pair in pairs] == [1, 3, 3, 2, 1, 0]  # the order means nothing
    others = [("сік", "сім"), ("дім", "дім"), ("тут", "так"), ("рис", "рися"), ("ми", "ти")]
    assert [told_apart(*pair) for pair in others] == [None] * 5


@pytest.mark.parametrize(
    ("speakers", "distance", "result"),
    [
        (("halia", "halia"), 0.4, "wrong"),
        (("halia", "halia"), 0.8, "doubtful"),
        (("anna", "anna"), 1.7, "good"),
        (("anna", "halia"), 1.7, "wrong"),
        (("", ""), 1.7, "wrong"),
    ],
)
def test_a_pair_must_differ_clearly_and_in_one_voice(speakers: tuple[str, str], distance: float, result: str) -> None:
    """Defect class: an exercise asks to tell “дім” from “дим” when they sound the same, or by who is speaking."""
    one = (speakers[0], "дім", fact("дім", "дім", vowels=[[1, 3.0, 15.0]]))
    other = (speakers[1], "дим", fact("дим", "дим", vowels=[[1, 3.0, 15.0 - distance]]))
    wrong, doubtful = judge_pair(one, other)
    assert ("wrong" if wrong else "doubtful" if doubtful else "good") == result
    assert judge_pair(one, (speakers[0], "сім", other[2])) == ([], [])


def test_a_vowel_that_cannot_be_measured_is_not_called_clear() -> None:
    """Defect class: a pair passes because nothing was measured."""
    one, other = ("anna", "дім", fact("дім", "дім")), ("anna", "дим", fact("дим", "дим"))
    assert judge_pair(one, other)[1] == ["“дім” and “дим” must be told apart by ear, but a vowel could not be measured"]


@pytest.mark.parametrize(
    ("said", "text", "heard"),
    [
        ("з+амок", "замо́к", ["the stress sounds like “за́мок”, not “замо́к”"]),
        ("зам+ок", "замо́к", []),
        ("тв+ій зам+ок", "твій за́мок", ["the stress sounds like “твій замо́к”, not “твій за́мок”"]),
        ("б+удьяк+ий", "будь-яки́й", []),  # the model writes no hyphen
        ("к+іт", "кіт", []),
        ("з+амок", "замок", []),  # the lesson does not say where the stress is
    ],
)
def test_a_wrong_stress_goes_to_a_person(said: str, text: str, heard: list[str]) -> None:
    """Defect class: a recording stresses another syllable and nobody hears of it, or a good one is doubted."""
    stress = hear_stress(answers(said), text, STRESS_SIGNS, BLANK)
    recording = fact(letters(text), text, stress=stress)
    assert judge(text, recording, ANNA) == ([], heard)
    wrong, uncertain = judge(text, recording, None)
    assert not wrong and (bool(uncertain) if "и" in letters(text) else uncertain == heard)


def test_the_stress_model_has_its_own_apostrophe() -> None:
    """Defect class: the apostrophe is left out, so its sound counts as a stress mark and a good «де́в'ять» is doubted."""
    unclear = answers("д+ев'ять", {1: ("[PAD]", 0.7), 4: ("+", 0.4)})
    assert hear_stress(unclear, "де́в'ять", STRESS_SIGNS, BLANK)[0][2] < 0


def test_a_plain_list_names_the_recording_to_use(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Defect class: for a word with several recordings a wrong one is taken, or Commons comes before Anna Ohoiko; or a
    long run that was stopped begins again."""
    says = {"a.mp3": "кіт", "b.mp3": "кит", "c.mp3": "кит", "d.mp3": "лист", "e.mp3": "лис"}
    for name in says:
        tone(tmp_path / name)
    commons, anna = "https://commons.wikimedia.org/wiki/File:x.ogg", "https://www.ukrainianlessons.com/x/"
    rows = [("a.mp3", "кит", "anna", anna), ("b.mp3", "кит", "halia", commons), ("c.mp3", "кит", "anna", anna), ("d.mp3", "лист")]
    rows.append(("e.mp3", "ліс"))  # its only recording is wrong, so there is none to use
    (tmp_path / "list.tsv").write_text("".join("\t".join(row) + "\n" for row in rows), encoding="utf-8")
    asked: list[str] = []

    def hear_all(recordings: Any) -> Any:
        for path, text in recordings:
            asked.append(path.name)
            yield fact(says[path.name], text) | ({"by": 1.0, "instead": "ліст"} if path.name == "d.mp3" else {})

    monkeypatch.setattr(vowels, "hear_all", hear_all)
    options = [str(tmp_path / "list.tsv"), "--facts", str(tmp_path / "f.jsonl"), "--page", str(tmp_path / "p.html")]
    assert main(options) == 1
    printed = [line.split("\t") for line in capsys.readouterr().out.splitlines()]
    assert [(line[0], line[3]) for line in printed] == [
        ("wrong", ""),
        ("good", ""),
        ("good", "use"),
        ("doubtful", "use"),
        ("wrong", ""),
    ]
    assert printed[0][4] == "says “кіт”, not “кит”"
    page = (tmp_path / "p.html").read_text(encoding="utf-8")
    assert page.count("<audio") == 1
    assert base64.b64encode((tmp_path / "d.mp3").read_bytes()).decode() in page
    facts = (tmp_path / "f.jsonl").read_text(encoding="utf-8").splitlines()
    assert len([json.loads(line) for line in facts]) == 5
    tone(tmp_path / "b.mp3", wait=0.1)
    with (tmp_path / "f.jsonl").open("w", encoding="utf-8") as file:  # the first was heard before the stress was
        for line in facts:
            entry = json.loads(line)
            if entry["said"] == "кіт":
                del entry["stress"]
            file.write(json.dumps(entry) + "\n")
    asked.clear()
    main(options)
    assert asked == ["a.mp3", "b.mp3"]


@pytest.mark.parametrize("damaged", [b"", b"not audio"])
def test_an_unreadable_take_does_not_prevent_selection_of_a_good_one(
    damaged: bytes, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "bad.wav").write_bytes(damaged)
    tone(tmp_path / "good.wav")
    table = tmp_path / "list.tsv"
    table.write_text("bad.wav\tка́ва\ngood.wav\tка́ва\n", encoding="utf-8")
    monkeypatch.setattr(vowels, "hear_all", lambda rows: (says(text) for _, text in rows))
    assert main([str(table)]) == 1
    bad, good = [line.split("\t") for line in capsys.readouterr().out.splitlines()]
    assert bad[0] == "wrong" and "silent or empty" in bad[4]
    assert (good[0], good[3]) == ("good", "use")


def test_cached_recognition_cannot_select_a_damaged_replacement(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """The list used to prefer a damaged first take even when a whole one followed it."""
    takes = {"cut": {"fade": 0.0}, "hard": {"end": 0.0}, "late": {"wait": 0.7}, "quiet": {"volume": 0.02}, "whole": {}}
    table, cache = tmp_path / "list.tsv", tmp_path / "heard.jsonl"
    with table.open("w", encoding="utf-8") as rows, cache.open("w", encoding="utf-8") as facts:
        for name, options in takes.items():
            path = tmp_path / f"{name}.wav"
            tone(path, **options)
            rows.write(f"{path.name}\tка́ва\n")
            key = hashlib.sha256(path.read_bytes()).hexdigest() + " ка́ва"
            facts.write(json.dumps({"key": key, **says("кава")}) + "\n")
    result = main([str(table), "--facts", str(cache)])
    output = [line.split("\t") for line in capsys.readouterr().out.splitlines()]
    assert [(row[0], row[3]) for row in output] == [
        ("doubtful", ""), ("wrong", ""), ("wrong", ""), ("wrong", ""), ("good", "use")
    ]
    assert result == 1


def test_the_plain_list_knows_a_computer_voice(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Defect class: a line of a computer voice that is whole for a lesson is doubtful in the list, or a person's cut is good."""
    tone(tmp_path / "a.wav", end=0.2, fade=0.055, room=0.0002)
    key = hashlib.sha256((tmp_path / "a.wav").read_bytes()).hexdigest() + " ка́ва"
    (tmp_path / "heard.jsonl").write_text(json.dumps({"key": key, **says("кава")}) + "\n", encoding="utf-8")
    for source, state in ((GEMINI, "good"), ("https://commons.wikimedia.org/wiki/File:x.ogg", "doubtful")):
        (tmp_path / "list.tsv").write_text(f"a.wav\tка́ва\tsomebody\t{source}\n", encoding="utf-8")
        main([str(tmp_path / "list.tsv"), "--facts", str(tmp_path / "heard.jsonl")])
        assert capsys.readouterr().out.split("\t")[0] == state


def test_a_list_with_a_missing_file_is_refused(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Defect class: a file that is not there, or a line without a word, counts as checked."""
    (tmp_path / "list.tsv").write_text("no.mp3\tкит\n", encoding="utf-8")
    assert main([str(tmp_path / "list.tsv")]) == 2
    (tmp_path / "no.mp3").write_bytes(b"")
    (tmp_path / "list.tsv").write_text("no.mp3\tб\n", encoding="utf-8")
    assert main([str(tmp_path / "list.tsv")]) == 2
    assert "no Ukrainian word" in capsys.readouterr().err


def test_unmeasured_speaker_cannot_pass_when_the_vowel_itself_is_missing() -> None:
    heard = fact("дим", "дим", vowels=[])
    wrong, doubtful = judge("дим", heard, None)
    assert not wrong and doubtful


@pytest.mark.parametrize("file", [
    "library-welcome", "library-olha", "library-surname", "library-melnyk",
    "library-nazar", "conversation-lesson-10-library", "library-nice",
])
def test_library_evidence_only_settles_the_recorded_doubt(file: str) -> None:
    """Changing the file, words or sound must reopen the decision for that line."""
    course = Path(__file__).resolve().parents[2] / "plans/a1-course"
    receipt = json.loads((course / "lessons/lesson-10/receipt.json").read_text(encoding="utf-8"))
    heard = receipt["sound"][f"/audio/a1/lesson-10/{file}.mp3"]
    text = heard["word"]
    notes: list[str] = []
    assert judge(text, heard, None, computer=True, notes=notes) == ([], [])
    assert judge(text, heard | {"sha256": "0" * 64}, None, computer=True)[1]
    assert judge(text + " " + text, heard, None, computer=True)[1]
    assert judge(text, heard | {"by": 9.0}, None, computer=True)[0]

    assert any("no measured і" in note for note in notes)
    proof = (course / "README.md").read_text(encoding="utf-8").partition("Recordings without a measured і:")[2]
    assert f"`{file}.mp3` | `{heard['sha256'][:12]}` | {text} |" in proof.partition("There are two results:")[0]

    if file == "library-nice":
        # The и before є has its own rule. Another misheard sound is still a doubt.
        assert judge(text, heard | {"instead": "мельник"}, None, computer=True)[1]
    else:
        # Supply a close reference for an и away from the letters that pull it towards і.
        word = letters(text)
        position = next(i for i, letter in enumerate(word) if letter == "и" and word[i + 1:i + 2] not in ("й", "є"))
        close = heard | {"vowels": [[position, 3.2, 15.7]]}
        assert judge(text, close, (3.2, 15.7), computer=True)[1]
