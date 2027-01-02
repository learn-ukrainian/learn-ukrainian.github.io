"""Synthetic Phase 5 mechanics. These fixtures never certify Ukrainian or real cards."""

from __future__ import annotations

import copy
import gzip
import json
import os
import secrets
import subprocess
import sys
from pathlib import Path

import pytest

from scripts.atlas import word_card_certification as cert
from scripts.atlas import word_card_golden_set as gold
from scripts.atlas import word_card_human_audit as human
from scripts.projects.open_model_data.word_cards import dataset_projection
from tests.test_word_card_golden_set import write
from tests.word_card_certification_fixtures import (
    SEATS,
    CertificationFixture,
    SelectionFixture,
    agy_review_task,
    approve_synthetic_range,
    certification_fixture,  # noqa: F401
    native_inspection,
)


@pytest.fixture
def packet(tmp_path, certification):
    root = tmp_path / "phase5"
    root.mkdir()
    return CertificationFixture(root, certification)


def test_certification_fingerprint_includes_exact_replay_import_closure():
    """Defect class: the certification fingerprint omits code the replay runs (an executed module outside the
    fingerprint), including the modules the v4 selection replay loads lazily."""
    measured = subprocess.check_output(
        [sys.executable, "-I", "-B", "-c", """
import json
import sys
from pathlib import Path

sys.path.insert(0, sys.argv[1])
import scripts.atlas.word_card_certification
import scripts.atlas.word_card_assembly
import scripts.atlas.word_card_assertion_check
import scripts.atlas.a1_card_examples
import scripts.atlas.a1_card_projection
import scripts.atlas.a1_selection
import scripts.atlas.word_card_verify
import scripts.atlas.word_card_human_audit
import scripts.rag.source_query
import scripts.rag.word_identity
import scripts.atlas.word_card_universe
import scripts.projects.open_model_data.word_cards.dataset_projection
import scripts.review.receipts.outcomes
import lu_machinery.agent_runtime.adapters.agy
import lu_machinery.review.record_cf_verdict
from lu_machinery.common.repo_root import machinery_root
from lu_machinery.dispatcher.providers import agy

# Exercise the lazy validator used for original50 attestation.
agy.identity_failure("fixture-unknown", None)
checkout = Path(sys.argv[1])
runtime = Path(sys.prefix).resolve()
paths = set()
for module in tuple(sys.modules.values()):
    origin = getattr(module, "__file__", None)
    if origin is not None:
        path = Path(origin).resolve()
        if path.is_relative_to(machinery_root()) or path.is_relative_to(checkout) and not path.is_relative_to(runtime):
            paths.add(str(path))
print(json.dumps(sorted(paths)))
""", str(cert.PROJECT_ROOT)],
        text=True,
        timeout=30,
    )
    expected = set(map(Path, json.loads(measured)))
    assert cert.PROJECT_ROOT / "scripts/wiki/sum20_official.py" in expected
    # Every module a real v4 selection replay loaded outside the earlier closure (measured 2026-12-03): a change to
    # any of them must change the fingerprint.
    assert {cert.PROJECT_ROOT / path for path in (
        "scripts/atlas/a1_selection.py", "scripts/atlas/a1_slice6_inputs.py", "scripts/atlas/word_card_verify.py",
        "scripts/atlas/a1_card_projection.py", "scripts/atlas/a1_card_capture.py", "scripts/atlas/atlas_db.py",
        "scripts/atlas/a1_card_examples.py", "scripts/audit/generate_sentence_inventory.py",
        "scripts/rag/source_query.py", "scripts/rag/word_identity.py")} <= expected
    # The pilot-only WP3 reader is never executed by a replay, so it stays outside.
    assert cert.PROJECT_ROOT / "scripts/projects/open_model_data/review_build/components/c3_relations.py" not in expected
    assert set(cert.replay_implementation_paths()) == expected
    authority = cert.CertificationAuthority()
    assert authority.replay_implementation == authority.fingerprint((
        *expected, cert.PROJECT_ROOT / "uv.lock", cert.PROJECT_ROOT / ".python-version",
        cert.PROJECT_ROOT / "scripts/config/vesum_source.lock.json",
    ))


def _native50_engine_shape(tmp_path):
    """Parser controls only: no task approval, live authority, or cohort certification."""
    frozen = {key: "a" * 64 for key in ("implementation_sha256", "rules_sha256", "inputs_sha256")}
    spec = {"frozen": frozen,
            "heldout_selection": {"path": "ENGINE", "sha256": "d" * 64},
            "heldout_input": {"path": "ENGINE", "sha256": "e" * 64}}
    population = {"heldout": [{"card_id": f"ENGINE-{i}", "card_version": "ENGINE-v1",
        "current_version_matches": True, "assertions": [],
        "card": {"key_at_creation": {"spelling": "ENGINE"}}} for i in range(50)]}
    actor = {"task_id": "ENGINE-AUTHOR", "run_nonce": "b" * 32, "model": "gpt-6.1-sol", "family": "openai"}
    record = tmp_path / "engine-freeze.txt"
    record.write_text("ENGINE-FREEZER gpt-6.1-sol")
    freezer = {"identity": "ENGINE-FREEZER", "model": "gpt-6.1-sol", "task": None,
               "identity_span": [0, 14], "model_identity_span": [0, 14], "model_span": [15, 26],
               "record": {"path": str(record), "sha256": gold.sha(record.read_bytes())},
               "model_record": {"path": str(record), "sha256": gold.sha(record.read_bytes())}}
    opaque = {"path": "ENGINE", "sha256": "c" * 64}
    inspection = {"schema_version": "a1-original50-inspection.v1", "frozen": frozen,
        "selection_sha256": "d" * 64, "input_sha256": "e" * 64,
        "scope_sha256": cert.digest({"frozen": frozen, "heldout": population["heldout"]}),
        "authors": [actor], "freezer": freezer, "producer": {**actor, "task_id": "ENGINE-PRODUCER", "family": "google"},
        "transcript": opaque, "result": opaque}
    return inspection, population, spec


def test_native_original50_membership_version_and_source_drift_refuse(tmp_path):
    """Granted native50 class A: the real adapter's exact scope never shrinks."""
    inspection, population, spec = _native50_engine_shape(tmp_path)
    assert cert._native50_scope(inspection, population, spec) == inspection["scope_sha256"]
    for fault in ("membership", "version", "source"):
        changed = copy.deepcopy(population)
        if fault == "membership":
            changed["heldout"].pop()
        elif fault == "version":
            changed["heldout"][0]["card_version"] = "ENGINE-v2"
        else:
            changed["heldout"][0]["assertions"] = [{"source_changed": True}]
        with pytest.raises(ValueError, match="original50_membership_version_or_source_changed"):
            cert._native50_scope(inspection, changed, spec)
    # The steward-pinned held-out membership and input bind the inspection, not module constants.
    for name in ("heldout_selection", "heldout_input"):
        with pytest.raises(ValueError, match="original50_selection_or_input_changed"):
            cert._native50_scope(inspection, population, {**spec, name: {"path": "ENGINE", "sha256": "f" * 64}})


