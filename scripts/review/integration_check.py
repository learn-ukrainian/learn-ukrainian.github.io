"""R2b integration check (#8430, "R2b integration check" of the R2b header): the review tooling, end to end.

Driver-run after R2b-A (records, fix loop, second seat), R2b-B (prompts) and R2b-C (settle) are on ``main``;
not the implementers' tests. It builds a module the way the engine does (the three-lesson fixture module of
``tests/build/test_fresh_e3b2.py`` with the plan-review world of ``tests/helpers/plan_review_world.py`` laid
over it: one plan, three built lessons, real manifests, real closure) in a directory of its own, never in the
repository's content trees, and drives the product paths through their own command-line entry points
(``record``, ``fixloop``, ``settle``, ``plan-promote``, ``plan-review-status``, the prompt renderer and checker).

``run-crafted``   cases (iii) layers, (v) second seat, (vi) staleness, (vii) budgets and signal, (viii) module
                  verdict, with crafted returns that pass the real validator (built from the fixture's own spans
                  and receipts of a fixture ledger; nothing of the validator is faked). Case (iii) reads the spans of
                  a lesson the engine itself assembled (``runner.run_lesson``: page, expanded document, provenance).
``prepare-real``  renders and checks the prompts of cases (i) plan review, (ii) lesson 2 review and (iv) the settle
                  item, and writes one dispatch card each. It dispatches nothing: the driver does.
``finish-real``   real-seat cases (i), (ii) and (iv) are unavailable after delegate retirement. V2 dispatch
                  does not bind the review flags and receipts that finish-real settle validation requires.
                  ``make_card`` supports only cursor, codex, claude and agy through their configured default
                  models; other agents raise ValueError. Prepared cards cannot complete these real-seat cases.

This proves the tooling, not reviewer quality (admitting a reviewer is the seeded-defect measurement, R3).
Stand-ins, named: ``planned_state`` (the engine lesson's assembly run) and ``pack-verify --strict`` (plan review)
are replaced at their one seam, as the repository's own tests do, because the real ones need the sources database.
The lesson manifests record the real planned state of the plan world, the state recording recomputes.
"""

from __future__ import annotations

import argparse
import contextlib
import copy
import hashlib
import io
import json
import shlex
import shutil
import sqlite3
import sys
import traceback
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pytest
import yaml
from jsonschema import Draft202012Validator

if __package__ in (None, ""):  # run as a file: put the repository root on sys.path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from lu_machinery.common.jsonl import jsonl_lines as split_jsonl_lines
from lu_machinery.common.repo_root import main_checkout_root, project_interpreter, resolve_repo_root
from lu_machinery.common.task_store_paths import tasks_dir
from lu_machinery.lib.readonly_sqlite import open_readonly
from lu_machinery.review import findings_db, second_seat

from scripts.batch.batch_gemini_config import GEMINI_REVIEW_MODEL
from scripts.build.fresh import assemble, plan_manifest, runner
from scripts.build.fresh import manifest as fresh_manifest
from scripts.build.fresh.cli import main as fresh_cli
from scripts.curriculum.evidence import lock
from scripts.curriculum.evidence.sources import Sources
from scripts.curriculum.learner_state.inventory_gate import GateReport
from scripts.curriculum.learner_state.planned import planned_state
from scripts.curriculum.resolver import receipts
from scripts.curriculum.resolver.inputs import Allowlist
from scripts.curriculum.validate.validate import main as validate_main
from scripts.review import fixloop, record, settle
from scripts.review.prompts import check as prompt_check
from scripts.review.prompts import render as prompt_render
from scripts.review.receipts.ledger import LedgerError, records
from tests.build.plan_review_records import record_plan_review
from tests.build.test_fresh_assemble import (
    make_text_record,
    seed_publication_registry,
    validate_fixture_draft,
    validate_fixture_pack,
    validate_fixture_plan,
)
from tests.build.test_fresh_plan_review import fake_verify
from tests.build.test_fresh_runner import _fixture as engine_fixture
from tests.build.test_fresh_runner import _FixtureSources
from tests.curriculum import test_plan_validate as plan_fixture
from tests.curriculum.resolver.evidence_helpers import receipt_source_paths
from tests.helpers import plan_review_world
from tests.review.test_r1_schema_ledger import _dump
from tests.review.test_record import LEVEL, PROSE, SLUG, World, finding, unsupported

REPO_ROOT = Path(__file__).resolve().parents[2]
PRIMARY = resolve_repo_root(Path(__file__), 2)  # batch_state lives here, never in a worktree copy
# The dispatcher entry comes from this code's own primary, never the configured target (#12681).
DISPATCH_ENTRY = main_checkout_root(Path(__file__).resolve().parents[2]) / "scripts" / "dispatch.py"
# where a receipt-recording seat writes its ledger: prepare_review_attempt anchors it to the primary checkout
PYTHON = project_interpreter()
STATE_NAME = "integration-state.json"
BUDGET_TERMINAL = "budget_terminal"  # the named refusal of a review past a terminal budget (#8774), pinned by name

# The units of the generic fixture lesson (lessons 1 and 3 always; lesson 2 unless the engine assembles it).
UNITS: list[dict[str, Any]] = [
    {"tab": "urok", "activity": None, "item": None, "block": 0, "role": "narration", "text": PROSE},
]
SECOND_SEAT_MODEL = ("agy", GEMINI_REVIEW_MODEL)  # the third family: the writer is openai, the first seat anthropic


# --- running the product entry points -------------------------------------------------------------


@dataclass
class Run:
    code: int
    out: str
    err: str

    def json(self) -> dict[str, Any]:
        """The object the entry point printed: all of stdout (``record`` indents), else its last line."""
        text = self.out.strip()
        try:
            return json.loads(text) if text else {}
        except ValueError:
            return json.loads(split_jsonl_lines(text)[-1])


def bind_world_state(mp: pytest.MonkeyPatch, root: Path) -> None:
    """Make a fixture world its own durable state root.

    lu-machinery keeps review findings, receipts and task records under the durable state root and
    ignores a caller's repository root there (``findings_db.batch_root``), so each world binds its own.
    """
    # The caller's task store (LU_TASKS_DIR) is kept: the cards record against it.
    mp.setenv("LU_STATE_ROOT", str(root))
    mp.setenv("LEARN_UKRAINIAN_BATCH_STATE_DIR", str(Path(root) / "batch_state"))


def run_main(main: Callable[[list[str] | None], int], argv: list[str]) -> Run:
    """Call an entry point's ``main`` in process and keep what it printed and the exit code it returned."""
    out, err = io.StringIO(), io.StringIO()
    code = 0
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = int(main(argv) or 0)
        except SystemExit as stop:
            code = int(stop.code) if isinstance(stop.code, int) else 1
    return Run(code, out.getvalue(), err.getvalue())


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


# --- a lesson the engine assembled ----------------------------------------------------------------


@dataclass
class EngineLesson:
    """The files ``runner.run_lesson`` wrote for one lesson: its page, expanded document and provenance."""

    n: int
    page: Path
    expanded: Path
    provenance: Path

    def spans(self) -> list[dict[str, Any]]:
        return yaml.safe_load(self.provenance.read_bytes())["spans"]


