"""End-to-end CLI smoke tests for the portable Foundry consumer quickstart."""

from __future__ import annotations

import json
import re
import shlex
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
QUICKSTART_DOC = REPO_ROOT / "docs/runbooks/ukrainian-data-foundry-consumer-quickstart.md"
OLD_EXAMPLE_INPUT = Path("data/projects/open_model_data/examples/portable-corpus-v1.jsonl")
OLD_EXAMPLE_COST = Path("data/projects/open_model_data/examples/portable-cost-v1.json")
CLI_MODULE = "scripts.projects.open_model_data.foundry_cli"


def _extract_trial_commands(doc_path: Path) -> tuple[list[str], list[str]]:
    """Parse the Ten-minute trial bash block into prepare and verify argv lists without shell eval."""
    text = doc_path.read_text(encoding="utf-8")
    match = re.search(r"## Ten-minute trial\b.*?```bash\n(.*?)\n```", text, flags=re.DOTALL)
    assert match is not None, "Ten-minute trial bash block not found in quickstart doc"
    joined = match.group(1).replace("\\\n", " ")
    prepare_tokens: list[str] | None = None
    verify_tokens: list[str] | None = None
    for raw_line in joined.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or line.startswith("trial_dir="):
            continue
        tokens = shlex.split(line)
        if CLI_MODULE in tokens and "prepare" in tokens:
            prepare_tokens = tokens
        elif CLI_MODULE in tokens and "verify" in tokens:
            verify_tokens = tokens
    assert prepare_tokens is not None, "prepare command not found in Ten-minute trial block"
    assert verify_tokens is not None, "verify command not found in Ten-minute trial block"
    return prepare_tokens, verify_tokens


def _flag_value(tokens: list[str], flag: str) -> str:
    idx = tokens.index(flag)
    return tokens[idx + 1]


def _tree_bytes(root: Path) -> dict[str, bytes]:
    return {path.relative_to(root).as_posix(): path.read_bytes() for path in sorted(root.rglob("*")) if path.is_file()}


def _run_cli(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", CLI_MODULE, *args],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )


def test_quickstart_prepare_and_verify_are_deterministic_and_portable(tmp_path: Path) -> None:
    """Running the documented quickstart prepare and verify twice yields identical, verified trees."""
    prepare_tokens, verify_tokens = _extract_trial_commands(QUICKSTART_DOC)
    input_arg = _flag_value(prepare_tokens, "--input")
    cost_arg = _flag_value(prepare_tokens, "--cost-config")
    assert _flag_value(prepare_tokens, "--output-dir").endswith("/foundry-output")
    assert _flag_value(verify_tokens, "--output-dir").endswith("/foundry-output")

    out_a = tmp_path / "trial-a" / "foundry-output"
    out_b = tmp_path / "trial-b" / "foundry-output"

    for out_dir in (out_a, out_b):
        prep = _run_cli(["prepare", "--input", input_arg, "--cost-config", cost_arg, "--output-dir", str(out_dir)])
        assert prep.returncode == 0, prep.stderr
        prep_receipt = json.loads(prep.stdout)
        assert prep_receipt["input"]["records"] == 8
        assert prep_receipt["views"]["canonical_records"]["records"] == 8
        assert prep_receipt["recipe"]["training_authorized"] is False
        assert prep_receipt["reproduction"]["host_paths_omitted"] is True
        assert prep_receipt["safety"]["publication_authorized"] is False

        ver = _run_cli(["verify", "--output-dir", str(out_dir)])
        assert ver.returncode == 0, ver.stderr
        ver_receipt = json.loads(ver.stdout)
        assert ver_receipt["status"] == "passed"
        assert ver_receipt["artifacts_checked"] == len(prep_receipt["reproduction"]["artifacts"])
        assert ver_receipt["training_performed"] is False
        assert ver_receipt["model_call_performed"] is False
        assert all(count == 0 for count in ver_receipt["learning_view_matched_rows"].values())

    canonical_rows = [
        json.loads(line)
        for line in (out_a / "canonical-records.jsonl").read_text(encoding="utf-8").splitlines()
        if line
    ]
    assert len(canonical_rows) == 8
    assert all(row["source"]["family"] == "project_fixture" for row in canonical_rows)
    assert _tree_bytes(out_a) == _tree_bytes(out_b)


def test_old_documented_example_paths_fail_with_fndy_e001(tmp_path: Path) -> None:
    """Missing legacy data/projects/open_model_data/examples paths fail with FNDY-E001."""
    out_dir = tmp_path / "old-paths" / "foundry-output"
    proc = _run_cli(
        [
            "prepare",
            "--input",
            str(OLD_EXAMPLE_INPUT),
            "--cost-config",
            str(OLD_EXAMPLE_COST),
            "--output-dir",
            str(out_dir),
        ]
    )
    assert proc.returncode == 2
    assert "FNDY-E001" in proc.stderr
    assert not out_dir.exists()
