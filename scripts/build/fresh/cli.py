"""CLI entry for fresh build engine prompt, writer, lesson and module commands.

Subcommands:
- render-prompt: render lesson prompt and run rendered-prompt check
- preflight: verify availability of evidence records, cited forms stress, and compute homographs
- write: dispatch explicit writer seat, harvest result, validate draft schema, save state
- build: run checks 1-12 for one lesson or an ordered module
- publish: render reviewed routes for a module with a current APPROVE verdict
- closure: recompute historical manifest staleness
- plan-manifest: run pack-verify --strict on the provisional pack and write the plan-review attempt manifest
- plan-promote: after an APPROVE plan review, promote the pack hash into the plan's evidence_ref.sha256
- plan-review-status: report whether the plan review of record still describes the tree
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sqlite3
import sys
from contextlib import closing
from functools import partial
from pathlib import Path
from typing import Any, cast

import yaml
from lu_machinery.agent_runtime.codex_accounts import CODEX_ACCOUNT_ALIASES, CODEX_ACCOUNT_LABELS

if __package__ in (None, ""):  # run as a file: put the repository root on sys.path
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from scripts.build.fresh.draft_schema import LEVELS
from scripts.build.fresh.immersion import lesson_immersion_payload
from scripts.build.fresh.manifest import learner_state_sha256, render_lesson_status
from scripts.build.fresh.path_guard import (
    SLUG_RE,
    canary_state_dir,
    checked_existing_path,
    checked_path,
    checked_scratch_path,
    public_diagnostic,
    validate_module,
)
from scripts.build.fresh.preflight import preflight_lesson
from scripts.build.fresh.prompt import (
    check_rendered_prompt,
    extract_plan_citations,
    grammar_points,
    render_lesson_prompt,
    render_recap_prompt,
    style_card_info,
)
from scripts.build.fresh.regeneration import writer_inputs
from scripts.build.fresh.writer import ALLOWED_WRITERS, WRITER_EFFORTS, WriterCallError, dispatch_writer
from scripts.curriculum.evidence import lesson_lock, lock
from scripts.curriculum.evidence import pack as pack_module
from scripts.curriculum.learner_state.planned import PlannedState, planned_state
from scripts.curriculum.validate.loader import PlanError, load_plan

REPO_ROOT = Path(__file__).resolve().parents[3]
CODEX_ACCOUNTS = (*CODEX_ACCOUNT_LABELS, *CODEX_ACCOUNT_ALIASES)
CODEX_ACCOUNT_HELP = "Codex account for a new codex writer dispatch, e.g. b-sub (default: the dispatcher chooses)"


def _resolve_repo_root(args: argparse.Namespace | None = None) -> Path:
    """Resolve repository root directory from CLI argument, env var, or default.

    Checks:
    1. --repo-root argument (if passed on CLI)
    2. LEARN_UKRAINIAN_REPO_ROOT or REPO_ROOT environment variable
    3. REPO_ROOT (detected from module path)
    """
    if args is not None and getattr(args, "repo_root", None) is not None:
        return Path(args.repo_root).resolve()
    env_root = os.environ.get("LEARN_UKRAINIAN_REPO_ROOT") or os.environ.get("REPO_ROOT")
    if env_root:
        return Path(env_root).resolve()
    return REPO_ROOT


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m scripts.build.fresh.cli",
        description=(
            "Fresh build engine E2 — prompts, preflight, writer dispatch, and ordered builds.\n"
            "Use to render prompts, run preflights, write drafts, build or publish modules, and recompute closure."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  .venv/bin/python -m scripts.build.fresh.cli render-prompt a1 sounds-letters-and-hello --lesson 1\n"
            "  .venv/bin/python -m scripts.build.fresh.cli preflight a1 sounds-letters-and-hello --lesson 1\n"
            "  .venv/bin/python -m scripts.build.fresh.cli write a1 sounds-letters-and-hello --lesson 1 --writer agy\n\n"
            "Outputs:\n"
            "  Prompt files, gap reports, and lesson draft state files under curriculum/l2-uk-en/evidence/<level>/_state/<slug>/\n\n"
            "Exit codes:\n"
            "  0: Successful operation\n"
            "  1: Check failure, gap detected, or execution error\n\n"
            "Environment variables:\n"
            "  LEARN_UKRAINIAN_REPO_ROOT, REPO_ROOT: Override repository root directory for path resolution.\n\n"
            "Related:\n"
            "  docs/epics/fresh-build-writer-contract.md (#8431 r3), sub-epic #8397 child 6"
        ),
    )
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=None,
        help="Repository root directory (default: auto-detected, or $LEARN_UKRAINIAN_REPO_ROOT / $REPO_ROOT)",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    # 1. render-prompt subcommand
    p_render = subparsers.add_parser(
        "render-prompt",
        description=(
            "Render the lesson writer prompt and validate it against the rendered-prompt check (#8431 §8.1).\n"
            "Use before dispatching a writer to verify prompt integrity and compute its deterministic SHA-256."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  .venv/bin/python -m scripts.build.fresh.cli render-prompt a1 sounds-letters-and-hello --lesson 1\n"
            "  .venv/bin/python -m scripts.build.fresh.cli render-prompt a1 things-have-gender --lesson 1 -o \"$LU_TASK_SCRATCH/lesson-1.prompt.md\"\n"
            "  .venv/bin/python -m scripts.build.fresh.cli render-prompt a1 sounds-letters-and-hello --lesson 5 --recap\n\n"
            "Outputs:\n"
            "  --output writes the prompt and a .sha256 sidecar beside it. Stdout mode records the hash in canonical state.\n\n"
            "Exit codes:\n"
            "  0: Prompt rendered successfully and passed rendered-prompt check\n"
            "  1: Prompt rendered but failed rendered-prompt check, or input loading failed\n\n"
            "Related:\n"
            "  scripts/build/fresh/prompts/lesson-writer.md.j2, writer contract #8431 §8.1"
        ),
    )
    p_render.add_argument("level", choices=LEVELS, help="Curriculum level, e.g. 'a1', 'a2', 'b1', 'b2'")
    p_render.add_argument("slug", help="Module slug, e.g. 'sounds-letters-and-hello'")
    p_render.add_argument("--lesson", "-n", type=int, required=True, help="Lesson number (1-indexed), e.g. 1")
    p_render.add_argument(
        "--output", "-o", type=Path, default=None,
        help="Prompt file (e.g. lesson-1.prompt.md) in the checkout or LU_TASK_SCRATCH. Default: stdout.",
    )
    p_render.add_argument(
        "--recap",
        dest="recap",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="Assert recap prompt variant (fails if it disagrees with plan)",
    )
    p_render.add_argument(
        "--repo-root",
        type=Path,
        default=None,
        help="Repository root directory (default: auto-detected, or $LEARN_UKRAINIAN_REPO_ROOT / $REPO_ROOT)",
    )

    # 2. preflight subcommand
    p_preflight = subparsers.add_parser(
        "preflight",
        description=(
            "Run preflight verification for a lesson's evidence needs and compute homograph candidates (#8431 §4, §7 row 0).\n"
            "Use before dispatching a writer to stop early on missing records, unverified rights, or pending stress."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  .venv/bin/python -m scripts.build.fresh.cli preflight a1 sounds-letters-and-hello --lesson 1\n"
            "  .venv/bin/python -m scripts.build.fresh.cli preflight a1 sounds-letters-and-hello --lesson 1 --gap-report gaps.yaml\n\n"
            "Outputs:\n"
            "  Prints preflight summary to stdout; writes gap report YAML if gaps are found and --gap-report is set.\n\n"
            "Exit codes:\n"
            "  0: Preflight passed with 0 gaps\n"
            "  1: Gaps detected, missing records, or cited form pending stress\n\n"
            "Related:\n"
            "  scripts/build/fresh/preflight.py, writer contract #8431 §4"
        ),
    )
    p_preflight.add_argument("level", choices=LEVELS, help="Curriculum level, e.g. 'a1', 'a2', 'b1', 'b2'")
    p_preflight.add_argument("slug", help="Module slug, e.g. 'sounds-letters-and-hello'")
    p_preflight.add_argument("--lesson", "-n", type=int, required=True, help="Lesson number (1-indexed), e.g. 1")
    p_preflight.add_argument(
        "--gap-report", type=Path, default=None, help="File path to write evidence gap report if preflight fails"
    )
    p_preflight.add_argument(
        "--repo-root",
        type=Path,
        default=None,
        help="Repository root directory (default: auto-detected, or $LEARN_UKRAINIAN_REPO_ROOT / $REPO_ROOT)",
    )

    # 3. write subcommand
    p_write = subparsers.add_parser(
        "write",
        description=(
            "Dispatch an explicit language-lane writer seat to write a lesson draft (#8431 r3 §1, §7).\n"
            "Use to dispatch claude, codex, or agy, await completion, validate draft schema, and store state."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  .venv/bin/python -m scripts.build.fresh.cli write a1 sounds-letters-and-hello --lesson 1 --writer agy\n"
            "  .venv/bin/python -m scripts.build.fresh.cli write a1 things-have-gender --lesson 1 --writer codex --model gpt-6.2-sol \\\n"
            "    --prompt-file \"$LU_TASK_SCRATCH/lesson-1.prompt.md\" --task-namespace pos8-sol-1 --output-dir \"$LU_TASK_SCRATCH/sol-1\"\n"
            "  .venv/bin/python -m scripts.build.fresh.cli write a1 sounds-letters-and-hello --lesson 1 --writer codex --fake-seat ./fake.py\n\n"
            "Outputs:\n"
            "  Prompt, draft, raw reply and writer metadata in the state directory or --output-dir.\n\n"
            "Exit codes:\n"
            "  0: Writer finished, reply validated against draft schema, state files saved\n"
            "  1: Preflight failure, dispatch error, or draft schema validation failure (check 1)\n\n"
            "Related:\n"
            "  scripts/dispatch.py, writer contract #8431 r3 §1, §7"
        ),
    )
    p_write.add_argument("level", choices=LEVELS, help="Curriculum level, e.g. 'a1', 'a2', 'b1', 'b2'")
    p_write.add_argument("slug", help="Module slug, e.g. 'sounds-letters-and-hello'")
    p_write.add_argument("--lesson", "-n", type=int, required=True, help="Lesson number (1-indexed), e.g. 1")
    p_write.add_argument(
        "--writer",
        choices=ALLOWED_WRITERS,
        required=True,
        help="Explicit writer seat (claude, codex, agy; code never auto-routes)",
    )
    p_write.add_argument("--model", help="Model pin, e.g. gemini-4-neon-high. Default: writer seat's configured model.")
    p_write.add_argument(
        "--prompt-file", type=Path,
        help="Frozen UTF-8 prompt inside LU_TASK_SCRATCH, e.g. lesson-1.prompt.md. Default: render the prompt.",
    )
    p_write.add_argument(
        "--task-namespace",
        help=(
            "Canary task namespace, e.g. pos8-neon-1 (1–32 lowercase letters, digits and hyphens). "
            "Requires --model, --prompt-file and --output-dir inside LU_TASK_SCRATCH. Default: canonical task identity."
        ),
    )
    p_write.add_argument(
        "--attempt", type=int, default=1, help="Attempt count for regeneration tracking (default: 1, e.g. 1 or 2)"
    )
    p_write.add_argument(
        "--writer-effort",
        choices=WRITER_EFFORTS,
        default=None,
        help="Writer reasoning effort (e.g. medium; default: retain the seat's configured effort)",
    )
    p_write.add_argument("--codex-account", choices=CODEX_ACCOUNTS, default=None, help=CODEX_ACCOUNT_HELP)
    p_write.add_argument(
        "--fake-seat",
        type=Path,
        default=None,
        help="Optional script path for fake seat execution during testing (never makes paid call)",
    )
    p_write.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Directory to save draft and state files (default: evidence/<level>/_state/<slug>/)",
    )
    p_write.add_argument(
        "--repo-root",
        type=Path,
        default=None,
        help="Repository root directory (default: auto-detected, or $LEARN_UKRAINIAN_REPO_ROOT / $REPO_ROOT)",
    )
    p_write.add_argument(
        "--recap",
        dest="recap",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="Assert recap prompt variant (fails if it disagrees with plan)",
    )

    # 4. assemble subcommand
    p_assemble = subparsers.add_parser(
        "assemble",
        description=(
            "Assemble a lesson draft into an expanded document, apply stress, build Slovnyk and Resursy tabs, and render MDX (#8431 §1, §7).\n"
            "Use to run deterministic assembly (check 5), stress and frontmatter (check 9), and verify shippability (check 11)."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  .venv/bin/python -m scripts.build.fresh.cli assemble a1 sounds-letters-and-hello --lesson 1\n\n"
            "Outputs:\n"
            "  lesson-<n>.expanded.yaml, lesson-<n>.provenance.yaml, lesson-<n>.stressed.yaml, and lesson-<n>.mdx\n\n"
            "Exit codes:\n"
            "  0: Successful assembly\n"
            "  1: Assembly, stress, or render check failure\n\n"
            "Related:\n"
            "  scripts/build/fresh/assemble.py, writer contract #8431 §1, §7"
        ),
    )
    p_assemble.add_argument("level", choices=LEVELS, help="Curriculum level, e.g. 'a1', 'a2', 'b1', 'b2'")
    p_assemble.add_argument("slug", help="Module slug, e.g. 'sounds-letters-and-hello'")
    p_assemble.add_argument("--lesson", "-n", type=int, required=True, help="Lesson number (1-indexed), e.g. 1")
    p_assemble.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Directory to save state files (default: evidence/<level>/_state/<slug>/)",
    )
    p_assemble.add_argument(
        "--site-dir",
        type=Path,
        default=None,
        help="Target site directory for MDX output (default: site/src/content/docs/<level>/<slug>/)",
    )
    p_assemble.add_argument(
        "--astro-build",
        action="store_true",
        default=False,
        help="Run astro build gate in check 11 if Astro is installed",
    )
    p_assemble.add_argument(
        "--repo-root",
        type=Path,
        default=None,
        help="Repository root directory (default: auto-detected, or $LEARN_UKRAINIAN_REPO_ROOT / $REPO_ROOT)",
    )

    p_build = subparsers.add_parser(
        "build",
        help="Build one lesson or an ordered fresh module through check 12",
        description=(
            "Build one lesson or every module lesson through review attempt manifests.\n"
            "Use with locked evidence; supply a writer seat when a draft needs writing."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  .venv/bin/python -m scripts.build.fresh build a1 sounds-letters-and-hello --lesson 1\n"
            "  .venv/bin/python -m scripts.build.fresh build a1 sounds-letters-and-hello --lesson 2 --adapt --writer-seat codex:gpt-6.2-sol\n"
            "  .venv/bin/python -m scripts.build.fresh build a1 things-have-gender --lesson 1 --output-dir \"$LU_TASK_SCRATCH/sol-1\"\n\n"
            "Outputs:\n"
            "  Prints a JSON gate report; writes lesson-<n>.gates.yaml and other lesson state files under evidence/<level>/_state/<slug>/.\n"
            "  --output-dir reads the draft saved by write and runs checks 1–11 once, storing the results in scratch.\n"
            "  Scratch check 11 reports MDX compilation and island checks for that page only.\n"
            "  Use evidence/<level>/_state/<slug>/canary/<campaign>/<id> under the curriculum tree\n"
            "  and inside LU_TASK_SCRATCH to also write a canary review manifest. Pages go in its site/ directory.\n"
            "  --module also refuses completion (exit 1, stderr) when module-verdict.yaml already exists and\n"
            "  disagrees with a fresh recomputation (scripts.review.fixloop.module_verdict_problems): the gate\n"
            "  that keeps a stale APPROVE from reaching the content PR (#8774 r5).\n\n"
            "Exit codes:\n"
            "  0: All checks passed\n"
            "  1: A check failed, an input could not be loaded, or (--module) the module verdict on disk is stale\n\n"
            "Related:\n"
            "  scripts/build/fresh/runner.py, fresh lesson build issue #8397; scripts/review/fixloop.py verdict --check"
        ),
    )
    p_build.add_argument("level", choices=LEVELS, help="Curriculum level, e.g. 'a1', 'a2', 'b1', 'b2'")
    p_build.add_argument("slug", help="Module slug, e.g. 'sounds-letters-and-hello'")
    target = p_build.add_mutually_exclusive_group(required=True)
    target.add_argument("--lesson", "-n", type=int, help="Lesson number (1-indexed), e.g. 1")
    target.add_argument("--module", action="store_true", help="Build every lesson in order, recap last")
    p_build.add_argument(
        "--adapt",
        action="store_true",
        help="Adapt one A1 lesson with the locked selection under curriculum/l2-uk-en/evidence/a1/_state/<slug>/lesson-<n>.adapt.json",
    )
    p_build.add_argument(
        "--output-dir", type=Path,
        help=(
            "State directory of a saved canary draft inside LU_TASK_SCRATCH, e.g. sol-1. "
            "Use with --lesson. Default: canonical lesson state."
        ),
    )
    p_build.add_argument(
        "--site-dir", type=Path,
        help=(
            "Directory for rendered canary pages inside LU_TASK_SCRATCH, e.g. sol-1/pages. "
            "Requires --output-dir and defaults to its site subdirectory."
        ),
    )
    p_build.add_argument("--writer-seat", help="Explicit agent:model seat when a draft needs writing")
    p_build.add_argument(
        "--writer-effort",
        choices=WRITER_EFFORTS,
        default=None,
        help="Writer reasoning effort (e.g. medium; default: retain the seat's configured effort)",
    )
    p_build.add_argument("--codex-account", choices=CODEX_ACCOUNTS, default=None, help=CODEX_ACCOUNT_HELP)
    p_build.add_argument(
        "--question-seat",
        default=None,
        help=(
            "Explicit agent:model seat for open questions (e.g. codex:gpt-6.2-sol; no default). "
            "If absent when the lesson has open questions, stops with question_seat_required"
        ),
    )
    p_build.add_argument(
        "--repo-root",
        type=Path,
        default=None,
        help="Repository root directory (default: auto-detected, or $LEARN_UKRAINIAN_REPO_ROOT / $REPO_ROOT)",
    )

    p_publish = subparsers.add_parser(
        "publish",
        help="Render reviewed lesson routes for a module with a current APPROVE verdict",
        description=(
            "Render reviewed visibility metadata for every lesson in an approved module.\n"
            "Run after recording the module verdict, before opening the content PR."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  .venv/bin/python -m scripts.build.fresh publish a1 sounds-letters-and-hello\n\n"
            "Outputs:\n"
            "  Updates the module's generated MDX files, preserving the lesson content, and lists the routes as JSON.\n\n"
            "Exit codes:\n"
            "  0: All module lessons are rendered as reviewed.\n"
            "  1: The verdict or lesson files could not be verified, or the write failed.\n\n"
            "Related:\n"
            "  scripts.review.fixloop verdict --check, fresh-build build program step 9, issue #13790"
        ),
    )
    p_publish.add_argument("level", choices=LEVELS, help="Fresh-build level, such as a1")
    p_publish.add_argument("slug", help="Module slug, such as sounds-letters-and-hello")
    p_publish.add_argument(
        "--repo-root",
        type=Path,
        default=None,
        help="Repository root directory (default: auto-detected, or LEARN_UKRAINIAN_REPO_ROOT / REPO_ROOT)",
    )

    for name in ("requires-questions", "requires-record"):
        example = f"  .venv/bin/python -m scripts.build.fresh.cli {name} a1 sounds-letters-and-hello --lesson 1"
        if name == "requires-record":
            example += " --answers ./answers.yaml --seat claude@sonnet --family anthropic --writer-seat codex@sol --writer-family openai"
        p_requires = subparsers.add_parser(
            name,
            help="Prepare or record A1 form-item language confirmation",
            description=(
                "Prepare source-backed A1 form-item confirmation.\n"
                "Use after a draft has reached the resolution-receipt step."
            ),
            formatter_class=argparse.RawDescriptionHelpFormatter,
            epilog=(
                "Examples:\n"
                f"{example}\n\n"
                "Outputs:\n"
                "  Questions and seat prompt, or a locked requirement receipt, in the lesson state directory.\n\n"
                "Exit codes:\n"
                "  0: Wrote the requested document\n"
                "  1: Input, answer, or provenance validation failed\n\n"
                "Related:\n"
                "  scripts/build/fresh/prompts/requires-confirm.md.j2; issue #9019"
            ),
        )
        p_requires.add_argument("level", choices=["a1"], help="A1 curriculum level")
        p_requires.add_argument("slug", help="Module slug")
        p_requires.add_argument("--lesson", "-n", type=int, required=True, help="Lesson number (1-indexed)")
        p_requires.add_argument("--repo-root", type=Path, default=None, help="Repository root for lesson files")
        if name == "requires-record":
            p_requires.add_argument("--answers", type=Path, required=True, help="Language seat's YAML answers file")
            p_requires.add_argument("--seat", required=True, help="Language reviewer seat identity")
            p_requires.add_argument("--family", required=True, help="Reviewer's model family")
            p_requires.add_argument("--writer-seat", required=True, help="Author's seat identity")
            p_requires.add_argument("--writer-family", required=True, help="Author's model family")

    p_closure = subparsers.add_parser(
        "closure",
        help="Recompute stale lesson manifest dependencies",
        description=(
            "Recompute module dependency closure from immutable lesson manifests.\n"
            "Use after building lessons to find stale upstream dependencies before review."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  .venv/bin/python -m scripts.build.fresh closure a1 sounds-letters-and-hello\n\n"
            "Outputs:\n"
            "  Writes module.closure.yaml under evidence/<level>/_state/<slug>/.\n\n"
            "Exit codes:\n"
            "  0: Closure recomputed successfully\n"
            "  1: Input or path validation failed\n\n"
            "Related:\n"
            "  scripts/build/fresh/closure.py, fresh module build issue #8397"
        ),
    )
    p_closure.add_argument("level", choices=LEVELS, help="Curriculum level (a1, a2, b1, or b2)")
    p_closure.add_argument("slug", help="Module slug, e.g. sounds-letters-and-hello")
    p_closure.add_argument(
        "--repo-root", type=Path, default=None, help="Repository root (default: detected or LEARN_UKRAINIAN_REPO_ROOT)"
    )

    p_plan_manifest = subparsers.add_parser(
        "plan-manifest",
        help="Write the plan-review attempt manifest (runs pack-verify --strict first)",
        description=(
            "Write a schema-2 plan-review manifest: run pack-verify --strict in-process on the provisional pack,\n"
            "store its report and pin the shared context shown to the reviewer.\n"
            "Use after the pack builder wrote the provisional pack and plan-validate --provisional-pack\n"
            "--write-report passed. Refuses a missing input (naming its path — a level with no grammar\n"
            "registry needs _grammar.yaml holding []), a pack-verify result that is not a strict pass, and a\n"
            "plan-validate report that is not a provisional pass with every recorded input hash still current."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  .venv/bin/python -m scripts.curriculum.validate a1 mod-two --provisional-pack --write-report\n"
            "  .venv/bin/python -m scripts.build.fresh.cli plan-manifest a1 mod-two\n\n"
            "Outputs:\n"
            "  Under curriculum/l2-uk-en/evidence/<level>/_state/<slug>/: pack-verify.report.json,\n"
            "  plan-review.manifest.yaml, plan-review.manifest.sha256, manifests/plan/<sha>.yaml, and\n"
            "  plan-review.shared-context.<sha>.yaml with a lock sidecar.\n"
            "  Prints {manifest_sha256, manifest} as JSON. A refusal removes the current manifest pointer.\n\n"
            "Exit codes:\n"
            "  0: Manifest written (a rerun with unchanged inputs writes identical bytes)\n"
            "  1: Refused (a code and the paths at fault are printed to stderr as JSON)\n\n"
            "Related:\n"
            "  docs/epics/fresh-build-review-contracts.md (review attempt manifest), scripts/build/fresh/plan_manifest.py,\n"
            "  schemas/plan-review-manifest-v2.schema.json, issues #8397 #8430 #13691"
        ),
    )
    p_plan_promote = subparsers.add_parser(
        "plan-promote",
        help="Promote the reviewed provisional pack hash into the plan (transactional)",
        description=(
            "After an APPROVE plan review, set the plan's evidence_ref.sha256 to the reviewed provisional pack's.\n"
            "Use once, after scripts.review.record has recorded the review (plan-review.yaml is its projection).\n"
            "Refuses (review_unbound, naming what is missing) unless plan-review.yaml projects an accepted attempt\n"
            "of the host's findings database whose done, full-access dispatch record, saved result, saved return\n"
            "and Sources receipt ledger all bind to it; review_state_unavailable when this host has no database.\n"
            "Refuses unless the review approved the current manifest and every manifest input (plan, locks, arc,\n"
            "decisions, scope, grammar, both reports) and the planned learner state are unchanged; the promoted\n"
            "bytes (only evidence_ref.sha256 differs) must pass the full strict validation in memory before\n"
            "anything is written."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  .venv/bin/python -m scripts.build.fresh.cli plan-promote a1 mod-two\n\n"
            "Outputs:\n"
            "  Publishes, atomically and in this order, plan-reviewed.<reviewed_sha>.yaml and plan-promotion.yaml\n"
            "  under evidence/<level>/_state/<slug>/, then the promoted plan; a failed write undoes the earlier ones.\n"
            "  Prints the receipt as JSON; a second run reports already_promoted.\n\n"
            "Exit codes:\n"
            "  0: Promoted (or already promoted)\n"
            "  1: Refused, nothing written (inputs_changed_since_review names each changed path)\n\n"
            "Related:\n"
            "  docs/epics/fresh-build-review-contracts.md (Contract 1, Timing), scripts/build/fresh/plan_promote.py,\n"
            "  scripts/build/fresh/review_binding.py, issues #8397 #8430 #12114"
        ),
    )
    p_plan_status = subparsers.add_parser(
        "plan-review-status",
        help="Report whether the plan review of record still describes the tree",
        description=(
            "Report the state of the plan review of record: unreviewed, not_approved, reviewed_pending_promotion,\n"
            "reviewed_promoted or stale (every changed path named). Downstream steps and the landing call this.\n"
            "After promotion the only allowed difference from the reviewed manifest is the plan's\n"
            "evidence_ref.sha256, proven by the promotion receipt; any other change is stale."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  .venv/bin/python -m scripts.build.fresh.cli plan-review-status a1 mod-two\n"
            "  .venv/bin/python -m scripts.build.fresh.cli plan-review-status a1 mod-two --require-promoted\n\n"
            "Outputs:\n"
            "  One JSON object on stdout: state, manifest_sha256, attempt_id, and stale {path: why}. Read-only.\n\n"
            "Exit codes:\n"
            "  0: reviewed_promoted (and reviewed_pending_promotion unless --require-promoted)\n"
            "  1: any other state\n\n"
            "Related:\n"
            "  scripts/build/fresh/plan_manifest.py (plan_review_freshness), issues #8397 #8430"
        ),
    )
    for sub in (p_plan_manifest, p_plan_promote, p_plan_status):
        sub.add_argument("level", choices=LEVELS, help="Curriculum level (a1, a2, b1, or b2)")
        sub.add_argument("slug", help="Module slug, e.g. sounds-letters-and-hello")
        sub.add_argument(
            "--repo-root",
            type=Path,
            default=None,
            help="Repository root (default: detected or LEARN_UKRAINIAN_REPO_ROOT)",
        )
    p_plan_status.add_argument(
        "--require-promoted",
        action="store_true",
        help="Exit 1 unless the plan is promoted (a pending promotion is not enough)",
    )

    return parser


def _load_lesson_data(
    level: str,
    slug: str,
    lesson_n: int,
    *,
    repo_root: Path | None = None,
    plans_dir: Path | None = None,
    evidence_dir: Path | None = None,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], dict[str, Any], dict[str, Path]]:
    """Helper to resolve paths and load plan, pack, and word store with lock integrity (#8431, Findings 1, 3, 12).

    Fails closed if plan, pack, or word store is missing or lock disagrees.
    """
    root = repo_root if repo_root is not None else _resolve_repo_root()
    paths = lesson_lock.resolve_paths(
        level,
        slug,
        plans_dir=plans_dir,
        evidence_dir=evidence_dir,
        repo_root=root,
    )
    paths["plan"] = checked_existing_path(root, paths["plan"], "curriculum/l2-uk-en/lesson-plans")
    plan_dict = load_plan(paths["plan"])
    plan_root = Path("curriculum/l2-uk-en/lesson-plans")
    evidence_root = Path("curriculum/l2-uk-en/evidence")
    for name in ("plan", "pack", "words", "registry", "lock", "state_dir"):
        allowed = plan_root if name == "plan" else evidence_root
        paths[name] = checked_existing_path(root, paths[name], allowed)
    for name in ("pack", "words", "registry"):
        checked_existing_path(root, Path(f"{paths[name]}.lock"), evidence_root)
    checked_existing_path(root, Path(f"{paths['lock']}.lock"), evidence_root)

    # Plan was loaded before checking any evidence input.

    lesson_entry = next((l for l in plan_dict.get("lessons", []) if l.get("n") == lesson_n), None)
    if lesson_entry is None:
        raise ValueError(f"Lesson {lesson_n} not found in plan {paths['plan']}")

    # 2. Load pack with lock verification (Finding 3)
    if not paths["pack"].is_file():
        raise FileNotFoundError(f"Pack file not found: {paths['pack']}")
    lock.require(paths["pack"])
    pack_dict = yaml.safe_load(paths["pack"].read_text(encoding="utf-8"))

    # 3. Load word store with lock verification (Finding 3)
    if not paths["words"].is_file():
        raise FileNotFoundError(f"Word store not found: {paths['words']}")
    lock.require(paths["words"])
    words_dict = yaml.safe_load(paths["words"].read_text(encoding="utf-8"))

    # 4. Check per-lesson lock if present (Finding 3)
    if paths["lock"].is_file():
        ok, diff = lesson_lock.check_lesson_lock(
            level,
            slug,
            plans_dir=plans_dir,
            evidence_dir=evidence_dir,
            repo_root=root,
        )
        if not ok:
            raise ValueError(f"Per-lesson lock mismatch for {level}/{slug}: {diff}")

    return plan_dict, lesson_entry, pack_dict, words_dict, paths


def _load_cited_records(
    lesson_entry: dict[str, Any],
    pack_dict: dict[str, Any],
    words_dict: dict[str, Any],
) -> dict[str, Any]:
    """Resolve cited record IDs from the locked pack and word store (#8431 §1, Finding 1)."""
    cited_ids = extract_plan_citations(lesson_entry)

    # Index pack records
    pack_records: dict[str, dict[str, Any]] = {}
    for list_name in pack_module.PACK_RECORD_LISTS:
        for rec in pack_dict.get(list_name) or []:
            if isinstance(rec, dict) and "id" in rec:
                pack_records[rec["id"]] = rec

    # Index word records
    word_records: dict[str, dict[str, Any]] = {}
    for rec in words_dict.get("words") or []:
        if isinstance(rec, dict) and "id" in rec:
            word_records[rec["id"]] = rec

    cited_records: dict[str, Any] = {}
    for cid in sorted(cited_ids):
        if cid in word_records:
            cited_records[cid] = word_records[cid]
        elif cid in pack_records:
            cited_records[cid] = pack_records[cid]

    return cited_records


def _compute_input_hashes(
    paths: dict[str, Path],
    lesson_n: int,
    p_state: PlannedState,
) -> dict[str, str]:
    """Compute the five real, non-zero input hashes from files and locks (#8431 §1, Finding 1)."""
    plan_sha256 = hashlib.sha256(paths["plan"].read_bytes()).hexdigest()
    pack_lock = hashlib.sha256(paths["pack"].read_bytes()).hexdigest()
    words_lock = hashlib.sha256(paths["words"].read_bytes()).hexdigest()

    lesson_lock_entry_sha256: str | None = None
    if paths["lock"].is_file():
        lock_doc = yaml.safe_load(paths["lock"].read_text(encoding="utf-8"))
        if isinstance(lock_doc, dict):
            for entry in lock_doc.get("lessons", []):
                if entry.get("n") == lesson_n:
                    entry_sha = entry.get("entry_sha256")
                    if entry_sha and entry_sha != "0" * 64:
                        lesson_lock_entry_sha256 = entry_sha
                    break

    if not lesson_lock_entry_sha256:
        raise ValueError(
            f"Lesson lock entry sha256 missing for lesson {lesson_n} in {paths.get('lock')}; "
            "missing lesson lock is a preflight gap."
        )

    return {
        "plan_sha256": plan_sha256,
        "pack_lock": pack_lock,
        "words_lock": words_lock,
        "lesson_lock_entry_sha256": lesson_lock_entry_sha256,
        # The one learner-state identity the manifest records and the reviewer recomputes (#9182).
        "learner_state_sha256": learner_state_sha256(p_state),
    }


def _load_recap_built_lessons(
    state_dir: Path,
    level: str,
    slug: str,
    lesson_n: int,
    repo_root: Path,
) -> list[dict[str, Any]]:
    """Load built lessons 1..N-1 from real files; fail closed and name missing built lesson (#8431, Finding 1)."""
    built: list[dict[str, Any]] = []
    module_state_dir = checked_existing_path(repo_root, state_dir / slug, "curriculum/l2-uk-en/evidence")

    for prior_n in range(1, lesson_n):
        found = checked_path(
            repo_root, Path("site/src/content/docs") / level / slug / f"{prior_n}.mdx", "site/src/content/docs"
        )
        gates = checked_existing_path(
            repo_root, module_state_dir / f"lesson-{prior_n}.gates.yaml", "curriculum/l2-uk-en/evidence"
        )
        manifest = checked_existing_path(
            repo_root, module_state_dir / f"lesson-{prior_n}.manifest.yaml", "curriculum/l2-uk-en/evidence"
        )
        sidecar = checked_existing_path(
            repo_root, module_state_dir / f"lesson-{prior_n}.manifest.sha256", "curriculum/l2-uk-en/evidence"
        )
        try:
            gate_doc = yaml.safe_load(gates.read_text(encoding="utf-8")) if gates.is_file() else None
            manifest_doc = yaml.safe_load(manifest.read_text(encoding="utf-8")) if manifest.is_file() else None
        except (OSError, UnicodeError, yaml.YAMLError) as err:
            raise ValueError(f"recap_inputs_not_built: lesson {prior_n}: {err}") from err
        if (
            not found.is_file()
            or not gates.is_file()
            or not manifest.is_file()
            or not sidecar.is_file()
            or not isinstance(gate_doc, dict)
            or gate_doc.get("passed") is not True
            or hashlib.sha256(manifest.read_bytes()).hexdigest() != sidecar.read_text(encoding="ascii").strip()
            or not isinstance(manifest_doc, dict)
            or not isinstance(manifest_doc.get("inputs"), dict)
            or not isinstance(manifest_doc["inputs"].get("lesson"), dict)
            or manifest_doc["inputs"]["lesson"].get("sha256") != hashlib.sha256(found.read_bytes()).hexdigest()
        ):
            raise ValueError(f"recap_inputs_not_built: lesson {prior_n}: {found}")
        text = found.read_text(encoding="utf-8")
        built.append(
            {
                "n": prior_n,
                "title": f"Lesson {prior_n}",
                "content": text,
                "sha256": hashlib.sha256(found.read_bytes()).hexdigest(),
            }
        )

    return built


def _stale_module_verdict_problems(level: str, slug: str, *, repo_root: Path) -> list[str]:
    """Problems from ``scripts.review.fixloop.module_verdict_problems``, when a module verdict already exists.

    A module that has never been reviewed has no ``module-verdict.yaml`` yet; that is not staleness,
    so this reports nothing for it. Once the file exists, this is the gate a module build re-runs
    before it lands: a later database write (a review failure, a settle outcome, an operator decision)
    that superseded the state the file was computed from must fail here, before a stale ``APPROVE``
    can reach the content PR that ``build_arc_landing.py`` reads it from directly (#8774 r5).
    """
    from lu_machinery.review import findings_db

    from scripts.review import fixloop

    directory = fixloop.state_dir(repo_root, level, slug)
    if not (directory / fixloop.MODULE_VERDICT_NAME).is_file():
        return []
    conn = findings_db.connect(findings_db.db_path(level, repo_root))
    try:
        return fixloop.module_verdict_problems(conn, level, slug, root=repo_root, params=findings_db.load_parameters())
    finally:
        conn.close()


def _publish_module(level: str, slug: str, *, repo_root: Path) -> list[str]:
    from lu_machinery.lib.readonly_sqlite import SQLiteConnection
    from lu_machinery.review import findings_db

    from scripts.review import fixloop

    state_dir = fixloop.state_dir(repo_root, level, slug)
    verdict_path = state_dir / fixloop.MODULE_VERDICT_NAME
    if not verdict_path.is_file():
        raise ValueError(f"module_verdict_missing: {verdict_path.name}")
    db = findings_db.db_path(level, repo_root)
    if not db.is_file():
        raise ValueError("module_verdict_database_missing: cannot verify the recorded verdict")

    with closing(findings_db.connect(db)) as conn, findings_db.transaction(conn):
        problems = fixloop.module_verdict_problems(
            cast(SQLiteConnection, conn), level, slug, root=repo_root, params=findings_db.load_parameters()
        )
        if problems:
            raise ValueError("module_verdict_stale: " + "; ".join(problems))
        verdict = yaml.safe_load(verdict_path.read_bytes())
        if verdict["verdict"] != "APPROVE":
            codes = ", ".join(hold["code"] for hold in verdict["holds"])
            raise ValueError(f"module_verdict_not_approved: {verdict['verdict']} ({codes})")

        pages = {}
        # Prepare the whole module before exposing any route. The pinned draft
        # also lets a retry recognize an already written, identical projection.
        for lesson in fixloop.plan_lessons(repo_root, level, slug):
            n = lesson["n"]
            relative = Path("site/src/content/docs") / level / slug / f"{n}.mdx"
            page = checked_existing_path(repo_root, repo_root / relative, "site/src/content/docs")
            if page != repo_root / relative:
                raise ValueError(f"lesson_route_not_canonical: {relative}")
            manifest = yaml.safe_load((state_dir / f"lesson-{n}.manifest.yaml").read_bytes())
            pin = manifest["inputs"]["lesson"]
            before = page.read_bytes()
            draft = render_lesson_status(before, reviewed=False) or before
            if pin != {"path": relative.as_posix(), "sha256": hashlib.sha256(draft).hexdigest()}:
                raise ValueError(f"lesson_route_not_reviewed: {relative}")
            reviewed = render_lesson_status(draft, reviewed=True)
            if reviewed is None:
                raise ValueError(f"lesson_route_not_fresh_draft: {relative}")
            header = yaml.safe_load(reviewed.split(b"\n---\n", 1)[0][4:])
            if not isinstance(header, dict) or header.get("build_status") != "reviewed" or "draft" in header:
                raise ValueError(f"lesson_route_invalid_visibility: {relative}")
            pages[page] = (before, reviewed)

        if any(page.read_bytes() != before for page, (before, _) in pages.items()):
            raise ValueError("lesson_route_changed: rerun verdict verification before publishing")
        for page, (before, reviewed) in pages.items():
            if before != reviewed:
                lock.atomic_write(page, reviewed)

    return [page.relative_to(repo_root).as_posix() for page in pages]


def _run_publish_command(args: argparse.Namespace, repo_root: Path) -> int:
    from lu_machinery.review.findings_db import FindingsDbError

    from scripts.review.fixloop import FixLoopError

    try:
        pages = _publish_module(args.level, args.slug, repo_root=repo_root)
    except (
        OSError, sqlite3.Error, yaml.YAMLError, ValueError, KeyError, TypeError, PlanError, FindingsDbError, FixLoopError
    ) as err:
        print(public_diagnostic(str(err), repo_root), file=sys.stderr)
        return 1
    print(json.dumps({"build_status": "reviewed", "pages": pages}, sort_keys=True))
    return 0


def _run_plan_review_command(args: argparse.Namespace, repo_root: Path) -> int:
    """plan-manifest, plan-promote and plan-review-status: JSON on stdout, refusals as JSON on stderr."""
    from scripts.build.fresh import plan_manifest, plan_promote

    try:
        if args.command == "plan-manifest":
            manifest, digest = plan_manifest.write_plan_manifest(args.level, args.slug, repo_root=repo_root)
            print(json.dumps({"manifest_sha256": digest, "manifest": manifest}, ensure_ascii=False, sort_keys=True))
            return 0
        if args.command == "plan-promote":
            receipt = plan_promote.promote_plan(args.level, args.slug, repo_root=repo_root)
            print(json.dumps(receipt, ensure_ascii=False, sort_keys=True))
            return 0
        status = plan_manifest.plan_review_status(args.level, args.slug, repo_root=repo_root)
        print(json.dumps(status, ensure_ascii=False, sort_keys=True))
        reviewed = {"reviewed_promoted"}
        if not args.require_promoted:
            reviewed.add("reviewed_pending_promotion")
        return 0 if status["state"] in reviewed else 1
    except plan_manifest.PlanReviewError as err:
        refusal = {"code": err.code, "reason": err.message, "paths": err.paths, "layer": "driver"}
        print(json.dumps(refusal, ensure_ascii=False, sort_keys=True), file=sys.stderr)
        return 1
    except (OSError, ValueError) as err:
        print(json.dumps({"reason": str(err), "layer": "driver"}, ensure_ascii=False), file=sys.stderr)
        return 1


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    repo_root = _resolve_repo_root(args)
    scratch_options: set[str] = set()
    external_scratch_options: set[str] = set()
    canary_dir = None
    if args.command == "write":
        if args.prompt_file is not None or args.task_namespace is not None:
            if not all((args.prompt_file, args.task_namespace, args.model, args.output_dir)):
                parser.error("canary write requires --prompt-file, --task-namespace, --model and --output-dir")
            if len(args.task_namespace) > 32 or not SLUG_RE.fullmatch(args.task_namespace):
                parser.error("--task-namespace must be a 1–32 character lowercase slug")
            scratch_options.update(("prompt_file", "output_dir"))
            external_scratch_options.add("fake_seat")
        if args.model is not None and not args.model.strip():
            parser.error("--model must name a model")
    elif args.command == "build":
        if args.adapt and (args.level != "a1" or args.module or args.output_dir is not None):
            parser.error("--adapt requires a1 --lesson with canonical lesson state")
        if args.site_dir is not None and args.output_dir is None:
            parser.error("--site-dir requires --output-dir")
        if args.output_dir is not None:
            if args.module or args.writer_seat is not None or args.writer_effort is not None:
                parser.error("--output-dir requires --lesson and an existing draft from write")
            scratch_options.update(("output_dir", "site_dir"))
    elif args.command == "render-prompt":
        if args.output is not None and args.output.suffix == ".sha256":
            parser.error("--output must name the prompt file rather than its .sha256 sidecar")
        external_scratch_options.add("output")
    if getattr(args, "codex_account", None) is not None:
        writer = args.writer if args.command == "write" else (args.writer_seat or "").partition(":")[0]
        if writer != "codex":
            parser.error("--codex-account requires a codex writer")
        if args.command == "write" and args.fake_seat is not None:
            parser.error("--fake-seat never uses a Codex account; drop --codex-account or --fake-seat")

    try:
        validate_module(args.level, args.slug)
        if args.command == "build" and args.output_dir is not None:
            canary_dir = canary_state_dir(repo_root, args.level, args.slug, repo_root / args.output_dir)
            if canary_dir is not None:
                args.site_dir = repo_root / args.site_dir if args.site_dir is not None else canary_dir / "site"
                if args.site_dir != canary_dir / "site":
                    raise ValueError("canary_path_invalid: --site-dir must be the draft's site subdirectory")
        plan_root = Path("curriculum/l2-uk-en/lesson-plans")
        evidence_root = Path("curriculum/l2-uk-en/evidence")
        plan = plan_root / args.level / f"{args.slug}.yaml"
        evidence = evidence_root / args.level
        pack = evidence / f"{args.slug}.yaml"
        words = evidence / "_words.yaml"
        registry = evidence / "_words.registry.yaml"
        state = evidence / "_state" / args.slug
        for rel, allowed in (
            (plan_root / args.level, plan_root),
            (plan, plan_root),
            (evidence, evidence_root),
            (pack, evidence_root),
            (words, evidence_root),
            (registry, evidence_root),
            (state, evidence_root),
            (state / "lessons.lock.yaml", evidence_root),
            (state / "lessons.lock.yaml.lock", evidence_root),
            *[(Path(f"{item}.lock"), evidence_root) for item in (pack, words, registry)],
        ):
            checked_path(repo_root, rel, allowed)
        checked_path(repo_root, "docs/style-cards", "docs/style-cards")
        checked_path(repo_root, Path("site/src/content/docs") / args.level / args.slug, "site/src/content/docs")
        for option in ("output", "output_dir", "site_dir", "gap_report", "fake_seat", "answers", "prompt_file"):
            value = getattr(args, option, None)
            if value is not None:
                path = repo_root / value
                scratch = option in scratch_options or (
                    option in external_scratch_options and not path.is_relative_to(repo_root)
                )
                checked = (
                    checked_scratch_path(repo_root, path, canary_dir=canary_dir)
                    if scratch else checked_existing_path(repo_root, path, ".")
                )
                setattr(args, option, checked)
        if args.command == "assemble":
            checked_path(repo_root, state / f"lesson-{args.lesson}.draft.yaml", evidence_root)
        if args.command in {"render-prompt", "preflight", "write", "assemble", "build", "plan-manifest", "plan-promote"}:
            load_plan(checked_existing_path(repo_root, repo_root / plan, plan_root))
    except (ValueError, PlanError) as err:
        print(f"{err}", file=sys.stderr)
        return 1
    cards_dir = (repo_root / "docs" / "style-cards") if (repo_root / "docs" / "style-cards").is_dir() else None

    if args.command in {"requires-questions", "requires-record"}:
        from scripts.build.fresh import requires_confirm
        from scripts.curriculum.resolver import receipts
        from scripts.curriculum.resolver.inputs import ResolverError

        try:
            _, lesson_entry, _, _, paths = _load_lesson_data(args.level, args.slug, args.lesson, repo_root=repo_root)
            state_dir = checked_existing_path(repo_root, paths["state_dir"] / args.slug, "curriculum/l2-uk-en/evidence")
            draft_path = checked_existing_path(
                repo_root, state_dir / f"lesson-{args.lesson}.draft.yaml", "curriculum/l2-uk-en/evidence"
            )
            resolution_path = checked_existing_path(
                repo_root, state_dir / f"lesson-{args.lesson}.resolutions.yaml", "curriculum/l2-uk-en/evidence"
            )
            draft = yaml.safe_load(draft_path.read_text(encoding="utf-8"))
            resolution = receipts.check_receipts(resolution_path)
            identity = {"level": args.level, "slug": args.slug, "n": args.lesson}
            if resolution["lesson"] != identity:
                raise ValueError("resolution receipt belongs to another lesson")
            batch = requires_confirm.questions_from_draft(
                draft,
                {"lesson": identity, "activities": lesson_entry.get("activities") or []},
                receipts.requirement_inputs(resolution["inputs"], draft),
            )
            questions_path = state_dir / f"lesson-{args.lesson}.requires-questions.yaml"
            if args.command == "requires-questions":
                requires_confirm.write_questions(state_dir, args.lesson, batch)
                print(
                    json.dumps({"questions": str(questions_path), "count": len(batch["questions"])}, ensure_ascii=False)
                )
            else:
                lock.require(questions_path)
                recorded = yaml.safe_load(questions_path.read_text(encoding="utf-8"))

                def question_identity(question: dict[str, Any]) -> tuple[Any, ...]:
                    return (
                        question["activity"],
                        question["item"],
                        question["key_index"],
                        question["requires"],
                        question["payload_sha256"],
                        receipts.canonical_text(question["sentence"]),
                        tuple(receipts.canonical_text(option) for option in question["options"]),
                    )

                if (
                    recorded["lesson"] != batch["lesson"]
                    or recorded["inputs"] != batch["inputs"]
                    or [question_identity(q) for q in recorded["questions"]]
                    != [question_identity(q) for q in batch["questions"]]
                ):
                    raise ValueError("requires questions are stale for this draft or resolution receipt")
                answers = requires_confirm.read_answers(args.answers)
                doc = requires_confirm.record_answers(
                    recorded,
                    answers,
                    seat=args.seat,
                    family=args.family,
                    writer_seat=args.writer_seat,
                    writer_family=args.writer_family,
                    state_dir=state_dir,
                )
                receipt_path = receipts.requirement_receipt_path(state_dir, args.lesson)
                receipts.write_requirement_receipts(receipt_path, doc)
                print(json.dumps({"receipt": str(receipt_path), "items": len(doc["items"])}, ensure_ascii=False))
            return 0
        except (OSError, ValueError, KeyError, TypeError, ResolverError, yaml.YAMLError) as err:
            print(f"{err}", file=sys.stderr)
            return 1

    if args.command == "build":
        from scripts.build.fresh.module import build_module, check_draft

        try:
            if args.output_dir is not None:
                report = check_draft(
                    args.level,
                    args.slug,
                    args.lesson,
                    repo_root=repo_root,
                    state_dir=args.output_dir,
                    site_dir=args.site_dir or checked_scratch_path(repo_root, args.output_dir / "site"),
                    question_seat=args.question_seat,
                )
                print(json.dumps(report, ensure_ascii=False, sort_keys=True))
                return 0 if report["passed"] and not report.get("awaiting_requires_confirmation") else 1

            writer_options = {}
            account = {} if args.codex_account is None else {"codex_account": args.codex_account}
            if args.adapt:
                writer_options["writer_dispatch"] = partial(
                    dispatch_writer,
                    effort=args.writer_effort,
                    delegate_script=REPO_ROOT / "scripts/dispatch.py",
                    **account,
                )
            elif args.writer_effort is not None or account:
                writer_options["writer_dispatch"] = partial(dispatch_writer, effort=args.writer_effort, **account)
            report = build_module(
                args.level,
                args.slug,
                repo_root=repo_root,
                lesson_n=args.lesson,
                writer_seat=args.writer_seat,
                question_seat=args.question_seat,
                **writer_options,
                adapt=args.adapt,
            )
            stopped = report["lessons"][-1] if report["lessons"] else None
            if args.lesson is not None and stopped and stopped["stopping_check"] == 0:
                print(
                    json.dumps(
                        {"check": 0, "reason": stopped["reason"], "layer": stopped["layer"]},
                        ensure_ascii=False,
                        sort_keys=True,
                    )
                )
            else:
                print(json.dumps(report, ensure_ascii=False, sort_keys=True))
            if args.module and report["complete"]:
                stale = _stale_module_verdict_problems(args.level, args.slug, repo_root=repo_root)
                for problem in stale:
                    print(f"module-verdict.yaml is stale: {problem}", file=sys.stderr)
                if stale:
                    return 1
            return 0 if report["complete"] else 1
        except (OSError, ValueError, KeyError) as err:
            print(json.dumps({"check": 1, "reason": str(err), "layer": "driver"}, ensure_ascii=False), file=sys.stderr)
            return 1

    if args.command == "publish":
        return _run_publish_command(args, repo_root)

    if args.command in {"plan-manifest", "plan-promote", "plan-review-status"}:
        return _run_plan_review_command(args, repo_root)

    if args.command == "closure":
        from scripts.build.fresh.closure import compute_closure

        try:
            plan, _, _, _, paths = _load_lesson_data(args.level, args.slug, 1, repo_root=repo_root)
            report = compute_closure(
                args.level,
                args.slug,
                list(plan["lessons"]),
                repo_root=repo_root,
                state_dir=paths["state_dir"] / args.slug,
            )
            print(json.dumps(report, ensure_ascii=False, sort_keys=True))
            return 0
        except (OSError, ValueError, KeyError) as err:
            print(json.dumps({"reason": str(err), "layer": "driver"}, ensure_ascii=False), file=sys.stderr)
            return 1

    if args.command == "render-prompt":
        plan_dict, lesson_entry, pack_dict, words_dict, paths = _load_lesson_data(
            args.level, args.slug, args.lesson, repo_root=repo_root
        )
        card_path, _, _card_sha = style_card_info(args.level, cards_dir=cards_dir)

        # Compute planned state and immersion payload
        pos = plan_dict.get("arc_ref", {}).get("position", 1)
        p_state = planned_state(
            args.level,
            pos,
            args.lesson,
            allow_missing_prior=True,
            plans_dir=paths["plan"].parent,
            evidence_dir=paths["words"].parent,
        )
        imm_payload = lesson_immersion_payload(
            args.level, pos, args.lesson, p_state, lesson_kind=lesson_entry.get("kind")
        )

        # Load real cited records from pack and word store (Finding 1)
        cited_records = _load_cited_records(lesson_entry, pack_dict, words_dict)

        # Compute real input hashes (Finding 1)
        hashes = _compute_input_hashes(paths, args.lesson, p_state)
        # What the learner-state block renders from; the check regenerates the block from the same (#9182)
        state_sources = {
            "word_store": words_dict,
            "grammar_registry": grammar_points(paths["plan"].parent / "_grammar.yaml", args.level),
        }

        is_recap = lesson_entry.get("kind") == "recap"
        if args.recap is not None and args.recap != is_recap:
            print(
                f"Error: --recap={args.recap} disagrees with plan lesson kind {lesson_entry.get('kind')!r}",
                file=sys.stderr,
            )
            return 1

        from scripts.build.fresh.a1_trial import A1TrialConfigError, load_a1_trial

        try:
            trial_settings = load_a1_trial(repo_root)
        except A1TrialConfigError as err:
            print(f"Error loading A1 trial settings: {err}", file=sys.stderr)
            return 1
        trial = trial_settings.lesson_for(args.level, args.slug, args.lesson) if trial_settings is not None else None

        if is_recap:
            # Load built lessons 1..N-1 from real files, failing closed if missing (Finding 1)
            try:
                built = _load_recap_built_lessons(paths["state_dir"], args.level, args.slug, args.lesson, repo_root)
            except (FileNotFoundError, ValueError) as err:
                print(f"Error loading recap built lessons: {err}", file=sys.stderr)
                return 1

            rendered = render_recap_prompt(
                lesson_entry,
                built_lessons=built,
                cited_records=cited_records,
                learner_state=p_state,
                immersion=imm_payload,
                level=args.level,
                slug=args.slug,
                lesson_n=args.lesson,
                style_card_path=card_path,
                plan_sha256=hashes["plan_sha256"],
                pack_lock=hashes["pack_lock"],
                words_lock=hashes["words_lock"],
                lesson_lock_entry_sha256=hashes["lesson_lock_entry_sha256"],
                learner_state_sha256=hashes["learner_state_sha256"],
                **state_sources,
                trial=trial,
            )
            check_res = check_rendered_prompt(
                rendered,
                lesson_entry,
                card_path,
                is_recap=True,
                built_lessons=built,
                learner_state=p_state,
                **state_sources,
            )
        else:
            rendered = render_lesson_prompt(
                lesson_entry,
                cited_records=cited_records,
                learner_state=p_state,
                immersion=imm_payload,
                level=args.level,
                slug=args.slug,
                lesson_n=args.lesson,
                style_card_path=card_path,
                plan_sha256=hashes["plan_sha256"],
                pack_lock=hashes["pack_lock"],
                words_lock=hashes["words_lock"],
                lesson_lock_entry_sha256=hashes["lesson_lock_entry_sha256"],
                learner_state_sha256=hashes["learner_state_sha256"],
                **state_sources,
                trial=trial,
            )
            check_res = check_rendered_prompt(
                rendered, lesson_entry, card_path, is_recap=False, learner_state=p_state, **state_sources
            )

        if not check_res.passed:
            print("Rendered-prompt check FAILED:", file=sys.stderr)
            for err in check_res.errors:
                print(f"  - {err}", file=sys.stderr)
            return 1

        prompt_sha_bytes = f"{check_res.prompt_sha256}\n".encode("ascii")
        if args.output:
            lock.atomic_write(args.output, rendered.encode("utf-8"))
            lock.atomic_write(args.output.with_suffix(".sha256"), prompt_sha_bytes)
            print(f"Rendered prompt written to {args.output} (sha256: {check_res.prompt_sha256})")
        else:
            sha_file = paths["state_dir"] / args.slug / f"lesson-{args.lesson}.prompt.sha256"
            lock.atomic_write(sha_file, prompt_sha_bytes)
            print(rendered)
            print(f"# prompt sha256: {check_res.prompt_sha256}", file=sys.stderr)

        return 0

    elif args.command == "preflight":
        plan_dict, lesson_entry, pack_dict, words_dict, paths = _load_lesson_data(
            args.level, args.slug, args.lesson, repo_root=repo_root
        )
        pos = plan_dict.get("arc_ref", {}).get("position", 1)
        p_state = planned_state(
            args.level,
            pos,
            args.lesson,
            allow_missing_prior=True,
            plans_dir=paths["plan"].parent,
            evidence_dir=paths["words"].parent,
        )

        res = preflight_lesson(
            lesson_entry,
            pack=pack_dict,
            word_store=words_dict,
            gap_report_path=args.gap_report,
            pack_path=paths["pack"],
            words_path=paths["words"],
            level=args.level,
            slug=args.slug,
            learner_state=p_state,
            repo_root=repo_root,
            plans_dir=paths["plan"].parent,
            evidence_dir=paths["words"].parent,
        )

        print(f"Preflight status: {res.status}")
        print(f"Homographs detected: {res.homograph_count}")
        if res.gaps:
            print(f"Gaps found ({len(res.gaps)}):")
            for g in res.gaps:
                print(f"  [{g.step}] need: {g.need} — {g.detail}")
            return 1

        return 0

    elif args.command == "write":
        plan_dict, lesson_entry, pack_dict, words_dict, paths = _load_lesson_data(
            args.level, args.slug, args.lesson, repo_root=repo_root
        )
        card_path, _, card_sha = style_card_info(args.level, cards_dir=cards_dir)
        pos = plan_dict.get("arc_ref", {}).get("position", 1)
        p_state = planned_state(
            args.level,
            pos,
            args.lesson,
            allow_missing_prior=True,
            plans_dir=paths["plan"].parent,
            evidence_dir=paths["words"].parent,
        )
        out_dir = args.output_dir or (paths["state_dir"] / args.slug)
        out_dir.mkdir(parents=True, exist_ok=True)
        gap_report_file = out_dir / f"lesson-{args.lesson}.gaps.yaml"

        # 1. Run preflight first with gap report destination (#8431 §4, Finding 4)
        pre_res = preflight_lesson(
            lesson_entry,
            pack=pack_dict,
            word_store=words_dict,
            pack_path=paths["pack"],
            words_path=paths["words"],
            level=args.level,
            slug=args.slug,
            gap_report_path=gap_report_file,
            learner_state=p_state,
            repo_root=repo_root,
            plans_dir=paths["plan"].parent,
            evidence_dir=paths["words"].parent,
        )

        if not pre_res.passed:
            print("Preflight FAILED with evidence gaps. NO writer call made.", file=sys.stderr)
            print(f"Gap report written atomically to {gap_report_file}", file=sys.stderr)
            for g in pre_res.gaps:
                print(f"  [{g.step}] need: {g.need} — {g.detail}", file=sys.stderr)
            return 1

        # Check plan lesson kind vs --recap
        is_recap = lesson_entry.get("kind") == "recap"
        if getattr(args, "recap", None) is not None and args.recap != is_recap:
            print(
                f"Error: --recap={args.recap} disagrees with plan lesson kind {lesson_entry.get('kind')!r}",
                file=sys.stderr,
            )
            return 1

        hashes = _compute_input_hashes(paths, args.lesson, p_state)
        grammar_registry = grammar_points(paths["plan"].parent / "_grammar.yaml", args.level)
        built = None
        if is_recap:
            try:
                built = _load_recap_built_lessons(paths["state_dir"], args.level, args.slug, args.lesson, repo_root)
            except (FileNotFoundError, ValueError) as err:
                print(f"Error loading recap built lessons: {err}", file=sys.stderr)
                return 1

        from scripts.build.fresh.a1_trial import A1TrialConfigError, load_a1_trial

        try:
            trial_settings = load_a1_trial(repo_root)
        except A1TrialConfigError as err:
            print(f"Error loading A1 trial settings: {err}", file=sys.stderr)
            return 1
        trial = trial_settings.lesson_for(args.level, args.slug, args.lesson) if trial_settings is not None else None

        if args.prompt_file is not None:
            try:
                rendered_prompt = args.prompt_file.read_bytes().decode("utf-8")
            except (OSError, UnicodeError) as err:
                print(f"frozen_prompt_unreadable: {err}", file=sys.stderr)
                return 1
            missing_hashes = [key for key, digest in hashes.items() if f'{key}: "{digest}"' not in rendered_prompt]
            if trial is not None and trial.sha256 not in rendered_prompt:
                missing_hashes.append("a1_trial_sha256")
            if missing_hashes:
                print(f"frozen_prompt_input_mismatch: {', '.join(missing_hashes)}", file=sys.stderr)
                return 1
        else:
            render = partial(render_recap_prompt, built_lessons=built) if built is not None else render_lesson_prompt
            rendered_prompt = render(
                lesson_entry,
                cited_records=_load_cited_records(lesson_entry, pack_dict, words_dict),
                learner_state=p_state,
                immersion=lesson_immersion_payload(
                    args.level, pos, args.lesson, p_state, lesson_kind=lesson_entry.get("kind")
                ),
                level=args.level,
                slug=args.slug,
                lesson_n=args.lesson,
                style_card_path=card_path,
                plan_sha256=hashes["plan_sha256"],
                pack_lock=hashes["pack_lock"],
                words_lock=hashes["words_lock"],
                lesson_lock_entry_sha256=hashes["lesson_lock_entry_sha256"],
                learner_state_sha256=hashes["learner_state_sha256"],
                word_store=words_dict,
                grammar_registry=grammar_registry,
                trial=trial,
            )

        check_res = check_rendered_prompt(
            rendered_prompt,
            lesson_entry,
            card_path,
            is_recap=is_recap,
            built_lessons=built,
            learner_state=p_state,
            word_store=words_dict,
            grammar_registry=grammar_registry,
        )
        if not check_res.passed:
            print("Rendered prompt check FAILED:", file=sys.stderr)
            for err in check_res.errors:
                print(f"  - {err}", file=sys.stderr)
            return 1

        # 3. Write prompt and prompt sha256 to state dir atomically (#8431 §1, Finding 11)
        prompt_file = out_dir / f"lesson-{args.lesson}.prompt.md"
        lock.atomic_write(prompt_file, rendered_prompt.encode("utf-8"))
        prompt_sha_file = out_dir / f"lesson-{args.lesson}.prompt.sha256"
        lock.atomic_write(prompt_sha_file, f"{check_res.prompt_sha256}\n".encode("ascii"))

        # 4. Dispatch writer with structural preflight gate (#8431 §1, §7 row 0, Finding 4)
        plan_activity_types = {
            act["id"]: act["type"] for act in (lesson_entry.get("activities") or []) if "id" in act and "type" in act
        }
        try:
            res = dispatch_writer(
                writer=args.writer,
                level=args.level,
                slug=args.slug,
                lesson_n=args.lesson,
                prompt_file=prompt_file,
                prompt_sha256=check_res.prompt_sha256,
                output_dir=out_dir,
                preflight_result=pre_res,
                attempt=args.attempt,
                plan_activity_types=plan_activity_types,
                fake_seat=args.fake_seat,
                model=args.model,
                effort=args.writer_effort,
                codex_account=args.codex_account,
                task_namespace=args.task_namespace,
                repo_root=repo_root,
                inputs=writer_inputs(hashes, card_sha, check_res.prompt_sha256),
                **({"trial": trial, "plan_lesson": lesson_entry, "pack": pack_dict} if trial is not None else {}),
            )
        except (OSError, ValueError, WriterCallError) as err:
            if args.task_namespace is None:
                raise
            print(f"writer_failed: {err}", file=sys.stderr)
            return 1

        print(f"Writer call succeeded for {args.level}/{args.slug} lesson {args.lesson} (seat: {args.writer}).")
        print(f"Draft saved to {res['draft_file']}")
        return 0

    elif args.command == "assemble":
        from scripts.build.fresh.assemble import assemble_lesson

        try:
            state = args.output_dir or (repo_root / "curriculum/l2-uk-en/evidence" / args.level / "_state" / args.slug)
            checked_existing_path(
                repo_root,
                state / f"lesson-{args.lesson}.draft.yaml",
                "." if args.output_dir else "curriculum/l2-uk-en/evidence",
            )
            checked_existing_path(
                repo_root,
                (args.site_dir or repo_root / "site/src/content/docs" / args.level / args.slug) / f"{args.lesson}.mdx",
                "." if args.site_dir else "site/src/content/docs",
            )
        except ValueError as err:
            print(f"{err}", file=sys.stderr)
            return 1
        res = assemble_lesson(
            level=args.level,
            slug=args.slug,
            lesson_n=args.lesson,
            repo_root=repo_root,
            output_dir=args.output_dir,
            site_dir=args.site_dir,
            astro_build=args.astro_build,
        )
        if not res.get("ok"):
            print("Assembly failed:", file=sys.stderr)
            blocking = res.get("blocking_tokens")
            failures = res.get("stream_failures")
            if blocking or failures:
                if res.get("message"):
                    print(f"  {res['message']}", file=sys.stderr)
                for tok in blocking or []:
                    print(f"  Blocking token: {tok}", file=sys.stderr)
                for f in failures or []:
                    print(f"  Stream failure: {f}", file=sys.stderr)
            elif "failure" in res:
                failure = res.get("failure") or {}
                print(f"  Check {failure.get('check')}: {failure.get('reason')}", file=sys.stderr)
            elif res.get("check_11", {}).get("passed") is False:
                failure = res["check_11"]
                print(f"  Check {failure['check']}: {failure['reason']}", file=sys.stderr)
            elif "message" in res:
                print(f"  {res['message']}", file=sys.stderr)
            return 1

        print(f"Assembly succeeded for {args.level}/{args.slug} lesson {args.lesson}.")
        return 0

    return 0


if __name__ == "__main__":
    sys.exit(main())
