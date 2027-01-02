"""End-to-end tests for the public, portable Ukrainian Data Foundry CLI."""

from __future__ import annotations

import copy
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from scripts.projects.open_model_data import foundry_cli as foundry
from scripts.projects.open_model_data import model_view_exporter as exporter
from scripts.projects.open_model_data.paths import REGISTRY_OPEN_MODEL_DATA_DIR

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = REGISTRY_OPEN_MODEL_DATA_DIR / "examples/portable-corpus-v1.jsonl"
COST = REGISTRY_OPEN_MODEL_DATA_DIR / "examples/portable-cost-v1.json"


def read_jsonl(path: Path) -> list[dict[str, object]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def write_jsonl(path: Path, rows: list[dict[str, object]]) -> None:
    path.write_text("".join(foundry.canonical_json(row) + "\n" for row in rows), encoding="utf-8")


def sample_records() -> list[dict[str, object]]:
    return read_jsonl(EXAMPLE)


def run_example(tmp_path: Path, suffix: str) -> foundry.PreparedRun:
    return foundry.prepare(
        input_path=EXAMPLE,
        output_dir=tmp_path / suffix,
        max_records=100,
        evaluation_artifacts=(),
        tokenizer_path=None,
        tokenizer_identifier=None,
        tokenizer_revision=None,
        cost_path=COST,
    )


def test_portable_contracts_are_strict_and_meta_valid() -> None:
    for path in (foundry.INPUT_SCHEMA, foundry.RECEIPT_SCHEMA):
        schema = json.loads(path.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        assert schema["additionalProperties"] is False


def test_example_runs_end_to_end_without_model_or_private_database(tmp_path: Path) -> None:
    result = run_example(tmp_path, "run")
    receipt = result.receipt

    assert receipt["input"]["records"] == 8
    assert receipt["capability_summary"]["local_model_learning"] == {
        "allowed": 7,
        "denied": 1,
        "unknown": 0,
        "not_applicable": 0,
    }
    assert receipt["views"]["canonical_records"]["records"] == 8
    assert receipt["views"]["faithful_source"]["records"] == 7
    assert receipt["views"]["modern_learning"]["records"] == 5
    assert receipt["views"]["silver_correction"]["records"] == 1
    assert receipt["views"]["preference"]["records"] == 1
    assert receipt["views"]["heldout_evaluation"]["records"] == 1
    assert receipt["evidence_summary"]["by_track"]["calques"] >= 1
    assert receipt["evidence_summary"]["by_track"]["quoted_russian"] >= 1
    assert receipt["evidence_summary"]["by_track"]["historical_archaic"] >= 1
    assert receipt["evaluation_firewall"]["learning_views_contain_matched_records"] is False
    assert receipt["recipe"]["training_authorized"] is False
    assert receipt["cost"]["results"] == {
        "wall_clock_hours": "2.777778",
        "compute_usd": "6.944444",
        "storage_usd": "1.000000",
        "evaluation_usd": "2.000000",
        "failed_run_allowance_usd": "0.994444",
        "total_usd": "10.938889",
    }
    assert receipt["safety"] == {
        "original_text_preserved": True,
        "automatic_rewrite_performed": False,
        "model_call_performed": False,
        "model_download_performed": False,
        "training_performed": False,
        "optimizer_executed": False,
        "adapter_created": False,
        "weights_uploaded": False,
        "closed_api_required": False,
        "publication_authorized": False,
    }

    input_by_id = {row["record_id"]: row for row in sample_records()}
    canonical_by_id = {row["record_id"]: row for row in read_jsonl(result.output_dir / "canonical-records.jsonl")}
    assert set(input_by_id) == set(canonical_by_id)
    for record_id, source in input_by_id.items():
        assert canonical_by_id[record_id]["original_text"] == source["text"]
        assert canonical_by_id[record_id]["source"]["locators"] == source["source"]["locators"]

    modern_by_id = {row["record_id"]: row for row in read_jsonl(result.output_dir / "modern-learning.jsonl")}
    assert "example.dialect" not in modern_by_id
    assert "example.historical" not in modern_by_id
    assert modern_by_id["example.russian-interference"]["character_mask_spans"]
    assert modern_by_id["example.quoted-russian"]["character_mask_spans"] == []


def test_outputs_are_byte_stable_and_self_verifying(tmp_path: Path) -> None:
    first = run_example(tmp_path, "first")
    second = run_example(tmp_path, "second")

    assert first.receipt == second.receipt
    for artifact in first.receipt["reproduction"]["artifacts"].values():
        logical_path = artifact["logical_path"]
        assert (first.output_dir / logical_path).read_bytes() == (second.output_dir / logical_path).read_bytes()
    verification = foundry.verify(first.output_dir)
    assert verification["status"] == "passed"
    assert verification["artifacts_checked"] == len(first.receipt["reproduction"]["artifacts"])

    with (first.output_dir / "faithful-source.jsonl").open("a", encoding="utf-8") as handle:
        handle.write("{}\n")
    with pytest.raises(foundry.FoundryError, match="hash mismatch") as exc_info:
        foundry.verify(first.output_dir)
    assert exc_info.value.code == "FNDY-E007"


def test_exact_eval_text_is_denied_from_every_learning_view(tmp_path: Path) -> None:
    record = copy.deepcopy(sample_records()[0])
    evaluation_text = exporter.v011_items(foundry.DEFAULT_V011_MANIFEST)[0]["source"]
    record["record_id"] = "consumer.eval-contamination"
    record["text"] = evaluation_text
    record["evidence"] = []
    input_path = tmp_path / "input.jsonl"
    write_jsonl(input_path, [record])

    result = foundry.prepare(
        input_path=input_path,
        output_dir=tmp_path / "out",
        max_records=1,
        evaluation_artifacts=(),
        tokenizer_path=None,
        tokenizer_identifier=None,
        tokenizer_revision=None,
        cost_path=None,
    )

    assert result.receipt["evaluation_firewall"]["matched_records"] == 1
    assert result.receipt["views"]["faithful_source"]["records"] == 0
    assert result.receipt["views"]["modern_learning"]["records"] == 0
    filter_row = read_jsonl(result.output_dir / "quality-filter.jsonl")[0]
    assert filter_row["evaluation_firewall_matched"] is True
    assert filter_row["automatic_deletion_authorized"] is False


def test_allowed_capability_requires_its_own_evidence(tmp_path: Path) -> None:
    record = sample_records()[0]
    record["capabilities"]["dataset_publication"]["evidence"] = []
    input_path = tmp_path / "input.jsonl"
    write_jsonl(input_path, [record])

    with pytest.raises(foundry.FoundryError, match="allows dataset_publication without evidence") as exc_info:
        foundry.read_records(input_path, max_records=1)
    assert exc_info.value.code == "FNDY-E002"


def _records_by_id() -> dict[str, dict[str, object]]:
    return {str(row["record_id"]): row for row in sample_records()}


def _evaluation_copy(record: dict[str, object], *, text: str) -> dict[str, object]:
    held_out = copy.deepcopy(record)
    held_out["record_id"] = f"{record['record_id']}.heldout"
    held_out["text"] = text
    held_out["usage_role"] = "evaluation_only"
    held_out["evidence"] = []
    held_out.pop("corrections", None)
    return held_out


def _learning_view_texts(output_dir: Path) -> list[str]:
    values: list[str] = []
    for name in foundry.LEARNING_VIEWS:
        for row in read_jsonl(output_dir / foundry.VIEW_FILES[name]):
            values.extend(str(row[field]) for field in foundry.LEARNING_TEXT_FIELDS if field in row)
    return values


def _positive_controls(excluded_id: str) -> list[dict[str, object]]:
    """Return unrelated learning-candidate controls with non-empty coverage of all four learning views."""
    controls = [
        copy.deepcopy(row)
        for row in sample_records()
        if row["usage_role"] == "learning_candidate" and row["record_id"] != excluded_id
    ]
    if not any(row.get("corrections") for row in controls):
        for row in controls:
            if row["record_id"] == "example.russian-interference":
                text = str(row["text"])
                start = text.index("звучит")
                row["corrections"] = [
                    {
                        "start_char": start,
                        "end_char": start + len("звучит"),
                        "replacement": "звучить",
                        "track": "russian_interference",
                        "evidence_grade": "source_backed_silver",
                        "evidence": list(row["source"]["locators"]),
                    }
                ]
                break
    return controls


def _prepare_rows(
    tmp_path: Path,
    name: str,
    rows: list[dict[str, object]],
    *,
    evaluation_artifacts: tuple[Path, ...] = (),
) -> foundry.PreparedRun:
    input_path = tmp_path / f"{name}.jsonl"
    write_jsonl(input_path, rows)
    return foundry.prepare(
        input_path=input_path,
        output_dir=tmp_path / name,
        max_records=len(rows),
        evaluation_artifacts=evaluation_artifacts,
        tokenizer_path=None,
        tokenizer_identifier=None,
        tokenizer_revision=None,
        cost_path=None,
    )


@pytest.mark.parametrize("evaluation_first", [False, True], ids=["learning-first", "evaluation-first"])
@pytest.mark.parametrize(
    ("record_id", "copy_kind"),
    [
        ("example.clean-modern", "exact"),
        ("example.clean-modern", "normalized"),
        ("example.clean-modern", "near"),
        ("example.calque", "correction"),
    ],
    ids=["exact", "normalized", "near-one-character-more", "exact-with-corrections"],
)
def test_input_evaluation_text_never_reaches_a_learning_view(
    tmp_path: Path, record_id: str, copy_kind: str, evaluation_first: bool
) -> None:
    """An evaluation-only input text and its normalized or near copy leave every learning view, in either order.

    The other eligible example records are an unrelated positive control: all
    four learning views stay non-empty and byte-identical to a run without the
    contaminated pair, so over-broad removal fails as well as a leak.
    """
    learning = copy.deepcopy(_records_by_id()[record_id])
    evaluation_text = str(learning["text"])
    if copy_kind == "normalized":
        learning["text"] = "\u00a0" + evaluation_text.upper().replace(" ", "  ") + "\u00a0"
        learning["evidence"] = []
        assert learning["text"] != evaluation_text
        assert exporter.normalize_text(str(learning["text"])) == exporter.normalize_text(evaluation_text)
    elif copy_kind == "near":
        learning["text"] = evaluation_text + "!"
        assert exporter.normalize_text(str(learning["text"])) != exporter.normalize_text(evaluation_text)
    held_out = _evaluation_copy(learning, text=evaluation_text)
    controls = _positive_controls(record_id)
    pair = [held_out, learning] if evaluation_first else [learning, held_out]

    control_only = _prepare_rows(tmp_path, "control-only", controls)
    result = _prepare_rows(tmp_path, "out", [*controls[:1], *pair, *controls[1:]])

    normalized = {exporter.normalize_text(evaluation_text), exporter.normalize_text(str(learning["text"]))}
    assert not normalized & {exporter.normalize_text(value) for value in _learning_view_texts(result.output_dir)}
    for name in foundry.LEARNING_VIEWS:
        assert control_only.receipt["views"][name]["records"] > 0
        filename = foundry.VIEW_FILES[name]
        assert (result.output_dir / filename).read_bytes() == (control_only.output_dir / filename).read_bytes()
    canonical = {row["record_id"]: row for row in read_jsonl(result.output_dir / "canonical-records.jsonl")}
    assert canonical[learning["record_id"]]["evaluation_firewall"]["matched"] is True
    assert canonical[learning["record_id"]]["evaluation_firewall"]["registry"] == foundry.INPUT_EVALUATION_REGISTRY
    firewall = result.receipt["evaluation_firewall"]
    assert firewall["input_evaluation_records"] == 1
    assert firewall["removed_from_learning"]["records"] == 1
    assert firewall["learning_views_contain_matched_records"] is False
    assert [row["record_id"] for row in read_jsonl(result.output_dir / "heldout-evaluation.jsonl")] == [
        held_out["record_id"]
    ]
    assert foundry.verify(result.output_dir)["status"] == "passed"


@pytest.mark.parametrize("evaluation_first", [False, True], ids=["learning-first", "evaluation-first"])
def test_input_evaluation_correction_target_excluded_while_positive_controls_survive(
    tmp_path: Path, evaluation_first: bool
) -> None:
    """A correction whose corrected text matches an evaluation-only input leaves correction views in either order.

    Unrelated positive-control records stay byte-identical in correction and
    preference views, while the uncontaminated base record remains in faithful
    and modern views.
    """
    base = copy.deepcopy(_records_by_id()["example.calque"])
    base["record_id"] = "example.correction-target-leak"
    base["text"] = "Учні довго готувалися до виступу."
    base["evidence"] = []
    start = base["text"].index("виступу")
    replacement = "великої міжнародної наукової конференції у Львові"
    base["corrections"] = [
        {
            "start_char": start,
            "end_char": start + len("виступу"),
            "replacement": replacement,
            "track": "calques",
            "evidence_grade": "source_backed_silver",
            "evidence": list(base["source"]["locators"]),
        }
    ]
    corrected_text = base["text"][:start] + replacement + base["text"][start + len("виступу") :]
    held_out = _evaluation_copy(base, text=corrected_text)
    controls = _positive_controls("")
    base_without_correction = copy.deepcopy(base)
    correction = base_without_correction.pop("corrections")[0]
    base_without_correction["evidence"] = [
        {
            "track": correction["track"],
            "start_char": correction["start_char"],
            "end_char": correction["end_char"],
            "route": "candidate_error",
            "evidence_grade": correction["evidence_grade"],
            "sources": correction["evidence"],
            "note": "consumer-supplied correction evidence; emitted as silver unless separately qualified",
        }
    ]

    expected_controls = _prepare_rows(tmp_path, "control-only", [*controls[:1], base_without_correction, *controls[1:]])
    pair = [held_out, base] if evaluation_first else [base, held_out]
    result = _prepare_rows(tmp_path, "out", [*controls[:1], *pair, *controls[1:]])

    assert exporter.normalize_text(corrected_text) not in {
        exporter.normalize_text(value) for value in _learning_view_texts(result.output_dir)
    }
    for name in foundry.LEARNING_VIEWS:
        assert expected_controls.receipt["views"][name]["records"] > 0
        filename = foundry.VIEW_FILES[name]
        assert (result.output_dir / filename).read_bytes() == (expected_controls.output_dir / filename).read_bytes()
    assert result.receipt["evaluation_firewall"]["removed_from_learning"]["correction_records"] == 1
    assert foundry.verify(result.output_dir)["status"] == "passed"


def _rehash_view(output_dir: Path, name: str) -> None:
    receipt_path = output_dir / "run-receipt.json"
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    path = output_dir / foundry.VIEW_FILES[name]
    artifact = {
        "logical_path": path.name,
        "bytes": path.stat().st_size,
        "records": len(read_jsonl(path)),
        "sha256": foundry.sha256_file(path),
    }
    receipt["views"][name] = artifact
    receipt["reproduction"]["artifacts"][name] = artifact
    receipt_path.write_text(foundry.canonical_json(receipt) + "\n", encoding="utf-8")


@pytest.mark.parametrize("source", ["heldout-view", "frozen-registry"])
def test_verify_fails_when_a_learning_view_holds_an_evaluation_text(tmp_path: Path, source: str) -> None:
    """A consistently hashed output that still carries an evaluation text fails verification."""
    result = run_example(tmp_path, "run")
    if source == "heldout-view":
        text = str(read_jsonl(result.output_dir / "heldout-evaluation.jsonl")[0]["text"])
    else:
        text = str(exporter.v011_items(foundry.DEFAULT_V011_MANIFEST)[0]["source"])
    rows = read_jsonl(result.output_dir / "faithful-source.jsonl")
    leaked = copy.deepcopy(rows[0])
    leaked["record_id"] = "tampered.evaluation-text"
    leaked["text"] = text
    write_jsonl(result.output_dir / "faithful-source.jsonl", [*rows, leaked])
    _rehash_view(result.output_dir, "faithful_source")

    with pytest.raises(foundry.FoundryError, match="evaluation text found in learning views") as exc_info:
        foundry.verify(result.output_dir)
    assert exc_info.value.code == "FNDY-E008"


def test_verify_reads_a_learning_view_whose_text_holds_a_unicode_line_separator(tmp_path: Path) -> None:
    """A row whose text holds U+2028 stays one JSON row when verify rereads the views."""
    record = copy.deepcopy(_records_by_id()["example.clean-modern"])
    record["text"] = str(record["text"]).replace(" ", "\u2028", 1)
    input_path = tmp_path / "input.jsonl"
    write_jsonl(input_path, [record])

    result = foundry.prepare(
        input_path=input_path,
        output_dir=tmp_path / "out",
        max_records=1,
        evaluation_artifacts=(),
        tokenizer_path=None,
        tokenizer_identifier=None,
        tokenizer_revision=None,
        cost_path=None,
    )

    assert result.receipt["views"]["faithful_source"]["records"] == 1
    assert foundry.verify(result.output_dir)["status"] == "passed"


def test_verify_accepts_clean_matching_extras_and_rejects_missing_changed_substituted_or_unreadable(
    tmp_path: Path,
) -> None:
    """verify requires the exact extra evaluation artifacts from prepare and fails closed on drift or unreadable inputs."""
    learning_rows = [row for row in sample_records() if row["usage_role"] == "learning_candidate"]
    clean_text = str(_records_by_id()["example.clean-modern"]["text"])
    extra_one = tmp_path / "extra-one.jsonl"
    extra_two = tmp_path / "extra-two.jsonl"
    write_jsonl(extra_one, [{"source": clean_text}])
    write_jsonl(extra_two, [{"source": "Непов'язаний контрольний рядок для додаткового файлу оцінювання."}])

    prepared = _prepare_rows(tmp_path, "with-extras", learning_rows, evaluation_artifacts=(extra_one, extra_two))
    default_run = _prepare_rows(tmp_path, "default-only", learning_rows)

    assert prepared.receipt["views"]["faithful_source"]["records"] == 6
    assert "example.clean-modern" not in {
        row["record_id"] for row in read_jsonl(prepared.output_dir / "faithful-source.jsonl")
    }
    receipt_text = (prepared.output_dir / "run-receipt.json").read_text(encoding="utf-8")
    assert str(tmp_path) not in receipt_text
    assert clean_text not in receipt_text

    # Clean matching extras pass regardless of repetition order and never expose host paths.
    verified = foundry.verify(prepared.output_dir, evaluation_artifacts=(extra_two, extra_one))
    assert verified["status"] == "passed"
    assert verified["evaluation_artifacts_checked"] == len(prepared.receipt["evaluation_firewall"]["artifacts"])
    assert str(tmp_path) not in foundry.canonical_json(verified)

    # Missing extras fail closed.
    with pytest.raises(foundry.FoundryError, match="evaluation exclusion") as exc_missing:
        foundry.verify(prepared.output_dir)
    assert exc_missing.value.code == "FNDY-E007"
    assert str(tmp_path) not in str(exc_missing.value)

    with pytest.raises(foundry.FoundryError, match="evaluation exclusion") as exc_partial:
        foundry.verify(prepared.output_dir, evaluation_artifacts=(extra_one,))
    assert exc_partial.value.code == "FNDY-E007"

    # Unexpected extra on a default-only receipt fails closed.
    with pytest.raises(foundry.FoundryError, match="evaluation exclusion") as exc_unexpected:
        foundry.verify(default_run.output_dir, evaluation_artifacts=(extra_one,))
    assert exc_unexpected.value.code == "FNDY-E007"

    # Substituted file (different content, or identical content at a different path/suffix) fails closed.
    substituted_diff = tmp_path / "substituted-diff.jsonl"
    write_jsonl(substituted_diff, [{"source": "Інший текст оцінювання, що не збігається з оригіналом."}])
    with pytest.raises(foundry.FoundryError, match="evaluation exclusion") as exc_sub_diff:
        foundry.verify(prepared.output_dir, evaluation_artifacts=(substituted_diff, extra_two))
    assert exc_sub_diff.value.code == "FNDY-E007"

    substituted_copy = tmp_path / "extra-one-copy.txt"
    substituted_copy.write_bytes(extra_one.read_bytes())
    with pytest.raises(foundry.FoundryError, match="evaluation exclusion") as exc_sub_copy:
        foundry.verify(prepared.output_dir, evaluation_artifacts=(substituted_copy, extra_two))
    assert exc_sub_copy.value.code == "FNDY-E007"

    # Nonexistent, directory, and non-UTF-8 inputs fail closed without exposing host paths.
    with pytest.raises(foundry.FoundryError) as exc_nonexistent:
        foundry.verify(prepared.output_dir, evaluation_artifacts=(tmp_path / "does-not-exist.jsonl", extra_two))
    assert exc_nonexistent.value.code == "FNDY-E003"
    assert str(tmp_path) not in str(exc_nonexistent.value)

    bad_utf8 = tmp_path / "bad-utf8.txt"
    bad_utf8.write_bytes(b"\xff\xfe\x00\x80")
    with pytest.raises(foundry.FoundryError) as exc_bad_utf8:
        foundry.verify(prepared.output_dir, evaluation_artifacts=(bad_utf8, extra_two))
    assert exc_bad_utf8.value.code == "FNDY-E003"
    assert str(tmp_path) not in str(exc_bad_utf8.value)

    if os.geteuid() != 0:
        unreadable = tmp_path / "unreadable.jsonl"
        unreadable.write_bytes(extra_one.read_bytes())
        unreadable.chmod(0o000)
        try:
            with pytest.raises(foundry.FoundryError) as exc_unreadable:
                foundry.verify(prepared.output_dir, evaluation_artifacts=(unreadable, extra_two))
            assert exc_unreadable.value.code == "FNDY-E003"
            assert str(tmp_path) not in str(exc_unreadable.value)
        finally:
            unreadable.chmod(0o600)

    # Mutating a matching extra in place changes its content digest and fails closed.
    write_jsonl(extra_one, [{"source": clean_text + " змінено"}])
    with pytest.raises(foundry.FoundryError, match="evaluation exclusion") as exc_changed:
        foundry.verify(prepared.output_dir, evaluation_artifacts=(extra_one, extra_two))
    assert exc_changed.value.code == "FNDY-E007"


def test_verify_rejects_tampered_learning_view_matching_extra_evaluation_artifact(tmp_path: Path) -> None:
    """Restoring a record excluded by an extra evaluation artifact fails verify even with consistent hashes."""
    learning_rows = [row for row in sample_records() if row["usage_role"] == "learning_candidate"]
    clean_text = str(_records_by_id()["example.clean-modern"]["text"])
    extra = tmp_path / "extra-eval.jsonl"
    write_jsonl(extra, [{"source": clean_text}])

    without_extra = _prepare_rows(tmp_path, "without-extra", learning_rows)
    with_extra = _prepare_rows(tmp_path, "with-extra", learning_rows, evaluation_artifacts=(extra,))
    assert without_extra.receipt["views"]["faithful_source"]["records"] == 7
    assert with_extra.receipt["views"]["faithful_source"]["records"] == 6

    shutil.copyfile(without_extra.output_dir / "faithful-source.jsonl", with_extra.output_dir / "faithful-source.jsonl")
    _rehash_view(with_extra.output_dir, "faithful_source")

    # Omitting the extra fails registry parity; supplying the matching extra independently rejects the overlap.
    with pytest.raises(foundry.FoundryError, match="evaluation exclusion") as exc_missing:
        foundry.verify(with_extra.output_dir)
    assert exc_missing.value.code == "FNDY-E007"

    with pytest.raises(foundry.FoundryError, match="evaluation text found in learning views") as exc_overlap:
        foundry.verify(with_extra.output_dir, evaluation_artifacts=(extra,))
    assert exc_overlap.value.code == "FNDY-E008"


def test_verify_rejects_canonical_and_heldout_evaluation_mismatch(tmp_path: Path) -> None:
    """verify independently compares canonical evaluation_only IDs, texts, and hashes against heldout_evaluation."""
    records = _records_by_id()
    sample = copy.deepcopy(records["example.clean-modern"])
    original_held = copy.deepcopy(records["example.proper-name-eval"])
    other = [
        copy.deepcopy(row)
        for row in sample_records()
        if row["usage_role"] == "learning_candidate" and row["record_id"] != "example.clean-modern"
    ]
    held = copy.deepcopy(original_held)
    held["text"] = str(sample["text"])
    held["evidence"] = []

    contaminated_run = _prepare_rows(tmp_path, "contaminated", [sample, held, *other])
    clean_run = _prepare_rows(tmp_path, "clean", [sample, original_held, *other])

    assert contaminated_run.receipt["views"]["faithful_source"]["records"] == 6
    assert clean_run.receipt["views"]["faithful_source"]["records"] == 7
    assert foundry.verify(contaminated_run.output_dir)["status"] == "passed"

    # Tamper both faithful_source and heldout_evaluation from the clean run while keeping held-out counts and IDs unchanged.
    swapped_dir = tmp_path / "swapped"
    shutil.copytree(contaminated_run.output_dir, swapped_dir)
    shutil.copyfile(clean_run.output_dir / "faithful-source.jsonl", swapped_dir / "faithful-source.jsonl")
    shutil.copyfile(clean_run.output_dir / "heldout-evaluation.jsonl", swapped_dir / "heldout-evaluation.jsonl")
    _rehash_view(swapped_dir, "faithful_source")
    _rehash_view(swapped_dir, "heldout_evaluation")
    with pytest.raises(foundry.FoundryError, match="heldout") as exc_swapped:
        foundry.verify(swapped_dir)
    assert exc_swapped.value.code == "FNDY-E007"

    # Missing held-out evaluation row fails closed even when re-hashed.
    missing_dir = tmp_path / "missing-heldout"
    shutil.copytree(contaminated_run.output_dir, missing_dir)
    write_jsonl(missing_dir / "heldout-evaluation.jsonl", [])
    _rehash_view(missing_dir, "heldout_evaluation")
    with pytest.raises(foundry.FoundryError, match="heldout") as exc_missing:
        foundry.verify(missing_dir)
    assert exc_missing.value.code == "FNDY-E007"

    # Altered text_sha256 on an evaluation row in heldout_evaluation fails closed even when re-hashed.
    bad_hash_dir = tmp_path / "bad-heldout-hash"
    shutil.copytree(contaminated_run.output_dir, bad_hash_dir)
    heldout_rows = read_jsonl(bad_hash_dir / "heldout-evaluation.jsonl")
    heldout_rows[0]["text_sha256"] = "0" * 64
    write_jsonl(bad_hash_dir / "heldout-evaluation.jsonl", heldout_rows)
    _rehash_view(bad_hash_dir, "heldout_evaluation")
    with pytest.raises(foundry.FoundryError, match="heldout") as exc_bad_hash:
        foundry.verify(bad_hash_dir)
    assert exc_bad_hash.value.code == "FNDY-E007"

    # Extra unexpected row in heldout_evaluation fails closed even when re-hashed.
    extra_row_dir = tmp_path / "extra-heldout-row"
    shutil.copytree(contaminated_run.output_dir, extra_row_dir)
    heldout_rows = read_jsonl(extra_row_dir / "heldout-evaluation.jsonl")
    duplicate = copy.deepcopy(heldout_rows[0])
    duplicate["record_id"] = "tampered.extra-heldout"
    write_jsonl(extra_row_dir / "heldout-evaluation.jsonl", [*heldout_rows, duplicate])
    _rehash_view(extra_row_dir, "heldout_evaluation")
    with pytest.raises(foundry.FoundryError, match="heldout") as exc_extra_row:
        foundry.verify(extra_row_dir)
    assert exc_extra_row.value.code == "FNDY-E007"


def test_verify_enforces_default_evaluation_input_parity_and_preserves_legacy_default_receipts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """verify rejects default evaluation artifact drift or receipt tampering while accepting valid legacy default receipts."""
    manifest_copy = tmp_path / "heldout_manifest_v1.json"
    manifest_copy.write_bytes(foundry.DEFAULT_V011_MANIFEST.read_bytes())
    monkeypatch.setattr(foundry, "DEFAULT_V011_MANIFEST", manifest_copy)

    result = run_example(tmp_path, "default-parity")
    assert foundry.verify(result.output_dir)["status"] == "passed"

    # Preserve compatibility with valid pre-#15336 default receipts lacking newer summary fields.
    legacy_dir = tmp_path / "legacy-receipt"
    shutil.copytree(result.output_dir, legacy_dir)
    legacy_receipt_path = legacy_dir / "run-receipt.json"
    legacy_receipt = json.loads(legacy_receipt_path.read_text(encoding="utf-8"))
    for key in (
        "matched_by_registry",
        "input_evaluation_records",
        "removed_from_learning",
        "learning_view_matched_rows",
    ):
        legacy_receipt["evaluation_firewall"].pop(key, None)
    legacy_receipt_path.write_text(foundry.canonical_json(legacy_receipt) + "\n", encoding="utf-8")
    assert foundry.verify(legacy_dir)["status"] == "passed"

    # Tampering a default artifact digest in the receipt fails closed.
    tampered_dir = tmp_path / "tampered-default-digest"
    shutil.copytree(result.output_dir, tampered_dir)
    tampered_receipt_path = tampered_dir / "run-receipt.json"
    tampered_receipt = json.loads(tampered_receipt_path.read_text(encoding="utf-8"))
    tampered_receipt["evaluation_firewall"]["artifacts"][0]["sha256"] = "0" * 64
    tampered_receipt_path.write_text(foundry.canonical_json(tampered_receipt) + "\n", encoding="utf-8")
    with pytest.raises(foundry.FoundryError, match="evaluation exclusion") as exc_digest:
        foundry.verify(tampered_dir)
    assert exc_digest.value.code == "FNDY-E007"

    # Tampering registry fingerprint counts in the receipt fails closed.
    tampered_fp_dir = tmp_path / "tampered-fingerprints"
    shutil.copytree(result.output_dir, tampered_fp_dir)
    tampered_fp_path = tampered_fp_dir / "run-receipt.json"
    tampered_fp = json.loads(tampered_fp_path.read_text(encoding="utf-8"))
    tampered_fp["evaluation_firewall"]["exact_fingerprints"] += 1
    tampered_fp_path.write_text(foundry.canonical_json(tampered_fp) + "\n", encoding="utf-8")
    with pytest.raises(foundry.FoundryError, match="evaluation exclusion") as exc_fp:
        foundry.verify(tampered_fp_dir)
    assert exc_fp.value.code == "FNDY-E007"

    # Drift in a default evaluation artifact on disk fails closed.
    manifest_copy.write_bytes(manifest_copy.read_bytes() + b"\n")
    with pytest.raises(foundry.FoundryError, match="evaluation exclusion") as exc_drift:
        foundry.verify(result.output_dir)
    assert exc_drift.value.code == "FNDY-E007"


def test_cli_prepare_and_verify_handle_repeated_evaluation_artifacts_and_help(tmp_path: Path) -> None:
    """Actual CLI prepare/verify pass repeated --evaluation-artifact flags end to end and fail closed on omission or tamper."""
    cli = [sys.executable, "-m", "scripts.projects.open_model_data.foundry_cli"]

    help_proc = subprocess.run([*cli, "verify", "--help"], capture_output=True, text=True, check=False, timeout=60)
    assert help_proc.returncode == 0
    assert "--evaluation-artifact" in help_proc.stdout
    assert "exclusion" in help_proc.stdout.lower()

    learning_rows = [row for row in sample_records() if row["usage_role"] == "learning_candidate"]
    input_path = tmp_path / "input.jsonl"
    write_jsonl(input_path, learning_rows)
    clean_text = str(_records_by_id()["example.clean-modern"]["text"])
    extra_one = tmp_path / "extra-a.jsonl"
    extra_two = tmp_path / "extra-b.jsonl"
    write_jsonl(extra_one, [{"source": clean_text}])
    write_jsonl(extra_two, [{"source": "Другий незалежний файл оцінювання для CLI перевірки."}])

    out_with = tmp_path / "cli-with-extras"
    prep_proc = subprocess.run(
        [
            *cli,
            "prepare",
            "--input",
            str(input_path),
            "--output-dir",
            str(out_with),
            "--evaluation-artifact",
            str(extra_one),
            "--evaluation-artifact",
            str(extra_two),
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    assert prep_proc.returncode == 0, prep_proc.stderr
    assert str(tmp_path) not in prep_proc.stdout

    # Matching repeated flags pass in any order.
    ok_proc = subprocess.run(
        [
            *cli,
            "verify",
            "--output-dir",
            str(out_with),
            "--evaluation-artifact",
            str(extra_two),
            "--evaluation-artifact",
            str(extra_one),
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    assert ok_proc.returncode == 0, ok_proc.stderr
    payload = json.loads(ok_proc.stdout)
    assert payload["status"] == "passed"
    assert str(tmp_path) not in ok_proc.stdout

    # Omitting an extra flag fails closed with exit code 2.
    missing_proc = subprocess.run(
        [*cli, "verify", "--output-dir", str(out_with), "--evaluation-artifact", str(extra_one)],
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    assert missing_proc.returncode == 2
    assert "FNDY-E007" in missing_proc.stderr
    assert str(tmp_path) not in missing_proc.stderr

    # Tampering faithful_source with consistent hashes fails with FNDY-E008 when matching extras are supplied.
    out_without = _prepare_rows(tmp_path, "cli-without-extras", learning_rows)
    shutil.copyfile(out_without.output_dir / "faithful-source.jsonl", out_with / "faithful-source.jsonl")
    _rehash_view(out_with, "faithful_source")
    tamper_proc = subprocess.run(
        [
            *cli,
            "verify",
            "--output-dir",
            str(out_with),
            "--evaluation-artifact",
            str(extra_one),
            "--evaluation-artifact",
            str(extra_two),
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    assert tamper_proc.returncode == 2
    assert "FNDY-E008" in tamper_proc.stderr
    assert str(tmp_path) not in tamper_proc.stderr
