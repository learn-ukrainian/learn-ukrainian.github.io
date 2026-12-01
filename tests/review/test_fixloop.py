"""The fix loop (#8430 R2b-A): layers, signal, budgets, closure, the module verdict, terminal transitions."""

from __future__ import annotations

import json
import sqlite3
import threading
from pathlib import Path
from typing import Any

import pytest
import yaml
from lu_machinery.review import findings_db as db  # the subject fixloop.py runs the installed release
from lu_machinery.review import second_seat

from scripts.build.fresh import plan_manifest as pm
from scripts.curriculum.evidence import lock as lock_module
from scripts.review import fixloop
from scripts.review import record as record_module
from tests.review.test_record import ITEM, LEVEL, PROSE, SLUG, World, _run_together, finding, unsupported

pytestmark = [pytest.mark.reads_content, pytest.mark.usefixtures("without_disk_sync")]

REAL_PARAMS = db.load_parameters()
PARAMS = {**REAL_PARAMS, "second_seat_divisor": 10**12}  # no lesson of the fixture module is sampled
SAMPLED = {**REAL_PARAMS, "second_seat_divisor": 10}  # the real rule: lesson 3 of the fixture is sampled


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, review_world_template: Path) -> World:
    monkeypatch.setattr(db, "load_parameters", lambda *a, **kw: PARAMS)
    return World(tmp_path, monkeypatch, seed=review_world_template)


# --- layer assignment from provenance ---------------------------------------------------------


def span(
    text: str,
    *,
    tab: str = "urok",
    activity: str | None = None,
    item: int | None = None,
    block: int = 0,
    index: int = 0,
    source: str = "record",
    kind: str | None = "quote",
    side: str | None = None,
    origin: str | None = None,
    key: bool | None = None,
    start: int = 0,
) -> dict[str, Any]:
    return {
        "tab": tab,
        "step": None,
        "activity": activity,
        "item": item,
        "block": block,
        "span": index,
        "start": start,
        "end": start + len(text),
        "source": source,
        "ref": "T-1" if source == "record" else None,
        "role": "record_print" if source == "record" else "narration",
        "text": text,
        "record_kind": kind if source == "record" else None,
        "record_side": side,
        "option_origin": origin,
        "is_key": key,
    }


def provenance(*spans: dict[str, Any]) -> dict[str, Any]:
    return {"provenance_schema": 1, "lesson": {"level": LEVEL, "slug": SLUG, "n": 1}, "spans": list(spans)}


def located(quote: str, **location: Any) -> dict[str, Any]:
    return finding("F-01", locations=[{"tab": location.pop("tab", "urok"), "quote": quote, **location}])


@pytest.mark.parametrize(
    ("kind", "layer"),
    [
        ("word", "word_store"),
        ("quote", "pack"),
    ],
)
def test_a_defective_span_the_engine_printed_from_a_record_is_that_records_layer(kind: str, layer: str) -> None:
    assert fixloop.layer_for_finding(located("alpha"), provenance(span("alpha", kind=kind)), kind="lesson") == layer


def test_writer_prose_is_regenerated() -> None:
    assert (
        fixloop.layer_for_finding(located("alpha"), provenance(span("alpha", source="writer_prose")), kind="lesson")
        == "regenerate_lesson"
    )


def test_the_incorrect_side_of_an_error_record_is_never_blamed() -> None:
    data = provenance(
        span("wrong", tab="vpravy", activity="a1", item=0, kind="error", side="incorrect"),
        span("right", tab="vpravy", activity="a1", item=0, index=1, start=5, kind="error", side="correct"),
    )
    at = {"tab": "vpravy", "activity": "a1", "item": 0}
    assert fixloop.layer_for_finding(located("wrong", **at), data, kind="lesson") == "not_blamed"
    assert (
        fixloop.layer_for_finding(located("right", **at), data, kind="lesson") == "pack"
    )  # the correct side is the pack's


def test_a_typed_distractor_is_never_blamed_but_a_typed_key_is_the_writers() -> None:
    at = {"tab": "vpravy", "activity": "a1", "item": 0}
    distractor = span(
        "opt-a", tab="vpravy", activity="a1", item=0, source="writer_prose", origin="writer_typed", key=False
    )
    typed_key = span(
        "opt-b",
        tab="vpravy",
        activity="a1",
        item=0,
        index=1,
        start=5,
        source="writer_prose",
        origin="writer_typed",
        key=True,
    )
    store_distractor = span(
        "opt-c", tab="vpravy", activity="a1", item=0, index=2, start=10, kind="word", origin="store", key=False
    )
    data = provenance(distractor, typed_key, store_distractor)
    assert fixloop.layer_for_finding(located("opt-a", **at), data, kind="lesson") == "not_blamed"
    assert fixloop.layer_for_finding(located("opt-b", **at), data, kind="lesson") == "regenerate_lesson"
    assert (
        fixloop.layer_for_finding(located("opt-c", **at), data, kind="lesson") == "word_store"
    )  # an engine-made option is the store's


def test_a_span_that_is_not_blamed_never_takes_the_blame_from_one_that_is() -> None:
    data = provenance(
        span("wrong ", kind="error", side="incorrect"), span("prose", index=1, start=6, source="writer_prose")
    )
    both = finding("F-01", locations=[{"tab": "urok", "quote": "wrong"}, {"tab": "urok", "quote": "prose"}])
    assert fixloop.layer_for_finding(both, data, kind="lesson") == "regenerate_lesson"


def test_several_layers_are_mixed_and_a_quote_across_two_spans_implicates_both() -> None:
    data = provenance(span("left ", kind="word"), span("right", index=1, start=5, kind="quote"))
    assert fixloop.layer_for_finding(located("left right"), data, kind="lesson") == "mixed"
    assert fixloop.layer_for_finding(located("left"), data, kind="lesson") == "word_store"


def test_the_quote_is_matched_the_way_the_validator_folds_it() -> None:
    data = provenance(span("сло́во", kind="word"))
    assert fixloop.layer_for_finding(located("слово"), data, kind="lesson") == "word_store"


def test_a_location_names_its_own_unit() -> None:
    data = provenance(
        span("same", tab="vpravy", activity="a1", item=0, kind="error", side="incorrect"),
        span("same", tab="vpravy", activity="a1", item=1, source="writer_prose"),
    )
    assert (
        fixloop.layer_for_finding(located("same", tab="vpravy", activity="a1", item=1), data, kind="lesson")
        == "regenerate_lesson"
    )
    assert (
        fixloop.layer_for_finding(located("same", tab="vpravy", activity="a1", item=0), data, kind="lesson")
        == "not_blamed"
    )
    assert fixloop.layer_for_finding(located("same", tab="urok"), data, kind="lesson") == "unlocated"


def test_findings_that_provenance_cannot_place_are_unlocated_not_guessed() -> None:
    assert fixloop.layer_for_finding(located("nowhere"), provenance(span("alpha")), kind="lesson") == "unlocated"
    assert fixloop.layer_for_finding(located("alpha"), None, kind="lesson") == "unlocated"


@pytest.mark.parametrize(
    ("dimension", "layer"),
    [("plan_defect", "plan"), ("evidence_gap", "pack_builder"), ("engine_or_gate", "engine")],
)
def test_the_dimensions_that_name_their_own_layer(dimension: str, layer: str) -> None:
    assert (
        fixloop.layer_for_finding(
            located(
                "alpha",
            ),
            None,
            kind="lesson",
        )
        == "unlocated"
    )
    assert fixloop.layer_for_finding({**located("alpha"), "dimension": dimension}, None, kind="lesson") == layer


def test_an_absence_finding_is_the_writers_and_a_plan_review_finding_is_the_plans() -> None:
    absence = finding("F-01", locations=[], scope={"tab": "urok"})
    assert fixloop.layer_for_finding(absence, None, kind="lesson") == "regenerate_lesson"
    assert fixloop.layer_for_finding(located("alpha"), None, kind="plan") == "plan"
    assert (
        fixloop.layer_for_finding({**located("alpha"), "dimension": "evidence_gap"}, None, kind="plan")
        == "pack_builder"
    )


def test_a_resolved_finding_has_no_layer() -> None:
    assert (
        fixloop.layer_for_finding({**located("alpha"), "status": "resolved"}, provenance(span("alpha")), kind="lesson")
        is None
    )


