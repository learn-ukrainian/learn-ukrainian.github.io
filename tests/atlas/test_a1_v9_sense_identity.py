"""The lasting `ws_` number of a meaning across two dictionary readings (#15282; no live stores).

Every definition text is one that the committed card wc_ypzn1h33by3s already quotes from its dictionary.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

import pytest

from scripts.atlas.a1_v9 import build, certify, compiler, decisions, sense_identity
from scripts.atlas.a1_v9 import dictionary as dic
from scripts.atlas.a1_v9.sources import Refusal, canonical, text_sha256

COMMITTED = [json.loads(line) for line in (compiler.ROOT / compiler.RECORDS).read_text().split("\n") if line]
CARD = next(record for record in COMMITTED if record["card_id"] == "wc_ypzn1h33by3s")
A, B, C, D, E = (CARD["senses"][i]["definition"] for i in (0, 1, 3, 4, 5))
EMPTY: dict[str, Any] = {"schema_version": sense_identity.SCHEMA, "cards": {}, "events": []}
HOMONYM = {"partition": "БА́ЧИТИ¹"}
HEADS = ("АРТИ́КУЛ", "АРТИКУ́Л", "АРТИ́КУЛ")


def printed(homonym: int | None = None, articles: int = 1, head: str = "ба́чити") -> dict[str, Any]:
    return {"head": head, "homonym": homonym, "articles": articles}


def read(*texts: str, card_id: str = CARD["card_id"], row: int = 5703, **place: Any) -> dict[str, Any]:
    """One card compiled from an article that numbers `texts` 1, 2, 3 …, through the real parser."""
    body = " ".join(f"{number}. {text}" for number, text in enumerate(texts, 1))
    text = f"бачити БА́ЧИТИ, чу, чиш, недок. {body} Джерело: СУМ-20"
    source = {"table": "sum20_mirror_articles", "id": row, "headword": "бачити", "article_text": text}
    source["sha256"] = text_sha256(text)
    (part,) = dic.partitions(source, "бачити")
    block = dic.senses(source, part)
    assert [sense["definition"] for sense in block["senses"]] == list(texts)
    identity = {key: block[key] for key in ("source", "id", "sha256", "partition")} | {"printed": printed()} | place
    return {"card_id": card_id, "identity": {"dictionary": identity}, "senses": block["senses"]}


def allocate(registry: dict[str, Any], record: dict[str, Any], *settled: dict[str, Any]) -> dict[str, Any]:
    """`update` with counted instead of random numbers, so that two runs can be compared byte for byte."""
    counter = iter(range(sum(map(len, registry["cards"].values())) + 1, 100))
    return sense_identity.update(registry, record, settled, choose=lambda: f"ws_{next(counter):012d}")


def ws(number: int) -> str:
    return f"ws_{number:012d}"


def settle(kind: str, sources: list[str], record: dict[str, Any], *texts: str, **extra: Any) -> dict[str, Any]:
    units = [u for u in sense_identity.meanings(record) if u["definition_sha256"] in map(text_sha256, texts)]
    return {"kind": kind, "from": sources, "to": units, "evidence": "e", "decided_by": "d", **extra}


SPLIT, MERGED = read(A, D, E, C), read(A, D)
# case: second reading, recorded decisions, then what became of the references to A, B and C (local ID or reason).
CASES: dict[str, tuple[dict[str, Any], list[dict[str, Any]], tuple[str, str, str]]] = {
    "same": (read(A, B, C), [], ("s1", "s2", "s3")),
    "inserted": (read(D, A, B, C), [], ("s2", "s3", "s4")),
    "reordered": (read(C, A, B), [], ("s2", "s3", "s1")),
    "removed": (read(A, C), [], ("s1", "text_gone", "s2")),
    "changed text": (read(A, D, C), [], ("s1", "changed_or_split", "s3")),
    "changed text, recorded": (
        read(A, D, C),
        [settle("sense_rebind", [ws(2)], read(A, D, C), D)],
        ("s1", "s2", "s3"),
    ),
    "split": (SPLIT, [], ("s1", "changed_or_split", "s4")),
    "split, recorded": (SPLIT, [settle("sense_split", [ws(2)], SPLIT, D, E)], ("s1", "sense_split", "s4")),
    "merged": (MERGED, [], ("s1", "changed_or_split", "changed_or_split")),
    "merged, recorded": (
        MERGED,
        [settle("sense_merge", [ws(2), ws(3)], MERGED, D, into=ws(2))],
        ("s1", "s2", "s2"),
    ),
    "one text twice": (read(A, B, B, D, C), [], ("s1", "two_candidates", "s5")),
    "moved row": (read(A, B, C, row=9), [], ("s1", "s2", "s3")),
    "moved row, changed neighbour": (read(A, D, C, row=9), [], ("s1", "changed_or_split", "s3")),
    "same article, new unnumbered homonym": (read(A, B, C, printed=printed(articles=2)), [], ("s1", "s2", "s3")),
    "homonym on the old row, unnumbered": (
        read(A, B, C, D, printed=printed(articles=2)),
        [],
        ("homonym_unnumbered",) * 3,
    ),
    "homonym on the old row, numbered": (
        read(A, B, C, D, printed=printed(homonym=2, articles=2)),
        [],
        ("homonym_number_changed",) * 3,
    ),
    "other stress on the old row": (
        read(A, B, C, D, printed=printed(head="бачити")),
        [],
        ("headword_changed",) * 3,
    ),
    "changed partition": (read(A, B, C, D, **HOMONYM), [], ("partition_changed",) * 3),
    "other dictionary": (read(A, B, C, D, source="slovnyk_me_entries"), [], ("dictionary_changed",) * 3),
}


@pytest.mark.parametrize("case", CASES)
def test_references_across_two_readings(case: str) -> None:
    """Defect class: a lesson, example or translation follows a printed number to another meaning, or a change
    that proves nothing moves it silently. Both readings are built twice with the same bytes."""
    second, settled, expected = CASES[case]
    first = read(A, B, C)
    built = []
    for _ in range(2):
        registry = allocate(EMPTY, first)
        after = allocate(registry, second, *settled)
        assert allocate(after, second) == after, "a second run on the same reading must add nothing"
        records = copy.deepcopy([first, second])
        for state, record in zip((registry, after), records, strict=True):
            sense_identity.attach(state, record)
        built.append(canonical([registry, after, records]))
        # Nothing that was recorded is lost, and no number changes its owner.
        for old, new in zip(registry["cards"][CARD["card_id"]], after["cards"][CARD["card_id"]], strict=False):
            assert new["sense_id"] == old["sense_id"] and new["readings"][:1] == old["readings"]
        assert after["events"][:3] == registry["events"]
        # A new number is given only when every known meaning was found, or for a recorded split.
        minted = len(after["cards"][CARD["card_id"]]) - 3
        assert minted == {"inserted": 1, "split, recorded": 2}.get(case, 0)
    assert built[0] == built[1]

    card = {"card_id": CARD["card_id"]}
    references = {
        "lesson": {**card, "lasting_id": ws(1)},
        "example": {**card, "sense_id": "s2", "definition_sha256": text_sha256(B)},
        "translation": {**card, "lasting_id": ws(3), "definition_sha256": text_sha256(C)},
    }
    results = [sense_identity.resolve(after, second, reference) for reference in references.values()]
    assert tuple(result["sense_id"] or result["reason"] for result in results) == expected


def test_same_spelling_and_text_on_two_cards_stay_apart() -> None:
    """Defect class: a homonym with the same definition text takes over the other card's number or reference."""
    first, other = read(A, B), read(A, B, card_id="wc_000000000002", **HOMONYM)
    registry = allocate(allocate(EMPTY, first), other)
    assert [row["sense_id"] for row in registry["cards"][other["card_id"]]] == [ws(3), ws(4)]
    old = {"card_id": first["card_id"], "sense_id": "s1", "definition_sha256": text_sha256(A)}
    assert sense_identity.resolve(registry, first, old)["lasting_id"] == ws(1)
    assert sense_identity.resolve(registry, other, old)["reason"] == "other_card"
    foreign = {"card_id": first["card_id"], "lasting_id": ws(3)}
    assert sense_identity.resolve(registry, first, foreign)["reason"] == "lasting_id_unknown"
    bare = {"card_id": first["card_id"], "sense_id": "s1"}
    assert sense_identity.resolve(registry, first, bare)["reason"] == "definition_hash_missing"


