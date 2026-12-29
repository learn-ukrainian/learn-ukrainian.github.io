#!/usr/bin/env python3
"""Check that changes to MDX files have corresponding changes in curriculum sources."""

from __future__ import annotations

import argparse
import functools
import hashlib
import importlib
import os
import re
import subprocess
import sys
from pathlib import Path

import yaml

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
# Direct script execution puts audit/config.py ahead of the repository's config.
# Replace the script directory, as module execution does; merely prepending the
# root still leaves audit/config.py ahead of scripts/config.py.
if __name__ == "__main__" and not __package__:
    sys.path[0] = str(PROJECT_ROOT)
MDX_DIR = PROJECT_ROOT / "site/src/content/docs"
SOURCE_DIR = PROJECT_ROOT / "curriculum/l2-uk-en"
LEGACY_TRACKS_FILE = PROJECT_ROOT / "scripts/audit/mdx_source_parity_legacy_tracks.yaml"
GENERATOR_ENTRYPOINT = PROJECT_ROOT / "scripts/generate_mdx.py"
GENERATOR_PACKAGE = PROJECT_ROOT / "scripts/generate_mdx"
GENERATOR_DEPENDENCIES = {
    PROJECT_ROOT / "scripts/yaml_activities.py",
    PROJECT_ROOT / "scripts/build/lesson_assembler.py",
}
NAV_FRONTMATTER_RE = re.compile(r"^(prev|next):(?:\s|$)")
ARC_GENERATED_RE = re.compile(r"^arc_kind:\s*(landing|module)\s*$", re.MULTILINE)
DEFAULT_GIT_TIMEOUT_SECONDS: float = 30.0

def get_legacy_levels() -> set[str]:
    if not LEGACY_TRACKS_FILE.exists():
        return set()
    try:
        with open(LEGACY_TRACKS_FILE, encoding="utf-8") as f:
            data = yaml.safe_load(f)
            return set(data.get("legacy_levels", []))
    except Exception:
        return set()

def get_changed_files(base: str | None = None, cached: bool = False) -> list[Path]:
    cmd = ["git", "diff", "--name-only"]
    if cached:
        cmd.append("--cached")
    elif base:
        try:
            merge_base = subprocess.check_output(
                ["git", "merge-base", base, "HEAD"], text=True, timeout=DEFAULT_GIT_TIMEOUT_SECONDS
            ).strip()
            cmd.append(f"{merge_base}...HEAD")
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            cmd.append(f"{base}...HEAD")

    try:
        output = subprocess.check_output(cmd, text=True, timeout=DEFAULT_GIT_TIMEOUT_SECONDS)
        return [PROJECT_ROOT / f for f in output.splitlines() if f]
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
        return []

def get_deleted_files(base: str | None = None, cached: bool = False) -> set[Path]:
    cmd = ["git", "diff", "--name-status"]
    if cached:
        cmd.append("--cached")
    elif base:
        try:
            merge_base = subprocess.check_output(
                ["git", "merge-base", base, "HEAD"], text=True, timeout=DEFAULT_GIT_TIMEOUT_SECONDS
            ).strip()
            cmd.append(f"{merge_base}...HEAD")
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            cmd.append(f"{base}...HEAD")

    deleted = set()
    try:
        output = subprocess.check_output(cmd, text=True, timeout=DEFAULT_GIT_TIMEOUT_SECONDS)
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
        return deleted

    for line in output.splitlines():
        status, _, path = line.partition("\t")
        if status == "D" and path:
            deleted.add(PROJECT_ROOT / path)
    return deleted

def is_whitespace_only(file_path: Path, base: str | None = None, cached: bool = False) -> bool:
    """Check if the diff for a file is purely whitespace."""
    cmd = ["git", "diff", "-U0", "-w", "--shortstat"]
    if cached:
        cmd.append("--cached")
    elif base:
        try:
            merge_base = subprocess.check_output(
                ["git", "merge-base", base, "HEAD"], text=True, timeout=DEFAULT_GIT_TIMEOUT_SECONDS
            ).strip()
            cmd.append(f"{merge_base}...HEAD")
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            cmd.append(f"{base}...HEAD")
    cmd.extend(["--", str(file_path)])

    try:
        output = subprocess.check_output(cmd, text=True, timeout=DEFAULT_GIT_TIMEOUT_SECONDS).strip()
        # Empty output from shortstat means no non-whitespace changes
        return output == ""
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
        return False