def test_native_original50_untrusted_identity_freezer_and_per_card_sources_refuse(tmp_path, monkeypatch):
    """Granted class B: no accepted human/model evidence is created by these controls."""
    from lu_machinery.review import record_cf_verdict as reviews

    inspection, _, _ = _native50_engine_shape(tmp_path)
    producer = inspection["producer"]
    task_root = tmp_path / "tasks"
    task_root.mkdir()
    reply = b'ENGINE_FIXTURE_NOT_HUMAN_APPROVAL'
    (task_root / (producer["task_id"] + ".result")).write_bytes(reply)
    task = {"status": "done", "review_branch": "engine-control", "agent": "codex", "model": "gpt-6.1-sol",
        "resolved_model": "gpt-6.1-sol", "resolved_model_known": True, "resolved_model_source": "codex-stream-json",
        "repository": "learn-ukrainian/learn-ukrainian.github.io", "run_nonce": producer["run_nonce"],
        "result_sha256": gold.sha(reply), "returncode": 0, "error": None}
    for fault in ("unfinished", "nonce", "model-family"):
        bad = {**task, **({"status": "cancelled"} if fault == "unfinished" else
                         {"run_nonce": "d" * 32} if fault == "nonce" else {})}
        (task_root / (producer["task_id"] + ".json")).write_text(json.dumps(bad))
        reason = {"unfinished": "review task is not done", "nonce": "original50_task_identity_mismatch",
                  "model-family": "original50_actor_model_mismatch"}[fault]
        with pytest.raises((ValueError, reviews.RecordError), match=reason):
            cert._native_task(producer, task_root)
    freezer = inspection["freezer"]
    # The corrected criterion allows the same model family, with a different traced identity.
    cert._native50_freezer(freezer, inspection["authors"], producer, tmp_path)
    for identity in (inspection["authors"][0]["task_id"], producer["task_id"], "UNTRACEABLE"):
        changed = {**freezer, "identity": identity}
        if identity != "UNTRACEABLE":
            record = tmp_path / "same-task.txt"
            record.write_text(identity + " " + freezer["model"])
            changed.update(record={"path": str(record), "sha256": gold.sha(record.read_bytes())},
                           model_record={"path": str(record), "sha256": gold.sha(record.read_bytes())},
                           identity_span=[0, len(identity)], model_identity_span=[0, len(identity)],
                           model_span=[len(identity) + 1, len(record.read_text())])
        with pytest.raises(ValueError, match="original50_freezer"):
            cert._native50_freezer(changed, inspection["authors"], producer, tmp_path)
    score = {"reason": "ENGINE only", "calls": [{"conversation_id": "ENGINE", "step_index": 1,
        "quote": "ENGINE", "span": [0, 6]}]}
    call = {"parameters": {"ToolName": "query_sum20", "Arguments": {"word": "ENGINE"}}, "output": "ENGINE capture"}
    for facet in ("meaning", "stress"):
        for fault in ("absent", "wrong-card", "missing-body", "wrong-quote"):
            altered = copy.deepcopy(call)
            if fault == "wrong-card":
                altered["parameters"]["Arguments"]["word"] = "OTHER"
            elif fault == "missing-body":
                altered["output"] = ""
            elif fault == "wrong-quote":
                altered["output"] = "OTHER capture"
            with pytest.raises(ValueError, match=r"original50_(per_card_sources_missing|source_quote_unsupported)"):
                cert._native50_sources(score, facet, "ENGINE", {} if fault == "absent" else {("ENGINE", 1): altered})
    # A complete engine protocol exercises the real custody/parser boundary.
    # These temporary records cannot enter evaluate_certification's real A1 path.
    _, population, spec = _native50_engine_shape(tmp_path)
    engine = tmp_path / "engine"
    engine.mkdir()
    inspection = native_inspection(engine, monkeypatch, population["heldout"], spec["frozen"],
                                   spec["heldout_selection"]["sha256"], spec["heldout_input"]["sha256"])
    spec["heldout_receipt"] = {"path": "ENGINE_INSPECTION", "sha256": cert.digest(inspection)}
    admission = {"status": "active", "record": "ENGINE_FIXTURE_NOT_HUMAN_APPROVAL",
                 "prerequisites": {"heldout_receipt": spec["heldout_receipt"], "heldout_authors": inspection["authors"],
                                   "heldout_freezer": inspection["freezer"]}}
    assert cert._verify_native50(inspection, population, spec, tmp_path, admission) == [
        {"id": inspection["authors"][0]["task_id"], "family": "openai"}]
    broken = copy.deepcopy(inspection)
    broken["transcript"]["sha256"] = "0" * 64
    with pytest.raises(ValueError):
        cert._verify_native50(broken, population, spec, tmp_path, admission)
    # The batch entry, not per-card review rows, must admit this inspection, its authors and freezer.
    for key in ("heldout_receipt", "heldout_authors", "heldout_freezer"):
        unadmitted = copy.deepcopy(admission)
        unadmitted["prerequisites"][key] = None
        with pytest.raises(ValueError, match="original50_not_steward_admitted"):
            cert._verify_native50(inspection, population, spec, tmp_path, unadmitted)


@pytest.mark.parametrize("separate", [False, True])
def test_producer_log_retention_preserves_replay_and_refuses_damaged_evidence(tmp_path, separate):
    root = tmp_path / "tasks"
    (root / "logs").mkdir(parents=True)
    producer = {"task_id": "engine-producer", "run_nonce": "b" * 32,
                "model": "gemini-4-neon-high", "family": "google"}
    transcript, result = agy_review_task(root, producer, {"ok": True}, [(1, "ENGINE")])
    log = Path(transcript["path"])
    raw = log.read_bytes()
    if separate:
        (tmp_path / "copy").write_bytes(raw)
        transcript["path"] = "copy"

    def replay():
        return cert._producer_evidence(producer, transcript, result, tmp_path, root, [], "engine")

    expected = replay()
    log.unlink()
    archived = root / "archive" / "logs" / log.name
    archived.parent.mkdir(parents=True)
    for path in (log, archived):
        for compressed in (True, False):
            stored = path.with_suffix(".log.gz") if compressed else path
            data = gzip.compress(raw) if compressed else raw
            stored.write_bytes(data)
            assert replay() == expected
            for damaged in (data[:-1], gzip.compress(raw + b" ") if compressed else raw + b" "):
                stored.write_bytes(damaged)
                with pytest.raises((ValueError, OSError)):
                    replay()
            stored.unlink()
            with pytest.raises(FileNotFoundError):
                replay()


def test_exact_receipt_and_export(packet):
    result = packet.evaluate()
    assert result["status"] == "CERTIFIED"
    assert result["case_count"] == 1
    assert result["strata"] == {"ordinary-control": 1}
    assert result["scores"] == {facet: {"passed": 2, "denominator": 2} for facet in cert.FACETS}
    assert result["controls"] == {name: {"detected": 2, "denominator": 2} for name in cert.CONTROL_FACETS}
    assert result["findings"] == []
    assert cert.verify_certification_receipt(packet.receipt(), packet.root) == result
    packet.approve()
    assert cert.load_certified_card_for_export(packet.card) == packet.card


def test_receipt_paths_replay_from_another_root(packet, tmp_path):
    reports = packet.root / "reports"
    reports.mkdir()
    packet.evaluation_path = reports / "evaluation.json"
    packet.save_evaluation()
    receipt = packet.evaluate()
    assert receipt["spec"] == {"path": "certification-spec.json", "sha256": packet.spec_sha}
    assert receipt["evaluation"] == {"path": "reports/evaluation.json", "sha256": packet.evaluation_sha}

    relocated = tmp_path / "relocated"
    (relocated / "reports").mkdir(parents=True)
    spec_path = relocated / packet.spec_path.name
    evaluation_path = relocated / "reports/evaluation.json"
    spec_path.write_bytes(packet.spec_path.read_bytes())
    evaluation_path.write_bytes(packet.evaluation_path.read_bytes())
    replay = cert.evaluate_certification(spec_path, packet.spec_sha, evaluation_path, packet.evaluation_sha)
    assert gold.canonical(replay) == gold.canonical(receipt)
    ref = write(relocated / "receipt.json", receipt)
    ref["path"] = "relocated/receipt.json"
    assert cert.verify_certification_receipt(ref, tmp_path) == receipt
    assert cert.certification_summary(ref, tmp_path)["status"] == "CERTIFIED"


@pytest.mark.parametrize("reader", [cert.verify_certification_receipt, cert.certification_summary])
@pytest.mark.parametrize("receipt", [None, [], {}, {"schema_version": "unknown"},
                                    {"schema_version": "word-card-certification-receipt.v1",
                                     "status": "CERTIFIED"}])
