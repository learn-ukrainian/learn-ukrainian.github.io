"""Loss, duplication and timing regressions in the four browser parts."""

import json
from collections import Counter
from pathlib import Path

import pytest

from tests.ci import frontend_parts as plan


def test_new_files_cost_the_median_and_stale_files_cannot_enter_the_plan() -> None:
    times = Counter(a=10, b=9, c=8, d=6, e=3, f=2, g=1, stale=200)
    # Median 6 puts the new file on d's worker after the three longest files.
    files = [*"abcdefg", "new"]
    parts = plan.partition(files, times, 0)
    assert parts == [["a", "g"], ["b", "f"], ["c", "e"], ["d", "new"]]
    # Even a slow phone run cannot starve the first part of browser files.
    loaded = plan.partition(files, times, 100)
    assert loaded[0] == ["g"]


@pytest.mark.parametrize("fault", ["omit", "repeat"])
def test_bad_partition_stops_the_build(tmp_path: Path, fault: str) -> None:
    files = list("abcde")
    parts = [list("ae"), ["b"], ["c"], ["d"]]
    if fault == "omit":
        parts[0].remove("e")
    else:
        parts[1].append("e")
    with pytest.raises(ValueError, match="exactly one"):
        plan.write_plan(tmp_path, files, parts)


def test_log_durations_accumulate_without_counting_skips_or_other_projects() -> None:
    log = """
    ✓ 1 [chromium] › e2e/a.spec.ts:1:4 › group › a (500ms)
    ✓ 2 [chromium] › e2e/a.spec.ts:2:4 › b (1.5s)
    - 3 [chromium] › e2e/a.spec.ts:3:4 › c (4s)
    ✓ 4 [chromium] › e2e/sub/b.spec.ts:4:4 › d (1.2m)
    ✓ 5 [other] › e2e/sub/b.spec.ts:4:4 › d (2s)
    """
    assert plan.durations(log) == {"a.spec.ts": 2, "sub/b.spec.ts": 72}


def test_missed_nested_case_or_duplicate_cannot_hide_behind_equal_counts(tmp_path: Path) -> None:
    report = tmp_path / "report.json"
    data = {"suites": [{"file": "a", "specs": [{"id": "one"}], "suites": [{"specs": [{"id": "two"}]}]}]}
    (tmp_path / "browser.json").write_text(json.dumps(data))
    (tmp_path / "part-1.txt").write_text("a\n")
    report.write_text(json.dumps(data))
    plan.main(tmp_path, ["1", str(report)])
    report.write_text(json.dumps({"specs": [{"id": "one"}, {"id": "one"}]}))
    with pytest.raises(ValueError, match="differs"):
        plan.main(tmp_path, ["1", str(report)])
