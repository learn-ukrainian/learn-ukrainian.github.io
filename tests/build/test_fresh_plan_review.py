"""The plan-review manifest, plan-promote and plan-review-status through the live fresh CLI (#8397 E3c-2).

Every case drives ``scripts.build.fresh.cli.main`` against the tmp curriculum
tree of tests/helpers/plan_review_world.py. ``pack-verify --strict`` is replaced
by a fake at the one seam the manifest step calls it through
(``plan_manifest.verify_pack_strict``); the real function is exercised, with a
fake Sources, in ``test_real_pack_verify_function_is_called_strictly``.
"""

from __future__ import annotations

import json
import re
import stat
import subprocess
from pathlib import Path

import pytest
import yaml
from jsonschema import Draft202012Validator

from scripts.build.fresh import plan_manifest
from scripts.build.fresh.cli import main as cli_main
from scripts.curriculum.evidence import codes, lock, sources
from scripts.curriculum.validate.validate import main as validate_main
from tests.build.plan_review_records import record_plan_review
from tests.curriculum import test_plan_validate as plan_fixtures
from tests.curriculum.test_plan_validate import LEVEL, SLUG
from tests.helpers import plan_review_world
from tests.helpers.plan_review_world import STALE_SHA, Env, build_env, git, sha, validate_provisional

pytestmark = pytest.mark.reads_content

MANIFEST_SCHEMA = Path(__file__).resolve().parents[2] / "schemas" / "plan-review-manifest-v2.schema.json"
PLANS = f"curriculum/l2-uk-en/lesson-plans/{LEVEL}"
EVIDENCE = f"curriculum/l2-uk-en/evidence/{LEVEL}"
STATE = f"{EVIDENCE}/_state/{SLUG}"
REQUIREMENTS = "docs/epics/fresh-build-requirements.md"
V1_LEVEL = "a2"
V1_FIXTURE = {
    "inline": [{"id": "i-1", "type": "quiz", "items": [{}, {}, {}]}],
    "workbook": [
        {"id": "w-1", "type": "match-up", "pairs": [{}, {}]},
        {"id": "w-2", "type": "quiz", "items": [{}, {}, {}, {}]},
    ],
}
ARC_SOURCE = "docs/epics/fresh-build-a1-arc.md"


def fake_verify(status: str = "ok", errors: tuple[str, ...] = (), calls: list | None = None):
    def verify(level: str, slug: str, **kwargs) -> dict:
        if calls is not None:
            calls.append({"level": level, "slug": slug, **kwargs})
        return {
            "status": status,
            "level": level,
            "slug": slug,
            "module": f"{level}/{slug}",
            "texts_count": 3,
            "errors_count": 1,
            "errors": list(errors),
            "warnings": [],
            "reports": [],
            "chunk_id_moved": [],
            "not_checked": [],
        }

    return verify


@pytest.fixture
def env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Env:
    monkeypatch.setattr(plan_manifest, "verify_pack_strict", fake_verify())
    return build_env(tmp_path)


def run(env: Env, capsys, *args: str) -> tuple[int, str, str]:
    capsys.readouterr()
    code = cli_main([*args, "--repo-root", str(env.root)])
    captured = capsys.readouterr()
    return code, captured.out, captured.err


def make_manifest(env: Env, capsys) -> str:
    """plan-validate --provisional-pack --write-report, then plan-manifest; returns the manifest sha256."""
    level = env.plans_dir.name
    assert validate_main([level, SLUG, "--plan", str(env.plan_path), "--provisional-pack", "--write-report"]) == 0
    code, out, err = run(env, capsys, "plan-manifest", level, SLUG)
    assert code == 0, err
    return json.loads(out)["manifest_sha256"]


def historical_manifest(env: Env, manifest: dict) -> tuple[dict, str]:
    """Encode the pre-schema-2 contract for regression tests of recorded attempts."""
    level = env.plans_dir.name
    paths = {
        "words": env.words_path,
        "words_lock": Path(f"{env.words_path}.lock"),
        "arc": env.plans_dir / "_arc.yaml",
        "arc_source": env.root / f"docs/epics/fresh-build-{level}-arc.md",
        "decisions": env.plans_dir / "_decisions.yaml",
        "grammar": env.plans_dir / "_grammar.yaml",
        "validate_report": env.state_dir / "plan-validate.report.json",
    }
    inputs = {key: pin for key, pin in manifest["inputs"].items() if key != "shared_context"}
    inputs.update({key: {"path": env.rel(path), "sha256": sha(path)} for key, path in paths.items()})
    document = {**manifest, "manifest_schema": 1, "inputs": inputs}
    data = lock.yaml_bytes(document)
    digest = plan_manifest.sha256_bytes(data)
    current, sidecar = plan_manifest.manifest_paths(env.root, level, SLUG)
    current.write_bytes(data)
    sidecar.write_text(f"{digest}\n", encoding="ascii")
    plan_manifest.history_path(env.root, level, SLUG, digest).write_bytes(data)
    return document, digest


def edit_decisions(env: Env) -> None:
    path = env.plans_dir / "_decisions.yaml"
    document = yaml.safe_load(path.read_bytes())
    source = document["sources"][0]
    source["text"] += "A changed decision.\n"
    source["section_sha256"] = plan_manifest.sha256_bytes(source["text"].encode())
    path.write_bytes(lock.yaml_bytes(document))


def approve(env: Env, digest: str, *, verdict: str = "APPROVE") -> None:
    """Record a bound full-access review of manifest ``digest`` through the recorder (#12114).

    An attempt id names its saved return, so an earlier REVISE takes its own id.
    """
    attempt_id = "attempt-1" if verdict == "APPROVE" else f"attempt-{verdict.lower()}"
    record_plan_review(env.root, env.plans_dir.name, SLUG, digest, verdict=verdict, attempt_id=attempt_id)


def forge_review(env: Env, digest: str) -> None:
    """A hand-written plan-review.yaml, as no recorder writes it: a review of a manifest that does not exist."""
    (env.state_dir / "plan-review.yaml").write_text(
        yaml.safe_dump({"verdict": "APPROVE", "manifest_sha256": digest, "attempt_id": "attempt-1"}), encoding="utf-8"
    )


@pytest.fixture
def approved(env: Env, capsys) -> tuple[Env, str]:
    digest = make_manifest(env, capsys)
    approve(env, digest)
    return env, digest


def error(err: str) -> dict:
    return json.loads(err.strip().splitlines()[-1])


def append_comment(path: Path) -> None:
    path.write_bytes(path.read_bytes() + b"# changed after the review\n")


def snapshot(env: Env) -> dict[str, bytes]:
    return {
        path.relative_to(env.root).as_posix(): path.read_bytes()
        for path in sorted(env.root.rglob("*"))
        if path.is_file() and ".git" not in path.parts
    }


# --- plan-manifest -------------------------------------------------------------------------