def test_malformed_receipt_envelope_is_typed_refusal(tmp_path, reader, receipt):
    ref = write(tmp_path / "receipt.json", receipt)
    with pytest.raises(cert.UncertifiedCardRefusal, match="Invalid exact-artifact receipt"):
        reader(ref, tmp_path)


@pytest.mark.parametrize("gate", ["complete_data_receipt", "mechanics_receipt", "gold_spec", "gold_seal", "isolation"])
def test_missing_prerequisite_refused(packet, gate):
    Path(packet.spec[gate]["path"]).unlink()
    with pytest.raises((ValueError, OSError)):
        packet.evaluate()


@pytest.mark.parametrize("gate", ["complete_data_receipt", "mechanics_receipt", "gold_spec", "gold_seal", "isolation"])
def test_pinned_prerequisite_drift_refused(packet, gate):
    Path(packet.spec[gate]["path"]).chmod(0o600)
    Path(packet.spec[gate]["path"]).write_bytes(b"{}")
    with pytest.raises(ValueError):
        packet.evaluate()


@pytest.mark.parametrize("fault", ["self", "same-family", "duplicate", "qualification", "one-family"])
def test_independent_qualified_evaluators_required(packet, fault):
    actors = packet.spec["evaluators"]
    if fault == "self":
        actors[0]["id"] = "code-author"
    elif fault == "same-family":
        actors[0]["family"] = "author-family"
    elif fault == "duplicate":
        actors[1]["id"] = actors[0]["id"]
    elif fault == "one-family":
        actors[1]["family"] = actors[0]["family"]
    else:
        actors[0]["qualification"]["sha256"] = "b" * 64
    packet.save_spec()
    with pytest.raises(ValueError):
        packet.evaluate()


@pytest.mark.parametrize("facet", cert.FACETS)
def test_each_semantic_facet_can_block_with_owned_findings(packet, facet):
    score = next(item for item in packet.evaluation["reports"][0]["items"][0]["scores"] if item["facet"] == facet)
    score.update(verdict="fail", findings=[{"code": "invented_ukrainian" if facet == "source_fidelity" else "material",
                                           "owner": "source-owner", "dependency": "new authenticated source evidence",
                                           "evidence": packet.gold.opaque}])
    packet.save_evaluation()
    result = packet.evaluate()
    assert result["status"] == "FAILED"
    assert result["scores"][facet] == {"passed": 1, "denominator": 2}
    assert result["findings"][0]["findings"][0]["owner"] == "source-owner"
    with pytest.raises(ValueError, match="Failed or stale"):
        cert.verify_certification_receipt(packet.receipt(), packet.root)


@pytest.mark.parametrize("name", cert.CONTROL_FACETS)
def test_missed_control_blocks_even_when_literal_comparator_detects_it(packet, name):
    index = next(i + 1 for i, row in enumerate(packet.spec["controls"]) if row["class"] == name)
    facet = cert.CONTROL_FACETS[name]
    score = next(row for row in packet.evaluation["reports"][0]["items"][index]["scores"] if row["facet"] == facet)
    score.update(verdict="pass", findings=[])
    packet.save_evaluation()
    result = packet.evaluate()
    assert result["status"] == "FAILED"
    assert result["controls"][name] == {"detected": 1, "denominator": 2}
    assert result["findings"][0]["findings"][0]["dependency"] == "repair missed planted control"


@pytest.mark.parametrize("fault", ["implementation", "rules", "parser", "source", "overlay", "suppression",
                                 "permissions", "gold", "evaluation", "card", "receipt", "spec"])
def test_exact_artifact_changes_invalidate_receipt(packet, fault, monkeypatch):
    ref = packet.receipt()
    if fault in {"implementation", "parser"}:
        packet.authority.code.write_text("changed parser or implementation")
    elif fault == "rules":
        packet.authority.rules.write_text("changed rules")
    elif fault == "permissions":
        packet.authority.register.write_text("changed register")
    elif fault in {"source", "overlay", "suppression"}:
        category, name = {"source": ("S", "source"), "overlay": ("O", "overlay"),
                          "suppression": ("O", "suppressions")}[fault]
        packet.authority.snapshots[category, name].write_text("changed input")
    elif fault == "gold":
        path = packet.gold.bundle / "answers.json"
        path.chmod(0o600)
        path.write_bytes(b"{}")
    else:
        path = {"evaluation": packet.evaluation_path, "card": packet.card_path,
                "receipt": Path(ref["path"]), "spec": packet.spec_path}[fault]
        path.write_bytes(b"{}")
    with pytest.raises((ValueError, KeyError)):
        cert.verify_certification_receipt(ref, packet.root)
    if fault in {"parser", "overlay", "suppression"}:
        card, _, current = approve_synthetic_range(packet, monkeypatch)
        if fault == "parser":
            packet.authority.code.write_text("changed parser again after range certification")
        else:
            path = current["overlay" if fault == "overlay" else "suppressions"]
            original = json.loads(path.read_bytes())
            write(path, {**original, "entries": ["new removal authority"]})
        with pytest.raises(cert.UncertifiedCardRefusal):
            cert.load_certified_card_for_export(card)


@pytest.mark.parametrize("fault", ["case", "item", "evaluator", "facet", "claim", "card-hash", "spec-hash", "inspection",
                                 "owner", "hidden-finding"])
def test_denominator_and_evidence_omissions_refused(packet, fault):
    report = packet.evaluation["reports"][0]
    score = report["items"][0]["scores"][0]
    if fault == "case":
        packet.spec["cases"].clear()
        packet.save_spec()
    elif fault == "item":
        report["items"].pop()
    elif fault == "evaluator":
        packet.evaluation["reports"].pop()
    elif fault == "facet":
        report["items"][0]["scores"].pop()
    elif fault == "claim":
        score["source_claims_sha256"] = "b" * 64
    elif fault == "card-hash":
        report["items"][0]["card_sha256"] = "b" * 64
    elif fault == "spec-hash":
        packet.evaluation["spec_sha256"] = "b" * 64
    elif fault == "inspection":
        report["items"][0]["inspected_complete_card"] = False
    elif fault == "owner":
        score.update(verdict="fail", findings=[])
    else:
        score["findings"] = [{"code": "wrong_identity", "owner": "repair", "dependency": "identity correction",
                               "evidence": packet.gold.opaque}]
    packet.save_evaluation()
    with pytest.raises(ValueError):
        packet.evaluate()


def test_legacy_approval_without_phase5_receipt_cannot_unlock_export(certification):
    certification.ledger["approved_reviews"][0].pop("certification_receipt")
    write(certification.ledger_path, certification.ledger)
    with pytest.raises(cert.UncertifiedCardRefusal, match="invalid certification authority"):
        cert.load_certified_card_for_export(certification.card)


def test_inventory_caches_receipt_only_within_one_run(packet, monkeypatch):
    packet.approve()
    original = cert.evaluate_certification
    calls = []

    def counted(*args):
        calls.append(True)
        return original(*args)

    monkeypatch.setattr(cert, "evaluate_certification", counted)
    with cert.certification_run():
        assert cert.load_certified_card_for_export(packet.card) == packet.card
        assert cert.load_certified_card_for_export(packet.card) == packet.card
    assert len(calls) == 1
    packet.authority.rules.write_text("changed after earlier run")
    with pytest.raises(cert.UncertifiedCardRefusal):
        cert.load_certified_card_for_export(packet.card)


