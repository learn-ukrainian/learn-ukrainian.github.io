"""Contract checks for check-12 manifests, immutable closure and draft freshness."""

from __future__ import annotations

import copy
import hashlib
import json
import os
import shutil
from pathlib import Path

import pytest
import yaml
from jsonschema import Draft202012Validator

from scripts.build.fresh import manifest
from scripts.build.fresh.closure import compute_closure
from scripts.build.fresh.module import draft_is_current
from scripts.build.fresh.regeneration import load_ledger, record_failure, record_success
from scripts.curriculum.evidence import lock
from scripts.review.digest.generator import GENERATOR_VERSION, check_digest
from scripts.review.receipts import ledger as receipts_ledger

pytestmark = pytest.mark.reads_content


def _fixture(root: Path):
    from tests.build.test_fresh_assemble import seed_publication_registry
    from tests.build.test_fresh_runner import _fixture as lesson_fixture

    seed_publication_registry(root)  # publication reads the build root's registry (#13494 item e)
    level, slug = "a1", "fixture-module"
    plan_dir = root / "curriculum/l2-uk-en/lesson-plans" / "a1"
    evidence_dir = root / "curriculum/l2-uk-en/evidence/a1"
    state_dir = evidence_dir / "_state" / slug
    page_dir = root / "site/src/content/docs/a1" / slug
    cards = root / "docs/style-cards"
    schemas_dir = root / "schemas"
    for folder in (plan_dir, evidence_dir, state_dir, page_dir, cards, schemas_dir):
        folder.mkdir(parents=True, exist_ok=True)
    for name in (
        "module-plan-v2",
        "resolution-receipts-v1",
        "learner-observed-v1",
        "module-digest-v1",
        "lesson-provenance-v1",
    ):
        (schemas_dir / f"{name}.schema.json").write_bytes(
            (Path(__file__).resolve().parents[2] / "schemas" / f"{name}.schema.json").read_bytes()
        )
    _, base_plan, _, _ = lesson_fixture()
    lessons = []
    for n in (1, 2, 3):
        lesson = copy.deepcopy(base_plan["lessons"][0])
        lesson.update(n=n, slug=f"lesson-{n}", title=f"Lesson {n}", kind="recap" if n == 3 else "teach")
        lessons.append(lesson)
    plan = {**base_plan, "module": slug, "slug": slug, "lessons": lessons}
    (plan_dir / f"{slug}.yaml").write_bytes(lock.yaml_bytes(plan))
    (plan_dir / "_decisions.yaml").write_text("decisions: []\n", encoding="utf-8")
    lock.write(evidence_dir / f"{slug}.yaml", b"records: []\n")
    lock.write(evidence_dir / "_words.yaml", b"words: []\n")
    (cards / "a1.md").write_text("A1 style\n", encoding="utf-8")
    (cards / "a1.sha256").write_text(
        hashlib.sha256((cards / "a1.md").read_bytes()).hexdigest() + "\n", encoding="ascii"
    )
    (state_dir / "lessons.lock.yaml").write_bytes(
        lock.yaml_bytes({"lessons": [{"n": n, "entry_sha256": f"{n}" * 64} for n in (1, 2, 3)]})
    )
    for n in (1, 2, 3):
        (page_dir / f"{n}.mdx").write_text(f"# Lesson {n}\n", encoding="utf-8")
        (state_dir / f"lesson-{n}.gates.yaml").write_bytes(lock.yaml_bytes({"passed": True}))
        lesson_id = {"level": level, "slug": slug, "n": n}
        lock.write(
            state_dir / f"lesson-{n}.observed.yaml",
            lock.yaml_bytes(
                {
                    "observed_schema": 1,
                    "lesson": lesson_id,
                    "records": [],
                    "untaught_forms": {"count": 0, "share": 0.0, "forms": []},
                }
            ),
        )
        lock.write(
            state_dir / f"lesson-{n}.resolutions.yaml",
            lock.yaml_bytes(
                {
                    "resolutions_schema": 1,
                    "lesson": lesson_id,
                    "inputs": {
                        key: "0" * 64
                        for key in ("expanded_sha256", "allowlist_sha256", "words_lock", "vesum", "trie_digest")
                    },
                    "tokens": [],
                }
            ),
        )
        (state_dir / f"lesson-{n}.provenance.yaml").write_bytes(
            lock.yaml_bytes(
                {
                    "provenance_schema": 1,
                    "lesson": lesson_id,
                    "spans": [],
                }
            )
        )
    return level, slug, plan_dir, evidence_dir, state_dir, page_dir


@pytest.mark.parametrize("mismatch", [False, True])
def test_current_lesson_receipts_checked_before_its_manifest(tmp_path, monkeypatch, mismatch):
    """Lesson 1's empty prior digest cannot hide a case mismatch until lesson 2."""
    from scripts.review.digest.error import DigestError
    from tests.build.test_fresh_provenance import _write_observed_from_receipts
    from tests.build.test_fresh_runner import _fixture as lesson_fixture
    from tests.build.test_fresh_runner import _run_contract

    level, slug, plan_dir, evidence_dir, state_dir, page_dir = _fixture(tmp_path)
    draft, plan, pack, words = lesson_fixture(text="{{uk:Слово}} " + "слово " * 11)
    run_dir = tmp_path / "runner"
    run_dir.mkdir()
    report, state, _ = _run_contract(run_dir, monkeypatch, draft, plan, pack, words)
    assert report["passed"], report
    _write_observed_from_receipts(state, plan)
    for name in ("observed", "resolutions", "provenance"):
        doc = yaml.safe_load((state / f"lesson-1.{name}.yaml").read_bytes())
        doc["lesson"]["slug"] = slug
        if mismatch and name == "provenance":
            for span in doc["spans"]:
                if span["text"].startswith("С"):
                    span["text"] = span["text"].lower()
        lock.write(state_dir / f"lesson-1.{name}.yaml", lock.yaml_bytes(doc))
    (page_dir / "1.mdx").write_bytes((run_dir / "site/1.mdx").read_bytes())
    monkeypatch.setattr(manifest, "planned_state", lambda *a, **kw: _fake_state())
    if mismatch:
        with pytest.raises(DigestError, match="receipt_span_alignment_failed"):
            _write(level, slug, 1, state_dir, plan_dir, evidence_dir, page_dir, tmp_path)
        assert not (state_dir / "lesson-1.manifest.yaml").exists()
    else:
        doc, _ = _write(level, slug, 1, state_dir, plan_dir, evidence_dir, page_dir, tmp_path)
        digest = yaml.safe_load((tmp_path / doc["module_digest"]["path"]).read_bytes())
        assert digest["lessons"] == []
        # The same current receipt/span pair must remain aligned when it becomes
        # lesson 2's upstream input.
        _write(level, slug, 2, state_dir, plan_dir, evidence_dir, page_dir, tmp_path)


def _fake_state(data: dict | None = None, *, cumulative_core_count: int = 0):
    """A planned-state stand-in exposing what the manifest reads: to_dict, the count and the waiver."""
    return type(
        "State",
        (),
        {"to_dict": lambda self: dict(data or {}), "cumulative_core_count": cumulative_core_count, "waiver": None},
    )()


def _write(level, slug, n, state_dir, plan_dir, evidence_dir, page_dir, root):
    return manifest.write_manifest(
        level,
        slug,
        n,
        lesson_kind="recap" if n == 3 else "lesson",
        state_dir=state_dir,
        repo_root=root,
        plans_dir=plan_dir,
        evidence_dir=evidence_dir,
        position=1,
        site_dir=page_dir,
    )


