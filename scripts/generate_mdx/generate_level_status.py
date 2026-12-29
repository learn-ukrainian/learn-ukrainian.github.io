#!/usr/bin/env python3
"""
Generate an audit status table for one level or all levels.
Use it to inspect lesson gates and refresh stale results, including selected modules.

Usage:
    .venv/bin/python scripts/generate_level_status.py a2
    .venv/bin/python scripts/generate_level_status.py a2 1-4,6-10
    .venv/bin/python scripts/generate_level_status.py all

Outputs: docs/<LEVEL>-STATUS.md and console rows. Uncached audits may write reports and status caches.
Exit codes: 0 when the command completes, including lessons with failing gates. 1 for invalid usage.
Related: scripts/audit_module.py and scripts/audit/status_cache.py.
"""

import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import yaml

# Ensure scripts/ is importable
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from audit.status_cache import get_source_paths, read_status

# Project root
ROOT = Path(__file__).parent.parent.parent

# All levels
LEVELS = ["a1", "a2", "b1", "b2", "c1", "c2", "hist", "bio", "istorio", "ruth", "oes", "lit", "lit-essay", "lit-hist-fic", "lit-fantastika", "lit-war", "lit-humor", "lit-youth", "lit-doc", "lit-drama", "lit-crimea"]


def parse_module_filter(filter_str: str) -> set[int]:
    """Parse module filter string into set of module numbers."""
    result = set()
    parts = filter_str.split(',')
    for part in parts:
        part = part.strip()
        if '-' in part:
            start, end = part.split('-', 1)
            result.update(range(int(start), int(end) + 1))
        else:
            result.add(int(part))
    return result


def load_curriculum_yaml():
    """Load curriculum.yaml to get module order."""
    curriculum_path = ROOT / "curriculum" / "l2-uk-en" / "curriculum.yaml"
    with open(curriculum_path) as f:
        return yaml.safe_load(f)


def find_md_file(level: str, slug: str) -> Path | None:
    """Find markdown file for given level and slug."""
    level_dir = ROOT / "curriculum" / "l2-uk-en" / level
    for path in (level_dir / slug / "module.md", level_dir / f"{slug}.md"):
        if path.is_file():
            return path
    return None


def _word_counts(message: str) -> tuple[int, int]:
    """Read the informational count and the optional target from older reports."""
    match = re.match(r"(\d+)(?:/(\d+)|\s+words\b)", message.strip())
    if not match:
        return 0, 0
    return int(match.group(1)), int(match.group(2) or 0)


def get_json_cache(level: str, slug: str, md_file: Path) -> dict | None:
    """Read audit result from JSON cache if it exists and is fresh.

    Uses the shared status cache layer (scripts/audit/status_cache.py) for
    freshness detection via relative mtime comparison (#561).
    """
    status_dir = md_file.parent / "status"
    cache_file = status_dir / f"{md_file.stem}.json"

    # Build source paths for freshness check
    folder_layout = md_file.name == "module.md"
    track_dir = md_file.parent.parent if folder_layout else md_file.parent
    source_paths = get_source_paths(track_dir, slug)
    if folder_layout:
        source_paths["md"] = md_file
        for key in ("meta", "activities", "vocabulary", "resources"):
            source_paths[key] = md_file.parent / f"{key}.yaml"

    result = read_status(cache_file, source_paths=source_paths)
    if result is None or not result.is_fresh:
        return None  # Missing or stale

    try:
        # Map cache to status format
        overall = result.data.get('overall', {})
        gates = result.gates

        overall_status = overall.get('status', 'fail')
        if overall_status == 'pass':
            status = "✅ PASS"
        elif overall_status == 'content-complete':
            status = "🔄 PROSE"
        else:
            status = "❌ FAIL"

        lesson = gates.get('lesson', {})
        message = lesson.get('message', '')
        # Older failed lesson gates could combine a length check with real failures.
        # Re-audit rather than inferring the other gates from the old ratio.
        if lesson.get('status') == 'fail' and re.match(r"\d+/\d+", message):
            return None
        actual_words, target_words = _word_counts(message)
        issues = overall.get('blocking_issues', [])

        return {
            "status": status,
            "actual_words": actual_words,
            "target_words": target_words,
            "issues": issues if issues else ["-"],
            "cached": True
        }
    except Exception:
        return None