@pytest.mark.parametrize("fault", ["missing-class", "unchanged", "foreign", "unrelated-change", "duplicate-id"])
def test_invalid_controls_refused(packet, fault):
    control = packet.spec["controls"][0]
    if fault == "missing-class":
        packet.spec["controls"].pop()
    elif fault == "duplicate-id":
        control["control_id"] = "case-001"
    else:
        card = json.loads(Path(control["card"]["path"]).read_bytes())
        if fault == "unchanged":
            card = packet.card
        elif fault == "foreign":
            card["card_id"] = "wc_abcdef012345"
        else:
            card["key_at_creation"]["spelling"] = "unrelated change"
        control["card"] = write(Path(control["card"]["path"]), card)
    packet.save_spec()
    with pytest.raises(ValueError):
        packet.evaluate()


@pytest.mark.parametrize("fault", ["status", "frozen", "cards", "author", "family", "evidence"])
def test_mechanics_acceptance_not_a_status_string(packet, fault):
    if fault == "status":
        packet.mechanics["status"] = "mechanics_only_uncertified"
    elif fault == "frozen":
        packet.mechanics["frozen"] = {**packet.mechanics["frozen"], "rules_sha256": "b" * 64}
    elif fault == "cards":
        packet.mechanics["cards_sha256"] = "b" * 64
    elif fault == "author":
        packet.mechanics["accepted_by"]["id"] = "code-author"
    elif fault == "family":
        packet.mechanics["accepted_by"]["family"] = "author-family"
    else:
        packet.mechanics["evidence"][0] = {"path": "missing-independent-proof", "sha256": "b" * 64}
    packet.spec["mechanics_receipt"] = write(packet.mechanics_path, packet.mechanics)
    packet.save_spec()
    with pytest.raises((ValueError, OSError)):
        packet.evaluate()


@pytest.mark.parametrize("fault", ["raw-source", "accounting-output", "qualification", "custody"])
def test_transitive_evidence_replayed(packet, fault):
    if fault == "raw-source":
        packet.gold.source.raw.write_bytes(b"modified source capture")
    elif fault == "accounting-output":
        path = Path(packet.gold.refs["accounting_receipt"]["path"]).parent / "SRC-ULIF.json"
        path.write_bytes(b"{}")
    elif fault == "custody":
        packet.gold.isolation["access_log"][0]["allowed"] = True
        packet.gold.save_custody()
        packet.spec["isolation"]["sha256"] = packet.gold.isolation_sha
        packet.save_spec()
    else:
        Path(packet.gold.opaque["path"]).write_bytes(b"modified proof")
    with pytest.raises(ValueError):
        packet.evaluate()


@pytest.mark.parametrize("fault", ["spec", "evaluation", "receipt"])
def test_copied_status_cannot_certify(packet, fault):
    if fault == "spec":
        packet.spec["frozen"]["implementation_sha256"] = "b" * 64
        packet.save_spec()
        with pytest.raises(ValueError):
            packet.evaluate()
    elif fault == "evaluation":
        packet.evaluation = {"schema_version": "word-card-language-evaluation.v1", "status": "CERTIFIED"}
        packet.save_evaluation()
        with pytest.raises(ValueError):
            packet.evaluate()
    else:
        ref = write(packet.root / "forged.json", {"schema_version": "word-card-certification-receipt.v1", "status": "CERTIFIED"})
        with pytest.raises((ValueError, KeyError)):
            cert.verify_certification_receipt(ref, packet.root)


def test_summary_publishes_counts_and_receipt_digest_without_private_content(packet):
    ref = packet.receipt()
    summary = cert.certification_summary(ref, packet.root)
    assert summary == {"schema_version": "word-card-certification-summary.v1", "status": "CERTIFIED",
                       "receipt_sha256": ref["sha256"], "case_count": 1, "evaluator_count": 2,
                       "scores": {facet: {"passed": 2, "denominator": 2} for facet in cert.FACETS},
                       "controls": {name: {"detected": 2, "denominator": 2} for name in cert.CONTROL_FACETS},
                       "finding_count": 0, "finding_codes": {}}
    assert all(value not in json.dumps(summary) for value in (str(packet.root), "case-001", "judge-one", "fixture-key"))


def test_failed_summary_retains_material_finding_counts(packet):
    score = packet.evaluation["reports"][0]["items"][0]["scores"][0]
    score.update(verdict="fail", findings=[{"code": "wrong_identity", "owner": "source-repair",
                                           "dependency": "correct attachment", "evidence": packet.gold.opaque}])
    packet.save_evaluation()
    summary = cert.certification_summary(packet.receipt(), packet.root)
    assert summary["status"] == "FAILED"
    assert summary["finding_count"] == 1
    assert summary["finding_codes"] == {"wrong_identity": 1}


def test_receipt_cannot_unlock_an_unevaluated_card(packet, monkeypatch):
    packet.approve()
    other = copy.deepcopy(packet.card)
    other["card_id"] = "wc_abcdef012345"
    packet.authority.approve(other)
    packet.authority.ledger["approved_reviews"][-1]["certification_receipt"] = packet.receipt()
    write(packet.authority.ledger_path, packet.authority.ledger)
    with pytest.raises(cert.UncertifiedCardRefusal, match="outside exact-artifact"):
        cert.load_certified_card_for_export(other)

    card, approval, _ = approve_synthetic_range(packet, monkeypatch)
    human_packet = json.loads(Path(approval["certification_receipt"]["path"]).read_bytes())["human_packet"]
    audit_input = packet.root / "range-human-packet.json"
    audit_output = packet.root / "range-human-packet.html"
    pin = write(audit_input, human_packet)["sha256"]
    assert human.main(["--packet", str(audit_input), "--sha256", pin, "--output", str(audit_output)]) == 0
    rendered = audit_output.read_text()
    assert "Exact receipt and captured source record" in rendered
    assert "record_key" in rendered and "Unit holds" in rendered
    assert 'class="decision"' in rendered
    assert card["card_id"] not in {row["card_id"] for row in packet.authority.ledger["approved_reviews"]}
    assert cert.load_certified_card_for_export(card) == card
    release = dataset_projection.create_release([card], release_version="v0.1.0-fixture")
    row = json.loads(release.dataset)
    assert row["status"] == "CERTIFIED" and row["card_id"] == card["card_id"]
    assert [field["citation"]["source_id"] for field in row["fields"]] == ["sum20"]
    with pytest.raises(cert.UncertifiedCardRefusal, match="inapplicable range approval"):
        cert.load_certified_card_for_export(card, required_approval="site")
    other = {**card, "card_id": "wc_abcdefg01234"}
    with pytest.raises(cert.UncertifiedCardRefusal, match="outside exact range"):
        cert.load_certified_card_for_export(other)
    changed = {**card, "build": {**card["build"], "card_version": "cv_" + "0" * 24}}
    with pytest.raises(cert.UncertifiedCardRefusal, match="outside exact range"):
        cert.load_certified_card_for_export(changed)
    approval["status"] = "withdrawn"
    write(packet.authority.ledger_path, packet.authority.ledger)
    with pytest.raises(cert.UncertifiedCardRefusal, match="withdrawn"):
        cert.load_certified_card_for_export(card)


@pytest.mark.parametrize("fault", ["duplicate-item", "duplicate-facet", "duplicate-case", "missing-gold-field",
                                 "shared-projection", "shared-gold-field", "unscored-gold-field"])
def test_no_reduced_or_duplicated_denominators(packet, fault):
    if fault == "duplicate-item":
        row = copy.deepcopy(packet.evaluation["reports"][0]["items"][0])
        row["card_sha256"] = "b" * 64
        packet.evaluation["reports"][0]["items"].append(row)
    elif fault == "duplicate-facet":
        row = copy.deepcopy(packet.evaluation["reports"][0]["items"][0]["scores"][0])
        row["reason"] = "duplicate score"
        packet.evaluation["reports"][0]["items"][0]["scores"].append(row)
    elif fault == "duplicate-case":
        packet.spec["cases"].append(copy.deepcopy(packet.spec["cases"][0]))
    elif fault == "missing-gold-field":
        packet.spec["projections"]["stress"]["gold_field"] = "absent"
    elif fault == "shared-projection":
        packet.spec["projections"]["stress"]["card_pointer"] = packet.spec["projections"]["identity"]["card_pointer"]
    elif fault == "shared-gold-field":
        packet.spec["projections"]["stress"]["gold_field"] = "identity"
    else:
        packet.spec["projections"]["abstention"]["gold_field"] = "unscored"
    packet.save_spec()
    packet.evaluation["spec_sha256"] = packet.spec_sha
    packet.save_evaluation()
    with pytest.raises(ValueError):
        packet.evaluate()