def test_manifest_is_schema_valid_and_rerun_is_byte_identical(env: Env, capsys) -> None:
    digest = make_manifest(env, capsys)
    current = env.state_dir / "plan-review.manifest.yaml"
    manifest = yaml.safe_load(current.read_bytes())
    Draft202012Validator(json.loads(MANIFEST_SCHEMA.read_text(encoding="utf-8"))).validate(manifest)
    assert (manifest["kind"], manifest["manifest_schema"]) == ("plan", 2)
    assert (manifest["level"], manifest["slug"], manifest["position"]) == (LEVEL, SLUG, 2)
    assert manifest["learner_state"]["source"] == "planned_state"
    assert len(manifest["learner_state"]["sha256"]) == 64
    assert {name: entry["path"] for name, entry in manifest["inputs"].items()} == {
        "plan": f"{PLANS}/{SLUG}.yaml",
        "pack": f"{EVIDENCE}/{SLUG}.yaml",
        "pack_lock": f"{EVIDENCE}/{SLUG}.yaml.lock",
        "learner_state": f"{STATE}/plan-review.learner-state.yaml",
        "requirements": REQUIREMENTS,
        "scope": f"{PLANS}/_scope/{SLUG}.yaml",
        "shared_context": f"{STATE}/plan-review.shared-context.{manifest['inputs']['shared_context']['sha256']}.yaml",
        "pack_verify_report": f"{STATE}/pack-verify.report.json",
    }
    for entry in manifest["inputs"].values():
        assert entry["sha256"] == sha(env.root / entry["path"])
    context = yaml.safe_load((env.root / manifest["inputs"]["shared_context"]["path"]).read_bytes())
    notes = json.loads(context["validate_outcome"])["notes"]
    assert any(
        note["code"] == "a1_choice_checked" and "teach-content/teach-options" in note["message"]
        for note in notes
    )
    assert lock.check(env.pack_path) and lock.check(env.words_path)
    assert (env.state_dir / "plan-review.manifest.sha256").read_text(encoding="ascii") == f"{digest}\n"
    assert lock.yaml_bytes(manifest) == current.read_bytes()
    assert (env.state_dir / "manifests" / "plan" / f"{digest}.yaml").read_bytes() == current.read_bytes()
    assert sha(current) == digest

    first = snapshot(env)
    code, out, _err = run(env, capsys, "plan-manifest", LEVEL, SLUG)
    assert code == 0 and json.loads(out)["manifest_sha256"] == digest
    assert snapshot(env) == first


def test_materialized_prior_state_is_the_state_the_identity_hashes(env: Env, capsys) -> None:
    from scripts.build.fresh.manifest import learner_state_sha256
    from scripts.curriculum.learner_state.planned import planned_state

    make_manifest(env, capsys)
    manifest = yaml.safe_load((env.state_dir / "plan-review.manifest.yaml").read_bytes())
    state_path = env.state_dir / "plan-review.learner-state.yaml"
    state = planned_state(LEVEL, 2, 1, plans_dir=env.plans_dir, evidence_dir=env.evidence_dir)
    document = yaml.safe_load(state_path.read_bytes())
    assert document == {"learner_state": state.to_dict()}
    assert state_path.read_bytes() == lock.yaml_bytes({"learner_state": state.to_dict()})
    assert lock.check(state_path)  # its lock sidecar
    assert manifest["learner_state"]["sha256"] == learner_state_sha256(state)
    assert manifest["inputs"]["learner_state"] == {
        "path": f"{STATE}/plan-review.learner-state.yaml",
        "sha256": sha(state_path),
    }


def test_a_words_file_that_disagrees_with_its_lock_is_refused_naming_it(env: Env, capsys, monkeypatch) -> None:
    make_manifest(env, capsys)
    append_comment(env.words_path)  # bytes no longer match the lock sidecar
    monkeypatch.setattr(plan_manifest, "validate_report_problems", lambda *a, **kw: {})
    code, _out, err = run(env, capsys, "plan-manifest", LEVEL, SLUG)
    assert code == 1
    refusal = error(err)
    assert refusal["code"] == plan_manifest.LOCK_MISMATCH and f"{EVIDENCE}/_words.yaml" in refusal["paths"]
    assert not (env.state_dir / "plan-review.manifest.yaml").exists()


def test_manifest_runs_pack_verify_strictly_on_the_exact_pack_and_stores_its_report(
    env: Env, capsys, monkeypatch
) -> None:
    calls: list = []
    monkeypatch.setattr(plan_manifest, "verify_pack_strict", fake_verify(calls=calls))
    make_manifest(env, capsys)
    assert [(call["level"], call["slug"]) for call in calls] == [(LEVEL, SLUG)]
    assert calls[0]["evidence_dir"] == env.evidence_dir.resolve() and calls[0]["plans_dir"] == env.plans_dir.resolve()
    path = env.state_dir / "pack-verify.report.json"
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    report = json.loads(path.read_bytes())
    assert report["strict"] is True and report["status"] == "ok" and report["errors"] == []
    assert report["pack"] == {"path": f"{EVIDENCE}/{SLUG}.yaml", "sha256": sha(env.pack_path)}
    assert report["pack_lock"] == {"path": f"{EVIDENCE}/{SLUG}.yaml.lock", "sha256": sha(Path(f"{env.pack_path}.lock"))}
    assert path.read_text(encoding="utf-8") == json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2) + "\n"


def test_a_changed_input_changes_the_manifest_sha(env: Env, capsys) -> None:
    first = make_manifest(env, capsys)
    edit_decisions(env)
    code, out, err = run(env, capsys, "plan-manifest", LEVEL, SLUG)
    assert code == 0, err
    second = json.loads(out)["manifest_sha256"]
    assert second != first
    history = env.state_dir / "manifests" / "plan"
    assert {path.name for path in history.iterdir()} == {f"{first}.yaml", f"{second}.yaml"}


@pytest.mark.parametrize(
    ("name", "relative"),
    [
        ("decisions", f"{PLANS}/_decisions.yaml"),
        ("grammar", f"{PLANS}/_grammar.yaml"),
        ("arc", f"{PLANS}/_arc.yaml"),
        ("requirements", REQUIREMENTS),
        ("arc_source", ARC_SOURCE),
        ("scope", f"{PLANS}/_scope/{SLUG}.yaml"),
        ("pack_lock", f"{EVIDENCE}/{SLUG}.yaml.lock"),
        ("words_lock", f"{EVIDENCE}/_words.yaml.lock"),
        ("validate_report", f"{STATE}/plan-validate.report.json"),
    ],
)
def test_a_missing_input_fails_naming_its_path(env: Env, capsys, name: str, relative: str) -> None:
    make_manifest(env, capsys)
    assert (env.state_dir / "plan-review.manifest.yaml").exists()
    (env.root / relative).unlink()
    code, _out, err = run(env, capsys, "plan-manifest", LEVEL, SLUG)
    assert code == 1
    refusal = error(err)
    assert refusal["code"] == plan_manifest.INPUT_MISSING
    assert relative in refusal["paths"] and relative in refusal["reason"]
    # the stale pointer is gone: nothing reads an old manifest as current
    assert not (env.state_dir / "plan-review.manifest.yaml").exists()
    assert not (env.state_dir / "plan-review.manifest.sha256").exists()


def test_a_final_mode_report_is_refused(env: Env, capsys) -> None:
    plan = yaml.safe_load(env.plan_path.read_bytes())
    plan["evidence_ref"]["sha256"] = sha(env.pack_path)
    env.plan_path.write_bytes(yaml.safe_dump(plan, allow_unicode=True, sort_keys=False).encode("utf-8"))
    from scripts.curriculum.validate.validate import main as validate_main

    assert validate_main([LEVEL, SLUG, "--plan", str(env.plan_path), "--write-report"]) == 0
    code, _out, err = run(env, capsys, "plan-manifest", LEVEL, SLUG)
    assert code == 1
    refusal = error(err)
    assert refusal["code"] == plan_manifest.VALIDATE_REPORT_REFUSED
    assert "provisional" in refusal["reason"]


