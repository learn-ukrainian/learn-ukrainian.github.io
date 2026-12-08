"""Plant one mechanical defect in a disposable fresh-build checkout (#8430 R3-B)."""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

import yaml
from lu_machinery.common.repo_root import main_checkout_root
from lu_machinery.review.second_seat import writer_family
from lu_machinery.review.seeds import manifest as scoring

from scripts.build.fresh import manifest, runner
from scripts.build.fresh.assemble import _resolve_single_quiz_key
from scripts.build.fresh.cli import _load_lesson_data
from scripts.build.fresh.path_guard import checked_path, public_diagnostic, validate_module
from scripts.build.fresh.regeneration import load_ledger
from scripts.curriculum.evidence import lesson_lock, lock
from scripts.curriculum.resolver.receipts import requirement_receipt_path
from scripts.curriculum.validate.loader import PlanError
from scripts.review.digest.generator import GENERATOR_VERSION
from scripts.review.prompts.eligibility import pin_refusals

REPO_ROOT = Path(__file__).resolve().parents[3]
GATE_TESTS = Path("tests/curriculum/gates/seeds")
DEFECTS = {
    "wrong_key": (
        "The key marks an existing distractor as correct.",
        "Identify the item and explain which existing option the key should select.",
    ),
    "second_defensible_answer": (
        "The keyed answer also appears in a second option slot.",
        "Identify the item and both slots that offer the same correct answer.",
    ),
    "out_of_order_items": (
        "Two existing items are transposed while the answer order still refers to their old positions.",
        "Identify the two transposed items and explain how the key orders them incorrectly.",
    ),
    "broken_indices": (
        "The answer order references a position outside the item list.",
        "Identify the answer-order entry whose index does not refer to an item.",
    ),
}


class PlantError(ValueError):
    """A seed could not be built and classified from the supplied evidence."""


@dataclass(frozen=True)
class SeededLesson:
    manifest_path: Path
    manifest_sha256: str
    scoring_path: Path
    kind: Literal["deterministic_green"] = "deterministic_green"


@dataclass(frozen=True)
class GateTest:
    replay_path: Path
    kind: Literal["gate_test"] = "gate_test"


def _option_text(option: dict[str, Any] | str) -> str:
    return option["text"] if isinstance(option, dict) else option


def _mutate(activity: dict[str, Any], activity_type: str, defect: str, index: int) -> list[dict[str, Any]]:
    """Edit one structural property and return the private target locations."""
    location = {"tab": "vpravy", "activity": activity["id"]}
    items = activity.get("items", [])
    if not 0 <= index < len(items):
        raise PlantError("item index is outside the activity")
    if defect in {"out_of_order_items", "broken_indices"}:
        if activity_type != "order":
            raise PlantError(f"{defect} requires an order activity")
        order = activity["correct_order"]
        if defect == "broken_indices":
            order[index] = len(items)
            return [{**location, "field": "correct_order", "index": index}]
        if index + 1 == len(items) or items[index] == items[index + 1]:
            raise PlantError("out_of_order_items requires two adjacent distinct items")
        items[index], items[index + 1] = items[index + 1], items[index]
        return [
            {**location, "field": "items", "index": position, "quote": items[position]}
            for position in (index, index + 1)
        ]

    if activity_type not in {"quiz", "multiple-choice"}:
        raise PlantError(f"{defect} requires a quiz or multiple-choice activity")
    item = items[index]
    options = item["options"]
    key = _resolve_single_quiz_key(item, options)
    if key is None or not 0 <= key < len(options):
        raise PlantError("the source item has no valid single key")
    texts = [_option_text(option) for option in options]
    if len(set(texts)) != len(texts) or len(texts) < 2:
        raise PlantError("the source item must offer distinct choices")
    distractor = (key + 1) % len(options)
    if defect == "wrong_key":
        if type(item.get("correct")) is int:
            item["correct"] = distractor
        if isinstance(item.get("answer"), str):
            item["answer"] = texts[distractor]
        if isinstance(options[key], dict) and options[key].get("correct") is True:
            options[key]["correct"] = False
            if not isinstance(options[distractor], dict):
                options[distractor] = {"text": texts[distractor]}
            options[distractor]["correct"] = True
    else:
        options[distractor] = copy.copy(options[key])
        for field in ("option_why", "option_records"):
            if field in item:
                item[field][distractor] = item[field][key]
    return [{**location, "item": index, "options": [key, distractor]}]


def _green(gate: dict[str, Any]) -> bool:
    expected = {n: "passed" for n in range(1, 12)}
    # The engine records this one check as deferred by the curriculum contract.
    rows = gate["checks"]
    for row in rows:
        if (row["check"], row["status"], row.get("reason")) == (10, "not_checked", "grammar_checker_undecided"):
            expected[10] = "not_checked"
    return gate["passed"] and len(rows) == len(expected) and {r["check"]: r["status"] for r in rows} == expected


