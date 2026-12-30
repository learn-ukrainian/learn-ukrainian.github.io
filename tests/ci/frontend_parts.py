"""Plan whole browser files once, using timings from a finished PR run."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path
from statistics import median

PARTS = 4
# The list reporter records elapsed time per test, across both workers.
RESULT = re.compile(r"✓\s+\d+ \[chromium\] › e2e/(.+?):\d+:\d+ › .* \(([\d.]+)(ms|s|m)\)$")


def durations(log: str) -> Counter:
    times = Counter()
    for line in log.splitlines():
        if match := RESULT.search(line):
            file, value, unit = match.groups()
            times[file] += float(value) * {"ms": 0.001, "s": 1, "m": 60}[unit]
    return times


def api(path: str) -> str:
    return subprocess.run(
        ["gh", "api", "--allow-escape-sequences", f"repos/{{owner}}/{{repo}}/actions/{path}"],
        check=True,
        capture_output=True,
        timeout=15,
        encoding="utf-8",
        errors="replace",
    ).stdout


def history() -> tuple[Counter, float]:
    """Use one complete set of parts. Logs can supply costs, never test selection."""
    try:
        runs = json.loads(api("workflows/ci.yml/runs?event=pull_request&status=success&per_page=50"))
        artifacts = json.loads(api("artifacts?name=frontend-build&per_page=50"))
        built = {item["workflow_run"]["id"] for item in artifacts["artifacts"] if not item["expired"]}
        for run in runs["workflow_runs"]:
            if run["id"] not in built:
                continue
            jobs = json.loads(api(f"runs/{int(run['id'])}/jobs?per_page=100"))["jobs"]
            by_name = {job["name"]: job for job in jobs if job["conclusion"] == "success"}
            names = [f"Frontend tests ({i}/{PARTS})" for i in range(1, PARTS + 1)]
            if not all(name in by_name for name in names):
                continue
            times = Counter()
            for name in names:
                times.update(durations(api(f"jobs/{int(by_name[name]['id'])}/logs")))
            if times:
                # The first part also runs these checks serially, before its two browser workers.
                extra = sum(
                    (
                        datetime.fromisoformat(step["completed_at"]) - datetime.fromisoformat(step["started_at"])
                    ).total_seconds()
                    for name in ("Frontend", names[0])
                    for step in by_name[name]["steps"]
                    if step["name"] in ("Phone performance on the built site", "Built-output tests")
                )
                print(f"Using {len(times)} file timings from CI run {run['id']}")
                return times, 2 * extra
    except (OSError, subprocess.SubprocessError, KeyError, TypeError, ValueError) as error:
        print(f"::notice::Browser timing lookup failed ({type(error).__name__})")
    print("::notice::No recent browser timings available, using equal file weights")
    return Counter(), 0


def partition(files: list[str], times: Counter, extra: float) -> list[list[str]]:
    """Longest processing time first, breaking ties by file name and part number."""
    known = [times[file] for file in files if times[file] > 0]
    default = median(known) if known else 1
    weights = {file: times[file] or default for file in files}
    parts: list[list[str]] = [[] for _ in range(PARTS)]
    loads = [extra if known else 0, *([0] * (PARTS - 1))]
    for position, file in enumerate(sorted(files, key=lambda f: (-weights[f], f)), 1):
        # Even a slow phone check must leave every browser runner a file.
        index = 0 if position == len(files) and not parts[0] else loads.index(min(loads))
        parts[index].append(file)
        loads[index] += weights[file]
    return parts


def write_plan(directory: Path, files: list[str], parts: list[list[str]]) -> None:
    if (
        len(parts) != PARTS
        or not all(parts)
        or sorted(file for part in parts for file in part) != sorted(files)
        or len(set(files)) != len(files)
    ):
        raise ValueError("Each browser file must belong to exactly one nonempty part")
    for number, part in enumerate(parts, 1):
        (directory / f"part-{number}.txt").write_text("".join(f"{file}\n" for file in part))


def test_ids(suite: dict) -> list[str]:
    return [spec["id"] for spec in suite.get("specs", [])] + [
        key for child in suite.get("suites", []) for key in test_ids(child)
    ]


def main(directory: Path, args: list[str]) -> None:
    suites = json.loads((directory / "browser.json").read_text())["suites"]
    files = [suite["file"] for suite in suites]
    if not args:
        write_plan(directory, files, partition(files, *history()))
        return
    part, report = args
    selected = (directory / f"part-{int(part)}.txt").read_text().splitlines()
    expected = [key for suite in suites if suite["file"] in selected for key in test_ids(suite)]
    actual = test_ids(json.loads(Path(report).read_text()))
    if not expected or sorted(actual) != sorted(expected):
        raise ValueError("Browser report differs from the tests collected for this part")
    print(f"Confirmed {len(actual)} tests in {len(selected)} files")


if __name__ == "__main__":
    main(Path(sys.argv[1]), sys.argv[2:])