def test_a_failing_report_is_refused(env: Env, capsys) -> None:
    plan = yaml.safe_load(env.plan_path.read_bytes())
    plan["lessons"][0]["steps"][0]["evidence"].append("T-404")
    env.plan_path.write_bytes(yaml.safe_dump(plan, sort_keys=False).encode("utf-8"))
    assert validate_provisional(env) == 1
    code, _out, err = run(env, capsys, "plan-manifest", LEVEL, SLUG)
    assert code == 1
    assert error(err)["code"] == plan_manifest.VALIDATE_REPORT_REFUSED
    assert "not a clean pass" in error(err)["reason"]


def test_a_stale_passing_report_is_refused_naming_the_changed_input(env: Env, capsys) -> None:
    assert validate_provisional(env) == 0
    append_comment(env.plans_dir / "_grammar.yaml")  # still parses, but is no longer the file the report read
    code, _out, err = run(env, capsys, "plan-manifest", LEVEL, SLUG)
    assert code == 1
    refusal = error(err)
    assert refusal["code"] == plan_manifest.VALIDATE_REPORT_REFUSED
    assert f"{PLANS}/_grammar.yaml" in refusal["paths"]


def test_a_failing_pack_verify_is_refused_and_its_report_is_kept(env: Env, capsys, monkeypatch) -> None:
    monkeypatch.setattr(plan_manifest, "verify_pack_strict", fake_verify("failed", ("quote_mismatch: T-001 changed",)))
    assert validate_provisional(env) == 0
    code, _out, err = run(env, capsys, "plan-manifest", LEVEL, SLUG)
    assert code == 1
    assert error(err)["code"] == plan_manifest.PACK_VERIFY_REFUSED
    report = json.loads((env.state_dir / "pack-verify.report.json").read_bytes())
    assert report["status"] == "failed" and report["errors"] == ["quote_mismatch: T-001 changed"]
    assert not (env.state_dir / "plan-review.manifest.yaml").exists()


def test_a_pack_changed_while_verifying_is_refused(env: Env, capsys, monkeypatch) -> None:
    def verify_and_edit(level, slug, **kwargs):
        env.pack_path.write_bytes(env.pack_path.read_bytes() + b"# edited mid-run\n")
        return fake_verify()(level, slug, **kwargs)

    monkeypatch.setattr(plan_manifest, "verify_pack_strict", verify_and_edit)
    assert validate_provisional(env) == 0
    code, _out, err = run(env, capsys, "plan-manifest", LEVEL, SLUG)
    assert code == 1 and error(err)["code"] == plan_manifest.PACK_CHANGED_DURING_VERIFY


def test_a_stale_pack_verify_report_is_refused(env: Env, capsys) -> None:
    make_manifest(env, capsys)
    report_path = env.state_dir / "pack-verify.report.json"
    assert plan_manifest.pack_verify_problems(env.root, LEVEL, SLUG, report_path) == {}
    env.pack_path.write_bytes(env.pack_path.read_bytes() + b"# edited\n")
    lock.write(env.pack_path)  # the lock is consistent again, but the report verified other bytes
    problems = plan_manifest.pack_verify_problems(env.root, LEVEL, SLUG, report_path)
    assert f"{EVIDENCE}/{SLUG}.yaml" in problems and f"{EVIDENCE}/{SLUG}.yaml.lock" in problems
    report = json.loads(report_path.read_bytes())
    report.update(status="failed", errors=["x"])
    report_path.write_bytes(plan_manifest.json_bytes(report))
    assert str(report_path.relative_to(env.root).as_posix()) in plan_manifest.pack_verify_problems(
        env.root, LEVEL, SLUG, report_path
    )


def test_a_pack_that_is_not_the_declared_one_is_refused(env: Env, capsys) -> None:
    plan = yaml.safe_load(env.plan_path.read_bytes())
    plan["evidence_ref"]["path"] = f"{EVIDENCE}/elsewhere.yaml"
    env.plan_path.write_bytes(yaml.safe_dump(plan, allow_unicode=True, sort_keys=False).encode("utf-8"))
    (env.evidence_dir / "elsewhere.yaml").write_bytes(env.pack_path.read_bytes())
    assert validate_provisional(env) == 1  # the declared pack has no lock
    code, _out, err = run(env, capsys, "plan-manifest", LEVEL, SLUG)
    assert code == 1 and error(err)["code"] == plan_manifest.PACK_PATH_MISMATCH


def test_missing_prior_plan_refuses_instead_of_waiving(env: Env, capsys) -> None:
    make_manifest(env, capsys)
    (env.plans_dir / "mod-zero.yaml").unlink()
    code, _out, err = run(env, capsys, "plan-manifest", LEVEL, SLUG)
    assert code == 1
    assert f"{PLANS}/mod-zero.yaml" in error(err)["paths"]


class _FakeSources:
    """The slice of ``Sources`` a pack citing no rows needs: snapshot observability and close."""

    sources_db = Path("sources.db")

    def snapshot_report(self) -> dict:
        return {"journal_mode": "wal", "wal_bytes": 0, "wal_bytes_start": 0, "snapshot_seconds": 0.0}

    def close(self) -> None:
        pass


def write_pack(tmp_path: Path, **built_with: str) -> None:
    """A locked, schema-valid pack citing no rows; ``built_with`` overrides the rows-v2 identity fields."""
    pack = {
        "evidence_schema": 1,
        "module": f"{LEVEL}/x",
        "built_with": {
            "mcp_commit": "0" * 40,
            # rows-v2: built_with.sources_db aggregates the cited rows' digests; none cited → sha256("[]")
            "sources_db_scheme": sources.SOURCES_DB_SCHEME,
            "sources_db": sources.aggregate_digest([]),
            "vesum": "0" * 64,
            "trie": "0" * 64,
            "ulif_forms": "0" * 64,
            "standard_sha256": "0" * 64,
            **built_with,
        },
        "texts": [],
        "exercises": [],
        "examples": [],
        "errors": [],
        "notes": [],
        "videos": [],
        "standard": [],
    }
    (tmp_path / "x.yaml").write_bytes(yaml.safe_dump(pack).encode("utf-8"))
    lock.write(tmp_path / "x.yaml")


def test_real_pack_verify_function_is_called_strictly(tmp_path: Path) -> None:
    write_pack(tmp_path)
    result = plan_manifest.verify_pack_strict(
        LEVEL, "x", evidence_dir=tmp_path, plans_dir=tmp_path, sources_instance=_FakeSources()
    )
    assert result["status"] == "ok" and result["errors"] == []
    assert result["sources_db_scheme"] == sources.SOURCES_DB_SCHEME
    # a pack still carrying the retired file digest (file-v1) is refused under --strict, never waived
    write_pack(tmp_path, sources_db_scheme=sources.LEGACY_SOURCES_DB_SCHEME, sources_db="0" * 64)
    legacy = plan_manifest.verify_pack_strict(
        LEVEL, "x", evidence_dir=tmp_path, plans_dir=tmp_path, sources_instance=_FakeSources()
    )
    assert legacy["status"] == "failed" and legacy["errors"][0].startswith(f"{codes.LEGACY_IDENTITY}:")
    # strict is not negotiable: the refusal --strict --offline gets from verify_pack proves the flag reached it
    refused = plan_manifest.verify_pack_strict(
        LEVEL, "x", evidence_dir=tmp_path, plans_dir=tmp_path, sources_instance=_FakeSources(), offline=True
    )
    assert refused["status"] == "failed" and "--strict and --offline" in refused["errors"][0]


# --- plan-promote --------------------------------------------------------------------------