def engine_lesson(scratch: Path, n: int) -> EngineLesson:
    """Build one lesson through the engine's own assembly (draft -> checks 1-9 -> page, expanded, provenance).

    The lesson carries one span of every kind the fix loop tells apart: a pack quote, a word-store entry (Slovnyk),
    the incorrect side of an error record, a writer-typed distractor that is not the key, and writer prose. Its
    Ukrainian text is the runner fixture's own (the one lemma and its plural form, taken from the word store), so
    no word is invented here. The sources database and the stress oracle are the runner tests' stand-ins.
    """
    draft, plan, pack, words = engine_fixture()
    word = words["words"][0]["lemma"]
    plural, wrong = word[:-1] + "\u0430", word[:-1] + "\u0435"
    form = {
        **words["words"][0]["forms"][0],
        "form": plural,
        "stressed": plural + "\u0301",
        "tags": "noun:inanim:n:v_rod",
    }
    words["words"][0]["forms"].append(form)
    lesson = plan["lessons"][0]
    lesson["inventory"]["vocabulary"]["core"][0]["forms"].append(form["tags"])
    pack["module"] = f"{LEVEL}/{SLUG}"
    pack["texts"] = [make_text_record(1, f"{word} {plural}")]
    pack["errors"] = [
        {
            "id": "E-001",
            "source": {"table": "ua_gec_errors", "id": 1},
            "incorrect": wrong,
            "correct": word,
            "error_type": "form",
            "pattern": "fixture",
        }
    ]
    lesson["n"] = n
    plan["module"] = plan["slug"] = SLUG
    step = lesson["steps"][0]
    step["evidence"], step["practice"] = ["W-1", "T-1"], ["a1", "a2"]
    lesson["activities"] = [
        {"id": "a1", "type": "error-correction", "placement": "inline", "focus": "Correct", "error_refs": ["E-001"]},
        {"id": "a2", "type": "quiz", "placement": "inline", "focus": "Quiz"},
    ]
    draft["lesson"] = {"module": f"{LEVEL}/{SLUG}", "n": n}
    draft["steps"][0]["blocks"].extend(
        [{"kind": "quote", "ref": "T-1"}, {"kind": "activity", "ref": "a1"}, {"kind": "activity", "ref": "a2"}]
    )
    draft["activities"] = [
        {
            "id": "a1",
            "instruction": "Correct the error",
            "items": [
                {"sentence": wrong, "error": wrong, "correction": word, "explanation": "Correct", "error_ref": "E-001"}
            ],
        },
        {
            "id": "a2",
            "instruction": "Quiz instruction",
            "items": [
                {
                    "question": word,
                    "options": [word, plural],
                    "correct": 0,
                    "explanation": "Explanation",
                    "kind": "form",
                    "tests_feature": "Case",
                    "requires": {"Case": "Nom", "Number": "Sing"},
                    "option_records": ["W-1", "W-1"],
                    "option_why": ["This is nominative singular.", "This is genitive singular."],
                }
            ],
        },
    ]
    validate_fixture_pack(pack)
    validate_fixture_plan(plan)
    validate_fixture_draft(draft)
    seed_publication_registry(scratch)  # publication reads the build root's registry (#13494 item e)
    state = scratch / "state"
    state.mkdir(parents=True)
    (state / f"lesson-{n}.writer.yaml").write_text("model: gpt-6.2-sol\n", encoding="utf-8")
    (state / f"lesson-{n}.draft.yaml").write_bytes(lock.yaml_bytes(draft))

    def answer(batch: dict[str, Any], seat: str) -> dict[str, Any]:  # the question seat: the first candidate of each
        return {"answers": [{"id": q["id"], "record": q["candidates"][0]["record"]} for q in batch["questions"]]}

    sources_db, vesum_db = receipt_source_paths(state)
    with Sources(sources_db=sources_db, vesum_db=vesum_db) as evidence_sources, pytest.MonkeyPatch.context() as mp:
        # Keep the runner seams, but resolve receipt citations against real fixture rows.
        mp.setattr(
            assemble,
            "planned_state",
            lambda *a, **kw: type("State", (), {"cumulative_core_count": 10, "waiver": None})(),
        )
        mp.setattr(assemble.lesson_lock, "check_lesson_lock", lambda *a, **kw: (True, ""))
        mp.setattr(
            assemble.lesson_lock,
            "compute_lesson_lock",
            lambda *a, **kw: {"lessons": [{"n": n, "entry_sha256": "0" * 64}]},
        )
        mp.setattr(assemble, "compute_lesson_immersion_band", lambda **kw: type("Band", (), {"band_key": LEVEL})())
        mp.setattr(runner, "write_manifest", lambda *a, **kw: ({"recap": False}, "a" * 64))

        def run_once(candidate_draft: dict[str, Any]) -> dict[str, Any]:
            return runner.run_lesson(
                LEVEL,
                SLUG,
                n,
                draft=candidate_draft,
                plan=plan,
                pack=pack,
                words=words,
                state_dir=state,
                repo_root=scratch,
                plans_dir=scratch,
                evidence_dir=scratch,
                question_seat="agy:fixture",
                question_dispatch=answer,
                sources=_FixtureSources(evidence_sources=evidence_sources),
                allowlist=Allowlist.from_records(words["words"], gloss_ids=frozenset(), words_lock="f" * 64),
                site_dir=scratch / "site",
                inventory_gate=lambda *a, **kw: GateReport(LEVEL, SLUG, n, ()),
                observed_writer=lambda *a, **kw: None,
                render_check=lambda *a, **kw: assemble.CheckResult(
                    check=11, passed=True, artifacts={"verify_shippable": {"shippable": True}}
                ),
            )

        first = run_once(copy.deepcopy(draft))
        if not any(row.get("code") == "requires_receipt_missing" for row in first["checks"]):
            raise RuntimeError(f"fixture did not reach requirement confirmation: {first}")
        resolution = receipts.check_receipts(state / f"lesson-{n}.resolutions.yaml")
        item = draft["activities"][1]["items"][0]
        option_texts = item["options"]
        demand = item["requires"]
        receipt_doc = {
            "requirements_schema": 2,
            "lesson": resolution["lesson"],
            "inputs": receipts.requirement_inputs(resolution["inputs"], draft),
            "items": [
                {
                    "activity": "a2",
                    "item": 0,
                    "requires": demand,
                    "payload_sha256": receipts.requirement_payload_sha256(item["question"], option_texts, 0, demand),
                    "decision": "confirm",
                    "reason": "fixture checks layer attribution after confirmation",
                    "requires_forced": True,
                    "options": [
                        {
                            "text": text,
                            "judgement": "valid" if i == 0 else "invalid",
                            "evidence": ["vesum:5682038-5682052"],
                        }
                        for i, text in enumerate(option_texts)
                    ],
                    "writer": {"seat": "codex@gpt-6.2-sol", "family": "openai"},
                    "reviewer": {"seat": "claude@opus-5-5", "family": "anthropic", "lane": "language"},
                }
            ],
        }
        receipts.write_requirement_receipts(
            receipts.requirement_receipt_path(state, n), receipt_doc, sources=evidence_sources
        )
        report = run_once(draft)
    failed = [row for row in report["checks"] if row["status"] == "failed"]
    if failed:
        raise RuntimeError(f"the engine did not assemble lesson {n}: {failed[0]}")
    built = EngineLesson(
        n, scratch / "site" / f"{n}.mdx", state / f"lesson-{n}.expanded.yaml", state / f"lesson-{n}.provenance.yaml"
    )
    if not lock.check(built.provenance):
        raise RuntimeError("the engine's provenance file does not match its lock sidecar")
    return built


# --- the module world -----------------------------------------------------------------------------


