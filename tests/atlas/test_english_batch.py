"""Tests for the English batch-size probe (#14568): frozen test set, request layout, scoring, blind sheet."""

from __future__ import annotations

import json
import re
import subprocess
from collections import Counter

import pytest

from scripts.atlas.english_batch import probe

ROWS = probe.load_testset()


def _request(model: str, size: int, index: int = 1) -> probe.Request:
    return next(r for r in probe.plan_requests(ROWS) if (r.model, r.size, r.index) == (model, size, index))


def _sample(name: str) -> str:
    return (probe.SAMPLES / f"{name}.txt").read_text(encoding="utf-8")


def test_edited_testset_is_refused_against_its_frozen_sha(tmp_path):
    """Defect: the test set changes after freezing, so runs would no longer compare the same 200 meanings."""
    assert probe.file_sha256(probe.TESTSET) == probe.TESTSET_SHA.read_text(encoding="utf-8").split()[0]
    edited = tmp_path / "testset.jsonl"
    edited.write_text(probe.TESTSET.read_text(encoding="utf-8").replace("w001", "w999", 1), encoding="utf-8")
    with pytest.raises(SystemExit, match="does not match"):
        probe.load_testset(edited, probe.TESTSET_SHA)


def test_testset_has_the_ordered_mix_from_named_sources_only():
    """Defect: wrong mix, a row from an unnamed or forbidden source (СУМ-11, Russian), or English in the input."""
    assert len(ROWS) == 200
    assert [r["id"] for r in ROWS] == [f"w{n:03d}" for n in range(1, 201)]
    mix = Counter(r["category"] for r in ROWS)
    assert mix["idiom"] == 30 and mix["trap"] == 20
    assert {"noun", "verb", "adjective", "small", "homograph", "polysemy"} <= set(mix)
    for row in ROWS:
        assert row["source"] in probe.SOURCES, row
        assert row["ref"] and "sum11" not in row["ref"] and "/dict/sum/" not in row["ref"], row
        assert not re.search(r"[A-Za-z]", row["word"] + row["class"] + row["meaning"]), row
        if row["category"] == "idiom":
            assert row["source"] == "Фразеологічний словник" and row["ref"].startswith("frazeolohichnyi:")
    verbs = [r for r in ROWS if r["category"] == "verb"]
    assert all("доконаного виду" in r["class"] for r in verbs), "every verb row carries its aspect"
    homographs = Counter(probe.normalize_word(r["word"]) for r in ROWS if r["category"] == "homograph")
    assert all(n == 2 for n in homographs.values()), "homographs come in pairs written alike"


def test_every_size_reads_the_same_rows_in_the_same_order():
    """Defect: a size gets another slice or order of rows, so it could get the easy words."""
    for model in probe.MODELS:
        for size, count, pool in ((200, 1, 200), (100, 2, 200), (50, 4, 200), (25, 4, 100), (10, 10, 100)):
            chunks = [r for r in probe.plan_requests(ROWS) if r.model == model and r.size == size]
            assert len(chunks) == count
            assert [row["id"] for c in chunks for row in c.rows] == [r["id"] for r in ROWS[:pool]]
    assert len(probe.plan_requests(ROWS)) == 42


def test_prompt_lists_each_row_once_without_category_or_source_reference():
    """Defect: the prompt drops or repeats a row, or leaks the test category that the judge keeps private."""
    request = _request("neon", 50, 2)
    prompt = probe.render_prompt(request)
    for row in request.rows:
        assert len(re.findall(rf"^{row['id']} \| ", prompt, flags=re.M)) == 1
        assert row["ref"] not in prompt
    assert not re.search(r"\b(idiom|trap|polysemy|homograph)\b", prompt.split("## Rows")[1])


def test_instruction_examples_give_away_no_test_word():
    """Defect: an example in the model instruction names a test word and so hands over its answer."""
    instruction = probe.normalize_word(probe.INSTRUCTION.read_text(encoding="utf-8"))
    words = set(re.findall(r"[а-яіїєґ']+", instruction))
    leaked = [r["word"] for r in ROWS if r["category"] != "idiom" and probe.normalize_word(r["word"]) in words]
    assert leaked == []