def paths_of(err: str) -> list[str]:
    return error(err)["paths"]


def edit_pack(env: Env) -> None:
    append_comment(env.pack_path)
    lock.write(env.pack_path)


def edit_words(env: Env) -> None:
    append_comment(env.words_path)
    lock.write(env.words_path)


def v1_activities_path(level: str) -> str:
    return f"curriculum/l2-uk-en/{level}-v1/{SLUG}/activities.yaml"


def write_v1_module(env: Env, document: object = None) -> Path:
    path = env.root / v1_activities_path(env.plans_dir.name)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(V1_FIXTURE if document is None else document), encoding="utf-8")
    return path


def edit_learner_state(env: Env) -> None:
    prior = env.plans_dir / "mod-zero.yaml"
    plan = yaml.safe_load(prior.read_bytes())
    plan["lessons"][0]["inventory"]["vocabulary"]["core"] = [{"lemma": "lemma-nine", "evidence": "W-009"}]
    prior.write_bytes(yaml.safe_dump(plan, sort_keys=False).encode("utf-8"))


#: name -> (mutation, the path the refusal must name). One entry per manifest input kind,
#: the words lock and the arc included, plus the planned learner state.
INPUT_CHANGES = {
    "plan": (lambda env: append_comment(env.plan_path), f"{PLANS}/{SLUG}.yaml"),
    "pack": (edit_pack, f"{EVIDENCE}/{SLUG}.yaml"),
    "pack_lock": (edit_pack, f"{EVIDENCE}/{SLUG}.yaml.lock"),
    "words": (edit_words, f"{EVIDENCE}/_words.yaml"),
    "words_lock": (edit_words, f"{EVIDENCE}/_words.yaml.lock"),
    "arc": (lambda env: append_comment(env.plans_dir / "_arc.yaml"), f"{PLANS}/_arc.yaml"),
    "requirements": (lambda env: append_comment(env.root / REQUIREMENTS), REQUIREMENTS),
    "arc_source": (lambda env: append_comment(env.root / ARC_SOURCE), ARC_SOURCE),
    "decisions": (lambda env: append_comment(env.plans_dir / "_decisions.yaml"), f"{PLANS}/_decisions.yaml"),
    "scope": (lambda env: append_comment(env.plans_dir / "_scope" / f"{SLUG}.yaml"), f"{PLANS}/_scope/{SLUG}.yaml"),
    "grammar": (lambda env: append_comment(env.plans_dir / "_grammar.yaml"), f"{PLANS}/_grammar.yaml"),
    "validate_report": (
        lambda env: append_comment(env.state_dir / "plan-validate.report.json"),
        f"{STATE}/plan-validate.report.json",
    ),
    "pack_verify_report": (
        lambda env: append_comment(env.state_dir / "pack-verify.report.json"),
        f"{STATE}/pack-verify.report.json",
    ),
    "learner_state": (edit_learner_state, "learner_state"),
    "learner_state_file": (
        lambda env: append_comment(env.state_dir / "plan-review.learner-state.yaml"),
        f"{STATE}/plan-review.learner-state.yaml",
    ),
    "v1_totals_file": (
        lambda env: append_comment(env.state_dir / "plan-review.v1-totals.yaml"),
        f"curriculum/l2-uk-en/evidence/{V1_LEVEL}/_state/{SLUG}/plan-review.v1-totals.yaml",
    ),
    # The manifest recorded "no v1 module"; one appearing later is a change the review never saw.
    "v1_source": (write_v1_module, "v1_totals"),
}


def test_promote_changes_only_evidence_ref_and_writes_the_copy_and_receipt(approved, capsys) -> None:
    env, digest = approved
    before = env.plan_path.read_bytes()
    pack_sha = sha(env.pack_path)
    assert before.count(STALE_SHA.encode()) == 1
    code, out, err = run(env, capsys, "plan-promote", LEVEL, SLUG)
    assert code == 0, err
    after = env.plan_path.read_bytes()
    assert after == before.replace(STALE_SHA.encode(), pack_sha.encode())  # the byte diff is that one value
    receipt = json.loads(out)
    assert receipt["already_promoted"] is False
    stored = yaml.safe_load((env.state_dir / "plan-promotion.yaml").read_bytes())
    assert set(stored) == {
        "manifest_sha256",
        "reviewed_plan_sha256",
        "promoted_plan_sha256",
        "pack_sha256",
        "attempt_id",
        "promoted_at",
        # the review of record is a full-access attempt, whose reviewer identity the receipt carries
        "review_access",
        "reviewer_model",
        "reviewer_family",
        "harness",
    }
    assert stored["manifest_sha256"] == digest
    assert stored["reviewed_plan_sha256"] == plan_manifest.sha256_bytes(before)
    assert stored["promoted_plan_sha256"] == plan_manifest.sha256_bytes(after)
    assert (stored["pack_sha256"], stored["attempt_id"]) == (pack_sha, "attempt-1")
    assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\+00:00", stored["promoted_at"])
    reviewed = env.state_dir / f"plan-reviewed.{stored['reviewed_plan_sha256']}.yaml"
    assert reviewed.read_bytes() == before
    assert yaml.safe_load(after)["evidence_ref"]["sha256"] == pack_sha


def test_promote_twice_reports_already_promoted(approved, capsys) -> None:
    env, _digest = approved
    assert run(env, capsys, "plan-promote", LEVEL, SLUG)[0] == 0
    promoted = env.plan_path.read_bytes()
    code, out, _err = run(env, capsys, "plan-promote", LEVEL, SLUG)
    assert code == 0 and json.loads(out)["already_promoted"] is True
    assert env.plan_path.read_bytes() == promoted


def _nothing_published(env: Env, before: bytes) -> None:
    assert env.plan_path.read_bytes() == before
    assert not (env.state_dir / "plan-promotion.yaml").exists()
    assert not list(env.state_dir.glob("plan-reviewed.*"))


def test_promote_refuses_without_a_review_or_without_approve(env: Env, capsys) -> None:
    digest = make_manifest(env, capsys)
    before = env.plan_path.read_bytes()
    code, _out, err = run(env, capsys, "plan-promote", LEVEL, SLUG)
    assert code == 1 and error(err)["code"] == plan_manifest.REVIEW_MISSING
    approve(env, digest, verdict="REVISE")
    code, _out, err = run(env, capsys, "plan-promote", LEVEL, SLUG)
    assert code == 1 and error(err)["code"] == plan_manifest.REVIEW_NOT_APPROVED
    _nothing_published(env, before)


def test_promote_refuses_a_hand_written_review_without_a_dispatch_record(env: Env, capsys) -> None:
    """A plan-review.yaml no bound dispatch recorded is refused, naming what is missing (#12114)."""
    from lu_machinery.review import findings_db

    forge_review(env, make_manifest(env, capsys))
    findings_db.connect(findings_db.db_path(LEVEL, env.root)).close()  # this host's database, without the attempt
    before = env.plan_path.read_bytes()
    code, _out, err = run(env, capsys, "plan-promote", LEVEL, SLUG)
    refusal = error(err)
    assert code == 1 and refusal["code"] == "review_unbound"
    assert "plan-review.yaml exists but the database holds no accepted attempt" in refusal["reason"]
    _nothing_published(env, before)


