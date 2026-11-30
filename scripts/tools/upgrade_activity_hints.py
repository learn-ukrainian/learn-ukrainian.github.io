"""Upgrade vague activity_hints to exact exercise templates using AGY.

Reads plan YAML files, identifies vague activity_hints (no Ukrainian text,
no exercise markers like ↔/→/___/{}), sends them to AGY with the full
plan context, and writes back upgraded hints with a version bump.
Core A1 plans are refused (#10171).

Usage:
    .venv/bin/python scripts/tools/upgrade_activity_hints.py a2 aspect-concept
    .venv/bin/python scripts/tools/upgrade_activity_hints.py a2 --all
    .venv/bin/python scripts/tools/upgrade_activity_hints.py a2 --all --dry-run
"""

from __future__ import annotations

import argparse
import logging
import re
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

import yaml

# Add scripts/ to path for imports
SCRIPTS_DIR = Path(__file__).resolve().parent.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

sys.path.append(str(Path(__file__).resolve().parents[2]))  # this checkout, for the bind below
import scripts  # noqa: F401  (binds the product roots for the installed release)

# isort: split
from lu_machinery.common.repo_root import project_interpreter

from batch_gemini_config import GEMINI_REVIEW_MODEL
from tools.plan_autofix import _bump_version

logger = logging.getLogger(__name__)

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
PLANS_DIR = REPO_ROOT / "curriculum" / "l2-uk-en" / "plans"

_CORE_A1_SEG_RE = re.compile(r"a1(?:-[a-z0-9-]+)?", re.IGNORECASE)
_KEBAB_RE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


class _CoreA1RefusalError(ValueError):
    """Raised when a caller targets retired core A1 input."""


def _core_a1_refusal(level: str, slug: str | None = None) -> str | None:
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    from scripts.build.v7_build import core_a1_refusal

    return core_a1_refusal(level, "all" if slug is None else slug, tool="upgrade_activity_hints")


def _require_non_a1(level: str, slug: str | None = None) -> None:
    if refusal := _core_a1_refusal(level, slug):
        raise _CoreA1RefusalError(refusal)


def _refuse_core_a1_segment(segment: str) -> str | None:
    token = segment.strip()
    if token and (_CORE_A1_SEG_RE.fullmatch(token) or _KEBAB_RE.fullmatch(token.lower())):
        return _core_a1_refusal(token)
    return None


def _refuse_core_a1_mapping(mapping: dict) -> str | None:
    for key in ("level", "module"):
        val = mapping.get(key)
        if isinstance(val, str) and (refusal := _refuse_core_a1_segment(val)):
            return refusal
    return None


def _refuse_core_a1_plan(plan_path: Path | None, plan: dict | None = None) -> str | None:
    if plan_path is not None:
        for candidate in (plan_path, plan_path.resolve()):
            is_file_like = candidate.suffix.lower() in {".yaml", ".yml"}
            dir_parts = candidate.parts[:-1] if is_file_like else candidate.parts
            try:
                rel = candidate.relative_to(REPO_ROOT)
                rel_dirs = rel.parts[:-1] if is_file_like else rel.parts
                for part in rel_dirs:
                    if refusal := _refuse_core_a1_segment(part):
                        return refusal
            except ValueError:
                pass
            for idx, part in enumerate(dir_parts[:-1]):
                if part in {"plans", "l2-uk-en"} and (refusal := _refuse_core_a1_segment(dir_parts[idx + 1])):
                    return refusal
            if dir_parts and (refusal := _refuse_core_a1_segment(dir_parts[-1])):
                return refusal
            if is_file_like and candidate.parent.name == "plans" and (refusal := _refuse_core_a1_segment(candidate.stem)):
                return refusal
    if isinstance(plan, dict):
        if refusal := _refuse_core_a1_mapping(plan):
            return refusal
        modules = plan.get("modules")
        if isinstance(modules, list):
            for item in modules:
                if isinstance(item, dict) and (refusal := _refuse_core_a1_mapping(item)):
                    return refusal
    return None

# Markers that indicate a hint is already specific (has real Ukrainian content)
_SPECIFICITY_MARKERS = re.compile(r"[↔→{}«»]|___|\|")

