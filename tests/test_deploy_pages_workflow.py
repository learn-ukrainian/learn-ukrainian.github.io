"""Regression checks for the GitHub Pages deployment workflow."""

from pathlib import Path

import pytest
import yaml
from lu_machinery.ci.deploy_paths import AutoDeployDecision, decide_auto_deploy

from scripts.deploy.auto_deploy_eligibility import (
    format_step_summary,
    main,
    read_nul_delimited_paths,
    write_step_summary,
)

pytestmark = pytest.mark.reads_content

REPO_ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = REPO_ROOT / ".github" / "workflows" / "deploy-pages.yml"


def test_pages_deploy_uses_normal_build_and_fail_closed_size_gate() -> None:
    """#5274: deploy must not run build:full; size gate before artifact upload."""
    workflow = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    steps = workflow["jobs"]["build"]["steps"]
    by_name = {step.get("name"): step for step in steps}

    build_site = by_name["Build Site"]
    assert "npm run build" in build_site["run"]
    assert "build:full" not in build_site["run"]

    size_gate = by_name["Check published-site size (fail-closed)"]
    assert size_gate["env"]["DEPLOY_PROFILE"] == "github-pages"
    assert "scripts/deploy/check_site_size.py" in size_gate["run"]

    upload = by_name["Upload artifact"]
    sandbox_proof = by_name["Verify the installed Chrome sandbox"]
    assert steps.index(size_gate) < steps.index(upload)
    assert steps.index(build_site) < steps.index(size_gate)
    assert steps.index(build_site) < steps.index(sandbox_proof) < steps.index(upload)
    assert "await launchHardenedChromium()" in sandbox_proof["run"]
    assert "await browser.close()" in sandbox_proof["run"]
    assert "if" not in sandbox_proof
    assert "continue-on-error" not in sandbox_proof


def test_auto_deploy_accepts_only_site_code_since_last_successful_deployment(tmp_path: Path) -> None:
    """#5356: content drift and unknown paths must keep Pages manual-only."""
    assert decide_auto_deploy(["site/src/components/Practice.tsx"]).deploy is True
    assert decide_auto_deploy(["site/src/content/docs/a1/hello.mdx"]).reason == "content_drift"
    assert decide_auto_deploy(["site/src/data/lexicon-manifest.json"]).reason == "content_drift"
    assert decide_auto_deploy(["site/src/lib/lexicon/curated-heteronyms.ts"]).reason == "content_drift"
    assert decide_auto_deploy(["curriculum/l2-uk-en/a1/01-hello.md"]).reason == "content_drift"
    assert decide_auto_deploy(["scripts/build/site.py"]).reason == "unknown_path"
    assert decide_auto_deploy([]).reason == "no_changed_paths"

    changed_paths = tmp_path / "changed-paths.nul"
    changed_paths.write_bytes(b"site/src/components/Practice.tsx\0site/src/styles/app.css\0")
    assert read_nul_delimited_paths(changed_paths) == (
        "site/src/components/Practice.tsx",
        "site/src/styles/app.css",
    )


def test_auto_deploy_allows_release_pointer_bumps_not_bulk_data() -> None:
    """#6733: practice-deck / manifest pointers are site-code; other data is drift."""
    practice_pointer = "site/src/data/lexicon-practice-deck.pointer.json"
    manifest_pointer = "site/src/data/lexicon-manifest.pointer.json"

    practice_only = decide_auto_deploy([practice_pointer])
    assert practice_only.deploy is True
    assert practice_only.reason == "site_code_only"

    manifest_only = decide_auto_deploy([manifest_pointer])
    assert manifest_only.deploy is True
    assert manifest_only.reason == "site_code_only"

    mixed = decide_auto_deploy([practice_pointer, "site/src/components/Practice.tsx"])
    assert mixed.deploy is True
    assert mixed.reason == "site_code_only"

    with_scripts = decide_auto_deploy([practice_pointer, "scripts/practice_deck/publish.py"])
    assert with_scripts.deploy is False
    assert with_scripts.reason == "unknown_path"

    assert decide_auto_deploy(["site/src/data/lexicon-manifest.json"]).reason == "content_drift"
    assert decide_auto_deploy(["site/src/data/lexicon-search-index.json"]).reason == "content_drift"