def test_promote_refuses_a_review_of_another_manifest(env: Env, capsys) -> None:
    digest = make_manifest(env, capsys)
    approve(env, digest)
    before = env.plan_path.read_bytes()
    edit_decisions(env)
    assert run(env, capsys, "plan-manifest", LEVEL, SLUG)[0] == 0  # a new attempt: the approved manifest is not current
    code, _out, err = run(env, capsys, "plan-promote", LEVEL, SLUG)
    assert code == 1 and error(err)["code"] == plan_manifest.MANIFEST_HASH_MISMATCH
    _nothing_published(env, before)
    forge_review(env, "0" * 64)
    code, _out, err = run(env, capsys, "plan-promote", LEVEL, SLUG)
    assert code == 1 and error(err)["code"] == plan_manifest.MANIFEST_HASH_MISMATCH


def approve_historical(env: Env, capsys) -> tuple[Env, str]:
    make_manifest(env, capsys)
    manifest = yaml.safe_load((env.state_dir / "plan-review.manifest.yaml").read_bytes())
    _, digest = historical_manifest(env, manifest)
    approve(env, digest)
    return env, digest


@pytest.fixture
def approved_input_world(request, capsys, name):
    env = request.getfixturevalue("v1_env" if name.startswith("v1_") else "env")
    return approve_historical(env, capsys)


@pytest.mark.parametrize("name", list(INPUT_CHANGES))
def test_promote_refuses_when_any_manifest_input_changed(approved_input_world, capsys, name: str) -> None:
    env, _digest = approved_input_world
    mutate, expected = INPUT_CHANGES[name]
    mutate(env)
    before = env.plan_path.read_bytes()
    code, _out, err = run(env, capsys, "plan-promote", env.plans_dir.name, SLUG)
    assert code == 1
    refusal = error(err)
    assert refusal["code"] == plan_manifest.INPUTS_CHANGED_SINCE_REVIEW
    assert expected in refusal["paths"], refusal
    _nothing_published(env, before)


def test_promote_refuses_when_strict_validation_of_the_promoted_bytes_fails(approved, capsys) -> None:
    env, _digest = approved
    before = env.plan_path.read_bytes()
    git(env.root, "update-ref", "-d", "refs/remotes/origin/main")  # --strict needs the merge base
    code, _out, err = run(env, capsys, "plan-promote", LEVEL, SLUG)
    assert code == 1
    refusal = error(err)
    assert refusal["code"] == plan_manifest.PROMOTED_PLAN_INVALID and "merge_base_unavailable" in refusal["reason"]
    _nothing_published(env, before)


@pytest.mark.parametrize("failing", ["plan-reviewed", "plan-promotion", "mod-one.yaml"])
def test_an_injected_write_failure_leaves_no_partial_promotion(approved, capsys, monkeypatch, failing: str) -> None:
    env, _digest = approved
    before = env.plan_path.read_bytes()
    real = lock.atomic_write

    def flaky(path, content, **kwargs):
        if failing in Path(path).name:
            raise OSError("disk full")
        return real(path, content, **kwargs)

    monkeypatch.setattr(lock, "atomic_write", flaky)
    code, _out, err = run(env, capsys, "plan-promote", LEVEL, SLUG)
    assert code == 1
    assert error(err)["code"] == plan_manifest.PROMOTION_FAILED
    _nothing_published(env, before)
    monkeypatch.setattr(lock, "atomic_write", real)
    assert run(env, capsys, "plan-promote", LEVEL, SLUG)[0] == 0  # the same review still promotes


@pytest.mark.parametrize(
    "written",
    [
        b"evidence_ref:\n  path: p\n  sha256: %s\n",
        b"evidence_ref:\n  path: p\n  sha256: '%s'\n",
        b'evidence_ref:\n  path: p\n  sha256: "%s"\n',
        b"evidence_ref: {path: p, sha256: %s}\n",
        b"# comment\nevidence_ref:\n  sha256: %s  # trailing\n  path: p\nother: 1\n",
    ],
)
def test_promoted_plan_bytes_is_a_single_value_edit(written: bytes) -> None:
    new = "1234" * 16  # digits only: a plain scalar could read back as a number, which must never happen
    source = written % STALE_SHA.encode()
    edited = plan_manifest.promoted_plan_bytes(source, new)
    assert yaml.safe_load(edited)["evidence_ref"]["sha256"] == new
    assert isinstance(yaml.safe_load(edited)["evidence_ref"]["sha256"], str)
    prefix = source.index(STALE_SHA.encode())
    assert edited[:prefix] == source[:prefix]
    assert edited[prefix:].count(b"\n") == source[prefix:].count(b"\n")
    plain = plan_manifest.promoted_plan_bytes(source, "cd34" * 16)
    assert plain.replace(b"cd34" * 16, STALE_SHA.encode()) == source


# --- plan-review-status --------------------------------------------------------------------


def status(env: Env, capsys, *extra: str) -> tuple[int, dict]:
    code, out, _err = run(env, capsys, "plan-review-status", env.plans_dir.name, SLUG, *extra)
    return code, json.loads(out)


def test_status_walks_from_unreviewed_to_promoted(env: Env, capsys) -> None:
    code, document = status(env, capsys)
    assert code == 1 and document["state"] == "unreviewed"
    digest = make_manifest(env, capsys)
    approve(env, digest, verdict="REVISE")
    assert status(env, capsys)[1]["state"] == "not_approved"
    approve(env, digest)
    code, document = status(env, capsys)
    assert code == 0 and document["state"] == "reviewed_pending_promotion"
    assert status(env, capsys, "--require-promoted")[0] == 1
    assert run(env, capsys, "plan-promote", LEVEL, SLUG)[0] == 0
    code, document = status(env, capsys, "--require-promoted")
    assert code == 0
    assert document == {
        "attempt_id": "attempt-1",
        "manifest_sha256": digest,
        "review_access": "full",
        "stale": {},
        "state": "reviewed_promoted",
    }


def test_status_before_promotion_is_stale_after_any_input_change(env: Env, capsys) -> None:
    approve_historical(env, capsys)
    append_comment(env.plans_dir / "_arc.yaml")
    code, document = status(env, capsys)
    assert code == 1 and document["state"] == "stale" and f"{PLANS}/_arc.yaml" in document["stale"]


POST_PROMOTION = {
    **{name: change for name, change in INPUT_CHANGES.items()},
    "receipt_promoted_hash": (
        lambda env: (env.state_dir / "plan-promotion.yaml").write_text(
            (env.state_dir / "plan-promotion.yaml")
            .read_text(encoding="utf-8")
            .replace("promoted_plan_sha256: ", "promoted_plan_sha256: 0"),
            encoding="utf-8",
        ),
        f"{PLANS}/{SLUG}.yaml",
    ),
    "evidence_ref_changed_again": (
        lambda env: env.plan_path.write_bytes(
            env.plan_path.read_bytes().replace(sha(env.pack_path).encode(), b"cd34" * 16)
        ),
        f"{PLANS}/{SLUG}.yaml",
    ),
    "reviewed_copy_removed": (
        lambda env: next(env.state_dir.glob("plan-reviewed.*")).unlink(),
        f"{PLANS}/{SLUG}.yaml",
    ),
}


@pytest.mark.parametrize("name", list(POST_PROMOTION))
def test_status_of_a_promoted_plan_is_stale_after_any_further_change(approved_input_world, capsys, name: str) -> None:
    env, _digest = approved_input_world
    assert run(env, capsys, "plan-promote", env.plans_dir.name, SLUG)[0] == 0
    assert status(env, capsys, "--require-promoted")[1]["state"] == "reviewed_promoted"
    mutate, expected = POST_PROMOTION[name]
    mutate(env)
    code, document = status(env, capsys)
    assert code == 1 and document["state"] == "stale", document
    assert expected in document["stale"], document