def test_printed_article_reads_headword_and_homonym_number_from_the_store_text() -> None:
    """Defect class: two articles of one headword look like one, or another stress counts as the same headword."""

    def row(table: str, number: int, headword: str, text: str) -> dict[str, Any]:
        return {"table": table, "id": number, "headword": headword, "article_text": text}

    numbered = row(
        "sum20_mirror_articles",
        1,
        "коса",
        f"коса КОСА́¹, и́, ж. 1. {A} КОСА́², и́, ж. 1. {B} КО́СА, и, ж. {C} Джерело: СУМ-20",
    )
    official = [row("sum20_articles", n, "АРТИКУЛ", f"{head} , а, ч. 1 . {A}") for n, head in enumerate(HEADS, 2)]

    class Readers:
        sum20_official = staticmethod(lambda _key: official)
        sum20_mirror = staticmethod(lambda _key: [numbered])
        vts = staticmethod(lambda _key: [])

    def read_all(source: dict[str, Any], spelling: str) -> list[tuple[Any, ...]]:
        parts = dic.partitions(source, spelling)
        return [tuple(compiler.printed_article(Readers(), spelling, source, part).values()) for part in parts]

    assert read_all(numbered, "коса") == [("коса́", 1, 2), ("коса́", 2, 2), ("ко́са", None, 1)]
    assert [read_all(source, "артикул") for source in official] == [
        [("арти́кул", None, 2)],
        [("артику́л", None, 1)],
        [("арти́кул", None, 2)],
    ]


