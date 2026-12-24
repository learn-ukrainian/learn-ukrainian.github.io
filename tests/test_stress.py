"""Verbs whose present is wrong in ULIF (``verb_overrides``). The trie has the same wrong marks, so it stands in
for ULIF here; VESUM is given with each case."""

from __future__ import annotations

import pytest

from scripts.verification import stress


def _stressed(monkeypatch: pytest.MonkeyPatch, form: str, *analyses: str, lemma: str | None = None) -> list[str]:
    """All readings of ``form``; an analysis is «lemma tags»."""
    rows = [dict(zip(("lemma", "tags"), a.split(), strict=True)) for a in analyses]
    rows = [{**row, "pos": row["tags"].split(":")[0]} for row in rows]
    monkeypatch.setattr(stress, "_vesum_lookup", lambda word: rows if word == form.lower() else [])
    result = stress.verify_stress(form, lemma=lemma)
    assert result["status"] == "ok", result
    return [match["stressed_form"] for match in result["matches"]]


@pytest.mark.parametrize(
    ("right", "analyses"),
    [
        ("висува́ється", ["висуватися verb:rev:imperf:pres:s:3"]),
        ("Засува́ється", ["засуватися verb:rev:imperf:pres:s:3"]),
        ("зава́литься", ["завалитися verb:rev:perf:inf:short", "завалитися verb:rev:perf:futr:s:3"]),
        ("зачи́няться", ["зачинитися verb:rev:perf:futr:p:3", "зачинятися verb:rev:imperf:inf:short"]),
        ("те́рпиться", ["терпітися verb:rev:imperf:pres:s:3"]),
        ("ко́тять", ["котити verb:imperf:pres:p:3"]),
    ],
)
def test_wrong_ulif_present_is_corrected(right: str, analyses: list[str], monkeypatch: pytest.MonkeyPatch) -> None:
    """Defect: the checker repeats a wrong ULIF table («вису́вається», «завали́ться», «котя́ть»)."""
    assert _stressed(monkeypatch, right.replace("\u0301", ""), *analyses) == [right]


@pytest.mark.parametrize(
    ("right", "analysis"),
    [
        ("висува́юся", "висуватися verb:rev:imperf:pres:s:1"),
        ("висува́йся", "висуватися verb:rev:imperf:impr:s:2"),
        ("висува́ючись", "висуваючись advp:rev:imperf"),
        ("псую́ся", "псуватися verb:rev:imperf:pres:s:1"),
        ("псуємо́ся", "псуватися verb:rev:imperf:pres:p:1"),
        ("ви́користалася", "використатися verb:rev:perf:past:f"),
    ],
)
def test_correction_reaches_the_other_forms(right: str, analysis: str, monkeypatch: pytest.MonkeyPatch) -> None:
    """Defect: only the listed person is corrected, and the forms beside it keep the wrong mark."""
    assert _stressed(monkeypatch, right.replace("\u0301", ""), analysis) == [right]


@pytest.mark.parametrize(
    ("right", "analysis", "lemma"),
    [
        ("завалю́ся", "завалитися verb:rev:perf:futr:s:1", None),
        ("криви́тиметься", "кривитися verb:rev:imperf:futr:s:3", None),
        ("зачиня́ться", "зачинятися verb:rev:imperf:inf:short", "зачинятися"),
    ],
)
def test_correction_stays_within_its_forms(
    right: str, analysis: str, lemma: str | None, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Defect: a correction spreads to a form of the verb, or to another verb, whose stress was right."""
    assert _stressed(monkeypatch, right.replace("\u0301", ""), analysis, lemma=lemma) == [right]


def test_corrected_reading_says_so(monkeypatch: pytest.MonkeyPatch) -> None:
    """Defect: a corrected stress passes for a reading of ULIF and is quoted as one."""
    _stressed(monkeypatch, "висувається", "висуватися verb:rev:imperf:pres:s:3")
    result = stress.verify_stress("висувається")
    (match,) = result["matches"]
    assert (match["source"], match["evidence"][0]["corrects"]) == ("override", "ULIF")
    assert "а́єшся" in match["evidence"][0]["source"]
    assert "ULIF has another stress" in stress.stress_call_summary(result)


def test_every_entry_corrects_its_own_form() -> None:
    """Defect: a slip in an entry (the wrong verb, no mark, two marks) makes it correct nothing, without a word."""
    trie = stress._load_trie()
    idle = []
    for lemma, entry in stress._load_override_data()["verb_overrides"].items():
        form, marks = stress._stress_positions_in_marked_string(entry["form"])
        analysis = {"lemma": lemma, "pos": "verb", "tags": "verb:perf:futr:s:2"}
        same_verb = form[:2] == lemma[:2] and form.endswith("ся") == lemma.endswith("ся") and form in trie
        if not (
            same_verb
            and (entry.get("source") or entry.get("inferred"))
            and [stress._corrected_vowel(form, analysis, entry)] == marks
        ):
            idle.append(lemma)
    assert not idle
