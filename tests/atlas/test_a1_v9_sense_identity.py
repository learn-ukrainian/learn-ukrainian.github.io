"""The lasting `ws_` number of a meaning across two dictionary readings (#15282; no live stores).

Every definition text is one that the committed card wc_ypzn1h33by3s already quotes from its dictionary. Each card
is compiled by the real parser from an article text, with the evidence that `compiler.printed_article` reads.
"""

from __future__ import annotations

import copy
import json
import unicodedata
from pathlib import Path
from typing import Any

import pytest

from scripts.atlas.a1_v9 import build, certify, compiler, sense_identity
from scripts.atlas.a1_v9 import dictionary as dic
from scripts.atlas.a1_v9.sources import Refusal, canonical, text_sha256

COMMITTED = [json.loads(line) for line in (compiler.ROOT / compiler.RECORDS).read_text().split("\n") if line]
CARD = next(record for record in COMMITTED if record["card_id"] == "wc_ypzn1h33by3s")
A, B, C, D, E = (CARD["senses"][i]["definition"] for i in (0, 1, 3, 4, 5))
EMPTY = sense_identity.empty()
VERB, CASTLE, LOCK = "БА́ЧИТИ{}, чу, чиш, недок.", "ЗА́МОК{}, мка, ч.", "ЗАМО́К{}, мка, ч."
# Two quotations of the article «край» in СУМ-20.
QUOTES = (
    "Він підбіг до краю покрівлі і скочив униз (М. Коцюбинський)",
    "Бери, Іване, невід за один край (Панас Мирний)",
)


def homonym_order(body: str) -> int:
    return next(("¹²³".index(mark) for mark in body.split(",")[0] if mark in "¹²³"), 9)


def numbered(texts: tuple[str, ...]) -> str:
    """The body of an article: `texts` as 1, 2, 3 …, and a text that begins with «//» as a submeaning."""
    out, number = [], 0
    for text in texts:
        number += not text.startswith("//")
        out.append(text if text.startswith("//") else f"{number}. {text}")
    return " ".join(out)


def read(
    *texts: str,
    others: tuple[tuple[str, tuple[str, ...]], ...] = (),
    header: str = VERB,
    homonym: str = "",
    card_id: str = CARD["card_id"],
    row: int = 5703,
    keys: tuple[str, ...] = (),
    table: str | None = None,
) -> dict[str, Any]:
    """One card compiled from its own article; `others` are the further articles of the same spelling, in order.

    With `keys` (own first) each article is a row of the official store, which has the source's own article number.
    """
    articles = [(header.format(homonym), texts), *others]
    spelling = dic.plain(header.split("{")[0]).lower()
    bodies = [f"{head} {numbered(body)}" for head, body in articles]
    texts_of_rows = bodies if keys else [f"{spelling} " + " ".join(sorted(bodies, key=homonym_order))]
    rows = [
        {
            "table": "sum20_articles" if keys else "sum20_mirror_articles",
            "id": row + i,
            "headword": spelling,
            "sha256": text_sha256(text),
        }
        | {"article_text": f"{text} Джерело: СУМ-20", **({"key": keys[i]} if keys else {})}
        for i, text in enumerate(texts_of_rows)
    ]

    class Readers:
        sum20_official = sum20_mirror = vts = staticmethod(lambda _spelling: rows)

    part = next(
        part
        for part in dic.partitions(rows[0], spelling)
        if rows[0]["article_text"][slice(*part["span"])].startswith(articles[0][0])
    )
    block = dic.senses(rows[0], part)
    assert len(block["senses"]) == len(texts)
    printed = compiler.printed_article(Readers(), spelling, rows[0], part, block["senses"])
    assert len(printed["candidates"]) == len(articles), "the parser must see every article of the spelling"
    identity = {key: block[key] for key in ("source", "id", "sha256", "partition")} | {"printed": printed}
    identity["source"] = table or identity["source"]
    return {"card_id": card_id, "identity": {"dictionary": identity}, "senses": block["senses"]}


def ws(number: int) -> str:
    return f"ws_{number:012d}"


def allocate(registry: dict[str, Any], record: dict[str, Any], *settled: dict[str, Any]) -> dict[str, Any]:
    """`update` with counted instead of random numbers, so that two runs can be compared byte for byte."""
    counter = iter(range(sum(map(len, registry["cards"].values())) + 1, 100))
    return sense_identity.update(registry, [record], settled, choose=lambda: ws(next(counter)))


