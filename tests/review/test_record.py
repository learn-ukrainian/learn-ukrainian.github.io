"""``scripts.review.record`` (#8430 R2b-A): validate, save, then write the verdict file, findings and budgets.

The lesson world is the three-lesson fixture module of tests/build/test_fresh_e3b2.py with real
manifests written by the engine; the plan world is tests/helpers/plan_review_world.py. The
validator is the real one: nothing of it is faked, a return is accepted or rejected by
``validate_review``.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import threading
from pathlib import Path
from typing import Any

import pytest
import yaml
from lu_machinery.review import findings_db, second_seat  # the subject record.py runs the installed release
from lu_machinery.review.seeds import manifest as seed_manifest

from scripts.build.fresh import manifest as fresh_manifest
from scripts.build.fresh import plan_manifest as pm
from scripts.build.fresh.plan_promote import promote_plan
from scripts.curriculum.evidence import lock
from scripts.review import fixloop, record
from scripts.review.receipts.ledger import create_empty_ledger
from scripts.review.validate import codes
from tests.build.test_fresh_e3b2 import _fake_state, _fixture, _write
from tests.review.test_r1_schema_ledger import LESSON_CHECKS, PLAN_CHECKS, _dump, _record, _review

pytestmark = [pytest.mark.reads_content, pytest.mark.usefixtures("without_disk_sync")]

LEVEL, SLUG = "a1", "fixture-module"
PROSE = "lesson prose alpha"
ITEM = "alpha-item-text"
ACTIVITY_PROMPT = f"Read {ITEM}."


# What a successful call of each rule-required Sources operation returns (rules core P2).
REQUIRED_SOURCE_RESULTS = {
    "verify_words": "Found: 1/1",
    "query_cefr_level": "Found 1 results in **PULS CEFR**",
    "check_russian_shadow": '{"matches_russian": false, "confidence": 0.0}',
}


def required_receipts(
    ledger: Path,
    digest: str,
    review_id: str,
    attempt_id: str,
    tools: tuple[str, ...] = record.REQUIRED_APPROVAL_SOURCES,
) -> None:
    """Ledger one successful call of each required operation, as a review that ran them does."""
    for tool in tools:
        _record(
            ledger,
            manifest=digest,
            result=REQUIRED_SOURCE_RESULTS[tool],
            attempt_id=attempt_id,
            review_id=review_id,
            tool=tool,
        )


class World:
    """A tmp repository with a three-lesson module, its manifests, dispatch records and a database."""

    def __init__(self, root: Path, monkeypatch: pytest.MonkeyPatch, *, seed: Path | None = None) -> None:
        self.root = root
        monkeypatch.setattr(fresh_manifest, "planned_state", lambda *a, **kw: _fake_state({"a": 1}))
        if seed is None:
            _, _, self.plan_dir, self.evidence_dir, self.state_dir, self.page_dir = _fixture(root)
        else:
            shutil.copytree(seed, root, dirs_exist_ok=True)
            self.plan_dir = root / "curriculum/l2-uk-en/lesson-plans" / "a1"
            self.evidence_dir = root / "curriculum/l2-uk-en/evidence/a1"
            self.state_dir = self.evidence_dir / "_state" / SLUG
            self.page_dir = root / "site/src/content/docs/a1" / SLUG
        self.tasks_dir = root / "batch_state" / "tasks"
        self.tasks_dir.mkdir(parents=True, exist_ok=True)
        self.db = root / "batch_state" / "review-findings" / f"{LEVEL}.sqlite"
        self.ledgers = root / "batch_state" / "review-receipts"
        self.out = root / "out"
        self.out.mkdir(exist_ok=True)
        self.counter = 0
        if seed is None:
            self.write_manifests()
            for n in (1, 2, 3):
                self.writer(n)
            self.task("review-claude", "claude", "claude-sonnet-5")

    # --- inputs -------------------------------------------------------------------------
    def write_manifests(self, ns: tuple[int, ...] = (1, 2, 3)) -> None:
        for n in ns:
            _write(LEVEL, SLUG, n, self.state_dir, self.plan_dir, self.evidence_dir, self.page_dir, self.root)

    def manifest(self, n: int) -> Path:
        return self.state_dir / f"lesson-{n}.manifest.yaml"

    def digest(self, n: int) -> str:
        return (self.state_dir / f"lesson-{n}.manifest.sha256").read_text(encoding="ascii").strip()

    def expanded(self, n: int) -> Path:
        path = self.out / f"lesson-{n}.expanded.yaml"
        units = [
            {"tab": "urok", "activity": None, "item": None, "block": 0, "role": "narration", "text": PROSE},
            {"tab": "vpravy", "activity": "act-1", "item": None, "block": "prompt",
             "role": "item_prompt", "text": ACTIVITY_PROMPT},
            {"tab": "vpravy", "activity": "act-1", "item": 0, "block": 0, "role": "item_prompt", "text": ITEM},
        ]
        _dump(path, {"lesson": {"level": LEVEL, "slug": SLUG, "n": n}, "units": units})
        return path

    def task(self, task_id: str, agent: str, model: str | None, **extra: Any) -> str:
        if extra.get("review_attempt") is not None:
            extra = {**getattr(self, "rendered_prompts", {}).get(extra.get("prompt_sha256"), {}), **extra}
        (self.tasks_dir / f"{task_id}.json").write_text(
            json.dumps({"task_id": task_id, "agent": agent, "model": model, "status": "done", **extra}),
            encoding="utf-8",
        )
        return task_id

    def writer(self, n: int, model: str = "gpt-6.1-sol") -> None:
        lock.atomic_write(
            self.state_dir / f"lesson-{n}.writer.yaml",
            yaml.safe_dump({"writer": "codex-tools", "model": model}).encode(),
        )

    def provenance(self, n: int, spans: list[dict[str, Any]]) -> None:
        document = {"provenance_schema": 1, "lesson": {"level": LEVEL, "slug": SLUG, "n": n}, "spans": spans}
        lock.atomic_write(self.state_dir / f"lesson-{n}.provenance.yaml", lock.yaml_bytes(document))
        self.write_manifests((n,))

    # --- a review -----------------------------------------------------------------------
    def next_ids(self) -> tuple[str, str]:
        self.counter += 1
        return f"review-{self.counter}", f"attempt-{self.counter}"

    def make_return(
        self,
        n: int,
        findings: list[dict[str, Any]] | None = None,
        *,
        ids: tuple[str, str] | None = None,
        manifest: str | None = None,
        previous: str | None = None,
        sources: tuple[str, ...] = record.REQUIRED_APPROVAL_SOURCES,
    ) -> dict[str, Any]:
        """Write a review return, its ledger and (for the receipts a finding names) ledger records; returns the paths.

        The ledger holds a successful call of each operation in ``sources`` (default: every rule-required one).
        """
        review_id, attempt_id = ids or self.next_ids()
        digest = manifest or self.digest(n)
        ledger = self.ledgers / review_id / f"{attempt_id}.jsonl"
        create_empty_ledger(ledger)
        required_receipts(ledger, digest, review_id, attempt_id, sources)
        checks = {name: "clean" for name in LESSON_CHECKS}
        if n == 3:
            checks["recap"] = "clean"
        built = []
        for finding in findings or []:
            finding = json.loads(json.dumps(finding))
            self._cite(finding, ledger, digest, review_id, attempt_id)
            built.append(finding)
            checks[finding["dimension"]] = [
                *(checks[finding["dimension"]] if isinstance(checks[finding["dimension"]], list) else []),
                finding["id"],
            ]
        path = self.out / f"{review_id}-{attempt_id}.return.yaml"
        _dump(
            path,
            _review(
                kind="lesson",
                manifest_hash=digest,
                checks=checks,
                findings=built,
                attempt_id=attempt_id,
                review_id=review_id,
                previous=previous,
            ),
        )
        return {
            "review": path,
            "ledger": ledger,
            "review_id": review_id,
            "attempt_id": attempt_id,
            "n": n,
            "findings": built,
        }

    @staticmethod
    def _cite(finding: dict[str, Any], ledger: Path, digest: str, review_id: str, attempt_id: str) -> None:
        def receipt(result: str = "attested result", tool: str = "verify_words") -> str:
            return _record(
                ledger, manifest=digest, result=result, attempt_id=attempt_id, review_id=review_id, tool=tool
            )

        if finding.get("evidence") == "auto":
            finding["evidence"] = {"receipt": receipt()}
        if finding.get("unsupported_by_source") == "auto":
            finding["unsupported_by_source"] = {
                "searches": [{"receipt": receipt("No results found.", "search_text"), "outcome": "no_hits"}]
            }
        if finding.get("source_conflict") == "auto":
            finding["source_conflict"] = {"a": {"receipt": receipt()}, "b": {"receipt": receipt("second authority")}}

    def register_unit(self, unit_id: str, n: int) -> None:
        """Register a measurement lesson (a mechanical seed, or a clean lesson) the way R3 does, so record accepts it.

        A unit a test registered itself (with the identities it wants) is left as it is.
        """
        if unit_id in {*seed_manifest.unit_ids(self.root)[0], *seed_manifest.unit_ids(self.root)[1]}:
            return
        if unit_id.startswith(seed_manifest.CLEAN_PREFIX):
            seed_manifest.write_clean_record(
                seed_manifest.Clean(unit_id, "fixture", LEVEL, SLUG, n, "openai"), repo_root=self.root
            )
            return
        seed_manifest.write_scoring_manifest(
            seed_manifest.Seed(
                unit_id,
                "mechanical",
                "fixture",
                LEVEL,
                SLUG,
                n,
                "job",
                None,
                [{"tab": "urok"}],
                "a defect",
                "found",
                "openai",
                None,
                None,
                None,
                None,
                "not_applicable",
            ),
            repo_root=self.root,
        )

    def record(
        self,
        made: dict[str, Any],
        *,
        task_id: str = "review-claude",
        register: bool = True,
        document_path: Path | None = None,
        **kwargs: Any,
    ) -> record.Outcome:
        if register and kwargs.get("seed_id"):
            self.register_unit(kwargs["seed_id"], made["n"])
        task_path = self.tasks_dir / f"{task_id}.json"
        task = json.loads(task_path.read_bytes()) if task_path.exists() else {}
        if task.get("review_attempt") is not None and "result_file" not in task:
            self.capture_result(made, task_id)
        return record.record_return(
            made["review"],
            manifest_path=self.manifest(made["n"]),
            document_path=self.expanded(made["n"]) if document_path is None else document_path,
            ledger_path=made["ledger"],
            task_id=task_id,
            repo_root=self.root,
            db_path=self.db,
            tasks_dir=self.tasks_dir,
            **kwargs,
        )

    def capture_result(self, made: dict[str, Any], task_id: str) -> None:
        """Simulate the parent runner saving the bytes and terminal result hash."""
        path = self.tasks_dir / f"{task_id}.json"
        task = json.loads(path.read_bytes())
        data = made["review"].read_bytes()
        result = path.with_suffix(".result")
        result.write_bytes(data)
        task.update(result_file=str(result), result_sha256=hashlib.sha256(data).hexdigest())
        path.write_text(json.dumps(task), encoding="utf-8")

    def db_rows(self, table: str, where: str = "1=1") -> list[sqlite3.Row]:
        conn = findings_db.connect(self.db)
        try:
            return conn.execute(f"SELECT * FROM {table} WHERE {where}").fetchall()
        finally:
            conn.close()

    def verdict_file(self, n: int) -> Path:
        return self.state_dir / f"lesson-{n}.verdict.yaml"

    def closure(self) -> dict[str, Any]:
        """The engine's closure file, recomputed from every manifest in the history (what the engine does after a build)."""
        from scripts.build.fresh.closure import compute_closure

        lessons = [{"n": n, "kind": "recap" if n == 3 else "teach"} for n in (1, 2, 3)]
        return compute_closure(
            LEVEL, SLUG, lessons, repo_root=self.root, state_dir=self.state_dir, site_dir=self.page_dir
        )


def finding(fid: str = "F-01", **overrides: Any) -> dict[str, Any]:
    base = {
        "id": fid,
        "status": "active",
        "locations": [{"tab": "urok", "quote": PROSE}],
        "dimension": "job",
        "severity": "MINOR",
        "claim": "A claim.",
        "evidence": "auto",
    }
    base.update(overrides)
    return base


def unsupported(fid: str = "F-01", **overrides: Any) -> dict[str, Any]:
    base = finding(fid, dimension="language", sub_dimension="calque", **overrides)
    base.pop("evidence")
    base["unsupported_by_source"] = "auto"
    return base


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, review_world_template: Path) -> World:
    return World(tmp_path, monkeypatch, seed=review_world_template)


# --- acceptance and the files it writes -----------------------------------------------------


def test_an_accepted_return_writes_the_saved_return_the_verdict_file_and_one_row_per_finding(world: World) -> None:
    made = world.make_return(
        2, [finding("F-01"), finding("F-02", severity="MAJOR", could_be_a_gate="yes - a script could count it")]
    )
    outcome = world.record(made)
    assert outcome.accepted and outcome.verdict == "REVISE" and outcome.findings == 2
    saved = world.state_dir / f"lesson-2.review.{made['attempt_id']}.yaml"
    assert saved.read_bytes() == made["review"].read_bytes()
    verdict = yaml.safe_load(world.verdict_file(2).read_bytes())
    assert verdict.keys() == {"verdict", "attempt_id", "manifest_sha256", "validated_at"}
    assert verdict["verdict"] == "REVISE" and verdict["attempt_id"] == made["attempt_id"]
    assert verdict["manifest_sha256"] == world.digest(2)
    [attempt] = world.db_rows("attempts")
    assert attempt["verdict"] == "APPROVE" or attempt["verdict"] == "REVISE"
    assert (attempt["level"], attempt["slug"], attempt["lesson_n"], attempt["kind"]) == (LEVEL, SLUG, 2, "lesson")
    assert attempt["manifest_sha256"] == world.digest(2) and attempt["task_id"] == "review-claude"
    assert len(world.db_rows("findings")) == 2


