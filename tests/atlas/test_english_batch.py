"""Tests for the English batch-size probe (#14568): frozen test set, request layout, scoring, blind sheet."""

from __future__ import annotations

import json
import re
from collections import Counter

import pytest

from scripts.atlas.english_batch import probe

ROWS = probe.load_testset()


def _request(model: str, size: int, index: int = 1) -> probe.Request:
    return next(r for r in probe.plan_requests(ROWS) if (r.model, r.size, r.index) == (model, size, index))


def _sample(name: str) -> str:
    return (probe.SAMPLES / f"sample-{name}.result").read_text(encoding="utf-8")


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


def test_every_size_reads_the_same_first_hundred_rows_in_the_same_order():
    """Defect: a size gets another slice or order of rows, so it could get the easy words."""
    for model in probe.MODELS:
        for size, count, pool in ((200, 1, 200), (100, 1, 100), (50, 2, 100), (25, 4, 100), (10, 10, 100)):
            chunks = [r for r in probe.plan_requests(ROWS) if r.model == model and r.size == size]
            assert len(chunks) == count
            assert [row["id"] for c in chunks for row in c.rows] == [r["id"] for r in ROWS[:pool]]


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


def test_orders_are_complete_briefs_and_leave_out_the_follow_up_size(tmp_path, capsys):
    """Defect: an order lacks the instruction or a row, or the command orders size 10 before it is asked for."""
    assert probe.main(["orders", "--run", "t1", "--out", str(tmp_path)]) == 0
    files = {p.stem: p.read_text(encoding="utf-8") for p in tmp_path.iterdir()}
    planned = [r for r in probe.plan_requests(ROWS) if r.size != 10]
    assert set(files) == {f"t1-{r.name}" for r in planned} and len(files) == 16
    for request in planned:
        text = files[f"t1-{request.name}"]
        assert probe.INSTRUCTION.read_text(encoding="utf-8").strip() in text
        assert re.findall(r"^(w\d{3}) \| ", text, flags=re.M) == [r["id"] for r in request.rows]
    assert "t1-sol-s025-r04.md\tgpt-6.2-sol" in capsys.readouterr().out


def _store(folder, stem: str, reply: str, **changes) -> None:
    record = {"task_id": stem, "model": "gemini-4-neon-high", "status": "done", "duration_s": 60,
              "usage": {"input_tokens": 4000, "output_tokens": 1000}, **changes}
    (folder / f"{stem}.json").write_text(json.dumps(record), encoding="utf-8")
    (folder / f"{stem}.result").write_text(reply, encoding="utf-8")


def _cells(table: str, model: str, size: int, span: str) -> dict[str, str]:
    lines = [[c.strip() for c in line.strip("|").split("|")] for line in table.splitlines() if line.startswith("|")]
    return next(dict(zip(lines[0], row, strict=True)) for row in lines[2:] if row[:3] == [model, str(size), span])


def test_answers_from_another_run_are_named_and_not_scored(tmp_path):
    """Defect: an answer of another run or model, or one without a task record, is scored as this run's answer."""
    reply, requests = _sample("neon-s010-r01"), probe.plan_requests(ROWS)
    _store(tmp_path, "old-neon-s010-r01", reply)
    _store(tmp_path, "t1-neon-s010-r02", reply, model="gpt-6.2-sol")
    (tmp_path / "t1-neon-s010-r03.result").write_text(reply, encoding="utf-8")
    results, strays = probe.read_answers(tmp_path, "t1", requests)
    assert results == {} and strays == ["old-neon-s010-r01", "t1-neon-s010-r02", "t1-neon-s010-r03"]
    assert all(stem in probe.build_table(requests, results, strays) for stem in strays)

    # The right record with the lines of another request: all ten are missing, and the other ids are foreign.
    _store(tmp_path, "t1-neon-s010-r04", reply)
    results, _ = probe.read_answers(tmp_path, "t1", requests)
    cells = _cells(probe.build_table(requests, results), "neon", 10, "w001–w100")
    assert (cells["requests"], cells["answered"], cells["missing"], cells["foreign"]) == ("1/10", "0", "100", "9")