def test_text_that_returns_after_a_recorded_change_is_held() -> None:
    """Defect class: an old text that is printed again gets a second number, so old references have two targets."""
    second = read(A, D)
    registry = allocate(allocate(EMPTY, read(A, B)), second, settle("sense_rebind", [ws(2)], second, D))
    third = read(A, D, B)
    after = allocate(registry, third)
    sense_identity.attach(after, third)
    assert [s["lasting"]["reason"] for s in third["senses"]] == [None, None, "text_of_an_earlier_reading"]
    assert len(after["cards"][CARD["card_id"]]) == 2


def test_decision_without_proof_or_on_another_meaning_is_refused() -> None:
    """Defect class: a decision without evidence, or one that takes a living meaning's text, rewrites the registry."""
    registry, second = allocate(EMPTY, read(A, B)), read(A, D)
    with pytest.raises(Refusal, match="sense_decision_malformed"):
        allocate(registry, second, settle("sense_rebind", [ws(2)], second, D, evidence=""))
    with pytest.raises(Refusal, match="sense_decision_takes_another_meaning"):
        allocate(registry, second, settle("sense_rebind", [ws(2)], second, A))
    twice = settle("sense_split", [ws(2)], second, D)
    with pytest.raises(Refusal, match="sense_decision_repeats_a_text"):
        allocate(registry, second, {**twice, "to": twice["to"] * 2})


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
    ],
)
def test_registry_with_an_impossible_history_is_refused(damage: dict[str, Any]) -> None:
    """Defect class: a hand-edited row sends old references to a wrong or missing successor, or to none."""
    registry = allocate(EMPTY, read(A, B, C))
    sense_identity.check(registry)
    registry["cards"][CARD["card_id"]][0] |= damage
    with pytest.raises(Refusal, match=r"sense_lineage|sense_row_malformed"):
        sense_identity.check(registry)
    with pytest.raises(Refusal, match="sense_registry_schema"):
        sense_identity.check({**EMPTY, "events": {}})