def test_a_promotion_does_not_excuse_words_arc_or_other_revision_drift(env: Env, capsys, monkeypatch) -> None:
    decisions = env.plans_dir / "_decisions.yaml"
    decisions_rel = decisions.relative_to(env.root).as_posix()
    old = decisions.read_bytes()
    revised = old + b"\n# exact revision fixture\n"
    monkeypatch.setitem(
        plan_manifest._A1_CHOICE_REVISION_PINS, decisions_rel,
        (plan_manifest.sha256_bytes(old), plan_manifest.sha256_bytes(revised)),
    )
    approve_historical(env, capsys)
    decisions.write_bytes(revised)
    unpromoted = status(env, capsys)[1]
    assert unpromoted["state"] == "stale" and decisions_rel in unpromoted["stale"]
    decisions.write_bytes(old)
    assert run(env, capsys, "plan-promote", LEVEL, SLUG)[0] == 0
    decisions.write_bytes(revised)
    assert status(env, capsys, "--require-promoted")[1]["state"] == "reviewed_promoted"
    append_comment(decisions)
    edit_words(env)
    append_comment(env.plans_dir / "_arc.yaml")
    stale = status(env, capsys)[1]["stale"]
    assert f"{EVIDENCE}/_words.yaml.lock" in stale and f"{PLANS}/_arc.yaml" in stale
    assert decisions_rel in stale
    assert f"{PLANS}/{SLUG}.yaml" not in stale  # the plan transition itself is still proven


def test_a_receipt_rewritten_to_match_an_edited_plan_proves_nothing(approved, capsys) -> None:
    """The receipt's promoted hash alone is not the proof: the live plan must be the reviewed plan plus the pack hash."""
    env, _digest = approved
    assert run(env, capsys, "plan-promote", LEVEL, SLUG)[0] == 0
    append_comment(env.plan_path)
    receipt_path = env.state_dir / "plan-promotion.yaml"
    receipt = yaml.safe_load(receipt_path.read_bytes())
    receipt["promoted_plan_sha256"] = sha(env.plan_path)
    receipt_path.write_bytes(lock.yaml_bytes(receipt))
    code, document = status(env, capsys)
    assert code == 1 and f"{PLANS}/{SLUG}.yaml" in document["stale"]
    assert "more than evidence_ref.sha256" in document["stale"][f"{PLANS}/{SLUG}.yaml"]


@pytest.mark.parametrize("path", ["/etc/passwd", "../outside.yaml"])
def test_a_manifest_naming_a_path_outside_the_repository_is_invalid(approved, path: str) -> None:
    env, _digest = approved
    manifest = yaml.safe_load((env.state_dir / "plan-review.manifest.yaml").read_bytes())
    manifest["inputs"]["shared_context"]["path"] = path
    with pytest.raises(plan_manifest.PlanReviewError) as excinfo:
        plan_manifest.validate_manifest_document(manifest)
    assert excinfo.value.code == plan_manifest.MANIFEST_INVALID


# --- the mapped v1 module's activity totals (#9166) ------------------------------------------


def build_v1_review_env(root: Path) -> Env:
    """Use the shared plan world at A2, where the comparison still applies."""
    base = plan_review_world.build_base
    arc = plan_fixtures.fixture_arc

    def a2_plan():
        plan, pack, words = base()
        plan = json.loads(json.dumps(plan).replace("G-a1-001", "G-a2-001"))
        recap = plan["lessons"][-1]
        del recap["steps"][0]["task"]
        recap["activities"][0]["focus"] = "kind: comprehension; host: {kind: dialogue}"
        return plan, pack, words

    def a2_arc(plan):
        document = arc(plan)
        document["immersion_bands"] = [{"start": 1, "end": 2, "band_key": "a2-bridge"}]
        for position in document["positions"]:
            position.update(band_key="a2-bridge", phase="A2.1")
        return document

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(plan_fixtures, "LEVEL", V1_LEVEL)
        patch.setattr(plan_fixtures, "ARC_DOC_REL", f"docs/epics/fresh-build-{V1_LEVEL}-arc.md")
        patch.setattr(plan_fixtures, "fixture_arc", a2_arc)
        patch.setattr(plan_review_world, "build_base", a2_plan)
        return build_env(root)


@pytest.fixture
def v1_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Env:
    monkeypatch.setattr(plan_manifest, "verify_pack_strict", fake_verify())
    monkeypatch.setitem(plan_manifest.PREVIOUS_EDITIONS, V1_LEVEL, f"{V1_LEVEL}-v1")
    return build_v1_review_env(tmp_path)


@pytest.fixture
def v1_approved(v1_env: Env, capsys) -> tuple[Env, str]:
    digest = make_manifest(v1_env, capsys)
    approve(v1_env, digest)
    return v1_env, digest


def v1_totals_of(env: Env) -> dict:
    return yaml.safe_load((env.state_dir / "plan-review.v1-totals.yaml").read_bytes())


def test_manifest_pins_the_mapped_v1_modules_activity_and_item_totals(v1_env: Env, capsys) -> None:
    from scripts.curriculum.validate.activity_report import v1_totals

    env = v1_env
    v1_path = write_v1_module(env)
    make_manifest(env, capsys)
    manifest = yaml.safe_load((env.state_dir / "plan-review.manifest.yaml").read_bytes())
    totals_path = env.state_dir / "plan-review.v1-totals.yaml"
    assert manifest["inputs"]["v1_totals"] == {
        "path": env.rel(totals_path),
        "sha256": sha(totals_path),
    }
    assert lock.check(totals_path)
    document = v1_totals_of(env)
    assert totals_path.read_bytes() == lock.yaml_bytes(document)
    assert document["v1_module"] == {
        "status": "present",
        "path": v1_activities_path(V1_LEVEL),
        "sha256": sha(v1_path),
        "shape": "inline/workbook keys",
    }
    assert document["totals"] == v1_totals(V1_FIXTURE)
    assert document["totals"]["workbook"]["activities"] == {"total": 2, "by_type": {"match-up": 1, "quiz": 1}}
    assert document["totals"]["workbook"]["response_opportunities"] == {
        "total": 6,
        "by_type": {"match-up": 2, "quiz": 4},
    }
    assert document["totals"]["inline"]["response_opportunities"]["total"] == 3


def test_a_flat_list_v1_module_is_counted_as_inline_and_says_so(v1_env: Env, capsys) -> None:
    env = v1_env
    write_v1_module(env, V1_FIXTURE["workbook"])
    make_manifest(env, capsys)
    document = v1_totals_of(env)
    assert document["v1_module"]["shape"] == "flat list (no placement marker; counted as inline)"
    assert document["totals"]["inline"]["activities"]["total"] == 2
    assert document["totals"]["workbook"]["activities"]["total"] == 0


def test_a_missing_v1_module_is_recorded_explicitly(v1_env: Env, capsys) -> None:
    env = v1_env
    make_manifest(env, capsys)
    assert v1_totals_of(env) == {
        "v1_totals_schema": 1,
        "level": V1_LEVEL,
        "slug": SLUG,
        "v1_module": {
            "status": "absent", "path": v1_activities_path(V1_LEVEL), "reason": "no v1 activities file for this slug"
        },
        "totals": "no_mapped_v1_module",
    }


