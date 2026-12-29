"""Integration and hermetic tests for services.sh operations and safety guards using a dynamic port."""

from __future__ import annotations

import errno
import os
import re
import select
import socket
import subprocess
import sys
import threading
import time
from importlib.resources import files as resource_files
from pathlib import Path

import pytest

from tests._host_path_guard import assert_no_host_facts, assert_no_host_paths
from tests.helpers.python import project_python, require_repo_venv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SERVICES_SH = PROJECT_ROOT / "services.sh"
# Service commands use the repository virtual environment in normal CI.  The
# explicit override lets a dispatch worktree use the shared project interpreter
# without creating a worktree-local virtual environment. Default to the
# interpreter running pytest so sparse worktrees without a local .venv still run.
VENV_PYTHON = Path(
    os.environ.get(
        "SERVICES_TEST_PYTHON",
        project_python(),
    )
)


@pytest.fixture(autouse=True)
def isolate_systemd_user_manager(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Never let lifecycle tests control the host's real user units."""
    fake = tmp_path / "systemctl-not-found"
    fake.write_text("#!/bin/sh\nif [ \"$1\" = --user ] && [ \"$2\" = show ]; then echo not-found; fi\n")
    fake.chmod(0o755)
    monkeypatch.setenv("SVC_SYSTEMCTL_BIN", str(fake))
    # These lifecycle tests exercise services.sh against an absent marker,
    # independent of the host's protected /etc configuration.
    fake_stat = tmp_path / "stat"
    fake_stat.write_text(
        "#!/bin/sh\n"
        "if [ \"$*\" = '-L -- /etc/learn-ukrainian/data-volume.uuid' ]; then\n"
        "  echo 'stat: cannot stat UUID file: No such file or directory' >&2\n"
        "  exit 1\n"
        "fi\n"
        "exec /usr/bin/stat \"$@\"\n",
        encoding="utf-8",
    )
    fake_stat.chmod(0o755)
    monkeypatch.setenv("PATH", f"{tmp_path}:{os.environ['PATH']}")

@pytest.fixture
def service_listener():
    """Keep the ephemeral port owned until its server inherits the socket."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        listener.bind(("127.0.0.1", 0))
        yield listener


def reap_process_on_exit(process: subprocess.Popen[object]) -> None:
    """Prevent a killed dummy listener staying a zombie during shell waits."""
    threading.Thread(target=process.wait, daemon=True).start()

@pytest.fixture
def temp_services_sh_real(tmp_path: Path, service_listener):
    """Create a copy of services.sh configured with a dynamic free port and the real API command."""
    port = service_listener.getsockname()[1]
    temp_script = tmp_path / f"services_test_real_{port}.sh"

    # Read and patch services.sh content
    content = SERVICES_SH.read_text(encoding="utf-8")
    content = content.replace("8765", str(port))

    temp_script.write_text(content, encoding="utf-8")
    temp_script.chmod(0o755)
    _copy_data_volume_guard(temp_script)

    yield temp_script, port

@pytest.fixture
def temp_services_sh(tmp_path: Path, service_listener):
    """Create a copy of services.sh configured with a dynamic free port and a hermetic sleep API command."""
    port = service_listener.getsockname()[1]
    temp_script = tmp_path / f"services_test_{port}.sh"

    # Read and patch services.sh content
    content = SERVICES_SH.read_text(encoding="utf-8")
    content = content.replace("8765", str(port))
    # This fixture exercises PID and log handling with a dummy command, not
    # the release builder. Keep that scope hermetic and fast.
    content = content.replace("API_LIVE_MODE=0", "API_LIVE_MODE=1")

    # Replace the real uvicorn start command with a python sleep command to avoid binding to real ports
    dummy_cmd = f'SVC_CMD[api]="{VENV_PYTHON} -c \\"import time; time.sleep(30)\\" lu_machinery.api.main:app --host 127.0.0.1 --port {port}"'
    content, replaced = re.subn(r"^SVC_CMD\[api\]=.*$", lambda _match: dummy_cmd, content, count=1, flags=re.M)
    assert replaced == 1, "services.sh has no SVC_CMD[api] line to replace"

    temp_script.write_text(content, encoding="utf-8")
    temp_script.chmod(0o755)
    _copy_data_volume_guard(temp_script)

    yield temp_script, port

@pytest.fixture
def mock_lsof_env(tmp_path):
    """Create mock lsof and launchd-supervisor commands for shell lifecycle tests."""
    shim_dir = tmp_path / "mock_bin"
    shim_dir.mkdir()
    lsof_script = shim_dir / "mock_lsof"
    mock_file = tmp_path / "lsof_mock_pids.txt"

    # Write the script. It filters PIDs to ensure they are still running.
    lsof_script.write_text(
        f"#!/bin/sh\n"
        f"if [ -f '{mock_file}' ]; then\n"
        f"  while read -r pid; do\n"
        f"    if [ -n \"$pid\" ] && kill -0 \"$pid\" 2>/dev/null; then\n"
        f"      echo \"$pid\"\n"
        f"    fi\n"
        f"  done < '{mock_file}'\n"
        f"fi\n",
        encoding="utf-8"
    )
    lsof_script.chmod(0o755)

    supervisor_capture = tmp_path / "supervisor_calls.txt"
    supervisor_script = shim_dir / "mock_api_supervisor"
    supervisor_script.write_text(
        f"#!/bin/sh\nprintf '%s\\n' \"$@\" >> '{supervisor_capture}'\n",
        encoding="utf-8",
    )
    supervisor_script.chmod(0o755)

    def _set_pids(pids: list[int]):
        mock_file.write_text("\n".join(str(p) for p in pids) + "\n", encoding="utf-8")

    def _clear_pids():
        if mock_file.exists():
            mock_file.unlink()

    env = os.environ.copy()
    env.pop("LU_SERVICES_SSH_HOST", None)
    if os.environ.get("MOCK_LSOF_EMPTY") == "1":
        env["SVC_LSOF_BIN"] = "/nonexistent/lsof"
    else:
        env["SVC_LSOF_BIN"] = str(lsof_script.resolve())
    env["SVC_API_SUPERVISOR_BIN"] = str(supervisor_script.resolve())
    env["SVC_API_SUPERVISOR_CAPTURE"] = str(supervisor_capture)

    return _set_pids, _clear_pids, env

def _patch_script_pids_dir(script_path: Path, pids_dir: Path) -> None:
    """Point a patched services.sh copy at an isolated pid directory."""
    content = script_path.read_text(encoding="utf-8")
    content = content.replace(
        'PIDS_DIR="$PROJECT_ROOT/.pids"',
        f'PIDS_DIR="{pids_dir}"',
    )
    script_path.write_text(content, encoding="utf-8")


def _copy_data_volume_guard(script_path: Path) -> None:
    """A copied services.sh needs the release guard its early preflight runs.

    services.sh asks its checkout's interpreter for the installed guard. The stand-in
    interpreter answers only that question with this patched copy; any other call
    fails as an absent interpreter would.
    """
    guard = script_path.parent / "scripts/storage/data_volume_guard.sh"
    guard.parent.mkdir(parents=True, exist_ok=True)
    guard.write_text(
        Path(str(resource_files("lu_machinery.storage").joinpath("data_volume_guard.sh"))).read_text(encoding="utf-8")
        .replace('source "$GUARD_DIR/../lib/project_interpreter.sh"',
                 f'source "{resource_files("lu_machinery.lib").joinpath("project_interpreter.sh")}"')
        .replace('REPO_ROOT="$(project_product_root_resolve)"',
                 f'REPO_ROOT="$(project_product_root_resolve "{script_path.parent}")"'),
        encoding="utf-8",
    )
    interpreter = script_path.parent / ".venv/bin/python"
    interpreter.parent.mkdir(parents=True, exist_ok=True)
    interpreter.write_text(
        f"#!/bin/sh\ncase \"$*\" in *storage/data_volume_guard.sh*) printf '%s\\n' '{guard}' ;; *) exit 127 ;; esac\n",
        encoding="utf-8",
    )
    interpreter.chmod(0o755)


def _copy_services_sh(root: Path) -> Path:
    """Run services.sh from ``root`` so its self-derived PROJECT_ROOT (and the
    .pids/logs dirs it creates) stay off the real checkout."""
    script_path = root / "services.sh"
    script_path.write_text(SERVICES_SH.read_text(encoding="utf-8"), encoding="utf-8")
    script_path.chmod(0o755)
    _copy_data_volume_guard(script_path)
    return script_path


def test_pid_reconciliation(temp_services_sh, mock_lsof_env, tmp_path):
    """Test stale pid file / listener interactions hermetically."""
    script_path, port = temp_services_sh
    pids_dir = tmp_path / "pids"
    pids_dir.mkdir()
    _patch_script_pids_dir(script_path, pids_dir)
    set_pids, clear_pids, env = mock_lsof_env
    env["LU_SERVICES_ROLE"] = "local"
    api_pid_file = pids_dir / "api.pid"

    # Start a dummy sleep process to act as the listener process.
    proc = subprocess.Popen([
        str(VENV_PYTHON), "-c", "import time; time.sleep(30)",
        "lu_machinery.api.main:app", "--host", "127.0.0.1", "--port", str(port)
    ])
    reap_process_on_exit(proc)
    try:
        # Scenario A: pid-file vs listener mismatch -> 'pid file mismatch' warning + rewrite
        # Write a stale PID to the pid file
        api_pid_file.write_text("999999\n", encoding="utf-8")

        # Configure lsof shim to report our dummy process pid
        set_pids([proc.pid])

        # Run status api
        res = subprocess.run(
            [str(script_path), "status", "api"],
            capture_output=True,
            text=True,
            cwd=str(PROJECT_ROOT),
            env=env, timeout=30
        )

        assert "WARNING: pid file mismatch" in res.stderr, (
            f"mismatch check failed. returncode={res.returncode}\n"
            f"stdout:\n{res.stdout}\nstderr:\n{res.stderr}"
        )
        assert "WARNING" not in res.stdout
        assert res.stdout.find("SERVICE") != -1
        assert api_pid_file.exists()
        reconciled_pid = api_pid_file.read_text(encoding="utf-8").strip()
        assert reconciled_pid == str(proc.pid)

        # Stop service with stop cmd
        res_stop = subprocess.run(
            [str(script_path), "stop", "api"],
            capture_output=True,
            text=True,
            cwd=str(PROJECT_ROOT),
            env=env, timeout=30
        )
        assert res_stop.returncode == 0, f"stop failed. returncode={res_stop.returncode}\nstdout:\n{res_stop.stdout}\nstderr:\n{res_stop.stderr}"
        proc.wait(timeout=5)
        assert proc.returncode is not None

    finally:
        if proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=5)

    # Scenario B: stale pid file + NO listener -> the removal path CI observed
    api_pid_file.write_text("999999\n", encoding="utf-8")
    clear_pids()  # lsof shim returns nothing

    res = subprocess.run(
        [str(script_path), "status", "api"],
        capture_output=True,
        text=True,
        cwd=str(PROJECT_ROOT),
        env=env, timeout=30
    )
    assert "removing stale pid file" in res.stderr or "removing stale pid file" in res.stdout, f"stale pid check failed. returncode={res.returncode}\nstdout:\n{res.stdout}\nstderr:\n{res.stderr}"
    assert not api_pid_file.exists()

def test_api_start_delegates_recovery_to_launchd(temp_services_sh, mock_lsof_env):
    """API start delegates restart/backoff to launchd instead of a shell timer."""
    script_path, _port = temp_services_sh
    _, _, env = mock_lsof_env
    res = subprocess.run(
        [str(script_path), "start", "api"],
        capture_output=True,
        text=True,
        cwd=str(PROJECT_ROOT),
        env=env, timeout=30
    )

    assert res.returncode == 0, res.stderr
    assert "launchd supervised" in res.stdout
    calls = Path(env["SVC_API_SUPERVISOR_CAPTURE"]).read_text(encoding="utf-8").splitlines()
    assert calls[:3] == ["start", "--repo-root", str(script_path.parent)]


def test_live_fallback_is_passed_to_launchd_with_a_loud_warning(temp_services_sh_real, mock_lsof_env):
    """``--live`` remains an explicit, visible escape hatch for API recovery."""
    require_repo_venv()
    script_path, _port = temp_services_sh_real
    _, _, env = mock_lsof_env
    result = subprocess.run(
        [str(script_path), "start", "api", "--live", "--force"],
        capture_output=True,
        text=True,
        cwd=str(PROJECT_ROOT),
        env=env, timeout=30,
    )
    assert result.returncode == 0, result.stderr
    assert "WARNING: API live mode enabled" in result.stderr
    calls = Path(env["SVC_API_SUPERVISOR_CAPTURE"]).read_text(encoding="utf-8").splitlines()
    assert calls == ["start", "--repo-root", str(script_path.parent), "--live"]

def test_stop_disables_supervision_before_killing_api_listener(temp_services_sh, mock_lsof_env):
    """A deliberate stop asks launchd to disable before touching the listener."""
    script_path, port = temp_services_sh
    set_pids, _, env = mock_lsof_env
    pids_dir = script_path.parent / ".pids"
    pids_dir.mkdir(parents=True, exist_ok=True)
    api_pid_file = pids_dir / "api.pid"

    # Start a dummy sleep process
    proc = subprocess.Popen([
        str(VENV_PYTHON), "-c", "import time; time.sleep(30)",
        "lu_machinery.api.main:app", "--host", "127.0.0.1", "--port", str(port)
    ])
    reap_process_on_exit(proc)

    try:
        # Write the actual listener PID to the pid file to simulate a running state
        api_pid_file.write_text(f"{proc.pid}\n", encoding="utf-8")

        # Configure lsof shim to report our dummy process pid
        set_pids([proc.pid])

        res_stop = subprocess.run(
            [str(script_path), "stop", "api"],
            capture_output=True,
            text=True,
            cwd=str(PROJECT_ROOT),
            env=env, timeout=30
        )
        assert res_stop.returncode == 0, f"stop failed. returncode={res_stop.returncode}\nstdout:\n{res_stop.stdout}\nstderr:\n{res_stop.stderr}"
        assert Path(env["SVC_API_SUPERVISOR_CAPTURE"]).read_text(encoding="utf-8").splitlines() == ["stop"]

    finally:
        if proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=5)
        # Clean up any started background processes from the start command
        subprocess.run([str(script_path), "stop", "api"], capture_output=True, cwd=str(PROJECT_ROOT), env=env, timeout=30)


def _extract_bash_function(source: str, name: str) -> str:
    """Return a top-level ``name() { ... }`` block from ``services.sh``."""
    start = source.find(f"{name}() {{")
    if start < 0:
        raise AssertionError(f"function {name}() not found in services.sh")
    depth = 0
    for index in range(start, len(source)):
        char = source[index]
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return source[start : index + 1]
    raise AssertionError(f"unclosed function {name}() in services.sh")


def test_astro_match_accepts_bin_astro_dev() -> None:
    """Astro identity must match the live ``node …/.bin/astro dev`` argv."""
    source = SERVICES_SH.read_text(encoding="utf-8")
    match_line = next(
        line for line in source.splitlines() if line.startswith("SVC_MATCH[astro]=")
    )
    assert ".bin/astro dev" in match_line

    helper = "\n".join(
        [
            "declare -A SVC_MATCH",
            match_line,
            _extract_bash_function(source, "_cmdline_for_pid"),
            _extract_bash_function(source, "_pid_matches_service"),
            # Inject the observed live listener argv; skip real /proc and ps.
            '_cmdline_for_pid() { printf "%s\\n" "$FAKE_CMDLINE"; }',
            'FAKE_CMDLINE="node /repo/site/node_modules/.bin/astro dev --host 127.0.0.1 --port 4321 --force"',
            "if _pid_matches_service astro 1; then echo MATCH_BIN; else echo MISS_BIN; fi",
            'FAKE_CMDLINE="node /repo/site/node_modules/astro/astro.mjs dev --host 127.0.0.1 --port 4321"',
            "if _pid_matches_service astro 1; then echo MATCH_MJS; else echo MISS_MJS; fi",
            'FAKE_CMDLINE="node /repo/site/node_modules/.bin/vite --port 4321"',
            "if _pid_matches_service astro 1; then echo MATCH_FOREIGN; else echo MISS_FOREIGN; fi",
        ]
    )
    result = subprocess.run(
        ["bash", "-c", helper],
        capture_output=True,
        text=True,
        cwd=str(PROJECT_ROOT),
        timeout=30,
    )
    assert result.returncode == 0, result.stderr
    assert "MATCH_BIN" in result.stdout
    assert "MATCH_MJS" in result.stdout
    assert "MISS_FOREIGN" in result.stdout


def test_work_status_reports_typed_missing_checkout(tmp_path, mock_lsof_env) -> None:
    """A missing private sibling is explicit and does not crash public status."""
    _, _, env = mock_lsof_env
    env["LEARN_UKRAINIAN_INFRA_PRIVATE_ROOT"] = str(tmp_path / "missing-private")
    script_path = _copy_services_sh(tmp_path)
    result = subprocess.run(
        [str(script_path), "status", "work"],
        capture_output=True,
        text=True,
        cwd=str(tmp_path),
        env=env,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr
    assert "work" in result.stdout
    assert "unavailable" in result.stdout
    assert "private_checkout_missing" in result.stdout
    assert "sources" not in result.stdout


@pytest.mark.parametrize(
    ("create_venv", "create_module", "reason"),
    [
        (False, False, "private_venv_missing"),
        (True, False, "private_module_missing"),
    ],
)
def test_work_status_reports_other_typed_prerequisite_failures(
    tmp_path, mock_lsof_env, create_venv: bool, create_module: bool, reason: str
) -> None:
    """Every private prerequisite failure has a stable operator-facing type."""
    _, _, env = mock_lsof_env
    private_root = tmp_path / "private"
    (private_root / ".git").mkdir(parents=True)
    if create_venv:
        (private_root / ".venv" / "bin").mkdir(parents=True)
        (private_root / ".venv" / "bin" / "python").symlink_to(VENV_PYTHON)
    if create_module:
        (private_root / "work_projection").mkdir()
    env["LEARN_UKRAINIAN_INFRA_PRIVATE_ROOT"] = str(private_root)

    checkout_root = tmp_path / "checkout"
    checkout_root.mkdir()
    script_path = _copy_services_sh(checkout_root)
    result = subprocess.run(
        [str(script_path), "status", "work"],
        capture_output=True,
        text=True,
        cwd=str(checkout_root),
        env=env,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr
    assert "unavailable" in result.stdout
    assert reason in result.stdout


def test_work_status_rejects_foreign_health_listener(tmp_path, mock_lsof_env) -> None:
    """A foreign 8769 owner is blocked even if it could answer the health path."""
    set_pids, _, env = mock_lsof_env
    private_root = tmp_path / "private"
    (private_root / ".git").mkdir(parents=True)
    (private_root / ".venv" / "bin").mkdir(parents=True)
    (private_root / "work_projection").mkdir()
    (private_root / ".venv" / "bin" / "python").symlink_to(VENV_PYTHON)
    env["LEARN_UKRAINIAN_INFRA_PRIVATE_ROOT"] = str(private_root)

    checkout_root = tmp_path / "checkout"
    checkout_root.mkdir()
    script_path = _copy_services_sh(checkout_root)

    proc = subprocess.Popen([str(VENV_PYTHON), "-c", "import time; time.sleep(30)"])
    reap_process_on_exit(proc)
    set_pids([proc.pid])
    try:
        result = subprocess.run(
            [str(script_path), "status", "work"],
            capture_output=True,
            text=True,
            cwd=str(checkout_root),
            env=env,
            timeout=30,
        )
        assert result.returncode == 0, result.stderr
        assert "blocked" in result.stdout
        assert "foreign_listener" in result.stdout
        assert "running" not in result.stdout
        assert "tunneled" not in result.stdout
    finally:
        proc.terminate()
        proc.wait(timeout=5)


def test_work_status_reports_ssh_tunnel_when_health_ok(tmp_path, mock_lsof_env) -> None:
    """An SSH LocalForward owner is tunneled, not a foreign blocker, when health is 2xx."""
    set_pids, _, env = mock_lsof_env
    private_root = tmp_path / "private"
    (private_root / ".git").mkdir(parents=True)
    (private_root / ".venv" / "bin").mkdir(parents=True)
    (private_root / "work_projection").mkdir()
    (private_root / ".venv" / "bin" / "python").symlink_to(VENV_PYTHON)
    env["LEARN_UKRAINIAN_INFRA_PRIVATE_ROOT"] = str(private_root)

    health = subprocess.Popen(
        [
            sys.executable,
            "-c",
            (
                "from http.server import BaseHTTPRequestHandler, HTTPServer\n"
                "class H(BaseHTTPRequestHandler):\n"
                "    def do_GET(self):\n"
                "        body = b'ok'\n"
                "        self.send_response(200)\n"
                "        self.send_header('Content-Type', 'text/plain')\n"
                "        self.send_header('Content-Length', str(len(body)))\n"
                "        self.end_headers()\n"
                "        self.wfile.write(body)\n"
                "    def log_message(self, *args):\n"
                "        return\n"
                "server = HTTPServer(('127.0.0.1', 0), H)\n"
                "print(server.server_address[1], flush=True)\n"
                "server.serve_forever()\n"
            ),
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    reap_process_on_exit(health)
    tunnel = None
    try:
        assert select.select([health.stdout], [], [], 5)[0], "Health server readiness timed out"
        ready = health.stdout.readline().strip()
        if not ready:
            _, errors = health.communicate(timeout=5)
            pytest.fail(f"Health server exited before readiness: {errors}")
        port = int(ready)
        assert health.poll() is None, "Health server exited after binding"
        script_path = tmp_path / "services.sh"
        script_path.write_text(
            SERVICES_SH.read_text(encoding="utf-8").replace("8769", str(port)),
            encoding="utf-8",
        )
        script_path.chmod(0o755)
        _copy_data_volume_guard(script_path)

        ssh_shim = tmp_path / "ssh"
        ssh_shim.write_text("#!/bin/sh\nwhile true; do sleep 30; done\n", encoding="utf-8")
        ssh_shim.chmod(0o755)
        tunnel = subprocess.Popen([str(ssh_shim), "-N", "job-tunnel"])
        reap_process_on_exit(tunnel)
        set_pids([tunnel.pid])
        result = subprocess.run(
            ["bash", str(script_path), "status", "work"],
            capture_output=True,
            text=True,
            cwd=str(PROJECT_ROOT),
            env=env,
            timeout=30,
        )
        assert result.returncode == 0, result.stderr
        assert "tunneled" in result.stdout
        assert "ssh_tunnel" in result.stdout
        assert "blocked" not in result.stdout
        assert "foreign_listener" not in result.stdout
    finally:
        if tunnel is not None:
            tunnel.terminate()
        health.terminate()
        try:
            if tunnel is not None:
                tunnel.wait(timeout=5)
        finally:
            try:
                health.wait(timeout=5)
            finally:
                health.stdout.close()
                health.stderr.close()


def test_work_lifecycle_uses_sibling_checkout_and_fixed_loopback(tmp_path, service_listener) -> None:
    """Start/status/stop owns the adapter without a manual private-repo command."""
    port = service_listener.getsockname()[1]
    script_path = tmp_path / "services.sh"
    script_path.write_text(
        SERVICES_SH.read_text(encoding="utf-8").replace("8769", str(port)),
        encoding="utf-8",
    )
    script_path.chmod(0o755)

    _copy_data_volume_guard(script_path)

    private_root = tmp_path / "private"
    (private_root / ".git").mkdir(parents=True)
    (private_root / ".venv" / "bin").mkdir(parents=True)
    module = private_root / "work_projection"
    module.mkdir()
    (private_root / ".venv" / "bin" / "python").symlink_to(VENV_PYTHON)
    (module / "__init__.py").write_text("", encoding="utf-8")
    (module / "__main__.py").write_text(
        """from http.server import BaseHTTPRequestHandler, HTTPServer
import os
import socket

with open(os.environ["WORK_FAKE_PID_FILE"], "w", encoding="utf-8") as pid_file:
    pid_file.write(str(os.getpid()))

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/v1/health":
            self.send_response(404)
            self.end_headers()
            return
        body = b'{"status":"ok"}'
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def log_message(self, *_args):
        return

server = HTTPServer(("127.0.0.1", 0), Handler, bind_and_activate=False)
server.socket.close()
server.socket = socket.fromfd(int(os.environ["WORK_TEST_FD"]), socket.AF_INET, socket.SOCK_STREAM)
server.server_address = server.socket.getsockname()
server.server_activate()
server.serve_forever()
""",
        encoding="utf-8",
    )

    env = os.environ.copy()
    fake_pid_file = tmp_path / "work.pid"
    mock_lsof = tmp_path / "mock_lsof"
    mock_lsof.write_text(
        "#!/bin/sh\n"
        f"if [ -f '{fake_pid_file}' ]; then\n"
        f"  pid=$(cat '{fake_pid_file}')\n"
        "  if kill -0 \"$pid\" 2>/dev/null; then echo \"$pid\"; fi\n"
        "fi\n",
        encoding="utf-8",
    )
    mock_lsof.chmod(0o755)
    env["LEARN_UKRAINIAN_INFRA_PRIVATE_ROOT"] = str(private_root)
    env["WORK_TEST_FD"] = str(service_listener.fileno())
    env["WORK_FAKE_PID_FILE"] = str(fake_pid_file)
    env["SVC_LSOF_BIN"] = str(mock_lsof)
    start = subprocess.run(
        [str(script_path), "start", "work"],
        capture_output=True,
        text=True,
        cwd=str(tmp_path),
        env=env,
        pass_fds=(service_listener.fileno(),),
        timeout=30,
    )
    service_listener.close()
    try:
        assert start.returncode == 0, f"{start.stdout}\n{start.stderr}"
        status = None
        for _ in range(40):
            status = subprocess.run(
                [str(script_path), "status", "work"],
                capture_output=True,
                text=True,
                cwd=str(tmp_path),
                env=env,
                timeout=30,
            )
            if "running" in status.stdout:
                break
            time.sleep(0.1)
        assert status is not None
        assert status.returncode == 0, status.stderr
        assert "running" in status.stdout
        assert f"127.0.0.1:{port}" in status.stdout
        assert str(private_root / "logs" / "work-projection.log") in start.stdout
    finally:
        stop = subprocess.run(
            [str(script_path), "stop", "work"],
            capture_output=True,
            text=True,
            cwd=str(tmp_path),
            env=env,
            timeout=30,
        )
        assert stop.returncode == 0, f"{stop.stdout}\n{stop.stderr}"
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.settimeout(1)
        assert probe.connect_ex(("127.0.0.1", port)) != 0


def _supervisor_was_not_called(env: dict[str, str]) -> bool:
    """Local API start writes this file; missing/empty means no local spawn."""
    path = Path(env["SVC_API_SUPERVISOR_CAPTURE"])
    if not path.exists():
        return True
    return path.read_text(encoding="utf-8") == ""


def _ssh_recorder(tmp_path: Path, exit_code: int = 0) -> tuple[Path, Path]:
    """Return (shim_dir, capture_file) for a PATH-first ``ssh`` recorder."""
    capture = tmp_path / "ssh_args.txt"
    shim_dir = tmp_path / "ssh_bin"
    shim_dir.mkdir()
    ssh = shim_dir / "ssh"
    ssh.write_text(
        f"#!/bin/sh\nprintf '%s\\n' \"$@\" >> '{capture}'\nexit {exit_code}\n",
        encoding="utf-8",
    )
    ssh.chmod(0o755)
    return shim_dir, capture


def _start_named_ssh_process(tmp_path: Path) -> subprocess.Popen[object]:
    """Spawn a process whose argv looks like ``…/ssh -N …`` for tunnel detection."""
    tunnel_dir = tmp_path / "tunnel_proc"
    tunnel_dir.mkdir()
    tunnel_ssh = tunnel_dir / "ssh"
    tunnel_ssh.write_text("#!/bin/sh\nwhile true; do sleep 30; done\n", encoding="utf-8")
    tunnel_ssh.chmod(0o755)
    proc = subprocess.Popen([str(tunnel_ssh), "-N", "writer-tunnel"])
    reap_process_on_exit(proc)
    return proc


def test_is_ssh_tunnel_pid_detects_ssh_and_rejects_non_ssh(tmp_path) -> None:
    """``_is_ssh_tunnel_pid`` matches ssh comm/argv and rejects other owners."""
    source = SERVICES_SH.read_text(encoding="utf-8")
    tunnel = _start_named_ssh_process(tmp_path)
    non_ssh = subprocess.Popen([str(VENV_PYTHON), "-c", "import time; time.sleep(30)"])
    reap_process_on_exit(non_ssh)
    helper = "\n".join(
        [
            _extract_bash_function(source, "_cmdline_for_pid"),
            _extract_bash_function(source, "_is_ssh_tunnel_pid"),
            f"if _is_ssh_tunnel_pid {tunnel.pid}; then echo SSH_TUNNEL; else echo NOT_SSH; fi",
            f"if _is_ssh_tunnel_pid {non_ssh.pid}; then echo NON_SSH_MATCH; else echo NON_SSH_OK; fi",
        ]
    )
    try:
        result = subprocess.run(
            ["bash", "-c", helper],
            capture_output=True,
            text=True,
            cwd=str(PROJECT_ROOT),
            timeout=30,
        )
        assert result.returncode == 0, result.stderr
        assert "SSH_TUNNEL" in result.stdout
        assert "NON_SSH_OK" in result.stdout
        assert "NON_SSH_MATCH" not in result.stdout
    finally:
        tunnel.terminate()
        non_ssh.terminate()
        tunnel.wait(timeout=5)
        non_ssh.wait(timeout=5)


def test_delegate_rejects_injection_payload(
    temp_services_sh, mock_lsof_env, tmp_path
) -> None:
    """Shell metacharacters in service args must never reach the ssh delegate."""
    script_path, _port = temp_services_sh
    _, _, env = mock_lsof_env
    shim_dir, capture = _ssh_recorder(tmp_path)
    env["PATH"] = f"{shim_dir}{os.pathsep}{env.get('PATH', os.defpath)}"
    env["LU_SERVICES_SSH_HOST"] = "fakehost"

    payload = "api;touch /srv/ssh_inject_test/PWNED"
    result = subprocess.run(
        [str(script_path), "start", payload],
        capture_output=True,
        text=True,
        cwd=str(PROJECT_ROOT),
        env=env,
        timeout=30,
    )
    combined = f"{result.stdout}\n{result.stderr}"
    assert "Unknown service" in combined, combined
    assert result.returncode != 0
    assert not capture.exists() or capture.read_text(encoding="utf-8") == ""


def test_should_delegate_remote_env_or_tunnel() -> None:
    """Delegation triggers on LU_SERVICES_SSH_HOST or an ssh-owned port, not the default alias."""
    source = SERVICES_SH.read_text(encoding="utf-8")
    helper = "\n".join(
        [
            "declare -A SVC_CMD",
            "SVC_CMD[api]=dummy",
            _extract_bash_function(source, "_requested_has_ssh_tunnel"),
            _extract_bash_function(source, "_should_delegate_remote"),
            "_ssh_tunnel_port_pid() { return 1; }",
            "unset LU_SERVICES_SSH_HOST",
            "if _should_delegate_remote api; then echo TRIGGER; else echo LOCAL; fi",
            "LU_SERVICES_SSH_HOST=writer-host",
            "if _should_delegate_remote api; then echo ENV; else echo NOENV; fi",
            "unset LU_SERVICES_SSH_HOST",
            "_ssh_tunnel_port_pid() { return 0; }",
            "if _should_delegate_remote api; then echo TUNNEL; else echo NOTUNNEL; fi",
        ]
    )
    result = subprocess.run(
        ["bash", "-c", helper],
        capture_output=True,
        text=True,
        cwd=str(PROJECT_ROOT),
        timeout=30,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.split() == ["LOCAL", "ENV", "TUNNEL"]


def test_abort_if_ssh_owned_port_refuses_spawn() -> None:
    """Local spawn must refuse an ssh LocalForward owner with a fix/restart hint."""
    source = SERVICES_SH.read_text(encoding="utf-8")
    helper = "\n".join(
        [
            _extract_bash_function(source, "_abort_if_ssh_owned_port"),
            '_port_owner_label() { printf "127.0.0.1:8765"; }',
            "_ssh_tunnel_port_pid() { return 1; }",
            "if _abort_if_ssh_owned_port api; then echo ALLOW; else echo REFUSE; fi",
            "_ssh_tunnel_port_pid() { return 0; }",
            "if _abort_if_ssh_owned_port api; then echo ALLOW2; else echo REFUSE2; fi",
        ]
    )
    result = subprocess.run(
        ["bash", "-c", helper],
        capture_output=True,
        text=True,
        cwd=str(PROJECT_ROOT),
        timeout=30,
    )
    assert result.returncode == 0, result.stderr
    assert "ALLOW" in result.stdout
    assert "REFUSE2" in result.stdout
    assert "owned by an ssh LocalForward" in result.stderr
    assert "fix api" in result.stderr
    assert "restart api" in result.stderr


def test_start_delegates_when_ssh_host_set(temp_services_sh, mock_lsof_env, tmp_path) -> None:
    """An explicit LU_SERVICES_SSH_HOST must ssh to remote services.sh and not spawn locally."""
    script_path, _port = temp_services_sh
    _, _, env = mock_lsof_env
    shim_dir, capture = _ssh_recorder(tmp_path)
    env["PATH"] = f"{shim_dir}{os.pathsep}{env.get('PATH', os.defpath)}"
    env["LU_SERVICES_SSH_HOST"] = "writer-host"
    env["LU_SERVICES_REMOTE_ROOT"] = "/srv/writer/learn-ukrainian"

    result = subprocess.run(
        [str(script_path), "start", "api"],
        capture_output=True,
        text=True,
        cwd=str(PROJECT_ROOT),
        env=env,
        timeout=30,
    )
    assert result.returncode == 0, f"{result.stdout}\n{result.stderr}"
    args = capture.read_text(encoding="utf-8")
    assert "BatchMode=yes" in args
    assert "writer-host" in args
    assert "/srv/writer/learn-ukrainian" in args
    assert "./services.sh start api" in args
    assert "Delegating start api" in result.stdout
    assert _supervisor_was_not_called(env)


def test_start_delegates_when_ssh_owns_port(temp_services_sh, mock_lsof_env, tmp_path) -> None:
    """An ssh LocalForward listener plus explicit host overrides delegates start."""
    script_path, _port = temp_services_sh
    set_pids, _, env = mock_lsof_env
    shim_dir, capture = _ssh_recorder(tmp_path)
    env["PATH"] = f"{shim_dir}{os.pathsep}{env.get('PATH', os.defpath)}"
    env.pop("LU_SERVICES_SSH_HOST", None)
    env["LU_SERVICES_SSH_HOST"] = "writer-host"
    env["LU_SERVICES_REMOTE_ROOT"] = "/srv/writer/learn-ukrainian"

    tunnel = _start_named_ssh_process(tmp_path)
    set_pids([tunnel.pid])
    try:
        result = subprocess.run(
            [str(script_path), "start", "api"],
            capture_output=True,
            text=True,
            cwd=str(PROJECT_ROOT),
            env=env,
            timeout=30,
        )
        assert result.returncode == 0, f"{result.stdout}\n{result.stderr}"
        args = capture.read_text(encoding="utf-8")
        assert "BatchMode=yes" in args
        assert "writer-host" in args
        assert "./services.sh start api" in args
        assert _supervisor_was_not_called(env)
    finally:
        tunnel.terminate()
        tunnel.wait(timeout=5)


def test_start_tunnel_without_host_fails_closed(temp_services_sh, mock_lsof_env, tmp_path) -> None:
    """A detected tunnel without LU_SERVICES_SSH_HOST refuses instead of guessing an alias."""
    script_path, _port = temp_services_sh
    set_pids, _, env = mock_lsof_env
    shim_dir, capture = _ssh_recorder(tmp_path)
    env["PATH"] = f"{shim_dir}{os.pathsep}{env.get('PATH', os.defpath)}"
    env.pop("LU_SERVICES_SSH_HOST", None)
    env.pop("LU_SERVICES_REMOTE_ROOT", None)

    tunnel = _start_named_ssh_process(tmp_path)
    set_pids([tunnel.pid])
    try:
        result = subprocess.run(
            [str(script_path), "start", "api"],
            capture_output=True,
            text=True,
            cwd=str(PROJECT_ROOT),
            env=env,
            timeout=30,
        )
        assert result.returncode != 0, f"{result.stdout}\n{result.stderr}"
        combined = f"{result.stdout}\n{result.stderr}"
        assert "LU_SERVICES_SSH_HOST" in combined, combined
        assert "no public defaults" in combined, combined
        assert not capture.exists() or capture.read_text(encoding="utf-8") == ""
        assert _supervisor_was_not_called(env)
    finally:
        tunnel.terminate()
        tunnel.wait(timeout=5)


def test_no_public_ssh_host_or_remote_root_defaults() -> None:
    """The public script must not bake any SSH Host alias or remote-root path."""
    source = SERVICES_SH.read_text(encoding="utf-8")
    assert "LU_SERVICES_SSH_HOST" in source
    assert "LU_SERVICES_REMOTE_ROOT" in source
    assert_no_host_facts(source, SERVICES_SH.name)
    assert_no_host_paths(source)


def test_failed_remote_delegate_does_not_spawn_local(
    temp_services_sh, mock_lsof_env, tmp_path
) -> None:
    """A failed ssh delegate must not fall through to local uvicorn/launchd."""
    script_path, _port = temp_services_sh
    _, _, env = mock_lsof_env
    shim_dir, _capture = _ssh_recorder(tmp_path, exit_code=1)
    env["PATH"] = f"{shim_dir}{os.pathsep}{env.get('PATH', os.defpath)}"
    env["LU_SERVICES_SSH_HOST"] = "writer-host"
    env["LU_SERVICES_REMOTE_ROOT"] = "/srv/writer/learn-ukrainian"

    result = subprocess.run(
        [str(script_path), "start", "api"],
        capture_output=True,
        text=True,
        cwd=str(PROJECT_ROOT),
        env=env,
        timeout=30,
    )
    assert result.returncode != 0
    assert _supervisor_was_not_called(env)


def test_fix_prints_ok_when_healthy(temp_services_sh, mock_lsof_env) -> None:
    """Healthy services print ok and do not restart."""
    script_path, reserved_port = temp_services_sh
    _, _, env = mock_lsof_env
    env.pop("LU_SERVICES_SSH_HOST", None)

    health = subprocess.Popen(
        [
            sys.executable,
            "-c",
            (
                "from http.server import BaseHTTPRequestHandler, HTTPServer\n"
                "class H(BaseHTTPRequestHandler):\n"
                "    def do_GET(self):\n"
                "        body = b'ok'\n"
                "        self.send_response(200)\n"
                "        self.send_header('Content-Type', 'text/plain')\n"
                "        self.send_header('Content-Length', str(len(body)))\n"
                "        self.end_headers()\n"
                "        self.wfile.write(body)\n"
                "    def log_message(self, *args):\n"
                "        return\n"
                "server = HTTPServer(('127.0.0.1', 0), H)\n"
                "print(server.server_address[1], flush=True)\n"
                "server.serve_forever()\n"
            ),
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    reap_process_on_exit(health)
    try:
        assert select.select([health.stdout], [], [], 5)[0], "Health server readiness timed out"
        ready = health.stdout.readline().strip()
        if not ready:
            _, errors = health.communicate(timeout=5)
            pytest.fail(f"Health server exited before readiness: {errors}")
        port = int(ready)
        script_path.write_text(
            script_path.read_text(encoding="utf-8").replace(str(reserved_port), str(port)),
            encoding="utf-8",
        )
        result = subprocess.run(
            [str(script_path), "fix", "api"],
            capture_output=True,
            text=True,
            cwd=str(PROJECT_ROOT),
            env=env,
            timeout=30,
        )
        assert result.returncode == 0, f"{result.stdout}\n{result.stderr}"
        assert "api ok" in result.stdout
        assert _supervisor_was_not_called(env)
    finally:
        health.terminate()
        health.wait(timeout=5)
        health.stdout.close()
        health.stderr.close()


def test_fix_unhealthy_ssh_tunnel_delegates_restart(
    temp_services_sh, mock_lsof_env, tmp_path
) -> None:
    """Unhealthy tunneled ports remote-restart; they must not spawn local listeners."""
    script_path, _port = temp_services_sh
    set_pids, _, env = mock_lsof_env
    shim_dir, capture = _ssh_recorder(tmp_path)
    env["PATH"] = f"{shim_dir}{os.pathsep}{env.get('PATH', os.defpath)}"
    env.pop("LU_SERVICES_SSH_HOST", None)
    env["LU_SERVICES_SSH_HOST"] = "writer-host"
    env["LU_SERVICES_REMOTE_ROOT"] = "/srv/writer/learn-ukrainian"

    tunnel = _start_named_ssh_process(tmp_path)
    set_pids([tunnel.pid])
    try:
        result = subprocess.run(
            [str(script_path), "fix", "api"],
            capture_output=True,
            text=True,
            cwd=str(PROJECT_ROOT),
            env=env,
            timeout=30,
        )
        # Remote restart is recorded; local health stays down without a real writer.
        args = capture.read_text(encoding="utf-8")
        assert "BatchMode=yes" in args
        assert "./services.sh restart api" in args
        assert _supervisor_was_not_called(env)
        assert "not starting or stopping local processes" in result.stdout
    finally:
        tunnel.terminate()
        tunnel.wait(timeout=5)


def _notebook_env(tmp_path: Path, mock_lsof_env, role: str) -> tuple[dict[str, str], Path, Path]:
    """Env for role tests: private sibling root plus a launcher-arg capture file."""
    _, _, env = mock_lsof_env
    private_root = tmp_path / "private"
    (private_root / "ops").mkdir(parents=True)
    env["LEARN_UKRAINIAN_INFRA_PRIVATE_ROOT"] = str(private_root)
    env["LU_SERVICES_ROLE"] = role
    capture = tmp_path / "launcher_args.txt"
    return env, private_root, capture


def _write_fake_launcher(private_root: Path, capture: Path) -> Path:
    launcher = private_root / "ops" / "writer-notebook.sh"
    launcher.write_text(
        f"#!/bin/sh\nprintf '%s\\n' \"$@\" >> '{capture}'\n",
        encoding="utf-8",
    )
    launcher.chmod(0o755)
    return launcher


def test_notebook_role_execs_private_launcher(tmp_path, mock_lsof_env) -> None:
    """Notebook role hands every action to the private launcher, no local spawn."""
    env, private_root, capture = _notebook_env(tmp_path, mock_lsof_env, "notebook")
    _write_fake_launcher(private_root, capture)

    result = subprocess.run(
        [str(SERVICES_SH), "start", "api"],
        capture_output=True,
        text=True,
        cwd=str(PROJECT_ROOT),
        env=env,
        timeout=30,
    )
    assert result.returncode == 0, f"{result.stdout}\n{result.stderr}"
    assert capture.read_text(encoding="utf-8").splitlines() == ["start", "api"]
    assert _supervisor_was_not_called(env)


def test_notebook_role_fails_closed_without_launcher(tmp_path, mock_lsof_env) -> None:
    """A missing private launcher aborts with a hint instead of spawning locally."""
    env, _private_root, capture = _notebook_env(tmp_path, mock_lsof_env, "notebook")

    result = subprocess.run(
        [str(SERVICES_SH), "start", "api"],
        capture_output=True,
        text=True,
        cwd=str(PROJECT_ROOT),
        env=env,
        timeout=30,
    )
    assert result.returncode != 0, f"{result.stdout}\n{result.stderr}"
    combined = f"{result.stdout}\n{result.stderr}"
    assert "writer-notebook.sh" in combined, combined
    assert "LU_SERVICES_ROLE=local" in combined, combined
    assert not capture.exists()
    assert _supervisor_was_not_called(env)


def test_local_role_skips_notebook_handoff(tmp_path, mock_lsof_env) -> None:
    """LU_SERVICES_ROLE=local runs services.sh itself even when a launcher exists."""
    env, private_root, capture = _notebook_env(tmp_path, mock_lsof_env, "local")
    _write_fake_launcher(private_root, capture)

    checkout_root = tmp_path / "checkout"
    checkout_root.mkdir()
    script_path = _copy_services_sh(checkout_root)
    result = subprocess.run(
        [str(script_path), "help"],
        capture_output=True,
        text=True,
        cwd=str(checkout_root),
        env=env,
        timeout=30,
    )
    assert result.returncode == 0, f"{result.stdout}\n{result.stderr}"
    assert "Usage:" in result.stdout
    assert not capture.exists()


# ── GH #7489: typed AB_MONITOR_URLS (base URLs) vs AB_MONITOR_URL (endpoint) ──


def _run_ab_monitor_env_defaults(env_overrides: dict) -> tuple:
    """Run services.sh's ``_ab_monitor_env_defaults`` in isolation.

    ``env_overrides`` maps AB_MONITOR_URL/AB_MONITOR_URLS to a value, or None
    to leave the variable unset. Returns ``(AB_MONITOR_URLS, AB_MONITOR_URL)``.
    """
    source = SERVICES_SH.read_text(encoding="utf-8")
    helper = _extract_bash_function(source, "_ab_monitor_env_defaults")
    env = {
        key: value
        for key, value in os.environ.items()
        if key not in ("AB_MONITOR_URL", "AB_MONITOR_URLS")
    }
    for key, value in env_overrides.items():
        if value is None:
            env.pop(key, None)
        else:
            env[key] = value
    result = subprocess.run(
        [
            "bash",
            "-c",
            f"{helper}\n_ab_monitor_env_defaults\n"
            'printf "%s\\n%s\\n" "$AB_MONITOR_URLS" "$AB_MONITOR_URL"\n',
        ],
        capture_output=True,
        text=True,
        env=env,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr
    urls, url = result.stdout.splitlines()
    return urls, url


def test_ab_monitor_default_is_a_base_for_release_clients() -> None:
    """Defect class: a default URL with an API path sends Fleet reads to the wrong address."""
    origin = "http://examplehost:9999"
    urls, url = _run_ab_monitor_env_defaults(
        {"AB_MONITOR_URL": None, "AB_MONITOR_URLS": f"{origin}/,http://backuphost:9999"}
    )
    assert urls.split(",")[0] == f"{origin}/"
    assert f"{url}/api/git/pull-requests" == f"{origin}/api/git/pull-requests"


def test_ab_monitor_urls_never_keeps_endpoint_path() -> None:
    """GH #7489 regression: deriving the base list from an endpoint URL must
    drop the path — otherwise requests become /api/state/summary/api/state/manifest."""
    urls, url = _run_ab_monitor_env_defaults(
        {"AB_MONITOR_URL": "http://examplehost:9999/api/state/summary", "AB_MONITOR_URLS": None}
    )
    assert urls == "http://examplehost:9999"
    assert url == "http://examplehost:9999/api/state/summary"


def test_ab_monitor_explicit_empty_disables() -> None:
    """GH #7489: the documented explicit empty-string disable is honored —
    an empty AB_MONITOR_URL disables the snapshot endpoint AND the base list
    instead of silently falling back to the localhost default."""
    urls, url = _run_ab_monitor_env_defaults({"AB_MONITOR_URL": "", "AB_MONITOR_URLS": None})
    assert urls == ""
    assert url == ""

    urls, url = _run_ab_monitor_env_defaults({"AB_MONITOR_URL": None, "AB_MONITOR_URLS": ""})
    assert urls == ""
    assert url == ""


def test_service_fixture_port_cannot_be_stolen_before_server_start(temp_services_sh):
    """A competing binder must not take the fixture's port before handover."""
    _script, port = temp_services_sh
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as competitor:
        with pytest.raises(OSError) as raised:
            competitor.bind(("127.0.0.1", port))
    assert raised.value.errno == errno.EADDRINUSE
