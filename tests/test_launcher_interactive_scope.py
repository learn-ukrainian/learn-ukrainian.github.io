"""Every launcher session, interactive or driver, enters the verified scope (#9624).

Each product or released wrapper runs non-dry through its own parser, the
shared core and the shared scope entry, against fake user-manager and kernel
boundaries. Adapters, preparation, leases and the provider are recording
stand-ins. Terminal behaviour runs through a pseudo-terminal under a minimal
job-control shell. Live containment uses the opt-in fixtures from
tests/test_launcher_driver_scope.py.

The installed lu-machinery wheel supplies the core, helpers and machinery
wrappers. tests/test_launcher_installed_helper_chain.py runs the release's
Python helper chain without replacements.
"""

from __future__ import annotations

import fcntl
import json
import os
import re
import select
import shlex
import shutil
import signal
import struct
import subprocess
import sys
import termios
import time
import uuid
from collections.abc import Callable
from contextlib import suppress
from pathlib import Path, PurePosixPath

import pytest
from lu_machinery.orchestration.issue_stream_audit import load_registry
from lu_machinery.session_streams.model import canonical_json, sha256_text

from tests.helpers import machinery_package
from tests.launcher_libraries import (
    freeze_product_wrapper,
    installed_machinery,
    link_installed_machinery,
)
from tests.launcher_sandbox import (
    bind_launcher_host_context,
    launcher_environment,
)
from tests.test_launcher_driver_scope import (
    SOAK_HIGH,
    SOAK_MAX,
    SOAK_TIMEOUT,
    require_soak_opt_in,
    run_live_soak,
    scope_sandbox,
    soak_environment,
    soak_hog,
)
from tests.test_launcher_driver_scope import default_hup as default_hup
from tests.wait_helpers import wait_until

pytestmark = pytest.mark.usefixtures("hermetic_monitor")

REPO = Path(__file__).resolve().parents[1]
# The machinery package directory: the rename moves it, so paths are built from it, not spelled.
MACHINERY = machinery_package()
UUID = r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"
PROVIDER_RC = 42
# A well-formed unit token for forged and parent scopes.
_PARENT = "0123abcd-0123-4abc-8def-0123456789ab"
DEADLINE_S = 60
# Caller arguments a replay must keep byte for byte: spaces, quotes, a nested
# separator, an empty value, a newline and unexpanded shell syntax.
TRICKY = ("a b", "q'\"uote", "", "--", "line\nbreak", "$HOME", "*")
# Designated Claude starts require an unambiguous inline role prompt.
CTO_TRICKY = tuple(arg for arg in TRICKY if arg != "--")
CTO_ROLE = "Test CTO role"
CLAUDE_CTO_MODEL = "claude-opus-5-6"
CODEX_CTO_MODEL = "gpt-6.3-astra"
CODEX_CTO_ACCOUNT = "sub"
GROK_CTO_MODEL = "grok-5"
CTO_EFFORT = "high"


def _test_processes(tmp_path: Path) -> list[int]:
    """Find processes still using this test's checkout or exported fixture paths."""
    root = os.fsencode(tmp_path)
    survivors = []
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit() or int(entry.name) == os.getpid():
            continue
        try:
            cwd = os.fsencode(os.readlink(entry / "cwd"))
        except OSError:
            cwd = b""
        try:
            environ = (entry / "environ").read_bytes()
        except OSError:
            environ = b""
        if cwd == root or cwd.startswith(root + b"/") or root + b"/" in environ or b"=" + root + b"\0" in environ:
            survivors.append(int(entry.name))
    return sorted(survivors)


def _assert_no_test_processes(tmp_path: Path) -> None:
    survivors = _test_processes(tmp_path)
    assert not survivors, f"test left running processes: {survivors}"


@pytest.fixture(autouse=True)
def _no_surviving_test_processes(tmp_path: Path):
    yield
    try:
        wait_until(lambda: not _test_processes(tmp_path), timeout=5, message="test processes to exit")
    except AssertionError:
        try:
            _assert_no_test_processes(tmp_path)
        finally:
            for pid in _test_processes(tmp_path):
                with suppress(ProcessLookupError):
                    os.kill(pid, signal.SIGKILL)

# Every tracked wrapper, its provider and the label its unit carries (the lane
# for drivers). The inventory guard compares these cases with the tracked
# product wrappers and the installed release inventory.
WORKSPACE_CTO = f"{MACHINERY}/start-claude-cto.sh"
WORKSPACE_CODEX_CTO = f"{MACHINERY}/start-codex-cto.sh"
WORKSPACE_GROK_CTO = f"{MACHINERY}/start-grok-cto.sh"
WORKSPACE_WRAPPERS = (WORKSPACE_CTO, WORKSPACE_CODEX_CTO, WORKSPACE_GROK_CTO)
INTERACTIVE = {
    "start-claude.sh": ("claude", "claude"),
    "start-codex.sh": ("codex", "codex"),
    "start-gemini.sh": ("gemini", "gemini"),
    f"{MACHINERY}/start-bio-driver.sh": ("claude", "bio"),
}
DRIVERS = {
    "start-claude-driver.sh": ("claude", "devops"),
    "start-codex-driver.sh": ("codex", "devops"),
    "start-gemini-driver.sh": ("gemini", "devops"),
    "start-claude-cto.sh": ("claude", "epics"),
    "start-codex-cto.sh": ("codex", "epics"),
    WORKSPACE_CTO: ("claude", "epics"),
    f"{MACHINERY}/start-kube-dojo-driver.sh": ("claude", "kube-dojo"),
}
# The product pin can lag the wheel that adds these package entry points.
if PurePosixPath("start-codex-cto.sh") in installed_machinery().files:
    DRIVERS[WORKSPACE_CODEX_CTO] = ("codex", "epics")
if PurePosixPath("start-grok-cto.sh") in installed_machinery().files:
    DRIVERS[WORKSPACE_GROK_CTO] = ("grok", "epics")
WRAPPERS = {**INTERACTIVE, **DRIVERS}


def _git_paths(repo: Path, *args: str, allow_no_match: bool = False) -> set[str]:
    result = subprocess.run(
        ["git", *args], cwd=repo, env=launcher_environment(), capture_output=True, text=True, timeout=30
    )
    if allow_no_match and result.returncode == 1:
        return set()
    result.check_returncode()
    return set(filter(None, result.stdout.split("\0")))


def _wrapper_inventory(repo: Path, release_files: tuple[PurePosixPath, ...]) -> set[str]:
    product = _git_paths(repo, "ls-files", "-z", "--", ":(glob)**/start-*.sh")
    return product | {f"{MACHINERY}/{path}" for path in release_files if path.match("start-*.sh")}


def _assert_inventory(found: set[str], covered: set[str]) -> None:
    assert found == covered, f"uncovered entry points: {sorted(found - covered)}; stale cases: {sorted(covered - found)}"


def test_launcher_inventory_matches_verified_wrapper_cases() -> None:
    _assert_inventory(_wrapper_inventory(REPO, installed_machinery().files), set(WRAPPERS))


# Entry points found from launch scripts, scope creation and lexicon memory
# API calls. The shell launchers use the released verifier, the remote
# launcher delegates to class B, and pre-push verifies its readiness receipt.
DETACHED_ENTRY_POINTS = {
    ".githooks/pre_push_gate.py",
    "scripts/lexicon/runner/launch_enrich.sh",
    "scripts/lexicon/runner/launch_reduce.sh",
    "scripts/lexicon/runner/launch_reenrich_class_b.sh",
    "scripts/lexicon/runner/launch_reenrich_class_b_remote.sh",
    "scripts/lexicon/runner/memory.py",
    "scripts/lexicon/runner/memory_probe.py",
    "scripts/lexicon/runner/offline_engine.py",
    "scripts/lexicon/runner/reduce_ulif_20k.py",
    "scripts/lexicon/runner/worker.py",
    "scripts/wiki/diagnostics/retrieval_bakeoff_9233.py",
}


def _detached_inventory(repo: Path) -> set[str]:
    shell = _git_paths(repo, "ls-files", "-z", "--", "scripts/lexicon/runner/launch_*.sh")
    callers = _git_paths(
        repo, "grep", "-l", "-z", "-E",
        r"""["']systemd-run["']|\brun_(bounded_command|capped_worker|startup_self_test)\(|\bsystemd-run --user\b""",
        "--", "scripts/**/*.py", "scripts/**/*.sh", ".githooks/*.py",
        allow_no_match=True,
    )
    return shell | callers


def test_detached_memory_entry_point_inventory() -> None:
    _assert_inventory(_detached_inventory(REPO), DETACHED_ENTRY_POINTS)

    from scripts.wiki.diagnostics import retrieval_bakeoff_9233

    argv = retrieval_bakeoff_9233._scope_command()
    assert argv[0] == "systemd-run"
    assert "--scope" in argv and "--slice=lu.slice" in argv and "MemorySwapMax=0" in argv
    assert argv[-4:] == [
        "/bin/bash",
        str(installed_machinery().directory / "lib/job_memory_scope.sh"),
        str(retrieval_bakeoff_9233.MEMORY_BYTES),
        "--",
    ]


@pytest.mark.parametrize("wrapper", ["start-example.sh", "tools/start-example.sh", "scripts/lexicon/runner/launch_example.sh"])
def test_launcher_inventory_rejects_a_new_unscoped_wrapper(tmp_path: Path, wrapper: str) -> None:
    """A tracked launcher without a containment case fails the inventory."""
    env = launcher_environment()
    subprocess.run(["git", "init", "-q", str(tmp_path)], env=env, check=True, timeout=10)
    _write(tmp_path / wrapper, "#!/bin/bash\nexec example-provider\n", 0o755)
    subprocess.run(["git", "add", wrapper], cwd=tmp_path, env=env, check=True, timeout=10)
    with pytest.raises(AssertionError, match=rf"uncovered entry points: \['{re.escape(wrapper)}'\]"):
        _assert_inventory(_wrapper_inventory(tmp_path, ()) | _detached_inventory(tmp_path), set())