def settle(kind: str, sources: list[int], record: dict[str, Any], *places: str, **extra: Any) -> dict[str, Any]:
    """A recorded decision that leads the numbers `sources` to the meanings with these local IDs."""
    units = zip(record["senses"], sense_identity.meanings(record), strict=True)
    to = [{k: unit[k] for k in ("definition_sha256", "locator")} for s, unit in units if s["sense_id"] in places]
    decision = {"kind": kind, "card_id": record["card_id"], "from": [ws(n) for n in sources], "to": to}
    return decision | {"evidence": "e", "decided_by": "d"} | extra


def outcomes(registry: dict[str, Any], first: dict[str, Any], second: dict[str, Any]) -> tuple[str, ...]:
    """Where a reference to each meaning of `first` leads in `second`: a local ID or the reason why it is held."""
    rows = registry["cards"][first["card_id"]]
    results = [
        sense_identity.resolve(registry, second, {"card_id": first["card_id"], "lasting_id": row["sense_id"]})
        for row in rows[: len(first["senses"])]
    ]
    return tuple(result["sense_id"] or result["reason"] for result in results)


MISPRINT = B.replace("спостерігати", "спостергати")
BOTH, KEPT = f"{B} {QUOTES[0]}; {QUOTES[1]}.", (f"{B} {QUOTES[0]}.", f"{D} {QUOTES[1]}.")
THREE, SPLIT, MERGED, DIVIDED = read(A, B, C), read(A, D, E, C), read(A, D), read(A, *KEPT, C)
SUB, SUB_MOVED, SUB_RAISED = read(A, f"// {D}", B), read(A, B, f"// {D}"), read(A, B, D)
TWICE, TWICE_CHANGED = read(A, B, B), read(C, A, B, B)
Case = tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]], tuple[str, ...], int]
# case: first reading, second reading, recorded decisions, where each old meaning is found now, new numbers.
CASES: dict[str, Case] = {
    "same": (THREE, THREE, [], ("s1", "s2", "s3"), 0),
    "row moved": (THREE, read(A, B, C, row=9), [], ("s1", "s2", "s3"), 0),
    "row moved, one text changed": (THREE, read(A, D, C, row=9), [], ("s1", "changed_or_split", "s3"), 0),
    "meanings renumbered": (THREE, read(C, A, B), [], ("s2", "s3", "s1"), 0),
    "meaning inserted": (THREE, read(D, A, B, C), [], ("s2", "s3", "s4"), 1),
    "meaning removed": (THREE, read(A, C), [], ("s1", "text_gone", "s2"), 0),
    "split": (THREE, SPLIT, [], ("s1", "changed_or_split", "s4"), 0),
    "split, recorded": (THREE, SPLIT, [settle("sense_split", [2], SPLIT, "s2", "s3")], ("s1", "sense_split", "s4"), 2),
    "split that keeps one old text": (read(A, BOTH, C), DIVIDED, [], ("s1", "split_suspected", "s4"), 0),
    "split that keeps one old text, recorded": (
        read(A, BOTH, C),
        DIVIDED,
        [settle("sense_split", [2], DIVIDED, "s2", "s3")],
        ("s1", "sense_split", "s4"),
        2,
    ),
    "the same, recorded as no split": (
        read(A, BOTH, C),
        DIVIDED,
        [settle("sense_rebind", [2], DIVIDED, "s2")],
        ("s1", "s2", "s4"),
        1,
    ),
    "merge": (THREE, MERGED, [], ("s1", "changed_or_split", "changed_or_split"), 0),
    "merge, recorded": (
        THREE,
        MERGED,
        [settle("sense_merge", [2, 3], MERGED, "s2", into=ws(2))],
        ("s1", "s2", "s2"),
        0,
    ),
    "misprint corrected": (read(A, MISPRINT, C), THREE, [], ("s1", "changed_or_split", "s3"), 0),
    "misprint corrected, recorded": (
        read(A, MISPRINT, C),
        THREE,
        [settle("sense_rebind", [2], THREE, "s2")],
        ("s1", "s2", "s3"),
        0,
    ),
    "only the layout changed": (
        THREE,
        read(A.replace(" ", "\u00a0 "), unicodedata.normalize("NFD", B), C),
        [],
        ("s1", "s2", "s3"),
        0,
    ),
    "restriction added": (THREE, read(A, f"тільки мн. {B}", C, D), [], ("s1", "restriction_changed", "s3"), 0),
    "restriction added for the whole article": (
        THREE,
        read(A, B, C, D, header=VERB + ", розм."),
        [],
        ("article_header_changed",) * 3,
        0,
    ),
    "submeaning moved to another parent": (SUB, SUB_MOVED, [], ("s1", "parent_changed", "s2"), 0),
    "submeaning moved, recorded": (
        SUB,
        SUB_MOVED,
        [settle("sense_rebind", [2], SUB_MOVED, "s2.1")],
        ("s1", "s2.1", "s2"),
        0,
    ),
    "submeaning became a main meaning": (SUB, SUB_RAISED, [], ("s1", "parent_changed", "s2"), 0),
    "submeaning under a changed meaning": (
        SUB,
        read(E, f"// {D}", B),
        [],
        ("changed_or_split", "parent_held", "s2"),
        0,
    ),
    "text printed twice": (read(A, B), TWICE, [], ("s1", "two_candidates"), 0),
    "text printed twice, each place recorded": (
        read(A, B),
        TWICE,
        [settle("sense_rebind", [2], TWICE, "s3"), settle("sense_add", [], TWICE, "s2")],
        ("s1", "s3"),
        1,
    ),
    "second dictionary": (THREE, read(A, B, C, D, table="slovnyk_me_entries"), [], ("dictionary_changed",) * 3, 0),
    "other stress": (THREE, read(A, B, C, D, header="БАЧИ́ТИ{}, чу, чиш, недок."), [], ("headword_changed",) * 3, 0),
}