def test_source_projection_mismatch_is_zero_tolerance_even_when_judges_pass(packet):
    packet.card["assertions"][1]["value"] = "invented fixture claim"
    packet.authority.approve(packet.card)
    packet.spec["cases"][0]["card"] = write(packet.card_path, packet.card)
    packet.mechanics["cards_sha256"] = cert.digest([packet.card])
    packet.spec["mechanics_receipt"] = write(packet.mechanics_path, packet.mechanics)
    # Keep controls derived from the same baseline, so this isolates an ordinary-case failure.
    for row in packet.spec["controls"]:
        card = copy.deepcopy(packet.card)
        index = cert.FACETS.index(cert.CONTROL_FACETS[row["class"]])
        card["assertions"][index]["value"] = "planted source-free wrong value"
        row["card"] = write(Path(row["card"]["path"]), card)
    packet.save_spec()
    packet.make_evaluation()
    result = packet.evaluate()
    assert result["status"] == "FAILED"
    assert result["scores"]["sense_binding"] == {"passed": 0, "denominator": 2}
    assert all(row["findings"][0]["owner"] == "open-model-data" for row in result["findings"])


def test_appropriate_abstention_preserves_missing_value(tmp_path, certification):
    root = tmp_path / "abstention"
    root.mkdir()
    packet = CertificationFixture(root, certification, abstention=True)
    assert packet.card["assertions"][-1]["value"] is None
    assert packet.evaluate()["scores"]["abstention"] == {"passed": 2, "denominator": 2}
    assert packet.evaluate()["status"] == "CERTIFIED"


@pytest.mark.parametrize("fault", ["version", "schema", "empty-sources", "missing-vesum", "missing-overlay",
                                 "stale-normaliser", "stale-rules", "stale-register"])
def test_frozen_inputs_fail_closed(packet, fault):
    card = copy.deepcopy(packet.card)
    inputs = card["build"]["inputs"]
    if fault == "version":
        card["build"]["card_version"] = "cv_" + "a" * 24
    elif fault == "schema":
        card["schema_version"] = "unknown"
    elif fault == "empty-sources":
        inputs["S"] = {}
    elif fault == "missing-vesum":
        inputs["V"]["other"] = inputs["V"].pop("vesum")
        packet.authority.ledger["snapshot_bindings"]["V"]["other"] = packet.authority.ledger["snapshot_bindings"]["V"]["vesum"]
        write(packet.authority.ledger_path, packet.authority.ledger)
    elif fault == "missing-overlay":
        inputs["O"].pop("overlay")
    elif fault == "stale-normaliser":
        inputs["R"]["normaliser"]["version"] = "changed"
    elif fault == "stale-rules":
        inputs["R"]["rules"]["version"] = "changed"
    else:
        inputs["R"]["register"]["content_sha256"] = "b" * 64
    with pytest.raises(ValueError):
        cert.frozen_artifact(cert.CertificationAuthority(), [card])


@pytest.mark.parametrize("raw", [b'{"status":1,"status":2}', b'{"unused":NaN}', b'{"unused":"\\ud800"}'])
def test_certification_uses_strict_json_reader(packet, raw):
    packet.spec_path.write_bytes(raw)
    packet.spec_sha = gold.sha(raw)
    with pytest.raises(ValueError):
        packet.evaluate()


@pytest.mark.parametrize("replacement", [True, 1.0])
def test_receipt_replay_is_type_exact(packet, replacement):
    receipt = packet.evaluate()
    receipt["case_count"] = replacement
    ref = write(packet.root / "type-forged-receipt.json", receipt)
    with pytest.raises(ValueError, match="Failed or stale"):
        cert.verify_certification_receipt(ref, packet.root)
    with pytest.raises(ValueError, match="Stale evaluation summary"):
        cert.certification_summary(ref, packet.root)


def _cli_spec(frozen):
    """A schema-valid A1 selection (v4) spec whose non-nullable inputs are all absent."""
    absent = {"path": "absent.json", "sha256": "a" * 64}
    return {"schema_version": cert.SELECTION_SPEC_VERSION, "batch": "fixture", "frozen": frozen,
            "author": {"id": "author", "family": "family-a"},
            "selection": {name: {**absent, "path": name + ".json"}
                          for name in ("selection", "registry", "judgments", "suppressions")},
            "stores": {name: name + ".db" for name in ("sources", "vesum", "grac")},
            "build_id": cert.SELECTION_BUILD_VERSION + "@sha256:" + "b" * 64, "assembly_sha256": "b" * 64,
            "heldout_selection": {**absent, "path": "heldout-selection.json"},
            "heldout_input": {**absent, "path": "heldout-input.json"},
            "removal_snapshots": None, "audit_selection": None, **dict.fromkeys(cert.SELECTION_PREREQUISITES)}


def test_certification_cli_refuses_repository_output_and_stale_or_missing_inputs_without_writing(
        certification, tmp_path, capsys):
    """Defect class: the CLI writes a private receipt into a repository checkout, or writes one (or exits 0)
    when the frozen fingerprint is stale or a non-nullable input is absent."""
    authority = cert.CertificationAuthority()
    steward = tmp_path / "steward"
    current = {"implementation_sha256": authority.replay_implementation, "rules_sha256": authority.rules,
               "inputs_sha256": "c" * 64}
    spec = _cli_spec(current)
    missing = ["missing non-nullable input " + name for name in (
        "selection.selection", "selection.registry", "selection.judgments", "selection.suppressions",
        "heldout_selection", "heldout_input")]

    def run(value, output):
        pin = write(steward / "spec.json", value)["sha256"]
        code = cert.main(["--spec", str(steward / "spec.json"), "--spec-sha256", pin, "--output", str(output)])
        result = capsys.readouterr()
        assert (code, result.out) == (2, "")
        assert not output.exists() and not list(output.parent.glob(".*.pending"))
        return result.err

    assert "Receipt output must be outside the repository" in run(spec, cert.PROJECT_ROOT / "receipt.json")
    err = run(spec, steward / "receipt.json")
    assert all(line in err for line in missing) and "frozen." not in err
    stale = {**spec, "frozen": {**current, "implementation_sha256": "0" * 64, "rules_sha256": "0" * 64}}
    err = run(stale, steward / "receipt.json")
    assert "frozen.implementation_sha256 does not match" in err and "frozen.rules_sha256 does not match" in err
    assert all(line in err for line in missing)


def test_receipt_collision_never_overwrites_or_unlinks_another_runs_staging_file(tmp_path, monkeypatch):
    spec = _cli_spec({key: "a" * 64 for key in ("implementation_sha256", "rules_sha256", "inputs_sha256")})
    pin = write(tmp_path / "spec.json", spec)["sha256"]
    output = tmp_path / "receipt.json"
    occupied = tmp_path / ".receipt.json.collision.pending"
    occupied.write_bytes(b"other run")
    monkeypatch.setattr(secrets, "token_hex", lambda size: "collision")
    monkeypatch.setattr(cert, "_code_first_preflight", lambda spec, base: [])
    monkeypatch.setattr(cert, "evaluate_certification", lambda *args: {"status": "HELD"})
    monkeypatch.setattr(cert, "certification_summary", lambda ref, base: {"status": "HELD"})
    code = cert.main(["--spec", str(tmp_path / "spec.json"), "--spec-sha256", pin, "--output", str(output)])
    assert occupied.read_bytes() == b"other run"
    assert code == 2 and not output.exists()