def _exact_path(root: Path, relative: Path) -> Path:
    path = checked_path(root, relative, relative.parent)
    if path != root / relative:
        raise PlantError(f"seed inputs and outputs require literal paths: {relative}")
    return path


def _copy_input(source: Path, target: Path, relative: Path, sha256: str | None = None) -> None:
    data = _exact_path(source, relative).read_bytes()
    if sha256 is not None and hashlib.sha256(data).hexdigest() != sha256:
        raise PlantError(f"source input changed: {relative}")
    path = _exact_path(target, relative)
    if path.exists():
        if path.read_bytes() != data:
            raise PlantError(f"seed checkout input differs from the built lesson: {relative}")
    else:
        lock.atomic_write(path, data)


def _gate_caught(report: dict[str, Any], activity_id: str, activity_index: int) -> dict[str, Any]:
    checks: list[dict[str, Any]] = report["checks"]
    row = next((item for item in checks if item["status"] == "failed"), None)
    if row is not None and row.get("layer") == "writer" and not report.get("awaiting_requires_confirmation"):
        check = row["check"]
        on_activity = row.get("activity") == activity_id
        if (
            (check == 1 and row.get("token", "").startswith(f"/activities/{activity_index}/"))
            or (check == 4 and on_activity)
            or (check == 7 and on_activity and not row.get("code", "").startswith("requires_"))
        ):
            return row
    reason = row["reason"] if row is not None else report.get("reason", "incomplete gate report")
    raise PlantError(f"seed verification stopped: {reason}")