_EVENT = """lu_test_event() {
  local line cg=""
  while IFS= read -r line; do case "$line" in 0::*) cg="${line#0::}" ;; esac; done < "$FAKE_CGROUP"
  printf '%s cgroup=%s pid=%s\\n' "$1" "${cg##*/}" "$$" >> "$TEST_EVENTS"
}
"""
_ADAPTER = (
    _EVENT
    + """launcher_adapter_validate() { lu_test_event validate; }
launcher_adapter_preflight() { lu_test_event preflight; LC_AUTH_SOURCE=test; }
launcher_adapter_canary() { lu_test_event canary; }
launcher_adapter_exec() {
  if [ "$LC_DRY_RUN" = 1 ]; then printf 'would exec test provider\\n'; return 0; fi
  lu_test_event exec
  {
    printf 'wrapper=%s\\nprovider=%s\\nmode=%s\\nharness=%s\\nepic=%s\\n' \\
      "${0##*/}" "$LC_PROVIDER" "$LC_MODE" "$LC_HARNESS" "${LC_EPIC:-}"
    printf 'unit=%s\\nscope_pid=%s\\npid=%s\\n' \\
      "${LU_DRIVER_SCOPE_UNIT:-}" "${LU_DRIVER_SCOPE_PID:-}" "$$"
    printf 'model=%s\\neffort=%s\\n' "$LC_MODEL" "$LC_EFFORT"
  } > "$TEST_IDENTITY"
  launcher_exec_command "$TEST_PROVIDER" ${LC_FORWARD_ARGS[@]+"${LC_FORWARD_ARGS[@]}"}
}
"""
)
_CODEX_CTO_ADAPTER = f"""
launcher_codex_cto_workspace_check() {{ lu_test_event workspace-check; }}
launcher_codex_cto_route() {{
  [[ "$LC_CTO_ACCOUNT" == {CODEX_CTO_ACCOUNT} && -f "$LC_CTO_ROLE_FILE" ]] || return 1
  LC_MODEL={CODEX_CTO_MODEL}
  LC_EFFORT={CTO_EFFORT}
}}
"""
_GROK_CTO_ADAPTER = f"""
launcher_grok_cto_route() {{
  [[ -f "$LC_CTO_ROLE_FILE" ]] || return 1
  LC_MODEL={GROK_CTO_MODEL}
  LC_EFFORT={CTO_EFFORT}
}}
"""
_PROVIDER = (
    "#!/usr/bin/env bash\n"
    + _EVENT
    + """lu_test_event "provider xdist=${PYTEST_XDIST_AUTO_NUM_WORKERS-unset}"
printf '%s\\0' "$@" > "$TEST_ARGV"
env -0 > "$TEST_PROVIDER_ENV"
exit "${TEST_PROVIDER_RC:-42}"
"""
)
# Traps first, then readiness; reads terminal lines until "done" (exit 42).
_SIGNAL_PROVIDER = """#!/usr/bin/env bash
log="$TEST_SIGNAL_LOG"
trap 'printf "INT\\n" >> "$log"' INT
trap 'printf "QUIT\\n" >> "$log"; exit 43' QUIT
trap 'printf "WINCH %s\\n" "$(stty size 2>/dev/null)" >> "$log"' WINCH
trap 'printf "CONT\\n" >> "$log"' CONT
stat="$(< /proc/$$/stat)"
read -r _state _ppid pgrp _session _tty tpgid _rest <<< "${stat##*) }"
tty=no
if [ -t 0 ] && [ -t 1 ]; then tty=yes; fi
printf 'ready pid=%s tty=%s pgrp=%s foreground=%s\\n' "$$" "$tty" "$pgrp" "$tpgid" >> "$log"
# Short reads: bash restarts a blocked read after WINCH and runs that trap only
# once the read returns.
while :; do
  IFS= read -r -t 0.2 line
  rc=$?
  if [ "$rc" -eq 0 ]; then
    printf 'LINE %s\\n' "$line" >> "$log"
    if [ "$line" = done ]; then exit 42; fi
  elif [ "$rc" -lt 128 ]; then
    exit 99
  fi
done
"""
_PYTHON = """#!/usr/bin/env bash
{event}
# `python -m <module> <command>`, or the release's isolated module bootstrap
# `python -I -c <bootstrap> <code-root> <package> -m <module> <command>`, which
# is matched on the arguments after its package; the real call keeps them all.
argv=("$@")
if [[ "${{1:-}}" == -I && "${{2:-}}" == -c && "${{3:-}}" == *"module bootstrap:"* ]]; then set -- "${{@:6}}"; fi
case "${{1:-}}:${{2:-}}" in
  -m:{package}.session_supervisor)
    if [ "${{3:-}}" = resolve-cto-designation ]; then exec {python} "${{argv[@]}}"; fi
    lu_test_event "lease-${{3:-}}"
    if [ "${{3:-}}" = open ]; then
      cat <<JSON
{{"identity":{{"lease":{{"session_id":"session-test","lease_id":"lease-test","generation":1,"fencing_token":1,"expires_at":"$(date -u -d '+15 minutes' +%FT%TZ)"}}}}}}
JSON
    fi
    exit 0
    ;;
  -m:{package}.fleet_comms) lu_test_event publish; exit 0 ;;
  -m:{package}.orchestration.thread_handoff) lu_test_event rollover-import; exit 0 ;;
esac
case "${{1:-}}" in */{package}/orchestration/thread_handoff.py) lu_test_event rollover-import; exit 0 ;; esac
exec {python} "${{argv[@]}}"
"""
# A job-control shell for one foreground job, as a login shell runs a launcher:
# it owns the terminal, gives the job its own foreground process group, records
# a stop with the state of every process in that group, then resumes the job.
_JOBSHELL = r"""
import fcntl, os, resource, signal, sys, termios, time

status_path, argv = sys.argv[1], sys.argv[2:]
fcntl.ioctl(0, termios.TIOCSCTTY, 0)
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
JOB_SIGNALS = (signal.SIGINT, signal.SIGQUIT, signal.SIGTSTP, signal.SIGTTIN, signal.SIGTTOU)
for sig in JOB_SIGNALS:
    signal.signal(sig, signal.SIG_IGN)


def note(text):
    with open(status_path, "a") as stream:
        stream.write(text + "\n")


def group_states(pgid):
    states = []
    for entry in os.listdir("/proc"):
        if not entry.isdigit():
            continue
        try:
            with open(f"/proc/{entry}/stat") as stream:
                fields = stream.read().rsplit(")", 1)[1].split()
        except OSError:
            continue
        if int(fields[2]) == pgid:
            states.append(fields[0])
    return "".join(sorted(states))


pid = os.fork()
if pid == 0:
    os.setpgid(0, 0)
    os.tcsetpgrp(0, os.getpgrp())
    for sig in JOB_SIGNALS:
        signal.signal(sig, signal.SIG_DFL)
    os.execvp(argv[0], argv)
try:
    os.setpgid(pid, pid)
except OSError:
    pass
os.tcsetpgrp(0, pid)
note(f"job {pid}")
while True:
    _, status = os.waitpid(pid, os.WUNTRACED)
    if os.WIFSTOPPED(status):
        os.tcsetpgrp(0, os.getpgrp())
        # The group's other members stop as the signal reaches each of them.
        for _ in range(500):
            states = group_states(pid)
            if set(states) == {"T"}:
                break
            time.sleep(0.01)
        note(f"stopped {states}")
        os.tcsetpgrp(0, pid)
        os.killpg(pid, signal.SIGCONT)
        continue
    break
code = os.waitstatus_to_exitcode(status)
code = code if code >= 0 else 128 - code
note(f"exit {code}")
os._exit(code)
"""


def _write(path: Path, body: str, mode: int = 0o644) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    # An installed-runtime fixture links release files; replace a link, never write through it.
    path.unlink(missing_ok=True)
    path.write_text(body, encoding="utf-8")
    path.chmod(mode)
    return path


_PROVIDERS = ("claude", "codex", "gemini", "grok")
# Package-relative boundary files each fixture replaces with a stub or redirect.
_REPLACED = (
    "lib/driver_scope.sh",
    "lib/rules_core.sh",
    "lib/deploy_extensions.sh",
    "lib/claude_weekly_used.py",
    "ai_agent_bridge/inbox_watch.sh",
    *(f"launchers/{provider}.sh" for provider in _PROVIDERS),
)


def _install_release(root: Path) -> tuple[Path, str]:
    """Run the installed release: product wrappers are frozen data, machinery comes from the release.

    Each product root wrapper is copied from this checkout with only its launcher-library
    source line pointed at the package directory; the package directory links every other
    file to the recorded release file, so the shell core, its helpers, the machinery
    wrappers and every Python module the launcher runs are the release's own bytes.
    """
    release = link_installed_machinery(root / installed_machinery().name, _REPLACED)
    core = root / release.name / "lib/launcher_core.sh"
    assert core.resolve() == (release.directory / "lib/launcher_core.sh").resolve(), core
    for wrapper in _wrapper_inventory(REPO, ()):
        freeze_product_wrapper(REPO / wrapper, root / wrapper, release.name)
    # The installed CTO wrappers require an absolute path to a physical file.
    for wrapper in WORKSPACE_WRAPPERS:
        if wrapper in DRIVERS:
            path = root / wrapper
            _write(path, path.read_text(), 0o755)
    return release.directory, release.name


