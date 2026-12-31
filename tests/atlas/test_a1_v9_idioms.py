"""Idioms of the A1 v9 cards (#14568): which links reach a card, and that one article is one stored idiom."""

from __future__ import annotations

import json
import sqlite3
from collections import defaultdict
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from scripts.atlas.a1_v9 import site_export
from scripts.atlas.a1_v9.idioms import SITE_IDIOMS_NAME, attach_idioms
from scripts.atlas.a1_v9.sources import Refusal
from scripts.atlas.ulif_idioms.build import SCHEMA_VERSION
from scripts.atlas.ulif_idioms.clean import FRAZ_2003_SOURCE_ID, ULIF_SOURCE_ID
from tests.atlas.test_a1_v9_site_export import CONTROL, _export

CASTLE, HEAD, EYE, BREAD, SEE = 76792, 53657, 146673, 251898, 22798
# Entries as ULIF numbers them: id -> (entry, headword, forms).
ENTRIES = {
    CASTLE: ("замок#2", "за́мок", ["за́мок", "за́мки"]),
    76793: ("замок#3", "замо́к", ["замо́к", "замка́ми"]),
    HEAD: ("голова#1", "голова́", ["голова́", "го́лову", "голови́"]),
    EYE: ("око#1", "о́ко", ["о́ко", "о́чі"]),
    BREAD: ("хліб#2", "хліб", ["хліб", "хліби́"]),
    251897: ("хліб#1", "хліб", ["хліб", "хліба́"]),
    SEE: ("бачити#1", "ба́чити", ["ба́чити"]),
}


def _article(
    sense: str, note: str = "", formula: str = "", text: str = "", number: int | None = None
) -> dict[str, Any]:
    senses = [{"number": number, "grammar_note": "", "sense": sense, "sub_variants": []}] if sense else []
    return {"headword_formula": formula, "grammar_note": note, "senses": senses, "clean_text": text}


def _build(links: list[tuple[str, str, str | None]], article: dict[str, Any] | None = None) -> dict[str, Any]:
    """An idiom build of (ULIF entry, idiom, wait reason) in the order of the build; `article` is that of the last.

    Every other idiom has an article text of its own.
    """
    words: dict[str, Any] = {}
    by_spelling = defaultdict(list)
    for key, headword, _forms in ENTRIES.values():
        spelling, homonym = key.split("#")
        by_spelling[spelling].append(key)
        words[key] = {
            "spelling": spelling,
            "homonym_index": int(homonym),
            "canonical_headword": headword,
            "grammatical_label": "",
            "sense_gloss": "",
            "idioms": [
                {"idiom_key": text, "display_name": text, "place": "wait" if why else "card", "wait_reason": why}
                for entry, text, why in links
                if entry == key
            ],
        }
    idioms = {
        text: {
            "idiom_key": text,
            "display_name": text,
            "source_id": ULIF_SOURCE_ID,
            "corpus_chunks": 0,
            "articles": [_article("Значення.", text=f"{text}. Значення.")],
        }
        for _entry, text, _why in links
    }
    if article:
        idioms[links[-1][1]]["articles"] = [article]
    sources = {ULIF_SOURCE_ID: "УМІФ", FRAZ_2003_SOURCE_ID: "Наукова думка, 2003"}
    return {
        "schema_version": SCHEMA_VERSION,
        "sources": sources,
        "words": words,
        "words_by_spelling": by_spelling,
        "idioms": idioms,
    }


@pytest.fixture
def readers() -> Any:
    db = sqlite3.connect(":memory:")
    db.execute(
        "CREATE TABLE ulif_dictua_entries (id, normalized_query, homonym_index, canonical_headword, "
        "grammatical_label DEFAULT '', sense_gloss DEFAULT '')"
    )
    db.execute("CREATE TABLE ulif_forms (entry_id, form_stressed)")
    for entry_id, (key, headword, forms) in ENTRIES.items():
        spelling, homonym = key.split("#")
        db.execute(
            "INSERT INTO ulif_dictua_entries VALUES (?, ?, ?, ?, '', '')", (entry_id, spelling, int(homonym), headword)
        )
        db.executemany("INSERT INTO ulif_forms VALUES (?, ?)", [(entry_id, form) for form in forms])
    return SimpleNamespace(sources=db)