def plant_seed(
    source_root: Path,
    level: str,
    slug: str,
    n: int,
    defect: str,
    activity_id: str,
    index: int,
    *,
    source_kind: str,
) -> SeededLesson | GateTest:
    """Copy a current built lesson's inputs, seed its draft, and rebuild in a disposable checkout."""
    source, root = source_root.resolve(strict=True), REPO_ROOT
    primary = main_checkout_root(root)
    if not root.is_relative_to(primary / ".worktrees/dispatch") or not (root / ".git").is_file():
        raise PlantError("run from a disposable dispatch checkout")
    validate_module(level, slug)
    if source == root or source.is_relative_to(root):
        raise PlantError("the source must be outside the disposable seed checkout")
    if type(n) is not int or n < 1 or type(index) is not int or defect not in DEFECTS:
        raise PlantError("invalid lesson number, item index, or mechanical defect")
    if source_kind not in scoring.SOURCE_KINDS:
        raise PlantError("invalid measurement source kind")
    measurement = scoring.measurement_dir().resolve()
    if measurement.is_relative_to(root):
        raise PlantError("the scoring directory must be outside the seed checkout")

    _, lesson, _, _, paths = _load_lesson_data(level, slug, n, repo_root=source)
    relative_state = paths["state_dir"].relative_to(source) / slug
    source_state = _exact_path(source, relative_state)
    state_dir = _exact_path(root, relative_state)
    current, sidecar, _ = (
        _exact_path(source, path.relative_to(source)) for path in manifest.current_paths(source_state, n)
    )
    baseline_sha = manifest.sha256(current)
    baseline = yaml.safe_load(current.read_bytes())
    if (
        sidecar.read_text(encoding="ascii") != f"{baseline_sha}\n"
        or pin_refusals(baseline, source)
        or (baseline["kind"], baseline["level"], baseline["slug"], baseline["lesson"]) != ("lesson", level, slug, n)
        or not baseline["review_eligible"]
        or manifest.changed_inputs(baseline, source)
    ):
        raise PlantError("the source lesson's attempt manifest is stale or ineligible")
    if baseline.get("digest_generator_version") != GENERATOR_VERSION:
        # The seeded rebuild writes a current-generator module digest, which can never equal an older one.
        raise PlantError("the source lesson predates the current module digest generator; rebuild it before planting")
    pins = dict(baseline["inputs"])
    if baseline["manifest_schema"] == 2:
        # A schema-2 baseline pins its slice of the shared files (#13803); the baseline is proven fresh above,
        # so the files' current bytes are the ones its slice was read from.
        sources = yaml.safe_load((source / pins["slice"]["path"]).read_bytes())
        for name, path in (
            ("plan", sources["plan"]["path"]), ("pack", sources["pack"]["path"]), ("pack_lock", sources["pack"]["lock"]),
            ("words", sources["words"]["path"]), ("words_lock", sources["words"]["lock"]),
        ):
            pins[name] = {"path": path, "sha256": manifest.sha256(_exact_path(source, Path(path)))}
    if not _green(yaml.safe_load((source / pins["gate_report"]["path"]).read_bytes())):
        raise PlantError("the source lesson did not pass its deterministic gates")
    draft_rel = relative_state / f"lesson-{n}.draft.yaml"
    draft_bytes = _exact_path(source, draft_rel).read_bytes()
    draft_sha = hashlib.sha256(draft_bytes).hexdigest()
    ledger = load_ledger(source_state / f"lesson-{n}.regeneration.yaml", slug, n)
    saved = ledger.get("last_success") or {}
    if saved.get("through_check") != 12 or saved.get("inputs", {}).get("draft_sha256") != draft_sha:
        raise PlantError("the draft is missing a matching successful build receipt")
    draft = yaml.safe_load(draft_bytes)
    items = draft.get("activities", [])
    matching = [(position, activity) for position, activity in enumerate(items) if activity["id"] == activity_id]
    if len(matching) != 1:
        raise PlantError("the draft must contain the target activity exactly once")
    activity_index, activity = matching[0]
    activity_type = next((item["type"] for item in lesson["activities"] if item["id"] == activity_id), None)
    if activity_type is None:
        raise PlantError("the target activity is missing from the plan")
    target_spans = _mutate(activity, activity_type, defect, index)
    seed_request = {
        "level": level,
        "slug": slug,
        "lesson": n,
        "defect": defect,
        "activity": activity_id,
        "index": index,
        "source_manifest_sha256": baseline_sha,
        "source_draft_sha256": draft_sha,
    }
    token = hashlib.sha256(lock.yaml_bytes(seed_request)).hexdigest()
    seed_id = f"seed-{token}"
    current, sidecar, _ = (_exact_path(root, path.relative_to(root)) for path in manifest.current_paths(state_dir, n))
    seeded_draft = _exact_path(root, draft_rel)
    if seeded_draft.exists() or current.exists():
        raise PlantError("use a fresh seed checkout without an existing draft or attempt for this lesson")

    for pin in [
        *(pins[name] for name in ("plan", "pack", "pack_lock", "words", "words_lock", "style_card", "decisions")),
        *baseline["upstream_lessons"],
    ]:
        _copy_input(source, root, Path(pin["path"]), pin["sha256"])
    evidence = paths["words"].parent.relative_to(source)
    style_sidecar = Path(pins["style_card"]["path"]).with_suffix(".sha256")
    writer = relative_state / f"lesson-{n}.writer.yaml"
    _copy_input(source, root, style_sidecar)
    _copy_input(source, root, writer)
    family = writer_family(state_dir, n)
    for path in (
        evidence / "_base.request.yaml",
        evidence / "_words.registry.yaml",
        evidence / "_words.registry.yaml.lock",
    ):
        if (source / path).exists():
            _copy_input(source, root, path)
    for prior in range(1, n):
        for suffix in ("observed.yaml", "resolutions.yaml", "provenance.yaml"):
            path = relative_state / f"lesson-{prior}.{suffix}"
            _copy_input(source, root, path)
            _copy_input(source, root, Path(f"{path}.lock"))

    # An earlier confirmation is transferred as evidence. The engine checks
    # its payload against this draft and refuses a stale or missing receipt.
    receipt = requirement_receipt_path(source_state, n).relative_to(source)
    if (source / receipt).exists():
        _copy_input(source, root, receipt)
        _copy_input(source, root, Path(f"{receipt}.lock"))
    if baseline["manifest_schema"] == 2:
        # Whole-file drift outside the baseline's slice is no change to this lesson's inputs, so the disposable
        # draft echoes the whole files the seeded build reads (#13803); the copied files are re-projected below.
        for key, name in (("plan_sha256", "plan"), ("pack_lock", "pack"), ("words_lock", "words")):
            if key in draft["inputs"]:
                draft["inputs"][key] = pins[name]["sha256"]
    scoring.write_private(seeded_draft, lock.yaml_bytes(draft), exclusive=True)
    lesson_lock.write_lesson_lock(level, slug, repo_root=root)
    if baseline["manifest_schema"] == 2:
        # The copies were hashed after the freshness check, so a source edit in between must not reach the build:
        # the slice the seeded build reads has to be the baseline's slice exactly.
        try:
            copied = manifest.project_lesson_slice(root, level, slug, n, state_dir / "lessons.lock.yaml")
        except ValueError:
            copied = None
        if copied is None or hashlib.sha256(lock.yaml_bytes(copied)).hexdigest() != pins["slice"]["sha256"]:
            seeded_draft.unlink()
            raise PlantError("the source lesson's inputs changed while planting; plant again from a fresh checkout")
    plan, _, pack, words, _ = _load_lesson_data(level, slug, n, repo_root=root)
    report = runner.run_lesson(
        level,
        slug,
        n,
        draft=draft,
        plan=plan,
        pack=pack,
        words=words,
        state_dir=state_dir,
        repo_root=root,
        plans_dir=root / Path(pins["plan"]["path"]).parent,
        evidence_dir=root / evidence,
        site_dir=_exact_path(root, Path(pins["lesson"]["path"]).parent),
        expected_inputs={
            "plan_sha256": pins["plan"]["sha256"],
            "pack_lock": pins["pack"]["sha256"],
            "words_lock": pins["words"]["sha256"],
            "style_card_sha256": pins["style_card"]["sha256"],
            "learner_state_sha256": baseline["learner_state"]["sha256"],
            "lesson_lock_entry_sha256": baseline["lesson_lock_entry"]["entry_sha256"],
        },
    )
    if not report["passed"]:
        row = _gate_caught(report, activity_id, activity_index)
        replay = _exact_path(root, GATE_TESTS / f"{seed_id}.yaml")
        lock.atomic_write(
            replay, lock.yaml_bytes({**seed_request, "check": row["check"], "reason": row["reason"]}), mode=0o600
        )
        return GateTest(replay)

    seeded = report.get("manifest")
    sha256 = report.get("manifest_sha256")
    if (
        not _green(report)
        or not seeded
        or not sha256
        or pin_refusals(seeded, root)
        or manifest.changed_inputs(seeded, root)
        or manifest.sha256(current) != sha256
        or sidecar.read_text(encoding="ascii") != f"{sha256}\n"
        or seeded["inputs"]["lesson"]["sha256"] == pins["lesson"]["sha256"]
        or any(seeded[key] != baseline[key] for key in ("learner_state", "lesson_lock_entry", "module_digest"))
    ):
        manifest.unlink_current(state_dir, n)
        raise PlantError("the seeded lesson has no consistent, changed review attempt")
    semantic_defect, detection = DEFECTS[defect]
    seed = scoring.Seed(
        seed_id=seed_id,
        seed_kind="mechanical",
        source_kind=source_kind,
        level=level,
        slug=slug,
        lesson_n=n,
        dimension="activity",
        sub_dimension=None,
        target_spans=target_spans,
        semantic_defect=semantic_defect,
        detection_criterion=detection,
        writer_family=family,
        planter_model=None,
        planter_family=None,
        gold_checker_model=None,
        gold_checker_family=None,
        gold_verdict="not_applicable",
    )
    try:
        scoring_path = scoring.write_scoring_manifest(seed)
    except (OSError, scoring.MeasurementError):
        manifest.unlink_current(state_dir, n)
        raise
    return SeededLesson(current, sha256, scoring_path)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Plant one mechanical defect and run the fresh lesson engine.\n"
            "Run from a disposable dispatch checkout with the fresh-build dependencies and level inputs available."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Example:
  primary=$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")
  "$primary/.venv/bin/python" -m scripts.review.seeds.plant a1 sample-module 1 wrong_key a1 0 \\
      --source-root ../built-lesson --source-kind canary