def test_adapt_build_writes_pinned_lineage_and_refuses_stale_inputs(tmp_path, monkeypatch):
    """Defect class: adaptation loses its verified source locators, accepts unbound lineage, or hides source drift."""
    from scripts.build.fresh.adapt import load_selection, selection_path
    from scripts.curriculum.learner_state.planned import PlannedState
    from scripts.review.prompts.eligibility import pin_refusals

    level, slug, plans, evidence, state, pages = _fixture(tmp_path)
    lesson = yaml.safe_load((plans / f"{slug}.yaml").read_bytes())["lessons"][0]
    learner = PlannedState(level, 1, 1, (), {}, {}, {}, {}, 0)
    monkeypatch.setattr(manifest, "planned_state", lambda *a, **kw: learner)
    old = "curriculum/l2-uk-en/a1-v1/fixture-module/module.md"
    source = tmp_path / old
    source.parent.mkdir(parents=True)
    source.write_bytes(b"Title\nRead the example.\n")
    selected_file = tmp_path / selection_path(slug, 1)
    digest = lock.write(selected_file, json.dumps({
        "selection_schema": 1,
        "lesson": {"slug": slug, "position": 1, "n": 1},
        "prior": {"letters": [], "grammar": []},
        "files": {old: hashlib.sha256(source.read_bytes()).hexdigest()},
        "blocks": [{"id": "example", "path": old, "target": {"step": "s1"}, "lines": [2, 2]}],
        "fixes": {"D1": "Begin with a worked example."},
    }).encode())
    selection = load_selection(tmp_path, slug, lesson, learner)
    draft = {
        "status": "ok",
        "inputs": {},
        "steps": [{"id": "s1", "blocks": [{"kind": "tip", "text": "Read the worked example."}]}],
        "consolidation": {"activities": []}, "activities": [],
        "adapt_lineage": {"/steps/0/blocks/0": {"disposition": "adapted", "sources": ["example"]}},
    }
    with pytest.raises(ValueError, match="adapt_input_hash_mismatch"):
        selection.provenance(draft)
    draft["inputs"]["adapt_sha256"] = digest
    with pytest.raises(ValueError, match="adapt_fix_unclaimed"):
        selection.provenance(draft)
    draft["adapt_lineage"]["/steps/0/blocks/0"]["fixes"] = ["D1"]
    wrong = copy.deepcopy(draft)
    wrong["adapt_lineage"]["/steps/0/blocks/0"]["sources"] = ["other"]
    with pytest.raises(ValueError, match="adapt_block_unmapped"):
        selection.provenance(wrong)
    path = state / "lesson-1.provenance.yaml"
    provenance = yaml.safe_load(path.read_bytes())
    provenance["adapt"] = selection.provenance(draft)
    lock.write(path, lock.yaml_bytes(provenance))
    doc, _ = manifest.write_manifest(
        level, slug, 1, lesson_kind="lesson", state_dir=state, repo_root=tmp_path, plans_dir=plans,
        evidence_dir=evidence, position=1, site_dir=pages, adapt_sha256=digest,
    )
    pin = doc["inputs"]["provenance"]
    assert pin["sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()
    pinned = yaml.safe_load((tmp_path / pin["path"]).read_bytes())["adapt"]
    assert pinned["selection"]["sha256"] == digest
    assert pinned["lineage"] == {
        "/steps/0/blocks/0": {
            "disposition": "adapted", "sources": [{"id": "example", "path": old, "lines": [2, 2]}], "fixes": ["D1"],
        },
    }
    assert pin_refusals(doc, tmp_path) == []
    assert manifest.changed_inputs(doc, tmp_path) == []
    source.write_bytes(b"Title\nChanged after build.\n")
    assert manifest.changed_inputs(doc, tmp_path) == [
        {"input": "adapt.selection", "entry": pinned["selection"], "current_sha256": None},
    ]


def test_manifest_names_every_file_a_reviewer_receives(tmp_path, monkeypatch):
    level, slug, plan_dir, evidence_dir, state_dir, page_dir = _fixture(tmp_path)
    calls = []
    state = _fake_state({"level": "a1", "core_ids": {"W-1": {"position": 1, "lesson": 1}}}, cumulative_core_count=12)

    def planned(*args, **kwargs):
        calls.append(args)
        return state

    monkeypatch.setattr(manifest, "planned_state", planned)
    from scripts.build.fresh.immersion import compute_immersion_payload

    payloads = {}
    for n in (1, 2, 3):
        calls.clear()
        doc, _ = _write(level, slug, n, state_dir, plan_dir, evidence_dir, page_dir, tmp_path)
        assert len(calls) == 1  # one planned_state result feeds the identity hash and the materialized file
        Draft202012Validator(json.loads(manifest.SCHEMA.read_text(encoding="utf-8"))).validate(doc)
        inputs = doc["inputs"]
        for name in ("slice", "learner_state", "lesson", "provenance"):
            assert inputs[name]["sha256"] == hashlib.sha256((tmp_path / inputs[name]["path"]).read_bytes()).hexdigest()
        assert inputs["provenance"]["path"] == (
            f"curriculum/l2-uk-en/evidence/{level}/_state/{slug}/lesson-{n}.provenance.yaml"
        )
        # The shared plan, pack, word store and lessons lock reach the reviewer as this lesson's slice of them.
        assert doc["manifest_schema"] == 2 and not {"plan", "pack", "pack_lock", "words", "words_lock", "lessons_lock"} & set(inputs)
        assert inputs["slice"]["path"] == (
            f"curriculum/l2-uk-en/evidence/a1/_state/{slug}/lesson-{n}.inputs.{inputs['slice']['sha256']}.yaml"
        )
        sliced = yaml.safe_load((tmp_path / inputs["slice"]["path"]).read_bytes())
        assert sliced["plan"]["path"] == f"curriculum/l2-uk-en/lesson-plans/{level}/{slug}.yaml"
        assert sliced["plan"]["entry"] == yaml.safe_load((plan_dir / f"{slug}.yaml").read_bytes())["lessons"][n - 1]
        assert sliced["pack"]["path"] == f"curriculum/l2-uk-en/evidence/a1/{slug}.yaml"
        assert sliced["words"]["path"] == "curriculum/l2-uk-en/evidence/a1/_words.yaml"
        assert lock.check(tmp_path / sliced["pack"]["path"]) and lock.check(tmp_path / sliced["words"]["path"])
        assert sliced["lessons_lock"]["entry"]["entry_sha256"] == doc["lesson_lock_entry"]["entry_sha256"]
        state_path = tmp_path / inputs["learner_state"]["path"]
        assert inputs["learner_state"]["path"].endswith(f"/_state/{slug}/lesson-{n}.learner-state.yaml")
        assert lock.check(state_path)  # the sidecar
        document = yaml.safe_load(state_path.read_bytes())
        assert document["learner_state"] == state.to_dict()
        assert document["immersion"] == compute_immersion_payload(
            "a1", 1, n, cumulative_core_count=12, lesson_kind="recap" if n == 3 else "teach"
        ).to_dict()
        assert set(document["immersion"]["permitted_languages"]) >= {"narration", "activity_instruction", "gloss"}
        assert state_path.read_bytes() == lock.yaml_bytes(document)
        assert doc["learner_state"] == {"sha256": manifest.learner_state_sha256(state), "source": "planned_state"}
        assert doc["previous_attempt"] is None and doc["diff"] is None  # a first review
        assert [row["n"] for row in doc["upstream_lessons"]] == list(range(1, n))
        for row in doc["upstream_lessons"]:
            assert row["path"] == f"site/src/content/docs/a1/{slug}/{row['n']}.mdx"
            assert row["sha256"] == hashlib.sha256((tmp_path / row["path"]).read_bytes()).hexdigest()
        payloads[n] = state_path.read_bytes()
    assert doc["recap"] is True and len(doc["upstream_lessons"]) == 2  # the recap reviewer receives lessons 1..2
    # a byte-stable rerun: same manifest, same materialized state
    first = (state_dir / "lesson-3.manifest.yaml").read_bytes()
    _write(level, slug, 3, state_dir, plan_dir, evidence_dir, page_dir, tmp_path)
    assert (state_dir / "lesson-3.manifest.yaml").read_bytes() == first
    assert (state_dir / "lesson-3.learner-state.yaml").read_bytes() == payloads[3]


def _valid_review(review_id, attempt_id, digest):
    return {
        "review_schema": 1,
        "taxonomy": 1,
        "kind": "lesson",
        "attempt": {
            "review_id": review_id,
            "attempt_id": attempt_id,
            "manifest_sha256": digest,
            "previous_attempt_id": None,
        },
        "reviewer": {
            "resolved_model": "fixture-model",
            "harness": "fixture-harness",
            "family": "fixture-family",
            "prompt_sha256": "cd" * 32,
        },
        "checks": {"closing_shape": "clean"},
        "findings": [],
    }


def _rereview_setup(tmp_path, monkeypatch, *, review_id="rev-1", attempt_id="attempt-1"):
    """Lesson 2 reviewed once (a schema-valid review and a sidecar-verified ledger), then rebuilt with different text."""
    level, slug, plan_dir, evidence_dir, state_dir, page_dir = _fixture(tmp_path)
    monkeypatch.setattr(manifest, "planned_state", lambda *a, **kw: _fake_state())
    first, digest = _write(level, slug, 2, state_dir, plan_dir, evidence_dir, page_dir, tmp_path)
    review = state_dir / f"lesson-2.review.{attempt_id}.yaml"
    review.write_bytes(lock.yaml_bytes(_valid_review(review_id, attempt_id, digest)))
    # The previous ledger lives in the receipt store under the state root, never in the checkout.
    monkeypatch.setenv("LU_STATE_ROOT", str(tmp_path))
    ledger = tmp_path / "batch_state" / "review-receipts" / review_id / f"{attempt_id}.jsonl"
    receipts_ledger.create_empty_ledger(ledger)

    def entry(path):
        return {"path": path.relative_to(tmp_path).as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}

    previous = {"attempt_id": attempt_id, "review": entry(review), "ledger": entry(ledger)}
    (page_dir / "2.mdx").write_text("# Lesson 2\nNew sentence.\n", encoding="utf-8")
    return (level, slug, plan_dir, evidence_dir, state_dir, page_dir), first, previous, review


def test_a_re_review_manifest_pins_the_previous_findings_and_a_real_diff(tmp_path, monkeypatch):
    (level, slug, plan_dir, evidence_dir, state_dir, page_dir), first, previous, _review = _rereview_setup(
        tmp_path, monkeypatch
    )
    doc, digest = manifest.write_manifest(
        level,
        slug,
        2,
        lesson_kind="lesson",
        state_dir=state_dir,
        repo_root=tmp_path,
        plans_dir=plan_dir,
        evidence_dir=evidence_dir,
        position=1,
        site_dir=page_dir,
        previous_attempt=previous,
    )
    Draft202012Validator(json.loads(manifest.SCHEMA.read_text(encoding="utf-8"))).validate(doc)
    assert doc["previous_attempt"] == previous
    diff_path = tmp_path / doc["diff"]["path"]
    assert diff_path.name == f"lesson-2.diff.attempt-1.{doc['diff']['sha256'][:16]}.patch"
    assert doc["diff"] == {
        "path": diff_path.relative_to(tmp_path).as_posix(),
        "sha256": hashlib.sha256(diff_path.read_bytes()).hexdigest(),
    }
    text = diff_path.read_text(encoding="utf-8")
    assert "+New sentence." in text and " # Lesson 2" in text
    assert f"@{first['inputs']['lesson']['sha256'][:12]}" in text
    assert doc["inputs"]["lesson"]["sha256"] != first["inputs"]["lesson"]["sha256"]
    # a byte-stable rerun of the same re-review
    manifest.write_manifest(
        level,
        slug,
        2,
        lesson_kind="lesson",
        state_dir=state_dir,
        repo_root=tmp_path,
        plans_dir=plan_dir,
        evidence_dir=evidence_dir,
        position=1,
        site_dir=page_dir,
        previous_attempt=previous,
    )
    assert (state_dir / "lesson-2.manifest.sha256").read_text(encoding="ascii") == f"{digest}\n"


@pytest.mark.parametrize("target", ["review", "ledger", "lesson_snapshot"])
def test_a_tampered_previous_attempt_input_is_refused(tmp_path, monkeypatch, target):
    (level, slug, plan_dir, evidence_dir, state_dir, page_dir), first, previous, review = _rereview_setup(
        tmp_path, monkeypatch
    )
    victim = {
        "review": review,
        "ledger": tmp_path / previous["ledger"]["path"],
        "lesson_snapshot": manifest.lesson_snapshot_path(state_dir, 2, first["inputs"]["lesson"]["sha256"]),
    }[target]
    victim.write_bytes(victim.read_bytes() + b"tampered\n")
    with pytest.raises(manifest.ManifestInputError) as refused:
        manifest.write_manifest(
            level,
            slug,
            2,
            lesson_kind="lesson",
            state_dir=state_dir,
            repo_root=tmp_path,
            plans_dir=plan_dir,
            evidence_dir=evidence_dir,
            position=1,
            site_dir=page_dir,
            previous_attempt=previous,
        )
    assert refused.value.path == victim.relative_to(tmp_path).as_posix()


def test_a_previous_attempt_at_the_wrong_path_is_refused(tmp_path, monkeypatch):
    (level, slug, plan_dir, evidence_dir, state_dir, page_dir), _first, previous, _review = _rereview_setup(
        tmp_path, monkeypatch
    )
    previous["ledger"]["path"] = "batch_state/review-receipts/other/attempt-1.jsonl"
    with pytest.raises(manifest.ManifestInputError, match="not at its expected path"):
        manifest.write_manifest(
            level,
            slug,
            2,
            lesson_kind="lesson",
            state_dir=state_dir,
            repo_root=tmp_path,
            plans_dir=plan_dir,
            evidence_dir=evidence_dir,
            position=1,
            site_dir=page_dir,
            previous_attempt=previous,
        )


def _rereview(level, slug, plan_dir, evidence_dir, state_dir, page_dir, tmp_path, previous):
    return manifest.write_manifest(
        level,
        slug,
        2,
        lesson_kind="lesson",
        state_dir=state_dir,
        repo_root=tmp_path,
        plans_dir=plan_dir,
        evidence_dir=evidence_dir,
        position=1,
        site_dir=page_dir,
        previous_attempt=previous,
    )


def _repin(tmp_path, previous, key, path):
    previous[key] = {
        "path": path.relative_to(tmp_path).as_posix(),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }


def test_a_previous_review_that_breaks_the_review_schema_is_refused(tmp_path, monkeypatch):
    setup, _first, previous, review = _rereview_setup(tmp_path, monkeypatch)
    document = yaml.safe_load(review.read_bytes())
    del document["findings"]
    review.write_bytes(lock.yaml_bytes(document))
    _repin(tmp_path, previous, "review", review)
    with pytest.raises(manifest.ManifestInputError, match=r"does not conform to review-v1.*findings") as refused:
        _rereview(*setup, tmp_path, previous)
    assert refused.value.path == review.relative_to(tmp_path).as_posix()


def test_a_previous_ledger_without_a_sidecar_is_refused(tmp_path, monkeypatch):
    setup, _first, previous, _review = _rereview_setup(tmp_path, monkeypatch)
    ledger = tmp_path / previous["ledger"]["path"]
    ledger.write_text('{"receipt": 1}\n', encoding="utf-8")
    receipts_ledger._sidecar(ledger).unlink()
    _repin(tmp_path, previous, "ledger", ledger)
    with pytest.raises(manifest.ManifestInputError, match=r"previous ledger not verified.*sidecar missing"):
        _rereview(*setup, tmp_path, previous)


def test_a_previous_ledger_whose_sidecar_does_not_verify_is_refused(tmp_path, monkeypatch):
    setup, _first, previous, _review = _rereview_setup(tmp_path, monkeypatch)
    ledger = tmp_path / previous["ledger"]["path"]
    ledger.write_text('{"receipt_id": "r-1"}\n', encoding="utf-8")
    receipts_ledger._sidecar(ledger).write_text("0" * 64 + "\n", encoding="ascii")  # covers other bytes
    _repin(tmp_path, previous, "ledger", ledger)
    with pytest.raises(manifest.ManifestInputError, match=r"previous ledger not verified.*sidecar mismatch"):
        _rereview(*setup, tmp_path, previous)


def test_two_rebuilds_against_one_previous_attempt_keep_their_own_diffs(tmp_path, monkeypatch):
    setup, _first, previous, _review = _rereview_setup(tmp_path, monkeypatch)
    page_dir = setup[-1]
    docs = [_rereview(*setup, tmp_path, previous)[0]]
    (page_dir / "2.mdx").write_text("# Lesson 2\nA different sentence.\n", encoding="utf-8")
    docs.append(_rereview(*setup, tmp_path, previous)[0])
    first_diff, second_diff = (doc["diff"] for doc in docs)
    assert first_diff["path"] != second_diff["path"]
    for diff in (first_diff, second_diff):
        assert hashlib.sha256((tmp_path / diff["path"]).read_bytes()).hexdigest() == diff["sha256"]
    assert b"+New sentence." in (tmp_path / first_diff["path"]).read_bytes()
    assert b"+A different sentence." in (tmp_path / second_diff["path"]).read_bytes()


def test_a_different_diff_at_an_existing_content_address_is_refused(tmp_path):
    state_dir = tmp_path / "curriculum/l2-uk-en/evidence/a1/_state/s"
    path = manifest._write_diff(tmp_path, state_dir, 2, "attempt-1", b"one\n")
    assert manifest._write_diff(tmp_path, state_dir, 2, "attempt-1", b"one\n") == path  # identical bytes reused
    path.write_bytes(b"other\n")
    with pytest.raises(manifest.ManifestInputError, match="diff path collision"):
        manifest._write_diff(tmp_path, state_dir, 2, "attempt-1", b"one\n")


def test_the_manifest_and_the_writer_prompt_share_one_immersion_payload_under_a_waiver(tmp_path, monkeypatch):
    from scripts.build.fresh import cli, module

    level, slug, plan_dir, evidence_dir, state_dir, page_dir = _fixture(tmp_path)
    plan = yaml.safe_load((plan_dir / f"{slug}.yaml").read_bytes())
    paths = {
        "plan": plan_dir / f"{slug}.yaml",
        "pack": evidence_dir / f"{slug}.yaml",
        "words": evidence_dir / "_words.yaml",
        "lock": state_dir / "lessons.lock.yaml",
        "state_dir": evidence_dir / "_state",
    }
    waived = _fake_state({"level": "a1"}, cumulative_core_count=4)
    waived.waiver = "waived: prior_plans_missing (missing positions: [1])"
    monkeypatch.setattr(
        cli, "_load_lesson_data", lambda _l, _s, n, **_kw: (plan, plan["lessons"][n - 1], {}, {}, paths)
    )
    monkeypatch.setattr(
        cli,
        "_compute_input_hashes",
        lambda *a: {
            k: "0" * 64
            for k in ("plan_sha256", "pack_lock", "words_lock", "lesson_lock_entry_sha256", "learner_state_sha256")
        },
    )
    monkeypatch.setattr(cli, "_load_cited_records", lambda *a: {})
    monkeypatch.setattr(module, "planned_state", lambda *a, **kw: waived)
    monkeypatch.setattr(manifest, "planned_state", lambda *a, **kw: waived)
    seen = {}

    def render(_entry, **kw):
        seen["immersion"] = kw["immersion"]
        return "prompt"

    monkeypatch.setattr(module, "render_lesson_prompt", render)
    monkeypatch.setattr(
        module, "check_rendered_prompt", lambda *a, **kw: type("Result", (), {"passed": True, "errors": []})()
    )
    module.build_module(level, slug, repo_root=tmp_path, lesson_n=1)
    doc, _ = _write(level, slug, 1, state_dir, plan_dir, evidence_dir, page_dir, tmp_path)
    materialized = yaml.safe_load((tmp_path / doc["inputs"]["learner_state"]["path"]).read_bytes())["immersion"]
    assert seen["immersion"].waiver == waived.waiver
    assert materialized == seen["immersion"].to_dict()


def test_a_pack_or_word_store_that_disagrees_with_its_lock_fails_naming_it(tmp_path, monkeypatch):
    level, slug, plan_dir, evidence_dir, state_dir, page_dir = _fixture(tmp_path)
    monkeypatch.setattr(manifest, "planned_state", lambda *a, **kw: _fake_state())
    for target in (evidence_dir / f"{slug}.yaml", evidence_dir / "_words.yaml"):
        original = target.read_bytes()
        target.write_bytes(original + b"# edited without rewriting the lock\n")
        with pytest.raises(manifest.ManifestInputError, match="lock mismatch") as exc:
            _write(level, slug, 1, state_dir, plan_dir, evidence_dir, page_dir, tmp_path)
        assert exc.value.path == target.relative_to(tmp_path).as_posix()
        assert target.name in str(exc.value)
        target.write_bytes(original)
    _write(level, slug, 1, state_dir, plan_dir, evidence_dir, page_dir, tmp_path)


def test_a_changed_pack_or_state_gives_a_different_manifest(tmp_path, monkeypatch):
    level, slug, plan_dir, evidence_dir, state_dir, page_dir = _fixture(tmp_path)
    current = {"state": _fake_state({"a": 1})}
    monkeypatch.setattr(manifest, "planned_state", lambda *a, **kw: current["state"])
    _, first = _write(level, slug, 1, state_dir, plan_dir, evidence_dir, page_dir, tmp_path)
    # lock rewritten: the record lesson 1 cites changed, so its slice of the store did
    lock.write(evidence_dir / "_words.yaml", lock.yaml_bytes({"words": [{"id": "W-1", "lemma": "changed"}]}))
    _, second = _write(level, slug, 1, state_dir, plan_dir, evidence_dir, page_dir, tmp_path)
    assert second != first
    current["state"] = _fake_state({"a": 2})
    doc, third = _write(level, slug, 1, state_dir, plan_dir, evidence_dir, page_dir, tmp_path)
    assert third not in {first, second}
    assert yaml.safe_load((tmp_path / doc["inputs"]["learner_state"]["path"]).read_bytes())["learner_state"] == {"a": 2}


def test_lesson_manifest_ignores_other_lessons_input_edits(tmp_path, monkeypatch):
    """Defect class: an edit to another lesson's plan, pack or lock entry re-stales an approved lesson's review (#13803).

    A lesson manifest pins only its own slice of the module plan, evidence pack, word store and lessons lock. An edit
    confined to lesson 3 leaves the lesson 1 and 2 manifests current and byte-identical when rewritten; an edit to
    lesson 2's own plan entry stales and changes lesson 2's manifest and leaves lesson 1's alone.
    """
    level, slug, plan_dir, evidence_dir, state_dir, page_dir = _fixture(tmp_path)
    monkeypatch.setattr(manifest, "planned_state", lambda *a, **kw: _fake_state())

    def write(n):
        return _write(level, slug, n, state_dir, plan_dir, evidence_dir, page_dir, tmp_path)

    approved = {n: write(n) for n in (1, 2)}
    plan_path = plan_dir / f"{slug}.yaml"
    plan = yaml.safe_load(plan_path.read_bytes())
    plan["lessons"][2]["title"] = "Lesson 3, revised"
    plan["lessons"][2]["steps"][0]["evidence"] = ["W-1", "T-3"]
    plan["version"], plan["changelog"] = "99.0", ["99.0: revise lesson 3"]
    plan_path.write_bytes(lock.yaml_bytes(plan))
    lock.write(evidence_dir / f"{slug}.yaml", lock.yaml_bytes({"texts": [{"id": "T-3", "text": "lesson 3 only"}]}))
    lock.write(evidence_dir / "_words.yaml", lock.yaml_bytes({"words": [{"id": "W-3", "lemma": "lesson 3 only"}]}))
    lessons_lock = state_dir / "lessons.lock.yaml"
    entries = yaml.safe_load(lessons_lock.read_bytes())
    entries["lessons"][2]["entry_sha256"] = "9" * 64
    lessons_lock.write_bytes(lock.yaml_bytes(entries))
    for n, (doc, digest) in approved.items():
        assert manifest.changed_inputs(doc, tmp_path) == []
        assert write(n)[1] == digest

    plan["lessons"][1]["title"] = "Lesson 2, revised"
    plan_path.write_bytes(lock.yaml_bytes(plan))
    assert [change["input"] for change in manifest.changed_inputs(approved[2][0], tmp_path)] == ["slice.plan"]
    assert write(2)[1] != approved[2][1]
    assert manifest.changed_inputs(approved[1][0], tmp_path) == [] and write(1)[1] == approved[1][1]


def test_changed_lesson_provenance_stales_the_manifest_and_closure(tmp_path, monkeypatch):
    level, slug, plan_dir, evidence_dir, state_dir, page_dir = _fixture(tmp_path)
    monkeypatch.setattr(manifest, "planned_state", lambda *a, **kw: _fake_state())
    doc, digest = _write(level, slug, 1, state_dir, plan_dir, evidence_dir, page_dir, tmp_path)
    provenance_path = tmp_path / doc["inputs"]["provenance"]["path"]
    provenance_path.write_bytes(provenance_path.read_bytes() + b"\n")
    assert [change["input"] for change in manifest.changed_inputs(doc, tmp_path)] == ["inputs.provenance"]
    closure = compute_closure(
        level, slug, [{"n": 1, "kind": "lesson"}], repo_root=tmp_path, state_dir=state_dir, site_dir=page_dir
    )
    assert any(row["manifest_sha256"] == digest and row["input"] == "inputs.provenance" for row in closure["stale"])


def test_an_earlier_plans_letter_order_change_stales_an_existing_lesson_manifest(tmp_path):
    """A lesson manifest records the planned learner state; reordering an earlier plan's letters stales it (#9182).

    The saved state file and every pin keep their bytes, so only the recomputed identity can see the change.
    """
    from scripts.curriculum.learner_state.planned import planned_state
    from tests.curriculum.learner_state.test_planned import _setup_synthetic_curriculum, _write_yaml

    plans_dir, evidence_dir = _setup_synthetic_curriculum(tmp_path)
    level, slug, n = "a1", "module-two", 1
    state = planned_state(level, 2, n, allow_missing_prior=True, plans_dir=plans_dir, evidence_dir=evidence_dir)
    assert list(state.letters) == ["А", "Б"]
    state_dir = evidence_dir / "_state" / slug
    doc = {
        "kind": "lesson",
        "level": level,
        "slug": slug,
        "lesson": n,
        "inputs": {
            "learner_state": manifest.materialize_learner_state(
                state_dir / f"lesson-{n}.learner-state.yaml", manifest.learner_state_document(state), tmp_path
            )
        },
        "learner_state": {"sha256": manifest.learner_state_sha256(state), "source": "planned_state"},
    }
    content = lock.yaml_bytes(doc)
    digest = hashlib.sha256(content).hexdigest()
    (state_dir / "manifests" / f"lesson-{n}").mkdir(parents=True)
    (state_dir / "manifests" / f"lesson-{n}" / f"{digest}.yaml").write_bytes(content)
    (tmp_path / "site/src/content/docs" / level / slug).mkdir(parents=True)

    def closure_stale():
        return compute_closure(level, slug, [{"n": n, "kind": "lesson"}], repo_root=tmp_path, state_dir=state_dir)[
            "stale"
        ]

    assert manifest.changed_inputs(doc, tmp_path) == []
    assert closure_stale() == []

    earlier = plans_dir / "module-one.yaml"
    plan = yaml.safe_load(earlier.read_text(encoding="utf-8"))
    plan["lessons"][0]["inventory"]["phonetics"]["letters"] = ["Б", "А"]
    _write_yaml(earlier, plan)
    reordered = planned_state(level, 2, n, allow_missing_prior=True, plans_dir=plans_dir, evidence_dir=evidence_dir)
    assert list(reordered.letters) == ["Б", "А"] and reordered.letters.keys() == state.letters.keys()

    (change,) = manifest.changed_inputs(doc, tmp_path)
    assert change == {
        "input": "learner_state",
        "entry": {"path": doc["inputs"]["learner_state"]["path"], "sha256": doc["learner_state"]["sha256"]},
        "current_sha256": manifest.learner_state_sha256(reordered),
    }
    (row,) = closure_stale()
    assert (row["manifest_sha256"], row["input"], row["current_sha256"]) == (
        digest,
        "learner_state",
        manifest.learner_state_sha256(reordered),
    )


def test_manifest_history_and_closure_preserve_stale_attempts(tmp_path, monkeypatch):
    level, slug, plan_dir, evidence_dir, state_dir, page_dir = _fixture(tmp_path)
    monkeypatch.setattr(manifest, "planned_state", lambda *a, **kw: _fake_state({"b": 2, "a": 1}))
    assert manifest.learner_state_sha256(type("State", (), {"to_dict": lambda self: {"a": 1, "b": 2}})()) == (
        hashlib.sha256(b'{"a":1,"b":2}').hexdigest()
    )
    old = {}
    for n in (1, 2, 3):
        _, old[n] = manifest.write_manifest(
            level,
            slug,
            n,
            lesson_kind="recap" if n == 3 else "lesson",
            state_dir=state_dir,
            repo_root=tmp_path,
            plans_dir=plan_dir,
            evidence_dir=evidence_dir,
            position=1,
            site_dir=page_dir,
        )
        data = yaml.safe_load((state_dir / f"lesson-{n}.manifest.yaml").read_text(encoding="utf-8"))
        Draft202012Validator(json.loads(manifest.SCHEMA.read_text(encoding="utf-8"))).validate(data)
        assert data["recap"] is (n == 3)
        digest_path = tmp_path / data["module_digest"]["path"]
        assert data["module_digest"]["sha256"] == hashlib.sha256(digest_path.read_bytes()).hexdigest()
        assert data["review_eligible"] is True and data["blocked_by"] == []
        assert data["digest_generator_version"] == GENERATOR_VERSION
        assert check_digest(level, slug, n, repo_root=tmp_path)[0] == digest_path
        assert [row["n"] for row in data["upstream_lessons"]] == list(range(1, n))
    lessons = [{"n": n, "kind": "recap" if n == 3 else "teach"} for n in (1, 2, 3)]
    clean = compute_closure(level, slug, lessons, repo_root=tmp_path, state_dir=state_dir, site_dir=page_dir)
    assert clean["stale"] == []
    (page_dir / "1.mdx").write_text("# Lesson 1 changed\n", encoding="utf-8")
    observed_path = state_dir / "lesson-1.observed.yaml"
    observed = yaml.safe_load(observed_path.read_text(encoding="utf-8"))
    observed["records"].append({"id": "W-1", "role": "exposed", "forms": []})
    lock.write(observed_path, lock.yaml_bytes(observed))
    old_digest = yaml.safe_load((state_dir / "lesson-3.manifest.yaml").read_text(encoding="utf-8"))["module_digest"][
        "sha256"
    ]
    for n in (1, 2, 3):
        manifest.write_manifest(
            level,
            slug,
            n,
            lesson_kind="recap" if n == 3 else "lesson",
            state_dir=state_dir,
            repo_root=tmp_path,
            plans_dir=plan_dir,
            evidence_dir=evidence_dir,
            position=1,
            site_dir=page_dir,
        )
    changed = compute_closure(level, slug, lessons, repo_root=tmp_path, state_dir=state_dir, site_dir=page_dir)
    new_digest = yaml.safe_load((state_dir / "lesson-3.manifest.yaml").read_text(encoding="utf-8"))["module_digest"][
        "sha256"
    ]
    assert new_digest != old_digest
    upstream = [row for row in changed["stale"] if row["input"].startswith("upstream_lessons[")]
    assert {(row["n"], row["manifest_sha256"]) for row in upstream} == {(2, old[2]), (3, old[3])}
    assert all(row["upstream"] == 1 for row in upstream)
    # the superseded lesson 1 attempt pinned the lesson text that has since changed; nothing else is stale
    assert {(row["n"], row["manifest_sha256"], row["input"]) for row in changed["stale"] if row not in upstream} >= {
        (1, old[1], "inputs.lesson")
    }
    assert all(row["manifest_sha256"] in set(old.values()) for row in changed["stale"])


def _closure_of_three(tmp_path, monkeypatch):
    level, slug, plan_dir, evidence_dir, state_dir, page_dir = _fixture(tmp_path)
    monkeypatch.setattr(manifest, "planned_state", lambda *a, **kw: _fake_state({"a": 1}))
    for n in (1, 2, 3):
        _write(level, slug, n, state_dir, plan_dir, evidence_dir, page_dir, tmp_path)
    lessons = [{"n": n, "kind": "recap" if n == 3 else "teach"} for n in (1, 2, 3)]

    def closure():
        return compute_closure(level, slug, lessons, repo_root=tmp_path, state_dir=state_dir, site_dir=page_dir)

    assert closure()["stale"] == []
    return evidence_dir, state_dir, slug, closure


@pytest.mark.parametrize("which", ["pack", "words", "learner_state"])
def test_closure_goes_stale_when_a_pinned_input_changes_and_names_it(tmp_path, monkeypatch, which):
    evidence_dir, state_dir, slug, closure = _closure_of_three(tmp_path, monkeypatch)
    target = {
        "pack": evidence_dir / f"{slug}.yaml",
        "words": evidence_dir / "_words.yaml",
        "learner_state": state_dir / "lesson-2.learner-state.yaml",
    }[which]
    before = hashlib.sha256(target.read_bytes()).hexdigest()
    if which == "learner_state":
        lock.write(target, target.read_bytes() + b"# reviewed change, lock rewritten\n")  # the lock agrees: still stale
    else:  # every lesson cites W-1; the shared file is pinned by each lesson's slice of it (#13803)
        lock.write(target, lock.yaml_bytes({"texts" if which == "pack" else "words": [{"id": "W-1", "text": "new"}]}))
    stale = closure()["stale"]
    named = {(row["n"], row["input"]) for row in stale}
    if which == "learner_state":
        assert named == {(2, "inputs.learner_state")}
        row = next(row for row in stale if row["input"] == "inputs.learner_state")
        assert row["recorded_sha256"] == before
        assert row["current_sha256"] == hashlib.sha256(target.read_bytes()).hexdigest()
    else:
        assert named == {(n, f"slice.{which}") for n in (1, 2, 3)}
        row = next(row for row in stale if row["input"] == f"slice.{which}")
        assert row["current_sha256"] not in {None, row["recorded_sha256"]}
    assert row["path"] == target.relative_to(tmp_path).as_posix()
    assert "upstream" not in row


def _rereview_closure(tmp_path, monkeypatch):
    (level, slug, plan_dir, evidence_dir, state_dir, page_dir), _first, previous, review = _rereview_setup(
        tmp_path, monkeypatch
    )
    doc, digest = manifest.write_manifest(
        level,
        slug,
        2,
        lesson_kind="lesson",
        state_dir=state_dir,
        repo_root=tmp_path,
        plans_dir=plan_dir,
        evidence_dir=evidence_dir,
        position=1,
        site_dir=page_dir,
        previous_attempt=previous,
    )

    def stale_of_rereview():
        result = compute_closure(
            level, slug, [{"n": 2, "kind": "lesson"}], repo_root=tmp_path, state_dir=state_dir, site_dir=page_dir
        )
        return [row for row in result["stale"] if row["manifest_sha256"] == digest]

    assert stale_of_rereview() == []
    return doc, review, stale_of_rereview


@pytest.mark.parametrize("location", ["module_digest", "diff", "previous_attempt.review", "previous_attempt.ledger"])
def test_closure_goes_stale_when_a_pin_outside_inputs_changes(tmp_path, monkeypatch, location):
    doc, _review, stale_of_rereview = _rereview_closure(tmp_path, monkeypatch)
    entry = doc
    for part in location.split("."):
        entry = entry[part]
    target = tmp_path / entry["path"]
    target.write_bytes(target.read_bytes() + b"\nchanged after the manifest pinned it\n")
    (row,) = stale_of_rereview()
    assert (row["input"], row["path"], row["recorded_sha256"]) == (location, entry["path"], entry["sha256"])
    assert row["current_sha256"] == hashlib.sha256(target.read_bytes()).hexdigest()


def test_a_new_pinned_field_anywhere_is_detected_without_code_changes(tmp_path):
    (tmp_path / "notes").mkdir()
    for name in ("a.txt", "b.txt", "c.txt"):
        (tmp_path / "notes" / name).write_text(name, encoding="utf-8")

    def pin(name):
        return {"path": f"notes/{name}", "sha256": hashlib.sha256(name.encode()).hexdigest()}

    doc = {
        "future_top_level": pin("a.txt"),
        "future_section": {"nested": [pin("b.txt"), {"deeper": pin("c.txt")}]},
        "not_a_pin": {"path": "notes/a.txt", "entry_sha256": "0" * 64},
    }
    assert manifest.changed_inputs(doc, tmp_path) == []
    (tmp_path / "notes" / "a.txt").write_text("edited", encoding="utf-8")
    (tmp_path / "notes" / "c.txt").unlink()
    assert {(row["input"], row["current_sha256"] is None) for row in manifest.changed_inputs(doc, tmp_path)} == {
        ("future_top_level", False),
        ("future_section.nested[1].deeper", True),
    }


def test_closure_reports_a_deleted_pinned_input_as_missing(tmp_path, monkeypatch):
    _, state_dir, _, closure = _closure_of_three(tmp_path, monkeypatch)
    (state_dir / "lesson-3.learner-state.yaml").unlink()
    (row,) = closure()["stale"]
    assert (row["n"], row["input"], row["current_sha256"]) == (3, "inputs.learner_state", None)


def test_style_card_sidecar_mismatch_fails_manifest(tmp_path, monkeypatch):
    level, slug, plan_dir, evidence_dir, state_dir, page_dir = _fixture(tmp_path)
    monkeypatch.setattr(manifest, "planned_state", lambda *a, **kw: _fake_state())
    (tmp_path / "docs/style-cards/a1.sha256").write_text("0" * 64 + "\n", encoding="ascii")
    with pytest.raises(ValueError, match="style card sidecar mismatch"):
        manifest.write_manifest(
            level,
            slug,
            1,
            lesson_kind="lesson",
            state_dir=state_dir,
            repo_root=tmp_path,
            plans_dir=plan_dir,
            evidence_dir=evidence_dir,
            position=1,
            site_dir=page_dir,
        )
    assert not (state_dir / "lesson-1.manifest.yaml").exists()


def test_digest_path_guard_rejects_override_and_outside_path(tmp_path):
    level, slug, _plan_dir, evidence_dir, state_dir, page_dir = _fixture(tmp_path)
    outside = tmp_path.parent / "other-plan-directory"
    with pytest.raises(manifest.ManifestInputError, match="digest_path_mismatch") as exc:
        manifest.write_manifest(
            level,
            slug,
            1,
            lesson_kind="lesson",
            state_dir=state_dir,
            repo_root=tmp_path,
            plans_dir=outside,
            evidence_dir=evidence_dir,
            position=1,
            site_dir=page_dir,
        )
    assert exc.value.path == outside.resolve().as_posix()
    assert not (state_dir / "lesson-1.manifest.yaml").exists()
    assert not (state_dir / "digest-upto-1.yaml").exists()


def test_successful_manifest_clears_stale_check_12_error(tmp_path, monkeypatch):
    level, slug, plan_dir, evidence_dir, state_dir, page_dir = _fixture(tmp_path)
    monkeypatch.setattr(manifest, "planned_state", lambda *a, **kw: _fake_state())
    manifest.write_manifest_error(state_dir, 1, "old failure", "docs/style-cards/a1.sha256", "2026-01-01T00:00:00Z")
    manifest.write_manifest(
        level,
        slug,
        1,
        lesson_kind="lesson",
        state_dir=state_dir,
        repo_root=tmp_path,
        plans_dir=plan_dir,
        evidence_dir=evidence_dir,
        position=1,
        site_dir=page_dir,
    )
    assert not (state_dir / "lesson-1.manifest-error.yaml").exists()


def test_manifest_hashes_all_imported_activity_data_sorted(tmp_path, monkeypatch):
    level, slug, plan_dir, evidence_dir, state_dir, page_dir = _fixture(tmp_path)
    monkeypatch.setattr(manifest, "planned_state", lambda *a, **kw: _fake_state())
    data_dir = tmp_path / "site/src/data"
    data_dir.mkdir(parents=True)
    for name in ("activity-z.json", "activity-a.json"):
        (data_dir / name).write_text("{}\n", encoding="utf-8")
    (page_dir / "1.mdx").write_text(
        'import z from "@site/src/data/activity-z.json";\nimport a from "@site/src/data/activity-a.json";\n',
        encoding="utf-8",
    )
    doc, _ = manifest.write_manifest(
        level,
        slug,
        1,
        lesson_kind="lesson",
        state_dir=state_dir,
        repo_root=tmp_path,
        plans_dir=plan_dir,
        evidence_dir=evidence_dir,
        position=1,
        site_dir=page_dir,
    )
    assert [item["path"] for item in doc["inputs"]["activity_data"]] == [
        "site/src/data/activity-a.json",
        "site/src/data/activity-z.json",
    ]
    (data_dir / "activity-a.json").unlink()
    with pytest.raises(FileNotFoundError, match=r"activity-a\.json"):
        manifest.write_manifest(
            level,
            slug,
            1,
            lesson_kind="lesson",
            state_dir=state_dir,
            repo_root=tmp_path,
            plans_dir=plan_dir,
            evidence_dir=evidence_dir,
            position=1,
            site_dir=page_dir,
        )


def test_success_snapshot_controls_draft_reuse(tmp_path):
    draft = tmp_path / "lesson-1.draft.yaml"
    draft.write_text("lesson: one\n", encoding="utf-8")
    keys = ("plan_sha256", "pack_lock", "words_lock", "card_sha256", "prompt_sha256")
    inputs = {key: "a" * 64 for key in keys}
    path = tmp_path / "lesson-1.regeneration.yaml"
    record_success(
        path,
        "fixture-module",
        1,
        {**inputs, "draft_sha256": hashlib.sha256(draft.read_bytes()).hexdigest()},
        at="2026-01-01T00:00:00Z",
    )
    ledger = load_ledger(path, "fixture-module", 1)
    assert draft_is_current(ledger, draft, inputs)
    assert not draft_is_current(ledger, draft, {**inputs, "prompt_sha256": "b" * 64})
    record_failure(
        path,
        "fixture-module",
        1,
        {"check": 11, "reason": "render_failed", "layer": "engine"},
        inputs,
        at="2026-01-02T00:00:00Z",
    )
    ledger = load_ledger(path, "fixture-module", 1)
    assert ledger["attempts"][0]["failed_check"] == 11
    assert not draft_is_current(ledger, draft, inputs)


@pytest.mark.parametrize("prior_failures", [0, 2])
@pytest.mark.parametrize(
    "failure_kind", ["refusal", "real_refusal", "timeout", "harvest", "configuration", "invalid_reply"]
)
@pytest.mark.parametrize("exhaust_harness", [False, True])
def test_module_writer_budget_counts_only_delivered_content(
    tmp_path, monkeypatch, prior_failures, failure_kind, exhaust_harness
):
    from scripts.build.fresh import cli, module
    from scripts.build.fresh.preflight import PreflightResult
    from scripts.build.fresh.regeneration import writer_inputs
    from scripts.build.fresh.writer import WriterCallError, WriterHarnessError
    from tests.build.test_fresh_runner import _fixture as lesson_fixture

    level, slug, plan_dir, evidence_dir, state, _ = _fixture(tmp_path)
    draft, plan, pack, words = lesson_fixture()
    entry = plan["lessons"][0]
    paths = {
        "plan": plan_dir / f"{slug}.yaml",
        "pack": evidence_dir / f"{slug}.yaml",
        "words": evidence_dir / "_words.yaml",
        "state_dir": evidence_dir / "_state",
    }
    hashes = {
        key: "a" * 64
        for key in ("plan_sha256", "pack_lock", "words_lock", "lesson_lock_entry_sha256", "learner_state_sha256")
    }
    monkeypatch.setattr(cli, "_load_lesson_data", lambda *a, **kw: (plan, entry, pack, words, paths))
    monkeypatch.setattr(cli, "_compute_input_hashes", lambda *a: hashes.copy())
    monkeypatch.setattr(cli, "_load_cited_records", lambda *a: {})
    monkeypatch.setattr(module, "planned_state", lambda *a, **kw: object())
    monkeypatch.setattr(module, "render_lesson_prompt", lambda *a, **kw: "fixture prompt")
    monkeypatch.setattr(module, "check_rendered_prompt", lambda *a, **kw: type("Check", (), {"passed": True})())
    monkeypatch.setattr(module, "lesson_immersion_payload", lambda *a, **kw: {})
    monkeypatch.setattr(
        module,
        "preflight_lesson",
        lambda *a, **kw: PreflightResult(passed=True, status="ok", gaps=[], homographs=[], homograph_count=0),
    )
    inputs = writer_inputs(
        hashes,
        hashlib.sha256((tmp_path / "docs/style-cards/a1.md").read_bytes()).hexdigest(),
        hashlib.sha256(b"fixture prompt").hexdigest(),
    )
    ledger_path = state / "lesson-1.regeneration.yaml"
    for check in range(1, prior_failures + 1):
        record_failure(ledger_path, slug, 1, {"check": check, "layer": "writer", "reason": f"check {check}"}, inputs)
    before = ledger_path.read_bytes() if ledger_path.exists() else None
    errors = {
        "refusal": WriterHarnessError("dispatch.py dispatch refused"),
        "timeout": WriterHarnessError("dispatch.py wait timed out"),
        "harvest": OSError("result unavailable"),
        "configuration": ValueError(f"invalid seat: {tmp_path / 'state/writer.yaml'} /home/private-user/config.yaml"),
        "invalid_reply": WriterCallError(f"Failed to parse writer output as YAML: {tmp_path / 'state/reply.yaml'}"),
    }
    attempts = []

    def failing_writer(**kw):
        attempts.append(kw["attempt"])
        if failure_kind == "real_refusal":
            from scripts.build.fresh.writer import dispatch_writer

            def fail_launch(*a, **kw):
                raise OSError("transport failed")

            monkeypatch.setattr("scripts.build.fresh.writer.subprocess.run", fail_launch)
            return dispatch_writer(**kw)
        raise errors[failure_kind]

    rounds = 5 if exhaust_harness else 2
    for index in range(rounds if failure_kind != "invalid_reply" else 1):
        report = module.build_module(
            level, slug, repo_root=tmp_path, lesson_n=1, writer_seat="codex:fixture", writer_dispatch=failing_writer
        )
        lesson = report["lessons"][0]
        state_text = (state / "module.build.yaml").read_text()
        state_text += "".join(path.read_text() for path in state.glob("lesson-1.*ration.yaml"))
        state_text += "".join(path.read_text() for path in state.glob("lesson-1.writer-harness.yaml"))
        assert str(tmp_path) not in state_text and "/home/" not in state_text
        if failure_kind == "invalid_reply":
            assert lesson["layer"] == "writer"
            assert len(load_ledger(ledger_path, slug, 1)["attempts"]) == prior_failures + 1
            assert not (state / "lesson-1.writer-harness.yaml").exists()
            return
        assert lesson["layer"] == "engine"
        if index >= 2:
            assert lesson["terminal_layer"] == "driver"
            assert lesson["reason"] == "writer_harness_exhausted"
        else:
            assert lesson["terminal_layer"] is None
        assert lesson["regenerations"] == max(0, prior_failures - 1)
        assert (ledger_path.read_bytes() if ledger_path.exists() else None) == before
    assert attempts == [prior_failures + 1] * (3 if exhaust_harness else 2)
    harness = yaml.safe_load((state / "lesson-1.writer-harness.yaml").read_text())
    assert harness["layer"] == "harness"
    assert len(harness["failures"]) == (3 if exhaust_harness else 2)
    assert lock.check(state / "lesson-1.writer-harness.yaml")
    if exhaust_harness:
        return

    def delivered_writer(**kw):
        attempts.append(kw["attempt"])
        lock.write(state / "lesson-1.draft.yaml", lock.yaml_bytes(draft))

    def passing_runner(*a, **kw):
        record_success(
            ledger_path,
            slug,
            1,
            {**inputs, "draft_sha256": hashlib.sha256((state / "lesson-1.draft.yaml").read_bytes()).hexdigest()},
        )
        return {"passed": True, "manifest_sha256": "b" * 64}

    report = module.build_module(
        level,
        slug,
        repo_root=tmp_path,
        lesson_n=1,
        writer_seat="codex:fixture",
        writer_dispatch=delivered_writer,
        runner=passing_runner,
    )
    assert report["complete"]
    assert report["lessons"][0]["regenerations"] == prior_failures
    assert attempts[-1] == prior_failures + 1

    # A delivered draft followed by a build-environment failure must stop the
    # module loop before it requests another writer response.
    # Seat-bound reuse requires the metadata a real writer emits. The injected
    # writer above only writes the draft, so complete that fixture's provenance.
    lock.write(state / "lesson-1.writer.yaml", lock.yaml_bytes({"writer": "codex", "model": "fixture"}))
    before_render = ledger_path.read_bytes()
    calls_before = list(attempts)
    runner_calls = []

    def harness_runner(*a, **kw):
        runner_calls.append(1)
        failure = {"check": 11, "status": "failed", "layer": "harness", "reason": "site interpreter unavailable"}
        record_failure(ledger_path, slug, 1, failure, inputs)
        return {"passed": False, "passed_through": 11, "checks": [failure]}

    report = module.build_module(
        level,
        slug,
        repo_root=tmp_path,
        lesson_n=1,
        writer_seat="codex:fixture",
        writer_dispatch=delivered_writer,
        runner=harness_runner,
    )
    assert runner_calls == [1]
    assert report["lessons"][0]["layer"] == "harness"
    assert attempts == calls_before
    assert ledger_path.read_bytes() == before_render


def test_module_build_three_lessons_and_rebuild_closure(tmp_path, monkeypatch, capsys):
    """Exercise the real checks 1-12 with injected model, resolver, and render edges."""
    from scripts.build.fresh import assemble, cli, module, runner
    from scripts.build.fresh.preflight import PreflightResult
    from scripts.curriculum.learner_state.inventory_gate import GateReport
    from scripts.curriculum.resolver.inputs import Allowlist
    from tests.build.test_fresh_assemble import validate_fixture_plan
    from tests.build.test_fresh_runner import _fixture as lesson_fixture
    from tests.build.test_fresh_runner import _FixtureSources

    level, slug, plan_dir, evidence_dir, state_dir, page_dir = _fixture(tmp_path)
    base_draft, base_plan, pack, words = lesson_fixture()
    lessons = []
    for n in (1, 2, 3):
        entry = copy.deepcopy(base_plan["lessons"][0])
        entry.update(n=n, slug=f"lesson-{n}", title=f"Lesson {n}", kind="recap" if n == 3 else "teach")
        lessons.append(entry)
    plan = {**base_plan, "module": slug, "slug": slug, "lessons": lessons}
    validate_fixture_plan(plan)
    (plan_dir / f"{slug}.yaml").write_bytes(lock.yaml_bytes(plan))
    paths = {
        "plan": plan_dir / f"{slug}.yaml",
        "pack": evidence_dir / f"{slug}.yaml",
        "words": evidence_dir / "_words.yaml",
        "lock": state_dir / "lessons.lock.yaml",
        "state_dir": evidence_dir / "_state",
    }

    class State:
        cumulative_core_count = 10
        waiver = None

        def to_dict(self):
            return {"lesson": 1}

    def load_data(_level, _slug, n, **_kw):
        return plan, lessons[n - 1], pack, words, paths

    def hashes(_paths, n, _state):
        return {
            "plan_sha256": hashlib.sha256(paths["plan"].read_bytes()).hexdigest(),
            "pack_lock": "0" * 64,
            "words_lock": "0" * 64,
            "lesson_lock_entry_sha256": "0" * 64,
            "learner_state_sha256": "0" * 64,
        }

    monkeypatch.setattr(cli, "_load_lesson_data", load_data)
    monkeypatch.setattr(cli, "_compute_input_hashes", hashes)
    monkeypatch.setattr(cli, "_load_cited_records", lambda *a: {})
    monkeypatch.setattr(module, "planned_state", lambda *a, **kw: State())
    monkeypatch.setattr(manifest, "planned_state", lambda *a, **kw: State())
    monkeypatch.setattr(assemble, "planned_state", lambda *a, **kw: State())
    monkeypatch.setattr(assemble.lesson_lock, "check_lesson_lock", lambda *a, **kw: (True, ""))
    monkeypatch.setattr(
        assemble.lesson_lock,
        "compute_lesson_lock",
        lambda *a, **kw: {"lessons": [{"n": n, "entry_sha256": "0" * 64} for n in (1, 2, 3)]},
    )
    monkeypatch.setattr(assemble, "compute_lesson_immersion_band", lambda **kw: type("Band", (), {"band_key": "a1"})())
    monkeypatch.setattr(
        module,
        "preflight_lesson",
        lambda *a, **kw: PreflightResult(passed=True, status="ok", gaps=[], homographs=[], homograph_count=0),
    )
    monkeypatch.setattr(module, "render_lesson_prompt", lambda _entry, **kw: "lesson prompt " + kw["plan_sha256"])
    monkeypatch.setattr(
        module,
        "render_recap_prompt",
        lambda _entry, *, built_lessons, **kw: (
            "recap prompt " + " ".join(item["sha256"] for item in built_lessons) + kw["plan_sha256"]
        ),
    )
    monkeypatch.setattr(
        module, "check_rendered_prompt", lambda prompt, *a, **kw: type("Result", (), {"passed": True, "errors": []})()
    )
    monkeypatch.setattr(module, "lesson_immersion_payload", lambda *a, **kw: {})
    allowlist = Allowlist.from_records(words["words"], words_lock="f" * 64)
    calls = []
    version = [1]

    def writer_call(**kw):
        n = kw["lesson_n"]
        calls.append(n)
        draft = copy.deepcopy(base_draft)
        draft["lesson"] = {"module": f"a1/{slug}", "n": n}
        draft["inputs"].update(hashes(paths, n, None))
        draft["inputs"]["style_card_sha256"] = hashlib.sha256(
            (tmp_path / "docs/style-cards/a1.md").read_bytes()
        ).hexdigest()
        if n == 1 and version[0] == 2:
            draft["steps"][0]["blocks"][0]["text"] += " слово"
        lock.atomic_write(state_dir / f"lesson-{n}.draft.yaml", lock.yaml_bytes(draft))
        lock.atomic_write(
            state_dir / f"lesson-{n}.writer.yaml",
            lock.yaml_bytes({"writer": kw["writer"], "model": kw["model"], "effort": kw.get("effort", "high")}),
        )

    def question_call(batch, seat):
        return {"answers": [{"id": q["id"], "record": q["candidates"][0]["record"]} for q in batch["questions"]]}

    def run_actual(*args, **kwargs):
        def observed_writer(_level, _slug, n, *, resolutions_doc, state_dir, **_kw):
            records = sorted(
                {token["selected"]["record"] for token in resolutions_doc["tokens"] if token.get("selected")}
            )
            lock.write(
                state_dir / f"lesson-{n}.observed.yaml",
                lock.yaml_bytes(
                    {
                        "observed_schema": 1,
                        "lesson": {"level": _level, "slug": _slug, "n": n},
                        "records": [{"id": record, "role": "taught", "forms": []} for record in records],
                        "untaught_forms": {"count": 0, "share": 0.0, "forms": []},
                    }
                ),
            )

        return runner.run_lesson(
            *args,
            **kwargs,
            sources=_FixtureSources(),
            allowlist=allowlist,
            question_dispatch=question_call,
            inventory_gate=lambda *a, **kw: GateReport("a1", slug, args[2], ()),
            observed_writer=observed_writer,
            render_check=lambda *a, **kw: assemble.CheckResult(
                check=11, passed=True, artifacts={"verify_shippable": {"shippable": True}}
            ),
        )

    evidence_path = os.environ.get("E3B2_EVIDENCE_DIR")
    saved = Path(evidence_path) if evidence_path else None
    if saved:
        saved.mkdir(parents=True, exist_ok=True)
    no_seat = module.build_module(level, slug, repo_root=tmp_path, runner=run_actual)
    assert not no_seat["complete"] and no_seat["lessons"][0]["stopping_check"] == 0
    assert no_seat["lessons"][0]["reason"] == "writer_seat_required"
    if saved:
        shutil.copy2(state_dir / "module.build.yaml", saved / "writer-seat-required.build.yaml")
    no_recap = module.build_module(
        level, slug, repo_root=tmp_path, lesson_n=3, writer_seat="codex:gpt-6.1-sol", runner=run_actual
    )
    assert not no_recap["complete"] and no_recap["lessons"][0]["reason"] == "recap_inputs_not_built"
    if saved:
        shutil.copy2(state_dir / "module.build.yaml", saved / "recap-inputs-not-built.build.yaml")
    build_with_injections = module.build_module
    with monkeypatch.context() as patch:
        patch.setattr(
            module,
            "build_module",
            lambda *a, **kw: build_with_injections(*a, writer_dispatch=writer_call, runner=run_actual, **kw),
        )
        assert (
            cli.main(
                [
                    "build",
                    level,
                    slug,
                    "--module",
                    "--writer-seat",
                    "codex:gpt-6.1-sol",
                    "--question-seat",
                    "codex:gpt-6.1-sol",
                    "--repo-root",
                    str(tmp_path),
                ]
            )
            == 0
        )
    first = json.loads(capsys.readouterr().out)
    assert first["complete"] and calls == [1, 2, 3], first
    assert cli.main(["closure", level, slug, "--repo-root", str(tmp_path)]) == 0
    assert json.loads(capsys.readouterr().out)["stale"] == []
    assert all(row["passed_through"] == 12 and row["manifest_sha256"] for row in first["lessons"])
    for n in (1, 2, 3):
        data = yaml.safe_load((state_dir / f"lesson-{n}.manifest.yaml").read_text(encoding="utf-8"))
        digest_path = tmp_path / data["module_digest"]["path"]
        assert data["module_digest"]["sha256"] == hashlib.sha256(digest_path.read_bytes()).hexdigest()
        assert check_digest(level, slug, n, repo_root=tmp_path)[0] == digest_path
        assert data["review_eligible"] is True and data["blocked_by"] == []
        assert data["digest_generator_version"] == GENERATOR_VERSION
    for n in (1, 2, 3):
        gates = yaml.safe_load((state_dir / f"lesson-{n}.gates.yaml").read_text(encoding="utf-8"))
        assert [row["check"] for row in gates["checks"]] == list(range(1, 12))
        assert gates["passed"] is True
    recap = yaml.safe_load((state_dir / "lesson-3.manifest.yaml").read_text(encoding="utf-8"))
    assert recap["recap"] is True and [item["n"] for item in recap["upstream_lessons"]] == [1, 2]
    # the live runner (check 12) wrote the materialized state and a slice naming the pack and word store
    for n in (1, 2, 3):
        inputs = yaml.safe_load((state_dir / f"lesson-{n}.manifest.yaml").read_text(encoding="utf-8"))["inputs"]
        assert (tmp_path / inputs["learner_state"]["path"]).is_file()
        assert lock.check(tmp_path / inputs["learner_state"]["path"])
        sliced = yaml.safe_load((tmp_path / inputs["slice"]["path"]).read_bytes())
        assert sliced["pack"]["path"].endswith(f"/{slug}.yaml") and sliced["words"]["path"].endswith("/_words.yaml")
    assert [(item["n"], item["path"].rsplit("/", 1)[-1]) for item in recap["upstream_lessons"]] == [
        (1, "1.mdx"),
        (2, "2.mdx"),
    ]
    assert yaml.safe_load((state_dir / "module.closure.yaml").read_text(encoding="utf-8"))["stale"] == []
    stable_before = {
        name: (state_dir / name).read_bytes()
        for name in (
            "module.build.yaml",
            "module.closure.yaml",
            "lesson-1.manifest.yaml",
            "lesson-2.manifest.yaml",
            "lesson-3.manifest.yaml",
            "lesson-1.regeneration.yaml",
            "lesson-2.regeneration.yaml",
            "lesson-3.regeneration.yaml",
        )
    }
    if evidence_path:
        shutil.copy2(paths["plan"], saved / "fixture-module.yaml")
        for n in (1, 2, 3):
            shutil.copy2(page_dir / f"{n}.mdx", saved / f"initial-{n}.mdx")
            shutil.copy2(state_dir / f"lesson-{n}.gates.yaml", saved / f"lesson-{n}.gates.yaml")
            shutil.copy2(state_dir / f"lesson-{n}.manifest.yaml", saved / f"initial-{n}.manifest.yaml")
        shutil.copy2(state_dir / "module.build.yaml", saved / "initial-module.build.yaml")
        shutil.copy2(state_dir / "module.closure.yaml", saved / "initial-module.closure.yaml")
    before = {n: hashlib.sha256((page_dir / f"{n}.mdx").read_bytes()).hexdigest() for n in (1, 2, 3)}
    second = module.build_module(
        level,
        slug,
        repo_root=tmp_path,
        writer_seat="codex:gpt-6.1-sol",
        question_seat="codex:gpt-6.1-sol",
        writer_dispatch=writer_call,
        runner=run_actual,
    )
    assert second["complete"] and calls == [1, 2, 3]
    assert stable_before == {name: (state_dir / name).read_bytes() for name in stable_before}
    assert before == {n: hashlib.sha256((page_dir / f"{n}.mdx").read_bytes()).hexdigest() for n in (1, 2, 3)}
    version[0] = 2
    draft_path = state_dir / "lesson-1.draft.yaml"
    draft_path.write_bytes(draft_path.read_bytes() + b"# force writer rewrite\n")
    third = module.build_module(
        level,
        slug,
        repo_root=tmp_path,
        writer_seat="codex:gpt-6.1-sol",
        question_seat="codex:gpt-6.1-sol",
        writer_dispatch=writer_call,
        runner=run_actual,
    )
    assert third["complete"] and calls == [1, 2, 3, 1, 3], third
    assert hashlib.sha256((page_dir / "1.mdx").read_bytes()).hexdigest() != before[1]
    closure = yaml.safe_load((state_dir / "module.closure.yaml").read_text(encoding="utf-8"))
    assert {(row["n"], row["upstream"]) for row in closure["stale"] if "upstream" in row} >= {(2, 1), (3, 1)}
    if evidence_path:
        shutil.copy2(state_dir / "module.build.yaml", saved / "rebuilt-module.build.yaml")
        shutil.copy2(state_dir / "module.closure.yaml", saved / "rebuilt-module.closure.yaml")
    (tmp_path / "docs/style-cards/a1.sha256").write_text("0" * 64 + "\n", encoding="ascii")
    calls_before_mismatch = calls.copy()
    mismatch = module.build_module(
        level,
        slug,
        repo_root=tmp_path,
        lesson_n=1,
        writer_seat="codex:gpt-6.1-sol",
        question_seat="codex:gpt-6.1-sol",
        writer_dispatch=writer_call,
        runner=run_actual,
    )
    assert not mismatch["complete"] and mismatch["lessons"][0]["stopping_check"] == 12
    assert mismatch["lessons"][0]["terminal_layer"] == "engine"
    assert mismatch["lessons"][0]["regenerations"] == 0
    assert calls == calls_before_mismatch
    error = yaml.safe_load((state_dir / "lesson-1.manifest-error.yaml").read_text(encoding="utf-8"))
    assert error["check"] == 12 and "sidecar mismatch" in error["reason"]
    assert error["path"] == "docs/style-cards/a1.sha256"
    assert not (state_dir / "lesson-1.manifest.yaml").exists()
    if evidence_path:
        shutil.copy2(state_dir / "lesson-1.manifest-error.yaml", saved / "lesson-1.manifest-error.yaml")
        shutil.copy2(state_dir / "module.build.yaml", saved / "mismatch-module.build.yaml")
    # A previous build may already contain an unsafe diagnostic. Resuming it
    # must not copy that host location into the newly written module report.
    old_ledger = load_ledger(state_dir / "lesson-1.regeneration.yaml", slug, 1)
    old_ledger["attempts"][-1]["reason"] = f"receipt failure at {tmp_path}/receipt.yaml /home/other/receipt.yaml"
    lock.write(state_dir / "lesson-1.regeneration.yaml", lock.yaml_bytes(old_ledger))
    terminal = module.build_module(
        level, slug, repo_root=tmp_path, lesson_n=1, writer_seat="codex:gpt-6.1-sol", runner=run_actual
    )
    assert terminal["lessons"][0]["terminal_layer"] == "engine"
    assert str(tmp_path) not in terminal["lessons"][0]["reason"] and "/home/" not in terminal["lessons"][0]["reason"]
    assert str(tmp_path) not in (state_dir / "module.build.yaml").read_text()
    assert calls == calls_before_mismatch
    if evidence_path:
        shutil.copy2(state_dir / "module.build.yaml", saved / "terminal-module.build.yaml")
    card = tmp_path / "docs/style-cards/a1.md"
    (tmp_path / "docs/style-cards/a1.sha256").write_text(
        hashlib.sha256(card.read_bytes()).hexdigest() + "\n", encoding="ascii"
    )
    (state_dir / "lesson-1.observed.yaml").unlink()
    report = run_actual(
        level,
        slug,
        2,
        draft=yaml.safe_load((state_dir / "lesson-2.draft.yaml").read_text(encoding="utf-8")),
        plan=plan,
        pack=pack,
        words=words,
        state_dir=state_dir,
        repo_root=tmp_path,
        plans_dir=plan_dir,
        evidence_dir=evidence_dir,
        question_seat="codex:gpt-6.1-sol",
        site_dir=page_dir,
    )
    assert report["passed_through"] == 12 and report["manifest_sha256"] is None
    assert "digest_error:observed_missing:" in report["reason"]
    error = yaml.safe_load((state_dir / "lesson-2.manifest-error.yaml").read_text(encoding="utf-8"))
    assert error["layer"] == "engine" and error["reason"] == report["reason"]
    assert not (state_dir / "lesson-2.manifest.yaml").exists()