# Cyrillic character range for detecting Ukrainian text in hints
_CYRILLIC_RE = re.compile(r"[\u0400-\u04FF]{2,}")

# Minimum number of Cyrillic words to consider a hint "specific"
_MIN_CYRILLIC_WORDS = 2

# Snapshot environment (same as bridge uses)
import os

_PARENT_ENV = os.environ.copy()
_PARENT_ENV["GEMINI_SESSION"] = "1"


def is_hint_vague(hint: dict) -> bool:
    """Determine if an activity_hint is vague (lacks concrete Ukrainian content).

    A hint is vague if its 'focus' field:
    - Has no exercise markers (↔, →, ___, {}, |)
    - Has fewer than 2 Cyrillic words
    - Has no 'pairs' or 'items' with Ukrainian content

    Returns True if the hint needs upgrading.
    """
    focus = hint.get("focus", "")
    if not isinstance(focus, str):
        focus = str(focus)

    # Check focus for specificity markers
    if _SPECIFICITY_MARKERS.search(focus):
        return False

    # Count Cyrillic words in focus
    cyrillic_words = _CYRILLIC_RE.findall(focus)
    if len(cyrillic_words) >= _MIN_CYRILLIC_WORDS:
        return False

    # Check if 'pairs' or 'items' contain Ukrainian content
    for key in ("pairs", "items"):
        items = hint.get(key)
        if isinstance(items, list):
            items_text = " ".join(str(i) for i in items)
            if _SPECIFICITY_MARKERS.search(items_text):
                return False
            cyrillic_in_items = _CYRILLIC_RE.findall(items_text)
            if len(cyrillic_in_items) >= _MIN_CYRILLIC_WORDS:
                return False

    return True


def count_vague_hints(plan: dict) -> tuple[int, int]:
    """Count (vague, total) activity_hints in a plan."""
    hints = plan.get("activity_hints", [])
    if not isinstance(hints, list):
        return 0, 0
    vague = sum(1 for h in hints if isinstance(h, dict) and is_hint_vague(h))
    return vague, len(hints)


def build_agy_prompt(plan: dict, plan_text: str) -> str:
    """Build the prompt for AGY to upgrade vague activity_hints."""
    if refusal := _refuse_core_a1_plan(None, plan):
        raise _CoreA1RefusalError(refusal)
    # Identify which hints are vague
    hints = plan.get("activity_hints", [])
    vague_indices = [
        i for i, h in enumerate(hints) if isinstance(h, dict) and is_hint_vague(h)
    ]

    vague_hints_yaml = yaml.dump(
        [hints[i] for i in vague_indices],
        allow_unicode=True,
        default_flow_style=False,
    )

    return f"""\
You are upgrading activity_hints in a Ukrainian language curriculum plan from vague descriptions to exact exercise templates.

## Full Plan
```yaml
{plan_text}
```

## Vague Hints to Upgrade (indices: {vague_indices})
```yaml
{vague_hints_yaml}
```

## Task
Generate specific exercise templates for EACH vague hint above. Rules:

1. Use ONLY vocabulary from this plan's vocabulary_hints (required + recommended)
2. Include actual Ukrainian sentences, word pairs, or fill-in patterns
3. Stay within this module's grammar scope — do NOT use grammar not yet taught
4. Use textbook exercise patterns: "Оберіть правильний варіант...", "Складіть речення..."
5. Keep the same 'type' and 'items' count (or increase if needed for good coverage)
6. For quiz: include actual questions with answer options separated by |
7. For match-up: include actual pairs with ↔
8. For fill-in: include sentences with {{blanks}} and options in parentheses separated by |
9. For group-sort: include actual items to sort into named groups

## Output Format
Return ONLY a YAML array (no ```yaml fences, no commentary) with the upgraded hints.
Each hint must have: type, focus, items (count or list).
The array must have exactly {len(vague_indices)} elements, one per vague hint, in the same order.

Example output format:
- type: quiz
  focus: "Люблю or подобається? Я ___ читати. (люблю | подобається) | Мені ___ ця книга. (люблю | подобається)"
  items: 8
- type: match-up
  focus: "Match greeting to response"
  pairs:
  - "Привіт! ↔ Привіт!"
  - "Як справи? ↔ Добре, дякую."
"""