def audit_module(md_file: Path) -> dict:
    """Run audit or read from cache."""
    if md_file.name == "module.md":
        level, slug = md_file.parent.parent.name, md_file.parent.name
    else:
        level, slug = md_file.parent.name, md_file.stem

    # Try cache first
    cached = get_json_cache(level, slug, md_file)
    if cached:
        return cached

    # Fallback to subprocess (Slow)
    try:
        result = subprocess.run(
            [sys.executable, "scripts/audit_module.py", str(md_file)],
            capture_output=True,
            text=True,
            timeout=30,
            cwd=ROOT
        )
        output = result.stdout + result.stderr
        status = "✅ PASS" if "✅ AUDIT PASSED" in output else "❌ FAIL"
        word_line = re.search(r'^\s*Words\s+\S+\s+(.+)$', output, re.MULTILINE)
        actual_words, target_words = _word_counts(word_line.group(1) if word_line else "")
        issues = []
        if "Missing required activity types" in output:
            issues.append("activities")
        if re.search(r"^Structure\s+❌", output, re.MULTILINE) or "Structure check failed" in output:
            issues.append("structure")
        return {
            "status": status,
            "actual_words": actual_words,
            "target_words": target_words,
            "issues": issues if issues else ["-"]
        }
    except Exception as e:
        return {
            "status": "⚠️ ERROR",
            "actual_words": 0,
            "target_words": 0,
            "issues": [str(e)[:20]]
        }


def _parse_existing_status(status_file: Path) -> dict[int, dict]:
    """Parse existing status file to extract module rows."""
    rows = {}
    try:
        content = status_file.read_text()
        for line in content.split('\n'):
            if line.startswith('|') and not line.startswith('| #') and not line.startswith('|---'):
                parts = [p.strip() for p in line.split('|')[1:-1]]
                if len(parts) >= 5:
                    try:
                        num = int(parts[0])
                        issues = parts[4].split(", ")
                        if "STUB" in parts[2] or {"word_count", "empty", "hydration"}.intersection(issues):
                            continue
                        words_parts = parts[3].split('/')
                        rows[num] = {
                            "num": num,
                            "slug": parts[1],
                            "status": parts[2],
                            "actual_words": int(words_parts[0]) if words_parts[0].isdigit() else 0,
                            "target_words": int(words_parts[1]) if len(words_parts) > 1 and words_parts[1].isdigit() else 0,
                            "issues": issues
                        }
                    except (ValueError, IndexError):
                        continue
    except Exception:
        pass
    return rows