@pytest.mark.parametrize("case", CASES)
def test_references_across_two_readings(case: str) -> None:
    """Defect class: a lesson, example or translation follows a printed number to another meaning, or a change
    that proves nothing moves it silently. Both readings are built twice with the same bytes."""
    first, second, settled, expected, new = CASES[case]
    built = []
    for _ in range(2):
        registry = allocate(EMPTY, first)
        after = allocate(registry, second, *settled)
        sense_identity.check(after)
        assert allocate(after, second) == after, "a second run on the same reading must add nothing"
        records = copy.deepcopy([first, second])
        for state, record in zip((registry, after), records, strict=True):
            sense_identity.attach(state, record)
        built.append(canonical([registry, after, records]))
        # Nothing that was recorded is lost, and no number changes its owner.
        rows, rows_after = (state["cards"][CARD["card_id"]] for state in (registry, after))
        for old, now in zip(rows, rows_after, strict=False):
            assert now["sense_id"] == old["sense_id"] and now["readings"][:1] == old["readings"]
        assert after["events"][: len(registry["events"])] == registry["events"]
        assert len(rows_after) - len(rows) == new
    assert built[0] == built[1]
    assert outcomes(after, first, second) == expected


def homonyms(*articles: tuple[str, tuple[str, ...]], own: int, **place: Any) -> dict[str, Any]:
    """The card of one of several articles, numbered ¹, ² … in this order; each homonym has its own card."""
    named = [(head.format("¹²³"[i]), texts) for i, (head, texts) in enumerate(articles)]
    others = tuple(article for i, article in enumerate(named) if i != own)
    return read(*articles[own][1], header=articles[own][0], homonym="¹²³"[own], others=others, **place)