def _checkout(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    """Install the real wrapper and core in the fixture, with boundary stubs."""
    root = tmp_path / "repo"
    machinery, package = _install_release(root)
    # The real helper with only its kernel cgroup read redirected.
    env = scope_sandbox(root, tmp_path, machinery=machinery, package=package)
    _write(
        root / package / "lib/rules_core.sh",
        _EVENT
        + 'rules_core_load() { lu_test_event rules; LC_RULES_CORE=""; LC_RULES_SEAT=core; LC_RULES_CORE_BYTES=0; }\n'
        + "rules_core_prefix() { printf '%s' \"$1\"; }\n",
    )
    _write(
        root / package / "lib/deploy_extensions.sh",
        _EVENT + "deploy_agent_extensions() { lu_test_event deploy; }\n"
        + "verify_agent_workspace() { lu_test_event deploy; }\n"
        + "verify_agent_extensions() { lu_test_event deploy; }\n",
    )
    _write(root / package / "lib/claude_weekly_used.py", "print('0')\n")
    # The interpreter intercepts the rollover import by path or module name; the
    # slot registry may import the real module, so keep it when present.
    handoff = root / package / "orchestration/thread_handoff.py"
    if not handoff.exists():
        _write(handoff, "raise SystemExit('intercepted by the test interpreter')\n")
    _write(root / package / "ai_agent_bridge/inbox_watch.sh", "#!/usr/bin/env bash\nexec sleep 300\n", 0o755)
    adapters = {
        "codex": _ADAPTER + _CODEX_CTO_ADAPTER,
        "grok": _ADAPTER + _GROK_CTO_ADAPTER,
    }
    for provider in _PROVIDERS:
        _write(root / package / f"launchers/{provider}.sh", adapters.get(provider, _ADAPTER))
    interpreter = _PYTHON.format(
        event=_EVENT,
        python=shlex.quote(sys.executable),
        package=package,
    )
    _write(root / ".venv/bin/python", interpreter, 0o755)
    bind_launcher_host_context(
        root / package / "lib/project_interpreter.sh",
        product=root,
        python=root / ".venv/bin/python",
        state=tmp_path / "host-state",
    )
    provider = _write(root / "provider.sh", _PROVIDER, 0o755)
    signal_provider = _write(root / "signal-provider.sh", _SIGNAL_PROVIDER, 0o755)
    subprocess.run(["git", "init", "-q", "-b", "main", str(root)], check=True, capture_output=True, timeout=30, env=launcher_environment())
    base = launcher_environment()
    env = {
        **base,
        **env,
        "HOME": str(tmp_path / "home"),
        "LAUNCHER_DRY_RUN": "0",
        "TEST_EVENTS": str(tmp_path / "events"),
        "TEST_IDENTITY": str(tmp_path / "identity"),
        "TEST_ARGV": str(tmp_path / "argv"),
        "TEST_PROVIDER_ENV": str(tmp_path / "provider-env"),
        "TEST_PROVIDER": str(provider),
        "TEST_SIGNAL_PROVIDER": str(signal_provider),
        "TEST_SIGNAL_LOG": str(tmp_path / "signal-log"),
    }
    env["LU_PRODUCT_ROOT"] = str(root)
    env["LEARN_UKRAINIAN_PYTHON"] = str(root / ".venv/bin/python")
    return root, env


def _launch(
    root: Path, env: dict[str, str], wrapper: str, *args: str, **extra: str
) -> subprocess.CompletedProcess[str]:
    cwd = root
    if wrapper in WORKSPACE_WRAPPERS:
        cwd = root.parent / "cto-workspace"
        cwd.mkdir(exist_ok=True)
        extra["LC_WORKSPACE_ROOT"] = str(cwd)
    result = subprocess.run(
        ["bash", str(root / wrapper), *args],
        cwd=cwd,
        env={**env, **extra},
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=DEADLINE_S,
    )
    _assert_no_real_manager(env)
    return result


def _assert_no_real_manager(env: dict[str, str]) -> None:
    contact = Path(env["LU_TEST_REAL_MANAGER_CONTACT"])
    assert not contact.exists(), f"fixture reached for the real user manager: {contact.read_text()}"


def _lines(path: str | Path) -> list[str]:
    path = Path(path)
    return path.read_text(encoding="utf-8").splitlines() if path.exists() else []


def _events(env: dict[str, str]) -> list[tuple[str, str]]:
    """(event, cgroup basename) in order."""
    rows = []
    for line in _lines(env["TEST_EVENTS"]):
        match = re.fullmatch(r"(.+) cgroup=(\S*) pid=\d+", line)
        assert match, line
        rows.append((match[1], match[2]))
    return rows


def _identity(env: dict[str, str]) -> dict[str, str]:
    return dict(line.split("=", 1) for line in _lines(env["TEST_IDENTITY"]))


def _argv(env: dict[str, str]) -> list[str]:
    raw = Path(env["TEST_ARGV"]).read_bytes().decode()
    assert raw.endswith("\0")
    return raw[:-1].split("\0")


def _cto_case_args(wrapper: str, root: Path, env: dict[str, str]) -> tuple[str, ...]:
    """Render the approved start inputs in the same detached layout as the host."""
    workspace = root.parent / "cto-workspace"
    config = root.parent / "cto-config"
    config.mkdir(mode=0o700)
    account_a = config / "claude-a"
    account_a.mkdir(mode=0o700)
    role_file = _write(config / "CTO-ROLE-PROMPT.txt", CTO_ROLE + "\n", 0o600)
    if wrapper == WORKSPACE_GROK_CTO:
        return ("--role-file", str(role_file))
    home = Path(env["HOME"])
    template = (root / MACHINERY / "lib/lu-start-cto.workspace.sh").read_text(encoding="utf-8")
    values = {
        "REPO": str(workspace),
        "CFG": str(config),
        "LAUNCHER": str(root / WORKSPACE_CTO),
        "CODEX_LAUNCHER": str(root / WORKSPACE_CODEX_CTO),
        "CODEX_ENABLED": "1",
        "CODEX_ACCOUNT": CODEX_CTO_ACCOUNT,
        "SELECTOR_PROFILE": str(config / "selector.sh"),
        "MODEL": CLAUDE_CTO_MODEL,
        "EFFORT": CTO_EFFORT,
        "KICK": "kick",
        "ACCOUNT_A": str(account_a),
        "ACCOUNT_B": str(config / "claude-b"),
    }
    for key, value in values.items():
        template = template.replace(f"@{key}@", shlex.quote(value))
    _write(home / ".local/bin/lu-start-cto", template, 0o755)
    # The resolver binds the entrypoint to the physical package holding it.
    # The fixture already copies those entrypoints into the installed mirror.
    supervisor = root / MACHINERY / "session_supervisor/__init__.py"
    _write(supervisor, supervisor.read_text(encoding="utf-8"))
    provider, account, model = (
        ("codex", CODEX_CTO_ACCOUNT, CODEX_CTO_MODEL)
        if wrapper == WORKSPACE_CODEX_CTO
        else ("claude", "a", CLAUDE_CTO_MODEL)
    )
    seat = {"provider": provider, "account": account, "model": model, "effort": CTO_EFFORT}
    seat["tuple_digest"] = sha256_text(canonical_json(seat))
    # Schema v1 hashes the immutable fields before adding state and timestamp.
    designation = {
        "schema_version": 1,
        "revision": 1,
        "stream_id": f"epic:{load_registry()['epics'][0]}",
        "approval_ref": "fixture-approval",
        "rollback_of_revision": None,
        "source": {**seat, "stream_generation": 1, "stream_lease_digest": "a" * 64},
        **seat,
    }
    designation.update(
        designation_digest=sha256_text(canonical_json(designation)),
        state="confirmed",
        updated_at="2026-01-01T00:00:00Z",
        confirmed_generation=1,
    )
    _write(config / "cto-designation.v1.json", json.dumps(designation) + "\n", 0o600)
    if wrapper == WORKSPACE_CODEX_CTO:
        return ("--account", account, "--role-file", str(role_file))
    env["CLAUDE_CONFIG_DIR"] = str(account_a)
    return ("--model", model, "--effort", CTO_EFFORT, "--", "--append-system-prompt", CTO_ROLE, *CTO_TRICKY)


def _case_args(wrapper: str, root: Path, env: dict[str, str]) -> tuple[str, ...]:
    if wrapper in INTERACTIVE:
        return ("prompt text", "--", *TRICKY)
    if wrapper in WORKSPACE_WRAPPERS:
        return _cto_case_args(wrapper, root, env)
    # Lane wrappers fix their own --epic.
    if wrapper.endswith("-cto.sh") or wrapper == f"{MACHINERY}/start-kube-dojo-driver.sh":
        return ("--", *TRICKY)
    return ("--epic", "devops", "--", *TRICKY)


def _expected_forward(wrapper: str) -> list[str]:
    if wrapper in INTERACTIVE:
        forward = ["prompt text", *TRICKY]
        if wrapper == f"{MACHINERY}/start-bio-driver.sh":
            forward = ["--agent", "curriculum-track-orchestrator", *forward]
        return forward
    return list(TRICKY)


@pytest.mark.parametrize("wrapper", sorted(WRAPPERS))
def test_every_wrapper_enters_one_verified_scope_then_reaches_its_provider_once(
    tmp_path: Path, wrapper: str
) -> None:
    root, env = _checkout(tmp_path)
    provider, label = WRAPPERS[wrapper]
    mode = "interactive" if wrapper in INTERACTIVE else "driver"
    args = _case_args(wrapper, root, env)
    result = _launch(root, env, wrapper, *args, TEST_PROVIDER_RC=str(PROVIDER_RC))
    assert result.returncode == PROVIDER_RC, result.stdout + result.stderr
    assert _lines(env["FAKE_STARTS"]) == ["start"]
    start = re.search(
        rf"DRIVER_SCOPE_START unit=(lu-{mode}-{provider}-{re.escape(label)}-{UUID}\.scope) ", result.stderr
    )
    assert start, result.stderr
    unit = start[1]
    # Verified twice: by the entry helper, then by the replayed wrapper itself.
    assert result.stderr.count(f"DRIVER_SCOPE_VERIFIED unit={unit} ") == 2
    calls = _lines(env["FAKE_MANAGER_CALLS"])
    assert sum(call.startswith("systemd-run ") for call in calls) == 1
    scope_start = next(c for c in calls if c.startswith("systemd-run "))
    assert f"--slice=lu-driver.slice --unit={unit} " in scope_start
    assert "--property=TimeoutStopSec=2s" not in scope_start
    assert (f"systemctl --user show {unit} -p ActiveState --value" in calls) == (mode == "driver")

    identity = _identity(env)
    assert identity["wrapper"] == Path(wrapper).name
    assert (identity["provider"], identity["mode"], identity["unit"]) == (provider, mode, unit)
    # Same-PID re-entry: the replayed wrapper is the process systemd-run started.
    assert identity["scope_pid"] == identity["pid"]
    child_names = Path(env["TEST_PROVIDER_ENV"]).read_bytes().split(b"\0")
    assert not [entry for entry in child_names if entry.startswith(b"LAUNCHER_")]
    if mode == "driver":
        assert identity["epic"] == label
    else:
        assert identity["epic"] == ""

    events = _events(env)
    assert [name for name, _ in events].count("provider xdist=2") == 1, events
    prepared = ("rules", "validate", "preflight", "deploy", "exec")
    if wrapper == WORKSPACE_CODEX_CTO:
        # The workspace is checked on admission and again during scope replay.
        assert events.pop(0) == ("workspace-check", "outside.scope")
        prepared = ("rules", "validate", "preflight", "workspace-check", "exec")
    # Everything after the launcher's own admission runs inside the new scope.
    assert all(cgroup == unit for _, cgroup in events), events
    names = [name for name, _ in events]
    for step in prepared:
        assert names.count(step) == 1, (step, events)
    if mode == "driver":
        assert names.count("lease-open") == names.count("lease-close") == 1
        # lu-machinery 0.1.32 (machinery #768) retired the pre-lease rollover-bundle
        # import; the stub above would record it if a launcher still ran it.
        assert names.count("rollover-import") == 0, events
        assert names.index("lease-open") < names.index("provider xdist=2") < names.index("lease-close")
        # Caller arguments, then the driver binding (a lane agent may lead). The
        # CTO seats hold the epics lease and use the cto state lane (#12496).
        forward = _argv(env)
        if wrapper == WORKSPACE_CODEX_CTO:
            assert identity["harness"] == "codex"
            assert len(forward) == 1
        elif wrapper == WORKSPACE_GROK_CTO:
            assert identity["harness"] == "grok-cli"
            assert (identity["model"], identity["effort"]) == (GROK_CTO_MODEL, CTO_EFFORT)
            assert len(forward) == 1
        elif wrapper == WORKSPACE_CTO:
            assert (identity["model"], identity["effort"]) == (CLAUDE_CTO_MODEL, CTO_EFFORT)
            role_and_args = ["--append-system-prompt", CTO_ROLE, *CTO_TRICKY]
            assert forward[-1 - len(role_and_args) : -1] == role_and_args
        else:
            assert forward[-1 - len(TRICKY) : -1] == list(TRICKY)
            if wrapper == "start-claude-cto.sh":
                # No --model was passed: the wrapper's own default must be admitted by the installed launcher.
                assert (identity["model"], identity["effort"]) == (CLAUDE_CTO_MODEL, CTO_EFFORT)
        state_lane = "cto" if wrapper in ("start-claude-cto.sh", *WORKSPACE_WRAPPERS) else label
        assert forward[-1].startswith(
            f"First run lu-driver-state render --lane {state_lane}, then lu-driver-state check --lane {state_lane}."
        )
    else:
        assert not [name for name in names if name.startswith(("lease-", "rollover-", "canary", "publish"))]
        assert _argv(env) == _expected_forward(wrapper)
    exit_lines = [line for line in result.stderr.splitlines() if line.startswith("DRIVER_SCOPE_EXIT ")]
    if mode == "driver":
        assert len(exit_lines) == 1 and exit_lines[0].startswith(
            f"DRIVER_SCOPE_EXIT epic={label} rc={PROVIDER_RC} signal=none "
        )
        assert _lines(env["FAKE_LOGGER_MESSAGES"]) == exit_lines
    else:
        assert exit_lines == []
        assert _lines(env["FAKE_LOGGER_MESSAGES"]) == []


@pytest.mark.parametrize(
    ("wrapper", "harness", "forward_head"),
    [
        (f"{MACHINERY}/start-bio-driver.sh", "claude-code", ["--agent", "curriculum-track-orchestrator"]),
    ],
)
def test_route_identity_survives_reentry(tmp_path: Path, wrapper: str, harness: str, forward_head: list[str]) -> None:
    """Wrapper identity and provider argv are checked separately, injections once."""
    root, env = _checkout(tmp_path)
    result = _launch(root, env, wrapper, "--", *TRICKY)
    assert result.returncode == PROVIDER_RC, result.stdout + result.stderr
    identity = _identity(env)
    assert identity["wrapper"] == Path(wrapper).name
    assert identity["harness"] == harness
    assert _argv(env) == [*forward_head, *TRICKY]


@pytest.mark.parametrize(
    ("wrapper", "mode"),
    [
        (f"{MACHINERY}/start-bio-driver.sh", "interactive"),
        ("start-claude-cto.sh", "driver"),
    ],
)
def test_scope_replays_the_invoked_wrapper_with_the_callers_argv(tmp_path: Path, wrapper: str, mode: str) -> None:
    """The manager receives the outermost wrapper and its original argv, never injected options."""
    root, env = _checkout(tmp_path)
    run_argv = tmp_path / "run-argv"
    result = _launch(root, env, wrapper, "--", *TRICKY, FAKE_RUN_ARGV=str(run_argv))
    assert result.returncode == PROVIDER_RC, result.stdout + result.stderr
    argv = run_argv.read_bytes().decode().removesuffix("\0").split("\0")
    command = argv[argv.index("--") + 1 :]
    assert command[:3] == ["bash", f"{root}/{MACHINERY}/lib/driver_scope.sh", "--entry"]
    assert command[3] == mode
    assert re.fullmatch(rf"lu-{mode}-[a-z]+-[a-z]+-{UUID}\.scope", command[4])
    assert command[5:] == ["-" if mode == "interactive" else "219", f"{root}/{wrapper}", "--", *TRICKY]


# --- Ordering and refusals -------------------------------------------------


@pytest.mark.parametrize(
    ("wrapper", "args", "weekly", "code", "message"),
    [
        ("start-claude.sh", ("--does-not-exist",), "0", 2, "unknown launcher flag"),
        ("start-codex.sh", ("--epic", "devops"), "0", 2, "interactive launchers reject --epic"),
        ("start-claude-driver.sh", ("--epic", "devops", "--model", "not-certified"), "0", 4, "not certified"),
        ("start-gemini-driver.sh", ("--epic", "devops", "--model", "gemini-unknown"), "0", 4, "not certified"),
        (f"{MACHINERY}/start-bio-driver.sh", (), "99", 7, "Claude weekly usage is 99%"),
        ("start-codex-cto.sh", ("--force",), "0", 2, "CTO launchers reject --force"),
    ],
)
def test_admission_refusals_keep_their_codes_before_manager_contact(
    tmp_path: Path, wrapper: str, args: tuple[str, ...], weekly: str, code: int, message: str
) -> None:
    root, env = _checkout(tmp_path)
    _write(root / MACHINERY / "lib/claude_weekly_used.py", f"print('{weekly}')\n")
    result = _launch(root, env, wrapper, *args)
    assert result.returncode == code, result.stdout + result.stderr
    assert message in result.stderr
    assert not Path(env["FAKE_MANAGER_CALLS"]).exists()
    assert "DRIVER_SCOPE_" not in result.stderr
    assert _events(env) == []


def test_failed_interactive_exec_with_execfail_refuses_without_driver_fallback(tmp_path: Path) -> None:
    root, env = _checkout(tmp_path)
    manager = Path(env["PATH"].split(":")[0]) / "systemd-run"
    manager.write_text("#!/nonexistent-launcher-test-interpreter\n")
    result = _launch(root, env, "start-claude.sh", BASHOPTS="execfail")
    assert result.returncode == 6, result.stdout + result.stderr
    assert result.stderr.count("DRIVER_SCOPE_START ") == 1
    assert str(manager) in result.stderr
    assert "DRIVER_SCOPE_EXIT" not in result.stderr
    assert "scope-start-failed" not in result.stderr
    assert _events(env) == []


@pytest.mark.parametrize(
    ("extra", "reason"),
    [
        ({"FAKE_BUS_FAIL": "1"}, "user-manager-unavailable"),
        ({"FAKE_SLICE_FRAGMENT": ""}, "slice-not-installed"),
        ({"FAKE_OOM_POLICY": "stop"}, "unit-properties-mismatch"),
        ({"FAKE_UNIT_SLICE": "app.slice"}, "unit-properties-mismatch"),
        ({"FAKE_MEMORY_MAX": "1"}, "limits-mismatch"),
        ({"LU_DRIVER_MEMORY_MAX": "max"}, "invalid-limits"),
    ],
)
def test_interactive_scope_failures_exit_6_before_preparation(
    tmp_path: Path, extra: dict[str, str], reason: str
) -> None:
    root, env = _checkout(tmp_path)
    result = _launch(root, env, "start-claude.sh", **extra)
    assert result.returncode == 6, result.stdout + result.stderr
    assert f"DRIVER_SCOPE_REFUSED reason={reason};" in result.stderr
    names = [name for name, _ in _events(env)]
    assert not {"rules", "validate", "preflight", "deploy", "exec"} & set(names)
    assert not any(name.startswith("provider") for name in names)


def test_unlisted_entry_point_is_refused(tmp_path: Path) -> None:
    """A copy outside the checkout cannot name its own replay target."""
    root, env = _checkout(tmp_path)
    alias = tmp_path / "elsewhere" / "start-claude.sh"
    _write(
        alias,
        f'#!/usr/bin/env bash\nset -euo pipefail\nsource {shlex.quote(str(root))}/{MACHINERY}/lib/launcher_core.sh\nlauncher_main claude interactive "$@"\n',
        0o755,
    )
    result = subprocess.run(
        ["bash", str(alias)],
        cwd=root,
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=DEADLINE_S,
    )
    assert result.returncode == 6, result.stdout + result.stderr
    assert "DRIVER_SCOPE_REFUSED reason=entrypoint-not-allowlisted;" in result.stderr
    assert not Path(env["FAKE_MANAGER_CALLS"]).exists()


def test_entry_point_must_run_its_listed_provider_and_mode(tmp_path: Path) -> None:
    """A wrapper must refuse a provider that does not match its filename."""
    root, env = _checkout(tmp_path)
    wrapper = root / "start-gemini.sh"
    wrapper.write_text(
        wrapper.read_text().replace(
            "launcher_main gemini interactive", "launcher_main codex interactive"
        )
    )
    result = _launch(root, env, "start-gemini.sh")
    assert result.returncode == 6, result.stdout + result.stderr
    assert "DRIVER_SCOPE_REFUSED reason=entrypoint-mismatch;" in result.stderr
    assert not Path(env["FAKE_MANAGER_CALLS"]).exists()


# --- Re-entry identity -----------------------------------------------------


def _forged_reentry(
    root: Path, env: dict[str, str], wrapper: str, unit: str, *args: str
) -> subprocess.CompletedProcess[str]:
    """Run a wrapper as though the manager had placed this very PID in `unit`."""
    Path(env["FAKE_CGROUP"]).write_text(f"0::/test/lu.slice/lu-driver.slice/{unit}\n")
    forger = _write(
        root.parent / "forge.sh",
        f"export LU_DRIVER_SCOPE_PID=$$ LU_DRIVER_SCOPE_UNIT={shlex.quote(unit)}\n"
        f'exec bash {shlex.quote(str(root / wrapper))} "$@"\n',
    )
    result = subprocess.run(
        ["bash", str(forger), *args],
        cwd=root,
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=DEADLINE_S,
    )
    _assert_no_real_manager(env)
    return result


@pytest.mark.parametrize(
    ("wrapper", "unit", "reason"),
    [
        # A driver adopting an interactive scope, and the reverse.
        ("start-claude-driver.sh", "lu-interactive-claude-claude-{uuid}.scope", "mode-mismatch"),
        ("start-claude.sh", "lu-driver-claude-devops-{uuid}.scope", "mode-mismatch"),
        # The right mode, another wrapper's identity: claude into a bio scope.
        ("start-claude.sh", "lu-interactive-claude-bio-{uuid}.scope", "identity-mismatch"),
        ("start-claude-driver.sh", "lu-driver-claude-devops-x-{uuid}.scope", "identity-mismatch"),
        ("start-claude.sh", "lu-interactive-claude-claude-not-a-uuid.scope", "mode-mismatch"),
    ],
)
def test_same_pid_reentry_refuses_mode_or_identity_mismatch(
    tmp_path: Path, wrapper: str, unit: str, reason: str
) -> None:
    root, env = _checkout(tmp_path)
    unit = unit.format(uuid=_PARENT)
    args = ("--epic", "devops") if wrapper.endswith("-driver.sh") else ()
    result = _forged_reentry(root, env, wrapper, unit, *args)
    assert result.returncode == 6, result.stdout + result.stderr
    assert f"DRIVER_SCOPE_REFUSED reason={reason};" in result.stderr
    assert not Path(env["FAKE_STARTS"]).exists()
    assert not [name for name, _ in _events(env) if name in {"rules", "exec"} or name.startswith("provider")]


def test_matching_same_pid_reentry_is_accepted(tmp_path: Path) -> None:
    root, env = _checkout(tmp_path)
    unit = f"lu-interactive-claude-bio-{_PARENT}.scope"
    result = _forged_reentry(root, env, f"{MACHINERY}/start-bio-driver.sh", unit)
    assert result.returncode == PROVIDER_RC, result.stdout + result.stderr
    assert not Path(env["FAKE_STARTS"]).exists()
    assert _identity(env)["unit"] == unit


def test_inherited_scope_identity_from_a_parent_is_not_reentry(tmp_path: Path) -> None:
    root, env = _checkout(tmp_path)
    parent = f"lu-interactive-claude-claude-{_PARENT}.scope"
    result = _launch(root, env, "start-claude.sh", LU_DRIVER_SCOPE_PID="1", LU_DRIVER_SCOPE_UNIT=parent)
    assert result.returncode == PROVIDER_RC, result.stdout + result.stderr
    assert _lines(env["FAKE_STARTS"]) == ["start"]
    assert _identity(env)["unit"] != parent


# --- Lease isolation ---------------------------------------------------------

_SUPERVISOR = {
    "SESSION_SUPERVISOR_WAKE_DELIVERY": "fixture-delivery",
    "SESSION_SUPERVISOR_WAKE_STREAM": "epic:9999",
    "LC_SUPERVISORY_PREDECESSOR_GENERATION": "30",
    "SESSION_HANDOFF_AGENT": "fixture-driver",
    "SESSION_STREAM_ID": "epic:9999",
    "SESSION_STREAM_LEASE_ID": "inherited-lease",
}


@pytest.mark.parametrize("wrapper", sorted(INTERACTIVE))
def test_interactive_session_never_touches_a_lease_even_with_inherited_supervisor_state(
    tmp_path: Path, wrapper: str
) -> None:
    root, env = _checkout(tmp_path)
    result = _launch(root, env, wrapper, **_SUPERVISOR)
    assert result.returncode == PROVIDER_RC, result.stdout + result.stderr
    names = [name for name, _ in _events(env)]
    assert not [name for name in names if name.startswith(("lease-", "rollover-", "publish", "canary"))], names


def test_interactive_scope_start_failure_preserves_systemd_status_without_publishing(tmp_path: Path) -> None:
    root, env = _checkout(tmp_path)
    result = _launch(root, env, "start-claude.sh", FAKE_SCOPE_FAIL="1", **_SUPERVISOR)
    assert result.returncode == 1, result.stdout + result.stderr
    assert "fake systemd-run: scope start failed" in result.stderr
    assert "DRIVER_SCOPE_REFUSED" not in result.stderr
    assert "DRIVER_SCOPE_EXIT" not in result.stderr
    assert _events(env) == []
    assert _lines(env["FAKE_LOGGER_MESSAGES"]) == []


# --- Nesting -------------------------------------------------------------------


@pytest.mark.parametrize(
    "parent",
    [f"lu-driver-claude-devops-{_PARENT}.scope", f"lu-interactive-codex-codex-{_PARENT}.scope"],
)
@pytest.mark.parametrize(("wrapper", "args"), [("start-claude.sh", ()), ("start-codex-driver.sh", ("--epic", "devops"))])
def test_launch_from_a_session_scope_starts_a_sibling_scope(
    tmp_path: Path, parent: str, wrapper: str, args: tuple[str, ...]
) -> None:
    root, env = _checkout(tmp_path)
    Path(env["FAKE_CGROUP"]).write_text(f"0::/test/lu.slice/lu-driver.slice/{parent}/tools\n")
    result = _launch(root, env, wrapper, *args, LU_DRIVER_SCOPE_PID="1", LU_DRIVER_SCOPE_UNIT=parent)
    assert result.returncode == PROVIDER_RC, result.stdout + result.stderr
    assert _lines(env["FAKE_STARTS"]) == ["start"]
    unit = _identity(env)["unit"]
    assert unit != parent
    call = next(line for line in _lines(env["FAKE_MANAGER_CALLS"]) if line.startswith("systemd-run "))
    # A sibling in the same slice, never a child of the parent scope.
    assert f"--slice=lu-driver.slice --unit={unit} " in call


@pytest.mark.parametrize(
    ("wrapper", "args"),
    [("start-claude.sh", ()), (f"{MACHINERY}/start-bio-driver.sh", ()), ("start-claude-driver.sh", ("--epic", "devops"))],
)
@pytest.mark.parametrize(
    "cgroup",
    [
        "/test/lu.slice/lu-dispatch.slice/lu-worker-x.scope",
        "/test/lu.slice/lu-dispatch.slice/lu-dispatch-a.slice/w.scope/sub",
    ],
)
def test_launch_from_the_dispatch_slice_is_refused_without_manager_contact(
    tmp_path: Path, wrapper: str, args: tuple[str, ...], cgroup: str
) -> None:
    root, env = _checkout(tmp_path)
    Path(env["FAKE_CGROUP"]).write_text(f"0::{cgroup}\n")
    result = _launch(root, env, wrapper, *args)
    assert result.returncode == 6, result.stdout + result.stderr
    assert "DRIVER_SCOPE_REFUSED reason=inside-dispatch-slice;" in result.stderr
    assert not Path(env["FAKE_MANAGER_CALLS"]).exists()
    assert _events(env) == []


def test_unreadable_caller_cgroup_is_refused(tmp_path: Path) -> None:
    root, env = _checkout(tmp_path)
    Path(env["FAKE_CGROUP"]).unlink()
    result = _launch(root, env, "start-claude.sh")
    assert result.returncode == 6, result.stdout + result.stderr
    assert "DRIVER_SCOPE_REFUSED reason=caller-cgroup-unavailable;" in result.stderr
    assert not Path(env["FAKE_MANAGER_CALLS"]).exists()


@pytest.mark.host_dispatch_probe
def test_dispatch_from_an_interactive_scope_stays_bounded(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, driver_scope_detection: Callable[[], bool]
) -> None:
    """Downstream: bounded worker scopes are allowed, the unbounded fallback is refused."""
    from lu_machinery.orchestration import dispatch_isolation as iso

    from tests.test_dispatch_isolation import _PY, _env, _install_fakes, _subtree

    monkeypatch.setattr(iso, "_caller_in_driver_scope", driver_scope_detection)
    original = Path.read_text
    interactive = f"0::/user.slice/user-1000.slice/user@1000.service/lu.slice/lu-driver.slice/lu-interactive-claude-claude-{_PARENT}.scope\n"

    def read(path: Path, *args, **kwargs):
        return interactive if str(path) == "/proc/self/cgroup" else original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", read)
    assert iso._caller_in_driver_scope() is True
    env = _env(_install_fakes(tmp_path), FAKE_SYSTEMD_RUN="exec")
    proc, launch = iso.spawn_detached_worker(
        [_PY, "-c", "raise SystemExit(5)"],
        task_id="interactive-child",
        run_nonce="bounded",
        env=env,
        probe_env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        subtree_path=_subtree(tmp_path),
    )
    assert launch.mode == iso.LAUNCH_SCOPE
    assert proc.wait(timeout=10) == 5
    monkeypatch.setattr(iso, "probe_isolation", lambda *a, **kw: iso.ProbeResult(False, "bus unavailable"))
    started: list[object] = []
    with pytest.raises(iso.DispatchIsolationError, match="fallback-refused: inside-driver-scope"):
        iso.spawn_detached_worker(
            ["worker"], task_id="t", run_nonce="n", env={}, popen=lambda *a, **kw: started.append(a)
        )
    assert started == []


def test_adapter_refusal_inside_the_scope_keeps_its_code(tmp_path: Path) -> None:
    root, env = _checkout(tmp_path)
    adapter = root / MACHINERY / "launchers/codex.sh"
    adapter.write_text(adapter.read_text() + "launcher_adapter_validate() { lu_test_event validate; exit 2; }\n")
    result = _launch(root, env, "start-codex.sh")
    assert result.returncode == 2, result.stdout + result.stderr
    assert _lines(env["FAKE_STARTS"]) == ["start"]
    assert [name for name, _ in _events(env)] == ["rules", "validate"]


# --- Terminal: signals, TTY, resize, suspend ---------------------------------


class _Terminal:
    """A launcher job under the job-control shell on a fresh pseudo-terminal."""

    def __init__(self, tmp_path: Path, argv: list[str], env: dict[str, str], cwd: Path) -> None:
        self.status = tmp_path / "jobshell-status"
        jobshell = _write(tmp_path / "jobshell.py", _JOBSHELL)
        self.master, slave = os.openpty()
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 24, 80, 0, 0))
        self.output = b""
        self.closed = False
        self.process = subprocess.Popen(
            [sys.executable, "-I", str(jobshell), str(self.status), *argv],
            stdin=slave,
            stdout=slave,
            stderr=slave,
            cwd=cwd,
            env=env,
            start_new_session=True,
        )
        os.close(slave)

    def drain(self, timeout: float = 0.05) -> None:
        while select.select([self.master], [], [], timeout)[0]:
            try:
                chunk = os.read(self.master, 65536)
            except OSError:
                return
            if not chunk:
                return
            self.output += chunk
            timeout = 0

    def wait_for(self, predicate: Callable[[], bool], what: str) -> None:
        deadline = time.monotonic() + DEADLINE_S
        while time.monotonic() < deadline:
            self.drain()
            if predicate():
                return
            if self.process.poll() is not None and not predicate():
                break
        pytest.fail(f"timed out waiting for {what}; output:\n{self.output.decode(errors='replace')}")

    def send(self, data: bytes) -> None:
        os.write(self.master, data)

    def resize(self, rows: int, columns: int) -> None:
        fcntl.ioctl(self.master, termios.TIOCSWINSZ, struct.pack("HHHH", rows, columns, 0, 0))

    def finish(self) -> int:
        deadline = time.monotonic() + DEADLINE_S
        while self.process.poll() is None and time.monotonic() < deadline:
            self.drain()
        self.drain()
        assert self.process.returncode is not None, self.output.decode(errors="replace")
        return self.process.returncode

    def close(self) -> None:
        if self.closed:
            return
        # Stop the shell before scanning so it cannot fork a new job after the
        # scan. Session membership survives reparenting and a missing status file.
        if self.process.poll() is None:
            self.process.kill()
        self.process.wait(timeout=10)
        groups = set()
        job = next((line.split()[1] for line in _lines(self.status) if line.startswith("job ")), None)
        if job is not None:
            groups.add(int(job))
        for entry in Path("/proc").iterdir():
            if not entry.name.isdigit():
                continue
            try:
                fields = (entry / "stat").read_text().rsplit(")", 1)[1].split()
            except OSError:
                continue
            if int(fields[3]) == self.process.pid:
                groups.add(int(fields[2]))
        for group in groups:
            with suppress(ProcessLookupError, PermissionError):
                os.killpg(group, signal.SIGKILL)
        os.close(self.master)
        self.closed = True