def _attach(tmp_path: Path, readers: Any, build: dict[str, Any], *entry_ids: int) -> tuple[dict[str, Any], list[Any]]:
    """Return the idioms document and, for the card of each entry, the idioms it names by their variants there."""
    path = tmp_path / "ulif_idioms.json"
    path.write_text(json.dumps(build, ensure_ascii=False), encoding="utf-8")
    cards: list[dict[str, Any]] = [{"provenance": {"ulif_entries": [{"ulif_entry_id": i}]}} for i in entry_ids]
    doc = attach_idioms(cards, readers, path)

    def named(link: dict[str, str]) -> tuple[str, str]:
        variants = [v["text"] for v in doc["idioms"][link["key"]]["variants"] if link["entry"] in v["entries"]]
        return "; ".join(variants), link["entry"]

    return doc, [[named(link) for link in card.get("idioms", [])] for card in cards]


def test_a_card_takes_only_the_proven_idioms_of_its_own_entry(tmp_path: Path, readers: Any) -> None:
    """Defect class: the castle gets the idioms of the lock, a waiting link or an idiom without a meaning is shown,
    or a link vanishes from the count."""
    links = [
        ("замок#2", "будува́ти пові́тря́ні за́мки", None),
        ("замок#2", "за́мок", "form_of_another_word"),
        ("замок#3", "за сімома́ замка́ми", None),
        ("замок#2", "за́мки", None),
    ]
    doc, idioms = _attach(tmp_path, readers, _build(links, _article("")), CASTLE, EYE)
    assert idioms == [[("будува́ти пові́тря́ні за́мки", "замок#2")], []]
    assert len(doc["idioms"]) == 1
    assert doc["counts"] == {
        "cards_with_idioms": 1,
        "links_placed": 1,
        "links_waiting": {"entry_has_no_card": 1, "form_of_another_word": 1, "no_meaning": 1},
        "idioms": 1,
        "variants": 1,
    }


def test_an_entry_that_other_idioms_contradict_keeps_only_what_its_forms_prove(tmp_path: Path, readers: Any) -> None:
    """Defect class: «свій хліб» stands on a card although ULIF filed «свої́ хліба́», a form of the other хліб, beside it."""
    links: list[tuple[str, str, str | None]] = [("хліб#2", "свій хліб", None), ("хліб#2", "хліби́", None)]
    assert _attach(tmp_path, readers, _build(links), BREAD)[1] == [[("свій хліб", "хліб#2"), ("хліби́", "хліб#2")]]
    doc, idioms = _attach(tmp_path, readers, _build([*links, ("хліб#2", "свої́ хліба́", "several_entries")]), BREAD)
    assert idioms == [[("хліби́", "хліб#2")]]
    assert doc["counts"]["links_waiting"] == {"homonym_undecided": 1, "several_entries": 1}


def test_an_idiom_of_two_words_is_one_record_and_the_order_is_that_of_the_build(tmp_path: Path, readers: Any) -> None:
    """Defect class: the idiom is copied for each word, or the most used idiom does not come first."""
    shared = "о́чі з голови́ лі́зуть"
    build = _build([("голова#1", "на го́лову", None), ("голова#1", shared, None), ("око#1", shared, None)])
    doc, idioms = _attach(tmp_path, readers, build, HEAD, EYE)
    assert idioms == [[("на го́лову", "голова#1"), (shared, "голова#1")], [(shared, "око#1")]]
    assert len(doc["idioms"]) == 2


def test_variants_are_one_idiom_only_by_the_identical_article_of_one_source(tmp_path: Path, readers: Any) -> None:
    """Defect class: a variant stands as a second idiom, is lost, or shows on the card of a word it does not lead to;
    or idioms with the same meaning but another article or another source are joined."""
    rare, used, other, elsewhere = "над голова́ми", "над голово́ю", "на го́лову", "в го́лову"
    links: list[tuple[str, str, str | None]] = [("голова#1", text, None) for text in (rare, other, elsewhere)]
    build = _build([*links, ("око#1", used, None), ("око#1", rare, None)])
    article = build["idioms"][rare]["articles"]
    build["idioms"][used] |= {"corpus_chunks": 7, "articles": article}
    build["idioms"][elsewhere] |= {"source_id": FRAZ_2003_SOURCE_ID, "articles": article}
    doc, idioms = _attach(tmp_path, readers, build, HEAD, EYE)
    assert idioms == [
        [(rare, "голова#1"), (other, "голова#1"), (elsewhere, "голова#1")],
        [(f"{used}; {rare}", "око#1")],
    ]
    assert (doc["counts"]["idioms"], doc["counts"]["variants"], doc["counts"]["links_placed"]) == (3, 4, 5)
    [shared] = [record["variants"] for record in doc["idioms"].values() if len(record["variants"]) == 2]
    assert shared == [{"text": used, "entries": ["око#1"]}, {"text": rare, "entries": ["голова#1", "око#1"]}]


