"""Runner-venv preflight regression test for the #6876 campaign launcher.

Root cause covered: an atlas-runner job died with ``ModuleNotFoundError:
yaml`` mid-run, *after* systemd-run had already reported success -- the
launcher only checked that ``$REPO/.venv/bin/python`` existed, never that it
could import the driver's hard dependencies. The launcher must now fail
closed before systemd-run unless the resolved runner venv (``$REPO/.venv``
preferred, ``$CODE_ROOT/.venv`` fallback) can ``import yaml`` and
``import jsonschema``. If either import fails, the launcher points to the locked
Python setup in CONTRIBUTING.md.

The tests drive the real launcher against a temporary tree with a stub venv,
driver, data files and user manager. When the manager is unavailable, the
launcher refuses before starting a detached job.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from tests.helpers.restore_import_state import restore_import_state
from tests.test_lexicon_runner_memory_caps_config import _fake_systemd, _launcher_env

pytestmark = pytest.mark.reads_content

ROOT = Path(__file__).resolve().parents[1]
LOCAL_LAUNCHER = ROOT / "scripts" / "lexicon" / "runner" / "launch_reenrich_class_b.sh"

# Stub venv pythons: invoked by the preflight as `-c 'import yaml, jsonschema'`.
# The "broken" one fails exactly that probe (simulating a venv without the
# deps) and succeeds otherwise so the launcher's own resolution order is the
# only variable under test.
_STUB_OK = (
    "#!/bin/bash\n"
    "if [[ ${1:-} == -c && ${2:-} == *importlib.resources* ]]; then\n"
    "  echo /test-wheel/lu_machinery/lib/job_memory_scope.sh\n"
    "fi\nexit 0\n"
)
_STUB_BROKEN = '#!/bin/bash\nfor a in "$@"; do\n  if [[ "$a" == *"import yaml"* ]]; then exit 1; fi\ndone\nexit 0\n'


def _build_fixture(tmp_path: Path, *, repo_stub: str | None, code_stub: str | None = None) -> dict[str, str]:
    """Materialize the minimal tmp tree the launcher checks before its venv
    preflight: driver with --slugs-file, synced enrichment package, residual
    slugs, sources.db, and a work-dir manifest."""
    repo = tmp_path / "repo"
    work = tmp_path / "work"
    code = tmp_path / "code"

    driver = repo / "scripts" / "lexicon" / "reenrich_thin_manifest_entries.py"
    driver.parent.mkdir(parents=True)
    driver.write_text("# driver\n# supports --slugs-file\n", encoding="utf-8")

    pkg = code / "scripts" / "lexicon"
    pkg.mkdir(parents=True)
    (pkg / "enrich_manifest.py").write_text("# synced package\n", encoding="utf-8")

    fixture_data = repo / "data"
    fixture_data.mkdir(parents=True)
    (fixture_data / "sources.db").write_bytes(b"stub")
    kaikki = fixture_data / "lexicon" / "kaikki_uk_lookup.json"
    kaikki.parent.mkdir(parents=True)
    kaikki.write_text("{}\n", encoding="utf-8")

    work.mkdir(parents=True)
    (work / "class-b-no-en.json").write_text("[]\n", encoding="utf-8")
    (work / "manifest.json").write_text("{}\n", encoding="utf-8")

    def _write_venv(base: Path, stub: str) -> None:
        py = base / ".venv" / "bin" / "python"
        py.parent.mkdir(parents=True)
        py.write_text(stub, encoding="utf-8")
        py.chmod(0o755)

    if repo_stub is not None:
        _write_venv(repo, repo_stub)
    if code_stub is not None:
        _write_venv(code, code_stub)

    binaries, record = _fake_systemd(tmp_path)
    return {
        "PATH": f"{binaries}:/usr/bin:/bin",
        "TEST_SCOPE_ARGV": str(record),
        "ATLAS_RUN_ROOT": str(tmp_path),
        "ATLAS_REPO": str(repo),
        "ATLAS_RE_ENRICH_WORK_DIR": str(work),
        "ATLAS_RE_ENRICH_CODE_ROOT": str(code),
    }


def _run_launcher(env: dict[str, str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["bash", str(LOCAL_LAUNCHER)],
        capture_output=True,
        text=True,
        check=False,
        timeout=15,
        env=env,
    )


def test_fails_closed_when_venv_cannot_import_yaml_jsonschema(tmp_path: Path) -> None:
    env = _build_fixture(tmp_path, repo_stub=_STUB_BROKEN)
    proc = _run_launcher(env)
    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert "follow the locked Python setup in CONTRIBUTING.md (Installation, step 2)" in proc.stderr
    # One-line recipe naming the resolved interpreter, and no launch happened.
    assert ".venv/bin/python" in proc.stderr
    assert "pid=" not in proc.stdout


def test_fails_closed_when_no_runner_venv_exists(tmp_path: Path) -> None:
    env = _build_fixture(tmp_path, repo_stub=None)
    proc = _run_launcher(env)
    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert "runner venv interpreter not found" in proc.stderr
    assert "pid=" not in proc.stdout


def test_launches_when_repo_venv_imports_ok(tmp_path: Path) -> None:
    env = _build_fixture(tmp_path, repo_stub=_STUB_OK)
    proc = _run_launcher(env)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "pid=" in proc.stdout


def test_falls_back_to_code_root_venv(tmp_path: Path) -> None:
    """$REPO/.venv missing -> the work-dir ($CODE_ROOT) .venv is used."""
    env = _build_fixture(tmp_path, repo_stub=None, code_stub=_STUB_OK)
    proc = _run_launcher(env)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "pid=" in proc.stdout


def test_prefers_repo_venv_over_code_root_venv(tmp_path: Path) -> None:
    """A broken $REPO/.venv must NOT be skipped in favor of a healthy
    $CODE_ROOT/.venv -- preference order is part of the contract."""
    env = _build_fixture(tmp_path, repo_stub=_STUB_BROKEN, code_stub=_STUB_OK)
    proc = _run_launcher(env)
    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert "follow the locked Python setup in CONTRIBUTING.md (Installation, step 2)" in proc.stderr


def test_runner_python_override_wins(tmp_path: Path) -> None:
    env = _build_fixture(tmp_path, repo_stub=_STUB_BROKEN)
    override = tmp_path / "override" / ".venv" / "bin" / "python"
    override.parent.mkdir(parents=True)
    override.write_text(_STUB_OK, encoding="utf-8")
    override.chmod(0o755)
    env["ATLAS_RE_ENRICH_RUNNER_PYTHON"] = str(override)
    proc = _run_launcher(env)
    assert proc.returncode == 0, proc.stdout + proc.stderr


@pytest.mark.parametrize("launcher", ["launch_enrich.sh", "launch_reduce.sh", "launch_reenrich_class_b.sh"])
def test_detached_launcher_requests_pool_and_verifies_before_driver(tmp_path: Path, launcher: str) -> None:
    if launcher == "launch_reenrich_class_b.sh":
        env = _build_fixture(tmp_path, repo_stub=_STUB_OK)
        record = Path(env["TEST_SCOPE_ARGV"])
    else:
        binaries, record = _fake_systemd(tmp_path)
        env = _launcher_env(tmp_path, binaries)
    result = subprocess.run(
        ["bash", str(LOCAL_LAUNCHER.with_name(launcher))],
        env=env, capture_output=True, text=True, timeout=15, check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    argv = record.read_text().splitlines()
    assert "--slice=lu.slice" in argv
    assert "--property=MemorySwapMax=0" in argv
    entry_at = next(i for i, arg in enumerate(argv) if arg.endswith("/job_memory_scope.sh"))
    if launcher != "launch_reduce.sh":
        assert f"--setenv=LU_PRODUCT_ROOT={env['ATLAS_REPO']}" in argv
    assert argv[entry_at].endswith("/lu_machinery/lib/job_memory_scope.sh")
    assert argv[entry_at + 1:entry_at + 3] == [str(1792 * 1024**2), "--"]
    assert argv[entry_at + 3] in ("/usr/bin/nice", "/bin/bash")
    if launcher == "launch_reenrich_class_b.sh":
        # Execute the service command with a verifier that refuses before the
        # workload, the stage where WRAPPED has not redirected stderr yet.
        refusing_verifier = tmp_path / "refusing-verifier.sh"
        refusal = "JOB_SCOPE_REFUSED reason=limits-mismatch"
        refusing_verifier.write_text(f"#!/bin/bash\nprintf '%s\\n' '{refusal}' >&2\nexit 6\n")
        argv[entry_at] = str(refusing_verifier)
        command = argv[argv.index("/bin/bash"):]
        service = subprocess.run(command, env=env, capture_output=True, text=True, timeout=15, check=False)
        assert service.returncode == 6, service.stdout + service.stderr
        assert service.stderr == ""
        job_log = Path(env["ATLAS_RE_ENRICH_WORK_DIR"]) / "reenrich.log"
        assert refusal in job_log.read_text()


@pytest.mark.parametrize("launcher", ["launch_enrich.sh", "launch_reduce.sh", "launch_reenrich_class_b.sh"])
def test_unavailable_manager_starts_no_detached_fallback(tmp_path: Path, launcher: str) -> None:
    if launcher == "launch_reenrich_class_b.sh":
        env = _build_fixture(tmp_path, repo_stub=_STUB_OK)
        record = Path(env["TEST_SCOPE_ARGV"])
        binaries = Path(env["PATH"].split(os.pathsep)[0])
    else:
        binaries, record = _fake_systemd(tmp_path)
        env = _launcher_env(tmp_path, binaries)
    (binaries / "systemctl").write_text("#!/bin/bash\nexit 1\n")
    result = subprocess.run(
        ["bash", str(LOCAL_LAUNCHER.with_name(launcher))],
        env=env, capture_output=True, text=True, timeout=15, check=False,
    )
    assert result.returncode == 6, result.stdout + result.stderr
    assert "JOB_SCOPE_REFUSED" in result.stderr
    assert "pid=" not in result.stdout
    assert not record.exists()
    assert not list(tmp_path.rglob("*-driver.pid"))


def test_launcher_wrapped_command_has_pipefail() -> None:
    """#6876: WRAPPED must set pipefail so driver failures (e.g. circuit breaker 70)
    are not masked by tee exiting 0."""
    source = LOCAL_LAUNCHER.read_text(encoding="utf-8")
    assert 'WRAPPED="set -o pipefail;' in source


def test_source_query_goroh_translate_importable_without_bs4() -> None:
    """#6876: goroh_translate must be importable without bs4.

    Fastlane puts only the repo root on ``sys.path``, so the content trees
    ``wiki/`` and ``audit/`` shadow ``scripts.wiki`` / ``scripts.audit``. Stub
    a minimal ``wiki.slovnyk_me`` so this regression proves the no-bs4 contract
    without requiring those packages (or a scripts-on-path environment).
    """
    import sys
    import types

    with restore_import_state(
        "bs4",
        "wiki",
        "wiki.slovnyk_me",
        "scripts.rag.source_query",
        "rag.source_query",
    ):
        sys.modules["bs4"] = None  # type: ignore[assignment]

        slovnyk = types.ModuleType("wiki.slovnyk_me")
        slovnyk.SLOVNYK_ME_DICTS = {}
        slovnyk.resolve_dict_slug = lambda slug: slug
        wiki_pkg = types.ModuleType("wiki")
        wiki_pkg.slovnyk_me = slovnyk
        sys.modules["wiki"] = wiki_pkg
        sys.modules["wiki.slovnyk_me"] = slovnyk

        for key in ("scripts.rag.source_query", "rag.source_query"):
            sys.modules.pop(key, None)

        from scripts.rag.source_query import goroh_translate

        assert callable(goroh_translate)
