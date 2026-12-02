"""Tests for the W5 word-card parity harness (scripts/atlas/word_card_parity.py)."""

from __future__ import annotations

import copy

from scripts.atlas import word_card_parity as parity
from scripts.atlas import word_card_resolver as resolver

A = "\u0301"


def _make_card(
    card_id: str,
    *,
    build_id: str = "test-build@sha256:" + "a" * 64,
    spelling: str = "ручка",
    pos: str = "noun",
    gender: str | None = "f",
    aspect: str | None = None,
    stress: str | None = f"ру{A}чка",
    cefr: str | None = "A1",
    paradigm: dict[str, list[str]] | None = None,
) -> dict:
    assertions = []

    def add(field: str, value, norm: str, source_id: str, locator: str):
        aid = resolver.aid(
            source_id, f"{source_id}@snap", locator, {"kind": "card", "id": card_id}, field, norm, "v1",
        )
        assertions.append({
            "assertion_id": aid,
            "subject": {"kind": "card", "id": card_id},
            "field": field,
            "value": value,
            "value_norm": norm,
            "source_id": source_id,
            "snapshot_id": f"{source_id}@snap",
            "locator": locator,
            "extraction_version": "v1",
            "status": "active",
            "tier": 1,
            "independence_group": f"G-{source_id.upper()}",
            "confidence": "high",
            "mapping": {"confidence": "high", "basis": "entry"},
            "review": {"status": "unreviewed"},
        })

    add("spelling", spelling, spelling, "vesum", "vesum:entry:1 [lemma]")
    add("pos", pos, pos, "vesum", "vesum:entry:1 [pos]")
    if gender is not None:
        add("gender", [gender], gender, "vesum", "vesum:entry:1 [tags]")
    if aspect is not None:
        add("aspect", aspect, aspect, "vesum", "vesum:entry:1 [tags]")
    if stress is not None:
        add("stress", stress, stress, "ulif", "ulif:ulif_dictua_entries:id:1 [canonical_headword]")
    if cefr is not None:
        add("cefr", cefr, cefr, "puls", "puls:puls_cefr:id:1 [level]")
    for slot, forms in (paradigm or {"v_naz.s": [spelling]}).items():
        add("paradigm", {"slot": slot, "forms": forms}, f"{slot}=" + "|".join(forms),
            "vesum", f"vesum:entry:1 [slot {slot}]")

    card = {
        "card_id": card_id,
        "card_kind": "lexeme",
        "key_at_creation": {"spelling": spelling, "pos": pos},
        "assertions": assertions,
        "fields": {},
        "senses": [],
        "links": [],
        "build": {"build_id": build_id},
    }
    resolver._recompute(card)
    return card


def test_parity_reports_every_planted_code_filled_field_difference():
    """Defect class: a code-filled field differs from the recovered card without being reported."""
    card_id = "wc_testcard0001"
    membership = [{"slice": "slice3", "card_id": card_id, "vesum_entry_id": 1, "word_id": "W-001",
                   "status": "matched", "reason": "same_card_id_and_vesum_entry"}]
    base = _make_card(
        card_id, spelling="дати", pos="verb", gender=None, aspect="perf",
        stress=f"да{A}ти", cefr="A1", paradigm={"inf": ["дати"], "impers": ["дано"]},
    )
    rows, diffs = parity.compare(membership, {card_id: base}, {card_id: copy.deepcopy(base)})
    assert rows == [membership[0] | {"field_status": "compared"}]
    assert diffs == []

    mutations = {
        "spelling": _make_card(card_id, spelling="давати", pos="verb", gender=None, aspect="perf",
                               stress=f"да{A}ти", cefr="A1", paradigm={"inf": ["дати"], "impers": ["дано"]}),
        "pos": _make_card(card_id, spelling="дати", pos="noun", gender=None, aspect="perf",
                          stress=f"да{A}ти", cefr="A1", paradigm={"inf": ["дати"], "impers": ["дано"]}),
        "gender": _make_card(card_id, spelling="дати", pos="verb", gender="m", aspect="perf",
                             stress=f"да{A}ти", cefr="A1", paradigm={"inf": ["дати"], "impers": ["дано"]}),
        "aspect": _make_card(card_id, spelling="дати", pos="verb", gender=None, aspect="imperf",
                             stress=f"да{A}ти", cefr="A1", paradigm={"inf": ["дати"], "impers": ["дано"]}),
        "paradigm": _make_card(card_id, spelling="дати", pos="verb", gender=None, aspect="perf",
                               stress=f"да{A}ти", cefr="A1", paradigm={"inf": ["дати"]}),
        "stress": _make_card(card_id, spelling="дати", pos="verb", gender=None, aspect="perf",
                             stress=None, cefr="A1", paradigm={"inf": ["дати"], "impers": ["дано"]}),
        "cefr": _make_card(card_id, spelling="дати", pos="verb", gender=None, aspect="perf",
                           stress=f"да{A}ти", cefr=None, paradigm={"inf": ["дати"], "impers": ["дано"]}),
    }
    assert tuple(mutations) == parity.FIELDS
    for field, mutated in mutations.items():
        _, found = parity.compare(membership, {card_id: base}, {card_id: mutated})
        assert len(found) == 1 and found[0]["field"] == field and found[0]["card_id"] == card_id
        assert found[0]["old"] != found[0]["new"]