class ModuleWorld(World):
    """The three-lesson fixture module built by the engine helpers, with a promotable plan.

    ``promote=True`` runs the plan through a crafted review and ``plan-promote`` before the lesson manifests are
    written (a lesson manifest pins the plan, so the engine builds lessons after the plan is promoted);
    ``promote=False`` leaves the plan review manifest ready and the plan unreviewed (cases (i) and (iii) of the
    real seats start there).
    """

    def __init__(self, root: Path, mp: pytest.MonkeyPatch, *, promote: bool, engine: int | None = None) -> None:
        bind_world_state(mp, root)
        self._deferred = True  # World.__init__ writes manifests; here they wait for the plan
        super().__init__(root, mp)
        self._deferred = False
        self.mp = mp
        self.expanded_dir = root / "out" / "expanded"
        self.plan_review_digest = ""
        self.engine: EngineLesson | None = None
        self._write_pages()
        if engine is not None:
            self._install_engine_lesson(engine)
        self._overlay_plan_world()
        # The plan world is real, so the lesson manifests record the real planned state: recording a return
        # (a later process, no stand-in) recomputes that state to judge the manifest fresh.
        mp.setattr(fresh_manifest, "planned_state", planned_state)
        mp.setattr(plan_manifest, "verify_pack_strict", fake_verify())
        self.plan_review_digest = self._plan_manifest()
        if promote:
            self.promote_crafted()
        self.write_manifests()
        self.closure()

    @classmethod
    def attach(cls, root: Path, mp: pytest.MonkeyPatch) -> ModuleWorld:
        """A prepared world opened again (no build): what a later process needs to record or read against it."""
        self = cls.__new__(cls)
        self.root, self.mp, self._deferred = Path(root), mp, False
        bind_world_state(mp, self.root)
        self.plan_dir = self.root / "curriculum/l2-uk-en/lesson-plans" / LEVEL
        self.evidence_dir = self.root / "curriculum/l2-uk-en/evidence" / LEVEL
        self.state_dir = self.evidence_dir / "_state" / SLUG
        self.page_dir = self.root / "site/src/content/docs" / LEVEL / SLUG
        self.tasks_dir = self.root / "batch_state" / "tasks"
        self.db = self.root / "batch_state" / "review-findings" / f"{LEVEL}.sqlite"
        self.ledgers = self.root / "batch_state" / "review-receipts"
        self.out = self.root / "out"
        self.expanded_dir = self.out / "expanded"
        self.counter = 100  # crafted ids of a later process never collide with the ones already recorded
        return self

    # the engine's files -------------------------------------------------------------------------
    def write_manifests(self, ns: tuple[int, ...] = (1, 2, 3)) -> None:
        """The engine's manifest writes, at the plan's arc position as the runner passes it."""
        if self._deferred:
            return
        plan = yaml.safe_load((self.plan_dir / f"{SLUG}.yaml").read_bytes())
        for n in ns:
            fresh_manifest.write_manifest(
                LEVEL,
                SLUG,
                n,
                lesson_kind="recap" if n == 3 else "lesson",
                state_dir=self.state_dir,
                repo_root=self.root,
                plans_dir=self.plan_dir,
                evidence_dir=self.evidence_dir,
                position=plan.get("arc_ref", {}).get("position", 1),
                site_dir=self.page_dir,
            )

    def _write_pages(self, suffix: str = "") -> None:
        body = "\n\n".join(unit["text"] for unit in UNITS)
        for n in (1, 2, 3):
            (self.page_dir / f"{n}.mdx").write_text(f"# Lesson {n}\n\n{body}\n{suffix}", encoding="utf-8")

    def _install_engine_lesson(self, n: int) -> None:
        """Lesson ``n`` is the engine's own: its page, its expanded document, its provenance file (and lock)."""
        self.engine = built = engine_lesson(self.root.parent / f"{self.root.name}.engine", n)
        shutil.copyfile(built.page, self.page_dir / f"{n}.mdx")
        for suffix in ("", ".lock"):
            shutil.copyfile(f"{built.provenance}{suffix}", self.state_dir / f"lesson-{n}.provenance.yaml{suffix}")

    def expanded(self, n: int) -> Path:
        if self.engine is not None and self.engine.n == n:
            return self.engine.expanded
        path = self.out / f"lesson-{n}.expanded.yaml"
        _dump(path, {"lesson": {"level": LEVEL, "slug": SLUG, "n": n}, "units": copy.deepcopy(UNITS)})
        return path

    def regenerate_page(self, n: int, *, manifest: bool = True) -> None:
        """What the engine does when it rebuilds a lesson: a new page, a new manifest, the closure recomputed."""
        (self.page_dir / f"{n}.mdx").write_text(
            (self.page_dir / f"{n}.mdx").read_text(encoding="utf-8") + f"\nregenerated {n}\n", encoding="utf-8"
        )
        if manifest:
            self.write_manifests((n,))
        self.closure()

    def _overlay_plan_world(self) -> None:
        """Lay the plan-review world (a valid plan, provisional pack, word store, arc, registry) over the module."""
        plan, pack, words = plan_fixture.build_base()
        words["words"][7]["pos"] = "noun"  # W-008 is the base layer of the planned learner state
        recap = copy.deepcopy(plan["lessons"][1])
        recap["n"] = 3
        plan["lessons"] = [plan["lessons"][0], plan_fixture._plain_teach_lesson(2, "lesson-two"), recap]
        plan["module"] = plan["slug"] = SLUG
        plan["evidence_ref"]["path"] = f"curriculum/l2-uk-en/evidence/{LEVEL}/{SLUG}.yaml"
        scratch = self.root.parent / f"{self.root.name}.scratch"
        world = plan_fixture.write_world(scratch, plan, pack, words, slug=SLUG)
        promoted = yaml.safe_load(world.plan_path.read_bytes())
        promoted["evidence_ref"]["sha256"] = plan_review_world.STALE_SHA  # the provisional pack is not promoted yet
        world.plan_path.write_bytes(yaml.safe_dump(promoted, allow_unicode=True, sort_keys=False).encode("utf-8"))
        plan_review_world.write_fixture_decisions(world.plan_path.parent)
        (scratch / "docs/epics").mkdir(parents=True, exist_ok=True)
        (scratch / "docs/epics/fresh-build-requirements.md").write_text("# fixture requirements\n", encoding="utf-8")
        (world.pack_path.parent / "_base.request.yaml").write_text(
            yaml.safe_dump({"words": [{"lemma": "lemma-eight", "pos": "noun"}]}), encoding="utf-8"
        )
        (scratch / "curriculum/l2-uk-en/curriculum.yaml").write_text(  # the module manifest the prompt checker reads
            yaml.safe_dump({"levels": {LEVEL: {"type": "core", "modules": [SLUG, "neighbour-unit"]}}}), encoding="utf-8"
        )
        for tree in ("curriculum", "docs"):
            shutil.copytree(scratch / tree, self.root / tree, dirs_exist_ok=True)
        shutil.rmtree(scratch)
        plan_review_world.git(self.root, "init", "-q", "-b", "main")
        plan_review_world.git(self.root, "add", "-A")
        plan_review_world.git(self.root, "commit", "-q", "-m", "baseline")
        plan_review_world.git(self.root, "update-ref", "refs/remotes/origin/main", "HEAD")

    def _plan_manifest(self) -> str:
        plan_path = self.plan_dir / f"{SLUG}.yaml"
        done = run_main(validate_main, [LEVEL, SLUG, "--plan", str(plan_path), "--provisional-pack", "--write-report"])
        if done.code != 0:
            raise RuntimeError(f"plan-validate --provisional-pack failed: {done.out.strip()[-400:]}")
        made = run_main(fresh_cli, ["plan-manifest", LEVEL, SLUG, "--repo-root", str(self.root)])
        if made.code != 0:
            raise RuntimeError(f"plan-manifest failed: {made.err.strip()[-400:]}")
        return made.json()["manifest_sha256"]

    # the plan review -----------------------------------------------------------------------------
    @property
    def plan_manifest_path(self) -> Path:
        return self.state_dir / "plan-review.manifest.yaml"

    def promote_crafted(self) -> dict[str, Any]:
        """A crafted plan review recorded through ``record`` and accepted by ``plan-promote``.

        The crafted attempt is bound like a real one (#12114): a done full-access dispatch record, its saved
        result and an ok Sources receipt, which ``plan-promote`` verifies before promoting.
        """
        from lu_machinery.review.model_catalog import substitution_default_model

        # The release's configured Claude review model, whichever it names (#14203).
        claude_model = substitution_default_model("claude")
        if not claude_model:
            raise RuntimeError("no configured Claude review model for the crafted plan review")
        try:
            record_plan_review(
                self.root,
                LEVEL,
                SLUG,
                self.plan_review_digest,
                review_id="review-plan",
                attempt_id="attempt-plan",
                seat=("claude", claude_model),
                tasks=self.tasks_dir,
            )
        except AssertionError as error:
            raise RuntimeError(f"the crafted plan review was not recorded: {error}") from error
        return self.promote()

    def promote(self) -> dict[str, Any]:
        with pytest.MonkeyPatch.context() as mp:
            mp.setenv("LU_TASKS_DIR", str(self.tasks_dir))  # the world's own dispatch records
            promoted = run_main(fresh_cli, ["plan-promote", LEVEL, SLUG, "--repo-root", str(self.root)])
        if promoted.code != 0:
            raise RuntimeError(f"plan-promote refused: {promoted.err.strip()[-500:]}")
        return promoted.json()

    def plan_status(self) -> dict[str, Any]:
        return run_main(fresh_cli, ["plan-review-status", LEVEL, SLUG, "--repo-root", str(self.root)]).json()

    # entry points --------------------------------------------------------------------------------
    def location_args(self) -> list[str]:
        return ["--repo-root", str(self.root), "--db", str(self.db), "--tasks-dir", str(self.tasks_dir)]

    def record_cli(self, made: dict[str, Any], *, task_id: str = "review-claude", second: bool = False) -> Run:
        argv = [
            str(made["review"]),
            "--manifest",
            str(self.manifest(made["n"])),
            "--lesson",
            str(self.expanded(made["n"])),
            "--ledger",
            str(made["ledger"]),
            "--task-id",
            task_id,
            *self.location_args(),
        ]
        return run_main(record.main, [*argv, "--second-seat"] if second else argv)

    def fixloop_cli(self, *argv: str) -> Run:
        return run_main(fixloop.main, ["--repo-root", str(self.root), "--db", str(self.db), *argv])

    def verdict(self) -> dict[str, Any]:
        """``fixloop verdict``: computes and writes ``module-verdict.yaml``; returns the document read back."""
        done = self.fixloop_cli("verdict", LEVEL, SLUG)
        if done.code != 0:
            raise RuntimeError(f"fixloop verdict failed: {done.err.strip()}")
        return yaml.safe_load((self.state_dir / fixloop.MODULE_VERDICT_NAME).read_bytes())

    def dump_db(self) -> dict[str, list]:
        conn = open_readonly(self.db)
        try:
            return {
                table: [tuple(row) for row in conn.execute(f"SELECT * FROM {table}")]
                for table in ("attempts", "findings", "budgets", "settle_items", "agreement")
            }
        finally:
            conn.close()

    def second_seat_task(self) -> str:
        return self.task("review-google", *SECOND_SEAT_MODEL)

    def approve_all(self) -> None:
        for n in (1, 2, 3):
            done = self.record_cli(self.make_return(n))
            if done.code != 0 or done.json().get("verdict") != "APPROVE":
                raise RuntimeError(f"lesson {n} was not approved: {done.out[-300:]} {done.err.strip()}")


@contextlib.contextmanager
def module_world(root: Path, *, promote: bool, engine: int | None = None) -> Iterator[ModuleWorld]:
    mp = pytest.MonkeyPatch()
    try:
        yield ModuleWorld(root, mp, promote=promote, engine=engine)
    finally:
        mp.undo()


def hold_codes(document: dict[str, Any]) -> list[str]:
    return [hold["code"] for hold in document["holds"]]


# --- cases ----------------------------------------------------------------------------------------


@dataclass
class Case:
    key: str
    title: str
    base: Path
    evidence: list[str] = field(default_factory=list)
    failures: list[str] = field(default_factory=list)

    def expect(self, ok: bool, message: str) -> bool:
        if not ok:
            self.failures.append(message)
        return ok

    def note(self, text: str) -> None:
        self.evidence.append(text)

    def rel(self, path: Path) -> str:
        path = Path(path)
        return path.relative_to(self.base).as_posix() if path.is_relative_to(self.base) else path.as_posix()

    @property
    def passed(self) -> bool:
        return not self.failures

    def line(self) -> str:
        text = f"{'PASS' if self.passed else 'FAIL'} ({self.key}) {self.title}: " + "; ".join(self.evidence)
        return text + ("" if self.passed else " || FAILED: " + " | ".join(self.failures))


def db_rows(world: ModuleWorld, table: str, where: str = "1=1") -> list[sqlite3.Row]:
    return world.db_rows(table, where)