def _arc_generator():
    """The arc generator module; imported lazily so this file still runs as a bare script (pre-commit)."""
    from scripts.build import build_arc_landing

    return build_arc_landing

@functools.cache
def _arc_generated_files(level: str) -> dict[Path, str]:
    """Every file scripts/build/build_arc_landing.py generates for ``level`` (path -> exact text)."""
    generator = _arc_generator()
    return generator.generated_files(generator.Roots(PROJECT_ROOT, level), generator.load_arc(level))

def has_arc_kind(mdx_path: Path, staged: bool = False) -> bool:
    """True when the file's frontmatter claims to be an arc page (``arc_kind: landing|module``).

    Reads through ``_page_bytes``, so with ``staged`` the claim comes from the staged blob.
    """
    raw = _page_bytes(mdx_path, staged)
    if raw is None:
        return False
    text = raw.decode("utf-8", errors="replace")
    if not text.startswith("---\n"):
        return False
    frontmatter = text.split("\n---\n", 1)[0]
    return ARC_GENERATED_RE.search(frontmatter) is not None

def is_generator_owned_path(mdx_path: Path) -> bool:
    """True for ``<level>/index.mdx`` and ``<level>/<slug>/index.mdx`` with a level in ``ARC_LANDING_LEVELS``.

    Ownership is a property of the path, never of the file's frontmatter, so removing
    ``arc_kind`` cannot move a generated page back under the generic landing skip.
    """
    try:
        parts = mdx_path.relative_to(MDX_DIR).parts
    except ValueError:
        return False
    return len(parts) in (2, 3) and parts[-1] == "index.mdx" and parts[0] in _arc_generator().ARC_LANDING_LEVELS