AB, AC, CHANGED = (A, B), (A, C), (A, B, D)
OPEN, FOUND, GONE = ("homonyms_open",) * 2, ("s1", "s2"), "changed_or_split"
# case: both articles before; the article that each card's compiler chose and its siblings now; expected per card.
# A card is bound to its place ¹ or ², as the decisions of the A1 cards are.
SWAPS: dict[str, tuple[Any, Any, tuple[int, int], tuple[tuple[str, ...], tuple[str, ...]]]] = {
    "numbers swapped": ([(CASTLE, AB), (CASTLE, AC)], [(CASTLE, AC), (CASTLE, AB)], (0, 1), ((OPEN[0], GONE),) * 2),
    "numbers swapped, each card follows its texts": (
        [(CASTLE, AB), (CASTLE, AC)],
        [(CASTLE, AC), (CASTLE, AB)],
        (1, 0),
        (OPEN, OPEN),
    ),
    "numbers swapped, the stress tells them apart": (
        [(CASTLE, AB), (LOCK, AC)],
        [(LOCK, AC), (CASTLE, AB)],
        (1, 0),
        (FOUND, FOUND),
    ),
    "the same, but a card took the other word": (
        [(CASTLE, AB), (LOCK, AC)],
        [(LOCK, AC), (CASTLE, AB)],
        (0, 1),
        (("headword_changed", GONE),) * 2,
    ),
    "numbers swapped and one stress corrected": (
        [(CASTLE, AB), (LOCK, AC)],
        [(CASTLE, AC), (CASTLE, AB)],
        (1, 0),
        (OPEN, ("headword_changed",) * 2),
    ),
    "one stress unknown to both readings": (
        [(CASTLE, AB), (LOCK, AC)],
        [(CASTLE, CHANGED), ("ЗАМОК{}, мка, ч.", AC)],
        (0, 1),
        (OPEN, ("headword_changed",) * 2),
    ),
    "one text changed, the other article unchanged": (
        [(CASTLE, AB), (CASTLE, AC)],
        [(CASTLE, CHANGED), (CASTLE, AC)],
        (0, 1),
        (FOUND, FOUND),
    ),
    "both print the same and one left": ([(CASTLE, AB), (CASTLE, AB)], [(CASTLE, AB)], (0, 0), (OPEN, OPEN)),
    "both printed the same and one changed": (
        [(CASTLE, AB), (CASTLE, AB)],
        [(CASTLE, AB), (CASTLE, CHANGED)],
        (0, 1),
        (OPEN, OPEN),
    ),
    "the card took the unchanged other article": (
        [(CASTLE, AB), (CASTLE, AC)],
        [(CASTLE, CHANGED), (CASTLE, AC)],
        (1, 1),
        (("another_homonym", GONE), FOUND),
    ),
}


@pytest.mark.parametrize("case", SWAPS)
def test_homonyms_are_told_apart_together_or_held(case: str) -> None:
    """Defect class: two homonyms change places, and a definition that both print carries the number of one word to
    the other."""
    before, after, now, expected = SWAPS[case]
    for card in (0, 1):
        first, second = homonyms(*before, own=card), homonyms(*after, own=now[card])
        registry = allocate(EMPTY, first)
        registry = allocate(registry, second)
        assert outcomes(registry, first, second) == expected[card]
        # Beside a held meaning nothing is new; «D» is, once both old meanings were found.
        new = len(second["senses"]) - 2 if expected[card] == FOUND else 0
        assert len(registry["cards"][CARD["card_id"]]) == 2 + new


@pytest.mark.parametrize(
    ("keys", "expected"),
    [
        (("7", "8"), FOUND),
        (("8", "7"), ("source_key_changed",) * 2),
        (("7", ""), OPEN),
        (("", "7"), ("source_key_changed",) * 2),
    ],
)
def test_the_article_number_of_the_source_settles_two_equal_homonyms(
    keys: tuple[str, str], expected: tuple[str, str]
) -> None:
    """Defect class: the source's own article number is ignored, or a missing one counts as proof."""
    plain = CASTLE.format("")
    first = read(A, B, header=CASTLE, others=((plain, AC),), keys=("7", "8"))
    second = read(A, B, D, header=CASTLE, others=((plain, (A, C, E)),), keys=keys)
    assert outcomes(allocate(EMPTY, first), first, second) == expected


def test_equal_text_under_another_article_number_of_the_source_is_held() -> None:
    """Defect class: a second article that prints the same text is taken for the old one against the source's number."""
    first, second = (read(A, B, header=CASTLE, keys=(key,)) for key in ("7", "8"))
    assert outcomes(allocate(EMPTY, first), first, second) == ("source_key_changed",) * 2


def test_an_article_whose_heading_cannot_be_read_leaves_the_others_open() -> None:
    """Defect class: an unreadable article of the same spelling is passed over, though it may be the old one."""
    first = read(A, B, header=CASTLE, keys=("",))
    second = read(A, B, D, header=CASTLE, others=(("ЗАМКИ́, ів, мн.", AC),), keys=("", ""))
    assert [c["head"] for c in second["identity"]["dictionary"]["printed"]["candidates"]] == ["за́мок", None]
    assert outcomes(allocate(EMPTY, first), first, second) == OPEN


def test_an_article_that_the_store_serves_twice_stays_known_while_nothing_changes() -> None:
    """Defect class: a doubled row makes every later build of an unchanged dictionary lose its numbers."""
    first = read(A, B, header=CASTLE, others=((CASTLE.format(""), AB),), keys=("7", "7"))
    assert outcomes(allocate(EMPTY, first), first, copy.deepcopy(first)) == FOUND