# Runs the real command in its own process, so Python's exit-time flush of a failed stdout counts. Only the
# evaluation is replaced, by a stub that returns the requested status.
_PRINT_FAILURE_CHILD = """
import sys
from scripts.atlas import word_card_certification as cert
status, failure, *argv = sys.argv[1:]
cert._code_first_preflight = lambda spec, base: []
cert.evaluate_certification = lambda *args: {"status": status}


def summary(ref, base):
    if failure == "write_error":
        sys.stdout.close()  # Closed just before the rename, so the summary print raises ValueError.
    return {"status": status}


cert.certification_summary = summary
raise SystemExit(cert.main(argv))
"""


@pytest.mark.parametrize("status, code", [("CERTIFIED", 0), ("HELD", 3)])
@pytest.mark.parametrize("failure", ["broken_pipe", "write_error"])
def test_certification_cli_keeps_receipt_exit_code_when_summary_print_fails(tmp_path, failure, status, code):
    """Defect class: post-rename print failure misreports the receipt (exit 120 or 1 while a receipt exists)."""
    spec = _cli_spec({key: "a" * 64 for key in ("implementation_sha256", "rules_sha256", "inputs_sha256")})
    pin = write(tmp_path / "steward" / "spec.json", spec)["sha256"]
    output = tmp_path / "steward" / "receipt.json"
    argv = [sys.executable, "-c", _PRINT_FAILURE_CHILD, status, failure,
            "--spec", str(tmp_path / "steward" / "spec.json"), "--spec-sha256", pin, "--output", str(output)]
    read_end, write_end = os.pipe()
    if failure == "broken_pipe":
        os.close(read_end)  # Nothing will read, so the summary write fails with EPIPE.
    try:
        result = subprocess.run(argv, cwd=cert.PROJECT_ROOT, stdout=write_end, stderr=subprocess.PIPE, text=True,
                                timeout=120, check=False)
    finally:
        os.close(write_end)
        if failure != "broken_pipe":
            os.close(read_end)
    assert result.returncode == code, result.stderr
    assert f"CERTIFICATION_SUMMARY_NOT_PRINTED: the {status} receipt was written" in result.stderr
    assert json.loads(output.read_text()) == {"status": status}
    assert not list(output.parent.glob(".*.pending"))


# Version 4: the A1 selection build, replayed through fake load_inputs/build/verify_a1 seams.


@pytest.fixture
def selection(packet, monkeypatch):
    return SelectionFixture(packet, monkeypatch)


OTHER_FREEZE = {"implementation_sha256": "0" * 64, "rules_sha256": "0" * 64, "inputs_sha256": "0" * 64}


def _selection_card(selection, index=0):
    cards = selection.replay()["cards"]
    return cards[sorted(cards)[index]]


def _codex_reviewer() -> str:
    """The installed release's formal Codex reviewer (0.1.197: Sol; machinery #4349: Astra)."""
    from lu_machinery.review.reviewer_resolver import REVIEW_CANDIDATES

    return next(
        candidate.concrete_model
        for candidate in REVIEW_CANDIDATES.values()
        if candidate.route == "codex" and candidate.family == "openai" and candidate.formal_review_eligible
    )


def test_selection_build_certifies_end_to_end_and_exports(selection, tmp_path, capsys):
    """Defect class: a fully evidenced selection build cannot reach CERTIFIED or export (positive control for
    every falsifier below), or its packet quotes something other than the store text each reader compares."""
    held = selection.evaluate()
    assert (held["status"], held["case_count"], held["selection_count"], held["held_count"]) == ("HELD", 50, 51, 1)
    assert held["holds"] == ["selection_prerequisites_not_steward_admitted", "missing_heldout_receipt",
                             "missing_complete_data_receipt", "missing_mechanics_receipt",
                             "missing_full_review_receipt", "missing_human_audit"]
    rows = held["human_packet"]["judgment_cards"][0]["assertions"]
    assert [row["source"] for row in rows] == [
        {"reader": "puls_cefr.level", "text": "A1", "span": [0, 2]},
        {"reader": "example_span", "text": selection.example, "span": [0, len(selection.example)]}]
    assert all(row["missing"] == [] and row["decision"] == {"extraction": "exact"} for row in rows)
    assert len(held["human_packet"]["heldout"]) == 50
    # No owner spot check exists before the seed and both verified reviews.
    assert held["human_packet"]["owner_sample"] is None
    with pytest.raises(gold.Refusal, match="Owner sample has not been drawn"):
        human.render_packet(held["human_packet"])
    unknown = {**held["human_packet"], "schema_version": "unknown"}
    with pytest.raises(gold.Refusal, match="unsupported_human_packet_version"):
        human.render_packet(unknown)
    audit_input = tmp_path / "unknown-human-packet.json"
    audit_output = tmp_path / "unknown-human-packet.html"
    pin = write(audit_input, unknown)["sha256"]
    assert human.main(["--packet", str(audit_input), "--sha256", pin, "--output", str(audit_output)]) == 1
    assert "Human audit refused: unsupported_human_packet_version" in capsys.readouterr().out
    assert not audit_output.exists()
    result = selection.certify()
    assert result["holds"] == [] and len(result["cards"]) == 50
    sample = result["human_packet"]["owner_sample"]
    assert (sample["population"], sample["random_count"], len(sample["card_ids"])) == (50, 30, 30)
    assert all(len(sample["reviews"][card_id]) == 2 for card_id in sample["card_ids"])
    rendered = human.render_packet(result["human_packet"])
    assert "<h2>Owner spot check</h2>" in rendered and "<h2>Held-out inspection</h2>" in rendered
    assert "<mark>A1</mark>" in rendered and "anthropic: accept" in rendered
    assert rendered.count('class="decision"') == 30
    card = _selection_card(selection)
    assert cert.load_certified_card_for_export(card) == card
    ref = selection.authority.ledger["approved_batches"][selection.spec["build_id"]]["certification_receipt"]
    summary = cert.certification_summary(ref, selection.base)
    assert summary == {"schema_version": "word-card-certification-summary.v4", "status": "CERTIFIED",
                       "receipt_sha256": ref["sha256"], "case_count": 50,
                       "selection_count": 51, "held_count": 1, "holds": []}


def test_selection_refuses_a_delivered_assembly_whose_digest_differs_from_the_replay(selection):
    """Defect class: delivered-artifact drift (the frozen assembly digest is not what the replay delivers)."""
    selection.spec["assembly_sha256"] = "0" * 64
    selection.save()
    with pytest.raises(ValueError, match="Delivered selection assembly changed"):
        selection.evaluate()


def test_selection_refuses_a_spec_whose_build_id_differs_from_the_replayed_build(selection):
    """Defect class: input substitution (the replay consumed other reads, judgments or selection)."""
    selection.consumed = {"reads": "a republished store answers differently"}
    with pytest.raises(ValueError, match="Selection build inputs changed"):
        selection.evaluate()


@pytest.mark.parametrize("fault", ["selected-record-without-card", "card-without-selected-record"])
def test_selection_refuses_a_broken_denominator(selection, fault):
    """Defect class: denominator loss (a selected record without exactly one card, or a card without a record),
    even when the author froze that build consistently."""
    if fault == "selected-record-without-card":
        selection.dropped.add(_selection_card(selection, 7)["card_id"])
    else:
        selection.extra.append("wc_0000000extra")
    selection.freeze()
    with pytest.raises(ValueError, match="Selection replay denominator changed"):
        selection.evaluate()