def case_layers(c: Case) -> None:
    """(iii) a finding on a span the engine printed gets that span's layer; never-blamed spans and prose do not."""
    with module_world(c.base / "iii-layers", promote=True, engine=2) as w:
        assert w.engine is not None
        spans = w.engine.spans()

        def printed(what: str, **want: Any) -> dict[str, Any]:
            """The one span of the engine's provenance file that has these fields; the finding targets its text."""
            found = [item for item in spans if all(item.get(key) == value for key, value in want.items())]
            if not c.expect(len(found) == 1, f"the engine's provenance has {len(found)} spans for {what}: {want}"):
                raise RuntimeError(f"cannot target {what}")
            return found[0]

        def at(item: dict[str, Any]) -> list[dict[str, Any]]:
            """The location of a span, read from the provenance file: its tab, activity, item and its own text."""
            place = {"tab": item["tab"], "activity": item["activity"], "item": item["item"]}
            return [{**{key: value for key, value in place.items() if value is not None}, "quote": item["text"]}]

        quote = printed("a pack quote", source="record", record_kind="quote", tab="urok")
        word = printed("a word-store entry", source="record", record_kind="word", tab="slovnyk")
        incorrect = printed("the incorrect side", record_kind="error", record_side="incorrect", block="prompt")
        typed = printed("a writer-typed distractor", option_origin="writer_typed", is_key=False)
        prose = printed("writer prose", source="writer_prose", tab="urok", block=0)
        c.expect(
            lock.check(w.state_dir / "lesson-2.provenance.yaml"),
            "the provenance file the check reads is not the engine's (lock sidecar)",
        )
        findings = [
            finding("F-01", locations=at(quote)),
            finding("F-02", locations=at(word)),
            finding("F-03", dimension="activity", locations=at(incorrect)),
            finding("F-04", dimension="activity", locations=at(typed)),
            finding("F-05", locations=at(prose)),
        ]
        made = w.make_return(2, findings)
        done = w.record_cli(made)
        c.expect(done.code == 0 and done.json().get("accepted") is True, f"record refused: {done.out[-300:]}{done.err}")
        layers = {row["finding_id"]: row["layer"] for row in db_rows(w, "findings")}
        expected = {
            "F-01": "pack",
            "F-02": "word_store",
            "F-03": "not_blamed",
            "F-04": "not_blamed",
            "F-05": "regenerate_lesson",
        }
        c.expect(layers == expected, f"layers {layers} != {expected}")
        report = w.fixloop_cli("report", LEVEL, SLUG, "--json")
        report_layers = {
            layer: sorted(item["finding_ref"].split("/")[-1] for item in items)
            for layer, items in json.loads(report.out)["layers"].items()
        }
        c.expect(
            report_layers
            == {
                "pack": ["F-01"],
                "word_store": ["F-02"],
                "not_blamed": ["F-03", "F-04"],
                "regenerate_lesson": ["F-05"],
            },
            f"the fix-loop report groups the layers as {report_layers}",
        )
        c.expect(
            len(db_rows(w, "findings")) == len(findings), "a finding was dropped between the validator and the database"
        )
        saved = w.state_dir / f"lesson-2.review.{made['attempt_id']}.yaml"
        c.note(f"return {c.rel(saved)} sha256={sha256(saved)[:12]}")
        c.note(
            f"engine provenance {c.rel(w.engine.provenance)} sha256={sha256(w.engine.provenance)[:12]} spans "
            f"(kind, side, origin, key): quote={(quote['record_kind'], quote['record_side'], quote['option_origin'], quote['is_key'])} "
            f"word={word['record_kind']} incorrect={incorrect['record_side']} typed={(typed['option_origin'], typed['is_key'])} prose={prose['source']}"
        )
        c.note(f"db {c.rel(w.db)} findings={len(db_rows(w, 'findings'))} layers={layers}")


def case_second_seat(c: Case) -> None:
    """(v) the sampled lesson is reviewed again on the same manifest by a third family; agreement, disagreement."""
    params = findings_db.load_parameters()
    sampled = [n for n in (1, 2, 3) if second_seat.selected(LEVEL, SLUG, n, params["second_seat_divisor"])]
    c.expect(sampled == [3], f"the sampling rule selects lessons {sampled}, expected [3] of the fixture")
    with module_world(c.base / "v-second-seat-agree", promote=True) as w:
        w.approve_all()
        held = w.verdict()
        c.expect(
            hold_codes(held) == [fixloop.HOLD_SECOND_SEAT_PENDING],
            f"a sampled lesson without a second review: holds {hold_codes(held)}",
        )
        seat = w.second_seat_task()
        refused = w.record_cli(w.make_return(1), task_id=seat, second=True)
        c.expect(
            refused.code == 2 and "not in the second-seat sample" in refused.err,
            f"a second seat on an unsampled lesson: exit {refused.code} {refused.err.strip()}",
        )
        same_family = w.record_cli(w.make_return(3), task_id="review-claude", second=True)
        c.expect(same_family.code == 2, f"a second seat of the first seat's family: exit {same_family.code}")
        made = w.make_return(3)
        done = w.record_cli(made, task_id=seat, second=True)
        c.expect(
            done.code == 0 and done.json().get("accepted") is True, f"second seat refused: {done.out[-300:]}{done.err}"
        )
        first = db_rows(w, "attempts", "role = 'first' AND lesson_n = 3")[-1]
        [second] = db_rows(w, "attempts", "role = 'second'")
        c.expect(
            first["manifest_sha256"] == second["manifest_sha256"] == w.digest(3),
            "the two seats did not review one manifest",
        )
        families = {first["writer_family"], first["reviewer_family"], second["reviewer_family"]}
        c.expect(len(families) == 3, f"families writer/first/second are not three: {families}")
        [agreement] = db_rows(w, "agreement")
        c.expect(agreement["agreed"] == 1 and agreement["lesson_n"] == 3, "no agreement row for the clean pair")
        approved = w.verdict()
        c.expect(
            approved["verdict"] == "APPROVE", f"agreement should let the module be approved: {hold_codes(approved)}"
        )
        c.note(
            f"agree: writer={first['writer_family']} first={first['reviewer_family']} second={second['reviewer_family']} "
            f"manifest={w.digest(3)[:12]} agreement rows={len(db_rows(w, 'agreement'))} verdict={approved['verdict']}"
        )
    with module_world(c.base / "v-second-seat-disagree", promote=True) as w:
        w.approve_all()
        seat = w.second_seat_task()
        made = w.make_return(3, [finding("F-01", severity="MAJOR")])
        done = w.record_cli(made, task_id=seat, second=True)
        payload = done.json()
        c.expect(
            done.code == 0 and payload.get("accepted") is True,
            f"disagreeing second seat refused: {done.out[-300:]}{done.err}",
        )
        [agreement] = db_rows(w, "agreement")
        c.expect(agreement["agreed"] == 0, "a MAJOR the first seat lacks was recorded as agreement")
        items = db_rows(w, "settle_items")
        c.expect(
            [(row["kind"], row["outcome"], row["lesson_n"]) for row in items]
            == [("second_seat_disagreement", None, 3)],
            f"settle items {[tuple(row) for row in items]}",
        )
        held = w.verdict()
        c.expect(
            held["verdict"] != "APPROVE" and "settle_open" in hold_codes(held),
            f"the open disagreement did not hold the module: {held['verdict']} {hold_codes(held)}",
        )
        c.note(
            f"disagree: agreement agreed=0, settle item {items[0]['item_id']} open, module-verdict "
            f"{held['verdict']} holds={hold_codes(held)} ({c.rel(w.state_dir / fixloop.MODULE_VERDICT_NAME)})"
        )


def case_staleness(c: Case) -> None:
    """(vi) regenerating lesson 1 makes the reviews of lessons 2-3 stale through the closure."""
    with module_world(c.base / "vi-staleness", promote=True) as w:
        w.approve_all()
        seat = w.second_seat_task()
        c.expect(
            w.record_cli(w.make_return(3), task_id=seat, second=True).code == 0, "second seat of lesson 3 not recorded"
        )
        before = w.verdict()
        c.expect(before["verdict"] == "APPROVE", f"the baseline is not APPROVE: {hold_codes(before)}")
        old = {n: w.digest(n) for n in (1, 2, 3)}
        spent = w.fixloop_cli("regenerate", LEVEL, SLUG, "1")
        c.expect(
            spent.code == 0 and spent.json().get("stale_until_re_reviewed") == [2, 3],
            f"regenerate names the stale lessons {spent.json().get('stale_until_re_reviewed')}",
        )
        w.regenerate_page(1, manifest=False)  # the page is rebuilt; its manifest is not yet
        rebuilt = w.verdict()
        c.expect(rebuilt["verdict"] != "APPROVE", "the module stayed APPROVE after lesson 1 was regenerated")
        states = {row["n"]: row["state"] for row in rebuilt["lessons"]}
        c.expect(states == {1: "stale", 2: "stale", 3: "stale"}, f"states after the regeneration: {states}")
        upstream = " ".join(rebuilt["lessons"][1]["stale"])
        c.expect("upstream_lessons" in upstream, f"lesson 2 does not name the lesson it read: {upstream}")
        closure = fixloop.read_closure(w.state_dir)
        c.expect(
            {row["n"] for row in closure["stale"] if row.get("upstream") == 1} == {2, 3},
            "module.closure.yaml does not list lessons 2 and 3 as stale on lesson 1",
        )
        w.write_manifests((1,))
        w.closure()
        w.write_manifests((2, 3))  # the engine then rebuilds the lessons after lesson 1 on their new inputs
        w.closure()
        steps = []
        for n in (1, 2, 3):
            steps.append(w.verdict()["verdict"])
            done = w.record_cli(w.make_return(n))
            c.expect(
                done.code == 0 and done.json().get("verdict") == "APPROVE",
                f"re-review of lesson {n}: {done.out[-200:]}",
            )
        pending = w.verdict()
        c.expect(steps == ["HOLD", "HOLD", "HOLD"], f"verdicts before each re-review: {steps}")
        c.expect(
            pending["verdict"] == "HOLD" and hold_codes(pending) == [fixloop.HOLD_SECOND_SEAT_PENDING],
            f"after the three re-reviews only the second seat of lesson 3 was left: {hold_codes(pending)}",
        )
        c.expect(
            w.record_cli(w.make_return(3), task_id=seat, second=True).code == 0,
            "second seat on the new manifest not recorded",
        )
        final = w.verdict()
        c.expect(final["verdict"] == "APPROVE", f"not APPROVE after everything was re-reviewed: {hold_codes(final)}")
        new = {n: w.digest(n) for n in (1, 2, 3)}
        c.expect(all(new[n] != old[n] for n in (1, 2, 3)), "a manifest did not change with the regeneration")
        c.note(
            "regenerate 1 -> stale [2, 3]; states "
            f"{states}; HOLD until re-reviewed on manifests { {n: new[n][:8] for n in new} } (were { {n: old[n][:8] for n in old} }); "
            f"closure {c.rel(w.state_dir / 'module.closure.yaml')}; final {final['verdict']}"
        )