def _signal_session(tmp_path: Path, wrapper: str, *args: str) -> tuple[_Terminal, dict[str, str]]:
    root, env = _checkout(tmp_path)
    env = {**env, "TEST_PROVIDER": env["TEST_SIGNAL_PROVIDER"]}
    terminal = _Terminal(tmp_path, ["bash", str(root / wrapper), *args], env, root)
    try:
        terminal.wait_for(
            lambda: any(line.startswith("ready ") for line in _lines(env["TEST_SIGNAL_LOG"])), "provider readiness"
        )
    except BaseException:
        terminal.close()
        raise
    return terminal, env


def test_signal_session_failure_closes_the_terminal_and_job_group(tmp_path: Path, monkeypatch) -> None:
    """Fail readiness after the provider and a second group member are running."""
    original = _Terminal.wait_for

    def fail_readiness(terminal, predicate, what):
        original(terminal, predicate, what)
        # Cleanup must still find the job if status publication was lost.
        terminal.status.unlink()
        pytest.fail("injected readiness failure")

    monkeypatch.setattr(_Terminal, "wait_for", fail_readiness)
    with pytest.raises(pytest.fail.Exception, match="injected readiness failure"):
        _signal_session(tmp_path, "start-claude-driver.sh", "--epic", "devops")
    wait_until(lambda: not _test_processes(tmp_path), timeout=5, message="failed session cleanup")
    _assert_no_test_processes(tmp_path)


