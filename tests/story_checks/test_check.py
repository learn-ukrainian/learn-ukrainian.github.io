"""Each rule must catch the fault it is there for, and leave names, quotations and old spelling alone."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import pytest

from scripts.a1_course.page import ACUTE
from scripts.story_checks import __main__ as command

VESUM = {
    *["князь", "їхав", "до", "міста", "Київ", "литовський", "польський", "він", "сказав", "замок", "алфавіт", "козак"]
}
ULIF = {"замок": ["за́мок", "замо́к"], "алфавіт": ["алфа́ві́т"], "козак": ["коза́к"], "теліг": ["телі́г"]}
ULIF_RECORDS = {"порадня": ["пора́дня"], "черкеси": ["Черкеси́"], "очерет": ["очерет"]}
GUESSED = {"порадня": "пора́дня", "черкеси": "черке́си", "їхвав": "ї́хвав"}  # from a list that is not ULIF
ULIF_TABLES = {"порадню": "пора́дня"}
MARKED_WRONG = {"заключний", "бразільський"}


def server(tool: str, arguments: dict) -> str:
    """The Sources server, in the form of its real answers."""
    if tool == "verify_words":
        return "\n".join(
            f"- **{w}** — {'FOUND (1 analysis)' if w in VESUM else 'NOT FOUND'}" for w in arguments["words"]
        )
    if tool == "inspect_words":
        return "\n".join(
            f"- **{w}** — {'KNOWN_INVALID [bad]' if w in MARKED_WRONG else 'NOT_FOUND'}" for w in arguments["words"]
        )
    if tool == "verify_stresses":
        rows = [
            {
                "input": w,
                "readings": [{"stressed_form": s, "source": "ulif"} for s in ULIF.get(w, [])]
                + [{"stressed_form": s, "source": "trie"} for s in [GUESSED.get(w)] if s],
            }
            for w in arguments["words"]
        ]
        return json.dumps({"words": rows})
    if tool == "query_ulif":
        word = arguments["word"]
        entry = f" '{word}' is an inflected form of: {ULIF_TABLES[word]} (entry 1)." if word in ULIF_TABLES else ""
        return f"No ULIF entry found for: '{word}'. Authoritative miss.{entry}"
    if tool == "query_ulif_records":
        records = [
            {"word": w, "entries": [{"canonical_headword": s, "forms": []} for s in ULIF_RECORDS.get(w, [])]}
            for w in arguments["words"]
        ]
        return json.dumps({"records": records})
    return json.dumps({"problems": []})


def life(text: str = "Князь їхав до міста.", card: str = "коза́к", **more: object) -> dict:
    return {
        "published": True,
        "chapters": [{"paragraphs": [{"n": 1, "text": [text]}]}],
        "glossary": [{"word": card, "meaning": "Він.", "source": "УМІФ"}],
        **more,
    }


def write(root: Path, page: dict) -> None:
    path = root / "site/src/data/bio/entries/test/entry.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(page, ensure_ascii=False, indent=2), encoding="utf-8")
    accepted = root / command.RECEIPTS / "accepted.json"
    accepted.parent.mkdir(parents=True, exist_ok=True)
    accepted.write_text('{"words": {"колт": "прикраса"}, "stress": {"замоќ": "інше"}}', encoding="utf-8")


def run(root: Path, *arguments: str) -> int:
    with patch.object(command.Sources, "call", lambda _, tool, asked: server(tool, asked)):
        return command.main([*arguments], root)


def check(root: Path, page: dict, capsys: pytest.CaptureFixture[str]) -> str:
    """The author asks the dictionaries; then CI compares, and must say the same."""
    write(root, page)
    code = run(root, "bio/test", "--receipts")
    capsys.readouterr()
    with patch.object(command.Sources, "call", side_effect=AssertionError("CI has no dictionaries")):
        assert command.main([], root) == code
    out = capsys.readouterr().out
    assert code == (0 if out.startswith("0 fault(s)") else 1)
    return out


@pytest.mark.parametrize(
    "text",
    [
        "Князь Ґжеґож їхав до міста Львів.",  # names
        "Він сказав: «поиди прочь» — князь „кназю“ їхав.",  # quotations
        'Він сказав: <q>їхал</q> <span class="say">їхал</span> князь.',  # quotations by tag
        "Він сказав: «поиди<br>прочь» князь.",  # a verse in one quotation
        "— Ѣдучи на службу, помыслилъ есми.",  # old letters without quotation marks
        "Литовсько-польський князь-козак їхав.",  # compounds of known words
        'Князь їхав 25 km до <a href="https://example.org/abc">міста</a>.',
        "Він їхав до добжинських міста.",  # an adjective from a place is only listed
        "Він їхав до порадня.",  # the server guesses its stress, ULIF has the entry
        "Він сказав порадню.",  # a declined form that only the tables of ULIF have
        "Скрип теліг. Він сказав: колт.",  # only ULIF has the first, the second is accepted
    ],
)
def test_right_text_raises_no_alarm(text: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Defect class: a false alarm that would teach authors to ignore the check."""
    assert check(tmp_path, life(text), capsys) == "0 fault(s) on 1 page(s)\n"