def test_provenance_is_validated_against_its_schema(tmp_path: Path) -> None:
    good = provenance(span("alpha"))
    (tmp_path / "lesson-1.provenance.yaml").write_text(yaml.safe_dump(good), encoding="utf-8")
    assert fixloop.load_provenance(tmp_path, 1)["spans"][0]["text"] == "alpha"
    bad = provenance({**span("alpha"), "record_kind": "mystery"})
    (tmp_path / "lesson-2.provenance.yaml").write_text(yaml.safe_dump(bad), encoding="utf-8")
    for n in (2, 3):
        with pytest.raises(fixloop.ProvenanceError):
            fixloop.load_provenance(tmp_path, n)


def test_layers_are_recorded_from_the_real_provenance_and_never_blame_by_design_spans(world: World) -> None:
    world.provenance(
        2,
        [
            span(PROSE, kind="quote"),
            span(ITEM, tab="vpravy", activity="act-1", item=0, kind="error", side="incorrect"),
        ],
    )
    findings = [
        finding("F-01"),
        finding(
            "F-02", dimension="activity", locations=[{"tab": "vpravy", "activity": "act-1", "item": 0, "quote": ITEM}]
        ),
    ]
    world.record(world.make_return(2, findings))
    layers = {row["finding_id"]: row["layer"] for row in world.db_rows("findings")}
    assert layers == {"F-01": "pack", "F-02": "not_blamed"}


# --- the signal, the gate list, the level-wide count ----------------------------------------------------