def _bridge_command() -> list[str]:
    """Project interpreter plus the bridge CLI, resolved when a spawn needs it."""
    return [
        str(project_interpreter(REPO_ROOT)),
        str(SCRIPTS_DIR / "ai_agent_bridge/__main__.py"),
    ]


def call_agy(prompt: str, model: str = GEMINI_REVIEW_MODEL, timeout: int = 120) -> str | None:
    """Call AGY through ai_agent_bridge and return stdout."""
    try:
        command = _bridge_command()
    except FileNotFoundError as exc:
        logger.error("Bridge python not found: %s", exc)
        return None
    try:
        result = subprocess.run(
            [
                *command,
                "ask-agy",
                "-",
                "--task-id",
                f"upgrade-activity-hints-{datetime.now(UTC).strftime('%Y%m%d%H%M%S')}",
                "--to-model",
                model,
                "--stdout-only",
                "--from",
                "claude",
            ],
            input=prompt,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=str(REPO_ROOT),
            env=_PARENT_ENV,
        )
        if result.returncode != 0:
            logger.error("AGY bridge failed (exit %d): %s", result.returncode, result.stderr[:500])
            return None
        return result.stdout.strip()
    except subprocess.TimeoutExpired:
        logger.error("AGY bridge timed out after %ds", timeout)
        return None
    except FileNotFoundError:
        logger.error("Bridge python not found at: %s", command[0])
        return None


def parse_agy_response(response: str) -> list[dict] | None:
    """Parse AGY YAML response into a list of activity_hints."""
    # Strip markdown fences if present
    cleaned = response.strip()
    if cleaned.startswith("```"):
        # Remove first line (```yaml or ```)
        lines = cleaned.split("\n")
        start = 1
        end = len(lines)
        for i in range(len(lines) - 1, 0, -1):
            if lines[i].strip() == "```":
                end = i
                break
        cleaned = "\n".join(lines[start:end])

    try:
        parsed = yaml.safe_load(cleaned)
    except yaml.YAMLError as e:
        logger.error("Failed to parse AGY YAML response: %s", e)
        return None

    if not isinstance(parsed, list):
        logger.error("AGY response is not a YAML list: %s", type(parsed))
        return None

    # Validate each hint has required fields
    for i, hint in enumerate(parsed):
        if not isinstance(hint, dict):
            logger.error("Hint %d is not a dict: %s", i, type(hint))
            return None
        if "type" not in hint or "focus" not in hint:
            logger.error("Hint %d missing 'type' or 'focus': %s", i, hint)
            return None

    return parsed


