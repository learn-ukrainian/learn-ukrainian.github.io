"""Each rule must catch the fault it is there for, and leave names, quotations and old spelling alone."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import pytest

from scripts.a1_course.page import ACUTE
from scripts.review import page_versions
from scripts.story_checks import __main__ as command

VESUM = {
    *["князь", "їхав", "до", "міста", "Київ", "литовський", "польський", "він", "сказав", "замок", "алфавіт", "козак"]
}
ULIF = {
    "замок": ["за́мок", "замо́к"],
    "алфавіт": ["алфа́ві́т"],
    "козак": ["коза́к"],
    "волока": ["во́лока"],
}
ULIF_RECORDS = {"порадня": ["пора́дня"], "черкеси": ["Черкеси́"], "очерет": ["очерет"], "волока": ["воло́ка"]}
GUESSED = {
    "порадня": "пора́дня",
    "порадню": "пора́дню",
    "черкеси": "черке́си",
    "їхвав": "ї́хвав",
}  # from a list that is not ULIF
SHARED = {"бояри": "боя́ри"}  # ULIF and the other list agree, and the server names the other one
ULIF_TABLES = {"порадню": ("пора́дня", "пора́дню"), "теліг": ("телі́га", "телі́г")}  # declined form, its entry
ULIF_TABLES |= {"висувається": ("висува́тися", "вису́вається")}
ULIF_RECORDS |= {"надпиватися": ["надпи́ватися"]}
CORRECTED = {  # wrong in the table of ULIF; the server gives our correction
    "висувається": ("висуватися", "висува́ється"),
    "надпиватися": ("надпиватися", "надпива́тися"),
}
MARKED_WRONG = {"заключний", "бразільський"}


def _entry(headword: str, *forms: str, state: str = "complete") -> dict:
    tables = [{"rows": [["відмінок", "однина"], ["місцевий", f"на/у {form}*"]]} for form in forms]
    return {
        "entry_id": 7,
        "canonical_headword": headword,
        "sections_state": state,
        "sections": {"paradigm": tables},
        "forms_state": "stale_source_snapshot",  # so for one entry in twenty of the real copy
        "forms": [],
    }


def _record(word: str, *entries: dict) -> dict:
    return {"word": word, "status": "ok" if entries else "not_found", "entries": list(entries)}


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
                + [{"stressed_form": s, "source": "trie"} for s in [GUESSED.get(w)] if s]
                + [
                    {
                        "stressed_form": s,
                        "source": "override",
                        "evidence": [{"corrects": "ULIF"}],
                        "vesum_analyses": [{"lemma": lemma}],
                    }
                    for lemma, s in [CORRECTED.get(w, ("", ""))]
                    if s
                ]
                + [
                    {
                        "stressed_form": s,
                        "source": "trie",
                        "supporting_readings": [{"stressed_form": s, "source": source} for source in ("ulif", "trie")],
                    }
                    for s in [SHARED.get(w)]
                    if s
                ],
            }
            for w in arguments["words"]
        ]
        return json.dumps({"source": {"ulif": {"build": {"state": "complete"}}}, "words": rows})
    if tool == "query_ulif":
        owner = ULIF_TABLES.get(arguments["word"])
        owners = [{"entry_id": 7, "canonical_headword": owner[0]}] if owner else []
        return json.dumps({"status": "not_found", "authoritative": True, "inflected_form_of": owners})
    if tool == "query_ulif_records":
        entries = {w: [_entry(head) for head in heads] for w, heads in ULIF_RECORDS.items()}
        entries |= {head.replace(ACUTE, ""): [_entry(head, form)] for head, form in ULIF_TABLES.values()}
        records = [_record(w, *entries.get(w, [])) for w in arguments["words"]]
        return json.dumps({"local_copy": {"complete": True}, "records": records})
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
        ("пора́дню", True),
        ("порадню́", False),  # a declined form: only the table of its entry in ULIF has it
        ("черке́си", True),  # ULIF has only a name that is spelt like it
        ("очере́т", True),  # ULIF prints it without a mark
        ("боя́ри", True),
        ("бояри́", False),  # the ULIF reading stands below one of another list
        ("висува́ється", True),
        ("вису́вається", False),  # the wrong table of ULIF, which we correct
        ("надпива́тися", True),
        ("надпи́ватися", False),  # the headword of ULIF is wrong too
        ("воло́ка", True),  # the server gives only «во́лока», a form of another word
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


@pytest.mark.parametrize(
    ("tool", "answer"),
    [
        ("verify_words", "VESUM database not found."),
        ("inspect_words", "VESUM database not found."),
        ("verify_stresses", {"source": {"ulif": {"build": {"state": "running"}}}, "words": []}),
        ("verify_stresses", {"status": "error"}),
        (
            "query_ulif_records",
            {"local_copy": {"complete": False}, "records": [{"word": "їхва", "status": "unavailable", "entries": []}]},
        ),
        ("inspect_words", "- **їхва** — UNAVAILABLE (clean=0, marked=0)"),
        ("query_ulif", "Sources database not found."),
        ("query_ulif", {"status": "not_read", "reason": "article_unread"}),
        (
            "query_ulif_records",
            {
                "local_copy": {"complete": True},
                "records": [_record("їхва", _entry("їхва", state="missing_table"))],
            },
        ),
    ],
)
def test_dictionary_that_cannot_look_leaves_no_receipt(tool: str, answer: dict | str, tmp_path: Path) -> None:
    """Defect class: an outage is written down as “the dictionary does not have this word”."""
    write(tmp_path, life("Князь їхва.", card="ї́хва"))
    said = answer if isinstance(answer, str) else json.dumps(answer)
    with patch.object(command.Sources, "call", lambda _, name, asked: said if name == tool else server(name, asked)):
        assert command.main(["bio/test", "--receipts"], tmp_path) == 2
    assert not (tmp_path / command.RECEIPTS / "bio/test.json").exists()


def test_table_without_the_form_leaves_no_receipt(tmp_path: Path) -> None:
    """Defect class: ULIF names the entry of a declined form, its table has not that form, and the stress goes unchecked."""
    write(tmp_path, life(card="порадню́"))
    with patch.dict(ULIF_TABLES, {"порадню": ("пора́дня", "пора́дні")}):
        assert run(tmp_path, "bio/test", "--receipts") == 2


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


def repair(root: Path, new: str, capsys: pytest.CaptureFixture[str], receipt_of: str | None = "bio/test") -> str:
    """Repair the sentence of a checked life, with the receipt of a page. Return what CI says before the author asks again."""
    old = "Князь їхав до міста."
    check(root, life(old), capsys)
    before = page_versions.fingerprint(root, "bio/test")
    write(root, life(new))
    run_named = {"task": "compare-test", "sha256": "e" * 64}
    sentence = {"old": old, "new": new, "authority": "Правопис 2019, § 1", "comparison": run_named, "reading": run_named}
    sentence["point"] = {"place": "chapters 1", "issue": "Не те слово.", "quote": "їхав"}
    entry = {"date": "2026-12-28", "before_sha256": before, "sentences": [sentence]}
    entry["after_sha256"] = page_versions.fingerprint(root, "bio/test")
    if receipt_of:
        path = root / "plans/text-repairs/bio/test.json"
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps({"schema": "text-repairs.v1", "page": receipt_of, "repairs": [entry]}), encoding="utf-8")
    assert run(root) == 1
    return capsys.readouterr().out


def test_text_repair_keeps_the_first_receipt_and_asks_about_the_new_text(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Defect class: a repair rewrites the receipt that the publisher wants unchanged, or nobody asks about its words."""
    first = tmp_path / command.RECEIPTS / "bio/test.json"
    assert "receipt is missing" in repair(tmp_path, "Козак їхав до міста.", capsys)
    kept = first.read_bytes()
    assert run(tmp_path, "bio/test", "--receipts") == 0
    assert run(tmp_path) == 0
    assert first.read_bytes() == kept
    # The next change of the text has no entry in the receipt. It needs the first receipt again.
    write(tmp_path, life("Козак їхав."))
    assert run(tmp_path) == 1
    assert "receipt is old" in capsys.readouterr().out


def test_text_repair_with_an_unknown_word_fails(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Defect class: the receipt of a repair lets a misspelt word through."""
    repair(tmp_path, "Князь їхва до міста.", capsys)
    assert run(tmp_path, "bio/test", "--receipts") == 1
    assert "no dictionary has “їхва”" in capsys.readouterr().out
    assert run(tmp_path) == 1


@pytest.mark.parametrize(("receipt_of", "fault"), [(None, "receipt is old"), ("bio/other", "wrong text repair schema or page")])
def test_changed_text_without_its_own_repair_receipt_fails(
    receipt_of: str | None, fault: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Defect class: the first receipt counts for a changed text without a repair, or with that of another page."""
    assert fault in repair(tmp_path, "Козак їхав до міста.", capsys, receipt_of)