@pytest.mark.parametrize("decisions_text", ["{", '{"kind": "sense_split"}', '[{"from": []}]'])
def test_command_refuses_a_malformed_decisions_file(
    decisions_text: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Defect class: a mistyped decisions file ends in a traceback instead of the documented refusal."""
    cards, decided = tmp_path / "cards.jsonl", tmp_path / "decisions.json"
    cards.write_text(json.dumps(CARD))
    decided.write_text(decisions_text)
    arguments = ["--cards", str(cards), "--card", CARD["card_id"], "--decisions", str(decided)]
    assert sense_identity.main(arguments) == 2
    assert "refused: input_malformed" in capsys.readouterr().err


def decide(record: dict[str, Any], text: str, printed: str) -> tuple[dict[str, Any], str | None]:
    record = copy.deepcopy(record)
    link = decisions.meaning_form_link(record["identity"])
    actors = {
        "picked_by": {"model": "claude-opus-5-5", "family": "anthropic", "task": "t1"},
        "approved_by": {"model": "gpt-6.2-sol", "family": "openai", "task": "t2"},
    }
    decision = {"entry": 18381, "meaning_form_link_sha256": link, "sense_id": printed, **actors}
    decision["definition_sha256"] = text_sha256(text)
    outcome = decisions.apply_decision(record, decision, object(), set())
    return outcome, record["views"]["a1"]["sense_id"]


def test_decision_follows_its_text_and_never_its_number() -> None:
    """Defect class: an outdated decision approves whatever meaning now carries its printed number."""
    record = copy.deepcopy(CARD)
    first, second = record["senses"][:2]
    first["sense_id"], second["sense_id"] = second["sense_id"], first["sense_id"]
    outcome, chosen = decide(record, B, "s2")
    assert outcome["sense_approved"] and chosen == "s1"
    second["definition"] = D + D
    outcome, chosen = decide(record, B, "s2")
    assert outcome["reasons"] == ["decision_definition_digest_mismatch"] and chosen is None
    first["definition"] = second["definition"] = B
    outcome, chosen = decide(record, B, "s2")
    assert outcome["reasons"] == ["decision_sense_ambiguous"] and chosen is None


def test_every_committed_meaning_has_its_number_or_a_reason() -> None:
    """Defect class: a compiled meaning has neither a number nor a reason, or its place or hash is lost."""
    registry = sense_identity.load(compiler.ROOT)
    assert registry is not None
    for record in COMMITTED:
        fresh = copy.deepcopy(record)
        sense_identity.attach(registry, fresh)
        assert fresh["senses"] == record["senses"], record["card_id"]
        for sense in record["senses"]:
            lasting = sense["lasting"]
            assert bool(lasting["sense_id"]) != bool(lasting["reason"])
            assert all(lasting[key] for key in ("table", "row", "article_sha256", "partition", "head", "locator"))
            assert lasting["definition_sha256"] == text_sha256(sense["definition"])
    assert all(sense["lasting"]["sense_id"] for sense in CARD["senses"])


def test_both_compile_paths_attach_the_number(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Defect class: the pilot compile or the course build writes meanings without `lasting`, or reads a damaged
    registry as an empty one."""
    bare = copy.deepcopy(CARD)
    for sense in bare["senses"]:
        del sense["lasting"]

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
    records, _receipt = compiler.compile_pilot(compiler.ROOT, Readers())
    assert records[0]["senses"] == CARD["senses"]

    row = {"card_id": CARD["card_id"], "word": CARD["headword"], "pos": "verb", "entry": 18381, "kind": "word"}
    words = tmp_path / "words.json"
    words.write_text(
        json.dumps({"schema": "a1-v9-words.v1", "rows": [{**row, "lesson": 25, "word_id": CARD["word_id"]}]})
    )
    options: dict[str, Any] = {"words_path": words, "decisions_dir": tmp_path / "none"}
    options["compile_fn"] = lambda *_args, **_kw: copy.deepcopy(bare)
    build.build_course(compiler.ROOT, Readers(), tmp_path / "out", **options)
    (built,) = [json.loads(line) for line in (tmp_path / "out/cards.jsonl").read_text().splitlines()]
    assert [s["lasting"] for s in built["senses"]] == [s["lasting"] for s in CARD["senses"]]

    damaged = tmp_path / sense_identity.REGISTRY
    damaged.parent.mkdir(parents=True)
    damaged.write_text("{")
    with pytest.raises(Refusal, match="sense_registry_malformed"):
        build.build_course(tmp_path, Readers(), tmp_path / "out", **options)
    damaged.unlink()
    sense_identity.attach(sense_identity.load(tmp_path), bare)
    assert {s["lasting"]["reason"] for s in bare["senses"]} == {"registry_missing"}


def test_certify_refuses_a_meaning_without_number_and_reason() -> None:
    """Defect class: the certifier passes a record whose meaning lost both its number and its reason."""
    record = copy.deepcopy(CARD)
    record["senses"][0]["lasting"]["sense_id"] = None
    with pytest.raises(Refusal, match="sense_without_number_or_reason"):
        certify.check_record(record, {record["word_id"]: record["card_id"]}, None, {})