def _signal_log(env: dict[str, str]) -> list[str]:
    return _lines(env["TEST_SIGNAL_LOG"])


@pytest.mark.usefixtures("default_hup")
@pytest.mark.parametrize("name", ["HUP", "TERM"])
@pytest.mark.parametrize("target", ["group", "pid"])
def test_hup_term_delivery_exactly_once(tmp_path: Path, name: str, target: str) -> None:
    """Ten group and ten PID deliveries per signal, with one synthetic provider."""
    root, env = _checkout(tmp_path)
    provider = Path(env["TEST_SIGNAL_PROVIDER"])
    provider.write_text(
        provider.read_text().replace(
            'stat="$(< /proc/$$/stat)"',
            'trap \'printf "HUP\\n" >> "$log"\' HUP\n'
            'trap \'printf "TERM\\n" >> "$log"\' TERM\n'
            'stat="$(< /proc/$$/stat)"',
        )
    )
    counts = []
    for iteration in range(10):
        log = tmp_path / f"signal-{iteration}"
        case_env = {**env, "TEST_PROVIDER": str(provider), "TEST_SIGNAL_LOG": str(log)}
        process = subprocess.Popen(
            ["bash", str(root / "start-claude.sh")],
            cwd=root,
            env=case_env,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            start_new_session=True,
        )
        try:
            wait_until(lambda log=log: any(row.startswith("ready ") for row in _lines(log)), timeout=DEADLINE_S)
            ready = next(row for row in _lines(log) if row.startswith("ready "))
            identity = dict(item.split("=", 1) for item in ready.split()[1:])
            assert int(identity["pid"]) == process.pid
            assert int(identity["pgrp"]) == process.pid
            members = []
            for entry in Path("/proc").iterdir():
                if not entry.name.isdigit():
                    continue
                try:
                    fields = (entry / "stat").read_text().rsplit(")", 1)[1].split()
                except (FileNotFoundError, ProcessLookupError):
                    continue
                if int(fields[2]) == process.pid:
                    members.append(int(entry.name))
            assert members == [process.pid], members
            sig = getattr(signal, f"SIG{name}")
            if target == "group":
                os.killpg(process.pid, sig)
            else:
                os.kill(process.pid, sig)
            wait_until(lambda log=log: name in _lines(log), timeout=DEADLINE_S, message=f"provider {name}")
            _, stderr = process.communicate(b"done\n", timeout=DEADLINE_S)
            assert process.returncode == PROVIDER_RC, stderr.decode(errors="replace")
            rows = _lines(log)
            assert rows[-1] == "LINE done", rows
            counts.append(rows.count(name))
            assert "DRIVER_SCOPE_EXIT" not in stderr.decode(errors="replace")
        finally:
            with suppress(ProcessLookupError):
                os.killpg(process.pid, signal.SIGKILL)
            process.wait(timeout=10)
    assert counts == [1] * 10, (name, target, counts)
    _assert_no_real_manager(env)


