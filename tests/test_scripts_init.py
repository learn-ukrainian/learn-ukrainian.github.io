"""Regression test for product bootstrap root-binding under host context (#1778)."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_INIT = REPO_ROOT / "scripts" / "__init__.py"
SCRIPTS_DISPATCH = REPO_ROOT / "scripts" / "dispatch.py"

_PROBE = """
import json, os, sys
from pathlib import Path
from lu_machinery import host_context
from lu_machinery.common import repo_root

checkout, missing_default = sys.argv[1], sys.argv[2]
if missing_default:
    host_context.DEFAULT_PATH = Path(missing_default)
sys.path.insert(0, checkout)

import scripts  # noqa: F401

state_error = None
resolved_state = None
try:
    resolved_state = str(repo_root.state_root())
except repo_root.StateRootError as exc:
    state_error = str(exc)

print(json.dumps({
    "product_root": os.environ.get("LU_PRODUCT_ROOT"),
    "primary_alias": os.environ.get("LEARN_UKRAINIAN_PRIMARY_REPO_ROOT"),
    "primary_env": os.environ.get("LU_PRIMARY_REPO_ROOT"),
    "state_root": resolved_state,
    "state_error": state_error,
}))
"""


def _git(cwd: Path, *args: str) -> None:
    env = {k: v for k, v in os.environ.items() if k in {"PATH", "HOME", "LANG", "LC_ALL"}}
    subprocess.run(
        ["git", "-C", str(cwd), *args],
        check=True,
        capture_output=True,
        env=env,
        timeout=30,
    )


def _write_binding(base: Path, *, machinery: Path, product: Path, state_root: Path) -> Path:
    unused = base / "unused-cto"
    binding = base / "host.v1.json"
    binding.write_text(
        json.dumps(
            {
                "schema": "machinery.host.v1",
                "state_root": str(state_root),
                "runtime": {"python": sys.executable, "lu_machinery": "fixture", "wheel_sha256": "0" * 64},
                "repos": {"machinery": str(machinery), "public": str(product)},
                "products": {"public": {"repo": "public", "python": sys.executable}},
                "default_product": "public",
                "private_tools": {},
                "cto": {"workspace": str(unused), "starter": str(unused / "start"), "config_dir": str(unused)},
                "selector_file": str(base / "unused-selector.yaml"),
                "monitor_url": "http://127.0.0.1:9",
            }
        ),
        encoding="utf-8",
    )
    binding.chmod(0o600)
    return binding


@pytest.mark.parametrize(
    "case",
    [
        "bound_worktree",
        "bound_unregistered",
        "bound_unregistered_inherited_primary",
        "bound_unregistered_linked_worktree",
        "unbound_worktree",
        "bound_dispatch_worktree",
        "bound_dispatch_unregistered_linked_worktree",
    ],
)
def test_product_import_sets_shared_state_anchor_on_bound_host(tmp_path: Path, case: str) -> None:
    """Defect class: product import sets the shared-state anchor on a bound host."""
    base = tmp_path.resolve()
    machinery = base / "machinery"
    machinery.mkdir()
    _git(machinery, "init", "-q", "-b", "main")

    product = base / "product"
    (product / "scripts").mkdir(parents=True)
    shutil.copyfile(SCRIPTS_INIT, product / "scripts" / "__init__.py")
    shutil.copyfile(SCRIPTS_DISPATCH, product / "scripts" / "dispatch.py")
    _git(product, "init", "-q", "-b", "main")
    _git(product, "config", "user.email", "test@example.com")
    _git(product, "config", "user.name", "Test")
    _git(product, "add", "scripts/__init__.py", "scripts/dispatch.py")
    _git(product, "commit", "-q", "-m", "init")

    worktree = product / ".worktrees" / "dispatch" / "agy" / "task"
    _git(product, "worktree", "add", "-q", "-b", "agy/task", str(worktree))

    dev_worktree = base / "dev-linked-worktree"
    _git(product, "worktree", "add", "-q", "-b", "dev/outside-dispatch", str(dev_worktree))

    unregistered = base / "unregistered"
    (unregistered / "scripts").mkdir(parents=True)
    shutil.copyfile(SCRIPTS_INIT, unregistered / "scripts" / "__init__.py")

    state_root = base / "host-state"
    state_root.mkdir(mode=0o700)
    binding = _write_binding(base, machinery=machinery, product=product, state_root=state_root)

    env = {k: v for k, v in os.environ.items() if k in {"PATH", "HOME", "LANG", "LC_ALL"}}

    if case in {"bound_dispatch_worktree", "bound_dispatch_unregistered_linked_worktree"}:
        checkout = worktree if case == "bound_dispatch_worktree" else dev_worktree
        env["LU_HOST_CONTEXT"] = str(binding)
        proc = subprocess.run(
            [sys.executable, str(checkout / "scripts" / "dispatch.py"), "list"],
            cwd=checkout,
            env=env,
            capture_output=True,
            text=True,
            check=False,
            timeout=30,
        )
        if case == "bound_dispatch_worktree":
            assert proc.returncode == 0, proc.stderr
        else:
            assert proc.returncode == 2
            assert "LU_PRODUCT_ROOT disagrees with host context" in proc.stderr
        return

    if case == "bound_worktree":
        checkout = worktree
        env["LU_HOST_CONTEXT"] = str(binding)
        missing_default = ""
    elif case == "bound_unregistered":
        checkout = unregistered
        env["LU_HOST_CONTEXT"] = str(binding)
        missing_default = ""
    elif case == "bound_unregistered_inherited_primary":
        checkout = unregistered
        env["LU_HOST_CONTEXT"] = str(binding)
        env["LU_PRODUCT_ROOT"] = str(product)
        missing_default = ""
    elif case == "bound_unregistered_linked_worktree":
        checkout = dev_worktree
        env["LU_HOST_CONTEXT"] = str(binding)
        missing_default = ""
    else:
        checkout = worktree
        missing_default = str(base / "absent-host.v1.json")

    proc = subprocess.run(
        [sys.executable, "-I", "-c", _PROBE, str(checkout), missing_default],
        cwd=checkout,
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert proc.returncode == 0, proc.stderr
    result = json.loads(proc.stdout)

    assert result["product_root"] == str(checkout)
    assert result["primary_env"] is None
    if case == "bound_worktree":
        assert result["primary_alias"] is None
        assert result["state_error"] is None
        assert result["state_root"] == str(state_root)
    elif case in {
        "bound_unregistered",
        "bound_unregistered_inherited_primary",
        "bound_unregistered_linked_worktree",
    }:
        assert result["primary_alias"] is None
        assert result["state_root"] is None
        assert result["state_error"] == "LU_PRODUCT_ROOT disagrees with host context"
    else:
        assert result["primary_alias"] == str(product)