def test_a_tracked_v1_module_missing_from_the_working_tree_refuses_the_manifest(v1_env: Env, capsys) -> None:
    """A sparse checkout that excludes the mapped v1 file must not pin "no v1 module" (#9166 review)."""
    env = v1_env
    make_manifest(env, capsys)
    v1_path = write_v1_module(env)
    relative = env.rel(v1_path)
    git(env.root, "add", relative)
    git(env.root, "commit", "-q", "-m", "v1 module")
    git(env.root, "update-index", "--skip-worktree", relative)  # what sparse-checkout does
    v1_path.unlink()
    (env.state_dir / "plan-review.v1-totals.yaml").unlink()
    code, _out, err = run(env, capsys, "plan-manifest", V1_LEVEL, SLUG)
    assert code == 1
    refusal = error(err)
    assert refusal["code"] == plan_manifest.V1_TOTALS_UNAVAILABLE and refusal["paths"] == [relative]
    assert "tracked by git" in refusal["reason"] and "sparse" in refusal["reason"]
    assert not (env.state_dir / "plan-review.manifest.yaml").exists()
    assert not (env.state_dir / "plan-review.v1-totals.yaml").exists()


def test_a_tracked_v1_module_removed_after_review_makes_it_stale_not_absent(v1_approved, capsys) -> None:
    env, _digest = v1_approved  # the manifest recorded the untracked, missing v1 file as absent
    v1_path = write_v1_module(env)
    git(env.root, "add", env.rel(v1_path))
    git(env.root, "commit", "-q", "-m", "v1 module")
    v1_path.unlink()
    code, document = status(env, capsys)
    assert code == 1 and document["stale"]["v1_totals"].startswith("the mapped v1 module cannot be checked")


def test_a_missing_v1_module_outside_a_git_repository_refuses(tmp_path: Path) -> None:
    """Without git, "not tracked" cannot be established, so the absence is not recorded."""
    with pytest.raises(plan_manifest.PlanReviewError) as refused:
        plan_manifest.v1_totals_document(tmp_path, LEVEL, SLUG)
    assert refused.value.code == plan_manifest.V1_TOTALS_UNAVAILABLE
    assert refused.value.paths == [v1_activities_path(LEVEL)]


def test_a_level_without_a_previous_edition_is_recorded_explicitly(tmp_path: Path) -> None:
    document = plan_manifest.v1_totals_document(tmp_path, "b2", "any-slug")
    assert document["v1_module"] == {"status": "no_previous_edition", "reason": "level b2 has no previous edition"}
    assert document["totals"] == "no_mapped_v1_module"


def test_an_uncountable_v1_module_refuses_the_manifest(v1_env: Env, capsys) -> None:
    env = v1_env
    make_manifest(env, capsys)
    write_v1_module(env, "just a string")
    code, _out, err = run(env, capsys, "plan-manifest", V1_LEVEL, SLUG)
    assert code == 1
    refusal = error(err)
    assert refusal["code"] == plan_manifest.V1_TOTALS_UNAVAILABLE
    assert refusal["paths"] == [v1_activities_path(V1_LEVEL)]
    assert not (env.state_dir / "plan-review.manifest.yaml").exists()


def test_a_changed_v1_module_makes_a_promoted_review_stale(v1_approved, capsys) -> None:
    env, _digest = v1_approved
    assert run(env, capsys, "plan-promote", V1_LEVEL, SLUG)[0] == 0
    write_v1_module(env)
    code, document = status(env, capsys)
    assert code == 1 and document["stale"] == {"v1_totals": "the mapped v1 module changed since the manifest"}


def test_a_manifest_written_before_v1_totals_existed_stays_fresh_and_promotable(v1_env: Env, capsys) -> None:
    """The position-1 manifest of record predates #9166. The schema keeps it valid, and freshness is judged
    on the inputs it pinned: nothing about v1, so a v1 module appearing later neither stales nor blocks it."""
    env = v1_env
    make_manifest(env, capsys)
    manifest = yaml.safe_load((env.state_dir / "plan-review.manifest.yaml").read_bytes())
    manifest, _ = historical_manifest(env, manifest)
    del manifest["inputs"]["v1_totals"]
    plan_manifest.validate_manifest_document(manifest)
    content = lock.yaml_bytes(manifest)
    digest = plan_manifest.sha256_bytes(content)
    plan_manifest.history_path(env.root, V1_LEVEL, SLUG, digest).write_bytes(content)
    current, sidecar = plan_manifest.manifest_paths(env.root, V1_LEVEL, SLUG)
    current.write_bytes(content)
    sidecar.write_text(f"{digest}\n", encoding="ascii")
    approve(env, digest)
    write_v1_module(env)
    assert status(env, capsys)[1] == {
        "attempt_id": "attempt-1",
        "manifest_sha256": digest,
        "review_access": "full",
        "stale": {},
        "state": "reviewed_pending_promotion",
    }
    assert run(env, capsys, "plan-promote", V1_LEVEL, SLUG)[0] == 0
    code, document = status(env, capsys, "--require-promoted")
    assert code == 0 and document["state"] == "reviewed_promoted" and document["manifest_sha256"] == digest


@pytest.mark.repo_wide
def test_every_plan_manifest_of_record_in_the_repository_still_validates() -> None:
    """The schema change is compatible: every committed manifest of record (none of which pins v1 totals
    before #9166) still validates, so no promoted review is invalidated by the new input."""
    repo = Path(__file__).resolve().parents[2]
    # Enumerate and read the records from git, not the working tree, so a sparse checkout cannot hide them.
    listed = subprocess.run(
        ["git", "-C", str(repo), "ls-files", "--", "curriculum/l2-uk-en/evidence/*/_state/*/manifests/plan/*.yaml"],
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    )
    records = listed.stdout.split()
    assert records, "git tracks no plan manifest of record; the position-1 manifest of record is expected"
    for record in records:
        content = subprocess.run(
            ["git", "-C", str(repo), "cat-file", "blob", f":{record}"], capture_output=True, check=True, timeout=30
        ).stdout
        plan_manifest.validate_manifest_document(yaml.safe_load(content))


def refresh(env: Env) -> int:
    return validate_main([LEVEL, "--level-dir", str(env.plans_dir), "--refresh-reviewed", "--write-report"])


def test_over_invalidation_uncited_store_edit_keeps_promoted_review(approved, capsys) -> None:
    env, digest = approved
    assert run(env, capsys, "plan-promote", LEVEL, SLUG)[0] == 0
    words = yaml.safe_load(env.words_path.read_bytes())
    words["words"].append({"id": "W-099", "lemma": "unreferenced", "forms": []})
    lock.write(env.words_path, lock.yaml_bytes(words))
    grammar_path = env.plans_dir / "_grammar.yaml"
    grammar = yaml.safe_load(grammar_path.read_bytes())
    grammar.append({"id": "G-a1-099", "point": "A later point.", "introduced_at": {"position": 3, "lesson": "later"}})
    grammar_path.write_bytes(lock.yaml_bytes(grammar))
    assert status(env, capsys)[1]["state"] == "stale"
    assert refresh(env) == 0
    report = json.loads((env.state_dir / plan_manifest.VALIDATE_REPORT_NAME).read_bytes())
    assert report["inputs"][env.rel(env.plan_path)] == sha(env.plan_path)
    assert status(env, capsys)[1] == {
        "attempt_id": "attempt-1",
        "manifest_sha256": digest,
        "review_access": "full",
        "stale": {},
        "state": "reviewed_promoted",
    }