def test_interactive_terminal_keeps_tty_stdin_and_foreground_group(tmp_path: Path) -> None:
    terminal, env = _signal_session(tmp_path, "start-claude.sh")
    try:
        ready = next(line for line in _signal_log(env) if line.startswith("ready "))
        fields = dict(item.split("=", 1) for item in ready.split()[1:])
        assert fields["tty"] == "yes"
        # The provider is in the terminal's foreground process group.
        assert fields["pgrp"] == fields["foreground"]
        terminal.send(b"hello there\n")
        terminal.wait_for(lambda: "LINE hello there" in _signal_log(env), "a terminal line")
        terminal.send(b"done\n")
        assert terminal.finish() == PROVIDER_RC
    finally:
        terminal.close()
    _assert_no_real_manager(env)


@pytest.mark.parametrize(("key", "name", "status"), [(b"\x03", "INT", PROVIDER_RC), (b"\x1c", "QUIT", 43)])
def test_interactive_keyboard_signal_reaches_the_provider_exactly_once(
    tmp_path: Path, key: bytes, name: str, status: int
) -> None:
    terminal, env = _signal_session(tmp_path, "start-claude.sh")
    try:
        terminal.send(key)
        terminal.wait_for(lambda: name in _signal_log(env), f"provider {name}")
        if name == "INT":
            terminal.send(b"done\n")
        assert terminal.finish() == status
    finally:
        terminal.close()
    assert _signal_log(env).count(name) == 1, _signal_log(env)


def test_interactive_suspend_and_resume_stop_and_continue_the_whole_job(tmp_path: Path) -> None:
    terminal, env = _signal_session(tmp_path, "start-claude.sh")
    try:
        terminal.send(b"\x1a")
        terminal.wait_for(lambda: "CONT" in _signal_log(env), "provider resume")
        terminal.send(b"after resume\n")
        terminal.wait_for(lambda: "LINE after resume" in _signal_log(env), "input after resume")
        terminal.send(b"done\n")
        assert terminal.finish() == PROVIDER_RC
    finally:
        terminal.close()
    stops = [line for line in _lines(terminal.status) if line.startswith("stopped ")]
    # Direct exec leaves just the synthetic provider in this foreground job.
    assert stops == ["stopped T"], _lines(terminal.status)
    assert _signal_log(env).count("CONT") == 1


