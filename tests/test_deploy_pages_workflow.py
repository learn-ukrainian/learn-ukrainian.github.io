"""Regression checks for the GitHub Pages deployment workflow."""

import os
import shutil
import subprocess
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

    emit = by_name["Emit immutable deployment marker"]
    assert emit["run"].splitlines() == [
        "mkdir -p dist/.well-known",
        'printf \'%s\\n\' "$GITHUB_SHA" > "dist/.well-known/learn-ukrainian-deployment-${GITHUB_SHA}.txt"',
    ]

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
    for writer in ("Build Site", "Emit immutable deployment marker", "Vendor Atlas runtime tree"):
        assert steps.index(by_name[writer]) < audit_index

    assert upload["uses"].startswith("actions/upload-pages-artifact@fc324d3547104276b827a68afc52ff2a11cc49c9")
    assert upload["with"] == {"path": "./site/dist", "include-hidden-files": True}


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
    # PyYAML reads the bare ``on`` key as boolean True.
    inputs = workflow[True]["workflow_dispatch"]["inputs"]
    assert set(inputs) == {"sha"}
    assert inputs["sha"]["required"] is True and inputs["sha"]["type"] == "string"
    assert build["permissions"] == {"contents": "read"}
    assert "environment" not in build
    assert deploy["needs"] == "build"
    assert deploy["if"] == (
        "!cancelled() && needs.build.result == 'success' && github.ref == 'refs/heads/main'"
    )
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


def test_deploy_pages_pins_trail_post_off_for_push_and_manual_paths() -> None:
    """TP-00 (#13903) defect class: trail_post_preview_unpinned_or_unguarded_in_pages_workflow."""
    workflow = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    # Both push (main) and workflow_dispatch inherit workflow-level env.
    assert workflow[True]["push"]["branches"] == ["main"]
    assert "workflow_dispatch" in workflow[True]
    assert workflow["env"]["LU_TRAIL_POST"] == "off"

    steps = workflow["jobs"]["build"]["steps"]
    by_name = {step.get("name"): step for step in steps}

    build_site = by_name["Build Site"]
    assert build_site["env"]["LU_TRAIL_POST"] == "off"

    refuse_preview = by_name["Refuse Trail Post preview artifacts"]
    assert "if" not in refuse_preview
    assert "continue-on-error" not in refuse_preview
    assert "${{" not in refuse_preview["run"]

    audit = by_name["Audit hidden Pages outputs (deployment marker only)"]
    upload = by_name["Upload artifact"]
    refuse_index = steps.index(refuse_preview)
    for writer in (
        "Build Site",
        "Emit immutable deployment marker",
        "Vendor Atlas runtime tree",
        "Check published-site size (fail-closed)",
    ):
        assert steps.index(by_name[writer]) < refuse_index
    assert refuse_index < steps.index(audit) < steps.index(upload)

    for name in (".env", ".env.local", ".env.production", ".env.production.local", ".env.example"):
        env_file = REPO_ROOT / "site" / name
        if env_file.is_file():
            assert "LU_TRAIL_POST" not in env_file.read_text(encoding="utf-8")


def _prepare_site_fixture(tmp_path: Path) -> tuple[Path, Path]:
    """Create a task-owned site fixture carrying the real trail-post-mode module and a stub npm."""
    site = tmp_path / "site"
    lib_dir = site / "src" / "lib"
    lib_dir.mkdir(parents=True)
    shutil.copy2(REPO_ROOT / "site" / "src" / "lib" / "trail-post-mode.mjs", lib_dir / "trail-post-mode.mjs")

    stub_bin = tmp_path / "bin"
    stub_bin.mkdir()
    npm_stub = stub_bin / "npm"
    npm_stub.write_text("#!/usr/bin/env bash\necho 'UNEXPECTED_NPM_RUN' >&2\nexit 99\n", encoding="utf-8")
    npm_stub.chmod(0o755)
    return site, stub_bin


def _run_workflow_step(script: str, *, cwd: Path, env: dict[str, str]) -> subprocess.CompletedProcess[str]:
    bash = shutil.which("bash")
    assert bash is not None
    return subprocess.run(
        [bash, "-euo", "pipefail", "-c", script],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )


def test_deploy_pages_refuses_injected_preview_leftover_dir_and_preview_upload(tmp_path: Path) -> None:
    """TP-00 (#13903) defect class: pages_workflow_fails_to_refuse_preview_env_dir_or_artifact."""
    workflow = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    steps = workflow["jobs"]["build"]["steps"]
    by_name = {step.get("name"): step for step in steps}
    build_run = by_name["Build Site"]["run"]
    refuse_run = by_name["Refuse Trail Post preview artifacts"]["run"]

    site, stub_bin = _prepare_site_fixture(tmp_path)
    base_env = {"PATH": f"{stub_bin}:{os.environ.get('PATH', '')}"}

    # 1. Injected LU_TRAIL_POST=preview (or unset / unknown) must fail before npm run build.
    for injected in ("preview", "release", ""):
        env = {**base_env, "LU_TRAIL_POST": injected}
        result = _run_workflow_step(build_run, cwd=site, env=env)
        assert result.returncode != 0, f"Build Site should refuse LU_TRAIL_POST={injected!r}"
        assert "UNEXPECTED_NPM_RUN" not in result.stderr

    # 2. Leftover preview output or cache directory must fail before npm run build AND before upload.
    (site / "dist").mkdir()
    (site / "dist" / "index.html").write_text("<!doctype html><title>Public</title>", encoding="utf-8")
    for leftover in ("dist-trail-post", ".astro-trail-post"):
        leftover_path = site / leftover
        leftover_path.mkdir()
        build_res = _run_workflow_step(build_run, cwd=site, env={**base_env, "LU_TRAIL_POST": "off"})
        assert build_res.returncode != 0, f"Build Site should refuse leftover {leftover}"
        assert "UNEXPECTED_NPM_RUN" not in build_res.stderr

        upload_res = _run_workflow_step(refuse_run, cwd=site, env={**base_env, "LU_TRAIL_POST": "off"})
        assert upload_res.returncode != 0, f"Refuse step should reject leftover {leftover}"
        leftover_path.rmdir()

    # 3. Attempted preview upload (preview marker or preview notice in site/dist) must fail.
    marker = site / "dist" / "trail-post-preview.json"
    marker.write_text('{"mode":"preview","commit":"abc"}\n', encoding="utf-8")
    marker_res = _run_workflow_step(refuse_run, cwd=site, env={**base_env, "LU_TRAIL_POST": "off"})
    assert marker_res.returncode != 0
    assert "preview marker" in marker_res.stderr
    marker.unlink()

    notice_page = site / "dist" / "preview-notice.html"
    notice_page.write_text("<!doctype html><div>Private preview</div>", encoding="utf-8")
    notice_res = _run_workflow_step(refuse_run, cwd=site, env={**base_env, "LU_TRAIL_POST": "off"})
    assert notice_res.returncode != 0
    assert "preview notice" in notice_res.stderr
    notice_page.unlink()

    attr_page = site / "dist" / "preview-attr.html"
    attr_page.write_text('<!doctype html><div data-trail-post-preview="notice">x</div>', encoding="utf-8")
    attr_res = _run_workflow_step(refuse_run, cwd=site, env={**base_env, "LU_TRAIL_POST": "off"})
    assert attr_res.returncode != 0
    assert "data-trail-post-preview" in attr_res.stderr
    attr_page.unlink()

    # 4. Clean off artifact passes the pre-upload guard.
    clean_res = _run_workflow_step(refuse_run, cwd=site, env={**base_env, "LU_TRAIL_POST": "off"})
    assert clean_res.returncode == 0, clean_res.stderr


def test_manual_pages_build_refuses_a_moved_or_missing_proved_commit_before_checkout() -> None:
    steps = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))["jobs"]["build"]["steps"]
    gate = steps[0]
    assert gate["if"] == "github.event_name == 'workflow_dispatch'"
    assert gate["working-directory"] == "."
    assert gate["env"] == {"PROVED_SHA": "${{ inputs.sha }}"}
    for proved in ("a" * 40, "b" * 40, "", "a" * 7):
        result = subprocess.run(
            ["bash", "-e", "-c", gate["run"]],
            env={"GITHUB_SHA": "a" * 40, "PROVED_SHA": proved},
            capture_output=True,
            check=False,
            timeout=10,
        )
        assert (result.returncode == 0) == (proved == "a" * 40)