def test_selection_holds_without_a_heldout_receipt(selection):
    """Defect class: self-review or unqualified Ukrainian review (certifying with no held-out inspection), and
    self-accepted mechanics left unbound when no inspection author is authenticated."""
    assert selection.prerequisites(inspection=False) is None
    result = selection.evaluate()
    assert result["status"] == "HELD"
    # With no authenticated author, neither the full review nor the mechanics acceptance is independent.
    assert result["holds"] == ["missing_heldout_receipt", "full_review_refused:Refusal",
                               "mechanics_independent_acceptance_unbound", "owner_sample_not_drawn"]
    assert result["full_review_refusal"] == {"type": "Refusal", "detail": "full_review_authors_unbound"}


@pytest.mark.parametrize("fault, options, detail", [
    ("author-family", {"author_model": "gemini-4-neon-high"}, "original50_untrusted_producer"),
    # A formal Codex reviewer stays refused until a real retained Codex review log proves parity (#13652).
    ("outside-agy", {"producer_agent": "codex", "author_model": "claude-opus-5-5"},
     "original50_producer_route_unproven"),
    # The freezer is a separate dispatched task whose custody binds its run nonce (R4).
    ("freezer-not-a-task", {"freezer_is_task": False}, "original50_freezer_not_a_dispatched_task"),
    # The freezer's retained result is its draw for this freeze, made before the inspection (round-1 F3).
    ("freezer-draw-for-another-freeze", {"freezer_frozen": OTHER_FREEZE}, "original50_freezer_draw_unbound"),
    ("freezer-after-inspection", {"freezer_finished_at": "2026-12-03T03:00:00Z"}, "original50_freezer_after_inspection"),
    # A held-out card with the rebuilt card's ID and version label but another body (round-2 F8).
    ("stale-heldout-body", {}, "original50_membership_version_or_source_changed"),
])
def test_selection_holds_when_the_heldout_producer_is_an_author_family_or_outside_agy(selection, fault, options,
                                                                                    detail):
    """Defect class: self-review or unqualified Ukrainian review (a held-out producer from an author family, or
    not a native AGY task); a freezer that is not the dispatched task behind the draw; and held-out evidence
    credited to a card body the build did not produce. The refused inspection authenticates no author, so the full
    review and mechanics are unbound too."""
    if fault == "outside-agy":
        options = {**options, "producer_model": _codex_reviewer()}
    if fault == "stale-heldout-body":
        selection.stale_heldout()
    selection.prerequisites(**options)
    result = selection.evaluate()
    assert result["status"] == "HELD"
    assert result["holds"] == ["heldout_refused:Refusal", "full_review_refused:Refusal",
                               "mechanics_independent_acceptance_unbound", "owner_sample_not_drawn"]
    assert result["heldout_refusal"] == {"type": "Refusal", "detail": detail}


@pytest.mark.parametrize("fault", ["id", "family", "builder-family", "assembler-family", "builder-authors-unbound"])
def test_selection_refuses_mechanics_accepted_by_a_heldout_inspection_author(selection, fault):
    """Defect class: self-accepted mechanics (the accepting actor is an authenticated held-out inspection author,
    by ID or by family; from a builder author family other than the spec author; or from the A1 complete-data
    assembler's family), and acceptance left unbound when no builder author family is admitted (R3)."""
    family = {"family": "openai", "builder-family": "builder-family",
              "assembler-family": "assembler-family"}.get(fault, "independent-family")
    accepted_by = {"id": "engine-author" if fault == "id" else "mechanics-reviewer", "family": family}
    if fault == "builder-authors-unbound":
        selection.builder_authors = None
    selection.prerequisites(mechanics_by=accepted_by)
    if fault == "builder-authors-unbound":
        assert selection.evaluate()["holds"] == ["mechanics_independent_acceptance_unbound"]
        return
    with pytest.raises(ValueError, match="Self-accepted selection mechanics"):
        selection.evaluate()


@pytest.mark.parametrize("fault", ["missing", "changed"])
@pytest.mark.parametrize("binding", cert.SELECTION_BINDINGS)
def test_selection_holds_on_a_missing_or_changed_snapshot_binding(selection, binding, fault):
    """Defect class: stale source authority (a selection input no longer matches current steward bindings)."""
    selection.prerequisites()
    category, name = binding
    if fault == "missing":
        del selection.authority.ledger["snapshot_bindings"][category]["selection:fixture:" + name]
        write(selection.authority.ledger_path, selection.authority.ledger)
    else:
        write(selection.base / "lock.json", {**selection.lock, name: "0" * 64})
    hold = "current_selection_snapshot_" + ("authority_missing" if fault == "missing" else "changed")
    assert selection.evaluate()["holds"] == [hold]


def test_selection_export_refuses_without_an_active_batch_entry_or_outside_the_receipt(selection):
    """Defect class: borrowed or unapproved certification (no active batch entry for the build, or a card whose
    exact digest is not in the replayed v4 receipt)."""
    selection.certify()
    card = _selection_card(selection)
    changed = copy.deepcopy(card)
    changed["assertions"][0]["value"] = "A2"
    with pytest.raises(cert.UncertifiedCardRefusal, match="outside exact selection certification"):
        cert.load_certified_card_for_export(changed)
    with pytest.raises(cert.UncertifiedCardRefusal, match="outside exact selection certification"):
        cert.load_certified_card_for_export({**card, "card_id": "wc_0000000extra"})
    with pytest.raises(cert.UncertifiedCardRefusal, match="inapplicable selection approval"):
        cert.load_certified_card_for_export(card, required_approval="site")
    entry = selection.authority.ledger["approved_batches"][selection.spec["build_id"]]
    entry["status"] = "withdrawn"
    write(selection.authority.ledger_path, selection.authority.ledger)
    with pytest.raises(cert.UncertifiedCardRefusal, match="withdrawn"):
        cert.load_certified_card_for_export(card)
    selection.authority.ledger["approved_batches"] = {}
    write(selection.authority.ledger_path, selection.authority.ledger)
    with pytest.raises(cert.UncertifiedCardRefusal, match="inapplicable selection approval"):
        cert.load_certified_card_for_export(card)


@pytest.mark.parametrize("batch", [f"a1-slice{index}-v1" for index in range(2, 7)])
def test_slice_cohort_card_is_refused_after_v2_deletion(certification, batch):
    """Defect class: a retired route still admitting (an a1-slice*-v1 card with a per-card approval row)."""
    card = copy.deepcopy(certification.card)
    card["build"]["rules_version"] = batch
    certification.approve_review(card)
    with pytest.raises(cert.UncertifiedCardRefusal, match="does not match artifact, implementation or rules"):
        cert.load_certified_card_for_export(card)


def test_range_refuses_a_v2_receipt_as_its_a1_anchor(packet, monkeypatch):
    """Defect class: stale anchor version (a v3 range anchored on a retired v2 A1 receipt)."""
    approve_synthetic_range(packet, monkeypatch)
    spec_path = packet.authority.ledger_path.parent / "range-spec.json"
    spec = json.loads(spec_path.read_bytes())
    anchor = json.loads(Path(spec["original50_receipt"]["path"]).read_bytes())
    retired = {"schema_version": "word-card-certification-receipt.v2", "spec": anchor["spec"], "status": "CERTIFIED",
               **dict.fromkeys(("frozen", "case_count", "assertion_counts", "assertion_decisions", "human_packet",
                                "human_audit_status", "holds", "cards", "original50_refusal"))}
    spec["original50_receipt"] = write(spec_path.parent / "retired-a1-receipt.json", retired)
    with pytest.raises(cert.UncertifiedCardRefusal, match="Invalid exact-artifact receipt"):
        cert.evaluate_certification(spec_path, write(spec_path, spec)["sha256"], None, None)