def case_budgets_and_signal(c: Case) -> None:
    """(vii) the third REVISE round and the regeneration budget are terminal (operator); the signal is printed."""
    with module_world(c.base / "vii-budgets", promote=True) as w:
        calque = {"dimension": "language", "sub_dimension": "calque", "severity": "MAJOR"}
        first = w.record_cli(w.make_return(1, [finding("F-01", **calque)]))
        second = w.record_cli(w.make_return(2, [finding("F-01", **calque)]))
        c.expect(first.code == 0 and second.code == 0, "the two REVISE reviews were not recorded")
        before = w.dump_db()
        report = w.fixloop_cli("report", LEVEL, SLUG)
        printed = "SIGNAL (no automatic branch): language/calque in lessons [1, 2]"
        c.expect(printed in report.out, f"the signal is not printed: {report.out[-400:]}")
        c.expect(w.dump_db() == before, "reading the signal changed the database")
        c.expect(not (w.state_dir / fixloop.MODULE_VERDICT_NAME).exists(), "the signal wrote a module verdict")
        rounds = [
            w.record_cli(w.make_return(2, [finding("F-01", severity="MAJOR")])),
            w.record_cli(w.make_return(2, [finding("F-01", severity="MAJOR")])),
        ]
        c.expect(
            rounds[0].code == 0 and rounds[0].json().get("terminal") is None, "the second REVISE round was terminal"
        )
        terminal = rounds[1].json().get("terminal") or []
        c.expect(
            rounds[1].code == 3
            and [(t["transition"], t["reason"]) for t in terminal] == [("operator", fixloop.REASON_REVISE)],
            f"the third REVISE round: exit {rounds[1].code} terminal {terminal}",
        )
        refused = w.fixloop_cli("regenerate", LEVEL, SLUG, "2")
        c.expect(
            refused.code == 3 and refused.json().get("reason") == fixloop.REASON_REVISE,
            f"a regeneration after the third REVISE round: exit {refused.code} {refused.out.strip()}",
        )
        budgets = {row["lesson_n"]: (row["revise_rounds"], row["regenerations"]) for row in db_rows(w, "budgets")}
        c.expect(budgets.get(2) == (3, 0), f"lesson 2 budgets {budgets.get(2)}: the refused regeneration was spent")
        # #8774: past the terminal round a further review is refused as well, not counted as a fourth round
        verdict_of_record = w.verdict_file(2).read_bytes()
        stored = (len(db_rows(w, "findings")), len(db_rows(w, "settle_items")))
        fourth = w.record_cli(w.make_return(2, [finding("F-01", severity="MAJOR")]))
        c.expect(
            fourth.code != 0
            and fourth.json().get("accepted") is False
            and fourth.json().get("verdict") == "REJECTED"
            and BUDGET_TERMINAL in fourth.json().get("rejection_codes", []),
            f"a fourth review of lesson 2 past the terminal REVISE round: exit {fourth.code} {fourth.out.strip()[-300:]}",
        )
        c.expect(
            {row["lesson_n"]: row["revise_rounds"] for row in db_rows(w, "budgets")}.get(2) == 3,
            "the refused fourth review was counted as a REVISE round",
        )
        c.expect(
            w.verdict_file(2).read_bytes() == verdict_of_record
            and stored == (len(db_rows(w, "findings")), len(db_rows(w, "settle_items"))),
            "the refused review changed the verdict of record, the findings or the settle items",
        )
        last_attempt = db_rows(w, "attempts", "lesson_n = 2")[-1]
        c.expect(
            last_attempt["verdict"] == "REJECTED"
            and BUDGET_TERMINAL in json.loads(last_attempt["rejection_codes_json"]),
            "the refused review has no REJECTED attempt row naming budget_terminal",
        )
        held = w.verdict()
        c.expect(
            "terminal_operator" in hold_codes(held),
            f"the module verdict does not carry the terminal: {hold_codes(held)}",
        )
        spent = [w.fixloop_cli("regenerate", LEVEL, SLUG, "1") for _ in range(6)]
        c.expect(all(run.code == 0 for run in spent), "the module regeneration budget refused before 2 x lessons")
        last = w.fixloop_cli("regenerate", LEVEL, SLUG, "3")
        c.expect(
            last.code == 3
            and last.json()
            == {
                "transition": "operator",
                "reason": fixloop.REASON_REGENERATIONS,
                "detail": "6 of 6 regenerations are spent",
            },
            f"the seventh regeneration: exit {last.code} {last.out.strip()}",
        )
        spent_now = {row["lesson_n"]: (row["revise_rounds"], row["regenerations"]) for row in db_rows(w, "budgets")}
        c.expect(
            sum(count[1] for count in spent_now.values()) == 6, f"the seventh regeneration was counted: {spent_now}"
        )
        # lesson 1 is still REVISE on its manifest and the module's regenerations are spent: another review of it only cycles
        again = w.record_cli(w.make_return(1, [finding("F-01", **calque)]))
        c.expect(
            again.code != 0
            and again.json().get("accepted") is False
            and BUDGET_TERMINAL in again.json().get("rejection_codes", []),
            f"a review of REVISE lesson 1 after the regenerations are spent: exit {again.code} {again.out.strip()[-300:]}",
        )
        after = {row["lesson_n"]: (row["revise_rounds"], row["regenerations"]) for row in db_rows(w, "budgets")}
        c.expect(after == spent_now, f"the refused review moved a budget: {spent_now} -> {after}")
        first_terminal = terminal[0] if terminal else {}
        c.note(
            f"signal printed; lesson 2 revise_rounds=3 -> {first_terminal.get('transition')}:{first_terminal.get('reason')} "
            f"(record exit {rounds[1].code}, regenerate exit {refused.code}); a fourth review refused "
            f"{BUDGET_TERMINAL} (exit {fourth.code}, count stays 3); regenerations 6/6 then "
            f"{last.json().get('reason')} (exit {last.code}), a review of REVISE lesson 1 refused "
            f"{BUDGET_TERMINAL} (exit {again.code}); db {c.rel(w.db)} budgets (revise, regenerations)={spent_now}"
        )


def case_module_verdict(c: Case) -> None:
    """(viii) the module verdict is written, schema-valid, APPROVE, and lists every lesson verdict."""
    with module_world(c.base / "viii-module-verdict", promote=True) as w:
        w.approve_all()
        c.expect(
            w.record_cli(w.make_return(3), task_id=w.second_seat_task(), second=True).code == 0,
            "second seat not recorded",
        )
        document = w.verdict()
        path = w.state_dir / fixloop.MODULE_VERDICT_NAME
        errors = list(Draft202012Validator(fixloop.MODULE_VERDICT_SCHEMA).iter_errors(document))
        c.expect(not errors, f"module-verdict.yaml is not schema-valid: {errors[:1]}")
        c.expect(
            document["verdict"] == "APPROVE" and document["holds"] == [],
            f"verdict {document['verdict']} {hold_codes(document)}",
        )
        c.expect(
            [(row["n"], row["state"], row["verdict"], row["manifest_sha256"]) for row in document["lessons"]]
            == [(n, "current", "APPROVE", w.digest(n)) for n in (1, 2, 3)],
            "the lesson verdicts are not the three current APPROVEs",
        )
        c.expect(
            document["settle_items"] == {"open": [], "waiting_for_operator": [], "supported_defect_pending": []},
            "a settle item is open",
        )
        c.expect(document["plan"]["state"] == "reviewed_promoted", f"plan {document['plan']}")
        c.expect(w.plan_status()["state"] == "reviewed_promoted", "plan-review-status is not reviewed_promoted")
        c.note(
            f"{c.rel(path)} sha256={sha256(path)[:12]} verdict={document['verdict']} lessons="
            f"{[(row['n'], row['verdict']) for row in document['lessons']]} plan={document['plan']['state']} "
            f"db attempts={len(db_rows(w, 'attempts'))} findings={len(db_rows(w, 'findings'))} agreement={len(db_rows(w, 'agreement'))}"
        )


CRAFTED_CASES: list[tuple[str, str, Callable[[Case], None]]] = [
    ("iii", "layers", case_layers),
    ("v", "second seat", case_second_seat),
    ("vi", "staleness", case_staleness),
    ("vii", "budgets and signal", case_budgets_and_signal),
    ("viii", "module verdict", case_module_verdict),
]