def test_interactive_pid_signal_reaches_provider_once_without_a_foreground_terminal(tmp_path: Path) -> None:
    """Direct exec delivers PID INT and preserves the provider's own status."""
    root, env = _checkout(tmp_path)
    env = {**env, "TEST_PROVIDER": env["TEST_SIGNAL_PROVIDER"]}
    # A runner started as a background job ignores INT, and Bash cannot trap a
    # signal ignored on entry: give the launcher a caller's default disposition.
    original_handler = signal.signal(signal.SIGINT, signal.SIG_DFL)
    try:
        process = subprocess.Popen(
            ["bash", str(root / "start-claude.sh")],
            cwd=root,
            env=env,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            start_new_session=True,
        )
    finally:
        signal.signal(signal.SIGINT, original_handler)

    def alive() -> bool:
        assert process.poll() is None, f"launcher exited early with {process.returncode}"
        return True

    try:
        wait_until(
            lambda: alive() and any(line.startswith("ready ") for line in _signal_log(env)),
            timeout=DEADLINE_S,
            message="provider readiness",
        )
        process.send_signal(signal.SIGINT)
        wait_until(lambda: "INT" in _signal_log(env), timeout=DEADLINE_S, message="provider INT")
        _, stderr = process.communicate(b"done\n", timeout=DEADLINE_S)
    finally:
        with suppress(ProcessLookupError):
            os.killpg(process.pid, signal.SIGKILL)
    assert _signal_log(env).count("INT") == 1
    assert process.returncode == PROVIDER_RC, stderr.decode()
    assert "DRIVER_SCOPE_EXIT" not in stderr.decode()


def test_driver_keyboard_interrupt_cleans_the_lease_once(tmp_path: Path) -> None:
    """The real lease-owning supervisor path: one cleanup and the documented 130."""
    terminal, env = _signal_session(tmp_path, "start-claude-driver.sh", "--epic", "devops")
    try:
        terminal.send(b"\x03")
        terminal.wait_for(lambda: "INT" in _signal_log(env), "provider INT")
        terminal.send(b"done\n")
        assert terminal.finish() == 130
    finally:
        terminal.close()
    names = [name for name, _ in _events(env)]
    assert names.count("lease-open") == names.count("lease-close") == 1, names
    assert _signal_log(env).count("INT") >= 1


@pytest.mark.parametrize("forward_path", ["pending", "direct"])
@pytest.mark.parametrize("failure", ["none", "monitor-once", "unknown-once", "fenced"])
def test_driver_relay_during_close_preserves_client_result(
    tmp_path: Path, forward_path: str, failure: str
) -> None:
    """Deliver the real scope relay while the first close client is in flight."""
    root, env = _checkout(tmp_path)
    gates = {name: tmp_path / name for name in ("entry-gate", "relay-gate", "close-gate")}
    fds = []
    for gate in gates.values():
        os.mkfifo(gate)
        fds.append(os.open(gate, os.O_RDWR | os.O_NONBLOCK))
    ready = tmp_path / "forward-ready"
    relayed = tmp_path / "relayed"
    clients = tmp_path / "close-clients"
    env.update(
        TEST_PROVIDER=env["TEST_SIGNAL_PROVIDER"],
        TEST_ENTRY_GATE=str(gates["entry-gate"]),
        TEST_RELAY_GATE=str(gates["relay-gate"]),
        TEST_CLOSE_GATE=str(gates["close-gate"]),
        TEST_FORWARD_READY=str(ready),
        TEST_RELAYED=str(relayed),
        TEST_CLOSE_CLIENTS=str(clients),
        TEST_CLOSE_FAILURE=failure,
    )
    # Instrument disposable copies only. The entry barrier selects an existing
    # trap window; the relay barrier orders the second INT after client start.
    barrier = 'printf "ready\\n" > "$TEST_FORWARD_READY"\nIFS= read -r _ < "$TEST_ENTRY_GATE" || true\n'
    if forward_path == "pending":
        adapter = root / MACHINERY / "launchers/claude.sh"
        with adapter.open("a") as stream:
            stream.write("\nlauncher_driver_wait_hook() {\n" + barrier + "}\n")
    else:
        core = root / MACHINERY / "lib/launcher_core.sh"
        body = core.read_text()
        needle = '  if [ -n "$LC_DRIVER_PENDING_SIGNAL" ]; then\n'
        assert needle in body
        core.unlink()  # The fixture initially links the recorded release; instrumentation owns a copy.
        core.write_text(body.replace(needle, barrier + needle, 1))
    scope = root / MACHINERY / "lib/driver_scope.sh"
    body = scope.read_text()
    needle = '    kill -"$signal" "$1" 2>/dev/null || true\n'
    assert body.count(needle) == 1
    scope.write_text(body.replace(
        needle,
        f'    IFS= read -r -t {DEADLINE_S} _ < "$TEST_RELAY_GATE"\n' + needle
        + '    printf "relayed\\n" > "$TEST_RELAYED"\n',
    ))
    interpreter = root / ".venv/bin/python"
    body = interpreter.read_text()
    needle = '    lu_test_event "lease-${3:-}"\n'
    assert body.count(needle) == 1
    interpreter.write_text(body.replace(needle, needle + """    if [ "${3:-}" = close ]; then
      first=0
      [ -e "$TEST_CLOSE_CLIENTS" ] || first=1
      printf 'start\\n' >> "$TEST_CLOSE_CLIENTS"
      if [ "$first" = 1 ]; then
        printf 'close\\n' > "$TEST_RELAY_GATE"
        IFS= read -r -t 60 _ < "$TEST_CLOSE_GATE" || exit 98
        case "$TEST_CLOSE_FAILURE" in
          monitor-once) echo 'Monitor API unreachable' >&2; exit 1 ;;
          unknown-once) echo 'synthetic client failure' >&2; exit 1 ;;
          fenced) echo 'LEASE LOST' >&2; exit 1 ;;
        esac
      fi
      printf 'success\\n' >> "$TEST_CLOSE_CLIENTS"
    fi
""", 1))
    terminal = _Terminal(tmp_path, ["bash", str(root / "start-claude-driver.sh"), "--epic", "devops"], env, root)
    try:
        terminal.wait_for(lambda: ready.exists() and any(row.startswith("ready ") for row in _signal_log(env)),
                          "provider and selected forwarder window")
        terminal.send(b"\x03")
        terminal.wait_for(lambda: "INT" in _signal_log(env), "terminal group INT")
        os.write(fds[0], b"release\n")
        terminal.send(b"done\n")
        terminal.wait_for(relayed.exists, "scope relay during first close")
        # Release a possible erroneous second client too, so the literal event
        # assertions catch the duplicate instead of failing on a fixture timeout.
        os.write(fds[2], b"release\nrelease\n")
        assert terminal.finish() == 130
        names = [name for name, _ in _events(env)]
        assert names.count("lease-open") == 1, names
        if failure in {"monitor-once", "unknown-once"}:
            assert names.count("lease-close") == 2, names
            assert _lines(clients) == ["start", "start", "success"]
        elif failure == "fenced":
            assert names.count("lease-close") == 1, names
            assert _lines(clients) == ["start"]
            assert "close_failure_reason=lease-fenced" in terminal.output.decode(errors="replace")
        else:
            assert names.count("lease-close") == 1, names
            assert _lines(clients) == ["start", "success"]
        if failure == "monitor-once":
            assert "waiting for Monitor API to recover" in terminal.output.decode(errors="replace")
        wait_until(lambda: not _test_processes(tmp_path), timeout=5, message="native driver cleanup")
        _assert_no_test_processes(tmp_path)
    finally:
        terminal.close()
        for fd in fds:
            os.close(fd)


@pytest.mark.usefixtures("default_hup")
def test_driver_group_hup_duplicate_lease_close_is_idempotent(tmp_path: Path) -> None:
    """Group HUP and the waiter relay can both close the same fenced lease."""
    from lu_machinery.session_streams.db import SessionStreamDatabase
    from lu_machinery.session_streams.model import LeaseHolder, SessionState
    from lu_machinery.session_streams.store import SessionStreamStore
    from lu_machinery.session_supervisor import SessionSupervisor

    terminal, env = _signal_session(tmp_path, "start-claude-driver.sh", "--epic", "devops")
    try:
        job = int(next(line.split()[1] for line in _lines(terminal.status) if line.startswith("job ")))
        os.killpg(job, signal.SIGHUP)
        assert terminal.finish() == 129, terminal.output.decode(errors="replace")
    finally:
        terminal.close()
    names = [name for name, _ in _events(env)]
    assert names.count("lease-open") == 1, names
    # Group HUP reaches both the child and waiter. Before #11142, the relayed
    # HUP could interrupt cleanup and make EXIT retry the close. Signal ordering
    # may coalesce delivery; verify repeated closes independently below.
    assert names.count("lease-close") in (1, 2), names

    # Recording calls does not prove their safety. Exercise two closes through
    # the real supervisor/store even when this group delivery produced only one.
    # The second close must neither append another release nor close a successor.
    store = SessionStreamStore(SessionStreamDatabase(tmp_path / "streams.sqlite3"))
    supervisor = SessionSupervisor(store, repo_root=REPO)
    holder = LeaseHolder(agent="codex", harness="native-codex", instance_id="hup-test", process_id=os.getpid())
    lease = store.open_session(stream_id="epic:11106", holder=holder, lineage_id="hup-test", ttl_seconds=300)
    assert supervisor.close_driver(role="driver", lease=lease) == "closed"
    closed = store.dump_stream(lease.stream_id)
    assert sum(row["event_type"] == "released" for row in closed["lease_events"]) == 1
    successor = store.open_session(stream_id=lease.stream_id, holder=holder, lineage_id="hup-test", ttl_seconds=300)
    before_duplicate = store.dump_stream(lease.stream_id)
    assert supervisor.close_driver(role="driver", lease=lease) == "closed"
    assert store.dump_stream(lease.stream_id) == before_duplicate
    assert store.session_state(lease.stream_id, lease.session_id) is SessionState.CLOSED
    assert store.session_state(successor.stream_id, successor.session_id) is SessionState.OPEN


