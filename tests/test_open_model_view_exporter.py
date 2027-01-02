"""Safety and determinism tests for Foundry model-consumer views."""

from __future__ import annotations

import copy
import json
from collections import defaultdict
from collections.abc import Sequence
from itertools import product
from pathlib import Path
from typing import Any

import pytest

from scripts.projects.open_model_data import correction_factory
from scripts.projects.open_model_data import model_view_exporter as exporter
from scripts.projects.open_model_data import validate_source_records as source_contract
from scripts.projects.open_model_data.paths import REGISTRY_OPEN_MODEL_DATA_DIR

ROOT = Path(__file__).resolve().parents[1]
SOURCE_EXAMPLE = REGISTRY_OPEN_MODEL_DATA_DIR / "contracts/source_record_v1.example.json"


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.write_text(
        "".join(exporter.canonical_json(row) + "\n" for row in rows),
        encoding="utf-8",
    )


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def _input_token(path: Path) -> tuple[str, int, int]:
    resolved = Path(path).resolve()
    stat = resolved.stat()
    return (str(resolved), stat.st_mtime_ns, stat.st_size)


def _copy_exclusion_registry(
    registry: exporter.EvaluationExclusionRegistry,
) -> exporter.EvaluationExclusionRegistry:
    # Container-level copy of a fully built registry. Every leaf is immutable
    # (str, int, frozenset), so this isolates the cached object exactly like
    # copy.deepcopy would, at a fraction of the cost.
    return exporter.EvaluationExclusionRegistry(
        exact_hashes=set(registry.exact_hashes),
        near_texts=list(registry.near_texts),
        near_shingles=list(registry.near_shingles),
        shingle_index=defaultdict(set, {key: set(value) for key, value in registry.shingle_index.items()}),
        character_index=defaultdict(set, {key: set(value) for key, value in registry.character_index.items()}),
        artifacts=copy.deepcopy(registry.artifacts),
    )


_EXCLUSION_REGISTRY_CACHE: dict[tuple, exporter.EvaluationExclusionRegistry] = {}
_SCHEMA_BUNDLE_CACHE: dict[tuple, tuple[dict[Path, dict[str, Any]], Any]] = {}


@pytest.fixture(autouse=True)
def _cache_parsed_evaluation_inputs(monkeypatch: pytest.MonkeyPatch) -> None:
    """Share parsed evaluation inputs that are identical across tests.

    Every export rebuilds the exclusion registry (~1-2s) and the schema
    bundle from the same immutable repo artifacts. Cache them keyed on the
    exact input paths plus each file's (mtime_ns, size), and hand each
    caller an isolated copy. A miss (e.g. a test-written artifact with a
    unique tmp_path) always calls through to the real function.
    """
    real_build_exclusion_registry = exporter.build_exclusion_registry
    real_schema_bundle = exporter.schema_bundle

    def cached_build_exclusion_registry(
        *,
        v011_manifest: Path,
        v02_packet: Path,
        extra_artifacts: Sequence[Path] = (),
    ) -> exporter.EvaluationExclusionRegistry:
        try:
            key = (
                _input_token(v011_manifest),
                _input_token(v02_packet),
                tuple(_input_token(path) for path in extra_artifacts),
                tuple(_input_token(path) for path in exporter.DEFAULT_EVALUATION_ARTIFACTS),
            )
        except OSError:
            return real_build_exclusion_registry(
                v011_manifest=v011_manifest,
                v02_packet=v02_packet,
                extra_artifacts=extra_artifacts,
            )
        if key not in _EXCLUSION_REGISTRY_CACHE:
            _EXCLUSION_REGISTRY_CACHE[key] = real_build_exclusion_registry(
                v011_manifest=v011_manifest,
                v02_packet=v02_packet,
                extra_artifacts=extra_artifacts,
            )
        return _copy_exclusion_registry(_EXCLUSION_REGISTRY_CACHE[key])

    def cached_schema_bundle() -> tuple[dict[Path, dict[str, Any]], Any]:
        key = tuple(_input_token(path) for path in exporter.ALL_SCHEMA_PATHS)
        if key not in _SCHEMA_BUNDLE_CACHE:
            _SCHEMA_BUNDLE_CACHE[key] = real_schema_bundle()
        return copy.deepcopy(_SCHEMA_BUNDLE_CACHE[key])

    monkeypatch.setattr(exporter, "build_exclusion_registry", cached_build_exclusion_registry)
    monkeypatch.setattr(exporter, "schema_bundle", cached_schema_bundle)


def source_record(
    text: str,
    *,
    record_id: str = "record.synthetic-001",
    source_family: str = "synthetic",
) -> dict[str, Any]:
    record = json.loads(SOURCE_EXAMPLE.read_text(encoding="utf-8"))
    record["contract_schema_sha256"] = source_contract.load_schema()[1]
    record["record_id"] = record_id
    record["source_id"] = record_id.replace("record.", "source.")
    record["work_id"] = record_id.replace("record.", "work.")
    record["source_family"] = source_family
    record["content"]["sha256"] = exporter.sha256_text(text)
    return record