def test_under_invalidation_cited_record_edit_stales(approved, capsys) -> None:
    env, _ = approved
    words = yaml.safe_load(env.words_path.read_bytes())
    next(row for row in words["words"] if row["id"] == "W-001")["gloss_en"] = "fixture gloss"
    lock.write(env.words_path, lock.yaml_bytes(words))
    assert refresh(env) == 0
    code, document = status(env, capsys)
    assert code == 1 and document["stale"] == {"shared_context.words": "shared_context_changed: W-001"}


@pytest.mark.parametrize(
    ("action", "expected"),
    [("silent_drop", "cited_record_missing"), ("duplicate_word_id", "cited_record_ambiguous")],
)
def test_silent_drop_and_duplicate_word_id_refuse(approved, capsys, action, expected) -> None:
    env, _ = approved
    words = yaml.safe_load(env.words_path.read_bytes())
    record = next(row for row in words["words"] if row["id"] == "W-006")
    if action == "silent_drop":
        words["words"].remove(record)
    else:
        words["words"].append(record)
    lock.write(env.words_path, lock.yaml_bytes(words))
    code, document = status(env, capsys)
    assert code == 1
    assert list(document["stale"].values()) == [f"{expected}: words: W-006"]
    code, _, err = run(env, capsys, "plan-manifest", LEVEL, SLUG)
    assert code == 1 and error(err)["code"] == expected


def test_silent_drop_unresolved_grammar_citation_refuses(approved, capsys) -> None:
    env, _ = approved
    (env.plans_dir / "_grammar.yaml").write_text("[]\n", encoding="utf-8")
    code, document = status(env, capsys)
    assert code == 1
    assert list(document["stale"].values()) == ["cited_record_missing: grammar: G-a1-001"]


def test_gate_outcome_flip_added_homograph_stales(env, capsys) -> None:
    token = plan_fixtures.LETTER_O.lower() * 2
    plan = yaml.safe_load(env.plan_path.read_bytes())
    plan["lessons"][0]["steps"][0]["teach"] += f" Read «{token}»."
    env.plan_path.write_bytes(lock.yaml_bytes(plan))
    words = yaml.safe_load(env.words_path.read_bytes())
    words["words"][-1]["forms"].append({"tags": "tag-b", "form": token})
    lock.write(env.words_path, lock.yaml_bytes(words))
    digest = make_manifest(env, capsys)
    approve(env, digest)
    report_path = env.state_dir / plan_manifest.VALIDATE_REPORT_NAME
    before = json.loads(report_path.read_bytes())
    assert any(row["code"] == "token_not_allowed" and "W-009" in row["message"] for row in before["notes"])
    words["words"].append({"id": "W-099", "lemma": "unreferenced", "forms": [{"tags": "tag-a", "form": token}]})
    lock.write(env.words_path, lock.yaml_bytes(words))
    assert refresh(env) == 0
    after = json.loads(report_path.read_bytes())
    assert any(row["code"] == "token_not_allowed" and "W-009, W-099" in row["message"] for row in after["notes"])
    code, document = status(env, capsys)
    assert code == 1
    assert document["stale"] == {"shared_context.validate_outcome": "shared_context_changed: token_not_allowed"}


def test_grammar_earlier_edit_stales_and_later_entry_keeps(env, capsys) -> None:
    path = env.plans_dir / "_grammar.yaml"
    grammar = yaml.safe_load(path.read_bytes())
    earlier = {"id": "G-a1-002", "point": "An earlier point.", "introduced_at": {"position": 1, "lesson": "prior"}}
    grammar.append(earlier)
    path.write_bytes(lock.yaml_bytes(grammar))
    digest = make_manifest(env, capsys)
    approve(env, digest)
    later = {"id": "G-a1-003", "point": "A later point.", "introduced_at": {"position": 3, "lesson": "later"}}
    grammar.append(later)
    path.write_bytes(lock.yaml_bytes(grammar))
    assert refresh(env) == 0
    assert status(env, capsys)[1]["state"] == "reviewed_pending_promotion"

    earlier["superseded_by"] = "G-a1-003"
    path.write_bytes(lock.yaml_bytes(grammar))
    assert refresh(env) == 0
    code, document = status(env, capsys)
    assert code == 1
    assert document["stale"] == {"shared_context.grammar": "shared_context_changed: G-a1-002"}


def test_policy_requirements_edit_stales_schema_two(approved, capsys) -> None:
    env, _ = approved
    append_comment(env.root / REQUIREMENTS)
    code, document = status(env, capsys)
    assert code == 1 and document["stale"] == {REQUIREMENTS: "changed since the manifest"}


def test_validate_report_dependency_omission_refuses(approved, capsys) -> None:
    env, _ = approved
    report_path = env.state_dir / plan_manifest.VALIDATE_REPORT_NAME
    report = json.loads(report_path.read_bytes())
    for dependency in report["inputs"]:
        reduced = {key: value for key, value in report["inputs"].items() if key != dependency}
        report_path.write_bytes(plan_manifest.json_bytes({**report, "inputs": reduced}))
        code, document = status(env, capsys)
        assert code == 1
        assert document["stale"][dependency].endswith(f"validate_report_dependency_missing: {dependency}")

    malformed = dict(report["inputs"])
    malformed[env.rel(env.words_path)] = 23
    report_path.write_bytes(plan_manifest.json_bytes({**report, "inputs": malformed}))
    assert "malformed input path or sha256" in str(status(env, capsys)[1]["stale"])
    report_path.write_bytes(plan_manifest.json_bytes({**report, "notes": {}}))
    assert "malformed notes outcomes" in str(status(env, capsys)[1]["stale"])


def test_position_8_right_neighbour_change_stales_via_arc_projection(env, capsys) -> None:
    from scripts.curriculum.validate.scope import compute_scope, write_scope_sidecar

    plan = yaml.safe_load(env.plan_path.read_bytes())
    plan["arc_ref"]["position"] = 8
    env.plan_path.write_bytes(lock.yaml_bytes(plan))
    write_scope_sidecar(env.plan_path, SLUG, compute_scope(plan, LEVEL, SLUG))
    arc_path = env.plans_dir / "_arc.yaml"
    arc = yaml.safe_load(arc_path.read_bytes())
    first, own = arc["positions"]
    own["position"] = 8
    for position in range(2, 8):
        slug = f"prior-{position}"
        prior = {"plan_schema": 2, "slug": slug, "arc_ref": {"level": LEVEL, "position": position}, "lessons": []}
        (env.plans_dir / f"{slug}.yaml").write_bytes(lock.yaml_bytes(prior))
    arc["positions"] = [
        first, *({**first, "position": position, "slug": f"prior-{position}"} for position in range(2, 8)),
        own, {**first, "position": 9, "slug": "position-nine"},
    ]
    arc["est_lessons_total"] = sum(row["est_lessons"] for row in arc["positions"])
    arc_path.write_bytes(lock.yaml_bytes(arc))
    grammar_path = env.plans_dir / "_grammar.yaml"
    grammar_path.write_bytes(lock.yaml_bytes(plan_fixtures.derived_registry(plan)))
    git(env.root, "add", "-A")
    git(env.root, "commit", "-q", "-m", "position 8 fixture")
    git(env.root, "update-ref", "refs/remotes/origin/main", "HEAD")

    digest = make_manifest(env, capsys)
    approve(env, digest)
    arc["positions"][-1]["job"] = "Updated adjacent position job."
    arc_path.write_bytes(lock.yaml_bytes(arc))
    assert refresh(env) == 0
    code, document = status(env, capsys)
    assert code == 1
    assert document["stale"] == {"shared_context.arc_neighbours": "shared_context_changed: 9"}