@pytest.mark.parametrize(
    ("text", "fault"),
    [
        ("Князь їхва до міста.", "no dictionary has “їхва”"),
        ("Він сказав князь-їхва.", "no dictionary has “князь-їхва”"),
        ("Він сказав заключний.", "VESUM marks “заключний” as wrong"),
        ("Він їхвав.", "no dictionary has “їхвав”"),  # a guess from another list is not ULIF
        ("Він їхав до бразільський.", "VESUM marks “бразільський” as wrong"),  # not taken for a rare place name
        ("Князь їхва. Фото: Константинъ.", "no dictionary has “їхва”"),  # one old name does not hide the line
        ('Князь їхва: <span class="old">«ѱхъ <span class="glag">ⱇⱁ</span>»</span>.', "no dictionary has “їхва”"),
        ("Князь їхва до міста».", "no dictionary has “їхва”"),  # nor does a lost quotation mark
    ],
)
def test_word_that_no_dictionary_has_fails(
    text: str, fault: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Defect class: a misspelt or Russian word reaches a public page."""
    out = check(tmp_path, life(text), capsys)
    printed = json.dumps(text, ensure_ascii=False)
    line = next(
        n for n, row in enumerate(json.dumps(life(text), ensure_ascii=False, indent=2).split("\n"), 1) if printed in row
    )
    assert f"site/src/data/bio/entries/test/entry.json:{line}: chapters 1.paragraphs 1.text: {fault}" in out


@pytest.mark.parametrize(
    ("card", "right"),
    [
        ("коза́к", True),
        ("ко́зак", False),
        ("за́мок", True),
        ("алфа́віт", True),
        ("а́лфавіт", False),
        ("пора́дня", True),
        ("порадня́", False),  # only the entry in ULIF has it
        ("черке́си", True),  # ULIF has only a name that is spelt like it
        ("очере́т", True),  # ULIF prints it without a mark
    ],
)
def test_stress_of_a_card(card: str, right: bool, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Defect class: a card teaches a stress that ULIF does not have. ULIF writes “алфа́ві́т” when both are right."""
    assert ACUTE in card
    assert (f"the stress of “{card}” is wrong" in check(tmp_path, life(card=card), capsys)) is not right


@pytest.mark.parametrize(("card", "word"), [("напеса́ти", "напесати"), ("графф", "графф")])
def test_misspelt_word_on_a_card_fails(
    card: str, word: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Defect class: a card teaches a word that no dictionary has, with or without a stress mark."""
    assert f"glossary 1.word: no dictionary has “{word}”" in check(tmp_path, life(card=card), capsys)


def test_half_written_receipt_is_renewed(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Defect class: a run stopped while it wrote leaves a receipt that every later run stumbles over."""
    check(tmp_path, life(), capsys)
    (tmp_path / command.RECEIPTS / "bio/test.json").write_text('{"sha256": "0', encoding="utf-8")
    assert run(tmp_path) == 1
    assert "cannot be read" in capsys.readouterr().out
    assert run(tmp_path, "--receipts") == 0


def test_changed_text_needs_a_new_receipt(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Defect class: a sentence changes after the dictionaries were asked. A picture size changes no Ukrainian."""
    check(tmp_path, life(), capsys)
    write(tmp_path, life(opening={"file": "a", "width": 9}))
    assert run(tmp_path) == 0
    write(tmp_path, life("Князь їхав."))
    assert run(tmp_path) == 1
    assert "receipt is old" in capsys.readouterr().out


def test_public_page_needs_a_receipt_and_a_hidden_one_does_not(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Defect class: a new page goes public although nobody asked the dictionaries."""
    write(tmp_path, life() | {"published": False})
    assert run(tmp_path) == 0
    write(tmp_path, life())
    assert run(tmp_path) == 1
    assert "receipt is missing" in capsys.readouterr().out