def test_auto_deploy_dispositions_activity_kit_and_data_paths() -> None:
    """#8306: packages/activity-kit is site code, data/ and registry/ are content drift."""
    # activity-kit alone or mixed with site code is allowed
    ak_component = "packages/activity-kit/src/components/TrueFalse.tsx"
    ak_package = "packages/activity-kit/package.json"
    ak_decision = decide_auto_deploy([ak_component, ak_package])
    assert ak_decision.deploy is True
    assert ak_decision.reason == "site_code_only"
    assert ak_decision.offending_paths == ()

    mixed_site_and_ak = decide_auto_deploy([ak_component, "site/src/pages/index.astro"])
    assert mixed_site_and_ak.deploy is True
    assert mixed_site_and_ak.reason == "site_code_only"

    # data/ and its tracked successor registry/ are content drift, denying auto-deploy
    data_deck = "registry/practice/noun_mechanics_deck.json"
    data_db = "data/sources.db"
    data_decision = decide_auto_deploy([data_deck, data_db])
    assert data_decision.deploy is False
    assert data_decision.reason == "content_drift"
    assert set(data_decision.offending_paths) == {data_deck, data_db}

    # unknown paths (e.g. docs, scripts) are tracked in offending_paths
    unknown_decision = decide_auto_deploy([ak_component, "docs/index.md", "scripts/test.py"])
    assert unknown_decision.deploy is False
    assert unknown_decision.reason == "unknown_path"
    assert set(unknown_decision.offending_paths) == {"docs/index.md", "scripts/test.py"}