def test_scratch_manifest_keeps_the_digest_and_review_artifacts_out_of_canonical_state(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    from lu_machinery.agent_runtime.attempt_boundary import authorized_closure, verify_full_review_tree
    from lu_machinery.review.isolation import ReviewIsolationError

    from scripts.review.prompts.eligibility import pin_refusals

    canary = world.state_dir / "canary/a1-16/d01"
    site = canary / "site"
    site.mkdir(parents=True)
    shutil.copyfile(world.page_dir / "1.mdx", site / "1.mdx")
    for name in ("lesson-1.provenance.yaml", "lesson-1.gates.yaml"):
        shutil.copyfile(world.state_dir / name, canary / name)
    canonical_digest = world.state_dir / "digest-upto-1.yaml"
    canonical_digest.write_bytes(b"existing canonical digest\n")

    doc, sha = _write(LEVEL, SLUG, 1, canary, world.plan_dir, world.evidence_dir, site, world.root)

    manifest = canary / "lesson-1.manifest.yaml"
    assert hashlib.sha256(manifest.read_bytes()).hexdigest() == sha
    assert (canary / "lesson-1.manifest.sha256").read_text().strip() == sha
    assert doc["module_digest"]["path"] == (canary / "digest-upto-1.yaml").relative_to(world.root).as_posix()
    assert lock.check(canary / "digest-upto-1.yaml")
    assert not pin_refusals(doc, world.root)
    monkeypatch.setenv("LU_PRODUCT_ROOT", str(Path(__file__).resolve().parents[2]))
    closure = authorized_closure(doc, world.root)
    assert closure[doc["inputs"]["lesson"]["path"]] == (site / "1.mdx").read_bytes()
    assert set(closure) == {entry["path"] for _, entry in fresh_manifest.pinned_entries(doc)}
    assert canonical_digest.read_bytes() == b"existing canonical digest\n"

    (canary / "lesson-1.writer.yaml").touch()
    [refusal] = pin_refusals(doc, world.root)
    assert refusal.code == "pin_writer_material"
    with pytest.raises(ReviewIsolationError, match="full_review_manifest_ineligible"):
        verify_full_review_tree(manifest, world.root)


def test_canary_verdict_recording_keeps_the_return_verdict_and_database_local(
    world: World, monkeypatch: pytest.MonkeyPatch, tmp_path_factory: pytest.TempPathFactory
) -> None:
    canary = world.state_dir / "canary/a1-16/d01"
    site = canary / "site"
    site.mkdir(parents=True)
    page = site / "1.mdx"
    shutil.copyfile(world.page_dir / "1.mdx", page)
    writer_directory = tmp_path_factory.mktemp("canary-writer-record")
    (writer_directory / "lesson-1.writer.yaml").write_text("model: gemini-4-neon-high\n", encoding="utf-8")
    doc = yaml.safe_load(world.manifest(1).read_bytes())
    doc["inputs"]["lesson"]["path"] = page.relative_to(world.root).as_posix()
    for pin in (
        doc["inputs"]["slice"], doc["inputs"]["learner_state"], doc["inputs"]["provenance"],
        doc["inputs"]["gate_report"], doc["module_digest"],
    ):
        source = world.root / pin["path"]
        target = canary / source.name
        shutil.copyfile(source, target)
        pin["path"] = target.relative_to(world.root).as_posix()
    manifest = canary / "lesson-1.manifest.yaml"
    content = lock.yaml_bytes(doc)
    digest = hashlib.sha256(content).hexdigest()
    manifest.write_bytes(content)
    (canary / "lesson-1.manifest.sha256").write_text(f"{digest}\n", encoding="ascii")
    made = world.make_return(1, manifest=digest)
    world.task(
        "review-claude", "claude", "claude-opus-5-5", review_access="full",
        review_attempt={
            "review_id": made["review_id"],
            "attempt_id": made["attempt_id"],
            "manifest_sha256": digest,
        },
    )
    world.capture_result(made, "review-claude")
    monkeypatch.setattr(findings_db, "db_path", lambda *args: world.db)
    world.verdict_file(1).write_bytes(b"existing canonical verdict\n")

    kwargs: dict[str, Any] = {
        "manifest_path": manifest,
        "document_path": world.expanded(1),
        "ledger_path": made["ledger"],
        "task_id": "review-claude",
        "repo_root": world.root,
        "tasks_dir": world.tasks_dir,
    }
    result = world.tasks_dir / "review-claude.result"
    with pytest.raises(record.RecordError, match="canary_writer_path_invalid"):
        record.record_return(result, writer_record_dir=canary, **kwargs)
    foreign_writer = canary.with_name("d02") / "lesson-1.writer.yaml"
    foreign_writer.parent.mkdir()
    foreign_writer.touch()
    with pytest.raises(record.RecordError, match="pin_writer_material"):
        record.record_return(result, writer_record_dir=writer_directory, **kwargs)
    assert not (canary / "review-findings.sqlite").exists()
    foreign_writer.unlink()
    outcome = record.record_return(result, writer_record_dir=writer_directory, **kwargs)

    assert outcome.accepted and outcome.verdict == "APPROVE"
    assert world.verdict_file(1).read_bytes() == b"existing canonical verdict\n"
    saved = canary / f"lesson-1.review.{made['attempt_id']}.yaml"
    assert (world.root / outcome.saved_return) == saved
    assert saved.read_bytes() == made["review"].read_bytes()
    verdict = canary / "lesson-1.verdict.yaml"
    assert (world.root / outcome.verdict_file) == verdict
    assert yaml.safe_load(verdict.read_bytes())["manifest_sha256"] == digest
    assert not world.db.exists()
    [attempt] = _rows(canary / "review-findings.sqlite", "attempts")
    assert attempt["writer_family"] == "google"
    verdict.unlink()
    replay = record.record_return(result, writer_record_dir=writer_directory, **kwargs)
    assert replay.replay and verdict.is_file()
    assert world.verdict_file(1).read_bytes() == b"existing canonical verdict\n"


def test_foreign_draft_writer_record_is_not_admitted_into_a_canary_judge_checkout(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    from lu_machinery.agent_runtime.attempt_boundary import verify_full_review_tree
    from lu_machinery.review.isolation import ReviewIsolationError

    from scripts.review.prompts.check import check_prompt
    from scripts.review.prompts.eligibility import pin_refusals
    from scripts.review.prompts.render import PinIneligibleError, render_prompt

    canary = world.state_dir / "canary/a1-16/d01"
    site = canary / "site"
    site.mkdir(parents=True)
    shutil.copyfile(world.page_dir / "1.mdx", site / "1.mdx")
    for name in ("lesson-1.provenance.yaml", "lesson-1.gates.yaml"):
        shutil.copyfile(world.state_dir / name, canary / name)
    doc, _ = _write(LEVEL, SLUG, 1, canary, world.plan_dir, world.evidence_dir, site, world.root)
    manifest = canary / "lesson-1.manifest.yaml"
    canonical = yaml.safe_load(world.manifest(1).read_bytes())
    monkeypatch.setenv("LU_PRODUCT_ROOT", str(Path(__file__).resolve().parents[2]))
    subprocess.run(["git", "init", "--quiet"], cwd=world.root, check=True, timeout=30)
    verify_full_review_tree(manifest, world.root)

    other_draft = canary.with_name("d02")
    other_draft.mkdir()
    existing_target = other_draft / "target.yaml"
    existing_target.touch()
    writer = other_draft / "lesson-1.writer.yaml"
    writer.touch()
    for target in (None, existing_target, other_draft / "missing.yaml"):
        if target is not None:
            writer.symlink_to(target)
        [refusal] = pin_refusals(doc, world.root)
        assert refusal.code == "pin_writer_material"
        assert writer.relative_to(world.root).as_posix() in str(refusal)
        with pytest.raises(PinIneligibleError, match="pin_writer_material"):
            render_prompt(doc, repo_root=world.root)
        checked = check_prompt("dummy prompt", doc, repo_root=world.root)
        assert not checked.passed and any("pin_writer_material" in error for error in checked.errors)
        with pytest.raises(ReviewIsolationError, match="full_review_manifest_ineligible"):
            verify_full_review_tree(manifest, world.root)
        assert not pin_refusals(canonical, world.root)
        writer.unlink()


@pytest.mark.parametrize(
    ("findings", "missing", "recorded"),
    [
        *(
            pytest.param([], (tool,), "REJECTED", id=f"approve-without-{tool}")
            for tool in record.REQUIRED_APPROVAL_SOURCES
        ),
        pytest.param([], (), "APPROVE", id="approve-with-all-three"),
        pytest.param(
            [finding("F-01", severity="MAJOR")], record.REQUIRED_APPROVAL_SOURCES, "REVISE", id="revise-without-any"
        ),
    ],
)
def test_ukrainian_approval_recorded_without_the_rule_required_sources_operations_is_refused(
    world: World, findings: list[dict[str, Any]], missing: tuple[str, ...], recorded: str
) -> None:
    """Defect class: a Ukrainian approval recorded without the rule-required Sources operations (rules core P2).

    An APPROVE needs a successful verify_words, query_cefr_level and check_russian_shadow receipt in its own
    ledger; each one missing refuses it with a code naming that operation. A REVISE records without them.
    """
    present = tuple(tool for tool in record.REQUIRED_APPROVAL_SOURCES if tool not in missing)
    outcome = world.record(world.make_return(2, findings, sources=present))
    assert outcome.verdict == recorded
    assert outcome.accepted is (recorded != "REJECTED")
    expected = [f"{record.REQUIRED_SOURCE_MISSING}{tool}" for tool in missing] if recorded == "REJECTED" else []
    assert list(outcome.rejection_codes or []) == expected
    [attempt] = world.db_rows("attempts")
    assert attempt["verdict"] == recorded


def test_identities_come_from_the_dispatch_record_not_from_the_return(world: World) -> None:
    made = world.make_return(1)
    world.record(made)
    [attempt] = world.db_rows("attempts")
    # the return claims fixture-model / fixture-harness / fixture-family; the dispatch record says otherwise
    assert (attempt["reviewer_model"], attempt["harness"], attempt["reviewer_family"]) == (
        "claude-sonnet-5",
        "claude",
        "anthropic",
    )
    assert attempt["writer_family"] == "openai"


def test_a_rejected_return_writes_the_saved_return_and_a_rejected_row_and_nothing_else(world: World) -> None:
    made = world.make_return(2, [finding("F-01", evidence={"receipt": "r-fabricated"})])
    outcome = world.record(made)
    assert not outcome.accepted and outcome.verdict == "REJECTED"
    assert codes.RECEIPT_NOT_IN_LEDGER in outcome.rejection_codes
    assert (world.state_dir / f"lesson-2.review.{made['attempt_id']}.yaml").read_bytes() == made["review"].read_bytes()
    [attempt] = world.db_rows("attempts")
    assert attempt["verdict"] == "REJECTED"
    assert codes.RECEIPT_NOT_IN_LEDGER in json.loads(attempt["rejection_codes_json"])
    assert world.db_rows("findings") == [] and world.db_rows("settle_items") == [] and world.db_rows("budgets") == []
    assert not world.verdict_file(2).exists()


def test_a_rejected_return_does_not_replace_the_verdict_of_record(world: World) -> None:
    world.record(world.make_return(2))
    before = world.verdict_file(2).read_bytes()
    world.record(world.make_return(2, [finding(evidence={"receipt": "r-fabricated"})]))
    assert world.verdict_file(2).read_bytes() == before


def test_a_lesson_review_needs_its_expanded_document(world: World) -> None:
    made = world.make_return(1)
    outcome = record.record_return(
        made["review"],
        manifest_path=world.manifest(1),
        ledger_path=made["ledger"],
        task_id="review-claude",
        repo_root=world.root,
        db_path=world.db,
        tasks_dir=world.tasks_dir,
    )
    assert not outcome.accepted and codes.LESSON_UNREADABLE in outcome.rejection_codes


def test_the_echoed_attempt_must_be_the_one_recorded(world: World) -> None:
    made = world.make_return(1)
    outcome = world.record(made, attempt_id="attempt-other")
    assert not outcome.accepted and record.ATTEMPT_IDENTITY_MISMATCH in outcome.rejection_codes


@pytest.mark.parametrize("bad", ["../escape", "a/b", ".hidden", "x" * 200])
def test_an_attempt_id_that_would_name_a_path_outside_the_state_directory_is_refused(world: World, bad: str) -> None:
    made = world.make_return(1)
    with pytest.raises(record.RecordError):
        world.record(made, attempt_id=bad)
    assert not list(world.state_dir.glob("*.review.*"))


# --- identities fail closed ------------------------------------------------------------------


@pytest.mark.parametrize(
    ("agent", "model", "extra"),
    [
        ("claude", "zzz-model", {}),  # a model no family resolves
        ("claude", None, {}),  # no model at all
        ("claude", "unknown", {}),
        (
            "cursor",
            "auto",
            {"resolved_model": "unknown", "resolved_model_known": False},
        ),  # an unattested multi-model harness
        ("", "claude-sonnet-5", {}),  # no harness
    ],
)
def test_an_unknown_model_or_family_fails_closed(world: World, agent: str, model: str | None, extra: dict) -> None:
    world.task("review-bad", agent, model, **extra)
    made = world.make_return(1)
    with pytest.raises(record.RecordError):
        world.record(made, task_id="review-bad")
    assert world.db_rows("attempts") == [] and not world.verdict_file(1).exists()


def test_a_missing_dispatch_record_fails_closed(world: World) -> None:
    with pytest.raises(record.RecordError, match="unreadable"):
        world.record(world.make_return(1), task_id="never-dispatched")
    assert world.db_rows("attempts") == []


def test_a_cursor_seat_counts_when_its_concrete_model_is_attested(world: World) -> None:
    world.task("review-cursor", "cursor", "auto", resolved_model="claude-opus-5-5", resolved_model_known=True)
    world.record(world.make_return(1), task_id="review-cursor")
    [attempt] = world.db_rows("attempts")
    assert (attempt["harness"], attempt["reviewer_family"]) == ("cursor", "anthropic")


# --- staleness ------------------------------------------------------------------------------------


@pytest.mark.parametrize("target", ["pack", "words", "gates", "lesson", "upstream", "digest", "learner_state"])
def test_a_manifest_input_that_changed_since_the_manifest_rejects_the_attempt_as_stale(
    world: World, target: str
) -> None:
    paths = {
        "pack": world.evidence_dir / f"{SLUG}.yaml",
        "words": world.evidence_dir / "_words.yaml",
        "gates": world.state_dir / "lesson-2.gates.yaml",
        "lesson": world.page_dir / "2.mdx",
        "upstream": world.page_dir / "1.mdx",
        "learner_state": world.state_dir / "lesson-2.learner-state.yaml",
    }
    manifest = yaml.safe_load(world.manifest(2).read_bytes())
    paths["digest"] = world.root / manifest["module_digest"]["path"]
    made = world.make_return(2)
    paths[target].write_bytes(paths[target].read_bytes() + b"# changed after the manifest\n")
    outcome = world.record(made)
    assert not outcome.accepted and record.MANIFEST_INPUTS_STALE in outcome.rejection_codes
    assert not world.verdict_file(2).exists()
    [attempt] = world.db_rows("attempts")
    assert attempt["verdict"] == "REJECTED" and record.MANIFEST_INPUTS_STALE in json.loads(
        attempt["rejection_codes_json"]
    )


def test_a_deleted_manifest_input_is_stale_too(world: World) -> None:
    made = world.make_return(2)
    (world.state_dir / "lesson-2.gates.yaml").unlink()
    assert record.MANIFEST_INPUTS_STALE in world.record(made).rejection_codes


# --- findings: lossless, none dropped -----------------------------------------------------------------


def test_no_finding_is_dropped_between_the_validator_and_the_database(world: World) -> None:
    page = world.page_dir / "2.mdx"
    practice = [{"audio": {
        "src": "/audio/a1/example.mp3",
        "credit": {"text": "Audio: Sample Speaker", "url": "https://example.test/credits"},
    }}]
    activity = (
        "<Observe client:only='react' "
        f'examples={{JSON.parse(`["Row one"]`)}} prompt={{{json.dumps(ACTIVITY_PROMPT)}}} '
        f"practice={{JSON.parse(`{json.dumps(practice)}`)}} />"
    )
    page.write_text(
        page.read_text(encoding="utf-8") + f'\n<TabItem label="Activities">\n\n{activity}\n\n</TabItem>\n',
        encoding="utf-8",
    )
    location = {"tab": "vpravy", "activity": "act-1", "step": None, "span": 0, "start": 0, "record_side": None}
    provenance = {
        "provenance_schema": 1,
        "lesson": {"level": LEVEL, "slug": SLUG, "n": 2},
        "spans": [
            {**location, "item": None, "block": "prompt", "role": "item_prompt", "text": ACTIVITY_PROMPT,
             "end": len(ACTIVITY_PROMPT), "source": "writer_prose", "ref": None, "record_kind": None,
             "option_origin": None, "is_key": None},
            {**location, "item": 0, "block": "opt_0", "role": "item_option", "text": ITEM,
             "end": len(ITEM), "source": "record", "ref": "W-1", "record_kind": "word",
             "option_origin": "record_derived", "is_key": True},
        ],
    }
    lock.write(world.state_dir / "lesson-2.provenance.yaml", lock.yaml_bytes(provenance))
    world.write_manifests((2,))
    findings = [
        finding("F-01"),
        finding("F-02", dimension="learner_fit", severity="MAJOR", expected="attested"),
        finding("F-03", dimension="fact", evidence=None, source_conflict="auto"),
        unsupported("F-04"),
        finding("F-05", locations=[], scope={"tab": "urok"}, dimension="english", could_be_a_gate="no"),
        finding(
            "F-06", dimension="activity", locations=[{"tab": "vpravy", "activity": "act-1", "item": 0, "quote": ITEM}]
        ),
        finding(
            "F-07", dimension="activity", locations=[{"tab": "vpravy", "activity": "act-1", "quote": ITEM}]
        ),
        finding(
            "F-08", dimension="activity", locations=[{"tab": "vpravy", "quote": "Audio: Sample Speaker"}]
        ),
    ]
    for item in findings:
        if "evidence" in item and item["evidence"] is None:
            item.pop("evidence")
    made = world.make_return(2, findings)
    outcome = world.record(made)
    assert outcome.accepted and outcome.findings == len(findings)
    returned = yaml.safe_load(made["review"].read_bytes())["findings"]
    rows = world.db_rows("findings", "attempt_id = '" + made["attempt_id"] + "'")
    assert len(rows) == len(returned) == len(findings)
    assert [row["finding_id"] for row in rows] == [item["id"] for item in returned]
    for row, item in zip(rows, returned, strict=True):
        assert json.loads(row["finding_json"]) == item  # the whole finding, as returned
        assert json.loads(row["locations_json"]) == item.get("locations", [])
    by_id = {row["finding_id"]: row for row in rows}
    assert len(json.loads(by_id["F-03"]["receipts_json"])) == 2  # every receipt, not the first one
    assert json.loads(by_id["F-01"]["receipts_json"]) == [returned[0]["evidence"]["receipt"]]
    assert by_id["F-04"]["evidence_kind"] == "unsupported_by_source"
    assert by_id["F-02"]["sub_dimension"] is None and by_id["F-04"]["sub_dimension"] == "calque"
    assert by_id["F-06"]["layer"] == "word_store"
    assert by_id["F-07"]["layer"] == "regenerate_lesson"


def test_visible_page_text_outside_units_is_citable(world: World) -> None:
    """Defect class: a sound Contract 2 return is rejected because learner-visible page text has no citation unit.

    The pinned page prints a gloss after a word in Lesson narration, flashcard faces, a vocabulary card's forms
    line and example, a Resources row and a title above the tabs; no expanded unit holds any of them verbatim. A
    prop the component never displays, or a forms line it hides because it only repeats the headword, stays
    uncitable.
    """
    words = [
        {
            "word": "word-a",
            "translation": "hidden-gloss",
            "pos": "noun",
            "forms": ["word-a", "form-a2"],
            "examples": ["Example sentence."],
        },
        {"word": "word-c", "forms": ["word-c", "word-c"]},
    ]
    cards = [{"front": "word-a", "back": "card-back"}, {"front": "word-b", "back": "other-back"}]
    (world.page_dir / "2.mdx").write_text(
        '---\ntitle: "Page title text"\n---\n\n'
        '<TabItem label="Урок — Lesson">\n\nSay word-a (gloss-a) twice.\n\n</TabItem>\n'
        '<TabItem label="Словник — Vocabulary">\n\n'
        f'<VocabCard client:only="react" words={{JSON.parse(`{json.dumps(words)}`)}} />\n\n'
        f'<FlashcardDeck client:only="react" cards={{JSON.parse(`{json.dumps(cards)}`)}} />\n\n'
        "</TabItem>\n"
        '<TabItem label="Ресурси — Resources">\n\n- 📚 **Author, «Book», grade 5, p. 9**\n\n</TabItem>\n',
        encoding="utf-8",
    )
    world.write_manifests((2,))
    visible = [
        ("urok", "word-a (gloss-a)"),
        ("slovnyk", "card-back"),
        ("slovnyk", "word-a, form-a2"),
        ("slovnyk", "Example sentence."),
        ("resursy", "Author, «Book», grade 5, p. 9"),
        ("page", "Page title text"),
    ]
    findings = [
        finding(f"F-0{index}", locations=[{"tab": tab, "quote": quote}])
        for index, (tab, quote) in enumerate(visible, 1)
    ]
    outcome = world.record(world.make_return(2, findings))
    assert outcome.accepted, outcome.rejection_codes

    for quote in ("hidden-gloss", "word-c, word-c"):
        hidden = world.make_return(2, [finding("F-01", locations=[{"tab": "slovnyk", "quote": quote}])])
        assert world.record(hidden).rejection_codes == [codes.LOCATION_NOT_IN_LESSON], quote


def test_a_database_row_missing_after_the_inserts_rolls_the_attempt_back(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    real = findings_db.insert_finding
    seen = []

    def lossy(conn, review_id, attempt_id, item, **kwargs):
        seen.append(item["id"])
        if len(seen) == 1:
            return  # a finding silently not stored
        real(conn, review_id, attempt_id, item, **kwargs)

    monkeypatch.setattr(findings_db, "insert_finding", lossy)
    made = world.make_return(2, [finding("F-01"), finding("F-02", dimension="fact")])
    with pytest.raises(record.RecordError, match="stored"):
        world.record(made)
    assert world.db_rows("attempts") == [] and world.db_rows("findings") == []
    assert not world.verdict_file(2).exists()


# --- settle items --------------------------------------------------------------------------------------


def test_an_unsupported_by_source_finding_opens_exactly_one_settle_item(world: World) -> None:
    made = world.make_return(2, [unsupported("F-01"), finding("F-02", dimension="fact")])
    outcome = world.record(made)
    [item] = world.db_rows("settle_items")
    assert outcome.settle_items == [item["item_id"]]
    assert item["finding_ref"] == f"{made['review_id']}/{made['attempt_id']}/F-01"
    assert item["outcome"] is None and item["kind"] == "unsupported_by_source"
    assert (item["level"], item["slug"], item["lesson_n"]) == (LEVEL, SLUG, 2)
    world.record(made)  # the same return recorded again opens nothing new
    assert len(world.db_rows("settle_items")) == 1


def test_a_resolved_unsupported_finding_opens_no_item(world: World) -> None:
    first = world.make_return(2, [unsupported("F-01")])
    world.record(first)
    made = world.make_return(
        2, [unsupported("F-01", status="resolved")], ids=(first["review_id"], "attempt-9"), previous=first["attempt_id"]
    )
    outcome = world.record(made)
    assert outcome.accepted, outcome.rejection_codes
    assert len(world.db_rows("settle_items")) == 1  # only the first attempt's active finding opened one


# --- budgets and the terminal transition --------------------------------------------------------------------


def test_each_revise_verdict_is_a_round_and_the_third_is_terminal(world: World) -> None:
    for round_ in (1, 2, 3):
        outcome = world.record(world.make_return(2, [finding("F-01", severity="MAJOR")]))
        assert outcome.verdict == "REVISE"
        [budget] = world.db_rows("budgets", "lesson_n = 2")
        assert budget["revise_rounds"] == round_
        assert bool(outcome.terminal) is (round_ == 3)
    assert (
        outcome.terminal[0]["transition"] == "operator" and outcome.terminal[0]["reason"] == "revise_budget_exhausted"
    )


def _revise(world: World) -> record.Outcome:
    return world.record(world.make_return(2, [finding("F-01", severity="MAJOR")]))


def _decide(world: World, budget: str, decided_by: str = "operator") -> int:
    conn = findings_db.connect(world.db)
    try:
        return findings_db.record_budget_operator_decision(
            conn, LEVEL, SLUG, 2, "one more round", decided_by, budget=budget
        )
    finally:
        conn.close()


def test_a_revise_round_past_the_terminal_budget_is_refused_and_counts_nothing(world: World) -> None:
    for _ in range(3):
        _revise(world)
    projection = world.verdict_file(2).read_bytes()
    attempts = len(world.db_rows("attempts"))
    outcome = _revise(world)  # the reviewer's reproduction: a fourth record after the terminal third
    assert not outcome.accepted and outcome.verdict == "REJECTED"
    assert outcome.rejection_codes == [record.BUDGET_TERMINAL] and not outcome.terminal
    assert "budget-decision" in outcome.next
    [budget] = world.db_rows("budgets", "lesson_n = 2")
    assert budget["revise_rounds"] == 3
    assert world.verdict_file(2).read_bytes() == projection
    rows = world.db_rows("attempts")
    assert len(rows) == attempts + 1 and rows[-1]["verdict"] == "REJECTED"
    assert json.loads(rows[-1]["rejection_codes_json"]) == [record.BUDGET_TERMINAL]
    assert world.db_rows("findings", f"attempt_id = '{rows[-1]['attempt_id']}'") == []


def test_a_refused_round_is_replayed_as_refused(world: World) -> None:
    for _ in range(3):
        _revise(world)
    made = world.make_return(2, [finding("F-01", severity="MAJOR")])
    first, again = world.record(made), world.record(made)
    assert first.rejection_codes == again.rejection_codes == [record.BUDGET_TERMINAL] and not again.accepted
    assert world.db_rows("budgets", "lesson_n = 2")[0]["revise_rounds"] == 3


def test_an_operator_decision_allows_one_more_round_then_the_budget_is_terminal_again(world: World) -> None:
    for _ in range(3):
        _revise(world)
    assert _decide(world, "revise_rounds") == 3
    fourth = _revise(world)
    assert fourth.accepted and world.db_rows("budgets", "lesson_n = 2")[0]["revise_rounds"] == 4
    assert fourth.terminal[0]["reason"] == "revise_budget_exhausted"  # a fourth round is terminal again
    fifth = _revise(world)
    assert fifth.rejection_codes == [record.BUDGET_TERMINAL]
    assert world.db_rows("budgets", "lesson_n = 2")[0]["revise_rounds"] == 4
    assert _decide(world, "revise_rounds") == 4
    assert _revise(world).accepted


def test_a_decision_for_another_lesson_or_before_the_budget_is_terminal_does_not_release_a_lesson(
    world: World,
) -> None:
    _revise(world)
    _revise(world)
    _decide(world, "revise_rounds")  # count 2: the budget is not terminal yet, the decision is spent by round 3
    assert _revise(world).accepted
    assert _revise(world).rejection_codes == [record.BUDGET_TERMINAL]


def test_an_approve_of_another_lesson_is_not_blocked_by_a_terminal_lesson(world: World) -> None:
    for _ in range(3):
        _revise(world)
    assert world.record(world.make_return(1)).accepted


def _spend_regenerations(world: World, count: int) -> None:
    conn = findings_db.connect(world.db)
    try:
        for n in [1, 2, 3, 1, 2, 3][:count]:
            fixloop.regenerate(conn, LEVEL, SLUG, n, [1, 2, 3], findings_db.load_parameters(), None)
    finally:
        conn.close()


def test_a_review_of_an_unregenerated_revise_manifest_is_refused_once_the_regenerations_are_spent(
    world: World,
) -> None:
    assert _revise(world).verdict == "REVISE"
    _spend_regenerations(world, 6)
    outcome = _revise(world)  # the same manifest, still REVISE, and nothing left to regenerate it with
    assert outcome.rejection_codes == [record.BUDGET_TERMINAL] and not outcome.accepted
    assert world.db_rows("budgets", "lesson_n = 2")[0]["revise_rounds"] == 1
    _decide(world, "regenerations")
    assert _revise(world).accepted
    assert world.db_rows("budgets", "lesson_n = 2")[0]["revise_rounds"] == 2


def test_the_review_of_the_last_regeneration_is_not_refused(world: World) -> None:
    assert _revise(world).verdict == "REVISE"
    _spend_regenerations(world, 6)
    regenerate_lesson_two(world)  # a new manifest: this is the regenerated lesson's own review
    assert world.record(world.make_return(2)).accepted


def test_regeneration_is_refused_past_the_budget_until_the_operator_decides(world: World) -> None:
    _spend_regenerations(world, 6)
    conn = findings_db.connect(world.db)
    try:
        params, lessons = findings_db.load_parameters(), [1, 2, 3]
        with pytest.raises(fixloop.TerminalTransition):
            fixloop.regenerate(conn, LEVEL, SLUG, 2, lessons, params, None)
        findings_db.record_budget_operator_decision(
            conn, LEVEL, SLUG, 2, "one more", "operator", budget="regenerations"
        )
        assert fixloop.regenerate(conn, LEVEL, SLUG, 2, lessons, params, None)["regenerations"] == 7
        with pytest.raises(fixloop.TerminalTransition):
            fixloop.regenerate(conn, LEVEL, SLUG, 2, lessons, params, None)
    finally:
        conn.close()


def _run_together(calls: list[Any]) -> list[Any]:
    """Run each call on its own thread and return the results (an exception is returned in place of one)."""
    results: list[Any] = [None] * len(calls)

    def run(index: int) -> None:
        try:
            results[index] = calls[index]()
        except BaseException as error:  # the test inspects what each contender got
            results[index] = error

    threads = [threading.Thread(target=run, args=(index,)) for index in range(len(calls))]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=60)
    assert not any(thread.is_alive() for thread in threads)
    return results


def test_two_concurrent_records_at_the_budget_edge_accept_exactly_one(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    _revise(world)
    _revise(world)  # two rounds spent: one more is allowed
    contenders = [world.make_return(2, [finding("F-01", severity="MAJOR")]) for _ in range(2)]
    # One shared expanded lesson. ``World.record`` rewrites it with
    # ``Path.write_text`` on every call. Concurrent contenders then race: one
    # truncates the file while the other validates, and ``validate_review``
    # reports ``lesson_unreadable`` plus ``location_not_in_lesson`` (an unreadable
    # document leaves ``units`` empty, and the location check still runs) before
    # the transaction prepends ``budget_terminal``. The document is an input, so
    # it is written once, before either contender runs.
    document = world.expanded(2)
    barrier = threading.Barrier(2, timeout=30)
    checked = record._rejection_codes

    def synchronized(*args: Any, **kwargs: Any) -> list[str]:
        result = checked(*args, **kwargs)
        barrier.wait()  # both have passed the early budget check; neither has begun the write transaction
        return result

    monkeypatch.setattr(record, "_rejection_codes", synchronized)
    outcomes = _run_together([lambda made=made: world.record(made, document_path=document) for made in contenders])
    assert all(isinstance(outcome, record.Outcome) for outcome in outcomes), outcomes
    assert sorted(outcome.accepted for outcome in outcomes) == [False, True]
    [refused] = [outcome for outcome in outcomes if not outcome.accepted]
    assert refused.rejection_codes == [record.BUDGET_TERMINAL]
    assert world.db_rows("budgets", "lesson_n = 2")[0]["revise_rounds"] == 3
    rows = {row["attempt_id"]: row for row in world.db_rows("attempts", "lesson_n = 2")}
    assert rows[refused.attempt_id]["verdict"] == "REJECTED"
    assert json.loads(rows[refused.attempt_id]["rejection_codes_json"]) == [record.BUDGET_TERMINAL]
    assert world.db_rows("findings", f"attempt_id = '{refused.attempt_id}'") == []


def test_a_decision_committed_before_the_write_transaction_is_honoured(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    for _ in range(3):
        _revise(world)  # terminal: a fourth round is refused unless the operator decides first
    made = world.make_return(2, [finding("F-01", severity="MAJOR")])
    checked = record._rejection_codes

    def decided_meanwhile(*args: Any, **kwargs: Any) -> list[str]:
        result = checked(*args, **kwargs)
        _decide(world, "revise_rounds")  # committed after every pre-transaction step, before the write transaction
        return result

    monkeypatch.setattr(record, "_rejection_codes", decided_meanwhile)
    outcome = world.record(made)
    assert outcome.accepted and outcome.verdict == "REVISE", outcome
    assert world.db_rows("budgets", "lesson_n = 2")[0]["revise_rounds"] == 4


def test_two_concurrent_regenerations_at_five_of_six_spend_exactly_one(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    _spend_regenerations(world, 5)
    barrier = threading.Barrier(2, timeout=30)
    real = findings_db.transaction
    armed = threading.local()

    def synchronized(conn: sqlite3.Connection) -> Any:
        if getattr(armed, "on", False):
            armed.on = False
            barrier.wait()  # both are about to open the write transaction
        return real(conn)

    monkeypatch.setattr(findings_db, "transaction", synchronized)
    params, lessons = findings_db.load_parameters(), [1, 2, 3]

    def regenerate() -> dict[str, Any]:
        conn = findings_db.connect(world.db)
        try:
            armed.on = True
            return fixloop.regenerate(conn, LEVEL, SLUG, 2, lessons, params, None)
        finally:
            conn.close()

    results = _run_together([regenerate, regenerate])
    assert sorted(type(result).__name__ for result in results) == ["TerminalTransition", "dict"], results
    [spent] = [result for result in results if isinstance(result, dict)]
    assert spent["regenerations"] == 6
    assert sum(row["regenerations"] for row in world.db_rows("budgets")) == 6


def test_a_revise_terminal_lesson_cannot_be_regenerated_until_the_operator_decides(world: World) -> None:
    for _ in range(3):
        _revise(world)
    conn = findings_db.connect(world.db)
    try:
        params, lessons = findings_db.load_parameters(), [1, 2, 3]
        with pytest.raises(fixloop.TerminalTransition) as terminal:
            fixloop.regenerate(conn, LEVEL, SLUG, 2, lessons, params, None)
        assert terminal.value.reason == fixloop.REASON_REVISE
        findings_db.record_budget_operator_decision(conn, LEVEL, SLUG, 2, "regenerate it", "operator")
        assert fixloop.regenerate(conn, LEVEL, SLUG, 2, lessons, params, None)["lesson"] == 2
    finally:
        conn.close()


def test_a_budget_decision_needs_a_decision_a_decider_and_a_known_budget(world: World) -> None:
    conn = findings_db.connect(world.db)
    try:
        for args, kwargs in (
            (("x", " "), {}),
            ((" ", "operator"), {}),
            (("x", "operator"), {"budget": "review_failures"}),
        ):
            with pytest.raises(findings_db.FindingsDbError):
                findings_db.record_budget_operator_decision(conn, LEVEL, SLUG, 2, *args, **kwargs)
        assert conn.execute("SELECT count(*) FROM budget_decisions").fetchone()[0] == 0
    finally:
        conn.close()


def test_the_fixloop_cli_records_a_budget_decision(world: World, capsys: pytest.CaptureFixture[str]) -> None:
    for _ in range(3):
        _revise(world)
    argv = ["--repo-root", str(world.root), "--db", str(world.db)]
    assert (
        fixloop.main([*argv, "budget-decision", LEVEL, SLUG, "2", "--decision", "one more", "--decided-by", "op"]) == 0
    )
    assert json.loads(capsys.readouterr().out) == {"budget": "revise_rounds", "counted": 3, "decision": "one more"}
    assert _revise(world).accepted


def test_an_approve_is_not_a_round(world: World) -> None:
    world.record(world.make_return(2))
    assert world.db_rows("budgets") == []


def test_a_review_failure_is_recorded_and_counted(world: World) -> None:
    for count in (1, 2, 3):
        made = world.make_return(2)
        outcome = record.record_return(
            None,
            manifest_path=world.manifest(2),
            task_id="review-claude",
            repo_root=world.root,
            db_path=world.db,
            tasks_dir=world.tasks_dir,
            review_id=made["review_id"],
            attempt_id=made["attempt_id"],
            failure="timeout",
        )
        assert outcome.verdict == "FAILED" and not outcome.accepted
        [budget] = world.db_rows("budgets", "lesson_n = 2")
        assert budget["review_failures"] == count
        assert bool(outcome.terminal) is (count == 3)
    assert outcome.terminal[0]["reason"] == "review_failure_after_fallback"
    failed = world.db_rows("attempts", "verdict = 'FAILED'")
    assert len(failed) == 3 and {row["failure_reason"] for row in failed} == {"timeout"}
    assert not world.verdict_file(2).exists()


def test_a_granted_retry_is_not_reported_terminal_by_the_recorder_until_the_next_failure(world: World) -> None:
    """Defect class: a granted retry still reported terminal by the recorder (#13531)."""

    def fail() -> record.Outcome:
        made = world.make_return(2)
        return record.record_return(
            None,
            manifest_path=world.manifest(2),
            task_id="review-claude",
            repo_root=world.root,
            db_path=world.db,
            tasks_dir=world.tasks_dir,
            review_id=made["review_id"],
            attempt_id=made["attempt_id"],
            failure="timeout",
        )

    for _ in range(3):
        outcome = fail()
    assert [item["reason"] for item in outcome.terminal] == ["review_failure_after_fallback"]
    conn = findings_db.connect(world.db)
    try:
        findings_db.record_review_failure_grant(conn, LEVEL, SLUG, 2, "one more attempt", "operator")
    finally:
        conn.close()
    granted = world.record(world.make_return(2))  # the 4th attempt, the one the grant allows
    assert granted.verdict == "APPROVE" and granted.terminal == []
    decide = ["--repo-root", str(world.root), "--db", str(world.db), "budget-decision", LEVEL, SLUG, "2"]
    assert fixloop.main([*decide, "--budget", "review_failures", "--decision", "again", "--decided-by", "x"]) == 2
    fifth = fail()
    assert [item["reason"] for item in fifth.terminal] == ["review_failure_after_fallback"]
    [budget] = world.db_rows("budgets", "lesson_n = 2")
    assert budget["review_failures"] == 4


def test_recording_the_same_failure_twice_counts_it_once(world: World) -> None:
    kwargs = dict(
        manifest_path=world.manifest(2),
        task_id="review-claude",
        repo_root=world.root,
        db_path=world.db,
        tasks_dir=world.tasks_dir,
        review_id="r-1",
        attempt_id="a-1",
        failure="crash",
    )
    record.record_return(None, **kwargs)
    assert record.record_return(None, **kwargs).replay
    assert world.db_rows("budgets")[0]["review_failures"] == 1


def test_two_concurrent_failure_records_of_one_attempt_count_it_once(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    made = world.make_return(2, [finding(evidence={"receipt": "r-fabricated"})])
    world.record(made)  # a rejected return: a --failure record counts it, once
    barrier = threading.Barrier(2, timeout=30)
    real_transaction, real_connect = findings_db.transaction, findings_db.connect
    armed = threading.local()

    def connect(*args: Any, **kwargs: Any) -> sqlite3.Connection:
        conn = real_connect(*args, **kwargs)
        armed.on = True  # the first write transaction after the connection opens is the one to synchronize
        return conn

    def synchronized(conn: sqlite3.Connection) -> Any:
        if getattr(armed, "on", False):
            armed.on = False
            barrier.wait()  # both are about to open the write transaction, whatever they read before it
        return real_transaction(conn)

    monkeypatch.setattr(findings_db, "connect", connect)
    monkeypatch.setattr(findings_db, "transaction", synchronized)

    def fail() -> record.Outcome:
        return record.record_return(
            None,
            manifest_path=world.manifest(2),
            task_id="review-claude",
            repo_root=world.root,
            db_path=world.db,
            tasks_dir=world.tasks_dir,
            review_id=made["review_id"],
            attempt_id=made["attempt_id"],
            failure="rejected_return",
        )

    outcomes = _run_together([fail, fail])
    assert all(isinstance(outcome, record.Outcome) for outcome in outcomes), outcomes
    assert sorted(outcome.replay for outcome in outcomes) == [False, True]
    [budget] = world.db_rows("budgets")
    assert budget["review_failures"] == 1


def test_a_rejected_return_is_counted_as_a_failed_review_by_a_later_failure_record(world: World) -> None:
    made = world.make_return(2, [finding(evidence={"receipt": "r-fabricated"})])
    world.record(made)
    assert world.db_rows("budgets") == []
    args = dict(
        manifest_path=world.manifest(2),
        task_id="review-claude",
        repo_root=world.root,
        db_path=world.db,
        tasks_dir=world.tasks_dir,
        review_id=made["review_id"],
        attempt_id=made["attempt_id"],
        failure="rejected_return",
    )
    record.record_return(None, **args)
    record.record_return(None, **args)
    [budget] = world.db_rows("budgets")
    assert budget["review_failures"] == 1
    [attempt] = world.db_rows("attempts")
    assert attempt["verdict"] == "REJECTED" and attempt["failure_reason"] == "rejected_return"


# --- replay ---------------------------------------------------------------------------------------------------


def test_recording_the_same_return_again_changes_nothing_but_repairs_a_missing_verdict_file(world: World) -> None:
    made = world.make_return(2, [finding("F-01", severity="MAJOR")])
    world.record(made)
    world.verdict_file(2).unlink()  # a crash between the database and the verdict file
    again = world.record(made)
    assert again.replay and again.accepted and world.verdict_file(2).is_file()
    assert len(world.db_rows("attempts")) == 1 and len(world.db_rows("findings")) == 1
    assert world.db_rows("budgets")[0]["revise_rounds"] == 1  # not counted twice


def test_a_different_return_for_a_recorded_attempt_is_refused(world: World) -> None:
    made = world.make_return(2)
    world.record(made)
    other = world.make_return(2, [finding("F-01")], ids=(made["review_id"], made["attempt_id"]))
    with pytest.raises(record.RecordError, match="different return"):
        world.record(other)


# --- a seeded lesson never enters the loop ----------------------------------------------------------------------------


def test_a_seeded_attempt_is_kept_apart_and_never_enters_the_fix_loop(world: World) -> None:
    made = world.make_return(2, [finding("F-01", severity="BLOCKER"), unsupported("F-02")])
    outcome = world.record(made, seed_id="seed-7")
    assert outcome.accepted and outcome.seed_id == "seed-7" and outcome.verdict_file is None and outcome.terminal == []
    [attempt] = world.db_rows("attempts")
    assert attempt["seed_id"] == "seed-7"
    assert {row["seed_id"] for row in world.db_rows("findings")} == {"seed-7"}
    assert world.db_rows("settle_items") == [] and world.db_rows("budgets") == []
    assert not world.verdict_file(2).exists()
    assert all(row["layer"] is None for row in world.db_rows("findings"))
    conn = findings_db.connect(world.db)
    try:
        assert (
            findings_db.module_attempts(conn, LEVEL, SLUG) == []
            and findings_db.module_findings(conn, LEVEL, SLUG) == []
        )
    finally:
        conn.close()


def test_a_seeded_failure_does_not_count_against_the_lesson(world: World) -> None:
    world.register_unit("seed-7", 2)
    record.record_return(
        None,
        manifest_path=world.manifest(2),
        task_id="review-claude",
        repo_root=world.root,
        db_path=world.db,
        tasks_dir=world.tasks_dir,
        review_id="r-1",
        attempt_id="a-1",
        failure="timeout",
        seed_id="seed-7",
    )
    assert world.db_rows("budgets") == []


# --- the database refuses a foreign schema version ------------------------------------------------------------------------


def test_record_refuses_a_database_with_another_schema_version(world: World) -> None:
    findings_db.connect(world.db).close()
    conn = sqlite3.connect(world.db)
    conn.execute("UPDATE schema_version SET version = 99")
    conn.commit()
    conn.close()
    with pytest.raises(findings_db.VersionMismatch):
        world.record(world.make_return(1))
    assert not world.verdict_file(1).exists()


# --- layers at record time ------------------------------------------------------------------------------------------------


def test_the_layer_is_assigned_from_the_provenance_at_record_time(world: World) -> None:
    span = {
        "tab": "urok",
        "step": "s1",
        "activity": None,
        "item": None,
        "block": 0,
        "span": 0,
        "start": 0,
        "end": len(PROSE),
        "source": "record",
        "ref": "T-1",
        "role": "record_print",
        "text": PROSE,
        "record_kind": "quote",
        "record_side": None,
        "option_origin": None,
        "is_key": None,
    }
    world.provenance(2, [span])
    world.record(world.make_return(2, [finding("F-01")]))
    assert world.db_rows("findings")[0]["layer"] == "pack"


# --- second seat -------------------------------------------------------------------------------------------------------------


@pytest.fixture
def sampled(monkeypatch: pytest.MonkeyPatch) -> None:
    real = findings_db.load_parameters
    monkeypatch.setattr(findings_db, "load_parameters", lambda *a, **kw: {**real(), "second_seat_divisor": 1})


def test_a_second_seat_review_on_the_same_manifest_writes_an_agreement_row(world: World, sampled: None) -> None:
    world.task("review-google", "agy", "gemini-3.8-flash-high")
    first = world.record(world.make_return(2, [finding("F-01", severity="MAJOR")]))
    assert first.verdict == "REVISE"
    made = world.make_return(2, [finding("F-01", severity="MAJOR")])
    outcome = world.record(made, task_id="review-google", second=True)
    assert outcome.accepted and outcome.agreement["agreed"] is True and outcome.verdict_file is None
    [row] = world.db_rows("agreement")
    assert (row["level"], row["slug"], row["lesson_n"], bool(row["agreed"])) == (LEVEL, SLUG, 2, True)
    assert json.loads(row["disagreed_json"]) == []
    assert world.db_rows("budgets")[0]["revise_rounds"] == 1  # the second seat is not a round
    assert (
        yaml.safe_load(world.verdict_file(2).read_bytes())["attempt_id"] == "attempt-1"
    )  # the first seat's verdict stands
    [second_attempt] = world.db_rows("attempts", "role = 'second'")
    assert second_attempt["reviewer_family"] == "google"


def test_a_blocking_disagreement_opens_a_settle_item_that_holds_the_module(world: World, sampled: None) -> None:
    world.task("review-google", "agy", "gemini-3.8-flash-high")
    world.record(world.make_return(2, [finding("F-01", severity="MAJOR")]))
    outcome = world.record(world.make_return(2), task_id="review-google", second=True)
    assert outcome.agreement["agreed"] is False
    [item] = world.db_rows("settle_items")
    assert item["kind"] == "second_seat_disagreement" and item["outcome"] is None
    assert item["finding_ref"].endswith("/attempt-1/F-01") and outcome.settle_items == [item["item_id"]]


def test_a_second_seat_of_the_first_reviewers_family_is_refused(world: World, sampled: None) -> None:
    world.record(world.make_return(2))
    world.task("review-claude-2", "claude", "claude-opus-5-5")  # the first reviewer's family
    with pytest.raises(record.RecordError, match="third family"):
        world.record(world.make_return(2), task_id="review-claude-2", second=True)
    assert world.db_rows("agreement") == [] and len(world.db_rows("attempts")) == 1


def test_a_second_seat_of_the_writers_family_is_a_rejected_attempt(world: World, sampled: None) -> None:
    world.record(world.make_return(2))
    world.task("review-gpt", "codex", "gpt-6.1-sol")  # the writer's family
    outcome = world.record(world.make_return(2), task_id="review-gpt", second=True)
    assert not outcome.accepted and outcome.verdict == "REJECTED"
    assert record.SAME_FAMILY_REVIEW in outcome.rejection_codes
    [second] = world.db_rows("attempts", "role = 'second'")
    assert second["verdict"] == "REJECTED" and record.SAME_FAMILY_REVIEW in json.loads(second["rejection_codes_json"])
    assert world.db_rows("agreement") == []


def test_a_second_seat_needs_the_lesson_to_be_sampled_and_a_first_review_on_that_manifest(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    world.task("review-google", "agy", "gemini-3.8-flash-high")
    real = findings_db.load_parameters
    monkeypatch.setattr(findings_db, "load_parameters", lambda *a, **kw: {**real(), "second_seat_divisor": 10**9})
    n = next(n for n in (1, 2, 3) if not second_seat.selected(LEVEL, SLUG, n, 10**9))
    with pytest.raises(record.RecordError, match="not in the second-seat sample"):
        world.record(world.make_return(n), task_id="review-google", second=True)
    monkeypatch.setattr(findings_db, "load_parameters", lambda *a, **kw: {**real(), "second_seat_divisor": 1})
    with pytest.raises(record.RecordError, match="no first-seat review"):
        world.record(world.make_return(n), task_id="review-google", second=True)


# --- #8892: eligibility and pairing are decided inside the write transaction, not before it -----------------------------


def _race_a_newer_first_attempt(
    world: World, monkeypatch: pytest.MonkeyPatch, *, task_id: str, agent: str, model: str
) -> dict[str, Any]:
    """Commit a newer first-seat attempt (``task_id``/``agent``/``model``) between the second seat's early,
    pre-transaction eligibility read and the write transaction that records it — a hook at that seam, not a
    sleep, exactly like ``test_a_decision_committed_before_the_write_transaction_is_honoured`` above.
    """
    real_rejection_codes = record._rejection_codes
    triggered = False
    committed: dict[str, Any] = {}

    def raced(*args: Any, **kwargs: Any) -> list[str]:
        nonlocal triggered
        result = real_rejection_codes(*args, **kwargs)
        if not triggered:
            triggered = True
            world.task(task_id, agent, model)
            committed["second_first_attempt"] = world.record(world.make_return(2), task_id=task_id)
        return result

    monkeypatch.setattr(record, "_rejection_codes", raced)
    return committed


def test_a_first_attempt_of_the_second_seats_own_family_committed_mid_race_refuses_it(
    world: World, monkeypatch: pytest.MonkeyPatch, sampled: None
) -> None:
    world.record(world.make_return(2))  # A1: family claude; the second seat's early check passes against it
    world.task("review-google", "agy", "gemini-3.8-flash-high")
    committed = _race_a_newer_first_attempt(
        world, monkeypatch, task_id="review-google-first", agent="agy", model="gemini-3.8-flash-high"
    )  # A2: same family as the second seat -- eligible against A1, not against A2
    before_budgets = world.db_rows("budgets")
    with pytest.raises(record.RecordError, match="third family"):
        world.record(world.make_return(2), task_id="review-google", second=True)
    assert committed["second_first_attempt"].accepted  # A2 itself landed fine: this is a third-family refusal only
    assert world.db_rows("budgets") == before_budgets
    assert world.db_rows("attempts", "role = 'second'") == []
    assert world.db_rows("agreement") == []
    assert len(world.db_rows("attempts", "role = 'first'")) == 2  # A1 and A2 only; no attempt row for the refusal


def test_a_differently_familied_first_attempt_committed_mid_race_is_paired_over_the_stale_one(
    world: World, monkeypatch: pytest.MonkeyPatch, sampled: None
) -> None:
    a1 = world.record(world.make_return(2))  # A1: family claude
    world.task("review-google", "agy", "gemini-3.8-flash-high")
    committed = _race_a_newer_first_attempt(
        world, monkeypatch, task_id="review-grok-first", agent="grok", model="grok-4.7"
    )  # A2: family xai -- a third family against the second seat too, so eligibility still holds
    outcome = world.record(world.make_return(2), task_id="review-google", second=True)
    assert outcome.accepted and outcome.agreement is not None
    [row] = world.db_rows("agreement")
    a2 = committed["second_first_attempt"]
    assert row["attempt_a"] == a2.attempt_id
    assert row["attempt_a"] != a1.attempt_id


# --- the CLI ---------------------------------------------------------------------------------------------------------------------------


def _argv(world: World, made: dict[str, Any], *extra: str) -> list[str]:
    return [
        str(made["review"]),
        "--manifest",
        str(world.manifest(made["n"])),
        "--lesson",
        str(world.expanded(made["n"])),
        "--ledger",
        str(made["ledger"]),
        "--task-id",
        "review-claude",
        "--repo-root",
        str(world.root),
        "--db",
        str(world.db),
        "--tasks-dir",
        str(world.tasks_dir),
        *extra,
    ]


def test_dispatched_lesson_record_refuses_task_local_findings_db(
    world: World, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    scratch = world.root / "worker-scratch"
    scratch.mkdir()
    monkeypatch.chdir(scratch)
    monkeypatch.setenv("LEARN_UKRAINIAN_DISPATCH_TASK_ID", "recording-worker")
    monkeypatch.setenv("LU_TASK_SCRATCH", str(scratch))
    monkeypatch.setattr(findings_db, "db_path", lambda *_args: world.db)
    made = world.make_return(1, [finding("F-01", severity="MAJOR")])
    argv = _argv(world, made)
    db_option = argv.index("--db")
    argv[db_option + 1] = "local.sqlite"

    assert record.main(argv) == 2
    refused = capsys.readouterr()
    assert refused.out == ""
    assert refused.err.startswith("error: findings_db_not_shared:")
    assert not world.db.exists()
    assert not (scratch / "local.sqlite").exists()
    assert not world.verdict_file(1).exists()

    del argv[db_option : db_option + 2]
    assert record.main(argv) == 0
    assert json.loads(capsys.readouterr().out)["verdict"] == "REVISE"
    assert [row["verdict"] for row in world.db_rows("attempts")] == ["REVISE"]
    assert [row["revise_rounds"] for row in world.db_rows("budgets")] == [1]


def test_the_cli_prints_one_json_object_and_exits_by_outcome(world: World, capsys: pytest.CaptureFixture[str]) -> None:
    assert record.main(_argv(world, world.make_return(1))) == 0
    accepted = json.loads(capsys.readouterr().out)
    assert (
        accepted["accepted"] is True
        and accepted["verdict"] == "APPROVE"
        and accepted["verdict_file"].endswith("lesson-1.verdict.yaml")
    )
    assert record.main(_argv(world, world.make_return(2, [finding(evidence={"receipt": "nope"})]))) == 1
    rejected = json.loads(capsys.readouterr().out)
    assert rejected["accepted"] is False and codes.RECEIPT_NOT_IN_LEDGER in rejected["rejection_codes"]
    assert "record --failure" in rejected["next"]
    for _ in range(2):
        assert record.main(_argv(world, world.make_return(2, [finding("F-01", severity="MAJOR")]))) == 0
    assert (
        record.main(_argv(world, world.make_return(2, [finding("F-01", severity="MAJOR")]))) == 3
    )  # the third REVISE is terminal
    assert json.loads(capsys.readouterr().out.split("\n}\n")[-2] + "\n}")["terminal"][0]["transition"] == "operator"
    assert record.main([*_argv(world, world.make_return(1)), "--task-id", "nope"]) == 2


def test_the_cli_help_lists_every_option_and_example() -> None:
    text = record.build_parser().format_help()
    for word in ("--failure", "--seed-id", "--second-seat", "--task-id", "Examples:", "Exit codes"):
        assert word in text


# --- a plan verdict written by record is accepted by plan-promote (the product path) -----------------------------------------------------------


def test_a_plan_verdict_written_by_record_is_accepted_by_plan_promote(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys
) -> None:
    from tests.build.test_fresh_plan_review import fake_verify, make_manifest
    from tests.curriculum.test_plan_validate import LEVEL as PLAN_LEVEL
    from tests.curriculum.test_plan_validate import SLUG as PLAN_SLUG
    from tests.helpers.plan_review_world import build_env

    monkeypatch.setattr("scripts.build.fresh.plan_manifest.verify_pack_strict", fake_verify())
    env = build_env(tmp_path / "tree")
    digest = make_manifest(env, capsys)
    tasks = tmp_path / "tasks"
    tasks.mkdir()
    # plan-promote binds the review to this dispatch store and this findings database (#12114)
    monkeypatch.setenv("LU_TASKS_DIR", str(tasks))
    monkeypatch.setattr(findings_db, "db_path", lambda _level, _root=None: tmp_path / "plan.sqlite")
    ledger = tmp_path / "review-receipts" / "review-p" / "attempt-p.jsonl"
    create_empty_ledger(ledger)
    _record(ledger, manifest=digest, result="attested result", attempt_id="attempt-p", review_id="review-p")
    required_receipts(ledger, digest, "review-p", "attempt-p")
    review = tmp_path / "plan.return.yaml"
    _dump(
        review,
        _review(
            kind="plan",
            manifest_hash=digest,
            checks={name: "clean" for name in PLAN_CHECKS},
            findings=[],
            attempt_id="attempt-p",
            review_id="review-p",
        ),
    )
    (tasks / "plan-review-task.result").write_bytes(review.read_bytes())
    (tasks / "plan-review-task.json").write_text(
        json.dumps({
            "task_id": "plan-review-task", "agent": "claude", "model": "claude-sonnet-5", "status": "done",
            "review_access": "full",
            "review_attempt": {"review_id": "review-p", "attempt_id": "attempt-p", "manifest_sha256": digest},
            "result_file": str(tasks / "plan-review-task.result"),
            "result_sha256": hashlib.sha256(review.read_bytes()).hexdigest(),
        }),
        encoding="utf-8",
    )
    assert pm.plan_review_status(PLAN_LEVEL, PLAN_SLUG, repo_root=env.root)["state"] == "unreviewed"

    outcome = record.record_return(
        review,
        manifest_path=env.state_dir / "plan-review.manifest.yaml",
        ledger_path=ledger,
        task_id="plan-review-task",
        repo_root=env.root,
        db_path=tmp_path / "plan.sqlite",
        tasks_dir=tasks,
    )
    assert outcome.accepted and outcome.verdict == "APPROVE" and outcome.verdict_file.endswith("plan-review.yaml")
    written = yaml.safe_load((env.state_dir / "plan-review.yaml").read_bytes())
    assert (
        written["verdict"] == "APPROVE"
        and written["attempt_id"] == "attempt-p"
        and written["manifest_sha256"] == digest
    )
    assert (env.state_dir / "plan-review.attempt-p.yaml").read_bytes() == review.read_bytes()
    assert pm.plan_review_status(PLAN_LEVEL, PLAN_SLUG, repo_root=env.root)["state"] == "reviewed_pending_promotion"

    receipt = promote_plan(
        PLAN_LEVEL, PLAN_SLUG, repo_root=env.root
    )  # the transactional promotion reads what record wrote
    assert (
        receipt["already_promoted"] is False
        and receipt["attempt_id"] == "attempt-p"
        and receipt["manifest_sha256"] == digest
    )
    assert pm.plan_review_status(PLAN_LEVEL, PLAN_SLUG, repo_root=env.root)["state"] == "reviewed_promoted"
    [row] = [r for r in _rows(tmp_path / "plan.sqlite", "attempts")]
    assert row["kind"] == "plan" and row["lesson_n"] is None and row["verdict"] == "APPROVE"


def test_a_plan_revise_is_written_and_promote_refuses_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys
) -> None:
    from tests.build.test_fresh_plan_review import fake_verify, make_manifest
    from tests.curriculum.test_plan_validate import LEVEL as PLAN_LEVEL
    from tests.curriculum.test_plan_validate import SLUG as PLAN_SLUG
    from tests.helpers.plan_review_world import build_env

    monkeypatch.setattr("scripts.build.fresh.plan_manifest.verify_pack_strict", fake_verify())
    env = build_env(tmp_path / "tree")
    digest = make_manifest(env, capsys)
    tasks = tmp_path / "tasks"
    tasks.mkdir()
    (tasks / "t.json").write_text(json.dumps({"agent": "claude", "model": "claude-sonnet-5"}), encoding="utf-8")
    ledger = tmp_path / "ledgers" / "review-p" / "attempt-p.jsonl"
    create_empty_ledger(ledger)
    receipt_id = _record(
        ledger, manifest=digest, result="attested result", attempt_id="attempt-p", review_id="review-p"
    )
    checks = {name: "clean" for name in PLAN_CHECKS}
    checks["sequencing"] = ["F-01"]
    plan_finding = {
        "id": "F-01",
        "status": "active",
        "locations": [{"lesson": 1, "step": "s1", "field": "teach", "quote": "first letter"}],
        "dimension": "plan_defect",
        "severity": "MAJOR",
        "claim": "A claim.",
        "evidence": {"receipt": receipt_id},
    }
    review = tmp_path / "plan.return.yaml"
    _dump(
        review,
        _review(
            kind="plan",
            manifest_hash=digest,
            checks=checks,
            findings=[plan_finding],
            attempt_id="attempt-p",
            review_id="review-p",
        ),
    )
    outcome = record.record_return(
        review,
        manifest_path=env.state_dir / "plan-review.manifest.yaml",
        ledger_path=ledger,
        task_id="t",
        repo_root=env.root,
        db_path=tmp_path / "plan.sqlite",
        tasks_dir=tasks,
    )
    assert outcome.accepted and outcome.verdict == "REVISE"
    assert yaml.safe_load((env.state_dir / "plan-review.yaml").read_bytes())["verdict"] == "REVISE"
    assert pm.plan_review_status(PLAN_LEVEL, PLAN_SLUG, repo_root=env.root)["state"] == "not_approved"
    with pytest.raises(pm.PlanReviewError):
        promote_plan(PLAN_LEVEL, PLAN_SLUG, repo_root=env.root)
    assert _rows(tmp_path / "plan.sqlite", "findings")[0]["layer"] == "plan"


def _rows(path: Path, table: str) -> list[sqlite3.Row]:
    conn = findings_db.connect(path)
    try:
        return conn.execute(f"SELECT * FROM {table}").fetchall()
    finally:
        conn.close()


# --- the cross-family gate --------------------------------------------------------------------------------


def test_a_first_seat_of_the_writers_own_family_is_a_rejected_attempt(world: World) -> None:
    world.task("review-gpt", "codex", "gpt-6.1-sol")  # the fixture's writer model is gpt-6.1-sol too
    made = world.make_return(2, [finding("F-01", severity="MAJOR")])
    outcome = world.record(made, task_id="review-gpt")
    assert not outcome.accepted and outcome.verdict == "REJECTED"
    assert record.SAME_FAMILY_REVIEW in outcome.rejection_codes
    [attempt] = world.db_rows("attempts")
    assert attempt["verdict"] == "REJECTED" and attempt["reviewer_family"] == attempt["writer_family"] == "openai"
    assert json.loads(attempt["rejection_codes_json"]) == [record.SAME_FAMILY_REVIEW]
    assert world.db_rows("findings") == [] and world.db_rows("budgets") == [] and world.db_rows("settle_items") == []
    assert not world.verdict_file(2).exists()


@pytest.mark.parametrize(
    "writer_record",
    [{"writer": "mystery-lane", "model": "mystery-model-9"}, {"writer": "auto", "model": "unknown"}, None],
)
def test_an_unresolvable_writer_identity_refuses_the_attempt_and_records_nothing(
    world: World, writer_record: dict[str, str] | None
) -> None:
    path = world.state_dir / "lesson-2.writer.yaml"
    if writer_record is None:
        path.unlink()
    else:
        path.write_bytes(yaml.safe_dump(writer_record).encode())
    made = world.make_return(2)
    with pytest.raises(record.RecordError, match=record.WRITER_IDENTITY_UNKNOWN) as raised:
        world.record(made)
    assert raised.value.code == record.WRITER_IDENTITY_UNKNOWN
    assert world.db_rows("attempts") == [] and not world.verdict_file(2).exists()
    assert not list(world.state_dir.glob("*.review.*"))


# --- the verdict file is a projection of the database ------------------------------------------------------


def latest_row(world: World, n: int) -> sqlite3.Row:
    conn = findings_db.connect(world.db)
    try:
        return findings_db.latest_accepted(conn, LEVEL, SLUG, "lesson", n)
    finally:
        conn.close()


def assert_file_is_latest_row(world: World, n: int) -> None:
    latest = latest_row(world, n)
    on_disk = yaml.safe_load(world.verdict_file(n).read_bytes())
    assert on_disk == {name: latest[name] for name in ("verdict", "attempt_id", "manifest_sha256", "validated_at")}


def fail_verdict_writes(monkeypatch: pytest.MonkeyPatch) -> dict[str, bool]:
    """Make every verdict-file write fail while ``switch["on"]``; returns the switch."""
    real = lock.atomic_write
    switch = {"on": True}

    def failing(path: Path, content: bytes, **kwargs: Any) -> None:
        if switch["on"] and Path(path).name.endswith(".verdict.yaml"):
            raise OSError("no space left on device")
        real(path, content, **kwargs)

    monkeypatch.setattr(lock, "atomic_write", failing)
    return switch


def test_a_failed_verdict_write_after_the_commit_keeps_the_attempt_and_reports_the_stale_file(
    world: World, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    world.record(world.make_return(2))  # APPROVE, published
    switch = fail_verdict_writes(monkeypatch)
    made = world.make_return(2, [finding("F-01", severity="MAJOR")])
    assert record.main(_argv(world, made)) == 2  # recorded, but the file could not follow
    printed = json.loads(capsys.readouterr().out)
    assert printed["accepted"] and printed["verdict"] == "REVISE" and "no space left" in printed["projection_error"]
    assert "--repair-projections" in printed["next"]
    assert latest_row(world, 2)["verdict"] == "REVISE" and len(world.db_rows("attempts")) == 2
    assert yaml.safe_load(world.verdict_file(2).read_bytes())["verdict"] == "APPROVE"  # stale, and the row says so
    switch["on"] = False
    assert record.main(_argv(world, made)) == 0  # recording it again republishes from the database
    assert_file_is_latest_row(world, 2)
    assert yaml.safe_load(world.verdict_file(2).read_bytes())["verdict"] == "REVISE"


def test_replaying_an_older_attempt_never_republishes_it_over_a_newer_one(world: World) -> None:
    one = world.make_return(2)
    world.record(one)  # attempt 1: APPROVE
    two = world.make_return(2, [finding("F-01", severity="MAJOR")])
    world.record(two)  # attempt 2: REVISE
    again = world.record(one)
    assert again.replay and again.verdict == "APPROVE"
    assert_file_is_latest_row(world, 2)
    on_disk = yaml.safe_load(world.verdict_file(2).read_bytes())
    assert (on_disk["verdict"], on_disk["attempt_id"]) == ("REVISE", two["attempt_id"])


def test_latest_is_the_highest_sequence_not_the_latest_timestamp(world: World) -> None:
    world.record(world.make_return(2), now="2031-01-01T00:00:00+00:00")
    two = world.make_return(2, [finding("F-01", severity="MAJOR")])
    world.record(two, now="2020-01-01T00:00:00+00:00")  # a clock that went backwards
    assert latest_row(world, 2)["attempt_id"] == two["attempt_id"]
    assert_file_is_latest_row(world, 2)


# --- the raw return is reserved, validated and stored as one set of bytes ---------------------------------------


def two_returns_of_one_attempt(world: World) -> tuple[dict[str, Any], dict[str, Any]]:
    """Two different returns under one attempt id (kept apart on disk: make_return names files by attempt)."""
    ids = ("review-x", "attempt-x")
    first = world.make_return(2, ids=ids)
    kept_first = world.out / "first.return.yaml"
    kept_first.write_bytes(first["review"].read_bytes())
    second = world.make_return(2, [finding("F-01", severity="MAJOR")], ids=ids)
    kept_second = world.out / "second.return.yaml"
    kept_second.write_bytes(second["review"].read_bytes())
    return {**first, "review": kept_first}, {**second, "review": kept_second}


def saved_return(world: World, made: dict[str, Any]) -> Path:
    return world.state_dir / f"lesson-2.review.{made['attempt_id']}.yaml"


def test_two_recorders_of_one_attempt_id_with_different_bytes_cannot_validate_one_and_store_the_other(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    a, b = two_returns_of_one_attempt(world)
    real = record._rejection_codes
    seen: list[str] = []

    def racing(*args: Any, **kwargs: Any) -> list[str]:
        # recorder B runs to its own reservation while recorder A is still validating
        with pytest.raises(record.RecordError) as raised:
            world.record(b)
        seen.append(raised.value.code)
        return real(*args, **kwargs)

    monkeypatch.setattr(record, "_rejection_codes", racing)
    outcome = world.record(a)
    assert seen == [record.ATTEMPT_RETURN_CONFLICT]
    assert outcome.accepted and outcome.findings == 0
    assert saved_return(world, a).read_bytes() == a["review"].read_bytes()
    [attempt] = world.db_rows("attempts")
    assert attempt["return_sha256"] == hashlib.sha256(a["review"].read_bytes()).hexdigest()
    assert world.db_rows("findings") == []  # B's finding was never stored


def test_a_reserved_return_replaced_before_the_insert_is_refused(world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    a, b = two_returns_of_one_attempt(world)
    real = record._rejection_codes

    def swapping(*args: Any, **kwargs: Any) -> list[str]:
        codes_ = real(*args, **kwargs)
        lock.atomic_write(saved_return(world, a), b["review"].read_bytes())  # replaced after the validation
        return codes_

    monkeypatch.setattr(record, "_rejection_codes", swapping)
    with pytest.raises(record.RecordError, match=record.ATTEMPT_RETURN_CONFLICT):
        world.record(a)
    assert world.db_rows("attempts") == [] and not world.verdict_file(2).exists()


def test_a_reserved_return_replaced_during_the_insert_rolls_the_transaction_back(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    a, b = two_returns_of_one_attempt(world)
    real = findings_db.insert_attempt

    def swapping(conn: Any, row: dict[str, Any]) -> None:
        real(conn, row)
        lock.atomic_write(saved_return(world, a), b["review"].read_bytes())  # replaced after the row is written

    monkeypatch.setattr(findings_db, "insert_attempt", swapping)
    with pytest.raises(record.RecordError, match=record.ATTEMPT_RETURN_CONFLICT):
        world.record(a)
    assert world.db_rows("attempts") == [] and world.db_rows("findings") == [] and not world.verdict_file(2).exists()


def test_a_reserved_return_swapped_during_validation_and_restored_is_not_what_is_validated(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    ids = ("review-x", "attempt-x")
    bad = world.make_return(
        2, [finding("F-01", locations=[{"tab": "urok", "quote": "no such text in the unit"}])], ids=ids
    )
    bad_bytes = bad["review"].read_bytes()
    kept_bad = world.out / "bad.return.yaml"
    kept_bad.write_bytes(bad_bytes)
    good = world.make_return(2, [finding("F-01")], ids=ids)  # valid on its own, same attempt id
    good_bytes = good["review"].read_bytes()
    assert good_bytes != bad_bytes
    reserved = saved_return(world, bad)
    real = record.validate_review

    def swapping(path: Path, **kwargs: Any) -> Any:
        assert Path(path) != reserved  # the validator is never pointed at the reserved name
        lock.atomic_write(reserved, good_bytes)  # a valid return sits under the name while validating...
        try:
            return real(path, **kwargs)
        finally:
            lock.atomic_write(reserved, bad_bytes)  # ...and the recorded bytes are back before the hash check

    monkeypatch.setattr(record, "validate_review", swapping)
    outcome = world.record({**bad, "review": kept_bad})
    assert not outcome.accepted and outcome.verdict == "REJECTED"
    assert codes.QUOTE_NOT_IN_UNIT in outcome.rejection_codes
    assert world.db_rows("findings") == []
    [attempt] = world.db_rows("attempts")
    assert attempt["verdict"] == "REJECTED" and attempt["return_sha256"] == hashlib.sha256(bad_bytes).hexdigest()


def test_a_different_return_under_a_reserved_name_is_refused_even_with_no_row(world: World) -> None:
    a, b = two_returns_of_one_attempt(world)
    record._reserve_return(world.root, world.state_dir, saved_return(world, a).name, a["review"].read_bytes())
    with pytest.raises(record.RecordError, match=record.ATTEMPT_RETURN_CONFLICT):
        world.record(b)
    assert saved_return(world, a).read_bytes() == a["review"].read_bytes() and world.db_rows("attempts") == []
    assert world.record(a).accepted  # the same bytes under the reserved name are the same attempt: idempotent
    assert not list(world.state_dir.glob(".lesson-2.review.*"))  # no temporary file is left behind


# --- claims raised against an older manifest are moot once the lesson is reviewed on a newer one ------------------


def regenerate_lesson_two(world: World) -> None:
    (world.page_dir / "2.mdx").write_text("# Lesson 2 regenerated\n", encoding="utf-8")
    world.write_manifests((2, 3))


def test_a_newer_manifests_accepted_attempt_closes_the_older_open_items_as_moot(world: World) -> None:
    old = world.make_return(2, [unsupported("F-01")])
    world.record(old)
    [item] = world.db_rows("settle_items")
    old_manifest = world.digest(2)
    regenerate_lesson_two(world)
    assert world.digest(2) != old_manifest
    new = world.make_return(2)  # the regenerated lesson no longer makes the claim
    outcome = world.record(new)
    assert outcome.accepted and outcome.moot_items == [item["item_id"]]
    [closed] = world.db_rows("settle_items")
    assert closed["outcome"] == findings_db.MOOT_SUPERSEDED and closed["superseded_by"] == new["attempt_id"]
    assert not closed["needs_operator"] and closed["manifest_sha256"] == old_manifest


def test_a_claim_raised_again_on_the_new_manifest_opens_a_new_item(world: World) -> None:
    world.record(world.make_return(2, [unsupported("F-01")]))
    regenerate_lesson_two(world)
    again = world.make_return(2, [unsupported("F-01")])
    outcome = world.record(again)
    items = world.db_rows("settle_items", "1=1 ORDER BY item_id")
    assert [row["outcome"] for row in items] == [findings_db.MOOT_SUPERSEDED, None]
    assert items[1]["manifest_sha256"] == world.digest(2) and outcome.settle_items == [items[1]["item_id"]]


def test_an_attempt_on_the_same_manifest_closes_nothing_and_neither_does_another_lesson(world: World) -> None:
    world.record(world.make_return(2, [unsupported("F-01")]))
    world.record(world.make_return(2))  # a re-review of the same manifest
    world.record(world.make_return(1))  # another lesson
    assert [row["outcome"] for row in world.db_rows("settle_items")] == [None]


def test_nothing_is_closed_when_the_attempts_manifest_is_not_the_current_one(world: World) -> None:
    world.record(world.make_return(2, [unsupported("F-01")]))
    regenerate_lesson_two(world)
    newer = world.make_return(2)
    sidecar = world.state_dir / "lesson-2.manifest.sha256"
    kept = sidecar.read_bytes()
    sidecar.unlink()  # the engine's pointer is gone: current is unknown
    outcome = world.record(newer)
    assert outcome.accepted and outcome.moot_items == [] and "cannot be established" in outcome.moot_note
    assert [row["outcome"] for row in world.db_rows("settle_items")] == [None]
    sidecar.write_bytes(kept)  # the pointer is back; the attempt is replayed and now closes what it made moot
    replayed = world.record(newer)
    assert replayed.replay and len(replayed.moot_items) == 1 and replayed.moot_note is None
    [closed] = world.db_rows("settle_items")
    assert closed["outcome"] == findings_db.MOOT_SUPERSEDED and closed["superseded_by"] == newer["attempt_id"]
    assert world.record(newer).moot_items == []  # idempotent: nothing is left to close


def test_repair_projections_closes_the_items_record_could_not(world: World) -> None:
    world.record(world.make_return(2, [unsupported("F-01")]))
    regenerate_lesson_two(world)
    newer = world.make_return(2)
    sidecar = world.state_dir / "lesson-2.manifest.sha256"
    kept = sidecar.read_bytes()
    sidecar.unlink()
    world.record(newer)
    sidecar.write_bytes(kept)
    conn = findings_db.connect(world.db)
    try:
        repair = fixloop.repair_projections(conn, world.root, LEVEL, SLUG)
        again = fixloop.repair_projections(conn, world.root, LEVEL, SLUG)
    finally:
        conn.close()
    [item] = world.db_rows("settle_items")
    assert repair["moot_closed"] == [str(item["item_id"])] and again["moot_closed"] == []
    assert item["outcome"] == findings_db.MOOT_SUPERSEDED


def _with_placeholder_prompt_sha(made: dict[str, Any]) -> None:
    """Make the return look like a seat that left the template's prompt_sha256 line untouched."""
    path = made["review"]
    doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    doc["reviewer"]["prompt_sha256"] = "PLACEHOLDER"
    text = yaml.safe_dump(doc, allow_unicode=True, sort_keys=False).replace(
        "prompt_sha256: PLACEHOLDER", 'prompt_sha256: "<prompt_sha256>"'
    )
    assert 'prompt_sha256: "<prompt_sha256>"' in text
    path.write_text(text, encoding="utf-8")


def _rendered(world: World, made: dict[str, Any], access: str = "isolated") -> str:
    from scripts.review.prompts.render import render

    rendered = render(
        world.manifest(made["n"]), repo_root=world.root, review_id=made["review_id"],
        attempt_id=made["attempt_id"], review_access=access,
    )
    sha = record.rendered_prompt_sha256(
        world.manifest(made["n"]), world.root, made["review_id"], made["attempt_id"], access
    )
    assert sha is not None
    assert rendered.prompt_sha256 == sha
    prompt = world.out / f"{sha}.prompt"
    prompt.write_bytes(rendered.prompt.encode("utf-8"))
    if not hasattr(world, "rendered_prompts"):
        world.rendered_prompts = {}
    world.rendered_prompts[sha] = {
        "prompt_file": str(prompt),
        "review_contract": {"prompt_sha256": sha, "machinery_dependencies": rendered.machinery_dependencies},
    }
    return sha


def test_placeholder_attestation_keeps_recorded_core_but_rejects_tampering(world, monkeypatch, tmp_path):
    """Defect class: rules churn invalidates a paid return, or an archived prefix bypasses proof checks."""
    from lu_machinery.lib import rules_core
    from lu_machinery.review.render_contract import ReviewContractError, check_launch_contract, check_render_contract

    from scripts.review.prompts.render import REPO_ROOT, render_prompt

    core = tmp_path / "rules" / "core.md"
    core.parent.mkdir()
    core.write_text("Original trusted rules\n")
    # The installed release reads its own shipped rules and takes no rules directory from the environment.
    released_source = rules_core.source_path
    monkeypatch.setattr(rules_core, "source_path", lambda rel, root=None: (
        core.parent / Path(rel).relative_to(rules_core.RULES_DIR_REL)
        if Path(rel).is_relative_to(rules_core.RULES_DIR_REL) else released_source(rel, root)))
    made = world.make_return(2)
    sent = _rendered(world, made)
    world.task("review-historical", "claude", "claude-sonnet-5", prompt_sha256=sent,
               review_attempt=_bound(world, made))
    _with_placeholder_prompt_sha(made)
    world.capture_result(made, "review-historical")
    task_path = world.tasks_dir / "review-historical.json"
    task = json.loads(task_path.read_bytes())
    prompt_path = Path(task["prompt_file"])
    original, _, _ = render_prompt(world.manifest(2), repo_root=world.root, output_path=prompt_path,
                                   review_id=made["review_id"], attempt_id=made["attempt_id"], review_access="isolated")
    kwargs = dict(task_id="review-historical", tasks_dir=world.tasks_dir, manifest_path=world.manifest(2),
                  root=world.root, **_bound(world, made))
    raw = made["review"].read_bytes()
    expected = record.attest_prompt_sha256(raw, sent)
    assert record.attested_return(raw, **kwargs) == expected
    core.write_text("Changed trusted rules\n")
    assert record.attested_return(raw, **kwargs) == expected
    with pytest.raises(ReviewContractError, match="review_rules_core_changed"):
        check_render_contract(prompt_path, original, REPO_ROOT)
    with pytest.raises(ReviewContractError, match="review_rules_core_changed"):
        check_launch_contract(task["review_contract"], REPO_ROOT, Path(sys.executable))
    for changed in (original.replace("Original trusted rules", "Tampered trusted rules", 1), original + "\nforged body"):
        altered = json.loads(json.dumps(task))
        prompt_path.write_text(changed)
        altered["prompt_sha256"] = altered["review_contract"]["prompt_sha256"] = hashlib.sha256(changed.encode()).hexdigest()
        task_path.write_text(json.dumps(altered))
        with pytest.raises(record.RecordError, match=record.PROMPT_SHA256_UNATTESTABLE):
            record.attested_return(raw, **kwargs)
    prompt_path.write_text(original)
    task_path.write_text(json.dumps(task))
    outcome = world.record(made, task_id="review-historical")
    assert outcome.accepted, outcome.rejection_codes


def _bound(world: World, made: dict[str, Any], **override: str) -> dict[str, str]:
    """The ``review_attempt`` block delegate.py writes into a --review-attempt dispatch record (#9022)."""
    manifest_sha = hashlib.sha256(world.manifest(made["n"]).read_bytes()).hexdigest()
    return {
        "review_id": made["review_id"],
        "attempt_id": made["attempt_id"],
        "manifest_sha256": manifest_sha,
        **override,
    }


def _assert_unattestable_records_nothing(
    world: World, made: dict[str, Any], *, task_id: str = "review-claude", cause: str
) -> None:
    """A placeholder return that cannot be attested is refused by name, with no saved return and no attempts row (#9130)."""
    with pytest.raises(record.RecordError) as raised:
        world.record(made, task_id=task_id)
    assert raised.value.code == record.PROMPT_SHA256_UNATTESTABLE
    assert cause in str(raised.value)
    assert not list(world.state_dir.glob(f"*{made['attempt_id']}*"))
    assert not world.db.exists() or world.db_rows("attempts") == []


def test_another_tasks_record_never_attests_this_return(world: World) -> None:
    """Codex r2: a record holding the right render hash but bound to another attempt (or to none) supplies nothing."""
    made = world.make_return(2)
    sent = _rendered(world, made)
    world.task(
        "review-other",
        "claude",
        "claude-sonnet-5",
        prompt_sha256=sent,
        review_attempt=_bound(world, made, attempt_id="attempt-other"),
    )
    world.task("review-unbound", "claude", "claude-sonnet-5", prompt_sha256=sent)
    for task_id in ("review-other", "review-unbound"):
        assert (
            record.dispatch_prompt_sha256(
                task_id,
                world.tasks_dir,
                review_id=made["review_id"],
                attempt_id=made["attempt_id"],
                manifest_sha256=_bound(world, made)["manifest_sha256"],
            )
            is None
        )
    _with_placeholder_prompt_sha(made)
    for task_id in ("review-other", "review-unbound"):
        _assert_unattestable_records_nothing(world, made, task_id=task_id, cause="not bound to review")


@pytest.mark.parametrize("access", [None, "isolated", "full"])
def test_the_template_prompt_sha_placeholder_is_attested_from_a_bound_dispatch_record(world: World, access) -> None:
    """#9022: a seat cannot hash its own prompt; the dispatch hash is attested when it equals this attempt's render."""
    made = world.make_return(2)
    sent = _rendered(world, made, access or "isolated")
    world.task(
        "review-attested",
        "claude",
        "claude-sonnet-5",
        prompt_sha256=sent,
        review_attempt=_bound(world, made),
        **({"review_access": access} if access else {}),
    )
    _with_placeholder_prompt_sha(made)
    outcome = world.record(made, task_id="review-attested")
    assert outcome.accepted, outcome.rejection_codes
    saved = yaml.safe_load((world.root / outcome.saved_return).read_text(encoding="utf-8"))
    assert saved["reviewer"]["prompt_sha256"] == sent
    [attempt] = world.db_rows("attempts")
    assert attempt["prompt_sha256"] == sent


def test_a_dispatch_hash_that_is_not_this_attempts_render_is_never_attested(world: World) -> None:
    """A wrong or stale task record (its prompt is not this manifest rendered with these ids) supplies nothing."""
    made = world.make_return(2)
    world.task("review-stale", "claude", "claude-sonnet-5", prompt_sha256="ab" * 32, review_attempt=_bound(world, made))
    _with_placeholder_prompt_sha(made)
    _assert_unattestable_records_nothing(world, made, task_id="review-stale", cause="is not the hash of this attempt")


def test_attest_prompt_sha256_touches_only_the_reviewer_field() -> None:
    sent = "cd" * 32
    one = b'reviewer:\n  model: m\n  prompt_sha256: "<prompt_sha256>"\nchecks: {}\n'
    assert record.attest_prompt_sha256(one, sent) == one.replace(b"<prompt_sha256>", sent.encode())
    assert record.attest_prompt_sha256(one, None) == one
    real = b'reviewer:\n  prompt_sha256: "' + b"ef" * 32 + b'"\n'
    assert record.attest_prompt_sha256(real, sent) == real
    # a finding's block-scalar text that happens to contain the placeholder line is never rewritten
    claim = (
        b'reviewer:\n  prompt_sha256: "' + b"ef" * 32 + b'"\n'
        b'findings:\n  - claim: |\n      prompt_sha256: "<prompt_sha256>"\n'
    )
    assert record.attest_prompt_sha256(claim, sent) == claim
    mixed = b"reviewer:\n  prompt_sha256: \"<prompt_sha256>'\n"  # mismatched quotes: not the template line
    assert record.attest_prompt_sha256(mixed, sent) == mixed


def test_a_render_failure_refuses_an_unattestable_return_before_saving(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    made = world.make_return(2)
    sent = _rendered(world, made)
    world.task("review-attested", "claude", "claude-sonnet-5", prompt_sha256=sent, review_attempt=_bound(world, made))
    _with_placeholder_prompt_sha(made)
    monkeypatch.setattr(
        record, "_render_prompt_sha256", lambda *a, **kw: (None, "the manifest pins a file that is not there")
    )
    _assert_unattestable_records_nothing(world, made, task_id="review-attested", cause="cannot be rendered")


def test_a_placeholder_line_the_recorder_cannot_replace_refuses_before_saving(world: World) -> None:
    made = world.make_return(2)
    sent = _rendered(world, made)
    world.task("review-attested", "claude", "claude-sonnet-5", prompt_sha256=sent, review_attempt=_bound(world, made))
    _with_placeholder_prompt_sha(made)
    text = made["review"].read_text(encoding="utf-8")
    made["review"].write_text(text.replace('"<prompt_sha256>"', "'<prompt_sha256>'  # seat comment"), encoding="utf-8")
    _assert_unattestable_records_nothing(world, made, task_id="review-attested", cause="not in the form")


def test_a_bare_exact_placeholder_is_attested(world: World) -> None:
    """#13530: a seat that drops the template's quotes (``prompt_sha256: <prompt_sha256>``) is attested, not refused."""
    made = world.make_return(2)
    sent = _rendered(world, made)
    world.task("review-attested", "claude", "claude-sonnet-5", prompt_sha256=sent, review_attempt=_bound(world, made))
    _with_placeholder_prompt_sha(made)
    text = made["review"].read_text(encoding="utf-8")
    made["review"].write_text(text.replace('"<prompt_sha256>"', "<prompt_sha256>"), encoding="utf-8")
    outcome = world.record(made, task_id="review-attested")
    assert outcome.accepted, outcome.rejection_codes
    saved = yaml.safe_load((world.root / outcome.saved_return).read_text(encoding="utf-8"))
    assert saved["reviewer"]["prompt_sha256"] == sent


_REAL = "ef" * 32


@pytest.mark.parametrize(
    "text",
    [
        pytest.param("reviewer:\n  prompt_sha256: <prompt_sha256>  # seat\n", id="bare-trailing-comment"),
        pytest.param('reviewer:\n  prompt_sha256: "<prompt_sha256>" # seat\n', id="quoted-trailing-comment"),
        pytest.param("reviewer:\n  prompt_sha256: x<prompt_sha256>\n", id="char-before"),
        pytest.param("reviewer:\n  prompt_sha256: <prompt_sha256>x\n", id="char-after"),
        pytest.param('reviewer:\n  prompt_sha256: " <prompt_sha256>"\n', id="space-inside-quotes"),
        pytest.param("reviewer:\n  prompt_sha256: <prompt_sha256>>\n", id="doubled-bracket"),
        pytest.param(
            f'reviewer:\n  prompt_sha256: "{_REAL}"\n  prompt_sha256: <prompt_sha256>\n', id="second-key-after-real"
        ),
        pytest.param(
            f'reviewer:\n  prompt_sha256: "{_REAL}"\n  prompt_sha256: "<prompt_sha256>"\n',
            id="second-key-after-real-quoted",
        ),
        pytest.param(
            "reviewer:\n  prompt_sha256: <prompt_sha256>\n  prompt_sha256: <prompt_sha256>\n", id="second-key-twice"
        ),
        pytest.param(
            f'reviewer:\n  "prompt_sha256": "{_REAL}"\n  prompt_sha256: <prompt_sha256>\n', id="second-key-quoted"
        ),
        pytest.param(
            f"reviewer:\n  ? prompt_sha256\n  : {_REAL}\n  prompt_sha256: <prompt_sha256>\n", id="second-key-explicit"
        ),
        pytest.param(
            f'reviewer:\n  "prompt\\x5fsha256": "{_REAL}"\n  prompt_sha256: <prompt_sha256>\n', id="second-key-escaped"
        ),
        pytest.param(
            f"base: &b\n  prompt_sha256: {_REAL}\nreviewer:\n  <<: *b\n  prompt_sha256: <prompt_sha256>\n",
            id="second-key-merged",
        ),
        pytest.param(
            "reviewer:\n  prompt_sha256: <prompt_sha256>\nreviewer:\n  prompt_sha256: <prompt_sha256>\n",
            id="second-reviewer-mapping",
        ),
        pytest.param(
            f'reviewer:\n  prompt_sha256: <prompt_sha256>\n<<:\n  reviewer:\n    prompt_sha256: "{_REAL}"\n',
            id="second-reviewer-merged-at-top",
        ),
        pytest.param(
            f'reviewer:\n  prompt_sha256: <prompt_sha256>\n"<<":\n  reviewer:\n    prompt_sha256: "{_REAL}"\n',
            id="second-reviewer-quoted-merge-at-top",
        ),
        pytest.param(
            f'reviewer:\n  "\\x3c<": {{prompt_sha256: "{_REAL}"}}\n  prompt_sha256: <prompt_sha256>\n',
            id="second-key-escaped-merge",
        ),
        pytest.param(
            f"reviewer:\n  !!str <<: {{prompt_sha256: {_REAL}}}\n  prompt_sha256: <prompt_sha256>\n",
            id="second-key-str-tagged-merge",
        ),
        pytest.param(
            f"reviewer:\n  !!binary cHJvbXB0X3NoYTI1Ng==: {_REAL}\n  prompt_sha256: <prompt_sha256>\n",
            id="second-key-binary-tag",
        ),
        pytest.param(
            f"!!binary cmV2aWV3ZXI=:\n  prompt_sha256: {_REAL}\nreviewer:\n  prompt_sha256: <prompt_sha256>\n",
            id="second-reviewer-binary-tag",
        ),
        pytest.param("reviewer:\n  prompt_sha256: <prompt_sha256>\n".encode("utf-16"), id="not-utf-8"),
        pytest.param("reviewer:\n  model: m\nprompt_sha256: <prompt_sha256>\n", id="outside-reviewer-top-level"),
        pytest.param(
            "reviewer:\n  model: m\nchecks:\n  prompt_sha256: <prompt_sha256>\n", id="outside-reviewer-other-map"
        ),
        pytest.param("reviewer: {model: m, prompt_sha256: <prompt_sha256>}\n", id="flow-style"),
        pytest.param("reviewer:\nprompt_sha256: <prompt_sha256>\n", id="indent-zero"),
        pytest.param("reviewer:\n  model: m\n    prompt_sha256: <prompt_sha256>\n", id="indent-over"),
        pytest.param(f"reviewer:\n  prompt_sha256: {_REAL}\n", id="real-digest-bare"),
        pytest.param(f"reviewer:\n  prompt_sha256: '{_REAL}'\n", id="real-digest-quoted"),
    ],
)
def test_a_placeholder_that_is_not_the_single_exact_reviewer_line_is_never_attested(text: str | bytes) -> None:
    """#13530 held-out set: only the one reviewer prompt_sha256 line whose value is exactly the placeholder is filled."""
    data = text if isinstance(text, bytes) else text.encode()
    assert record.attest_prompt_sha256(data, "cd" * 32) == data


def _attestable_placeholder_return(world: World) -> dict[str, Any]:
    made = world.make_return(2)
    sent = _rendered(world, made)
    world.task("review-attested", "claude", "claude-sonnet-5", prompt_sha256=sent, review_attempt=_bound(world, made))
    _with_placeholder_prompt_sha(made)
    world.capture_result(made, "review-attested")
    made["sent"] = sent
    return made


@pytest.mark.parametrize(
    ("line_end", "prefix", "comment"),
    [
        pytest.param(b"\r\n", b"", b"", id="crlf"),
        pytest.param(b"\r", b"", b"", id="cr"),
        pytest.param(b"\n", b"\xef\xbb\xbf", b"", id="utf8-bom"),
        pytest.param(b"\n", b"", "# Seat’s comment\n".encode(), id="column-zero-comment"),
    ],
)
def test_recorder_attests_placeholder_in_alternate_layouts(
    world: World, line_end: bytes, prefix: bytes, comment: bytes,
) -> None:
    """#13533 regression: placeholder location depends on line-ending/BOM/comment layout."""
    made = _attestable_placeholder_return(world)
    path = made["review"]
    doc = yaml.safe_load(path.read_bytes())
    text = yaml.safe_dump({"reviewer": doc.pop("reviewer"), **doc}, sort_keys=False, allow_unicode=True).encode()
    data = prefix + text.replace(b"  prompt_sha256:", comment + b"  prompt_sha256:", 1).replace(b"\n", line_end)
    path.write_bytes(data)
    world.capture_result(made, "review-attested")

    outcome = world.record(made, task_id="review-attested")

    assert outcome.accepted, outcome.rejection_codes
    saved = (world.root / outcome.saved_return).read_bytes()
    assert saved == data.replace(b"<prompt_sha256>", f'"{made["sent"]}"'.encode(), 1)


def test_a_relative_manifest_path_attests_like_an_absolute_one(
    world: World, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """#9130: the CLI resolves its paths against the caller's directory, so --repo-root cannot re-base the manifest."""
    made = _attestable_placeholder_return(world)
    argv = _argv(world, made, "--task-id", "review-attested")
    absolute_manifest = str(world.manifest(2))
    monkeypatch.chdir(world.root.parent)  # not the repo root: a repo-root-relative resolution would miss the manifest
    relative = {
        absolute_manifest: os.path.relpath(absolute_manifest),
        str(made["review"]): os.path.relpath(made["review"]),
        str(world.expanded(2)): os.path.relpath(world.expanded(2)),
        str(made["ledger"]): os.path.relpath(made["ledger"]),
    }
    assert record.main([relative.get(item, item) for item in argv]) == 0
    capsys.readouterr()
    relative_saved = (world.state_dir / f"lesson-2.review.{made['attempt_id']}.yaml").read_bytes()
    assert yaml.safe_load(relative_saved)["reviewer"]["prompt_sha256"] == made["sent"]
    [attempt] = world.db_rows("attempts")
    assert attempt["prompt_sha256"] == made["sent"]

    # the same return recorded with absolute paths is the same attested return (an idempotent replay)
    assert record.main(argv) == 0
    assert json.loads(capsys.readouterr().out)["replay"] is True
    assert (world.state_dir / f"lesson-2.review.{made['attempt_id']}.yaml").read_bytes() == relative_saved


@pytest.mark.parametrize("access", ["full", "isolated"])
@pytest.mark.parametrize(
    "agent,model,family,writer",
    [
        ("claude", "claude-opus-5-5", "anthropic", "gpt-6.1-sol"),
        ("codex", "gpt-6.1-sol", "openai", "claude-opus-5-5"),
        ("agy", "gemini-3.8-flash-high", "google", "gpt-6.1-sol"),
    ],
)
def test_bound_access_is_recorded_from_task_not_return(world, access, agent, model, family, writer):
    world.writer(2, writer)
    made = world.make_return(2, [finding("F-01", severity="MINOR")])
    world.task("review-access", agent, model, review_access=access, review_attempt=_bound(world, made))
    outcome = world.record(made, task_id="review-access")
    assert outcome.accepted, outcome.rejection_codes
    [row] = world.db_rows("attempts")
    assert (row["access"], row["reviewer_model"], row["reviewer_family"], row["harness"]) == (
        access,
        model,
        family,
        agent,
    )
    projection = yaml.safe_load(world.verdict_file(2).read_bytes())
    if access == "full":
        assert projection["access"] == "full" and projection["reviewer_model"] == model
    else:
        assert set(projection) == set(fixloop.PROJECTION_FIELDS)


@pytest.mark.parametrize("access", ["full", "isolated"])
@pytest.mark.parametrize("branch", ["evidence", "unsupported_by_source"])
def test_catalogue_receipt_requires_bound_full_access(world, access, branch):
    item = finding("F-01", severity="MINOR")
    made = world.make_return(2, [item])
    receipt = _record(
        made["ledger"],
        manifest=world.digest(2),
        result="No catalogue resources found.",
        attempt_id=made["attempt_id"],
        review_id=made["review_id"],
        tool="search_resources",
    )
    document = yaml.safe_load(made["review"].read_bytes())
    changed = document["findings"][0]
    changed["expected"] = "No catalogue"
    changed.pop("evidence")
    changed[branch] = (
        {"receipt": receipt} if branch == "evidence" else {"searches": [{"receipt": receipt, "outcome": "no_hits"}]}
    )
    made["review"].write_text(yaml.safe_dump(document))
    world.task(
        "catalogue-review", "claude", "claude-opus-5-5", review_access=access, review_attempt=_bound(world, made)
    )
    outcome = world.record(made, task_id="catalogue-review")
    assert outcome.accepted is (access == "full"), outcome.rejection_codes
    if access == "isolated":
        assert codes.EVIDENCE_RECEIPT_INVALID in outcome.rejection_codes


def test_full_return_must_equal_saved_terminal_result(world):
    made = world.make_return(2)
    world.task("review-bound", "claude", "claude-opus-5-5", review_access="full", review_attempt=_bound(world, made))
    world.capture_result(made, "review-bound")
    made["review"].write_bytes(made["review"].read_bytes() + b"# substituted return\n")
    with pytest.raises(record.RecordError, match=record.REVIEW_RETURN_TASK_MISMATCH):
        world.record(made, task_id="review-bound")
    assert world.db_rows("attempts") == []


def test_full_failure_preserves_access_and_counts_once(world):
    world.task(
        "review-timeout",
        "claude",
        "claude-opus-5-5",
        review_access="full",
        review_attempt={
            "review_id": "full-failure",
            "attempt_id": "timeout",
            "manifest_sha256": world.digest(2),
        },
    )
    kwargs = dict(
        manifest_path=world.manifest(2),
        task_id="review-timeout",
        repo_root=world.root,
        db_path=world.db,
        tasks_dir=world.tasks_dir,
        review_id="full-failure",
        attempt_id="timeout",
        failure="timeout",
    )
    assert record.record_return(None, **kwargs).verdict == "FAILED"
    assert record.record_return(None, **kwargs).replay
    assert world.db_rows("attempts")[0]["access"] == "full"
    assert world.db_rows("budgets")[0]["review_failures"] == 1


def test_full_access_cannot_be_asserted_by_an_unbound_task(world):
    made = world.make_return(2)
    world.task("unbound", "claude", "claude-opus-5-5", review_access="full")
    with pytest.raises(record.RecordError, match=record.REVIEW_RETURN_TASK_MISMATCH):
        world.record(made, task_id="unbound")
    assert world.db_rows("attempts") == []


def test_full_reviewer_identity_uses_resolved_model(world):
    made = world.make_return(2)
    task = {
        "agent": "claude",
        "model": "unresolved-alias",
        "review_access": "full",
        "review_attempt": _bound(world, made),
        "resolved_model_known": True,
        "resolved_model": "claude-opus-5-5",
    }
    identity = record.identity_from_record(task, "resolved")
    assert identity == {"model": "claude-opus-5-5", "family": "anthropic", "harness": "claude"}
    with pytest.raises(record.RecordError, match="review_access_invalid"):
        record.identity_from_record({**task, "model": "claude-opus-5-5", "review_access": "other"}, "invalid")
    with pytest.raises(record.RecordError, match="full_review_harness_unsupported"):
        record.identity_from_record({**task, "agent": "cursor", "resolved_model": "claude-opus-5-5"}, "unsupported")