def test_scoring_finds_missing_doubled_swapped_and_empty_answers():
    """Defect: the automatic checks miss a missing, doubled, swapped (echo of another row) or empty answer."""
    neon = probe.score_request(_request("neon", 10), _sample("neon-s010-r01"))
    assert (neon["missing"], neon["doubled"], neon["swapped"], neon["empty"]) == (["w004"], ["w007"], [], [])
    assert neon["not_sure"] == ["w007"] and neon["answers"]["w002"] == {"english": "sail", "alt": "windmill sail"}
    sol = probe.score_request(_request("sol", 10), _sample("sol-s010-r01"))
    assert (sol["missing"], sol["doubled"], sol["swapped"], sol["empty"]) == ([], [], ["w002", "w003"], ["w009"])
    assert set(sol["answers"]) == {f"w{n:03d}" for n in range(1, 11)} - {"w002", "w003", "w009"}
    table_row = probe.score_request(_request("sol", 10), "| w001 | по́ле | field | area of activity | sure |")
    assert table_row["answers"]["w001"] == {"english": "field", "alt": "area of activity"}
    assert table_row["not_sure"] == [], "a Markdown table row keeps its sure flag"


def test_dispatch_routes_each_model_to_its_read_only_account(tmp_path):
    """Defect: a request goes to the wrong harness or account, or runs with write access."""
    neon = probe.dispatch_argv(_request("neon", 10), tmp_path / "p.md", "eb-x", "py", dry_run=False)
    sol = probe.dispatch_argv(_request("sol", 10), tmp_path / "p.md", "eb-y", "py", dry_run=True)
    joined_neon, joined_sol = " ".join(neon), " ".join(sol)
    assert "--agent agy --model gemini-4-neon-high --agy-account b" in joined_neon
    assert "--agent codex --model gpt-6.2-sol --codex-account b-sub" in joined_sol
    assert all("--mode read-only" in j for j in (joined_neon, joined_sol))
    assert "--dry-run" in sol and "--dry-run" not in neon


def test_dry_run_starts_nothing_and_scores_the_stored_samples(tmp_path):
    """Defect: a dry run waits on or starts real tasks, or its stored samples do not reach the table."""
    calls: list[list[str]] = []

    def fake(argv: list[str]) -> subprocess.CompletedProcess:
        calls.append(argv)
        return subprocess.CompletedProcess(argv, 0, stdout='{"worktree": "x"}', stderr="")

    requests = probe.plan_requests(ROWS)
    for model in probe.MODELS:
        chosen = [r for r in requests if r.model == model and r.size == 10]
        probe.run(chosen, tmp_path, python="py", label="t", dry_run=True, runner=fake)
    assert len(calls) == 20 and all("--dry-run" in c and "wait" not in c for c in calls)
    table = probe.build_table(requests, probe.load_results(tmp_path, requests))
    neon_row = next(line for line in table.splitlines() if line.startswith("| neon | 10 |"))
    cells = [c.strip() for c in neon_row.strip("|").split("|")]
    assert cells[2:9] == ["10", "100", "9", "91", "1", "0", "0"]  # 9 unsent requests count as missing
    assert cells[13:15] == ["4,200,000", "150"]  # stored sample record: 42,000 tokens, 90 s for 10 rows


def test_live_run_waits_with_the_nonce_and_stores_the_sealed_reply(tmp_path):
    """Defect: the reply of a finished task is not collected, or is read without its run identity."""
    calls: list[list[str]] = []
    record = {"status": "done", "duration_s": 60, "usage": {"total_tokens": 5000}, "result": _sample("sol-s010-r01")}

    def fake(argv: list[str]) -> subprocess.CompletedProcess:
        calls.append(argv)
        if "wait" in argv:
            return subprocess.CompletedProcess(argv, 0, stdout=json.dumps(record), stderr="")
        task_id = argv[argv.index("--task-id") + 1]  # the dispatcher prints the task id, then the run nonce
        return subprocess.CompletedProcess(argv, 0, stdout=f"{task_id}\n{'a1' * 16}\n", stderr="admitted\n")

    request = _request("sol", 10)
    probe.run([request], tmp_path, python="py", label="t", dry_run=False, runner=fake)
    assert calls[1][1:6] == ["-I", "-m", "lu_machinery.dispatch", "wait", "eb-t-sol-s010-r01"]
    assert calls[1][-2:] == ["--run-nonce", "a1" * 16]
    assert "--reply" in calls[1]
    results = probe.load_results(tmp_path, [request])
    assert results[request.name]["swapped"] == ["w002", "w003"] and results[request.name]["tokens"] == 5000

    # A starter that is not the task's parent gets no sealed reply; the record's result file is read instead.
    result_file = tmp_path / "task.result"
    result_file.write_text(_sample("neon-s010-r01"), encoding="utf-8")
    record.pop("result")
    record.update({"result_unavailable": "caller_not_parent", "result_file": str(result_file)})
    neon = _request("neon", 10)
    probe.run([neon], tmp_path, python="py", label="t", dry_run=False, runner=fake)
    assert probe.load_results(tmp_path, [neon])[neon.name]["missing"] == ["w004"]

    # A task that did not finish gives no reply, even when a result file is named.
    record["status"] = "failed"
    (tmp_path / "replies" / f"{neon.name}.txt").unlink()
    probe.run([neon], tmp_path, python="py", label="t", dry_run=False, runner=fake)
    assert neon.name not in probe.load_results(tmp_path, [neon])