def test_a_second_try_replaces_a_failed_one_but_never_a_finished_one(tmp_path):
    """Defect: a failed task's text is scored, a repeated order is lost, or one of two finished answers wins silently."""
    reply, requests = _sample("neon-s010-r01"), probe.plan_requests(ROWS)
    _store(tmp_path, "t1-neon-s010-r01", "w001 | cut off", status="failed")
    assert probe.read_answers(tmp_path, "t1", requests) == ({}, [])
    _store(tmp_path, "t1-neon-s010-r01-2", reply)
    results, _ = probe.read_answers(tmp_path, "t1", requests)
    assert results["neon-s010-r01"]["missing"] == ["w004"] and results["neon-s010-r01"]["tokens"] == 5000
    _store(tmp_path, "t1-neon-s010-r01-3", reply)
    with pytest.raises(SystemExit, match="second finished answer to neon-s010-r01"):
        probe.read_answers(tmp_path, "t1", requests)


def test_table_command_scores_the_stored_samples(capsys):
    """Defect: a missing, doubled, swapped or empty answer in a stored reply does not reach the table."""
    assert probe.main(["table", "--run", "sample", "--answers", str(probe.SAMPLES)]) == 0
    table = capsys.readouterr().out
    neon, sol = (_cells(table, model, 10, "w001–w100") for model in ("neon", "sol"))
    fields = ("requests", "answered", "missing", "doubled", "swapped", "empty", "faults")
    assert [neon[f] for f in fields] == ["1/10", "9", "91", "1", "0", "0", "91"]  # 90 rows have no answer yet
    assert [sol[f] for f in fields] == ["1/10", "7", "90", "0", "2", "1", "93"]
    assert (neon["tokens / 1000"], neon["minutes / 1000"]) == ("4,200,000", "150")


def test_size_200_is_compared_on_the_shared_rows_only(tmp_path):
    """Defect: faults in rows 101 to 200, which no other size answers, count against size 200 in the comparison."""
    lines = [f"{r['id']} | {r['word']} | x |  | sure" for r in ROWS if r["id"] not in ("w005", "w150", "w151")]
    _store(tmp_path, "t1-neon-s200-r01", "\n".join(lines))
    requests = probe.plan_requests(ROWS)
    table = probe.build_table(requests, probe.read_answers(tmp_path, "t1", requests)[0])
    assert [_cells(table, "neon", 200, span)["faults"] for span in ("w001–w100", "w101–w200")] == ["1", "2"]


def test_malformed_stored_rows_are_refused_with_their_line(tmp_path):
    """Defect: a malformed test-set line, control line or sheet key is indexed anyway and fails with a bare traceback."""
    bad = tmp_path / "rows.jsonl"
    bad.write_text('{"id": "w001", "english": "red", "verdict": "ok"}\n["w002"]\n', encoding="utf-8")
    with pytest.raises(SystemExit, match=r"rows.jsonl:2: needs string fields"):
        probe.read_jsonl(bad, ("id", "english", "verdict"))
    (tmp_path / "record.json").write_text("[1, 2]", encoding="utf-8")
    assert probe.read_json_object(tmp_path / "record.json") == {}
    with pytest.raises(SystemExit, match="not a sheet key"):
        probe.main(["table", "--run", "sample", "--answers", str(probe.SAMPLES), "--key", str(tmp_path / "record.json")])


def test_blind_sheet_hides_model_and_size_and_checks_the_reader(tmp_path):
    """Defect: the sheet shows which model or size answered, or verdicts are not credited back to the runs."""
    requests = probe.plan_requests(ROWS)
    results, _ = probe.read_answers(probe.SAMPLES, "sample", requests)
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
    table = probe.build_table(requests, results, (), probe.read_verdicts(sheet), key)
    neon = _cells(table, "neon", 10, "w001–w100")
    assert (neon["wrong"], neon["thin"], neon["faults"]) == ("1", "0", "92")  # w010 "seed" judged wrong
    assert "Reader control: 40/40" in table and f"0 of {len(key)} answers have no verdict" in table