def run_case(key: str, title: str, function: Callable[[Case], None], base: Path) -> Case:
    case = Case(key, title, base)
    try:
        function(case)
    except Exception as error:  # a crash is a failure of the check, reported with where it happened
        location = traceback.extract_tb(error.__traceback__)[-1]
        case.failures.append(
            f"{type(error).__name__}: {error} (at {location.filename.rsplit('/', 1)[-1]}:{location.lineno})"
        )
    return case


def prepare_out(out: Path) -> Path:
    out = Path(out).resolve()
    if out == REPO_ROOT or out.is_relative_to(REPO_ROOT):
        raise SystemExit(f"error: --out {out} is inside the repository; the check never writes into its content trees")
    if out.exists() and any(out.iterdir()):
        raise SystemExit(f"error: --out {out} is not empty")
    out.mkdir(parents=True, exist_ok=True)
    return out


def run_all(base: Path) -> list[Case]:
    """The whole crafted suite, every case in its own subdirectory of ``base``."""
    return [run_case(key, title, function, base) for key, title, function in CRAFTED_CASES]


def run_crafted(out: Path) -> int:
    cases = run_all(prepare_out(out))
    for case in cases:
        print(case.line())
    failed = [case.key for case in cases if not case.passed]
    print(
        f"{len(cases) - len(failed)}/{len(cases)} crafted cases pass"
        + (f"; FAILED: {', '.join(failed)}" if failed else "")
    )
    return 1 if failed else 0


# --- the real seats: prepare and finish -----------------------------------------------------------


def token_of(out: Path) -> str:
    return hashlib.sha256(str(Path(out).resolve()).encode()).hexdigest()[:8]


def dispatch_argv(agent: str, task_id: str, prompt: Path, manifest: Path, review_id: str, attempt_id: str) -> list[str]:
    """Build a plain read-only v2 review command.

    The manifest and review/attempt IDs remain caller-side card metadata. V2
    does not wire protected review isolation or Sources receipts into this
    command. The existing finish validation still requires its bound receipts.
    """
    from lu_machinery.review.model_catalog import substitution_default_model

    model = substitution_default_model(agent)
    if not model:
        raise ValueError(f"no configured v2 review model for {agent!r}")
    return [
        str(PYTHON),
        str(DISPATCH_ENTRY),
        "dispatch",
        "--agent",
        agent,
        "--model",
        model,
        "--mode",
        "read-only",
        "--task-id",
        task_id,
        "--prompt-file",
        str(prompt),
        "--review-profile",
        "ukrainian",
    ]


def render_and_check(root: Path, manifest: Path, prompt: Path, review_id: str, attempt_id: str) -> tuple[str, str]:
    """Render the prompt from the manifest with this seat's ids (#8996) and check it with the repository's own
    CLIs; returns its sha256 and the note."""
    rendered = run_main(
        prompt_render.main,
        [
            str(manifest),
            "--output",
            str(prompt),
            "--repo-root",
            str(root),
            "--review-id",
            review_id,
            "--attempt-id",
            attempt_id,
        ],
    )
    if rendered.code != 0:
        raise RuntimeError(f"render failed: {rendered.err.strip()[-400:]}")
    checked = run_main(
        prompt_check.main,
        [
            str(prompt),
            "--manifest",
            str(manifest),
            "--repo-root",
            str(root),
            "--review-id",
            review_id,
            "--attempt-id",
            attempt_id,
        ],
    )
    if checked.code != 0:
        raise RuntimeError(f"prompt check failed: {checked.out.strip()[-600:]}")
    digest = sha256(prompt)
    recorded = Path(f"{prompt}.sha256").read_text(encoding="ascii").strip()
    if recorded != digest:
        raise RuntimeError(f"the prompt's sha256 sidecar {recorded} is not the prompt's hash {digest}")
    return digest, checked.out.strip()


@dataclass
class Seat:
    """The identifiers of one receipt-recording seat: review and attempt ids, the task id, where its ledger lands."""

    review_id: str
    attempt_id: str
    task_id: str

    @classmethod
    def of(cls, token: str, kind: str) -> Seat:
        return cls(f"r2b-{token}-{kind}", "a1", f"r2b-{token}-{kind}-seat")

    @property
    def ledger(self) -> Path:
        # Beside the dispatch task store, where dispatch claims an attempt's ledger and plan-promote reads it (#12114).
        return tasks_dir().parent / "review-receipts" / self.review_id / f"{self.attempt_id}.jsonl"


def make_card(
    out: Path,
    key: str,
    title: str,
    *,
    root: Path,
    seat: Seat,
    agent: str,
    manifest: Path,
    prompt: Path,
    record_argv: list[str],
    return_path: Path,
    **extra: Any,
) -> dict[str, Any]:
    """Render and check the prompt, then describe everything the driver needs to run the seat and record its return."""
    digest, note = render_and_check(root, manifest, prompt, seat.review_id, seat.attempt_id)
    return {
        "case": key,
        "title": title,
        "world": str(root),
        "prompt": str(prompt),
        "prompt_sha256": digest,
        "prompt_check": note,
        "manifest": str(manifest),
        "manifest_sha256": sha256(manifest),
        "review_id": seat.review_id,
        "attempt_id": seat.attempt_id,
        "task_id": seat.task_id,
        "ledger": str(seat.ledger),
        "return_path": str(return_path),
        "record": record_argv,
        "dispatch": dispatch_argv(agent, seat.task_id, prompt, manifest, seat.review_id, seat.attempt_id),
        **extra,
    }


def record_argv_of(world: ModuleWorld, seat: Seat, manifest: Path, return_path: Path, *lesson: str) -> list[str]:
    """The exact ``scripts.review.record`` command; identities are read from the primary checkout's dispatch record."""
    return [
        str(PYTHON),
        "-m",
        "scripts.review.record",
        str(return_path),
        "--manifest",
        str(manifest),
        *lesson,
        "--ledger",
        str(seat.ledger),
        "--task-id",
        seat.task_id,
        "--repo-root",
        str(world.root),
        "--db",
        str(world.db),
        "--tasks-dir",
        str(tasks_dir()),
    ]