def test_malformed_stored_rows_are_refused_with_their_line(tmp_path):
    """Defect: a malformed test-set or control line is indexed anyway and fails with a bare traceback."""
    bad = tmp_path / "rows.jsonl"
    bad.write_text('{"id": "w001", "english": "red", "verdict": "ok"}\n["w002"]\n', encoding="utf-8")
    with pytest.raises(SystemExit, match=r"rows.jsonl:2: needs string fields"):
        probe.read_jsonl(bad, ("id", "english", "verdict"))
    (tmp_path / "record.json").write_text("[1, 2]", encoding="utf-8")
    assert probe.read_json_object(tmp_path / "record.json") == {}


def test_dispatcher_timeout_counts_as_a_failed_call(monkeypatch):
    """Defect: an expired dispatcher call crashes or hangs the run instead of counting as a failed request."""

    def expire(argv, **kwargs):
        raise subprocess.TimeoutExpired(argv, kwargs["timeout"])

    monkeypatch.setattr(probe.subprocess, "run", expire)
    assert probe._run_bounded(["py", "-I", "-m", "lu_machinery.dispatch", "wait", "x"]).returncode == 124


def test_blind_sheet_hides_model_and_size_and_checks_the_reader(tmp_path):
    """Defect: the sheet shows which model or size answered, or verdicts are not credited back to the runs."""
    requests = probe.plan_requests(ROWS)
    for name in ("neon-s010-r01", "sol-s010-r01"):
        (tmp_path / "replies").mkdir(exist_ok=True)
        (tmp_path / "replies" / f"{name}.txt").write_text(_sample(name), encoding="utf-8")
    results = probe.load_results(tmp_path, requests)
    controls = [json.loads(x) for x in probe.CONTROLS.read_text(encoding="utf-8").splitlines()]
    assert len(controls) == 40 and {c["verdict"] for c in controls} == set(probe.VERDICTS)
    sheet, key_path = tmp_path / "sheet.tsv", tmp_path / "key.json"
    probe.write_sheet(ROWS, requests, results, controls, sheet, key_path)
    text = sheet.read_text(encoding="utf-8")
    assert not re.search(r"neon|sol|s0\d\d|gemini|gpt", text, flags=re.I)
    key = json.loads(key_path.read_text(encoding="utf-8"))
    assert sum(1 for k in key.values() if k["control"]) == 40

    lines = text.splitlines()
    header = lines[0].split("\t")
    filled = [lines[0]]
    for line in lines[1:]:
        cells = line.split("\t")
        entry = key[cells[header.index("answer_id")]]
        cells[header.index("verdict")] = entry["control"] or ("wrong" if cells[header.index("english")] == "seed"
                                                              else "ok")
        filled.append("\t".join(cells))
    sheet.write_text("\n".join(filled) + "\n", encoding="utf-8")
    table = probe.build_table(requests, results, probe.read_verdicts(sheet), key)
    rows = {line.split("|")[1].strip(): line for line in table.splitlines() if line.startswith("| ")
            and "| 10 |" in line}
    assert [c.strip() for c in rows["neon"].split("|")[10:12]] == ["1", "0"]  # w010 "seed" judged wrong
    assert "Reader control: 40/40" in table