def upgrade_plan(
    plan_path: Path,
    *,
    dry_run: bool = False,
    model: str = GEMINI_REVIEW_MODEL,
) -> tuple[int, list[str]]:
    """Upgrade vague activity_hints in a plan file.

    Returns (n_upgraded, changelog).
    """
    if refusal := _refuse_core_a1_plan(plan_path):
        raise _CoreA1RefusalError(refusal)

    changelog: list[str] = []

    if not plan_path.exists():
        logger.warning("Plan not found: %s", plan_path)
        return 0, changelog

    raw = plan_path.read_text("utf-8")
    plan = yaml.safe_load(raw)
    if not isinstance(plan, dict):
        return 0, changelog
    if refusal := _refuse_core_a1_plan(plan_path, plan):
        raise _CoreA1RefusalError(refusal)

    hints = plan.get("activity_hints", [])
    if not isinstance(hints, list):
        return 0, changelog

    vague_indices = [
        i for i, h in enumerate(hints) if isinstance(h, dict) and is_hint_vague(h)
    ]
    if not vague_indices:
        logger.info("No vague hints in %s — skipping", plan_path.name)
        return 0, changelog

    slug = plan_path.stem
    print(f"  {slug}: {len(vague_indices)}/{len(hints)} vague hints")

    if dry_run:
        for idx in vague_indices:
            h = hints[idx]
            print(f"    [{idx}] {h.get('type', '?')}: {h.get('focus', '?')[:80]}")
        return len(vague_indices), [f"[dry-run] {len(vague_indices)} vague hints in {slug}"]

    # Build prompt and call AGY
    prompt = build_agy_prompt(plan, raw)
    print(f"  Calling AGY ({model})...")
    response = call_agy(prompt, model=model)
    if not response:
        logger.error("No response from AGY for %s", slug)
        return 0, changelog

    # Parse response
    upgraded = parse_agy_response(response)
    if not upgraded:
        logger.error("Failed to parse AGY response for %s", slug)
        return 0, changelog

    if len(upgraded) != len(vague_indices):
        logger.error(
            "AGY returned %d hints but expected %d for %s",
            len(upgraded), len(vague_indices), slug,
        )
        return 0, changelog

    # Replace vague hints with upgraded ones
    for i, idx in enumerate(vague_indices):
        hints[idx] = upgraded[i]

    plan["activity_hints"] = hints

    # Bump version
    old_version = str(plan.get("version", "1.0"))
    new_version = _bump_version(old_version)
    plan["version"] = new_version

    # Add plan_fixes entry
    fix_entry = {
        "version": new_version,
        "date": datetime.now(UTC).strftime("%Y-%m-%d"),
        "changes": [
            f"Upgraded {len(vague_indices)} vague activity_hints to exact exercise templates (AGY)"
        ],
    }
    if "plan_fixes" not in plan:
        plan["plan_fixes"] = []
    plan["plan_fixes"].append(fix_entry)

    plan_path.write_text(
        yaml.dump(plan, allow_unicode=True, default_flow_style=False, sort_keys=False),
        encoding="utf-8",
    )
    changelog.append(
        f"v{old_version} → v{new_version}: upgraded {len(vague_indices)} activity_hints in {slug}"
    )
    print(f"  Done: {changelog[0]}")
    return len(vague_indices), changelog


def get_all_plan_paths(level: str) -> list[Path]:
    """Get all plan YAML paths for a level, sorted by name."""
    _require_non_a1(level)
    level_dir = PLANS_DIR / level
    if not level_dir.is_dir():
        logger.error("Plans directory not found: %s", level_dir)
        return []
    return sorted(level_dir.glob("*.yaml"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Upgrade vague activity_hints to exact exercise templates using AGY"
    )
    parser.add_argument("level", help="Level (e.g., a2; core A1 is refused)")
    parser.add_argument("slug", nargs="?", help="Module slug (or --all for all plans)")
    parser.add_argument("--all", action="store_true", help="Process all plans with vague hints")
    parser.add_argument("--dry-run", action="store_true", help="Show what would change without modifying")
    parser.add_argument("--model", default=GEMINI_REVIEW_MODEL, help="AGY model to use (default: the catalog review seat)")
    args = parser.parse_args(argv)

    if refusal := _core_a1_refusal(args.level, args.slug):
        print(refusal, file=sys.stderr)
        return 2

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    if args.all:
        paths = get_all_plan_paths(args.level)
        if not paths:
            print(f"No plans found for level {args.level}")
            return 1
    elif args.slug:
        plan_path = PLANS_DIR / args.level / f"{args.slug}.yaml"
        if not plan_path.exists():
            print(f"Plan not found: {plan_path}")
            return 1
        paths = [plan_path]
    else:
        parser.error("Provide a slug or use --all")
        return 2  # unreachable but makes type checker happy

    total_upgraded = 0
    total_changelog: list[str] = []

    action = "Scanning" if args.dry_run else "Upgrading"
    print(f"\n{action} {len(paths)} plan(s) in {args.level}...\n")

    try:
        for path in paths:
            n, changes = upgrade_plan(path, dry_run=args.dry_run, model=args.model)
            total_upgraded += n
            total_changelog.extend(changes)
    except _CoreA1RefusalError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    print(f"\n{'=' * 50}")
    if args.dry_run:
        print(f"Dry run: {total_upgraded} vague hints found across {len(paths)} plan(s)")
    else:
        print(f"Upgraded {total_upgraded} hints across {len(total_changelog)} plan(s)")
    for entry in total_changelog:
        print(f"  {entry}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