def render_card(out: Path, card: dict[str, Any]) -> str:
    """Write the card as JSON beside the prompts and return its text form for the driver."""
    cards = out / "cards"
    cards.mkdir(exist_ok=True)
    card["dispatch_cmd"] = shlex.join(card["dispatch"])
    card["record_cmd"] = f"cd {shlex.quote(str(REPO_ROOT))} && {shlex.join(card['record'])}"
    (cards / f"{card['case']}.json").write_text(json.dumps(card, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    wait = shlex.join([str(PYTHON), str(DISPATCH_ENTRY), "wait", card["task_id"]])
    finish = shlex.join([str(PYTHON), "-m", "scripts.review.integration_check", "finish-real", "--out", str(out)])
    lines = [
        f"=== DISPATCH CARD ({card['case']}) {card['title']} ===",
        f"prompt:    {card['prompt']}",
        f"           sha256 {card['prompt_sha256']} ({card['prompt_check']})",
        f"manifest:  {card['manifest']}",
        f"           sha256 {card['manifest_sha256']}",
        f"ids:       review-id {card['review_id']}  attempt-id {card['attempt_id']}  task-id {card['task_id']}",
        f"ledger:    {card['ledger']}  (written by the receipt-recording seat)",
        "1. dispatch the seat, wait for it, and save its reply (it starts with the YAML return) to",
        f"   {card['return_path']}",
        f"   {card['dispatch_cmd']}",
        f"   {wait}",
        "2. record it:",
        f"   {card['record_cmd']}",
        "3. once (i), (ii) and (iv) are recorded:",
        f"   cd {shlex.quote(str(REPO_ROOT))} && {finish}",
    ]
    return "\n".join(lines)


def prepare_plan_card(out: Path, token: str, agent: str) -> tuple[dict[str, Any], dict[str, Any]]:
    """(i) the plan-review world, plan not yet reviewed."""
    with module_world(out / "plan-world", promote=False) as plan:
        seat = Seat.of(token, "plan")
        return_path = out / "returns" / "i-plan.return.yaml"
        card = make_card(
            out,
            "i",
            "plan review (recorded, promoted, plan-review-status reviewed_promoted)",
            root=plan.root,
            seat=seat,
            agent=agent,
            manifest=plan.plan_manifest_path,
            prompt=out / "cards" / "i-plan.prompt.md",
            return_path=return_path,
            record_argv=record_argv_of(plan, seat, plan.plan_manifest_path, return_path),
        )
        if card["manifest_sha256"] != plan.plan_review_digest:
            raise RuntimeError("the plan-review manifest's sha256 is not its recorded digest")
        state = {
            "world": str(plan.root),
            "db": str(plan.db),
            "review_id": seat.review_id,
            "attempt_id": seat.attempt_id,
            "manifest_sha256": card["manifest_sha256"],
            "tasks_dir": str(tasks_dir()),
        }
        return card, state


def prepare_lesson_card(out: Path, token: str, lesson_agent: str) -> tuple[dict[str, Any], dict[str, Any]]:
    """(ii) lesson 2, in the module world (plan promoted, lessons built on it)."""
    with module_world(out / "module-world", promote=True) as w:
        seat = Seat.of(token, "lesson2")
        manifest = w.manifest(2)
        return_path = out / "returns" / "ii-lesson-2.return.yaml"
        lesson = make_card(
            out,
            "ii",
            "lesson 2 review by a receipt-recording seat",
            root=w.root,
            seat=seat,
            agent=lesson_agent,
            manifest=manifest,
            prompt=out / "cards" / "ii-lesson-2.prompt.md",
            return_path=return_path,
            record_argv=record_argv_of(w, seat, manifest, return_path, "--lesson", str(w.expanded(2))),
        )
        if lesson["manifest_sha256"] != w.digest(2):
            raise RuntimeError("the lesson manifest's sha256 is not its sidecar digest")
        return lesson, {
            "world": str(w.root),
            "db": str(w.db),
            "review_id": seat.review_id,
            "attempt_id": seat.attempt_id,
            "manifest_sha256": lesson["manifest_sha256"],
            "task_id": seat.task_id,
            "tasks_dir": str(tasks_dir()),
        }


def prepare_settle_card(out: Path, token: str, settle_agent: str) -> tuple[dict[str, Any], dict[str, Any]]:
    """(iv) one open settle item and nothing else holding the module.

    Lessons 2 and 3 are reviewed APPROVE on their current manifests (lesson 3, the sampled one, by the second seat
    too) and lesson 1 is approved with one unsupported_by_source finding, which opens the item. The module verdict
    while it is open must hold for that item alone (``settle_open``), so that after the seat decided it the only
    thing that can still hold the module is the outcome's own consequence.
    """
    with module_world(out / "settle-world", promote=True) as w:
        crafted = w.make_return(1, [unsupported("F-01")])
        recorded = w.record_cli(crafted)
        items = recorded.json().get("settle_items") or []
        if recorded.code != 0 or recorded.json().get("verdict") != "APPROVE" or len(items) != 1:
            raise RuntimeError(
                f"the crafted first review opened settle items {items}: {recorded.out[-300:]}{recorded.err}"
            )
        for n in (2, 3):
            done = w.record_cli(w.make_return(n))
            if done.code != 0 or done.json().get("verdict") != "APPROVE":
                raise RuntimeError(f"lesson {n} was not approved: {done.out[-300:]} {done.err.strip()}")
        second = w.record_cli(w.make_return(3), task_id=w.second_seat_task(), second=True)
        if second.code != 0:
            raise RuntimeError(
                f"the second seat of lesson 3 was not recorded: {second.out[-300:]} {second.err.strip()}"
            )
        item_id = items[0]
        open_verdict = w.verdict()
        kept = out / "module-verdict.while-open.yaml"
        shutil.copyfile(w.state_dir / fixloop.MODULE_VERDICT_NAME, kept)
        if open_verdict["verdict"] != "HOLD" or hold_codes(open_verdict) != ["settle_open"]:
            raise RuntimeError(
                f"the module verdict is {open_verdict['verdict']} {hold_codes(open_verdict)} with the item open; "
                "expected HOLD for settle_open alone"
            )
        seat = Seat.of(token, "settle")
        manifest = out / "cards" / "iv-settle.manifest.yaml"
        prompt = out / "cards" / "iv-settle.prompt.md"
        settle.prepare(
            item_id,
            db_path=w.db,
            document_path=w.page_dir / "1.mdx",
            prior_ledger=crafted["ledger"],
            review_id=seat.review_id,
            attempt_id=seat.attempt_id,
            manifest_path=manifest,
            prompt_path=prompt,
            repo_root=w.root,
        )
        return_path = out / "returns" / "iv-settle.return.yaml"
        record_argv = [
            str(PYTHON),
            "-m",
            "scripts.review.settle",
            "--repo-root",
            str(w.root),
            "record",
            str(return_path),
            "--db",
            str(w.db),
            "--manifest",
            str(manifest),
            "--ledger",
            str(seat.ledger),
            "--decided-by",
            seat.task_id,
        ]
        settled = make_card(
            out,
            "iv",
            f"settle item {item_id} (unsupported_by_source finding of lesson 1)",
            root=w.root,
            seat=seat,
            agent=settle_agent,
            manifest=manifest,
            prompt=prompt,
            return_path=return_path,
            record_argv=record_argv,
            item_id=item_id,
        )
        return settled, {
            "world": str(w.root),
            "db": str(w.db),
            "item_id": item_id,
            "review_id": seat.review_id,
            "attempt_id": seat.attempt_id,
            "task_id": seat.task_id,
            "ledger": str(seat.ledger),
            "tasks_dir": str(tasks_dir()),
            "manifest_sha256": settled["manifest_sha256"],
            "while_open_verdict": str(kept),
            "open_verdict": open_verdict["verdict"],
            "open_holds": hold_codes(open_verdict),
        }


def prepare_real(out: Path, *, plan_agent: str, lesson_agent: str, settle_agent: str) -> int:
    out = prepare_out(out)
    token = token_of(out)
    try:
        plan_card, plan_state = prepare_plan_card(out, token, plan_agent)
        lesson_card, lesson_state = prepare_lesson_card(out, token, lesson_agent)
        settle_card, settle_state = prepare_settle_card(out, token, settle_agent)
    except RuntimeError as error:
        print(f"PREPARE FAILED: {error}", file=sys.stderr)
        return 1
    state = {"schema": 1, "token": token, "cases": {"i": plan_state, "ii": lesson_state, "iv": settle_state}}
    (out / STATE_NAME).write_text(json.dumps(state, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("\n\n".join(render_card(out, card) for card in [plan_card, lesson_card, settle_card]))
    print(
        f"\nprepared under {out} (state {STATE_NAME}); the driver dispatches the three seats; nothing was dispatched here"
    )
    return 0


def _read_state(out: Path) -> dict[str, Any]:
    path = Path(out).resolve() / STATE_NAME
    if not path.is_file():
        raise SystemExit(f"error: {path} does not exist; run prepare-real first")
    return json.loads(path.read_text(encoding="utf-8"))


def _attached(root: Path) -> tuple[Path, Path, Path]:
    """The state directory, database and page directory of a prepared world."""
    state = plan_manifest.state_dir(root.resolve(), LEVEL, SLUG)
    return (
        state,
        root / "batch_state" / "review-findings" / f"{LEVEL}.sqlite",
        root / "site/src/content/docs" / LEVEL / SLUG,
    )


def _rows(db: Path, sql: str, *args: Any) -> list[sqlite3.Row]:
    conn = findings_db.connect(db)
    try:
        return conn.execute(sql, args).fetchall()
    finally:
        conn.close()


def finding_problems(stored: list[sqlite3.Row], returned: list[dict[str, Any]]) -> list[str]:
    """Where the database's findings are not the return's: every finding equal, by its canonical JSON, one for one."""
    by_id = {row["finding_id"]: row for row in stored}
    problems = []
    if len(stored) != len(returned) or set(by_id) != {item["id"] for item in returned}:
        problems.append(
            f"the database has findings {sorted(by_id)}, the return {sorted(item['id'] for item in returned)}"
        )
    for item in returned:
        row = by_id.get(item["id"])
        if row is None:
            continue
        if row["finding_json"] != findings_db.dumps(item):
            problems.append(f"finding {item['id']} is stored as {row['finding_json'][:120]}, not as returned")
        columns = {key: row[key] for key in ("status", "dimension", "severity", "claim")}
        if columns != {key: item[key] for key in columns}:
            problems.append(f"finding {item['id']}: the stored columns {columns} are not the returned ones")
    return problems


def finish_plan(c: Case, info: dict[str, Any]) -> None:
    root = Path(info["world"])
    state, db, _ = _attached(root)
    saved = state / f"plan-review.{info['attempt_id']}.yaml"
    verdict_file = state / "plan-review.yaml"
    if not c.expect(
        saved.is_file() and verdict_file.is_file(),
        "the plan review was not recorded: no saved return or plan-review.yaml",
    ):
        return
    written = yaml.safe_load(verdict_file.read_bytes())
    c.expect(
        written["manifest_sha256"] == info["manifest_sha256"], "plan-review.yaml names another manifest than the card's"
    )
    c.expect(written["attempt_id"] == info["attempt_id"], "plan-review.yaml names another attempt")
    [attempt] = _rows(db, "SELECT * FROM attempts WHERE kind = 'plan' AND attempt_id = ?", info["attempt_id"])
    findings = yaml.safe_load(saved.read_bytes()).get("findings") or []
    problems = finding_problems(_rows(db, "SELECT * FROM findings WHERE attempt_id = ?", info["attempt_id"]), findings)
    c.expect(not problems, "the database's findings are not the return's findings: " + "; ".join(problems))
    c.note(
        f"plan-review.yaml verdict={written['verdict']} attempt={written['attempt_id']} manifest={written['manifest_sha256'][:12]} findings={len(findings)} harness={attempt['harness']}"
    )
    mp = pytest.MonkeyPatch()
    try:
        bind_world_state(mp, root)
        mp.setattr(plan_manifest, "verify_pack_strict", fake_verify())
        if written["verdict"] != "APPROVE":
            c.expect(
                False,
                f"the seat's verdict is {written['verdict']}: plan-promote refuses it (tooling worked; the driver decides whether to re-dispatch)",
            )
            return
        mp.setenv("LU_TASKS_DIR", info["tasks_dir"])  # the dispatch records the card's seat was recorded from
        promoted = run_main(fresh_cli, ["plan-promote", LEVEL, SLUG, "--repo-root", str(root)])
        c.expect(promoted.code == 0, f"plan-promote refused the recorded review: {promoted.err.strip()[-400:]}")
        status = run_main(fresh_cli, ["plan-review-status", LEVEL, SLUG, "--repo-root", str(root)]).json()
    finally:
        mp.undo()
    c.expect(status.get("state") == "reviewed_promoted", f"plan-review-status is {status.get('state')}")
    receipt = state / plan_manifest.RECEIPT_NAME
    c.note(
        f"plan-promote ok, status {status.get('state')}" + (f", receipt {c.rel(receipt)}" if receipt.is_file() else "")
    )


def finish_lesson(c: Case, info: dict[str, Any]) -> None:
    root = Path(info["world"])
    state, db, _ = _attached(root)
    saved = state / f"lesson-2.review.{info['attempt_id']}.yaml"
    verdict_file = state / "lesson-2.verdict.yaml"
    if not c.expect(
        saved.is_file() and verdict_file.is_file(),
        "the lesson 2 review was not recorded (no saved return or verdict file)",
    ):
        return
    manifest = state / "lesson-2.manifest.yaml"
    written = yaml.safe_load(verdict_file.read_bytes())
    c.expect(sha256(manifest) == info["manifest_sha256"], "the lesson manifest changed after the card was written")
    c.expect(
        written["manifest_sha256"] == sha256(manifest), "the verdict file's manifest hash is not the manifest's sha256"
    )
    c.expect(written["attempt_id"] == info["attempt_id"], "the verdict file names another attempt")
    returned = yaml.safe_load(saved.read_bytes()).get("findings") or []
    stored = _rows(db, "SELECT * FROM findings WHERE attempt_id = ?", info["attempt_id"])
    problems = finding_problems(stored, returned)
    c.expect(not problems, "database findings are not the return's findings: " + "; ".join(problems))
    [attempt] = _rows(db, "SELECT * FROM attempts WHERE attempt_id = ?", info["attempt_id"])
    c.note(
        f"{c.rel(verdict_file)} verdict={written['verdict']} manifest={written['manifest_sha256'][:12]}=sha256({c.rel(manifest)}); "
        f"findings db={len(stored)} return={len(returned)}; harness={attempt['harness']} model={attempt['reviewer_model']} family={attempt['reviewer_family']}"
    )


def finish_settle(c: Case, info: dict[str, Any]) -> None:
    root = Path(info["world"])
    state, db, _ = _attached(root)
    c.expect(
        info["open_verdict"] == "HOLD" and info["open_holds"] == ["settle_open"],
        f"while open the module verdict was {info['open_verdict']} {info['open_holds']}, not HOLD for settle_open alone",
    )
    [item] = _rows(db, "SELECT * FROM settle_items WHERE item_id = ?", info["item_id"])
    if not c.expect(
        item["outcome"] in findings_db.SEAT_OUTCOMES,
        f"the settle item has outcome {item['outcome']}: no validated outcome was recorded",
    ):
        return
    saved = state / f"settle-{info['item_id']}.reply.yaml"
    c.expect(saved.is_file(), "the settle reply was not saved")
    # the real seat: a dispatch record of the card's task, the decision made under that task, receipts of its ledger
    try:
        seat = record.resolve_reviewer_identity(info["task_id"], Path(info["tasks_dir"]))
    except record.RecordError as error:
        c.expect(False, f"no settle dispatch task record for {info['task_id']}: {error}")
        seat = {"harness": "?", "model": "?", "family": "?"}
    c.expect(
        item["decided_by"] == info["task_id"],
        f"decided_by {item['decided_by']!r} is not the card's task {info['task_id']!r}",
    )
    receipts = json.loads(item["receipts_json"] or "[]")
    c.expect(bool(receipts), "the outcome cites no receipt")
    ledger_path = Path(info["ledger"])
    try:
        held = {row["receipt_id"]: row for row in records(ledger_path)}
    except (OSError, LedgerError) as error:
        c.expect(False, f"the settle seat's ledger is unreadable: {error}")
        held = {}
    for receipt in receipts:
        row = held.get(receipt)
        c.expect(
            row is not None
            and (row.get("review_id"), row.get("attempt_id")) == (info["review_id"], info["attempt_id"])
            and row.get("manifest_sha256") == info["manifest_sha256"],
            f"receipt {receipt} is not in the ledger of task {info['task_id']} ({ledger_path.name}) on the settle manifest",
        )
    operator = item["outcome"] in findings_db.OPERATOR_OUTCOMES
    if operator:
        c.expect(item["needs_operator"] == 1, "a source_conflict/unresolved outcome is not marked for the operator")
    mp = pytest.MonkeyPatch()
    try:
        bind_world_state(mp, root)
        mp.setattr(plan_manifest, "verify_pack_strict", fake_verify())
        conn = findings_db.connect(db)
        try:
            after = fixloop.compute_module_verdict(conn, LEVEL, SLUG, root=root, params=findings_db.load_parameters())
        finally:
            conn.close()
    finally:
        mp.undo()
    # the item was the module's only hold, so what is left is exactly what the outcome itself implies
    expected = {
        "refuted": [],
        "supported_defect": ["settle_supported_defect"],
        "source_conflict": ["settle_operator_pending", "terminal_operator"],  # terminal: fixloop.REASON_SETTLE
        "unresolved": ["settle_operator_pending", "terminal_operator"],
    }[item["outcome"]]
    c.expect(
        [item["reason"] for item in after["terminal"]] == ([fixloop.REASON_SETTLE] if operator else []),
        f"after {item['outcome']} the terminal transitions are {after['terminal']}",
    )
    c.expect(
        hold_codes(after) == expected and (after["verdict"] == "APPROVE") == (not expected),
        f"after {item['outcome']} the module verdict is {after['verdict']} {hold_codes(after)}, expected holds {expected}",
    )
    c.note(
        f"item {item['item_id']} outcome={item['outcome']} decided_by={item['decided_by']} "
        f"seat={seat['harness']}/{seat['model']}/{seat['family']} receipts={receipts} in {ledger_path.name}"
        + (" marked for the operator" if operator else "")
    )
    c.note(
        f"while open: {info['open_verdict']} {info['open_holds']} ({c.rel(Path(info['while_open_verdict']))}); "
        f"after: {after['verdict']} {hold_codes(after)}"
    )


def finish_real(out: Path) -> int:
    out = Path(out).resolve()
    state = _read_state(out)
    cases = [
        run_case("i", "plan review recorded, promoted", lambda c: finish_plan(c, state["cases"]["i"]), out),
        run_case("ii", "lesson 2 real seat", lambda c: finish_lesson(c, state["cases"]["ii"]), out),
        run_case("iv", "settle real seat", lambda c: finish_settle(c, state["cases"]["iv"]), out),
    ]
    for case in cases:
        print(case.line())
    failed = [case.key for case in cases if not case.passed]
    print(
        f"{len(cases) - len(failed)}/{len(cases)} real cases pass"
        + (f"; FAILED: {', '.join(failed)}" if failed else "")
    )
    return 1 if failed else 0


# --- command line ---------------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m scripts.review.integration_check",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description=(
            "R2b integration check (#8430): drives the review tooling end to end on the three-lesson fixture module.\n"
            "Use run-crafted after R2b-A, R2b-B and R2b-C are on main; it needs no seat.\n"
            "Real-seat cases (finish-real) are unavailable after delegate retirement: v2 dispatch does not bind\n"
            "the review flags and receipts required by settle validation. prepare-real only writes cards; make_card\n"
            "supports cursor, codex, claude and agy, and raises ValueError for other agents.\n"
            "Do NOT use it to measure reviewer quality (that is the seeded-defect measurement, R3)."
        ),
        epilog=(
            "Examples:\n"
            '  .venv/bin/python -m scripts.review.integration_check run-crafted --out "$TMPDIR/r2b-crafted"\n'
            '  .venv/bin/python -m scripts.review.integration_check prepare-real --out "$TMPDIR/r2b-real"\n'
            "\nOutputs: one PASS/FAIL line per case with its evidence (paths, hashes, database row counts); prepare-real\n"
            "also prints the cards and writes cards/*.json, prompts, returns/ and integration-state.json under --out.\n"
            "Exit codes: 0 every case passes; 1 a case fails or prepare-real found a problem; 2 usage or unusable --out.\n"
            "--out must be an empty directory outside the repository.\n"
            "Related: scripts.review.settle; docs/design/dispatch-v2.md (C-2188)."
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True)
    crafted = sub.add_parser("run-crafted", help="cases (iii), (v), (vi), (vii), (viii) with crafted returns")
    crafted.add_argument("--out", type=Path, required=True)
    prepare = sub.add_parser(
        "prepare-real", help="render and check the prompts of (i), (ii), (iv); write dispatch cards"
    )
    prepare.add_argument("--out", type=Path, required=True)
    for name, default in (("plan", "claude"), ("lesson", "claude"), ("settle", "claude")):
        prepare.add_argument(f"--{name}-agent", default=default,
                             help=f"harness of the {name} seat: cursor, codex, claude or agy (default {default})")
    finish = sub.add_parser(
        "finish-real", help="unavailable after delegate retirement: real-seat cases need bound review receipts",
        description="Real-seat cases are unavailable after delegate retirement. V2 dispatch does not bind the "
                    "review flags and receipts that finish-real settle validation requires.",
    )
    finish.add_argument("--out", type=Path, required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "run-crafted":
        return run_crafted(args.out)
    if args.command == "prepare-real":
        return prepare_real(
            args.out, plan_agent=args.plan_agent, lesson_agent=args.lesson_agent, settle_agent=args.settle_agent
        )
    return finish_real(args.out)


if __name__ == "__main__":
    sys.exit(main())