def source_payload(
    text: str,
    *,
    payload_id: str = "payload.synthetic-001",
    record_id: str = "record.synthetic-001",
    private_data: str = "clear",
    spans: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    complete_spans = spans
    if complete_spans is None:
        complete_spans = [
            {
                "discourse_role": "narration",
                "end": len(text),
                "language_identity": "ukrainian",
                "modern_loss_action": "retain",
                "reason": "other_reviewed",
                "representation": "standard_orthography",
                "start": 0,
            }
        ]
    return {
        "derivation": {
            "kind": "full_source",
            "receipt_sha256": "c" * 64,
            "source_end_char": None,
            "source_start_char": None,
        },
        "language_span_review": {
            "character_spans": complete_spans,
            "receipt_sha256": "b" * 64,
            "reviewer_qualification": "Synthetic structural fixture reviewer",
            "status": "complete",
        },
        "normalization": {
            "receipt_sha256": "a" * 64,
            "status": "complete",
            "version": "fixture-normalization-v1",
        },
        "origin": "machine_generated",
        "origin_evidence": {
            "method": "synthetic-fixture-lineage",
            "receipt_sha256": "d" * 64,
            "status": "verified",
        },
        "payload_id": payload_id,
        "private_data": private_data,
        "private_data_review": {
            "method": "synthetic-fixture-screen",
            "receipt_sha256": "e" * 64,
            "status": "complete",
        },
        "schema_version": "foundry_source_payload_v1",
        "source_content_sha256": exporter.sha256_text(text),
        "source_record_id": record_id,
        "test_fixture": True,
        "text": text,
        "text_sha256": exporter.sha256_text(text),
    }


def evidence(query: str = "помилку") -> dict[str, Any]:
    return {
        "content_sha256": exporter.sha256_text("vesum-fixture"),
        "evidence_type": "form",
        "locator": "fixture:vesum",
        "official_url": None,
        "parser_status": "ok",
        "parser_version": "vesum-fixture-v1",
        "period": "modern",
        "query": query,
        "raw_payload_export_allowed": False,
        "register": "neutral",
        "rights_posture": "bounded_internal_reference",
        "sense_groups": [],
        "source": "vesum",
        "source_identity": "vesum-fixture",
        "status": "attested",
        "supports": "ukrainian_attestation",
    }


def candidate(
    text: str,
    *,
    candidate_id: str = "candidate.synthetic-001",
    source_record_id: str = "record.synthetic-001",
    span_text: str = "помилку",
) -> dict[str, Any]:
    registry = correction_factory.load_evaluation_registry()
    span_start = text.index(span_text)
    contamination = correction_factory.contamination_states(text, registry)
    contamination["registry_artifact_sha256"] = {
        "v0_1_1_manifest": registry.v011_manifest_sha256,
        "v0_2_packet": registry.v02_packet_sha256,
    }
    return {
        "candidate_id": candidate_id,
        "candidate_layers": ["grammar"],
        "detector": {
            "automatic_error_label": False,
            "kind": "combined",
            "model_output_used_as_gold": False,
            "producer": "fixture-detector-v1",
        },
        "evidence": [evidence(span_text)],
        "reconstructions": [],
        "review_state": "unresolved",
        "safety": {
            "contamination": contamination,
            "origin": "verified_synthetic",
            "permitted_use": "correction_eligible",
            "private_data": "clear",
            "provenance": "complete",
            "rights": "granted",
        },
        "schema_version": "correction_candidate_v1",
        "source": {
            "content_sha256": exporter.sha256_text(text),
            "context": {
                "end": len(text),
                "sha256": exporter.sha256_text(text),
                "start": 0,
                "text": text,
            },
            "genre": "fixture",
            "locator": f"fixture:{candidate_id}",
            "origin": "machine_generated",
            "period": "modern",
            "record_id": candidate_id.replace("candidate.", "row."),
            "region": "synthetic",
            "register": "neutral",
            "source_family": "fixture",
            "source_record_id": source_record_id,
        },
        "span": {
            "discourse_role": "narration",
            "downstream_disposition": "human_review_required",
            "end": span_start + len(span_text),
            "language_identity": "ukrainian",
            "representation": "standard_orthography",
            "start": span_start,
            "text": span_text,
        },
        "uncertainty": ["fixture_review_not_real_gold"],
        "upstream": {
            "candidate_schema_version": "review_candidate_v1",
            "candidate_sha256": exporter.sha256_text(f"upstream:{candidate_id}"),
            "profile_id": "fixture-profile-v1",
        },
        "views": {
            "correction": "candidate",
            "evaluation": "excluded_from_non_evaluation_views",
            "faithful_literary": "retain_original",
            "modern_literary_ukrainian": "retain_original",
            "preference": "candidate",
        },
    }


def projection(decision: str, correction: str | None = None) -> dict[str, Any]:
    is_correction = decision == "correction"
    return {
        "acceptable_alternatives": [correction] if correction else [],
        "accepted_correction": correction,
        "citations": [
            {
                "content_sha256": exporter.sha256_text("fixture-citation"),
                "locator": "fixture:review-source",
                "source_identity": "fixture-source",
                "source_kind": "dictionary",
                "supports": "Synthetic structural review evidence.",
            }
        ],
        "decision": decision,
        "discourse_role": "narration",
        "language_identity": "ukrainian",
        "rationale": "Synthetic structural review rationale; never human gold.",
        "representation": "standard_orthography",
        "uncertainty": ["fixture_review_not_real_gold"],
        "views": {
            "correction": "eligible_intake" if is_correction else "not_applicable",
            "evaluation": "excluded_from_non_evaluation_views",
            "faithful_literary": "retain_original",
            "modern_literary_ukrainian": "retain_original",
            "preference": "eligible_intake" if is_correction else "not_applicable",
        },
    }


def review(reviewer_id: str, final: dict[str, Any]) -> dict[str, Any]:
    return {
        "projection": copy.deepcopy(final),
        "reviewer": {
            "human": True,
            "independence_attested": True,
            "qualification_evidence": "Synthetic test fixture; never real qualification.",
            "reviewer_id": reviewer_id,
            "test_fixture": True,
            "ukrainian_qualification": "qualified_ukrainian_language_reviewer",
        },
    }


def correction_record(
    text: str,
    *,
    candidate_id: str = "candidate.synthetic-001",
    source_record_id: str = "record.synthetic-001",
    span_text: str = "помилку",
    decision_name: str = "correction",
    correction: str | None = "похибку",
) -> dict[str, Any]:
    candidate_row = candidate(
        text,
        candidate_id=candidate_id,
        source_record_id=source_record_id,
        span_text=span_text,
    )
    final = projection(decision_name, correction)
    decision = {
        "candidate_id": candidate_row["candidate_id"],
        "candidate_sha256": exporter.sha256_text(exporter.canonical_json(candidate_row)),
        "final": copy.deepcopy(final),
        "final_resolution": {"kind": "first_pass_agreement"},
        "first_pass_reviews": [
            review("fixture-reviewer-a", final),
            review("fixture-reviewer-b", final),
        ],
        "review_state": "adjudicated",
        "schema_version": "correction_reviewer_decision_v1",
    }
    return correction_factory.build_correction_record(candidate_row, decision)


def recipe_config(view_kind: str = "continued_pretraining") -> dict[str, Any]:
    template = "{{text}}" if view_kind == "continued_pretraining" else "{{payload}}"
    evaluation = view_kind == "heldout_evaluation"
    return {
        "base_model": {"identifier": "fixture/base-model", "revision": "1" * 40},
        "data_preparation": {
            "rendering_template": template,
            "rendering_template_sha256": exporter.sha256_text(template),
            "split": {
                "modulus": None if evaluation else 10_000,
                "namespace": "fixture-split-v1",
                "strategy": ("preserve_evaluation_release" if evaluation else "sha256_record_id_modulo"),
                "validation_buckets": None if evaluation else 100,
            },
            "target_loss_policy": exporter.TARGET_LOSS_POLICIES[view_kind],
        },
        "hyperparameters": {
            "epochs": "1",
            "gradient_accumulation_steps": 2,
            "learning_rate": "2e-5",
            "micro_batch_size": 1,
            "packing": False,
            "precision": "bf16",
            "seed": 42,
            "sequence_length": 1024,
            "weight_decay": "0.1",
        },
        "implementation": {
            "code_revision": "2" * 40,
            "dependency_lock_sha256": "3" * 64,
            "framework": "fixture-trainer",
            "framework_version": "1.0.0",
        },
        "objective": exporter.OBJECTIVES[view_kind],
        "recipe_id": "recipe.fixture-v1",
        "run_policy": {"execution_state": "not_run", "training_authorized": False},
        "schema_version": "training_recipe_config_v1",
        "tokenizer": {"identifier": "fixture/tokenizer", "revision": "4" * 40},
        "view_kind": view_kind,
    }


def export_fixture_pretraining(tmp_path: Path) -> tuple[Path, Path]:
    text = "Це синтетичний приклад для перевірки окремого тренувального виду."
    source_path = tmp_path / "source.jsonl"
    payload_path = tmp_path / "payload.jsonl"
    output = tmp_path / "pretraining.jsonl"
    receipt = tmp_path / "pretraining.receipt.json"
    write_jsonl(source_path, [source_record(text)])
    write_jsonl(payload_path, [source_payload(text)])
    exporter.export_pretraining(
        source_records_path=source_path,
        payloads_path=payload_path,
        origin="machine_generated",
        representation_view="faithful_literary",
        output=output,
        receipt_output=receipt,
        allow_test_fixtures=True,
        v011_manifest=exporter.DEFAULT_V011_MANIFEST,
        v02_packet=exporter.DEFAULT_V02_PACKET,
        extra_evaluation_artifacts=(),
    )
    return output, receipt


def test_wikipedia_source_family_is_rejected_before_pretraining_output(tmp_path: Path) -> None:
    text = "Synthetic structural fixture only."
    source_path = tmp_path / "source.jsonl"
    payload_path = tmp_path / "payload.jsonl"
    output = tmp_path / "pretraining.jsonl"
    receipt = tmp_path / "pretraining.receipt.json"
    record_id = "record.opaque-001"
    write_jsonl(source_path, [source_record(text, record_id=record_id, source_family="wikipedia")])

    with pytest.raises(exporter.ExportError, match=exporter.SOURCE_FAMILY_DENIAL):
        exporter.export_pretraining(
            source_records_path=source_path,
            payloads_path=payload_path,
            origin="machine_generated",
            representation_view="faithful_literary",
            output=output,
            receipt_output=receipt,
            allow_test_fixtures=True,
            v011_manifest=exporter.DEFAULT_V011_MANIFEST,
            v02_packet=exporter.DEFAULT_V02_PACKET,
            extra_evaluation_artifacts=(),
        )

    assert not output.exists()
    assert not receipt.exists()


def test_mixed_source_families_exclude_wikipedia_and_export_eligible_rows(tmp_path: Path) -> None:
    allowed_text = "Synthetic eligible fixture."
    blocked_text = "Synthetic blocked Wikipedia fixture."
    source_path = tmp_path / "source.jsonl"
    payload_path = tmp_path / "payload.jsonl"
    output = tmp_path / "pretraining.jsonl"
    receipt_path = tmp_path / "pretraining.receipt.json"
    allowed_record_id = "record.synthetic-001"
    blocked_record_id = "record.wikipedia-001"
    write_jsonl(
        source_path,
        [
            source_record(allowed_text, record_id=allowed_record_id, source_family="synthetic"),
            source_record(blocked_text, record_id=blocked_record_id, source_family="wikipedia"),
        ],
    )
    write_jsonl(
        payload_path,
        [
            source_payload(allowed_text, record_id=allowed_record_id),
            source_payload(blocked_text, payload_id="payload.wikipedia-001", record_id=blocked_record_id),
        ],
    )

    receipt = exporter.export_pretraining(
        source_records_path=source_path,
        payloads_path=payload_path,
        origin="machine_generated",
        representation_view="faithful_literary",
        output=output,
        receipt_output=receipt_path,
        allow_test_fixtures=True,
        v011_manifest=exporter.DEFAULT_V011_MANIFEST,
        v02_packet=exporter.DEFAULT_V02_PACKET,
        extra_evaluation_artifacts=(),
    )

    rows = read_jsonl(output)
    assert len(rows) == 1
    assert rows[0]["lineage"]["source_record_id"] == allowed_record_id
    assert receipt["admission"] == {
        "operation": "local_learning",
        "applied": True,
        "policy": "recompute source_record_v1 admission; unknown is denial",
        "source_records_admitted": 1,
        "source_records_denied": 1,
        "source_records_total": 2,
    }
    assert receipt["counts"]["input_records"] == 2
    assert receipt["counts"]["exported_records"] == 1
    assert receipt["counts"]["excluded_source_record_not_admitted"] == 1


@pytest.mark.parametrize("view_kind", ["correction_instruction", "preference", "quality_filter"])
def test_wikipedia_source_family_is_rejected_before_gold_output(tmp_path: Path, view_kind: str) -> None:
    source_path = tmp_path / "source.jsonl"
    output = tmp_path / f"{view_kind}.jsonl"
    receipt = tmp_path / f"{view_kind}.receipt.json"
    write_jsonl(
        source_path,
        [source_record("Synthetic structural fixture only.", source_family="wikipedia")],
    )

    with pytest.raises(exporter.ExportError, match=exporter.SOURCE_FAMILY_DENIAL):
        exporter.export_correction_family(
            view_kind=view_kind,
            source_records_path=source_path,
            correction_records_path=tmp_path / "never-read.jsonl",
            origin="machine_generated",
            output=output,
            receipt_output=receipt,
            allow_test_fixtures=True,
            v011_manifest=exporter.DEFAULT_V011_MANIFEST,
            v02_packet=exporter.DEFAULT_V02_PACKET,
            extra_evaluation_artifacts=(),
        )

    assert not output.exists()
    assert not receipt.exists()


def test_source_family_is_not_inferred_from_opaque_record_id(tmp_path: Path) -> None:
    text = "Synthetic structural fixture only."
    source_path = tmp_path / "source.jsonl"
    record_id = "record.wikipedia.lookalike-001"
    write_jsonl(source_path, [source_record(text, record_id=record_id, source_family="synthetic")])

    admissions, count = exporter.load_source_admissions(source_path)

    assert count == 1
    assert list(admissions) == [record_id]
    assert admissions[record_id].record["source_family"] == "synthetic"


def test_historical_wikipedia_receipt_is_frozen_without_rewriting_artifact_metadata() -> None:
    path = REGISTRY_OPEN_MODEL_DATA_DIR / "model_views/wikipedia_faithful_cpt_export_receipt_v1.json"
    receipt = exporter.read_json(path)
    frozen = exporter.freeze_wikipedia_historical_export_receipt(receipt)

    assert frozen["output"] == receipt["output"]
    assert frozen["counts"]["historical_artifact_records"] == receipt["output"]["records"]
    assert frozen["counts"]["model_training_eligible_records"] == 0
    assert frozen["source_family_selection"] == exporter.WIKIPEDIA_FROZEN_SELECTION


def test_evaluation_view_is_separate_and_byte_stable(tmp_path: Path) -> None:
    outputs = []
    receipts = []
    for suffix in ("a", "b"):
        output = tmp_path / f"evaluation-{suffix}.jsonl"
        receipt = tmp_path / f"evaluation-{suffix}.receipt.json"
        exporter.export_evaluation(
            release="all",
            output=output,
            receipt_output=receipt,
            v011_manifest=exporter.DEFAULT_V011_MANIFEST,
            v02_packet=exporter.DEFAULT_V02_PACKET,
            extra_evaluation_artifacts=(),
        )
        outputs.append(output.read_bytes())
        receipts.append(receipt.read_bytes())
    assert outputs[0] == outputs[1]
    assert receipts[0] == receipts[1]
    rows = [json.loads(line) for line in outputs[0].decode().splitlines()]
    assert len(rows) == 691
    assert {row["schema_version"] for row in rows} == {"heldout_evaluation_view_v1"}
    assert all(row["model_training_eligible"] is False for row in rows)
    assert all("continued_pretraining" in row["denied_destinations"] for row in rows)
    receipt = json.loads(receipts[0])
    assert receipt["safety"]["test_fixture_mode"] is False


def test_v011_manifest_item_must_have_a_reference(tmp_path: Path) -> None:
    manifest = json.loads(exporter.DEFAULT_V011_MANIFEST.read_text(encoding="utf-8"))
    references_index = manifest["record_layouts"]["item"].index("references")
    manifest["items"][0][references_index] = []
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(
        exporter.ExportError,
        match=r"v0\.1\.1 evaluation item lacks references",
    ):
        exporter.v011_items(path)


def test_evaluation_recipe_preserves_order_and_never_projects_training_loss(
    tmp_path: Path,
) -> None:
    view = tmp_path / "evaluation.jsonl"
    receipt = tmp_path / "evaluation.receipt.json"
    exporter.export_evaluation(
        release="all",
        output=view,
        receipt_output=receipt,
        v011_manifest=exporter.DEFAULT_V011_MANIFEST,
        v02_packet=exporter.DEFAULT_V02_PACKET,
        extra_evaluation_artifacts=(),
    )
    config_path = tmp_path / "recipe-config.json"
    config_path.write_text(json.dumps(recipe_config("heldout_evaluation")), encoding="utf-8")
    manifest = exporter.build_recipe_manifest(
        config_path=config_path,
        view_path=view,
        view_receipt_path=receipt,
        output=tmp_path / "recipe-manifest.json",
        allow_test_fixtures=False,
    )
    assert manifest["preparation"]["shuffle"] == ("not applicable; preserve held-out artifact order")
    assert manifest["preparation"]["loss_mask_projection"] == ("not applicable to this view")
    assert manifest["preparation"]["model_training_eligible_records"] == 0
    assert manifest["execution"]["training_authorized"] is False


def test_pretraining_preserves_faithful_text_and_masks_modern_loss(tmp_path: Path) -> None:
    text = "Він сказав «привет», а потім продовжив українською."
    start = text.index("привет")
    end = start + len("привет")
    spans = [
        {
            "discourse_role": "narration",
            "end": start,
            "language_identity": "ukrainian",
            "modern_loss_action": "retain",
            "reason": "other_reviewed",
            "representation": "standard_orthography",
            "start": 0,
        },
        {
            "discourse_role": "quotation",
            "end": end,
            "language_identity": "russian",
            "modern_loss_action": "mask_from_loss",
            "reason": "quoted_or_multilingual",
            "representation": "standard_orthography",
            "start": start,
        },
        {
            "discourse_role": "narration",
            "end": len(text),
            "language_identity": "ukrainian",
            "modern_loss_action": "retain",
            "reason": "other_reviewed",
            "representation": "standard_orthography",
            "start": end,
        },
    ]
    source_path = tmp_path / "source.jsonl"
    payload_path = tmp_path / "payload.jsonl"
    write_jsonl(source_path, [source_record(text)])
    write_jsonl(payload_path, [source_payload(text, spans=spans)])
    results = {}
    for view in ("faithful_literary", "modern_literary_ukrainian"):
        output = tmp_path / f"{view}.jsonl"
        receipt = tmp_path / f"{view}.receipt.json"
        exporter.export_pretraining(
            source_records_path=source_path,
            payloads_path=payload_path,
            origin="machine_generated",
            representation_view=view,
            output=output,
            receipt_output=receipt,
            allow_test_fixtures=True,
            v011_manifest=exporter.DEFAULT_V011_MANIFEST,
            v02_packet=exporter.DEFAULT_V02_PACKET,
            extra_evaluation_artifacts=(),
        )
        results[view] = read_jsonl(output)[0]
    assert results["faithful_literary"]["payload"]["text"] == text
    assert results["faithful_literary"]["payload"]["character_mask_spans"] == []
    assert results["modern_literary_ukrainian"]["payload"]["character_mask_spans"] == [
        {"end_char": end, "reason": "quoted_or_multilingual", "start_char": start}
    ]
    assert results["modern_literary_ukrainian"]["eligibility"] == {
        "model_training_eligible": False,
        "source_contract_admitted": True,
        "test_fixture": True,
    }


def test_complete_language_review_cannot_leave_unclassified_text(
    tmp_path: Path,
) -> None:
    text = "Увесь рядок мусить мати явну мовну класифікацію."
    source_path = tmp_path / "source.jsonl"
    payload_path = tmp_path / "payload.jsonl"
    payload = source_payload(text)
    payload["language_span_review"]["character_spans"][0]["start"] = 1
    write_jsonl(source_path, [source_record(text)])
    write_jsonl(payload_path, [payload])
    with pytest.raises(exporter.ExportError, match="gap-free"):
        exporter.export_pretraining(
            source_records_path=source_path,
            payloads_path=payload_path,
            origin="machine_generated",
            representation_view="modern_literary_ukrainian",
            output=tmp_path / "output.jsonl",
            receipt_output=tmp_path / "receipt.json",
            allow_test_fixtures=True,
            v011_manifest=exporter.DEFAULT_V011_MANIFEST,
            v02_packet=exporter.DEFAULT_V02_PACKET,
            extra_evaluation_artifacts=(),
        )


def test_character_span_width_must_match_emitted_segment(tmp_path: Path) -> None:
    text = "Сегмент мусить відповідати оголошеним межам нормалізованого джерела."
    source_path = tmp_path / "source.jsonl"
    payload_path = tmp_path / "payload.jsonl"
    payload = source_payload(text)
    payload["derivation"] = {
        "kind": "character_span",
        "receipt_sha256": "c" * 64,
        "source_end_char": len(text) + 1,
        "source_start_char": 0,
    }
    write_jsonl(source_path, [source_record(text)])
    write_jsonl(payload_path, [payload])
    with pytest.raises(exporter.ExportError, match="span length"):
        exporter.export_pretraining(
            source_records_path=source_path,
            payloads_path=payload_path,
            origin="machine_generated",
            representation_view="faithful_literary",
            output=tmp_path / "output.jsonl",
            receipt_output=tmp_path / "receipt.json",
            allow_test_fixtures=True,
            v011_manifest=exporter.DEFAULT_V011_MANIFEST,
            v02_packet=exporter.DEFAULT_V02_PACKET,
            extra_evaluation_artifacts=(),
        )


@pytest.mark.parametrize(
    ("mutation", "expected_reason"),
    [
        (
            lambda record, payload: record["rights"]["model_training"].update(status="unknown"),
            "excluded_source_record_not_admitted",
        ),
        (lambda _record, payload: payload.update(private_data="present"), "excluded_private_data_not_clear"),
        (
            lambda _record, payload: payload["origin_evidence"].update(
                status="unresolved", method=None, receipt_sha256=None
            ),
            "excluded_origin_unverified",
        ),
        (
            lambda _record, payload: payload["private_data_review"].update(status="incomplete", receipt_sha256=None),
            "excluded_private_data_review_incomplete",
        ),
        (
            lambda _record, payload: payload["normalization"].update(status="incomplete", receipt_sha256=None),
            "excluded_normalization_incomplete",
        ),
    ],
)
def test_pretraining_denies_source_rights_private_and_incomplete_inputs(
    tmp_path: Path, mutation, expected_reason: str
) -> None:
    text = "Окремий синтетичний рядок для перевірки заборон експорту."
    record = source_record(text)
    payload = source_payload(text)
    mutation(record, payload)
    source_path = tmp_path / "source.jsonl"
    payload_path = tmp_path / "payload.jsonl"
    output = tmp_path / "output.jsonl"
    receipt_path = tmp_path / "receipt.json"
    write_jsonl(source_path, [record])
    write_jsonl(payload_path, [payload])
    receipt = exporter.export_pretraining(
        source_records_path=source_path,
        payloads_path=payload_path,
        origin="machine_generated",
        representation_view="faithful_literary",
        output=output,
        receipt_output=receipt_path,
        allow_test_fixtures=True,
        v011_manifest=exporter.DEFAULT_V011_MANIFEST,
        v02_packet=exporter.DEFAULT_V02_PACKET,
        extra_evaluation_artifacts=(),
    )
    assert output.read_bytes() == b""
    assert receipt["counts"][expected_reason] == 1
    assert receipt["safety"]["test_fixture_mode"] is False


def test_exact_and_near_evaluation_text_never_enter_pretraining(tmp_path: Path) -> None:
    evaluation_text = exporter.v011_items(exporter.DEFAULT_V011_MANIFEST)[0]["source"]
    near_text = evaluation_text[:-1] + ("!" if evaluation_text[-1] != "!" else ".")
    for index, text in enumerate((evaluation_text, near_text)):
        source_path = tmp_path / f"source-{index}.jsonl"
        payload_path = tmp_path / f"payload-{index}.jsonl"
        output = tmp_path / f"output-{index}.jsonl"
        receipt_path = tmp_path / f"receipt-{index}.json"
        write_jsonl(source_path, [source_record(text)])
        write_jsonl(payload_path, [source_payload(text)])
        receipt = exporter.export_pretraining(
            source_records_path=source_path,
            payloads_path=payload_path,
            origin="machine_generated",
            representation_view="faithful_literary",
            output=output,
            receipt_output=receipt_path,
            allow_test_fixtures=True,
            v011_manifest=exporter.DEFAULT_V011_MANIFEST,
            v02_packet=exporter.DEFAULT_V02_PACKET,
            extra_evaluation_artifacts=(),
        )
        assert output.read_bytes() == b""
        assert receipt["counts"]["excluded_records"] == 1
        assert any(key.startswith("excluded_evaluation_contamination_") for key in receipt["counts"])


def test_extensionless_evaluation_artifact_text_is_excluded(tmp_path: Path) -> None:
    text = "Розширення назви файла не повинно вимикати захист оцінювальних даних."
    evaluation_artifact = tmp_path / "HELDOUT"
    evaluation_artifact.write_text(text, encoding="utf-8")
    source_path = tmp_path / "source.jsonl"
    payload_path = tmp_path / "payload.jsonl"
    output = tmp_path / "output.jsonl"
    receipt_path = tmp_path / "receipt.json"
    write_jsonl(source_path, [source_record(text)])
    write_jsonl(payload_path, [source_payload(text)])
    receipt = exporter.export_pretraining(
        source_records_path=source_path,
        payloads_path=payload_path,
        origin="machine_generated",
        representation_view="faithful_literary",
        output=output,
        receipt_output=receipt_path,
        allow_test_fixtures=True,
        v011_manifest=exporter.DEFAULT_V011_MANIFEST,
        v02_packet=exporter.DEFAULT_V02_PACKET,
        extra_evaluation_artifacts=(evaluation_artifact,),
    )
    assert output.read_bytes() == b""
    assert receipt["counts"]["excluded_evaluation_contamination_exact_normalized"] == 1
    assert any(
        artifact["logical_path"].startswith("external:")
        for artifact in receipt["evaluation_exclusion_registry"]["artifacts"]
    )


def test_distributed_edits_still_reach_character_sequence_check() -> None:
    reference = "".join(chr(ord("а") + index % 20) for index in range(240))
    candidate = "".join("я" if index % 20 == 19 else character for index, character in enumerate(reference))
    registry = exporter.EvaluationExclusionRegistry(
        exact_hashes=set(),
        near_texts=[],
        near_shingles=[],
        shingle_index=defaultdict(set),
        character_index=defaultdict(set),
        artifacts=[],
    )
    registry.add_text(reference, explicit_evaluation_text=True)
    match = registry.match(candidate)
    assert match.matched is True
    assert match.method == "character_sequence"


def test_qgram_bound_never_rejects_reachable_short_sequence_ratio() -> None:
    values = ["".join(characters) for length in range(1, 6) for characters in product("аб", repeat=length)]
    for first in values:
        for second in values:
            ratio = exporter.SequenceMatcher(None, first, second, autojunk=False).ratio()
            if ratio >= 0.6:
                assert exporter.sequence_ratio_can_reach(first, second, threshold=0.6) is True


def test_long_character_sequence_rejects_anagram_like_frequency_match() -> None:
    first = ("а" * 5000) + ("б" * 5000)
    second = "аб" * 5000

    assert exporter.character_sequence_matches(first, second, threshold=0.9) is False


@pytest.mark.parametrize("edit_kind", ["insert", "delete"])
def test_long_character_sequence_detects_realistic_indels(edit_kind: str) -> None:
    reference = "".join(chr(ord("а") + index % 20) for index in range(50_000))
    if edit_kind == "insert":
        chunks = [reference[index : index + 100] for index in range(0, len(reference), 100)]
        candidate = "я".join(chunks)
    else:
        candidate = "".join(character for index, character in enumerate(reference) if index % 100 != 99)

    assert exporter.character_sequence_matches(reference, candidate, threshold=0.9) is True


def test_long_character_sequence_detects_clustered_edit_below_boundary() -> None:
    reference = "".join(chr(ord("а") + index % 20) for index in range(50_000))
    candidate = reference[:20_000] + ("я" * 4_500) + reference[24_500:]

    assert exporter.character_sequence_matches(reference, candidate, threshold=0.9) is True


def test_containment_prefilter_preserves_exact_containment() -> None:
    reference = "три слова тут і ще кілька слів для надійної перевірки"
    candidate = f"Початок матеріалу. {reference}. Завершення матеріалу."
    registry = exporter.empty_text_registry()
    registry.add_text(reference, explicit_evaluation_text=True)

    match = registry.match(candidate)

    assert match.matched is True
    assert match.method == "character_containment"


@pytest.mark.parametrize(
    "second_text",
    [
        "Повторний синтетичний запис не повинен двічі входити до одного виду.",
        "Повторний синтетичний запис не повинен двічі входити до одного виду!",
    ],
)
def test_intra_view_exact_and_near_duplicates_are_excluded(
    tmp_path: Path,
    second_text: str,
) -> None:
    first_text = "Повторний синтетичний запис не повинен двічі входити до одного виду."
    source_path = tmp_path / "source.jsonl"
    payload_path = tmp_path / "payload.jsonl"
    output = tmp_path / "output.jsonl"
    receipt_path = tmp_path / "receipt.json"
    write_jsonl(
        source_path,
        [
            source_record(first_text, record_id="record.synthetic-001"),
            source_record(second_text, record_id="record.synthetic-002"),
        ],
    )
    write_jsonl(
        payload_path,
        [
            source_payload(
                first_text,
                payload_id="payload.synthetic-001",
                record_id="record.synthetic-001",
            ),
            source_payload(
                second_text,
                payload_id="payload.synthetic-002",
                record_id="record.synthetic-002",
            ),
        ],
    )
    receipt = exporter.export_pretraining(
        source_records_path=source_path,
        payloads_path=payload_path,
        origin="machine_generated",
        representation_view="faithful_literary",
        output=output,
        receipt_output=receipt_path,
        allow_test_fixtures=True,
        v011_manifest=exporter.DEFAULT_V011_MANIFEST,
        v02_packet=exporter.DEFAULT_V02_PACKET,
        extra_evaluation_artifacts=(),
    )
    assert len(read_jsonl(output)) == 1
    assert receipt["counts"]["excluded_records"] == 1
    assert (
        sum(count for reason, count in receipt["counts"].items() if reason.startswith("excluded_intra_view_duplicate_"))
        == 1
    )
    assert receipt["admission"] == {
        "operation": "local_learning",
        "applied": True,
        "policy": "recompute source_record_v1 admission; unknown is denial",
        "source_records_admitted": 2,
        "source_records_denied": 0,
        "source_records_total": 2,
    }
    assert receipt["deduplication"]["accepted_fingerprints"] == 1
    assert receipt["safety"]["test_fixture_mode"] is True


def test_production_mode_rejects_fixtures_and_preserves_existing_output(
    tmp_path: Path,
) -> None:
    text = "Синтетичний рядок не є реально допущеним тренувальним записом."
    source_path = tmp_path / "source.jsonl"
    payload_path = tmp_path / "payload.jsonl"
    output = tmp_path / "output.jsonl"
    receipt = tmp_path / "receipt.json"
    write_jsonl(source_path, [source_record(text)])
    good = source_payload(text, payload_id="payload.synthetic-001")
    bad = source_payload(text, payload_id="payload.synthetic-002")
    bad["text_sha256"] = "0" * 64
    write_jsonl(payload_path, [good, bad])
    output.write_text("sentinel\n", encoding="utf-8")
    receipt.write_text("sentinel-receipt\n", encoding="utf-8")
    with pytest.raises(exporter.ExportError, match="test fixture"):
        exporter.export_pretraining(
            source_records_path=source_path,
            payloads_path=payload_path,
            origin="machine_generated",
            representation_view="faithful_literary",
            output=output,
            receipt_output=receipt,
            allow_test_fixtures=False,
            v011_manifest=exporter.DEFAULT_V011_MANIFEST,
            v02_packet=exporter.DEFAULT_V02_PACKET,
            extra_evaluation_artifacts=(),
        )
    assert output.read_text(encoding="utf-8") == "sentinel\n"
    assert receipt.read_text(encoding="utf-8") == "sentinel-receipt\n"


def test_late_row_validation_failure_preserves_existing_output_and_receipt(
    tmp_path: Path,
) -> None:
    text = "Синтетичний рядок не є реально допущеним тренувальним записом."
    source_path = tmp_path / "source.jsonl"
    payload_path = tmp_path / "payload.jsonl"
    output = tmp_path / "output.jsonl"
    receipt = tmp_path / "receipt.json"
    write_jsonl(source_path, [source_record(text)])
    good = source_payload(text, payload_id="payload.synthetic-001")
    bad = source_payload(text, payload_id="payload.synthetic-002")
    bad["text_sha256"] = "0" * 64
    write_jsonl(payload_path, [good, bad])
    output.write_text("sentinel\n", encoding="utf-8")
    receipt.write_text("sentinel-receipt\n", encoding="utf-8")
    with pytest.raises(exporter.ExportError, match="text hash mismatch"):
        exporter.export_pretraining(
            source_records_path=source_path,
            payloads_path=payload_path,
            origin="machine_generated",
            representation_view="faithful_literary",
            output=output,
            receipt_output=receipt,
            allow_test_fixtures=True,
            v011_manifest=exporter.DEFAULT_V011_MANIFEST,
            v02_packet=exporter.DEFAULT_V02_PACKET,
            extra_evaluation_artifacts=(),
        )
    assert output.read_text(encoding="utf-8") == "sentinel\n"
    assert receipt.read_text(encoding="utf-8") == "sentinel-receipt\n"


def test_receipt_commit_failure_rolls_back_view_and_receipt(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    text = "Синтетичний рядок перевіряє відновлення пари артефактів."
    source_path = tmp_path / "source.jsonl"
    payload_path = tmp_path / "payload.jsonl"
    output = tmp_path / "output.jsonl"
    receipt = tmp_path / "receipt.json"
    write_jsonl(source_path, [source_record(text)])
    write_jsonl(payload_path, [source_payload(text)])
    output.write_text("sentinel\n", encoding="utf-8")
    receipt.write_text("sentinel-receipt\n", encoding="utf-8")
    original_replace = exporter.os.replace

    def fail_receipt_commit(source, destination) -> None:
        source_path = Path(source)
        destination_path = Path(destination)
        if source_path.suffix == ".tmp" and destination_path == receipt:
            raise OSError("synthetic receipt rename failure")
        original_replace(source, destination)

    monkeypatch.setattr(exporter.os, "replace", fail_receipt_commit)
    with pytest.raises(OSError, match="synthetic receipt rename failure"):
        exporter.export_pretraining(
            source_records_path=source_path,
            payloads_path=payload_path,
            origin="machine_generated",
            representation_view="faithful_literary",
            output=output,
            receipt_output=receipt,
            allow_test_fixtures=True,
            v011_manifest=exporter.DEFAULT_V011_MANIFEST,
            v02_packet=exporter.DEFAULT_V02_PACKET,
            extra_evaluation_artifacts=(),
        )
    assert output.read_text(encoding="utf-8") == "sentinel\n"
    assert receipt.read_text(encoding="utf-8") == "sentinel-receipt\n"
    assert not list(tmp_path.glob("*.tmp"))
    assert not list(tmp_path.glob("*.bak"))


@pytest.mark.parametrize(
    ("view_kind", "expected_schema", "expected_destination"),
    [
        ("correction_instruction", "correction_instruction_view_v1", "supervised_correction"),
        ("preference", "preference_view_v1", "pairwise_preference"),
        ("quality_filter", "quality_filter_view_v1", "quality_filter"),
    ],
)
def test_correction_family_views_are_disjoint_and_fixture_ineligible(
    tmp_path: Path,
    view_kind: str,
    expected_schema: str,
    expected_destination: str,
) -> None:
    text = "У цьому синтетичному реченні є помилку для перевірки."
    source_path = tmp_path / f"source-{view_kind}.jsonl"
    correction_path = tmp_path / f"correction-{view_kind}.jsonl"
    output = tmp_path / f"output-{view_kind}.jsonl"
    receipt_path = tmp_path / f"receipt-{view_kind}.json"
    write_jsonl(source_path, [source_record(text)])
    write_jsonl(correction_path, [correction_record(text)])
    receipt = exporter.export_correction_family(
        view_kind=view_kind,
        source_records_path=source_path,
        correction_records_path=correction_path,
        origin="machine_generated",
        output=output,
        receipt_output=receipt_path,
        allow_test_fixtures=True,
        v011_manifest=exporter.DEFAULT_V011_MANIFEST,
        v02_packet=exporter.DEFAULT_V02_PACKET,
        extra_evaluation_artifacts=(),
    )
    row = read_jsonl(output)[0]
    assert row["schema_version"] == expected_schema
    assert row["permitted_destination"] == expected_destination
    assert row["eligibility"]["model_training_eligible"] is False
    assert receipt["counts"]["fixture_records"] == 1
    if view_kind == "correction_instruction":
        assert row["payload"]["target_text"] == text.replace("помилку", "похибку")
    if view_kind == "preference":
        assert row["payload"]["chosen"] == "похибку"
        assert row["payload"]["rejected"] == "помилку"
    if view_kind == "quality_filter":
        assert row["payload"]["label"] == "needs_correction"


def test_correction_export_preserves_packet_order_for_hash_derived_ids(
    tmp_path: Path,
) -> None:
    inputs = [
        (
            "У першому короткому прикладі є помилку.",
            "candidate.synthetic-001",
            "record.synthetic-001",
        ),
        (
            "Цілком інший контекст також містить помилку для окремої перевірки.",
            "candidate.synthetic-002",
            "record.synthetic-002",
        ),
    ]
    source_rows = [source_record(text, record_id=source_record_id) for text, _candidate_id, source_record_id in inputs]
    correction_rows = [
        correction_record(
            text,
            candidate_id=candidate_id,
            source_record_id=source_record_id,
        )
        for text, candidate_id, source_record_id in inputs
    ]
    correction_rows.sort(key=lambda row: row["record_id"], reverse=True)
    assert correction_rows[0]["record_id"] > correction_rows[1]["record_id"]

    source_path = tmp_path / "source.jsonl"
    correction_path = tmp_path / "correction.jsonl"
    output = tmp_path / "output.jsonl"
    receipt_path = tmp_path / "receipt.json"
    write_jsonl(source_path, source_rows)
    write_jsonl(correction_path, correction_rows)
    receipt = exporter.export_correction_family(
        view_kind="correction_instruction",
        source_records_path=source_path,
        correction_records_path=correction_path,
        origin="machine_generated",
        output=output,
        receipt_output=receipt_path,
        allow_test_fixtures=True,
        v011_manifest=exporter.DEFAULT_V011_MANIFEST,
        v02_packet=exporter.DEFAULT_V02_PACKET,
        extra_evaluation_artifacts=(),
    )
    output_rows = read_jsonl(output)
    assert [row["lineage"]["correction_record_id"] for row in output_rows] == [
        row["record_id"] for row in correction_rows
    ]
    assert receipt["counts"]["exported_records"] == 2
    assert receipt["determinism"]["ordering"] == ("canonical upstream packet order; unique correction record ID")


def test_distinct_corrections_sharing_long_context_are_not_near_deduplicated(
    tmp_path: Path,
) -> None:
    text = (
        "У розгорнутому навчальному реченні навмисно залишено помилку, щоб "
        "перевірити перше незалежне виправлення, а наприкінці додано окремий "
        "недолік для другого незалежного виправлення в тому самому контексті."
    )
    correction_rows = [
        correction_record(
            text,
            candidate_id="candidate.synthetic-001",
            span_text="помилку",
            correction="похибку",
        ),
        correction_record(
            text,
            candidate_id="candidate.synthetic-002",
            span_text="недолік",
            correction="ваду",
        ),
    ]
    source_path = tmp_path / "source.jsonl"
    correction_path = tmp_path / "correction.jsonl"
    output = tmp_path / "output.jsonl"
    receipt_path = tmp_path / "receipt.json"
    write_jsonl(source_path, [source_record(text)])
    write_jsonl(correction_path, correction_rows)
    receipt = exporter.export_correction_family(
        view_kind="correction_instruction",
        source_records_path=source_path,
        correction_records_path=correction_path,
        origin="machine_generated",
        output=output,
        receipt_output=receipt_path,
        allow_test_fixtures=True,
        v011_manifest=exporter.DEFAULT_V011_MANIFEST,
        v02_packet=exporter.DEFAULT_V02_PACKET,
        extra_evaluation_artifacts=(),
    )
    assert len(read_jsonl(output)) == 2
    assert receipt["counts"]["exported_records"] == 2
    assert not any(reason.startswith("excluded_intra_view_duplicate_") for reason in receipt["counts"])


def test_quality_filter_accepts_resolved_acceptable_fixture_only_as_fixture(
    tmp_path: Path,
) -> None:
    text = "У цьому синтетичному реченні є помилку для перевірки."
    source_path = tmp_path / "source.jsonl"
    correction_path = tmp_path / "correction.jsonl"
    output = tmp_path / "output.jsonl"
    receipt_path = tmp_path / "receipt.json"
    write_jsonl(source_path, [source_record(text)])
    write_jsonl(
        correction_path,
        [correction_record(text, decision_name="acceptable_as_is", correction=None)],
    )
    exporter.export_correction_family(
        view_kind="quality_filter",
        source_records_path=source_path,
        correction_records_path=correction_path,
        origin="machine_generated",
        output=output,
        receipt_output=receipt_path,
        allow_test_fixtures=True,
        v011_manifest=exporter.DEFAULT_V011_MANIFEST,
        v02_packet=exporter.DEFAULT_V02_PACKET,
        extra_evaluation_artifacts=(),
    )
    row = read_jsonl(output)[0]
    assert row["payload"] == {
        "decision": "acceptable_as_is",
        "label": "acceptable",
        "text": text,
    }
    assert row["eligibility"]["model_training_eligible"] is False


def test_derived_correction_target_is_checked_for_evaluation_contamination(
    tmp_path: Path,
) -> None:
    text = "У цьому синтетичному реченні є помилку для перевірки."
    evaluation_text = exporter.v011_items(exporter.DEFAULT_V011_MANIFEST)[0]["source"]
    record = correction_record(text, correction=evaluation_text)
    source_path = tmp_path / "source.jsonl"
    correction_path = tmp_path / "correction.jsonl"
    output = tmp_path / "output.jsonl"
    receipt_path = tmp_path / "receipt.json"
    write_jsonl(source_path, [source_record(text)])
    write_jsonl(correction_path, [record])
    receipt = exporter.export_correction_family(
        view_kind="correction_instruction",
        source_records_path=source_path,
        correction_records_path=correction_path,
        origin="machine_generated",
        output=output,
        receipt_output=receipt_path,
        allow_test_fixtures=True,
        v011_manifest=exporter.DEFAULT_V011_MANIFEST,
        v02_packet=exporter.DEFAULT_V02_PACKET,
        extra_evaluation_artifacts=(),
    )
    assert output.read_bytes() == b""
    assert receipt["counts"]["excluded_records"] == 1
    assert any(key.startswith("excluded_evaluation_contamination_") for key in receipt["counts"])


def test_recipe_binds_exact_fixture_view_but_never_authorizes_training(
    tmp_path: Path,
) -> None:
    view, receipt = export_fixture_pretraining(tmp_path)
    config_path = tmp_path / "recipe-config.json"
    output = tmp_path / "recipe-manifest.json"
    config_path.write_text(json.dumps(recipe_config()), encoding="utf-8")
    with pytest.raises(exporter.ExportError, match="fixture view"):
        exporter.build_recipe_manifest(
            config_path=config_path,
            view_path=view,
            view_receipt_path=receipt,
            output=output,
            allow_test_fixtures=False,
        )
    manifest = exporter.build_recipe_manifest(
        config_path=config_path,
        view_path=view,
        view_receipt_path=receipt,
        output=output,
        allow_test_fixtures=True,
    )
    assert manifest["view_artifact"]["sha256"] == exporter.sha256_file(view)
    assert manifest["view_receipt"]["sha256"] == exporter.sha256_file(receipt)
    assert manifest["execution"] == {
        "execution_state": "not_run",
        "model_call_performed": False,
        "test_fixture_mode": True,
        "training_authorized": False,
        "training_performed": False,
    }
    assert manifest["preparation"]["model_training_eligible_records"] == 0
    assert manifest["preparation"]["test_fixture_records"] == 1


def test_recipe_rejects_frozen_wikipedia_receipt_before_reading_view_or_writing_manifest(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    view, receipt_path = export_fixture_pretraining(tmp_path)
    receipt = exporter.read_json(receipt_path)
    receipt["source_family_selection"] = dict(exporter.WIKIPEDIA_FROZEN_SELECTION)
    receipt_path.write_text(exporter.canonical_json(receipt) + "\n", encoding="utf-8")
    config_path = tmp_path / "recipe-config.json"
    output = tmp_path / "recipe-manifest.json"
    config_path.write_text(json.dumps(recipe_config()), encoding="utf-8")
    monkeypatch.setattr(
        exporter,
        "validate_view_artifact",
        lambda **_kwargs: pytest.fail("frozen receipt must stop before view access"),
    )

    with pytest.raises(exporter.ExportError, match="frozen and ineligible"):
        exporter.build_recipe_manifest(
            config_path=config_path,
            view_path=view,
            view_receipt_path=receipt_path,
            output=output,
            allow_test_fixtures=True,
        )
    assert not output.exists()


def test_recipe_rejects_marker_removal_for_canonical_frozen_view_identity(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    view, receipt_path = export_fixture_pretraining(tmp_path)
    receipt = exporter.read_json(receipt_path)
    receipt["output"]["sha256"] = "0cf114d1b9982984f8666f5e856043a851084c6934dbb6ea7ea98486710e9ed1"
    receipt_path.write_text(exporter.canonical_json(receipt) + "\n", encoding="utf-8")
    config_path = tmp_path / "recipe-config.json"
    output = tmp_path / "recipe-manifest.json"
    config_path.write_text(json.dumps(recipe_config()), encoding="utf-8")
    monkeypatch.setattr(
        exporter,
        "validate_view_artifact",
        lambda **_kwargs: pytest.fail("missing frozen marker must stop before view access"),
    )

    with pytest.raises(exporter.ExportError, match="view receipt schema violation"):
        exporter.build_recipe_manifest(
            config_path=config_path,
            view_path=view,
            view_receipt_path=receipt_path,
            output=output,
            allow_test_fixtures=True,
        )
    assert not output.exists()


def test_recipe_rejects_wrong_objective_and_moving_revision(tmp_path: Path) -> None:
    view, receipt = export_fixture_pretraining(tmp_path)
    config = recipe_config()
    config["objective"] = "pairwise_preference"
    config_path = tmp_path / "wrong-objective.json"
    config_path.write_text(json.dumps(config), encoding="utf-8")
    with pytest.raises(exporter.ExportError, match="objective"):
        exporter.build_recipe_manifest(
            config_path=config_path,
            view_path=view,
            view_receipt_path=receipt,
            output=tmp_path / "manifest.json",
            allow_test_fixtures=True,
        )
    config = recipe_config()
    config["base_model"]["revision"] = "main"
    config_path.write_text(json.dumps(config), encoding="utf-8")
    with pytest.raises(exporter.ExportError, match="schema violation"):
        exporter.build_recipe_manifest(
            config_path=config_path,
            view_path=view,
            view_receipt_path=receipt,
            output=tmp_path / "manifest.json",
            allow_test_fixtures=True,
        )


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("learning_rate", "0", "learning_rate"),
        ("epochs", "0", "epochs"),
    ],
)
def test_recipe_rejects_non_positive_training_values(
    tmp_path: Path,
    field: str,
    value: str,
    message: str,
) -> None:
    view, receipt = export_fixture_pretraining(tmp_path)
    config = recipe_config()
    config["hyperparameters"][field] = value
    config_path = tmp_path / "invalid-hyperparameter.json"
    config_path.write_text(json.dumps(config), encoding="utf-8")
    with pytest.raises(exporter.ExportError, match=message):
        exporter.build_recipe_manifest(
            config_path=config_path,
            view_path=view,
            view_receipt_path=receipt,
            output=tmp_path / "manifest.json",
            allow_test_fixtures=True,
        )


def test_recipe_rejects_unbound_template_and_invalid_split(tmp_path: Path) -> None:
    view, receipt = export_fixture_pretraining(tmp_path)
    config = recipe_config()
    config_path = tmp_path / "invalid-preparation.json"
    config["data_preparation"]["rendering_template"] = "{{different_text}}"
    config_path.write_text(json.dumps(config), encoding="utf-8")
    with pytest.raises(exporter.ExportError, match="template hash"):
        exporter.build_recipe_manifest(
            config_path=config_path,
            view_path=view,
            view_receipt_path=receipt,
            output=tmp_path / "manifest.json",
            allow_test_fixtures=True,
        )
    config = recipe_config()
    config["data_preparation"]["split"]["validation_buckets"] = 10_000
    config_path.write_text(json.dumps(config), encoding="utf-8")
    with pytest.raises(exporter.ExportError, match="validation split"):
        exporter.build_recipe_manifest(
            config_path=config_path,
            view_path=view,
            view_receipt_path=receipt,
            output=tmp_path / "manifest.json",
            allow_test_fixtures=True,
        )


@pytest.mark.parametrize("redistribution", ["denied", "unknown"])
@pytest.mark.parametrize("operation,expected", [("local_learning", 1), ("public_redistribution", 0)])
def test_human_source_local_permission_is_not_public_authority(tmp_path, redistribution, operation, expected):
    # Controlled rights/review fixtures, not an authorization for a real corpus.
    text = "Dataset Ukrainian source text must be human-authored."
    record = source_record(text, source_family="human_fixture")
    record["rights"]["redistribution"]["status"] = redistribution
    payload = source_payload(text)
    payload.update(origin="human_authored", test_fixture=False)
    write_jsonl(tmp_path / "sources.jsonl", [record])
    write_jsonl(tmp_path / "payloads.jsonl", [payload])
    receipt = exporter.export_pretraining(
        source_records_path=tmp_path / "sources.jsonl",
        payloads_path=tmp_path / "payloads.jsonl",
        origin="human_authored",
        representation_view="faithful_literary",
        output=tmp_path / "output.jsonl",
        receipt_output=tmp_path / "receipt.json",
        allow_test_fixtures=False,
        operation=operation,
        v011_manifest=exporter.DEFAULT_V011_MANIFEST,
        v02_packet=exporter.DEFAULT_V02_PACKET,
        extra_evaluation_artifacts=(),
    )
    assert receipt["output"]["records"] == expected
    assert receipt["admission"]["operation"] == operation
    assert len(read_jsonl(tmp_path / "output.jsonl")) == expected
    if expected:
        assert receipt["counts"]["model_training_eligible_records"] == 1


@pytest.mark.parametrize("origin", ["machine_generated", "machine_translated", "human_revised_synthetic"])
def test_machine_origin_cannot_become_training_eligible(tmp_path, origin):
    text = "Origin mutation safety input."
    record = source_record(text)
    payload = source_payload(text)
    payload.update(origin=origin, test_fixture=False)
    write_jsonl(tmp_path / "sources.jsonl", [record])
    write_jsonl(tmp_path / "payloads.jsonl", [payload])
    receipt = exporter.export_pretraining(
        source_records_path=tmp_path / "sources.jsonl",
        payloads_path=tmp_path / "payloads.jsonl",
        origin=origin,
        representation_view="faithful_literary",
        output=tmp_path / "output.jsonl",
        receipt_output=tmp_path / "receipt.json",
        allow_test_fixtures=True,
        v011_manifest=exporter.DEFAULT_V011_MANIFEST,
        v02_packet=exporter.DEFAULT_V02_PACKET,
        extra_evaluation_artifacts=(),
    )
    assert receipt["output"]["records"] == 0
    assert receipt["counts"]["excluded_source_origin_not_human_authored"] == 1


def test_full_source_cannot_relabel_unrelated_text():
    payload = source_payload("Substituted text with an internally consistent hash.")
    payload["source_content_sha256"] = exporter.sha256_text("Actual source bytes.")
    with pytest.raises(exporter.ExportError, match="full source payload text"):
        exporter.validate_source_payload_semantics(payload)


@pytest.mark.parametrize("view_kind", ["correction_instruction", "preference", "quality_filter"])
@pytest.mark.parametrize("operation,expected", [("local_learning", 1), ("public_redistribution", 0)])
def test_correction_consumer_permissions_are_operation_specific(tmp_path, view_kind, operation, expected):
    text = "У цьому синтетичному реченні є помилку для перевірки."
    record = source_record(text)
    record["rights"]["redistribution"]["status"] = "denied"
    write_jsonl(tmp_path / "source.jsonl", [record])
    write_jsonl(tmp_path / "correction.jsonl", [correction_record(text)])
    receipt = exporter.export_correction_family(
        view_kind=view_kind,
        source_records_path=tmp_path / "source.jsonl",
        correction_records_path=tmp_path / "correction.jsonl",
        origin="machine_generated",
        output=tmp_path / "output.jsonl",
        receipt_output=tmp_path / "receipt.json",
        operation=operation,
        allow_test_fixtures=True,
        v011_manifest=exporter.DEFAULT_V011_MANIFEST,
        v02_packet=exporter.DEFAULT_V02_PACKET,
        extra_evaluation_artifacts=(),
    )
    assert receipt["output"]["records"] == expected
    assert receipt["admission"]["operation"] == operation


def test_recipe_rejects_machine_view_relabelled_as_training_eligible(tmp_path):
    view, _ = export_fixture_pretraining(tmp_path)
    rows = read_jsonl(view)
    rows[0]["eligibility"].update(test_fixture=False, model_training_eligible=True)
    write_jsonl(view, rows)
    schemas, registry = exporter.schema_bundle()
    validator = exporter.validator_for(exporter.PRETRAIN_SCHEMA, schemas=schemas, registry=registry)
    with pytest.raises(exporter.ExportError, match="requires human-authored source text"):
        exporter.validate_view_artifact(view_path=view, view_kind="continued_pretraining", validator=validator)


def test_extra_jsonl_short_and_single_token_near_eval_texts_are_excluded_without_metadata_poisoning(
    tmp_path: Path,
) -> None:
    """Defect class: short/low-token explicit eval texts leak from extra JSONL or short metadata poisons exclusions."""
    short_marker = "0123456789abcde"
    single_token_48 = "a" * 48
    single_token_48_near = ("a" * 47) + "b"
    single_token_32 = "c" * 32
    metadata_id_48 = "m" * 48
    metadata_id_48_near = ("m" * 47) + "n"
    v02_ref_text = "short-v02-ref"
    derived_rule_text = "derived rule description covering four tokens here"
    positive_text = "Цей незалежний позитивний запис має вільно пройти експорт."

    extra_jsonl = tmp_path / "extra-eval.jsonl"
    write_jsonl(
        extra_jsonl,
        [
            {
                "id": "eval-1",
                "date": "2026-08-01",
                "status": "cleared",
                "lang": "uk",
                "record_hash": metadata_id_48,
                "source": short_marker,
                "target": "short-target-1",
                "reference": {"reference_id": "ref-0", "text": "short-ref-dict", "status": "ok"},
                "references": [
                    "short-ref-str",
                    {"annotator_index": "1", "target": "short-ref-tgt"},
                    ["2", v02_ref_text, exporter.sha256_text(v02_ref_text)],
                ],
                "provenance": {"source": "UA-GEC", "date": "2026-08-01"},
                "evidence": [{"source": "vesum", "status": "attested"}],
                "custom_rule_note": derived_rule_text,
            },
            {
                "case_id": "case-2",
                "payload": {"source": single_token_48},
                "expected": {"accepted_texts": [single_token_32], "action": "preserve"},
            },
            {
                "blind_reviewer_view": {"source": "  Mixed\tCase   Text  "},
            },
        ],
    )

    registry = exporter.build_exclusion_registry(
        v011_manifest=exporter.DEFAULT_V011_MANIFEST,
        v02_packet=exporter.DEFAULT_V02_PACKET,
        extra_artifacts=(extra_jsonl,),
    )

    # Explicit evaluation texts match at <16 chars, across NFKC/casefold/whitespace normalization,
    # and via near matching / containment at >=32 chars even with a single token.
    for value in (
        short_marker,
        "0123456789ABCDE",
        "０１２３４５６７８９ａｂｃｄｅ",
        "short-target-1",
        "short-ref-dict",
        "short-ref-str",
        "short-ref-tgt",
        v02_ref_text,
        "mixed case text",
    ):
        match = registry.match(value)
        assert match.matched is True, f"expected explicit exact match for {value!r}"
        assert match.method == "exact_normalized"

    near_match = registry.match(single_token_48_near)
    assert near_match.matched is True
    assert near_match.method == "character_sequence"

    containment_match = registry.match(f"prefix {single_token_32} suffix")
    assert containment_match.matched is True
    assert containment_match.method == "character_containment"

    # Derived-rule policy remains active for long multi-token non-explicit strings.
    assert registry.match(derived_rule_text).matched is True
    assert registry.match(derived_rule_text[:-1] + "!").matched is True
    assert registry.match(metadata_id_48).matched is True
    assert registry.match(metadata_id_48_near).matched is False

    # Short metadata fields (IDs, dates, statuses, provenance/evidence sources) must not poison exclusions.
    for metadata_value in (
        "eval-1",
        "2026-08-01",
        "cleared",
        "uk",
        "ref-0",
        "ok",
        "1",
        "2",
        "UA-GEC",
        "vesum",
        "attested",
        "case-2",
        "preserve",
    ):
        assert registry.match(metadata_value).matched is False, f"metadata poisoned registry: {metadata_value!r}"

    # Real exporter end-to-end check: unaffected positive control exports while short forbidden row is blocked.
    source_path = tmp_path / "source.jsonl"
    payload_path = tmp_path / "payload.jsonl"
    output = tmp_path / "pretraining.jsonl"
    receipt_path = tmp_path / "pretraining.receipt.json"
    write_jsonl(
        source_path,
        [
            source_record(positive_text, record_id="record.synthetic-001"),
            source_record(short_marker, record_id="record.synthetic-002"),
            source_record(single_token_48_near, record_id="record.synthetic-003"),
        ],
    )
    write_jsonl(
        payload_path,
        [
            source_payload(positive_text, payload_id="payload.synthetic-001", record_id="record.synthetic-001"),
            source_payload(short_marker, payload_id="payload.synthetic-002", record_id="record.synthetic-002"),
            source_payload(single_token_48_near, payload_id="payload.synthetic-003", record_id="record.synthetic-003"),
        ],
    )
    receipt = exporter.export_pretraining(
        source_records_path=source_path,
        payloads_path=payload_path,
        origin="machine_generated",
        representation_view="faithful_literary",
        output=output,
        receipt_output=receipt_path,
        allow_test_fixtures=True,
        v011_manifest=exporter.DEFAULT_V011_MANIFEST,
        v02_packet=exporter.DEFAULT_V02_PACKET,
        extra_evaluation_artifacts=(extra_jsonl,),
    )
    exported = read_jsonl(output)
    assert [row["payload"]["text"] for row in exported] == [positive_text]
    assert receipt["counts"]["exported_records"] == 1
    assert receipt["counts"]["excluded_evaluation_contamination_exact_normalized"] == 1
    assert receipt["counts"]["excluded_evaluation_contamination_character_sequence"] == 1
    receipt_raw = receipt_path.read_text(encoding="utf-8")
    assert short_marker not in receipt_raw
    assert str(tmp_path) not in receipt_raw


def test_extra_json_documents_text_line_files_and_structured_rules_respect_explicit_vs_derived_policy(
    tmp_path: Path,
) -> None:
    """Defect class: JSON arrays/manifests and text/extensionless extras miss short/near texts or YAML poisons."""
    json_list = tmp_path / "list.JSON"
    json_list.write_text(json.dumps(["short-arr-01", "d" * 48]), encoding="utf-8")

    json_packed = tmp_path / "packed.json"
    json_packed.write_text(
        json.dumps(
            {
                "record_layouts": {
                    "item": ["id", "source", "references"],
                    "reference": ["annotator_index", "target"],
                },
                "items": [["itm-1", "short-pack-src", [["0", "short-pack-ref"]]]],
            }
        ),
        encoding="utf-8",
    )

    json_items = tmp_path / "items.json"
    json_items.write_text(
        json.dumps(
            {
                "status": "draft",
                "items": [{"id": "row-1", "source": "short-item-src", "date": "2027-01-02"}],
            }
        ),
        encoding="utf-8",
    )

    json_unknown = tmp_path / "unknown.json"
    json_unknown.write_text(
        json.dumps({"code": "abc", "rule_text": "unknown json derived rule with several tokens"}),
        encoding="utf-8",
    )

    extensionless = tmp_path / "HELDOUT"
    extensionless.write_text("short-extless\n\n" + ("e" * 48) + "\n", encoding="utf-8")

    text_lines = tmp_path / "heldout.TXT"
    text_lines.write_text("short-txt-1\r\nline\u2028kept\r\n", encoding="utf-8")

    yaml_rules = tmp_path / "rules.yaml"
    yaml_rules.write_text(
        "version: 1.0\ncategories:\n  - cleared\n  description: derived yaml rule with multiple tokens\n",
        encoding="utf-8",
    )

    registry = exporter.build_exclusion_registry(
        v011_manifest=exporter.DEFAULT_V011_MANIFEST,
        v02_packet=exporter.DEFAULT_V02_PACKET,
        extra_artifacts=(json_list, json_packed, json_items, json_unknown, extensionless, text_lines, yaml_rules),
    )

    for expected_explicit in (
        "short-arr-01",
        "short-pack-src",
        "short-pack-ref",
        "short-item-src",
        "short-extless",
        "short-txt-1",
        "line kept",
    ):
        assert registry.match(expected_explicit).matched is True, f"missed explicit text {expected_explicit!r}"

    # Single-token near matches from JSON array and extensionless text file.
    assert registry.match(("d" * 47) + "x").method == "character_sequence"
    assert registry.match(("e" * 47) + "x").method == "character_sequence"

    # Derived rules from unknown JSON and YAML still match.
    assert registry.match("unknown json derived rule with several tokens").matched is True
    assert registry.match("description: derived yaml rule with multiple tokens").matched is True

    # Short metadata / YAML tokens / U+2028 split fragments must not poison exact matching.
    for non_match in (
        "itm-1",
        "row-1",
        "draft",
        "2027-01-02",
        "abc",
        "categories:",
        "- cleared",
        "version: 1.0",
        "line",
    ):
        assert registry.match(non_match).matched is False, f"unexpected poisoning for {non_match!r}"


def test_extra_artifact_aliasing_repeated_default_and_unreadable_inputs_fail_closed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Defect class: path aliasing or repeated defaults duplicate/drop protection, or unreadable extras leak raw errors."""
    baseline = exporter.build_exclusion_registry(
        v011_manifest=exporter.DEFAULT_V011_MANIFEST,
        v02_packet=exporter.DEFAULT_V02_PACKET,
        extra_artifacts=(),
    )

    # Repeated extras and symlink/relative aliases produce one artifact entry and no duplicate near fingerprints.
    extra = tmp_path / "extra.jsonl"
    write_jsonl(extra, [{"source": "0123456789abcde"}, {"source": "f" * 48}])
    symlink_extra = tmp_path / "alias.jsonl"
    symlink_extra.symlink_to(extra)
    relative_alias = extra.parent / "." / extra.name

    once = exporter.build_exclusion_registry(
        v011_manifest=exporter.DEFAULT_V011_MANIFEST,
        v02_packet=exporter.DEFAULT_V02_PACKET,
        extra_artifacts=(extra,),
    )
    repeated = exporter.build_exclusion_registry(
        v011_manifest=exporter.DEFAULT_V011_MANIFEST,
        v02_packet=exporter.DEFAULT_V02_PACKET,
        extra_artifacts=(extra, extra, symlink_extra, relative_alias),
    )
    assert repeated.artifacts == once.artifacts
    assert len(repeated.artifacts) == len(baseline.artifacts) + 1
    assert len(repeated.near_texts) == len(once.near_texts)

    # Repeating a default artifact (directly or via external symlink alias) must not duplicate receipt entries
    # and must upgrade a non-manifest default artifact's explicit evaluation texts without losing deduplication.
    synthetic_default = tmp_path / "synthetic-default.jsonl"
    write_jsonl(synthetic_default, [{"id": "sd-1", "source": "short-def-extra"}])
    symlink_synthetic_default = tmp_path / "synthetic-default-link.jsonl"
    symlink_synthetic_default.symlink_to(synthetic_default)
    monkeypatch.setattr(
        exporter,
        "DEFAULT_EVALUATION_ARTIFACTS",
        (*exporter.DEFAULT_EVALUATION_ARTIFACTS, synthetic_default),
    )
    default_only = exporter.build_exclusion_registry(
        v011_manifest=exporter.DEFAULT_V011_MANIFEST,
        v02_packet=exporter.DEFAULT_V02_PACKET,
        extra_artifacts=(),
    )
    assert default_only.match("short-def-extra").matched is False
    repeated_default = exporter.build_exclusion_registry(
        v011_manifest=exporter.DEFAULT_V011_MANIFEST,
        v02_packet=exporter.DEFAULT_V02_PACKET,
        extra_artifacts=(exporter.DEFAULT_V011_MANIFEST, synthetic_default, symlink_synthetic_default),
    )
    assert repeated_default.artifacts == default_only.artifacts
    assert repeated_default.match("short-def-extra").matched is True
    assert repeated_default.match("sd-1").matched is False

    # Missing, directory, broken symlink, symlink loop, unreadable permissions, invalid UTF-8,
    # and malformed JSON/JSONL all fail closed with ExportError.
    broken_link = tmp_path / "broken.jsonl"
    broken_link.symlink_to(tmp_path / "does-not-exist.jsonl")
    loop_a = tmp_path / "loop_a.jsonl"
    loop_b = tmp_path / "loop_b.jsonl"
    loop_a.symlink_to(loop_b)
    loop_b.symlink_to(loop_a)
    bad_utf8_txt = tmp_path / "bad.txt"
    bad_utf8_txt.write_bytes(b"\xff\xfe\x00")
    bad_utf8_json = tmp_path / "bad.json"
    bad_utf8_json.write_bytes(b"\xff\xfe")
    bad_utf8_jsonl = tmp_path / "bad.jsonl"
    bad_utf8_jsonl.write_bytes(b"\xff\xfe\n")
    bad_json = tmp_path / "malformed.json"
    bad_json.write_text("{not-json", encoding="utf-8")
    bad_jsonl = tmp_path / "malformed.jsonl"
    bad_jsonl.write_text('["not-an-object"]\n', encoding="utf-8")
    unreadable = tmp_path / "unreadable.jsonl"
    write_jsonl(unreadable, [{"source": "0123456789abcde"}])
    unreadable.chmod(0o000)

    bad_paths: list[Path] = [
        tmp_path / "missing.jsonl",
        tmp_path,
        broken_link,
        loop_a,
        bad_utf8_txt,
        bad_utf8_json,
        bad_utf8_jsonl,
        bad_json,
        bad_jsonl,
    ]
    if exporter.os.geteuid() != 0:
        bad_paths.append(unreadable)

    try:
        for bad_path in bad_paths:
            with pytest.raises(exporter.ExportError):
                exporter.build_exclusion_registry(
                    v011_manifest=exporter.DEFAULT_V011_MANIFEST,
                    v02_packet=exporter.DEFAULT_V02_PACKET,
                    extra_artifacts=(bad_path,),
                )
    finally:
        unreadable.chmod(0o600)