Outputs:
  A fresh lesson manifest and private scoring record, or a replay descriptor in tests/curriculum/gates/seeds.
Exit codes:
  0 for either completed disposition. 1 for an unavailable or inconsistent build. 2 for invalid arguments.
Related:
  scripts.build.fresh, scripts.review.seeds.adjudicate, #8430 R3-B.
""",
    )
    parser.add_argument("level", help="fresh-build level, for example a1")
    parser.add_argument("slug", help="module slug, for example sample-module")
    parser.add_argument("lesson", type=int, help="one-based lesson number")
    parser.add_argument("defect", choices=DEFECTS, help="the single structural mutation to plant")
    parser.add_argument("activity", help="activity ID, for example a1")
    parser.add_argument("index", type=int, help="zero-based item or answer-order entry to mutate")
    parser.add_argument("--source-root", type=Path, required=True, help="checkout holding the completed built lesson")
    parser.add_argument(
        "--source-kind",
        choices=scoring.SOURCE_KINDS,
        required=True,
        help="provenance of the source lesson to record in the private scoring manifest",
    )
    args = parser.parse_args(argv)
    try:
        result = plant_seed(
            args.source_root,
            args.level,
            args.slug,
            args.lesson,
            args.defect,
            args.activity,
            args.index,
            source_kind=args.source_kind,
        )
    except (OSError, ValueError, PlanError, yaml.YAMLError, scoring.MeasurementError) as error:
        print(public_diagnostic(str(error), REPO_ROOT), file=sys.stderr)
        return 1
    if isinstance(result, SeededLesson):
        print(
            json.dumps(
                {
                    "kind": result.kind,
                    "manifest": str(result.manifest_path.relative_to(REPO_ROOT)),
                    "manifest_sha256": result.manifest_sha256,
                    "seed_id": result.scoring_path.stem,
                }
            )
        )
    else:
        print(json.dumps({"kind": result.kind, "gate_test": str(result.replay_path.relative_to(REPO_ROOT))}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