@pytest.mark.parametrize(
    ("sense", "number", "waits"),
    [
        ("Повністю, цілком, весь.", 1, True),
        ("ирати кого-небудь.", None, True),
        (" Повністю, цілком, весь.", None, True),
        ("Говорити дотепно, влучно. взя́ти на зубо́к.— Який я вам Тихін Оверкович?", None, True),
        ("Зовсім нічого. “Ти хоч трошки по-нашому кумекаєш?”", None, True),
        ("Він математики ні в зуб не знає (Леся Українка)", None, True),
        ("Не годиться, не можна. [Саня:] Гаразд, гаразд", None, True),
        ("Угодний Богу (про лірників і т. ін.).. У народі кобзарів називали Божими людьми", None, True),
        ("Вступати в боротьбу. ви́ступити на прю.Впустить в Полтаву військо?", None, True),
        ("Повністю, цілком, весь.", None, False),
        ("[Не] підходити один одному (перев. про характери і т. ін.).", None, False),
        ("Чому, з якої причини?", None, False),
        ("Ставати іншим — зібраним, цілеспрямованим, діяльним.", None, False),
        ("З ким-небудь (про нещастя, лихо і т. ін.). над голова́ми.", None, False),
    ],
)
def test_a_wrongly_cut_meaning_waits(sense: str, number: int | None, waits: bool, tmp_path: Path, readers: Any) -> None:
    """Defect class: the page prints a cut article or an example as the meaning, or a sound meaning is held back.

    The last case ends with a variant of the idiom: that is left to the repair in the idiom build.
    """
    links: list[tuple[str, str, str | None]] = [("голова#1", "на го́лову", None)]
    doc, idioms = _attach(tmp_path, readers, _build(links, _article(sense, number=number)), HEAD)
    assert doc["counts"]["links_waiting"] == ({"meaning_damaged": 1} if waits else {})
    assert len(idioms[0]) == (0 if waits else 1)


@pytest.mark.parametrize(
    ("article", "marks", "note"),
    [
        (_article("Зневага.", "лайл", text="лайл. Зневага."), ["лайл."], "лайл."),
        (_article("Мовчати.", formula="затули́ти рот (грубо пе́льку)"), ["грубо"], ""),
        (_article("Померти.", text="відки́нути но́ги (вульг. копи́та)."), ["вульг."], ""),
        (_article("Дуже грубо.", "зневажл", text="зневажл. Дуже грубо."), [], "зневажл."),
    ],
    ids=["abusive", "coarse_variant", "vulgar_variant", "plain_adverb"],
)
def test_a_coarse_idiom_carries_its_mark(
    article: dict[str, Any], marks: list[str], note: str, tmp_path: Path, readers: Any
) -> None:
    """Defect class: a vulgar or abusive idiom reaches the page as a neutral one, or a neutral one is hidden."""
    doc, _idioms = _attach(tmp_path, readers, _build([("голова#1", "голова́", None)], article), HEAD)
    [idiom] = doc["idioms"].values()
    assert (idiom["marks"], idiom["articles"][0]["note"]) == (marks, note)


def test_a_build_with_other_homonym_numbers_is_refused(tmp_path: Path, readers: Any) -> None:
    """Defect class: ULIF renumbers the homonyms after the build and the castle silently gets the idioms of the lock."""
    build = _build([("замок#2", "за сімома́ замка́ми", None)])
    build["words"]["замок#2"]["canonical_headword"] = "замо́к"
    with pytest.raises(Refusal, match="idioms_build_stale:замок#2"):
        _attach(tmp_path, readers, build, CASTLE)


def test_the_export_writes_both_files_and_never_drops_idioms_silently(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, readers: Any
) -> None:
    """Defect class: idioms change another field of a card, or a later export without the build removes them."""
    build_path, out = tmp_path / "ulif_idioms.json", tmp_path / "site-cards.json"
    build_path.write_text(json.dumps(_build([("бачити#1", "ба́чити дале́ко", None)])), encoding="utf-8")
    before = json.loads(_export(tmp_path, monkeypatch, [CONTROL]))
    entry_id = before["cards"][0]["provenance"]["ulif_entries"][0]["ulif_entry_id"]
    readers.sources.execute("UPDATE ulif_dictua_entries SET id = ? WHERE id = ?", (entry_id, SEE))
    words_path = tmp_path / "words.json"
    site_export.export_site_cards(tmp_path, readers, out, words_path=words_path, idioms_build=build_path)
    after = json.loads(out.read_text(encoding="utf-8"))
    [key] = json.loads((tmp_path / SITE_IDIOMS_NAME).read_text(encoding="utf-8"))["idioms"]
    assert after["cards"][0].pop("idioms") == [{"key": key, "entry": "бачити#1"}]
    assert after == before
    with pytest.raises(Refusal, match="site_export_idioms_build_required"):
        site_export.export_site_cards(tmp_path, readers, out, words_path=words_path)