def test_auto_deploy_step_summary_and_cli(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """#8306: Step summary and CLI warning output for eligible and skipped deploys."""
    eligible = AutoDeployDecision(deploy=True, reason="site_code_only")
    eligible_summary = format_step_summary(eligible)
    assert "### 🚀 Pages Auto-Deploy: Eligible" in eligible_summary

    skipped_drift = AutoDeployDecision(
        deploy=False,
        reason="content_drift",
        offending_paths=("registry/practice/deck.json", "curriculum/l2/01.md"),
    )
    drift_summary = format_step_summary(skipped_drift)
    assert "### ⚠️ Pages Auto-Deploy: Skipped" in drift_summary
    assert "- **Decision**: `content_drift`" in drift_summary
    assert "- **Offending Paths (2)**:" in drift_summary
    assert "  - `registry/practice/deck.json`" in drift_summary
    assert "  - `curriculum/l2/01.md`" in drift_summary

    # Test summary truncation past 20 items
    many_paths = tuple(f"unknown/file_{i}.txt" for i in range(25))
    overflow_summary = format_step_summary(
        AutoDeployDecision(deploy=False, reason="unknown_path", offending_paths=many_paths)
    )
    assert "- **Offending Paths (25)**:" in overflow_summary
    assert "  - `unknown/file_0.txt`" in overflow_summary
    assert "  - `unknown/file_19.txt`" in overflow_summary
    assert "  - `unknown/file_20.txt`" not in overflow_summary
    assert "  - *... and 5 more*" in overflow_summary

    # Test file writing
    summary_file = tmp_path / "step_summary.md"
    write_step_summary(summary_file, skipped_drift)
    assert summary_file.read_text(encoding="utf-8") == drift_summary

    # Test main CLI execution with skipped run
    changed_file = tmp_path / "changed.nul"
    changed_file.write_bytes(b"docs/readme.md\0")
    output_file = tmp_path / "github_output.txt"
    cli_summary_file = tmp_path / "cli_summary.md"

    main(
        [
            "--changed-paths",
            str(changed_file),
            "--github-output",
            str(output_file),
            "--github-step-summary",
            str(cli_summary_file),
        ]
    )

    captured = capsys.readouterr()
    assert "auto-deploy eligibility: unknown_path" in captured.out
    assert "::warning title=Pages Auto-Deploy Skipped::" in captured.out
    assert "offending: docs/readme.md" in captured.out
    assert "deploy=false\nreason=unknown_path\n" in output_file.read_text(encoding="utf-8")
    assert "### ⚠️ Pages Auto-Deploy: Skipped" in cli_summary_file.read_text(encoding="utf-8")


def test_pages_marker_is_audited_then_uploaded_with_hidden_files() -> None:
    """#11194 publication defect: the upload action dropped the dot-named marker.

    The audit must run after every step that writes ``site/dist`` and directly
    before upload, with nothing able to skip it, and only then may the upload
    include hidden files — explicitly, never by action default.
    """
    workflow = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    steps = workflow["jobs"]["build"]["steps"]
    by_name = {step.get("name"): step for step in steps}

    # Atlas site split v10 §4.1: the marker is written after vendoring, from the
    # serving plan and the vendored tree's identity.
    emit = by_name["Check Atlas serving rules and emit the deployment identity"]
    assert emit["working-directory"] == "."
    assert emit["run"].startswith(".venv/bin/python scripts/deploy/main_atlas_serving.py emit site/dist ")
    assert '--sha "$GITHUB_SHA" --run-id "$GITHUB_RUN_ID" --run-attempt "$GITHUB_RUN_ATTEMPT"' in emit["run"]
    assert steps.index(by_name["Vendor Atlas runtime tree"]) < steps.index(emit)

    audit = by_name["Audit hidden Pages outputs (deployment marker only)"]
    upload = by_name["Upload artifact"]
    assert audit["working-directory"] == "."
    assert audit["run"] == (
        '.venv/bin/python scripts/deploy/verify_pages_deployment_marker.py site/dist --sha "$GITHUB_SHA"'
    )
    for gated in (audit, upload):
        assert "if" not in gated
        assert "continue-on-error" not in gated

    audit_index = steps.index(audit)
    assert steps.index(upload) == audit_index + 1
    for writer in (
        "Build Site",
        "Vendor Atlas runtime tree",
        "Check Atlas serving rules and emit the deployment identity",
    ):
        assert steps.index(by_name[writer]) < audit_index

    assert upload["uses"].startswith("actions/upload-pages-artifact@fc324d3547104276b827a68afc52ff2a11cc49c9")
    # Atlas site split v10 §4: the artifact name is attempt-specific on both ends.
    artifact = "pages-${{ github.run_id }}-${{ github.run_attempt }}"
    assert upload["with"] == {"name": artifact, "path": "./site/dist", "include-hidden-files": True}
    deploy_step = next(s for s in workflow["jobs"]["deploy"]["steps"] if s.get("name") == "Deploy to GitHub Pages")
    assert deploy_step["with"] == {"artifact_name": artifact}


def test_pages_preview_wiring_has_no_controls_flag_secrets_or_dispatch_inputs() -> None:
    """#11194: the test-only controls flag never reaches publication; no token or input drives the preview."""
    workflow_text = WORKFLOW.read_text(encoding="utf-8")
    workflow = yaml.safe_load(workflow_text)
    build = workflow["jobs"]["build"]
    deploy = workflow["jobs"]["deploy"]
    steps = build["steps"]
    by_name = {step.get("name"): step for step in steps}

    for scope in (workflow, build, deploy, *steps, *deploy["steps"]):
        assert "PUBLIC_ATLAS_WORD_CARD_PREVIEW_CONTROLS" not in (scope.get("env") or {})
    assert "PUBLIC_ATLAS_WORD_CARD_PREVIEW_CONTROLS:" not in workflow_text
    # PyYAML reads the bare ``on`` key as boolean True. Atlas site split v10 §4:
    # dispatch chooses deploy or settle; no input reaches the preview or the build.
    assert set(workflow[True]["workflow_dispatch"]["inputs"]) == {"mode", "run_id", "run_attempt"}
    assert workflow[True]["workflow_dispatch"]["inputs"]["mode"]["options"] == ["deploy", "settle"]
    assert build["permissions"] == {"contents": "read", "actions": "read", "deployments": "read"}
    assert "environment" not in build
    assert deploy["needs"] == "build"
    assert deploy["if"] == ("!cancelled() && needs.build.result == 'success' && github.ref == 'refs/heads/main'")
    assert deploy["environment"]["name"] == "github-pages"
    assert deploy["permissions"] == {"contents": "read", "pages": "write", "id-token": "write"}

    for name in ("Prepare pinned word-card preview release", "Build Site", "Verify word-card preview routes"):
        step = by_name[name]
        assert "${{" not in step["run"], f"{name}: expressions must reach run scripts via env only"
        env_blob = yaml.safe_dump(step.get("env") or {})
        for forbidden in ("secrets.", "github.token", "GITHUB_TOKEN", "GH_TOKEN", "inputs.", "github.event"):
            assert forbidden not in env_blob, f"{name}: {forbidden}"

    # Vite also reads these dotenv files for a production build.
    for name in (".env", ".env.local", ".env.production", ".env.production.local", ".env.example"):
        env_file = REPO_ROOT / "site" / name
        if env_file.is_file():
            assert "PUBLIC_ATLAS_WORD_CARD_PREVIEW_CONTROLS" not in env_file.read_text(encoding="utf-8")


@pytest.mark.needs_sparse_tree("site/src/data")
def test_preview_pin_changes_keep_manual_deployment_semantics() -> None:
    """#11194 leaves eligibility unchanged: a release-pin change is content drift, not auto-deployable."""
    pin = "site/src/data/word-card-preview-release.pointer.json"
    assert (REPO_ROOT / pin).is_file()
    assert decide_auto_deploy([pin]).reason == "content_drift"
    assert decide_auto_deploy(["scripts/deploy/prepare_word_card_preview.py"]).reason == "unknown_path"
    assert decide_auto_deploy([".github/workflows/deploy-pages.yml"]).reason == "unknown_path"