def test_another_part_of_one_article_is_held() -> None:
    """Defect class: a card made from sense 1 of an article follows its text into the card made from sense 2."""
    first, second = read(A, B), read(A, B)
    first["identity"]["dictionary"]["partition"] = "article:s1"
    second["identity"]["dictionary"]["partition"] = "article:s2"
    assert outcomes(allocate(EMPTY, first), first, second) == ("partition_changed",) * 2


def test_a_new_submeaning_waits_for_the_number_of_its_parent() -> None:
    """Defect class: a submeaning gets a number while nobody knows which meaning it belongs to."""
    record = read(A, B, f"// {D}", B)
    sense_identity.attach(allocate(EMPTY, record), record)
    reasons = [sense["lasting"]["reason"] for sense in record["senses"]]
    assert reasons == [None, "two_candidates", "parent_held", "two_candidates"]


def test_evidence_of_an_article_is_read_from_the_store_text() -> None:
    """Defect class: two articles of one headword look like one, or a part of an article counts as its homonym."""
    card = homonyms((CASTLE, AB), (CASTLE, AC), (LOCK, (D,)), own=1)
    printed = card["identity"]["dictionary"]["printed"]
    assert [(c["head"], c["homonym"], c["header"]) for c in printed["candidates"]] == [
        ("за́мок", 1, "ЗА́МОК, мка, ч."),
        ("за́мок", 2, "ЗА́МОК, мка, ч."),
        ("замо́к", 3, "ЗАМО́К, мка, ч."),
    ]
    assert printed["own"] == 1 and len({c["sha256"] for c in printed["candidates"]}) == 3


@pytest.mark.parametrize("sole", [False, True])
def test_an_article_named_by_another_label_is_counted_once(sole: bool) -> None:
    """Defect class: a decision names our article «¹», the parser «ЗА́МОК¹», and the article competes with itself."""
    articles = [(CASTLE.format("¹"), AB)] + ([] if sole else [(LOCK.format("²"), AC)])
    text = "замок " + " ".join(f"{head} {numbered(texts)}" for head, texts in articles) + " Джерело: СУМ-20"
    source = {"table": "sum20_mirror_articles", "id": 1, "headword": "замок", "article_text": text}

    class Readers:
        sum20_official = sum20_mirror = vts = staticmethod(lambda _spelling: [source])

    for label in ("¹", "ЗА́МОК¹"):
        part = dic.explicit_partition(source, "замок", label)
        assert part is not None
        printed = compiler.printed_article(Readers(), "замок", source, part, [])
        assert printed["own"] == 0 and [c["homonym"] for c in printed["candidates"]] == [1, 2][: len(articles)]


def test_two_meanings_with_one_text_get_their_own_numbers_by_decision() -> None:
    """Defect class: a repeated definition can never be numbered, or its two numbers change places later."""
    first = allocate(EMPTY, TWICE)
    sense_identity.attach(first, record := copy.deepcopy(TWICE))
    assert [s["lasting"]["reason"] for s in record["senses"]] == [None, "two_candidates", "two_candidates"]
    settled = [settle("sense_add", [], TWICE, place) for place in ("s2", "s3")]
    registry = allocate(EMPTY, TWICE, *settled)
    places = {row["readings"][-1]["number"]: row["sense_id"] for row in registry["cards"][CARD["card_id"]]}
    assert outcomes(registry, TWICE, TWICE) == tuple(f"s{n}" for n in sorted(places, key=lambda n: places[n]))
    # The article changed: its printed numbers prove nothing now, until a reader assigns both places again.
    ids = [int(places[n][3:]) for n in ("2", "3")]
    held = sense_identity.compare(registry, registry["cards"][CARD["card_id"]], sense_identity.meanings(TWICE_CHANGED))[
        0
    ]
    assert [reason for _, reason in held] == ["beside_a_held_meaning", None, "two_candidates", "two_candidates"]
    again = [settle("sense_rebind", [n], TWICE_CHANGED, place) for n, place in zip(ids, ("s4", "s3"), strict=True)]
    after = allocate(registry, TWICE_CHANGED, *again)
    found = {row["sense_id"]: row["readings"][-1]["number"] for row in after["cards"][CARD["card_id"]]}
    assert (found[ws(ids[0])], found[ws(ids[1])]) == ("4", "3") and len(found) == 4


def test_one_meaning_shown_at_two_places_is_held() -> None:
    """Defect class: a second reference to the same partner meaning comes in, and both places get one number."""
    first, second = read(A, B), read(A, B)
    second["senses"].insert(0, {**second["senses"][1], "sense_id": "s1:s2"})
    after = allocate(allocate(EMPTY, first), second)
    assert outcomes(after, first, second) == ("s1", "two_candidates")
    sense_identity.attach(after, second)
    assert [s["lasting"]["sense_id"] for s in second["senses"]] == [None, ws(1), None]
    assert len(after["cards"][CARD["card_id"]]) == 2