def test_the_same_dimension_and_sub_dimension_in_two_lessons_is_printed_and_nothing_is_done(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    for n in (1, 2):
        world.record(
            world.make_return(n, [finding("F-01", dimension="language", sub_dimension="calque", severity="MAJOR")])
        )
    world.record(world.make_return(3, [finding("F-01", dimension="language", sub_dimension="stress")]))
    world.record(world.make_return(3, [finding("F-02", dimension="job")]))
    before = _dump_db(world.db)
    conn = db.connect(world.db)
    try:
        report = fixloop.build_report(conn, LEVEL, SLUG, root=world.root, params=PARAMS)
        text = fixloop.render_report(report)
    finally:
        conn.close()
    assert report["signal"] == [{"dimension": "language", "sub_dimension": "calque", "lessons": [1, 2]}]
    assert "SIGNAL (no automatic branch): language/calque in lessons [1, 2]" in text
    assert _dump_db(world.db) == before  # no automatic branch: reading the signal changes nothing
    assert not (world.state_dir / fixloop.MODULE_VERDICT_NAME).exists()


def _dump_db(path: Path) -> dict[str, list]:
    conn = sqlite3.connect(path)
    try:
        return {
            table: conn.execute(f"SELECT * FROM {table}").fetchall()
            for table in ("attempts", "findings", "budgets", "settle_items", "agreement")
        }
    finally:
        conn.close()


def test_a_seeded_lesson_adds_nothing_to_the_signal(world: World) -> None:
    world.record(world.make_return(1, [finding("F-01", dimension="language", sub_dimension="calque")]))
    world.record(
        world.make_return(2, [finding("F-01", dimension="language", sub_dimension="calque")]), seed_id="seed-1"
    )
    conn = db.connect(world.db)
    try:
        assert fixloop.same_dimension_signal(db.module_findings(conn, LEVEL, SLUG)) == []
    finally:
        conn.close()


def test_findings_that_could_be_a_gate_are_listed_when_they_match_the_schemas_pattern() -> None:
    rows = [
        {
            "review_id": "R",
            "attempt_id": "A",
            "finding_id": "F-01",
            "lesson_n": 1,
            "dimension": "job",
            "status": "active",
            "could_be_a_gate": "yes - count the words",
        },
        {
            "review_id": "R",
            "attempt_id": "A",
            "finding_id": "F-02",
            "lesson_n": 1,
            "dimension": "job",
            "status": "active",
            "could_be_a_gate": "no",
        },
        {
            "review_id": "R",
            "attempt_id": "A",
            "finding_id": "F-03",
            "lesson_n": 1,
            "dimension": "job",
            "status": "active",
            "could_be_a_gate": None,
        },
        {
            "review_id": "R",
            "attempt_id": "A",
            "finding_id": "F-04",
            "lesson_n": 2,
            "dimension": "fact",
            "status": "resolved",
            "could_be_a_gate": "yes - old",
        },
        {
            "review_id": "R",
            "attempt_id": "A",
            "finding_id": "F-05",
            "lesson_n": 2,
            "dimension": "fact",
            "status": "persisting",
            "could_be_a_gate": "yes - persists",
        },
        {
            "review_id": "R",
            "attempt_id": "A",
            "finding_id": "F-06",
            "lesson_n": 2,
            "dimension": "fact",
            "status": "active",
            "could_be_a_gate": "yes",
        },
    ]
    listed = fixloop.gate_candidates(rows, PARAMS["gate_candidate_pattern"])
    assert [(item["finding_ref"], item["could_be_a_gate"]) for item in listed] == [
        ("R/A/F-01", "yes - count the words"),
        ("R/A/F-05", "yes - persists"),
    ]


def quoted_unsupported(claim: str, quote: str, **overrides: Any) -> dict[str, Any]:
    return unsupported("F-01", claim=claim, locations=[{"tab": "urok", "quote": quote}], **overrides)


def test_the_same_unsupported_claim_in_three_lessons_goes_to_the_operator(world: World) -> None:
    for n in (1, 2):
        world.record(world.make_return(n, [unsupported("F-01")]))
    conn = db.connect(world.db)
    try:
        [two] = fixloop.unsupported_claim_counts(conn, 3)
        assert two["to_operator"] is False and len(two["lessons"]) == 2
        world.record(world.make_return(3, [unsupported("F-01")]))
        [three] = fixloop.unsupported_claim_counts(conn, 3)
        assert three["to_operator"] is True and len(three["lessons"]) == 3
        report = fixloop.build_report(conn, LEVEL, SLUG, root=world.root, params=PARAMS)
    finally:
        conn.close()
    assert fixloop.REASON_UNSUPPORTED_LESSONS in {item["reason"] for item in report["terminal"]}


def test_one_claim_quoted_differently_in_three_lessons_reaches_the_threshold(world: World) -> None:
    # the claim is what is disputed (here the claim text, no `expected`), not where it was seen
    for n, quote in ((1, PROSE), (2, "lesson prose"), (3, "prose alpha")):
        world.record(world.make_return(n, [quoted_unsupported("The form is a russianism.", quote)]))
    conn = db.connect(world.db)
    try:
        [group] = fixloop.unsupported_claim_counts(conn, 3)
    finally:
        conn.close()
    assert group["to_operator"] is True and len(group["lessons"]) == 3
    assert group["claim"] == "the form is a russianism"


def test_the_disputed_object_is_the_expected_value_when_the_finding_has_one(world: World) -> None:
    # two different claim texts about one disputed object: `expected` (validated against the stored result) is the object
    for n, text in ((1, "Says one thing."), (2, "Says another thing.")):
        world.record(world.make_return(n, [quoted_unsupported(text, PROSE, expected="No results")]))
    conn = db.connect(world.db)
    try:
        [group] = fixloop.unsupported_claim_counts(conn, 3)
    finally:
        conn.close()
    assert group["claim"] == "no results" and len(group["lessons"]) == 2


def test_different_claims_on_identical_quotes_do_not_group(world: World) -> None:
    for n, text in ((1, "The form is a russianism."), (2, "The stress is wrong."), (3, "The case is wrong.")):
        world.record(world.make_return(n, [quoted_unsupported(text, PROSE)]))
    conn = db.connect(world.db)
    try:
        assert fixloop.unsupported_claim_counts(conn, 3) == []
    finally:
        conn.close()


def test_claim_identity_is_dimension_sub_dimension_and_object() -> None:
    base = {"dimension": "language", "sub_dimension": "calque", "claim": "A  Claim."}
    assert fixloop.claim_key(base) == fixloop.claim_key({**base, "claim": "a claim"})
    assert fixloop.claim_key(base) != fixloop.claim_key({**base, "sub_dimension": "surzhyk"})
    assert fixloop.claim_key(base) != fixloop.claim_key({**base, "dimension": "fact", "sub_dimension": None})
    assert fixloop.claim_key({**base, "expected": "X"}) == fixloop.claim_key(
        {**base, "claim": "other", "expected": "x"}
    )
    assert fixloop.claim_key({**base, "locations": [{"tab": "urok", "quote": "q"}]}) == fixloop.claim_key(base)


def test_claims_that_differ_only_in_stress_are_different_claims(world: World) -> None:
    # built from code points: the acute (U+0301) sits on the first vowel or on the second one
    front = "\u0437\u0430\u0301\u043c\u043e\u043a"
    back = "\u0437\u0430\u043c\u043e\u0301\u043a"
    assert (
        front != back
        and fixloop.normalize_claim(front) == front
        and fixloop.claim_key({"dimension": "language", "claim": front})
        != fixloop.claim_key({"dimension": "language", "claim": back})
    )
    for n, claim in ((1, front), (2, back), (3, front)):
        world.record(world.make_return(n, [quoted_unsupported(claim, PROSE)]))
    conn = db.connect(world.db)
    try:
        [group] = fixloop.unsupported_claim_counts(conn, 3)
    finally:
        conn.close()
    assert group["claim"] == front and len(group["lessons"]) == 2 and group["to_operator"] is False


def test_a_claim_a_regenerated_lesson_no_longer_makes_is_not_a_recurrence(world: World) -> None:
    for n in (1, 2, 3):
        world.record(world.make_return(n, [unsupported("F-01")]))
    (world.page_dir / "3.mdx").write_text("# Lesson 3 regenerated\n", encoding="utf-8")
    world.write_manifests((3,))
    world.record(world.make_return(3))  # the regenerated lesson does not make the claim
    conn = db.connect(world.db)
    try:
        [group] = fixloop.unsupported_claim_counts(conn, 3)
    finally:
        conn.close()
    assert len(group["lessons"]) == 2 and group["to_operator"] is False


# --- budgets survive changes upstream ---------------------------------------------------------------


def test_the_budget_is_keyed_by_module_and_lesson_and_survives_a_plan_pack_or_card_change(world: World) -> None:
    world.record(world.make_return(2, [finding("F-01", severity="MAJOR")]))
    first = world.digest(2)
    plan = world.plan_dir / f"{SLUG}.yaml"
    plan.write_bytes(plan.read_bytes() + b"# the plan was edited\n")
    pack = world.evidence_dir / f"{SLUG}.yaml"
    from scripts.curriculum.evidence import lock

    lock.write(pack, pack.read_bytes() + b"# the pack was rebuilt\n")
    card = world.root / "docs/style-cards/a1.md"
    card.write_text("A1 style, revised\n", encoding="utf-8")
    import hashlib

    (world.root / "docs/style-cards/a1.sha256").write_text(
        hashlib.sha256(card.read_bytes()).hexdigest() + "\n", encoding="ascii"
    )
    world.write_manifests()
    assert world.digest(2) != first  # every input the count could have hung on has changed
    world.record(world.make_return(2, [finding("F-01", severity="MAJOR")]))
    rows = world.db_rows("budgets")
    assert [(row["level"], row["slug"], row["lesson_n"], row["revise_rounds"]) for row in rows] == [(LEVEL, SLUG, 2, 2)]


def test_the_regeneration_budget_is_twice_the_lesson_count_then_terminal(world: World) -> None:
    world.closure()
    conn = db.connect(world.db)
    closure = fixloop.read_closure(world.state_dir)
    lessons = [1, 2, 3]
    try:
        spent = [fixloop.regenerate(conn, LEVEL, SLUG, n, lessons, PARAMS, closure) for n in (1, 2, 3, 1, 2, 3)]
        assert [row["regenerations"] for row in spent] == [1, 2, 3, 4, 5, 6] and spent[0]["limit"] == 6
        assert (
            spent[0]["stale_until_re_reviewed"] == [2, 3]
            and spent[1]["stale_until_re_reviewed"] == [3]
            and spent[2]["stale_until_re_reviewed"] == []
        )
        with pytest.raises(fixloop.TerminalTransition) as terminal:
            fixloop.regenerate(conn, LEVEL, SLUG, 2, lessons, PARAMS, closure)
        assert terminal.value.reason == fixloop.REASON_REGENERATIONS
        assert (
            sum(row["regenerations"] for row in db.module_budgets(conn, LEVEL, SLUG).values()) == 6
        )  # nothing was spent
        with pytest.raises(fixloop.FixLoopError, match="not a lesson"):
            fixloop.regenerate(conn, LEVEL, SLUG, 9, lessons, PARAMS, closure)
    finally:
        conn.close()


def test_no_regeneration_after_the_third_revise_round(world: World) -> None:
    for _ in range(3):
        world.record(world.make_return(2, [finding("F-01", severity="MAJOR")]))
    conn = db.connect(world.db)
    try:
        with pytest.raises(fixloop.TerminalTransition) as terminal:
            fixloop.regenerate(conn, LEVEL, SLUG, 2, [1, 2, 3], PARAMS, None)
        assert terminal.value.reason == fixloop.REASON_REVISE
        assert (
            fixloop.regenerate(conn, LEVEL, SLUG, 1, [1, 2, 3], PARAMS, None)["regenerations"] == 1
        )  # other lessons still may
    finally:
        conn.close()


def test_every_terminal_path_is_named_operator(world: World) -> None:
    import scripts.review.record as record_module

    for _ in range(3):
        world.record(world.make_return(1, [finding("F-01", severity="MAJOR")]))  # revise budget
    for i in range(3):  # review failures
        record_module.record_return(
            None,
            manifest_path=world.manifest(2),
            task_id="review-claude",
            repo_root=world.root,
            db_path=world.db,
            tasks_dir=world.tasks_dir,
            review_id=f"rf-{i}",
            attempt_id=f"af-{i}",
            failure="timeout",
        )
    conn = db.connect(world.db)
    try:
        with db.transaction(conn):
            db.mark_disputed(conn, LEVEL, SLUG, 3, "the writer's lane disputes the verdict")
            item = db.open_settle_item(
                conn,
                ref="R/A/F-9",
                kind="unsupported_by_source",
                level=LEVEL,
                slug=SLUG,
                lesson_n=3,
                manifest_sha256=None,
                opened_at="t",
            )
        db.record_settle_outcome(conn, item, "unresolved", [], "settle-seat")
        found = fixloop.terminal_transitions(conn, LEVEL, SLUG, [1, 2, 3], PARAMS, needs_regeneration=False)
    finally:
        conn.close()
    assert {entry["reason"] for entry in found} == {
        fixloop.REASON_REVISE,
        fixloop.REASON_REVIEW_FAILURE,
        fixloop.REASON_DISPUTED,
        fixloop.REASON_SETTLE,
    }
    assert {entry["transition"] for entry in found} == {"operator"}


def test_the_regeneration_terminal_needs_a_lesson_that_still_wants_one(world: World) -> None:
    conn = db.connect(world.db)
    try:
        with db.transaction(conn):
            for n in (1, 2, 3):
                db.bump_budget(conn, LEVEL, SLUG, n, "regenerations")
                db.bump_budget(conn, LEVEL, SLUG, n, "regenerations")
        assert fixloop.terminal_transitions(conn, LEVEL, SLUG, [1, 2, 3], PARAMS, needs_regeneration=False) == []
        [entry] = fixloop.terminal_transitions(conn, LEVEL, SLUG, [1, 2, 3], PARAMS, needs_regeneration=True)
        assert entry["reason"] == fixloop.REASON_REGENERATIONS and entry["transition"] == "operator"
    finally:
        conn.close()


# --- the dependency closure ---------------------------------------------------------------------------------


def test_the_closure_is_read_from_the_engines_file_and_names_the_lessons_after_k(world: World) -> None:
    assert fixloop.read_closure(world.state_dir) is None
    world.closure()
    closure = fixloop.read_closure(world.state_dir)
    assert (
        fixloop.dependents(closure, 1) == [2, 3]
        and fixloop.dependents(closure, 2) == [3]
        and fixloop.dependents(closure, 3) == []
    )
    (world.page_dir / "1.mdx").write_text("# Lesson 1 regenerated\n", encoding="utf-8")
    world.closure()
    closure = fixloop.read_closure(world.state_dir)
    assert {row["n"] for row in closure["stale"] if row.get("upstream") == 1} == {2, 3}
    assert fixloop.dependents(closure, 1) == [2, 3]


# --- the module verdict ---------------------------------------------------------------------------------------------


@pytest.fixture
def promoted(monkeypatch: pytest.MonkeyPatch) -> None:
    from scripts.build.fresh import plan_manifest as pm

    monkeypatch.setattr(
        pm,
        "plan_review_status",
        lambda *a, **kw: {
            "state": "reviewed_promoted",
            "manifest_sha256": "0" * 64,
            "attempt_id": "plan-1",
            "stale": {},
        },
    )


def verdict(world: World, params: dict[str, Any] | None = None, **kwargs: Any) -> dict[str, Any]:
    conn = db.connect(world.db)
    try:
        return fixloop.compute_module_verdict(conn, LEVEL, SLUG, root=world.root, params=params or PARAMS, **kwargs)
    finally:
        conn.close()


def approve_all(world: World) -> None:
    for n in (1, 2, 3):
        assert world.record(world.make_return(n)).verdict == "APPROVE"
    world.closure()


def codes_of(document: dict[str, Any]) -> list[str]:
    return [hold["code"] for hold in document["holds"]]


def test_a_module_whose_lessons_are_approved_on_current_manifests_and_whose_plan_is_promoted_is_approved(
    world: World, promoted: None
) -> None:
    approve_all(world)
    document = verdict(world)
    assert document["verdict"] == "APPROVE" and document["holds"] == [] and document["terminal"] == []
    assert [(row["n"], row["kind"], row["state"], row["verdict"]) for row in document["lessons"]] == [
        (1, "lesson", "current", "APPROVE"),
        (2, "lesson", "current", "APPROVE"),
        (3, "recap", "current", "APPROVE"),
    ]
    assert [row["manifest_sha256"] for row in document["lessons"]] == [world.digest(n) for n in (1, 2, 3)]
    assert document["settle_items"] == {"open": [], "waiting_for_operator": [], "supported_defect_pending": []}
    assert document["plan"]["state"] == "reviewed_promoted"
    path = fixloop.write_module_verdict(world.root, document)
    assert path == world.state_dir / "module-verdict.yaml"
    on_disk = yaml.safe_load(path.read_bytes())
    assert on_disk == document and on_disk["verdict"] == "APPROVE"


def test_a_module_with_an_open_settle_item_is_not_approved(world: World, promoted: None) -> None:
    world.record(
        world.make_return(1, [unsupported("F-01")])
    )  # an unsupported claim is MINOR: the lesson itself is APPROVE
    world.record(world.make_return(2))
    world.record(world.make_return(3))
    world.closure()
    document = verdict(world)
    assert document["lessons"][0]["verdict"] == "APPROVE"
    assert document["verdict"] != "APPROVE" and "settle_open" in codes_of(document)
    [item] = document["settle_items"]["open"]
    assert item["kind"] == "unsupported_by_source" and item["lesson_n"] == 1
    conn = db.connect(world.db)
    try:
        db.record_settle_outcome(conn, item["item_id"], "refuted", ["r-1"], "settle-seat")
    finally:
        conn.close()
    assert verdict(world)["verdict"] == "APPROVE"  # refuted: the finding closes, no regeneration


def test_a_source_conflict_or_unresolved_item_holds_the_module_until_the_operator_decides(
    world: World, promoted: None
) -> None:
    world.record(world.make_return(1, [unsupported("F-01")]))
    world.record(world.make_return(2))
    world.record(world.make_return(3))
    world.closure()
    conn = db.connect(world.db)
    try:
        [item] = db.module_settle_items(conn, LEVEL, SLUG)
        db.record_settle_outcome(conn, item["item_id"], "source_conflict", ["r-1", "r-2"], "settle-seat")
        held = verdict(world)
        assert held["verdict"] == "HOLD" and codes_of(held).count("settle_operator_pending") == 1
        assert {entry["reason"] for entry in held["terminal"]} == {fixloop.REASON_SETTLE}
        db.record_operator_decision(conn, item["item_id"], "keep")
    finally:
        conn.close()
    assert verdict(world)["verdict"] == "APPROVE"


def test_a_confirmed_defect_holds_the_module_until_the_lesson_is_rebuilt_and_reviewed_again(
    world: World, promoted: None
) -> None:
    world.record(world.make_return(1))
    world.record(world.make_return(2, [unsupported("F-01")]))
    world.record(world.make_return(3))
    world.closure()
    conn = db.connect(world.db)
    try:
        [item] = db.module_settle_items(conn, LEVEL, SLUG)
        db.record_settle_outcome(conn, item["item_id"], "supported_defect", ["r-1"], "settle-seat")
    finally:
        conn.close()
    held = verdict(world)
    assert held["verdict"] == "REVISE" and "settle_supported_defect" in codes_of(held)
    (world.page_dir / "2.mdx").write_text("# Lesson 2 rebuilt\n", encoding="utf-8")
    world.write_manifests((2, 3))
    world.closure()
    assert verdict(world)["verdict"] != "APPROVE"  # the reviews of 2 and 3 are of superseded manifests
    world.record(world.make_return(2))
    world.record(world.make_return(3))
    world.closure()
    assert verdict(world)["verdict"] == "APPROVE"  # the defect item was of the earlier manifest


def test_a_lesson_that_is_not_reviewed_holds_the_module(world: World, promoted: None) -> None:
    world.record(world.make_return(1))
    world.record(world.make_return(2))
    world.closure()
    document = verdict(world)
    assert document["verdict"] == "HOLD" and codes_of(document) == ["lesson_unreviewed"]
    assert document["lessons"][2]["state"] == "unreviewed"


def test_a_lesson_with_a_current_revise_makes_the_module_revise(world: World, promoted: None) -> None:
    world.record(world.make_return(1))
    world.record(world.make_return(2, [finding("F-01", severity="MAJOR")]))
    world.record(world.make_return(3))
    world.closure()
    document = verdict(world)
    assert document["verdict"] == "REVISE" and codes_of(document) == ["lesson_revise"]


def test_the_third_revise_round_makes_the_verdict_a_hold_with_the_terminal_transition(
    world: World, promoted: None
) -> None:
    for n in (1, 3):
        world.record(world.make_return(n))
    for _ in range(3):
        world.record(world.make_return(2, [finding("F-01", severity="MAJOR")]))
    world.closure()
    document = verdict(world)
    assert document["verdict"] == "HOLD" and "terminal_operator" in codes_of(document)
    assert (
        document["terminal"][0]["transition"] == "operator"
        and document["terminal"][0]["reason"] == fixloop.REASON_REVISE
    )


def test_a_plan_that_is_not_promoted_holds_the_module(world: World) -> None:
    approve_all(world)
    document = verdict(world)
    assert document["verdict"] == "HOLD" and codes_of(document) == ["plan_not_promoted"]


def test_a_module_without_the_engines_closure_file_is_held(world: World, promoted: None) -> None:
    for n in (1, 2, 3):
        world.record(world.make_return(n))
    assert codes_of(verdict(world)) == ["closure_missing"]


def test_regenerating_lesson_one_makes_the_reviews_of_two_and_three_stale_until_they_are_reviewed_again(
    world: World, promoted: None
) -> None:
    approve_all(world)
    assert verdict(world)["verdict"] == "APPROVE"
    (world.page_dir / "1.mdx").write_text("# Lesson 1 regenerated\n", encoding="utf-8")
    world.closure()
    document = verdict(world)
    assert document["verdict"] == "HOLD"
    assert [(row["n"], row["state"]) for row in document["lessons"]] == [(1, "stale"), (2, "stale"), (3, "stale")]
    assert "upstream_lessons[0]" in " ".join(document["lessons"][1]["stale"])  # lesson 2 names the lesson it read
    world.write_manifests()  # the engine writes new manifests for the regenerated module
    world.closure()
    document = verdict(world)
    assert document["verdict"] == "HOLD" and all(row["state"] == "stale" for row in document["lessons"])
    assert any("newer manifest" in reason for reason in document["lessons"][1]["stale"])
    world.record(world.make_return(1))
    assert verdict(world)["verdict"] == "HOLD"  # lessons 2 and 3 are still of the superseded manifests
    world.record(world.make_return(2))
    assert verdict(world)["verdict"] == "HOLD"
    world.record(world.make_return(3))
    assert verdict(world)["verdict"] == "APPROVE"


def test_a_verdict_whose_manifest_of_record_is_gone_or_altered_is_stale(world: World, promoted: None) -> None:
    approve_all(world)
    history = world.state_dir / "manifests" / "lesson-2" / f"{world.digest(2)}.yaml"
    history.write_bytes(history.read_bytes() + b"# altered\n")
    assert "does not hash to its name" in verdict(world)["lessons"][1]["stale"][0]
    history.unlink()
    assert "missing" in verdict(world)["lessons"][1]["stale"][0]


def test_a_verdict_file_that_is_not_a_verdict_is_stale_not_trusted(world: World, promoted: None) -> None:
    approve_all(world)
    world.verdict_file(2).write_text("verdict: APPROVE\n", encoding="utf-8")
    row = verdict(world)["lessons"][1]
    assert row["state"] == "stale" and row["verdict"] is None


def test_a_seeded_review_never_reaches_the_module_verdict(world: World, promoted: None) -> None:
    approve_all(world)
    world.record(
        world.make_return(2, [unsupported("F-01"), finding("F-02", severity="BLOCKER", dimension="fact")]),
        seed_id="seed-3",
    )
    document = verdict(world)
    assert document["verdict"] == "APPROVE" and document["settle_items"]["open"] == []


# --- moot settle items ------------------------------------------------------------------------------------------------


def test_a_lesson_whose_current_manifest_is_unknown_holds_the_module(world: World, promoted: None) -> None:
    approve_all(world)
    assert verdict(world)["verdict"] == "APPROVE"
    (world.state_dir / "lesson-2.manifest.sha256").unlink()
    document = verdict(world)  # the closure on disk is the one written while the sidecar existed
    assert document["verdict"] == "HOLD" and fixloop.HOLD_CURRENT_MANIFEST_UNKNOWN in codes_of(document)
    world.closure()  # recomputed: the closure now reports no current manifest for lesson 2 either
    document = verdict(world)
    assert document["verdict"] == "HOLD" and fixloop.HOLD_CURRENT_MANIFEST_UNKNOWN in codes_of(document)
    assert [hold["detail"].split(":")[0] for hold in document["holds"]] == ["lesson 2"]


def current_of(world: World, n: int) -> fixloop.CurrentManifest:
    return fixloop.establish_current_manifest(world.root, world.state_dir, "lesson", n)


def test_an_unreadable_manifest_sidecar_is_an_unknown_current_manifest(world: World) -> None:
    sidecar = world.state_dir / "lesson-2.manifest.sha256"
    assert current_of(world, 2).digest == world.digest(2)
    sidecar.write_text("not a digest\n", encoding="ascii")
    assert current_of(world, 2).hold == fixloop.HOLD_CURRENT_MANIFEST_UNKNOWN
    sidecar.unlink()
    assert current_of(world, 2).hold == fixloop.HOLD_CURRENT_MANIFEST_UNKNOWN


def test_a_well_formed_sidecar_digest_that_names_no_manifest_holds_the_module(world: World, promoted: None) -> None:
    approve_all(world)
    (world.state_dir / "lesson-2.manifest.sha256").write_text("f" * 64 + "\n", encoding="ascii")
    document = verdict(world)
    assert document["verdict"] == "HOLD" and fixloop.HOLD_CURRENT_MANIFEST_UNKNOWN in codes_of(document)
    [hold] = [item for item in document["holds"] if item["code"] == fixloop.HOLD_CURRENT_MANIFEST_UNKNOWN]
    assert hold["detail"].startswith("lesson 2:")
    world.closure()  # the closure recomputed from the manifests still cannot make the digest a manifest
    assert verdict(world)["verdict"] == "HOLD"


def test_a_manifest_edited_after_its_sidecar_was_written_holds_the_module(world: World, promoted: None) -> None:
    approve_all(world)
    manifest = world.manifest(2)
    manifest.write_bytes(manifest.read_bytes() + b"# edited after the sidecar\n")
    document = verdict(world)
    assert document["verdict"] == "HOLD" and fixloop.HOLD_CURRENT_MANIFEST_UNKNOWN in codes_of(document)
    assert current_of(world, 2).digest is None and "does not hash" in current_of(world, 2).detail
    manifest.unlink()  # a missing manifest is unknown as well
    assert current_of(world, 2).hold == fixloop.HOLD_CURRENT_MANIFEST_UNKNOWN


def test_a_manifest_with_a_changed_input_is_stale_not_current(world: World, promoted: None) -> None:
    approve_all(world)
    (world.page_dir / "2.mdx").write_text("# Lesson 2 edited after its manifest\n", encoding="utf-8")
    current = current_of(world, 2)
    assert current.digest is None and current.hold == fixloop.HOLD_CURRENT_MANIFEST_STALE
    document = verdict(world)
    assert document["verdict"] == "HOLD" and fixloop.HOLD_CURRENT_MANIFEST_STALE in codes_of(document)


def supersede_manifest(world: World, n: int) -> str:
    """A new, matching, fresh manifest for lesson ``n`` (inputs unchanged, closure not recomputed); returns its digest."""
    manifest = world.manifest(n)
    manifest.write_bytes(manifest.read_bytes() + b"# a newer manifest, same pinned inputs\n")
    digest = pm.sha256_bytes(manifest.read_bytes())
    (world.state_dir / f"lesson-{n}.manifest.sha256").write_text(digest + "\n", encoding="ascii")
    history = world.state_dir / "manifests" / f"lesson-{n}" / f"{digest}.yaml"  # the engine keeps every manifest
    history.write_bytes(manifest.read_bytes())
    return digest


def test_a_review_of_a_superseded_manifest_never_approves_the_new_current_one(world: World, promoted: None) -> None:
    approve_all(world)
    old = world.digest(2)
    new = supersede_manifest(world, 2)
    assert current_of(world, 2).digest == new != old  # established: sidecar matches its bytes, inputs unchanged
    document = verdict(world)  # the closure on disk still names the old digest
    assert document["verdict"] == "HOLD" and codes_of(document) == [fixloop.HOLD_REVIEW_ON_SUPERSEDED_MANIFEST]
    [hold] = document["holds"]
    assert hold["detail"].startswith("lesson 2:") and old in hold["detail"] and new in hold["detail"]
    assert document["lessons"][1]["state"] == "stale"
    world.closure()  # recomputed: the closure now names the new digest, the review is still of the old one
    assert fixloop.HOLD_REVIEW_ON_SUPERSEDED_MANIFEST in codes_of(verdict(world))
    assert world.record(world.make_return(2)).verdict == "APPROVE"  # re-reviewed on the new manifest
    world.closure()
    document = verdict(world)
    assert document["verdict"] == "APPROVE" and document["holds"] == []
    assert document["lessons"][1]["manifest_sha256"] == new


def test_no_settle_item_is_closed_on_a_manifest_that_is_not_established(world: World) -> None:
    world.record(world.make_return(2, [unsupported("F-01")]))
    sidecar = world.state_dir / "lesson-2.manifest.sha256"
    kept = sidecar.read_bytes()
    conn = db.connect(world.db)
    try:
        for bad in (b"f" * 64 + b"\n", b"not a digest\n"):
            sidecar.write_bytes(bad)
            with db.transaction(conn):
                closed, current = fixloop.close_moot_items(
                    conn, world.root, world.state_dir, LEVEL, SLUG, "lesson", 2, moment=db.now_iso()
                )
            assert closed == [] and current.digest is None
        sidecar.write_bytes(kept)
        (world.page_dir / "2.mdx").write_text("# edited\n", encoding="utf-8")
        with db.transaction(conn):
            closed, current = fixloop.close_moot_items(
                conn, world.root, world.state_dir, LEVEL, SLUG, "lesson", 2, moment=db.now_iso()
            )
        assert closed == [] and current.hold == fixloop.HOLD_CURRENT_MANIFEST_STALE
    finally:
        conn.close()


def record_second_seat(world: World, n: int) -> None:
    world.task("review-google", "agy", "gemini-3.8-flash-high")
    assert world.record(world.make_return(n), task_id="review-google", second=True).accepted


def test_a_sampled_lesson_without_a_second_review_holds_the_module(world: World, promoted: None, monkeypatch) -> None:
    monkeypatch.setattr(db, "load_parameters", lambda *a, **kw: SAMPLED)
    assert [n for n in (1, 2, 3) if second_seat.selected(LEVEL, SLUG, n, SAMPLED["second_seat_divisor"])] == [3]
    approve_all(world)
    assert world.db_rows("agreement") == []
    document = verdict(world, SAMPLED)
    assert document["verdict"] == "HOLD" and codes_of(document) == [fixloop.HOLD_SECOND_SEAT_PENDING]
    assert document["holds"][0]["detail"].startswith("lesson 3 ")
    assert verdict(world)["verdict"] == "APPROVE"  # a module with no sampled lesson is not held


def test_a_recorded_second_review_of_the_current_manifest_lets_the_sampled_module_be_approved(
    world: World, promoted: None, monkeypatch
) -> None:
    monkeypatch.setattr(db, "load_parameters", lambda *a, **kw: SAMPLED)
    approve_all(world)
    record_second_seat(world, 3)
    document = verdict(world, SAMPLED)
    assert document["verdict"] == "APPROVE" and document["holds"] == []


def test_a_second_seat_attempt_id_reused_under_another_review_holds_as_ambiguous(
    world: World, promoted: None, monkeypatch
) -> None:
    monkeypatch.setattr(db, "load_parameters", lambda *a, **kw: SAMPLED)
    approve_all(world)
    record_second_seat(world, 3)
    assert verdict(world, SAMPLED)["verdict"] == "APPROVE"
    [agreement] = world.db_rows("agreement")
    conn = db.connect(world.db)
    try:
        original = conn.execute(
            "SELECT * FROM attempts WHERE attempt_id = ? AND lesson_n = 3", (agreement["attempt_a"],)
        ).fetchone()
        columns = original.keys()
        with db.transaction(conn):
            db.insert_attempt(conn, {**{c: original[c] for c in columns}, "review_id": "rev-elsewhere"})
    finally:
        conn.close()
    document = verdict(world, SAMPLED)
    assert document["verdict"] == "HOLD" and codes_of(document) == [fixloop.HOLD_AGREEMENT_AMBIGUOUS]
    assert "more than one review" in document["holds"][0]["detail"]


def test_a_second_review_of_an_older_manifest_does_not_count(world: World, promoted: None, monkeypatch) -> None:
    monkeypatch.setattr(db, "load_parameters", lambda *a, **kw: SAMPLED)
    approve_all(world)
    record_second_seat(world, 3)
    regenerate_lesson(world, 3)
    assert world.record(world.make_return(3)).verdict == "APPROVE"
    document = verdict(world, SAMPLED)
    assert document["verdict"] == "HOLD" and codes_of(document) == [fixloop.HOLD_SECOND_SEAT_PENDING]
    record_second_seat(world, 3)
    assert verdict(world, SAMPLED)["verdict"] == "APPROVE"


def test_a_recorded_second_seat_disagreement_holds_through_its_settle_item(
    world: World, promoted: None, monkeypatch
) -> None:
    monkeypatch.setattr(db, "load_parameters", lambda *a, **kw: SAMPLED)
    for n in (1, 2):
        assert world.record(world.make_return(n)).verdict == "APPROVE"
    assert world.record(world.make_return(3, [finding("F-01", severity="MAJOR")])).verdict == "REVISE"
    regenerate_lesson(world, 3)
    assert world.record(world.make_return(3, [finding("F-02", severity="MINOR")])).verdict == "APPROVE"
    world.task("review-google", "agy", "gemini-3.8-flash-high")
    world.record(world.make_return(3, [finding("F-03", severity="MAJOR")]), task_id="review-google", second=True)
    document = verdict(world, SAMPLED)
    assert document["verdict"] == "HOLD" and "settle_open" in codes_of(document)
    assert fixloop.HOLD_SECOND_SEAT_PENDING not in codes_of(document)


def regenerate_lesson(world: World, n: int) -> None:
    (world.page_dir / f"{n}.mdx").write_text(f"# Lesson {n} regenerated\n", encoding="utf-8")
    world.write_manifests((n,))
    world.closure()


def test_an_unsupported_claim_the_regenerated_lesson_no_longer_makes_does_not_hold_the_module(
    world: World, promoted: None
) -> None:
    world.record(world.make_return(1))
    world.record(world.make_return(2, [unsupported("F-01")]))
    world.record(world.make_return(3))
    world.closure()
    assert "settle_open" in codes_of(verdict(world))
    regenerate_lesson(world, 2)
    world.write_manifests((3,))  # lesson 3 reads lesson 2: its manifest is new as well
    world.closure()
    world.record(world.make_return(2))
    world.record(world.make_return(3))
    world.closure()
    document = verdict(world)
    assert document["verdict"] == "APPROVE", document["holds"]
    assert document["settle_items"]["open"] == []
    conn = db.connect(world.db)
    try:
        [item] = db.module_settle_items(conn, LEVEL, SLUG)
    finally:
        conn.close()
    assert item["outcome"] == db.MOOT_SUPERSEDED and not db.is_open(item) and not db.is_waiting_for_operator(item)


def test_a_claim_the_regenerated_lesson_makes_again_still_holds_the_module(world: World, promoted: None) -> None:
    world.record(world.make_return(1))
    world.record(world.make_return(2, [unsupported("F-01")]))
    world.record(world.make_return(3))
    regenerate_lesson(world, 2)
    world.write_manifests((3,))
    world.closure()
    world.record(world.make_return(2, [unsupported("F-01")]))
    world.record(world.make_return(3))
    world.closure()
    document = verdict(world)
    assert document["verdict"] != "APPROVE" and "settle_open" in codes_of(document)
    [open_item] = document["settle_items"]["open"]
    assert open_item["lesson_n"] == 2
    conn = db.connect(world.db)
    try:
        old, new = db.module_settle_items(conn, LEVEL, SLUG)
    finally:
        conn.close()
    assert old["outcome"] == db.MOOT_SUPERSEDED and new["outcome"] is None and new["manifest_sha256"] == world.digest(2)


# --- the verdict files are projections of the database ------------------------------------------------------------------


def published(world: World, n: int) -> dict[str, Any]:
    return yaml.safe_load(world.verdict_file(n).read_bytes())


def latest_projection(world: World, n: int) -> dict[str, Any]:
    conn = db.connect(world.db)
    try:
        latest = db.latest_accepted(conn, LEVEL, SLUG, "lesson", n)
        return fixloop.projection_document(latest)
    finally:
        conn.close()


def test_a_verdict_write_that_failed_after_the_commit_holds_the_module_until_it_is_repaired(
    world: World, promoted: None, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from tests.review.test_record import fail_verdict_writes

    approve_all(world)
    switch = fail_verdict_writes(monkeypatch)
    outcome = world.record(world.make_return(2, [finding("F-01", severity="MAJOR")]))  # REVISE committed, file stale
    assert outcome.projection_error and published(world, 2)["verdict"] == "APPROVE"
    switch["on"] = False
    document = verdict(world)
    assert document["verdict"] == "HOLD" and fixloop.HOLD_PROJECTION_STALE in codes_of(document)
    [hold] = [item for item in document["holds"] if item["code"] == fixloop.HOLD_PROJECTION_STALE]
    assert "lesson-2.verdict.yaml" in hold["detail"] and outcome.attempt_id in hold["detail"]
    assert document["lessons"][1]["state"] == "stale"
    capsys.readouterr()
    assert run(world, "verdict", LEVEL, SLUG, "--repair-projections") == 0
    printed = json.loads(capsys.readouterr().out)
    assert printed["projections"] == {"repaired": ["lesson-2.verdict.yaml"], "unrepairable": [], "moot_closed": []}
    assert published(world, 2) == latest_projection(world, 2) and published(world, 2)["verdict"] == "REVISE"
    repaired = verdict(world)
    assert fixloop.HOLD_PROJECTION_STALE not in codes_of(repaired) and "lesson_revise" in codes_of(repaired)


def test_replaying_an_older_attempt_leaves_the_module_on_the_latest_attempts_verdict(
    world: World, promoted: None
) -> None:
    approve_all(world)
    older = world.make_return(2)
    world.record(older)
    world.record(world.make_return(2, [finding("F-01", severity="MAJOR")]))  # the latest: REVISE
    world.record(older)  # the earlier APPROVE recorded again
    assert published(world, 2) == latest_projection(world, 2) and published(world, 2)["verdict"] == "REVISE"
    document = verdict(world)
    assert document["verdict"] != "APPROVE" and "lesson_revise" in codes_of(document)
    assert fixloop.HOLD_PROJECTION_STALE not in codes_of(document)


@pytest.mark.parametrize("damage", ["missing", "older_verdict"])
def test_a_missing_or_disagreeing_verdict_file_is_stale_with_a_named_reason_and_repairable(
    world: World, promoted: None, damage: str
) -> None:
    approve_all(world)
    if damage == "missing":
        world.verdict_file(2).unlink()
    else:
        document = published(world, 2)
        document["verdict"] = "REVISE"
        world.verdict_file(2).write_bytes(yaml.safe_dump(document).encode())
    held = verdict(world)
    assert held["verdict"] == "HOLD" and codes_of(held) == [fixloop.HOLD_PROJECTION_STALE]
    assert "lesson 2" in held["holds"][0]["detail"] and "lesson-2.verdict.yaml" in held["holds"][0]["detail"]
    conn = db.connect(world.db)
    try:
        assert fixloop.repair_projections(conn, world.root, LEVEL, SLUG) == {
            "repaired": ["lesson-2.verdict.yaml"],
            "unrepairable": [],
            "moot_closed": [],
        }
    finally:
        conn.close()
    assert verdict(world)["verdict"] == "APPROVE"


def test_a_verdict_file_with_no_accepted_attempt_behind_it_holds_and_cannot_be_repaired(
    world: World, promoted: None, capsys: pytest.CaptureFixture[str]
) -> None:
    approve_all(world)
    plan_review = world.state_dir / "plan-review.yaml"
    plan_review.write_text("verdict: APPROVE\nattempt_id: forged\nmanifest_sha256: " + "0" * 64 + "\n")
    held = verdict(world)
    assert held["verdict"] == "HOLD" and "plan-review.yaml" in held["holds"][0]["detail"]
    assert run(world, "verdict", LEVEL, SLUG, "--repair-projections") == 0
    assert json.loads(capsys.readouterr().out)["projections"] == {
        "repaired": [],
        "unrepairable": ["plan-review.yaml"],
        "moot_closed": [],
    }
    assert plan_review.exists()  # nothing to project from: the file is left for the operator, and it keeps holding


# --- the CLI -------------------------------------------------------------------------------------------------------------


def run(world: World, *argv: str) -> int:
    return fixloop.main(["--repo-root", str(world.root), "--db", str(world.db), *argv])


def test_the_cli_refuses_a_regeneration_past_the_budget_with_the_operator_transition(
    world: World, capsys: pytest.CaptureFixture[str]
) -> None:
    world.closure()
    for _ in range(6):
        assert run(world, "regenerate", LEVEL, SLUG, "2") == 0
    capsys.readouterr()
    assert run(world, "regenerate", LEVEL, SLUG, "2") == 3
    assert json.loads(capsys.readouterr().out) == {
        "transition": "operator",
        "reason": fixloop.REASON_REGENERATIONS,
        "detail": "6 of 6 regenerations are spent",
    }


def test_the_cli_records_a_dispute_and_an_operator_decision(world: World, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(world, "dispute", LEVEL, SLUG, "2", "--reason", "the writer lane disputes it") == 3
    assert json.loads(capsys.readouterr().out)["reason"] == fixloop.REASON_DISPUTED
    conn = db.connect(world.db)
    try:
        with db.transaction(conn):
            item = db.open_settle_item(
                conn,
                ref="R/A/F-1",
                kind="unsupported_by_source",
                level=LEVEL,
                slug=SLUG,
                lesson_n=2,
                manifest_sha256=None,
                opened_at="t",
            )
        db.record_settle_outcome(conn, item, "unresolved", [], "settle-seat")
    finally:
        conn.close()
    assert run(world, "operator-decision", LEVEL, str(item), "--decision", "keep") == 0
    assert run(world, "operator-decision", LEVEL, str(item), "--decision", "again") == 2  # not waiting any more
    assert "not waiting for the operator" in capsys.readouterr().err


def _review(world: World, n: int, i: int, *, accepted: bool = False) -> None:
    """One first-seat review of lesson ``n`` (0: the plan, written as the recorder writes it): a counted failure,
    or an accepted APPROVE."""
    if n != db.PLAN_LESSON_N and accepted:
        assert world.record(world.make_return(n)).verdict == "APPROVE"
        return
    if n != db.PLAN_LESSON_N:
        record_module.record_return(
            None,
            manifest_path=world.manifest(n),
            task_id="review-claude",
            repo_root=world.root,
            db_path=world.db,
            tasks_dir=world.tasks_dir,
            review_id=f"rf-{n}-{i}",
            attempt_id=f"af-{n}-{i}",
            failure="timeout",
        )
        return
    conn = db.connect(world.db)
    try:
        with db.transaction(conn):
            db.insert_attempt(
                conn,
                {
                    "review_id": f"rf-plan-{i}",
                    "attempt_id": f"af-plan-{i}",
                    "kind": "plan",
                    "level": LEVEL,
                    "slug": SLUG,
                    "lesson_n": None,
                    "manifest_sha256": "0" * 64,
                    "reviewer_model": "gpt-6.2-sol",
                    "reviewer_family": "openai",
                    "harness": "codex",
                    "verdict": "APPROVE" if accepted else "FAILED",
                    "validated_at": "t",
                    "task_id": "review-codex",
                    "failure_reason": None if accepted else "timeout",
                },
            )
            if not accepted:
                db.bump_budget(conn, LEVEL, SLUG, db.PLAN_LESSON_N, "review_failures")
    finally:
        conn.close()


def _review_failure_targets(world: World) -> set[int]:
    conn = db.connect(world.db)
    try:
        found = fixloop.terminal_transitions(conn, LEVEL, SLUG, [1, 2, 3], PARAMS, needs_regeneration=False)
    finally:
        conn.close()
    return {item["lesson"] for item in found if item["reason"] == fixloop.REASON_REVIEW_FAILURE}


@pytest.mark.parametrize("n", [2, db.PLAN_LESSON_N], ids=["lesson", "plan"])
def test_an_approved_retry_decision_lifts_the_review_failure_terminal_exactly_once(
    world: World, n: int, capsys: pytest.CaptureFixture[str]
) -> None:
    """Defect class: an approved retry decision that never lifts the review-failure terminal (#13531)."""
    terminal_at = PARAMS["review_failures_terminal_at"]
    other = 1
    for i in range(terminal_at):
        _review(world, n, i)
    _review(world, other, 0)  # another target's failures stay its own
    assert _review_failure_targets(world) == {n}

    capsys.readouterr()
    decide = ("budget-decision", LEVEL, SLUG, str(n), "--budget", "review_failures", "--decided-by", "operator")
    assert run(world, *decide, "--decision", "one more attempt") == 0
    assert json.loads(capsys.readouterr().out)["budget"] == "review_failures"
    assert _review_failure_targets(world) == set()  # exactly one more attempt may run
    assert run(world, *decide, "--decision", "and another") == 2  # an unspent grant allows no second one
    assert "not stopped for review failures" in capsys.readouterr().err
    assert (
        run(
            world,
            "budget-decision",
            LEVEL,
            SLUG,
            str(other),
            "--budget",
            "review_failures",
            "--decision",
            "x",
            "--decided-by",
            "operator",
        )
        == 2
    )  # lesson 1 is below the threshold: nothing to lift

    _review(world, n, terminal_at)  # the granted attempt fails too
    assert _review_failure_targets(world) == {n}  # terminal again: the grant was for one attempt only
    _review(world, n, terminal_at + 1, accepted=True)  # a later accepted review has no decision of its own
    assert _review_failure_targets(world) == {n}

    conn = db.connect(world.db)
    try:
        budgets = db.module_budgets(conn, LEVEL, SLUG)
        attempts = conn.execute(
            "SELECT verdict FROM attempts WHERE level = ? AND slug = ? AND COALESCE(lesson_n, 0) = ?", (LEVEL, SLUG, n)
        ).fetchall()
    finally:
        conn.close()
    assert budgets[n]["review_failures"] == terminal_at + 1 and budgets[other]["review_failures"] == 1
    assert sorted(a["verdict"] for a in attempts) == ["APPROVE"] + ["FAILED"] * (terminal_at + 1)


def test_the_help_states_use_and_exit_codes() -> None:
    text = fixloop.build_parser().format_help()
    for word in ("Use after", "Do NOT use", "Examples:", "Exit codes", "regenerate", "operator-decision"):
        assert word in text


# --- the verdict is computed and published in the one transaction that read it (#8774 r3) --------------------------


def _record_failure(world: World, review_id: str, attempt_id: str) -> None:
    record_module.record_return(
        None,
        manifest_path=world.manifest(2),
        task_id="review-claude",
        repo_root=world.root,
        db_path=world.db,
        tasks_dir=world.tasks_dir,
        review_id=review_id,
        attempt_id=attempt_id,
        failure="timeout",
    )


def published_module(world: World) -> dict[str, Any]:
    return yaml.safe_load((world.state_dir / fixloop.MODULE_VERDICT_NAME).read_bytes())


def test_a_writer_cannot_land_between_the_verdict_computation_and_its_publication(
    world: World, promoted: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A round-3 review failure committed in the compute/write gap published a stale APPROVE."""
    approve_all(world)
    assert run(world, "verdict", LEVEL, SLUG) == 0
    assert published_module(world)["verdict"] == "APPROVE"

    terminal_at = PARAMS["review_failures_terminal_at"]
    for i in range(terminal_at - 1):  # one short of terminal: the module is still APPROVE-worthy
        _record_failure(world, f"rf-{i}", f"af-{i}")

    barrier = threading.Barrier(2, timeout=30)
    committed = threading.Event()
    observations: list[bool] = []
    real_compute = fixloop.compute_module_verdict

    def synchronized_compute(conn_: sqlite3.Connection, level_: str, slug_: str, **kwargs: Any) -> dict[str, Any]:
        result = real_compute(conn_, level_, slug_, **kwargs)
        barrier.wait()  # the verdict is decided from the pre-failure state; the writer now races for the gap
        observations.append(committed.wait(timeout=0.5))
        return result

    monkeypatch.setattr(fixloop, "compute_module_verdict", synchronized_compute)

    def commit_the_terminal_failure() -> None:
        barrier.wait()
        _record_failure(world, "rf-terminal", "af-terminal")
        committed.set()

    def run_verdict() -> int:
        return run(world, "verdict", LEVEL, SLUG)

    exit_codes = _run_together([run_verdict, commit_the_terminal_failure])
    assert exit_codes == [0, None], exit_codes
    assert observations == [False], "a writer committed while the verdict was being computed and published"
    assert published_module(world)["verdict"] == "APPROVE"  # exactly the state the held transaction read

    conn = db.connect(world.db)
    try:
        fresh = real_compute(conn, LEVEL, SLUG, root=world.root, params=PARAMS)  # the writer's failure now counts
    finally:
        conn.close()
    assert fresh["verdict"] == "HOLD"
    assert fixloop.REASON_REVIEW_FAILURE in {item["reason"] for item in fresh["terminal"]}


def test_a_failed_verdict_write_leaves_no_new_or_partial_file(
    world: World, promoted: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    approve_all(world)
    path = world.state_dir / fixloop.MODULE_VERDICT_NAME
    assert not path.exists()
    real_replace = lock_module.os.replace

    def failing_replace(src: Any, dst: Any) -> None:
        if Path(dst).name == fixloop.MODULE_VERDICT_NAME:
            raise OSError("no space left on device")
        real_replace(src, dst)

    monkeypatch.setattr(lock_module.os, "replace", failing_replace)
    conn = db.connect(world.db)
    try:
        with pytest.raises(OSError, match="no space left"):
            fixloop.compute_and_write_module_verdict(conn, LEVEL, SLUG, root=world.root, params=PARAMS)
    finally:
        conn.close()
    assert not path.exists()
    assert not list(world.state_dir.glob(f".{fixloop.MODULE_VERDICT_NAME}.*")), "a partial temp file was left behind"

    monkeypatch.setattr(lock_module.os, "replace", real_replace)  # a clean retry is not blocked by a dangling lock
    conn = db.connect(world.db)
    try:
        document, written = fixloop.compute_and_write_module_verdict(conn, LEVEL, SLUG, root=world.root, params=PARAMS)
    finally:
        conn.close()
    assert document["verdict"] == "APPROVE" and written == path and path.exists()


# --- module-verdict.yaml is a projection that must match a fresh recomputation at landing (#8774 r5) ----------------


def test_check_passes_right_after_verdict_is_written(world: World, promoted: None) -> None:
    approve_all(world)
    assert run(world, "verdict", LEVEL, SLUG) == 0
    assert run(world, "verdict", LEVEL, SLUG, "--check") == 0


def test_check_fails_after_a_later_failure_commits(
    world: World, promoted: None, capsys: pytest.CaptureFixture[str]
) -> None:
    """The reviewer's scenario: a stale APPROVE on disk after a later review failure commits."""
    approve_all(world)
    assert run(world, "verdict", LEVEL, SLUG) == 0
    capsys.readouterr()
    _record_failure(world, "rf-1", "af-1")
    assert run(world, "verdict", LEVEL, SLUG, "--check") == 1
    error = capsys.readouterr().err
    assert "verdict" in error or "holds" in error or "input_fingerprint" in error


def test_check_fails_on_a_hand_edited_verdict(world: World, promoted: None, capsys: pytest.CaptureFixture[str]) -> None:
    approve_all(world)
    assert run(world, "verdict", LEVEL, SLUG) == 0
    document = published_module(world)
    document["verdict"] = "REVISE"
    (world.state_dir / fixloop.MODULE_VERDICT_NAME).write_bytes(yaml.safe_dump(document).encode())
    capsys.readouterr()
    assert run(world, "verdict", LEVEL, SLUG, "--check") == 1
    assert "verdict" in capsys.readouterr().err


def test_check_fails_on_a_missing_file(world: World, promoted: None, capsys: pytest.CaptureFixture[str]) -> None:
    approve_all(world)
    assert run(world, "verdict", LEVEL, SLUG, "--check") == 1
    assert "missing" in capsys.readouterr().err


def _fingerprint(world: World, params: dict[str, Any] | None = None) -> str:
    conn = db.connect(world.db)
    try:
        return fixloop.compute_module_verdict(conn, LEVEL, SLUG, root=world.root, params=params or PARAMS)[
            "input_fingerprint"
        ]
    finally:
        conn.close()


def test_the_fingerprint_is_stable_across_calls_that_change_nothing(world: World, promoted: None) -> None:
    approve_all(world)
    assert _fingerprint(world) == _fingerprint(world)


def test_the_fingerprint_changes_when_a_budget_row_changes_even_below_its_terminal_threshold(
    world: World, promoted: None
) -> None:
    approve_all(world)
    before = _fingerprint(world)
    conn = db.connect(world.db)
    try:
        with db.transaction(conn):
            db.bump_budget(conn, LEVEL, SLUG, 1, "review_failures")  # one failure: nowhere near terminal
    finally:
        conn.close()
    assert _fingerprint(world) != before


def test_the_fingerprint_changes_when_a_budget_decision_is_recorded(world: World, promoted: None) -> None:
    approve_all(world)
    before = _fingerprint(world)
    conn = db.connect(world.db)
    try:
        db.record_budget_operator_decision(conn, LEVEL, SLUG, 1, "one more round", "operator")
    finally:
        conn.close()
    assert _fingerprint(world) != before


def test_the_fingerprint_changes_when_an_unwatched_column_of_a_read_row_changes(world: World, promoted: None) -> None:
    """A column ``compute_module_verdict`` never branches on (#8774 r6: was ``reviewer_model``).

    The fingerprint hashes every column of every row it reads, not a hand-picked subset: changing
    a column the verdict logic itself never looks at must still move the fingerprint, because the
    fingerprint's job is to notice *any* change to the rows the recomputation is of, not only the
    ones that happen to flip today's verdict.
    """
    approve_all(world)
    before = _fingerprint(world)
    conn = db.connect(world.db)
    try:
        with db.transaction(conn):
            conn.execute(
                "UPDATE attempts SET reviewer_model = 'a-different-model' WHERE level = ? AND slug = ? AND lesson_n = 1",
                (LEVEL, SLUG),
            )
    finally:
        conn.close()
    assert _fingerprint(world) != before


def test_the_fingerprint_changes_when_a_settle_item_opens_and_not_otherwise(world: World, promoted: None) -> None:
    approve_all(world)
    before = _fingerprint(world)
    assert _fingerprint(world) == before  # reading the fingerprint twice changes nothing
    conn = db.connect(world.db)
    try:
        with db.transaction(conn):
            db.open_settle_item(
                conn,
                ref="R/A/F-1",
                kind="unsupported_by_source",
                level=LEVEL,
                slug=SLUG,
                lesson_n=1,
                manifest_sha256=world.digest(1),
                opened_at="t",
            )
    finally:
        conn.close()
    assert _fingerprint(world) != before