def _page_bytes(mdx_path: Path, staged: bool) -> bytes | None:
    """The page's bytes: the staged blob when ``staged`` (pre-commit), else the working-tree file."""
    try:
        if staged:
            return subprocess.check_output(
                ["git", "show", f":{mdx_path.relative_to(PROJECT_ROOT).as_posix()}"],
                cwd=PROJECT_ROOT,
                timeout=DEFAULT_GIT_TIMEOUT_SECONDS,
            )
        return mdx_path.read_bytes()
    except (OSError, ValueError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
        return None

def is_arc_generated(mdx_path: Path, staged: bool = False) -> bool:
    """True only for a generator-owned page, byte for byte as the generator produces it.

    Their source is the accepted arc plus the plans and build state, not a per-module
    curriculum directory. A lesson file, or a generated file that was edited by hand, is not
    exempt whatever its frontmatter says. With ``staged`` the staged blob is compared, so an
    unstaged corrected copy cannot vouch for a bad page that is about to be committed.
    """
    if not is_generator_owned_path(mdx_path):
        return False
    expected = _arc_generated_files(mdx_path.relative_to(MDX_DIR).parts[0]).get(mdx_path)
    return expected is not None and _page_bytes(mdx_path, staged) == expected.encode("utf-8")

def is_fresh_lesson_path(mdx_path: Path) -> bool:
    """Fresh lesson pages use ``<level>/<module>/<positive lesson number>.mdx``."""
    try:
        parts = mdx_path.relative_to(MDX_DIR).parts
    except ValueError:
        return False
    return len(parts) == 3 and re.fullmatch(r"[1-9][0-9]*\.mdx", parts[-1]) is not None

def is_fresh_generated(mdx_path: Path, staged: bool = False) -> bool:
    """Verify the engine's hash-bound page snapshot and its current source records.

    ``write_manifest`` keeps the generated MDX snapshot in the evidence state
    directory. Use that canonical receipt, including staged source bytes during
    pre-commit; a source change alone cannot authorize hand-edited lesson text.
    """
    if not is_fresh_lesson_path(mdx_path):
        return False
    level, slug, filename = mdx_path.relative_to(MDX_DIR).parts
    n = int(Path(filename).stem)
    state = SOURCE_DIR / "evidence" / level / "_state" / slug
    manifest_path = state / f"lesson-{n}.manifest.yaml"
    raw = _page_bytes(manifest_path, staged)
    digest = _page_bytes(state / f"lesson-{n}.manifest.sha256", staged)
    if raw is None or digest is None or hashlib.sha256(raw).hexdigest().encode() != digest.strip():
        return False
    try:
        doc = yaml.safe_load(raw)
        if (doc["kind"], doc["level"], doc["slug"], doc["lesson"]) != ("lesson", level, slug, n):
            return False
        inputs = doc["inputs"]
        page = inputs["lesson"]
        if page["path"] != mdx_path.relative_to(PROJECT_ROOT).as_posix():
            return False
        page_digest = page["sha256"]
        if re.fullmatch(r"[0-9a-f]{64}", page_digest) is None:
            return False
        snapshot = _page_bytes(state / "manifests" / f"lesson-{n}" / f"lesson.{page_digest}.mdx", staged)
        if snapshot is None or hashlib.sha256(snapshot).hexdigest() != page_digest:
            return False
        if _page_bytes(mdx_path, staged) != snapshot:
            return False
        # These are the record inputs required to reproduce a fresh lesson. A schema-2 manifest pins the
        # lesson's slice of the shared plan, pack, word store and lessons lock instead of the whole files (#13803).
        required = {"slice", "provenance"} if doc.get("manifest_schema") == 2 else {
            "plan", "pack", "words", "provenance", "lessons_lock"
        }
        if not required <= inputs.keys():
            return False
        from scripts.build.fresh.manifest import pinned_entries

        pins = pinned_entries(inputs)
        if not required | {"lesson"} <= {name for name, _pin in pins}:
            return False
        for _name, pin in pins:
            relative = Path(pin["path"])
            if relative.is_absolute() or ".." in relative.parts:
                return False
            data = _page_bytes(PROJECT_ROOT / relative, staged)
            if data is None or hashlib.sha256(data).hexdigest() != pin["sha256"]:
                return False
        if doc.get("manifest_schema") == 2 and not _slice_is_current(doc, state, staged):
            return False
    except (KeyError, TypeError, ValueError, yaml.YAMLError, AttributeError):
        return False
    return True


def _slice_is_current(doc: dict, state: Path, staged: bool) -> bool:
    """The pinned slice snapshot (hash-checked above) equals the slice re-projected from the audited sources.

    The snapshot is immutable, so its hash alone cannot see a later edit to the lesson's own plan entry, cited
    records or lock entry; the projection reads the same staged or working-tree bytes as the rest of the audit.
    """
    from scripts.build.fresh.manifest import project_lesson_slice

    def read(path: Path) -> bytes:
        data = _page_bytes(path, staged)
        if data is None:
            raise FileNotFoundError(path)
        return data

    recorded = yaml.safe_load(_page_bytes(PROJECT_ROOT / doc["inputs"]["slice"]["path"], staged) or b"")
    try:
        live = project_lesson_slice(
            PROJECT_ROOT, doc["level"], doc["slug"], doc["lesson"], state / "lessons.lock.yaml", read=read
        )
    except OSError:
        return False
    return isinstance(recorded, dict) and live == recorded

def has_generator_change(changed_files: set[Path]) -> bool:
    """Return true when the MDX generator itself is part of the change set."""
    for changed_file in changed_files:
        if changed_file == GENERATOR_ENTRYPOINT or changed_file in GENERATOR_DEPENDENCIES:
            return True
        try:
            changed_file.relative_to(GENERATOR_PACKAGE)
            return True
        except ValueError:
            continue
    return False

def is_nav_only_mdx_change(file_path: Path, base: str | None = None, cached: bool = False) -> bool:
    """Return true if the MDX diff only changes generated prev/next frontmatter."""
    cmd = ["git", "diff", "-U0"]
    if cached:
        cmd.append("--cached")
    elif base:
        try:
            merge_base = subprocess.check_output(
                ["git", "merge-base", base, "HEAD"], text=True, timeout=DEFAULT_GIT_TIMEOUT_SECONDS
            ).strip()
            cmd.append(f"{merge_base}...HEAD")
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            cmd.append(f"{base}...HEAD")
    cmd.extend(["--", str(file_path)])

    try:
        output = subprocess.check_output(cmd, text=True, timeout=DEFAULT_GIT_TIMEOUT_SECONDS)
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
        return False

    changed_lines = []
    for line in output.splitlines():
        if line.startswith(("diff --git ", "index ", "--- ", "+++ ", "@@")):
            continue
        if not line or line[0] not in "+-":
            continue
        changed_lines.append(line[1:].strip())

    return bool(changed_lines) and all(NAV_FRONTMATTER_RE.match(line) for line in changed_lines)

def is_exercise_form_only(file_path: Path, base: str | None = None, cached: bool = False) -> bool:
    """Return true if the page differs only in the form of a repaired exercise (#14692).

    Its words and answers then equal the base, so there is no source change to ask for. Like the list of
    changed files, this compares HEAD with the merge base, or the staged page with HEAD; never the file on disk.
    """
    if not base and not cached:
        return False
    # Loaded by name: with a normal import mypy loses the type of the analyzer in scripts/verification/check_text.py.
    exercise_forms = importlib.import_module("scripts.review.teacher_read")._exercise_forms

    def git(*args: str) -> str:
        return subprocess.check_output(
            ["git", *args], cwd=PROJECT_ROOT, encoding="utf-8", timeout=DEFAULT_GIT_TIMEOUT_SECONDS
        )

    try:
        page = file_path.relative_to(PROJECT_ROOT).as_posix()
        old, new = ("HEAD", "") if cached else (git("merge-base", str(base), "HEAD").strip(), "HEAD")
        before, after = git("show", f"{old}:{page}"), git("show", f"{new}:{page}")
        return before != after and bool(exercise_forms(before)[0] == exercise_forms(after)[0])
    except (OSError, ValueError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
        return False

def has_same_level_source_change(level: str, changed_files: set[Path]) -> bool:
    """Generated prev/next links may change when an adjacent module is added."""
    level_source_dir = SOURCE_DIR / level
    source_suffixes = {".md", ".yaml", ".yml"}

    for changed_file in changed_files:
        if changed_file.suffix not in source_suffixes:
            continue
        try:
            rel_path = changed_file.relative_to(level_source_dir)
        except ValueError:
            continue
        if any(part in {"status", "audit", "review"} for part in rel_path.parts):
            continue
        return True

    return False

def check_parity(mdx_files: list[Path], changed_files: set[Path], base: str | None = None, cached: bool = False) -> list[tuple[Path, str]]:
    legacy_levels = get_legacy_levels()
    deleted_files = get_deleted_files(base, cached)
    generator_changed = has_generator_change(changed_files)
    violations = []

    # Extract level and slug for each changed MDX file
    for mdx_path in mdx_files:
        try:
            rel_path = mdx_path.relative_to(MDX_DIR)
        except ValueError:
            continue

        if rel_path.suffix != ".mdx":
            continue

        parts = rel_path.parts
        if len(parts) < 2:
            continue

        if is_generator_owned_path(mdx_path) or has_arc_kind(mdx_path, staged=cached):
            if not is_arc_generated(mdx_path, staged=cached):
                violations.append(
                    (
                        mdx_path,
                        "arc page (generator-owned path or arc_kind frontmatter) that is not exactly what "
                        "scripts/build/build_arc_landing.py generates for that path",
                    )
                )
            continue

        if is_fresh_lesson_path(mdx_path):
            if not is_fresh_generated(mdx_path, staged=cached):
                violations.append((mdx_path, "fresh lesson differs from its engine snapshot or pinned evidence sources"))
            continue

        level = parts[0]
        slug = parts[1] if len(parts) >= 3 else rel_path.stem

        if len(parts) == 2 and slug == "index":
            continue

        if level in legacy_levels:
            continue

        # Check if it's a whitespace-only change
        if is_whitespace_only(mdx_path, base, cached):
            continue

        expected_source_dir = SOURCE_DIR / level / slug
        expected_meta_file = SOURCE_DIR / level / "meta" / f"{slug}.yaml"
        expected_plan_file = SOURCE_DIR / "plans" / level / f"{slug}.yaml"
        expected_discovery_file = SOURCE_DIR / level / "discovery" / f"{slug}.yaml"

        if mdx_path in deleted_files and not expected_source_dir.exists() and not expected_meta_file.exists():
            continue

        if generator_changed and (expected_source_dir.exists() or expected_meta_file.exists()):
            continue

        if is_nav_only_mdx_change(mdx_path, base, cached) and has_same_level_source_change(level, changed_files):
            continue

        if is_exercise_form_only(mdx_path, base, cached):
            continue

        # Did any file in expected_source_dir or module meta change?
        source_changed = False
        for changed_file in changed_files:
            if changed_file in {expected_meta_file, expected_plan_file, expected_discovery_file}:
                source_changed = True
                break
            try:
                # Check if changed_file is under expected_source_dir
                changed_file.relative_to(expected_source_dir)
                source_changed = True
                break
            except ValueError:
                continue

        if not source_changed:
            violations.append((
                mdx_path,
                f"MDX file changed but no source files changed under "
                    f"curriculum/l2-uk-en/{level}/{slug}/, "
                    f"curriculum/l2-uk-en/{level}/meta/{slug}.yaml, "
                    f"curriculum/l2-uk-en/plans/{level}/{slug}.yaml, or "
                    f"curriculum/l2-uk-en/{level}/discovery/{slug}.yaml"
                ))

    return violations

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Check MDX source parity.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--all", action="store_true", help="Scan whole repo (not usually used for parity check as it only applies to changes)")
    group.add_argument("--changed-vs-base", metavar="BASE", help="Compare against base branch, e.g. origin/main")
    group.add_argument("--files", nargs="+", type=Path, help="Scan explicit files (for pre-commit)")
    return parser

def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    changed_files = []
    mdx_files = []
    base = None
    cached = False

    if args.changed_vs_base:
        base = args.changed_vs_base
        changed_files = get_changed_files(base=base)
        mdx_files = [f for f in changed_files if str(f).endswith(".mdx") and MDX_DIR in f.parents]
    elif args.files:
        # Pre-commit passes files. We need to check staged files.
        cached = True
        changed_files = get_changed_files(cached=True)
        try:
            merge_base = subprocess.check_output(
                ["git", "merge-base", "origin/main", "HEAD"],
                text=True,
                timeout=DEFAULT_GIT_TIMEOUT_SECONDS,
            ).strip()
            if not merge_base:
                raise subprocess.CalledProcessError(1, ["git", "merge-base"])
            changed_files.extend(get_changed_files(base="origin/main"))
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired, OSError):
            print("Cannot resolve merge-base with origin/main; falling back to staged files only.")
        # Include explicit files just in case
        mdx_files = [f.resolve() for f in args.files if f.suffix == ".mdx" and str(MDX_DIR) in str(f.resolve())]
        # Also ensure changed files contain them
        changed_files_set = set(f.resolve() for f in changed_files)
        for f in mdx_files:
            if f not in changed_files_set:
                changed_files.append(f)
    elif args.all:
        # scan whole repo? The parity rule is about CHANGES.
        # But if `--all` is provided, we can just check if any MDX file doesn't have a source dir.
        print("Checking structural parity for all MDX files...")
        legacy_levels = get_legacy_levels()
        violations = []
        for mdx_path in MDX_DIR.rglob("*.mdx"):
            if is_fresh_lesson_path(mdx_path):
                if not is_fresh_generated(mdx_path):
                    violations.append((mdx_path, "fresh lesson differs from its engine snapshot or pinned evidence sources"))
                continue
            rel_path = mdx_path.relative_to(MDX_DIR)
            parts = rel_path.parts
            if len(parts) < 2:
                continue
            level = parts[0]
            slug = rel_path.stem
            if len(parts) == 2 and slug == "index":
                continue
            if level in legacy_levels:
                continue
            expected_source_dir = SOURCE_DIR / level / slug
            if not expected_source_dir.exists():
                violations.append((mdx_path, f"Missing source directory: {expected_source_dir}"))

        for path, msg in violations:
            print(f"{path}: {msg}")
        return 1 if violations else 0

    # Accept "1"/"true" — a GitHub Actions boolean expression yields `true`,
    # and the historical unparenthesized env expression shipped that for the
    # title-tag paths (see PR #4399 incident).
    if os.environ.get("MDX_PARITY_BULK_REGEN", "").lower() in {"1", "true"} and len(mdx_files) > 50:
        print("Skipping due to MDX_PARITY_BULK_REGEN and >50 MDX files changed.")
        return 0

    violations = check_parity(mdx_files, set(changed_files), base=base, cached=cached)

    for path, msg in violations:
        try:
            rel = path.relative_to(PROJECT_ROOT)
        except ValueError:
            rel = path
        print(f"{rel}: {msg}")

    return 1 if violations else 0

if __name__ == "__main__":
    sys.exit(main())