def test_a_returning_text_does_not_hide_a_split() -> None:
    """Defect class: a quotation moved to a text that an earlier reading had, and the divided meaning stays."""
    first, second, third = read(A, BOTH, C, D), read(A, BOTH, C, E), read(A, *KEPT, C, E)
    registry = allocate(allocate(EMPTY, first), second, settle("sense_rebind", [4], second, "s4"))
    assert outcomes(registry, first, third) == ("s1", "split_suspected", "s4", "s5")
    after = allocate(registry, third)
    assert outcomes(after, first, third) == ("s1", "split_suspected", "s4", "s5")
    assert len(after["cards"][CARD["card_id"]]) == 4


def test_a_submeaning_stores_its_parent_and_follows_its_merger() -> None:
    """Defect class: the registry does not say which meaning a submeaning belongs to, or a recorded merger of the
    parent cuts it off."""
    registry = allocate(EMPTY, SUB)
    by_number = {r["readings"][-1]["number"]: r for r in registry["cards"][CARD["card_id"]]}
    assert by_number["1.1"]["readings"][-1]["parent_sense_id"] == by_number["1"]["sense_id"]
    assert by_number["1"]["readings"][-1]["parent_sense_id"] is None
    ids = {number: int(row["sense_id"][3:]) for number, row in by_number.items()}
    joined = read(E, f"// {D}")
    merger = settle("sense_merge", [ids["1"], ids["2"]], joined, "s1", into=ws(ids["2"]))
    after = allocate(registry, joined, merger)
    reference = {"card_id": CARD["card_id"], "lasting_id": ws(ids["1.1"])}
    assert sense_identity.resolve(after, joined, reference)["sense_id"] == "s1.1"
    with pytest.raises(Refusal, match="sense_parent_without_number"):
        allocate(
            registry,
            joined,
            settle("sense_rebind", [ids["1.1"]], joined, "s1.1"),
        )


def test_a_submeaning_without_a_listed_parent_moves_only_with_an_unchanged_article() -> None:
    """Defect class: a card that shows only the submeaning takes an unknown parent for the same parent."""
    first, moved, changed = read(A, f"// {D}"), read(A, f"// {D}", row=9), read(E, f"// {D}")
    raised = read(D)
    for record in (first, moved, changed):
        del record["senses"][0]
    registry = allocate(EMPTY, first)
    assert outcomes(registry, first, moved) == ("s1.1",)
    assert outcomes(registry, first, changed) == ("parent_unknown",)
    assert outcomes(registry, first, raised) == ("parent_changed",)


def test_a_text_that_differs_in_one_mark_is_another_text() -> None:
    """Defect class: the text rule removes more than layout, so a changed meaning counts as the same."""
    registry = allocate(EMPTY, THREE)
    for other in (B.replace("о", "о́", 1), B.lower(), B.replace(",", ""), B.replace(".", " 2.")):
        assert outcomes(registry, THREE, read(A, other, C))[1] != "s2", other


def test_same_spelling_and_text_on_two_cards_stay_apart() -> None:
    """Defect class: a homonym with the same definition text takes over the other card's number or reference."""
    first, other = read(A, B), read(A, B, card_id="wc_000000000002")
    counter = iter(range(1, 9))
    registry = sense_identity.update(EMPTY, [first, other], choose=lambda: ws(next(counter)))
    assert [row["sense_id"] for row in registry["cards"][other["card_id"]]] == [ws(3), ws(4)]
    old = {"card_id": first["card_id"], "sense_id": "s1", "definition_sha256": text_sha256(A)}
    assert sense_identity.resolve(registry, first, old)["lasting_id"] == ws(1)
    assert sense_identity.resolve(registry, other, old)["reason"] == "other_card"
    foreign = {"card_id": first["card_id"], "lasting_id": ws(3)}
    assert sense_identity.resolve(registry, first, foreign)["reason"] == "lasting_id_unknown"
    bare = {"card_id": first["card_id"], "sense_id": "s1"}
    assert sense_identity.resolve(registry, first, bare)["reason"] == "definition_hash_missing"