def test_ledger_accepts_a_selection_batch_entry_only_with_v4_prerequisites(selection):
    """Defect class: prerequisite schema mismatch (a selection batch entry under v3 names, or under a range ID)."""
    selection.prerequisites()
    cert.CertificationAuthority()
    batches = selection.authority.ledger["approved_batches"]
    entry = batches[selection.spec["build_id"]]
    v3_names = {**entry, "prerequisites": {"frozen": entry["prerequisites"]["frozen"],
                                           **dict.fromkeys(cert.RANGE_PREREQUISITES)}}
    for invalid in ({selection.spec["build_id"]: v3_names}, {"word-card-range.v1@sha256:" + "a" * 64: entry}):
        selection.authority.ledger["approved_batches"] = invalid
        write(selection.authority.ledger_path, selection.authority.ledger)
        with pytest.raises(ValueError, match="Invalid batch review evidence"):
            cert.CertificationAuthority()


@pytest.mark.parametrize("fault, options, detail", [
    ("missing", {"review": False}, None),
    ("seat-in-an-author-family", {"review": {"seats": (SEATS[0], ("engine-seat-openai", "gpt-6.2-sol"))}},
     "full_review_seats_not_independent"),
    ("both-seats-one-family", {"review": {"seats": (SEATS[0], ("engine-seat-google-2", "gemini-4-neon-high"))}},
     "full_review_seats_not_independent"),
    ("card-missing-from-a-seat", {"review": {"skip": (1, "wc_000000000007")}}, "full_review_denominator"),
    ("forged-quote", {"review": {"forged": (0, "wc_000000000003")}}, "full_review_source_quote_unsupported"),
    ("codex-chunk", {"author_model": "claude-opus-5-5"},
     "full_review_producer_route_unproven"),
    ("seat-reject", {"review": {"verdicts": {(1, "wc_000000000011"): "examples"}}}, None),
    # A chunk the runner sealed for an earlier freeze, repackaged under this one (round-1 F4).
    ("chunk-from-another-freeze", {"review": {"bind_frozen": OTHER_FREEZE}}, "full_review_population_changed"),
    # The stress check must cite verify_stress and a ULIF or СУМ-20 record (round-1 F7).
    ("stress-without-the-oracle", {"review": {"stress_tools": ("query_sum20",)}}, "full_review_stress_evidence_missing"),
    ("stress-reject", {"review": {"verdicts": {(0, "wc_000000000005"): "stress"}}}, None),
])
def test_selection_full_review_holds_or_refuses_incomplete_review(selection, fault, options, detail):
    """Defect class: an incomplete, forged or non-independent automated review admitted (#13639 R5). Two seats of
    two families, each outside every author family, must accept every population card with real Sources quotes;
    a missing receipt, a refused replay or any seat reject holds the batch."""
    if fault == "codex-chunk":
        options = {**options, "review": {"seats": (SEATS[0], ("engine-seat-codex", _codex_reviewer(), "codex"))}}
    selection.prerequisites(**options)
    result = selection.evaluate()
    assert result["status"] == "HELD"
    if fault == "missing":
        assert result["holds"] == ["missing_full_review_receipt", "owner_sample_not_drawn"]
    elif fault in {"seat-reject", "stress-reject"}:
        assert result["holds"] == ["MATERIAL_FINDING_HOLDS_BATCH"] and result["full_review_refusal"] is None
        reviews = result["human_packet"]["owner_sample"]["reviews"]
        assert all(len(rows) == 2 for rows in reviews.values())
    else:
        assert result["holds"] == ["full_review_refused:Refusal", "owner_sample_not_drawn"]
        assert result["full_review_refusal"] == {"type": "Refusal", "detail": detail}


@pytest.mark.parametrize("fault", ["seed-before-a-review-finished", "sample-below-30", "decision-outside-the-sample",
                                   "owner-reject", "seed-names-another-review"])
def test_selection_owner_sample_is_seeded_after_reviews(selection, fault):
    """Defect class: owner spot check drawn early, too small, or ignored (#13639 R5): the seed must follow the
    freeze and every review chunk, the sample has at least 30 cards, the owner decides exactly the sample, and an
    owner reject holds the batch."""
    if fault == "seed-before-a-review-finished":
        # The review chunks finished at 06:00; the seed follows the 00:00 freeze but not the reviews.
        with pytest.raises(ValueError, match="Steward seed must follow the freeze"):
            selection.prerequisites(owner={"seed_issued_at": "2026-12-03T05:00:00Z"})
        return
    if fault == "seed-names-another-review":
        # The seed record must commit to the pinned full-review receipt (round-1 F6).
        with pytest.raises(ValueError, match="Steward seed must commit to the pinned full review"):
            selection.prerequisites(owner={"full_review_sha256": "0" * 64})
        return
    if fault == "sample-below-30":
        with pytest.raises(ValueError, match="Invalid selection certification specification"):
            selection.prerequisites(owner={"sample_size": 29})
        return
    inspection = selection.prerequisites()
    packet = selection.evaluate()["human_packet"]
    sampled = packet["owner_sample"]["card_ids"]
    outside = next(row["card_id"] for row in packet["judgment_cards"] if row["card_id"] not in sampled)
    decisions = [{"card_id": card_id, "verdict": "accept", "field": None, "reason": "Synthetic owner check."}
                 for card_id in sampled]
    if fault == "decision-outside-the-sample":
        decisions[0]["card_id"] = outside
    else:
        decisions[0].update(verdict="reject", field="examples")
    selection.spec["human_audit"] = write(selection.base / "audit.json", {
        "packet_sha256": cert.digest(packet), "reviewer_record": "synthetic-only", "decisions": decisions})
    selection.save()
    selection.admit(inspection=inspection)
    if fault == "decision-outside-the-sample":
        with pytest.raises(ValueError, match="Incomplete or duplicate human decision coverage"):
            selection.evaluate()
    else:
        assert selection.evaluate()["holds"] == ["MATERIAL_FINDING_HOLDS_BATCH"]


def test_selection_population_includes_gloss_only_cards(selection):
    """Defect class: gloss-only cards (the 79-card A1 class) and their english_gloss evidence missing from the
    review population. A card whose only judgment is an English gloss joins the population, its packet row quotes
    the judged candidate text, both seats check the gloss, and the owner sample holds it at least twice."""
    gloss_only = sorted(selection.replay()["cards"])[:3]
    selection.gloss_only.update(gloss_only)
    selection.freeze()
    replayed = selection.replay()["cards"]
    selection.spec.update(selection.heldout([replayed[card_id] for card_id in sorted(replayed)]))
    selection.save()
    selection.certify()
    packet = selection.evaluate()["human_packet"]
    rows = {row["card_id"]: row for row in packet["judgment_cards"]}
    assert len(rows) == 50
    for card_id in gloss_only:
        assert rows[card_id]["fields"] == ["english_gloss"]
        gloss, = (row for row in rows[card_id]["assertions"] if row["assertion"]["field"] == "english_gloss")
        assert gloss["source"] == {"reader": "judgment_candidate.text", "text": "engine", "span": [0, 6]}
        assert gloss["decision"] == {"extraction": "exact"} and gloss["missing"] == []
    sampled = packet["owner_sample"]["card_ids"]
    assert sum(card_id in sampled for card_id in gloss_only) >= 2
    review = json.loads(Path(selection.spec["full_review_receipt"]["path"]).read_bytes())
    for seat in review["seats"]:
        items = json.loads(Path(seat["chunks"][0]["result"]["path"]).read_bytes())["items"]
        assert all({check["field"] for check in item["checks"]} == {"english_gloss", "stress"}
                   for item in items if item["card_id"] in gloss_only)


@pytest.mark.parametrize("role", ["engine-seat-google", "engine-producer", "mechanics-reviewer", "builder-author"])
def test_selection_steward_must_hold_no_other_role(selection, role):
    """Defect class: steward doubling as review seat, held-out producer, mechanics acceptor or builder author
    (#13639 R4)."""
    selection.steward = {"id": role, "family": "anthropic"}
    selection.prerequisites()
    assert selection.evaluate()["holds"] == ["steward_not_independent"]