def test_driver_quit_is_not_relayed_or_used_to_replace_provider_status(tmp_path: Path) -> None:
    terminal, env = _signal_session(tmp_path, "start-claude-driver.sh", "--epic", "devops")
    try:
        job = int(next(line.split()[1] for line in _lines(terminal.status) if line.startswith("job ")))
        os.kill(job, signal.SIGQUIT)
        terminal.send(b"after quit\n")
        terminal.wait_for(lambda: "LINE after quit" in _signal_log(env), "input after ignored QUIT")
        terminal.send(b"done\n")
        assert terminal.finish() == PROVIDER_RC, terminal.output.decode(errors="replace")
    finally:
        terminal.close()
    assert "QUIT" not in _signal_log(env)
    assert f"rc={PROVIDER_RC} signal=none " in terminal.output.decode(errors="replace")
    names = [name for name, _ in _events(env)]
    assert names.count("lease-open") == names.count("lease-close") == 1


def test_driver_keyboard_interrupt_reaches_the_provider_exactly_once(tmp_path: Path) -> None:
    """Detect a dropped or duplicate Ctrl-C after the real forwarding decision."""
    root, env = _checkout(tmp_path)
    gate = tmp_path / "allow-forwarding"
    decision = tmp_path / "forwarding-finished"
    os.mkfifo(gate)
    env.update(TEST_FORWARD_GATE=str(gate), TEST_FORWARD_DECISION=str(decision))

    core = root / MACHINERY / "lib/launcher_core.sh"
    body = core.read_text()
    before_forward = '    if [ "$signal" != INT ] || ! launcher_driver_child_in_foreground "$LC_DRIVER_CHILD_PID"; then\n'
    after_forward = '      kill -s "$signal" "$LC_DRIVER_CHILD_PID" 2>/dev/null || true\n    fi\n'
    assert body.count(before_forward) == body.count(after_forward) == 1
    # Hold the supervisor before its actual decision until the provider has
    # consumed the terminal INT. Standard signals can coalesce while pending.
    body = body.replace(
        before_forward,
        f'    IFS= read -r -t {DEADLINE_S} _ < "$TEST_FORWARD_GATE" || return 98\n' + before_forward,
    )
    body = body.replace(after_forward, after_forward + '    : > "$TEST_FORWARD_DECISION"\n')
    _write(core, body)

    provider = _write(root / "signal-provider.py", r"""
import os
import signal
import sys

interrupt = {signal.SIGINT}
signal.pthread_sigmask(signal.SIG_BLOCK, interrupt)
assert os.tcgetpgrp(0) == os.getpgrp()
with open(os.environ["TEST_SIGNAL_LOG"], "w", buffering=1) as log:
    print("ready", file=log)
    signal.sigwait(interrupt)
    print("INT", file=log)
    assert sys.stdin.readline() == "done\n"
    if signal.sigtimedwait(interrupt, 0) is not None:
        print("INT", file=log)
sys.exit(42)
""")
    env["TEST_PROVIDER"] = str(_write(
        root / "signal-provider.sh",
        f"#!/bin/bash\nexec {shlex.quote(sys.executable)} -I {shlex.quote(str(provider))}\n",
        0o755,
    ))
    gate_fd = os.open(gate, os.O_RDWR | os.O_NONBLOCK)
    terminal = None
    try:
        terminal = _Terminal(
            tmp_path, ["bash", str(root / "start-claude-driver.sh"), "--epic", "devops"], env, root
        )
        terminal.wait_for(lambda: "ready" in _signal_log(env), "provider readiness")
        terminal.send(b"\x03")
        terminal.wait_for(lambda: "INT" in _signal_log(env), "terminal INT")
        os.write(gate_fd, b"release\n")
        terminal.wait_for(decision.exists, "supervisor forwarding decision")
        terminal.send(b"done\n")
        assert terminal.finish() == 130
        assert _signal_log(env) == ["ready", "INT"]
    finally:
        if terminal is not None:
            terminal.close()
        os.close(gate_fd)


# --- Live containment (opt-in) -----------------------------------------------


def _throwaway_scope(slice_name: str, *argv: str) -> list[str]:
    return [
        "systemd-run", "--user", "--scope", "--quiet", "--collect",
        f"--unit=lu-containment-test-{uuid.uuid4().hex}.scope", f"--slice={slice_name}",
        f"--property=MemoryHigh={SOAK_HIGH}", f"--property=MemoryMax={SOAK_MAX}",
        "--property=MemorySwapMax=0", "--", *argv,
    ]


@pytest.mark.parametrize("session", ["interactive", "driver-provider", "driver-launcher", "nested"])
@pytest.mark.timeout(SOAK_TIMEOUT + 120)
def test_bounded_live_interactive_scope_soak(tmp_path: Path, session: str) -> None:
    """Only the allocating scope hits OOM, with exit and lease behavior by victim."""
    require_soak_opt_in()
    root, _ = _checkout(tmp_path)
    # The production helper and manager, rather than the fake kernel/manager.
    helper = installed_machinery().directory / "lib/driver_scope.sh"
    shutil.copy2(helper, root / MACHINERY / "lib/driver_scope.sh")
    # Keep the mock watcher alive until the driver stops it. A five-minute
    # timer can end the driver before the throttled allocator reaches its cap.
    _write(root / MACHINERY / "ai_agent_bridge/inbox_watch.sh", "#!/bin/bash\nexec sleep infinity\n", 0o755)
    hog, proof = soak_hog(tmp_path)
    provider = _write(
        root / "provider.sh",
        f"#!/usr/bin/env bash\nexec {shlex.quote(sys.executable)} {shlex.quote(str(hog))}\n",
        0o755,
    )
    env = {
        **soak_environment(),
        "HOME": str(tmp_path / "home"),
        "LAUNCHER_DRY_RUN": "0",
        # The recording stand-ins read the real cgroup of the shell recording.
        "FAKE_CGROUP": "/proc/self/cgroup",
        "TEST_EVENTS": str(tmp_path / "events"),
        "TEST_IDENTITY": str(tmp_path / "identity"),
        "TEST_ARGV": str(tmp_path / "argv"),
        "TEST_PROVIDER": str(provider),
        "LEARN_UKRAINIAN_PYTHON": str(root / ".venv/bin/python"),
        "LU_PRODUCT_ROOT": str(root),
    }
    wrapper = "start-claude.sh" if session == "interactive" else "start-claude-driver.sh"
    if session == "driver-launcher":
        # Exec the hog as the in-scope lease owner, with its provider still running.
        env["TEST_LAUNCHER_HOG"] = str(provider)
        env["TEST_PROVIDER"] = str(_write(
            root / "idle-provider.sh",
            "#!/bin/bash\n" + _EVENT + "lu_test_event provider-ready\nexec sleep infinity\n",
            0o755,
        ))
        adapter = root / MACHINERY / "launchers/claude.sh"
        with adapter.open("a", encoding="utf-8") as stream:
            stream.write('\nlauncher_driver_wait_hook() { exec "$TEST_LAUNCHER_HOG"; }\n')
    if session == "nested":
        # The outer provider launches a second session from inside its driver scope.
        env["TEST_PROVIDER"] = str(_write(
            root / "nested-provider.sh",
            "#!/bin/bash\n"
            f"TEST_PROVIDER={shlex.quote(str(provider))} exec bash {shlex.quote(str(root / 'start-claude.sh'))}\n",
            0o755,
        ))
    args = [] if session == "interactive" else ["--epic", "devops"]
    # Dispatch workers cannot launch directly from lu-dispatch.slice. The
    # test's caller also gets a temporary cap in the verified parent pool.
    argv = _throwaway_scope("lu.slice", "bash", str(root / wrapper), *args)
    result, receipt = run_live_soak(argv, root, env, proof)
    expected_rc = -signal.SIGKILL if session == "interactive" else 128 + signal.SIGKILL
    assert result.returncode == expected_rc, result.stdout + result.stderr
    unit = str(receipt["unit"])
    events = _events(env)
    names = [name for name, _ in events]
    if session == "interactive":
        assert unit.startswith("lu-interactive-claude-claude-")
        assert not [name for name in names if name.startswith(("lease-", "rollover-", "publish"))]
    else:
        assert names.count("lease-open") == 1, events
        assert names.count("lease-close") == (session != "driver-launcher"), events
        assert names.count("exec") == (2 if session == "nested" else 1), events
        if session == "driver-launcher":
            assert names.count("provider-ready") == 1, events
    if session == "nested":
        parent = next(cgroup for name, cgroup in events if name == "lease-open")
        assert parent.startswith("lu-driver-claude-devops-")
        assert unit.startswith("lu-interactive-claude-claude-")
        assert {cgroup for name, cgroup in events if name == "exec"} == {parent, unit}
        assert events.index(("exec", parent)) < events.index(("exec", unit)) < events.index(("lease-close", parent))
    else:
        assert {cgroup for _, cgroup in events} == {unit}, events


@pytest.mark.timeout(SOAK_TIMEOUT + 120)
def test_bounded_live_detached_job_scope_soak(tmp_path: Path) -> None:
    """A detached workload breaches its own cap after the real limits check."""
    require_soak_opt_in()
    hog, proof = soak_hog(tmp_path)
    helper = installed_machinery().directory / "lib/job_memory_scope.sh"
    argv = _throwaway_scope("lu.slice", "bash", str(helper), str(SOAK_MAX), "--", sys.executable, str(hog))
    result, receipt = run_live_soak(argv, tmp_path, soak_environment(), proof)
    assert result.returncode == -signal.SIGKILL, result.stdout + result.stderr
    assert f"--unit={receipt['unit']}" in argv