def test_text_that_returns_after_a_recorded_change_is_held() -> None:
    """Defect class: an old text that is printed again gets a second number, so old references have two targets."""
    second = read(A, D)
    registry = allocate(allocate(EMPTY, read(A, B)), second, settle("sense_rebind", [2], second, "s2"))
    third = read(A, D, B)
    after = allocate(registry, third)
    sense_identity.attach(after, third)
    assert [s["lasting"]["reason"] for s in third["senses"]] == [None, None, "text_of_an_earlier_reading"]
    assert len(after["cards"][CARD["card_id"]]) == 2


def test_decision_without_proof_or_on_another_meaning_is_refused() -> None:
    """Defect class: a decision without evidence, or one that takes a living meaning's place, rewrites the registry,
    or a refused batch leaves half of its cards behind."""
    registry, second = allocate(EMPTY, read(A, B)), read(A, D)
    before = canonical(registry)
    place = settle("sense_rebind", [2], second, "s2")
    twice = settle("sense_split", [2], second, "s2")
    wrong = {
        "sense_decision_malformed": {**place, "evidence": ""},
        "sense_decision_takes_another_meaning": settle("sense_rebind", [2], second, "s1"),
        "sense_decision_does_not_fit_reading": {**twice, "to": twice["to"] * 2},
        "sense_decision_does_not_fit": {**place, "to": [*place["to"], {"definition_sha256": "0", "locator": "0"}]},
        "sense_decision_not_active": settle("sense_rebind", [7], second, "s2"),
        "sense_decision_for_unread_card": {**place, "card_id": "wc_000000000002"},
    }
    for reason, decision in wrong.items():
        with pytest.raises(Refusal, match=reason):
            sense_identity.update(registry, [read(C, card_id="wc_000000000003"), second], [decision])
    assert canonical(registry) == before
    with pytest.raises(Refusal, match="sense_id_reused"):
        sense_identity.update(EMPTY, [second], choose=lambda: ws(1))
    with pytest.raises(Refusal, match="sense_id_reused"):
        sense_identity.update(EMPTY, [read(A)], choose=lambda: ws(1), occupied={ws(1)})


@pytest.mark.parametrize(
    "damage",
    [
        {"state": "active", "split_into": [ws(2), ws(3)]},
        {"state": "split", "split_into": [ws(2), ws(2)]},
        {"state": "split", "merged_into": ws(2)},
        {"state": "redirected", "split_into": [ws(2)]},
        {"state": "redirected", "merged_into": ws(9)},
        {"state": "redirected", "merged_into": ws(1)},
        {"state": "split", "split_into": [ws(1), ws(2)]},
        {"readings": "text"},
        {"readings": [{"article": "0" * 16, "parent_sense_id": None}]},
        {"parent": ws(9)},
    ],
)
def test_registry_with_an_impossible_history_is_refused(damage: dict[str, Any]) -> None:
    """Defect class: a hand-edited row sends old references to a wrong or missing successor, or to none."""
    registry = allocate(EMPTY, THREE)
    sense_identity.check(registry)
    row = registry["cards"][CARD["card_id"]][0]
    row |= {"readings": [{**row["readings"][0], "parent_sense_id": damage["parent"]}]} if "parent" in damage else damage
    with pytest.raises(Refusal, match=r"sense_lineage|sense_row_malformed|sense_parent_unknown"):
        sense_identity.check(registry)
    circle = allocate(EMPTY, THREE)
    for row, target in zip(circle["cards"][CARD["card_id"]], (2, 1), strict=False):
        row |= {"state": "redirected", "merged_into": ws(target)}
    with pytest.raises(Refusal, match="sense_lineage"):
        sense_identity.check(circle)
    with pytest.raises(Refusal, match="sense_registry_schema"):
        sense_identity.check({**EMPTY, "events": {}})