def generate_status_for_level(level: str, module_filter: set[int] | None = None):
    """Generate status file for a single level."""
    filter_desc = f" (modules: {sorted(module_filter)})" if module_filter else ""
    print(f"Generating status for {level}{filter_desc}...")
    curriculum = load_curriculum_yaml()
    if level not in curriculum.get('levels', {}):
        print(f"  ❌ Level {level} not found in curriculum.yaml")
        return
    level_data = curriculum['levels'][level]
    modules = level_data.get('modules', [])
    if not modules:
        print(f"  ⚠️ No modules found for {level}")
        return
    modules_to_audit = module_filter if module_filter else set(range(1, len(modules) + 1))
    level_upper = level.upper()
    output_file = ROOT / "docs" / f"{level_upper}-STATUS.md"
    existing_rows = {}
    if module_filter and output_file.exists():
        existing_rows = _parse_existing_status(output_file)
    module_rows = []
    stats = {"pass": 0, "prose": 0, "fail": 0, "error": 0}
    for i, slug in enumerate(modules, 1):
        if module_filter and i not in modules_to_audit:
            if i in existing_rows:
                row = existing_rows[i]
                module_rows.append(row)
                if row["status"] == "✅ PASS":
                    stats["pass"] += 1
                elif row["status"] == "🔄 PROSE":
                    stats["prose"] += 1
                elif row["status"] == "❌ FAIL":
                    stats["fail"] += 1
                else:
                    stats["error"] += 1
            continue
        md_file = find_md_file(level, slug)
        if not md_file:
            module_rows.append({"num": i, "slug": slug, "status": "⚠️ MISSING", "actual_words": 0, "target_words": 0, "issues": ["no_file"]})
            stats["error"] += 1
            continue
        audit_result = audit_module(md_file)
        if audit_result["status"] == "✅ PASS":
            stats["pass"] += 1
        elif audit_result["status"] == "🔄 PROSE":
            stats["prose"] += 1
        elif audit_result["status"] == "❌ FAIL":
            stats["fail"] += 1
        else:
            stats["error"] += 1
        module_rows.append({"num": i, "slug": slug, **audit_result})

    with open(output_file, 'w') as f:
        f.write(f"# {level_upper} Module Status\n\n")
        f.write(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"**Total Modules:** {len(modules)}\n")
        parts = [f"{stats['pass']} passing"]
        if stats['prose'] > 0:
            parts.append(f"{stats['prose']} prose-only")
        parts.append(f"{stats['fail']} failing")
        if stats['error'] > 0:
            parts.append(f"{stats['error']} errors")
        f.write(f"**Status:** {', '.join(parts)}\n\n")
        f.write("## Quick Summary\n\n")
        f.write(f"- ✅ **Passing:** {stats['pass']}/{len(modules)} ({stats['pass']*100//len(modules) if modules else 0}%)\n")
        if stats['prose'] > 0:
            f.write(f"- 🔄 **Prose-Only (awaiting enrichment):** {stats['prose']}/{len(modules)}\n")
        f.write(f"- ❌ **Failing:** {stats['fail']}/{len(modules)}\n")
        if stats['error'] > 0:
            f.write(f"- ⚠️ **Errors:** {stats['error']}/{len(modules)}\n")
        f.write("\n## Module Details\n\n")
        f.write("| # | Slug | Status | Words | Issues |\n")
        f.write("|---|------|--------|-------|--------|\n")
        for row in module_rows:
            issues_str = ", ".join(row["issues"])
            words_str = str(row["actual_words"])
            f.write(f"| {row['num']:03d} | {row['slug']} | {row['status']} | {words_str} | {issues_str} |\n")
        f.write("\n---\n\n**Legend:**\n- ✅ PASS: All audit gates pass\n- 🔄 PROSE: Content gates pass; activities deferred (awaiting /hetman enrichment)\n- ❌ FAIL: Some audit gates fail\n- ⚠️ ERROR/MISSING: File not found or audit error\n\n")
        f.write("**Issue codes:**\n- `activities`: Missing required activity types\n- `structure`: Missing required sections\n- `-`: No issues\n\n*Auto-generated by `scripts/generate_level_status.py` - Re-run anytime to update*\n")
    # Print summary to console
    print(f"\n  {level_upper} — {len(modules)} modules: ", end="")
    print(", ".join(parts))
    # Print table
    # Calculate column widths
    max_slug = max((len(r['slug']) for r in module_rows), default=4)
    max_slug = max(max_slug, 4)  # minimum "Slug" header
    print(f"  {'#':>3}  {'Slug':<{max_slug}}  {'Status':<10}  {'Words':>11}  Issues")
    print(f"  {'---':>3}  {'-' * max_slug}  {'-' * 10}  {'-' * 11}  ------")
    for row in module_rows:
        words_str = str(row["actual_words"])
        issues_str = ", ".join(row["issues"])
        print(f"  {row['num']:3d}  {row['slug']:<{max_slug}}  {row['status']:<10}  {words_str:>11}  {issues_str}")
    print(f"\n  ✅ Saved: {output_file}")


def main():
    if len(sys.argv) > 1 and sys.argv[1] in {"-h", "--help"}:
        print(__doc__)
        sys.exit(0)
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    level_arg = sys.argv[1].lower()
    module_filter = None
    if len(sys.argv) >= 3:
        module_filter = parse_module_filter(sys.argv[2])
    if level_arg == "all":
        for level in LEVELS:
            generate_status_for_level(level)
    elif level_arg in LEVELS:
        generate_status_for_level(level_arg, module_filter)
    else:
        print(f"❌ Unknown level: {level_arg}")
        sys.exit(1)


if __name__ == "__main__":
    main()