def command(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, cards: list[dict[str, Any]], *extra: str) -> int:
    monkeypatch.setattr(compiler, "ROOT", tmp_path)
    (tmp_path / sense_identity.IDENTITY_DIR).mkdir(parents=True, exist_ok=True)
    waiting = [{"card_id": "wc_000000000009"}]
    for name, rows in (("cards", cards), ("waiting", waiting)):
        (tmp_path / f"{name}.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    return sense_identity.main(["--build", str(tmp_path), *extra])


def test_command_numbers_the_finished_cards_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Defect class: the command numbers a waiting card, writes without being told, or gives new numbers again."""
    cards = [{**read(A, B, card_id=f"wc_00000000000{i}"), "headword": "бачити"} for i in (1, 2, 9)]
    registry = tmp_path / sense_identity.REGISTRY
    assert command(tmp_path, monkeypatch, cards) == 0 and not registry.exists()
    assert command(tmp_path, monkeypatch, cards, "--write") == 0
    first = registry.read_bytes()
    loaded = sense_identity.load(tmp_path)
    assert loaded is not None and list(loaded["cards"]) == ["wc_000000000001", "wc_000000000002"]
    capsys.readouterr()
    assert command(tmp_path, monkeypatch, cards, "--write") == 0
    assert registry.read_bytes() == first and json.loads(capsys.readouterr().out)["new_numbers"] == 0
    assert command(tmp_path, monkeypatch, cards, "--card", "wc_000000000009") == 2
    assert "card_not_finished" in capsys.readouterr().err


@pytest.mark.parametrize("decisions_text", ["{", '{"kind": "sense_split"}', '[{"from": []}]'])
def test_command_refuses_a_malformed_decisions_file(
    decisions_text: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Defect class: a mistyped decisions file ends in a traceback instead of the documented refusal."""
    decided = tmp_path / "decisions.json"
    decided.write_text(decisions_text)
    assert command(tmp_path, monkeypatch, [read(A)], "--decisions", str(decided)) == 2
    assert "refused: input_malformed" in capsys.readouterr().err


def test_both_compile_paths_attach_the_number(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Defect class: the pilot compile or the course build writes meanings without `lasting`, or reads a damaged
    registry as an empty one."""
    bare = copy.deepcopy(CARD)
    registry = allocate(EMPTY, bare)
    numbers = [row["sense_id"] for row in registry["cards"][CARD["card_id"]]]

    class Readers:
        entry_forms = staticmethod(lambda _entry: [])
        pins = staticmethod(dict)

    monkeypatch.setattr(compiler, "AuxForms", lambda _readers: None)
    monkeypatch.setattr(compiler, "compile_card", lambda *_args, **_kw: copy.deepcopy(bare))
    pilot = {**compiler.load_json(compiler.ROOT, compiler.PILOT), "word_ids": [CARD["word_id"]], "homonym_cards": {}}
    load_json = compiler.load_json
    monkeypatch.setattr(
        compiler, "load_json", lambda root, rel: pilot if rel == compiler.PILOT else load_json(root, rel)
    )
    with monkeypatch.context() as patched:
        patched.setattr(sense_identity, "load", lambda _root: registry)
        records, _receipt = compiler.compile_pilot(compiler.ROOT, Readers())
    assert sorted(s["lasting"]["sense_id"] for s in records[0]["senses"]) == numbers

    row = {"card_id": CARD["card_id"], "word": CARD["headword"], "pos": "verb", "entry": 18381, "kind": "word"}
    words = tmp_path / "words.json"
    words.write_text(
        json.dumps({"schema": "a1-v9-words.v1", "rows": [{**row, "lesson": 25, "word_id": CARD["word_id"]}]})
    )
    options: dict[str, Any] = {"words_path": words, "decisions_dir": tmp_path / "none"}
    options["compile_fn"] = lambda *_args, **_kw: copy.deepcopy(bare)

    load = sense_identity.load
    monkeypatch.setattr(sense_identity, "load", lambda _root: load(tmp_path))

    def built() -> list[dict[str, Any]]:
        build.build_course(compiler.ROOT, Readers(), tmp_path / "out", **options)
        (card,) = [json.loads(line) for line in (tmp_path / "out/cards.jsonl").read_text().splitlines()]
        return [sense["lasting"] for sense in card["senses"]]

    assert {lasting["reason"] for lasting in built()} == {"registry_missing"}
    stored = tmp_path / sense_identity.REGISTRY
    stored.parent.mkdir(parents=True)
    sense_identity.save(tmp_path, EMPTY)
    assert {lasting["reason"] for lasting in built()} == {"not_allocated"}
    sense_identity.save(tmp_path, registry)
    assert built() == [s["lasting"] for s in records[0]["senses"]]
    stored.write_text("{")
    with pytest.raises(Refusal, match="sense_registry_malformed"):
        built()


def test_certify_refuses_a_meaning_without_number_and_reason() -> None:
    """Defect class: the certifier passes a record whose meaning lost both its number and its reason."""
    record = copy.deepcopy(CARD)
    sense_identity.attach(EMPTY, record)
    record["senses"][0]["lasting"]["reason"] = None
    with pytest.raises(Refusal, match="sense_without_number_or_reason"):
        certify.check_record(record, {record["word_id"]: record["card_id"]}, None, {})
