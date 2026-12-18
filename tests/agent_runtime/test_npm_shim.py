"""The agent npm/npx shim refuses non-read-only calls in a worktree whose node_modules links outward (#9460).

Each scratch layout mirrors a dispatch worktree: a real git primary checkout with
real ``node_modules`` and ``site/node_modules`` holding a sentinel file, and a
``git worktree`` under ``.worktrees/dispatch/`` whose folders are symlinks to
them. A fake ``npm``/``npx`` behind the shim records each call, exits early on
``--version``/``--help`` like npm, and for tree-writing commands empties the
target ``node_modules`` the way ``npm ci`` does; no network and no real install
is involved. The real ``npm`` runs offline and only against scratch
directories: harmless commands, and in the unguarded controls a real
``npm ci`` that empties the scratch sentinel folder.

Failing-before proof: every refusal test asserts the fake was never invoked and
the sentinel survived. Without the shim (``test_unguarded_fake_npm_destroys_the_sentinel``)
the same calls reach the fake and the sentinel is deleted.

The fake itself refuses (#10417) unless ``FAKE_NPM_SAFE_ROOT`` resolves and the
target ``node_modules`` is that directory or strictly inside it. ``FAKE_RUN_ACTION``
may only be ``nested-ci``; any other non-empty value exits 99 and runs nothing.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Sequence
from importlib.resources import files
from pathlib import Path

import pytest
from lu_machinery.agent_runtime import npm_guard
from lu_machinery.common.scratch import ensure_scratch_root

_HAS_FETCH_GUARD = hasattr(npm_guard, "fetch_refusal")

REPO_ROOT = Path(__file__).resolve().parents[2]
# The installed release's shims, guard and interpreter library. Layouts copy them into a
# scratch package directory, as installed: <root>/lu_machinery/{agent_runtime,lib}/.
RELEASE_PACKAGE = Path(str(files("lu_machinery")))
SHIM_SOURCE = RELEASE_PACKAGE / "agent_runtime" / "shims" / "npm"
NPX_SOURCE = SHIM_SOURCE.parent / "npx"
GUARD_SOURCE = RELEASE_PACKAGE / "agent_runtime" / "npm_guard.py"
INTERPRETER_LIBRARY = RELEASE_PACKAGE / "lib" / "project_interpreter.sh"
SENTINEL = "sentinel.txt"
# Ancestor -> "has an outward node_modules link". Parents repeat across tests.
_OUTWARD_ANCESTOR: dict[Path, bool] = {}

FAKE_TOOL = r"""#!/usr/bin/env bash
# Fake npm/npx: log the call, exit early on version/help, emulate `npm ci` emptying its target.
# After parsing, refuse unless FAKE_NPM_SAFE_ROOT resolves and target/node_modules is that
# directory or strictly inside it on a component boundary. Nothing is deleted otherwise.
# FAKE_RUN_ACTION=nested-ci is the only run action; any other non-empty value exits 99.
tool="$(basename "$0")"
printf '%s\t%s\t%s\n' "$tool" "$PWD" "$*" >> "$FAKE_NPM_LOG"
# Like npm, the default prefix is the nearest directory holding package.json or node_modules.
target="$PWD"
while [[ "$target" != / && ! -e "$target/package.json" && ! -e "$target/node_modules" ]]; do
  target="$(dirname "$target")"
done
[[ "$target" == / ]] && target="$PWD"
command=""
args=("$@")
for ((i = 0; i < ${#args[@]}; i++)); do
  case "${args[$i]}" in
    --version | -v | --help | -h) echo "fake-$tool-stdout $*"; exit 0 ;;
    --prefix | -C) target="${args[$((i + 1))]}"; i=$((i + 1)) ;;
    --prefix=* | -C=*) target="${args[$i]#*=}" ;;
    -*) ;;
    *) [[ -z "$command" ]] && command="${args[$i]}" ;;
  esac
done
_fake_refuse() {
  echo "fake-npm refused: $1" >&2
  exit 99
}
# $(...) strips every trailing newline. A sentinel after realpath keeps a
# directory whose name ends in a newline distinct from the name without it.
_capture_canonical() {
  local captured
  if ! captured=$(realpath -- "$2" 2>/dev/null && printf x); then
    return 1
  fi
  captured=${captured%x}
  captured=${captured%$'\n'}
  printf -v "$1" '%s' "$captured"
}
safe="${FAKE_NPM_SAFE_ROOT-}"
if [[ -z "$safe" ]]; then
  _fake_refuse "FAKE_NPM_SAFE_ROOT is unset or empty"
fi
if ! _capture_canonical root "$safe"; then
  _fake_refuse "FAKE_NPM_SAFE_ROOT does not resolve"
fi
if ! _capture_canonical real "$target/node_modules"; then
  _fake_refuse "node_modules does not resolve"
fi
# Component boundary: `<root>-other` must not match `<root>/*`.
if [[ "$real" == "$root" || "$real" == "$root"/* ]]; then
  :
else
  _fake_refuse "node_modules is outside FAKE_NPM_SAFE_ROOT"
fi
if [[ "$tool" == "npm" ]]; then
  case "$command" in
    ci | install | i | update | prune | dedupe | uninstall)
      rm -rf "$target"/node_modules/* "$target"/node_modules/.[!.]* 2>/dev/null
      ;;
    run)
      action="${FAKE_RUN_ACTION-}"
      if [[ -n "$action" ]]; then
        if [[ "$action" != "nested-ci" ]]; then
          _fake_refuse "FAKE_RUN_ACTION is not allowed"
        fi
        npm ci
        exit $?
      fi
      ;;
  esac
fi
echo "fake-$tool-stdout $*"
echo "fake-$tool-stderr" >&2
exit "${FAKE_NPM_EXIT:-0}"
"""

# The issue's denominator: every command at every location.
DENOMINATOR = [
    ["ci"],
    ["install"],
    ["i"],
    ["update"],
    ["prune"],
    ["dedupe"],
    ["uninstall", "left-pad"],
]

# npm aliases, abbreviations and other tree-writing commands, at root and site/.
EQUIVALENTS = [
    ["ci", "--ignore-scripts"],
    ["clean-install"],
    ["install-ci-test"],
    ["add", "left-pad"],
    ["rm", "left-pad"],
    ["up"],
    ["upgrade"],
    ["inst"],
    ["isntall"],
    ["dedu"],
    ["installTest"],
    ["rebuild"],
    ["link"],
    ["audit", "fix"],
    ["--loglevel", "info", "install"],
    ["--logl", "info", "ci"],
    ["--no-audit", "ci"],
    ["--", "ci"],
    ["--cache", "x", "inst"],
]

# Locations: (cwd relative to the worktree, extra args placing the target).
LOCATIONS = {
    "root": (".", []),
    "site": ("site", []),
    "site-subdir": ("site/src", []),
    "workspace-member": ("packages/kit", []),
    "prefix-space": (".", ["--prefix", "site"]),
    "prefix-eq": (".", ["--prefix=site"]),
    "C-space": (".", ["-C", "site"]),
    "C-eq": (".", ["-C=site"]),
    "prefix-up-to-root": ("site", ["--prefix", ".."]),
    "C-up-to-root": ("site/src", ["-C", "../.."]),
    "workspace-name": (".", ["--workspace", "@lu/kit"]),
    "workspace-path": (".", ["-w", "packages/kit"]),
    "workspaces-all": (".", ["--workspaces"]),
    "workspace-site": (".", ["--workspace=site"]),
}

# Held-out shapes from the independent review: each made real npm delete the
# sentinel past the previous, argument-parsing guard. (args, env, cwd, package.json override)
REVIEW_BYPASSES = {
    "env-location-GLOBAL": (["ci"], {"NPM_CONFIG_LOCATION": "GLOBAL"}, "."),
    "prefix-whitespace": (["ci", "--prefix= site "], {}, "."),
    "prefix-env-substitution": (["ci", "--prefix=${TARGET}"], {"TARGET": "site"}, "."),
    "extglob-workspace-member": (["ci"], {}, "packages/kit"),
    "git-dir-redirect": (["ci"], {"GIT_DIR": "/nonexistent"}, "site"),
    "version-switched-off": (["--version", "false", "ci"], {}, "."),
    "usage-switched-off": (["--help", "--no-usage", "ci"], {}, "."),
    "version-as-option-value": (["--cache", "--version", "ci"], {}, "."),
    "value-option-as-option-value": (["--cache", "--prefix", "inst", "run", "build"], {}, "."),
}

# Legitimate global installs: npm would not touch the worktree, but the guard no
# longer predicts that, so they are refused while the link exists.
GLOBAL_SHAPES = {
    "-g": (["install", "-g", "left-pad"], {}),
    "global-false-location-global": (["install", "--global=false", "--location=global", "left-pad"], {}),
    "env-global-location-project": (["install", "--location=project", "left-pad"], {"npm_config_global": "true"}),
    "npmrc-global": (["install", "left-pad"], {}),
}

# Clearly read-only calls that run in a protected worktree.
READ_ONLY = [
    [],
    ["ls"],
    ["ls", "--all"],
    ["run", "build"],
    ["run", "build", "--", "--watch"],
    ["test"],
    ["start"],
    ["view", "left-pad"],
    ["info", "left-pad", "version"],
    ["outdated"],
    ["explain", "left-pad"],
    ["audit"],
    ["audit", "--json"],
    ["config", "get", "registry"],
    ["config", "list"],
    ["cache", "verify"],
    ["version"],
    ["help", "ls"],
    ["root"],
    ["doctor"],
    ["--prefix", "site", "run", "build"],
    ["-C", "site", "run", "build"],
    ["-w", "site", "run", "build"],
    ["--prefix=site", "run", "build"],
    ["test", "--loglevel=warn"],
    ["--version"],
    ["-v"],
    ["--help"],
    ["ci", "--version"],
    ["--version", "ci"],
    ["install", "--help"],
    ["ci", "-h"],
    ["exec", "--version"],
]

# Read-only in npm but not provably so without npm's tables: refused, with a reason.
FALSE_REFUSALS = {
    "view-ci": (["view", "ci"], "`ci` is an npm command that rewrites node_modules"),
    "help-install": (["help", "install"], "`install` is an npm command"),
    "run-ci": (["run", "ci"], "`ci` is an npm command"),
    "bare-option-before-command": (["--json", "run", "build"], "could not tell whether `build`"),
    "unknown-command": (["pkg", "get", "name"], "`pkg` is not on the guard's read-only allowlist"),
    "version-bump": (["version", "patch"], "`version patch` is not on the guard's read-only allowlist"),
    "config-set": (["config", "set", "x=y"], "`config set` is not on the guard's read-only allowlist"),
    # Adapted for the closed exec rule: the unknown option itself now refuses.
    "exec-after-bare-option": (["--json", "exec", "vitest"], "`--json` is refused"),
}

# Exact npm argument vectors in EQUIVALENTS / FALSE_REFUSALS / ANYTHING that
# C-12064 fetch_refusal intercepts in every directory (including real node_modules)
# because `x` or `exec` appears as a candidate subcommand.
C12064_PRE_LINK_NPM_ARGS: frozenset[tuple[str, ...]] = frozenset(
    {
        ("--cache", "x", "inst"),
        ("--json", "exec", "vitest"),
    }
)

# The retired Claude npx fallback stays refused even with its former settings and prompt.
CLAUDE_FALLBACK = [
    "@anthropic-ai/claude-code@latest",
    "-p",
    "--settings",
    '{"hooks":{"PreToolUse":[{"command":"/opt/tools/npm guard"}]}}',
    "--output-format",
    "stream-json",
    "--verbose",
    "--",
    "Fix the build: run npm ci, then /usr/bin/npm install and yarn add x.",
]

# Safe local-bin npx and npm exec calls running an allowlisted program with
# --no / --no-install (C-12064): they execute the local node_modules/.bin
# binary without fetching remote packages or rewriting node_modules.
LAUNCHES = [
    ("npm", ["--prefix", "site", "exec", "--no", "--", "vitest", "run"]),
    ("npm", ["--prefix", "site", "exec", "--no", "--", "vitest", "run", "-t", "adds it"]),
    ("npm", ["--prefix", "site", "exec", "--no", "--", "tsc", "--noEmit"]),
    ("npm", ["--prefix", "site", "exec", "--no", "--", "playwright", "test", "e2e/atlas-practice.spec.ts"]),
    ("npm", ["--prefix=site", "exec", "--no-install", "--no-fund", "--", "tsc", "--noEmit"]),
    ("npm", ["-C", "site", "x", "--no", "--", "vitest", "run"]),
    ("npx", ["--no", "--", "playwright", "--version"]),
    ("npx", ["--no", "--", "playwright", "test", "ui-policy"]),
    ("npx", ["--no", "--", "vitest"]),
    ("npx", ["--no", "--", "vitest", "-c", "vitest.config.ts"]),
    ("npx", ["--no-install", "vitest", "run", "--reporter=verbose"]),
    ("npx", ["--no-install", "--no-fund", "--", "vitest", "run"]),
    ("npx", ["--no", "--", "tsc", "--noEmit"]),
    ("npx", ["--no", "--", "markdownlint-cli2", "docs/README.md"]),
]

CLAUDE_NPX_REFUSALS = {
    "claude-unversioned": ["@anthropic-ai/claude-code", "--version"],
    "claude-latest": ["@anthropic-ai/claude-code@latest", "--version"],
    "claude-former-fallback": CLAUDE_FALLBACK,
}

# The independent review's reproductions: real npm resolved the escaped shell
# text to `npm ci` and emptied the shared folder past the text-classifying guard.
ESCAPED_NPM_CI = "/usr/bin/n\\pm c\\i --ignore-scripts --no-audit --no-fund"
REVIEW_SHELL_CALLS = {
    "npm-exec-c": ("npm", ["exec", "-c", ESCAPED_NPM_CI]),
    "npm-exec-call-eq": ("npm", ["exec", f"--call={ESCAPED_NPM_CI}"]),
    "npx-c": ("npx", ["-c", ESCAPED_NPM_CI]),
    "npx-call-eq": ("npx", [f"--call={ESCAPED_NPM_CI}"]),
}

# Outward-link allowlist & program-argument refusals (#9460): pass --no -- with a
# local node_modules/.bin/<tool> present so both 0.1.137 and C-12064 reach the
# linked-worktree allowlist / argument check and refuse with #9460.
# Tuple: (tool, args, expected_reason, extra_local_bin_to_populate_or_None).
LINK_ALLOWLIST_LAUNCH_REFUSALS: dict[str, tuple[str, list[str], str, str | None]] = {
    "npx-sh-c": ("npx", ["--no", "--", "sh", "-c", "npm ci"], "`sh` is not on the allowlist", "sh"),
    "npx-bash-c": ("npx", ["--no", "--", "bash", "-c", "npm ci"], "`bash` is not on the allowlist", "bash"),
    "exec-bash-c": (
        "npm",
        ["exec", "--no", "--", "bash", "-c", "n\\pm c\\i"],
        "`bash` is not on the allowlist",
        "bash",
    ),
    "npx-dash-c": ("npx", ["--no", "--", "dash", "-c", "npm ci"], "`dash` is not on the allowlist", "dash"),
    "npx-node-e": (
        "npx",
        ["--no", "--", "node", "-e", "require('child_process').execSync('npm ci')"],
        "`node` is not on",
        "node",
    ),
    "npx-env-npm-ci": ("npx", ["--no", "--", "env", "npm", "ci"], "`env` is not on the allowlist", "env"),
    "exec-env-npm-ci": ("npm", ["exec", "--no", "--", "env", "npm", "ci"], "`env` is not on the allowlist", "env"),
    "npx-python": (
        "npx",
        ["--no", "--", "python3", "-c", "import os; os.system('npm ci')"],
        "`python3` is not on",
        "python3",
    ),
    "npx-npm-ci": ("npx", ["--no", "--", "npm", "ci"], "`npm` is not on the allowlist", "npm"),
    "npx-npx": ("npx", ["--no", "--", "npx", "pnpm"], "`npx` is not on the allowlist", "npx"),
    "npx-corepack": ("npx", ["--no", "--", "corepack", "pnpm", "i"], "`corepack` is not on the allowlist", "corepack"),
    "npx-yarn": ("npx", ["--no", "--", "yarn"], "`yarn` is not on the allowlist", "yarn"),
    "npx-bun": ("npx", ["--no", "--", "bun", "x", "vite"], "`bun` is not on the allowlist", "bun"),
    "npx-deno": ("npx", ["--no", "--", "deno", "run", "npm:npm", "ci"], "`deno` is not on the allowlist", "deno"),
    "exec-pnpm-install": ("npm", ["exec", "--no", "--", "pnpm", "install"], "`pnpm` is not on the allowlist", "pnpm"),
    "x-npm-ci": ("npm", ["x", "--no", "--", "npm", "ci"], "`npm` is not on the allowlist", "npm"),
    "npx-allowed-program-install-word": (
        "npx",
        ["--no", "--", "vitest", "install"],
        "`install` is an install word",
        None,
    ),
    "npx-allowed-program-names-npm": (
        "npx",
        ["--no", "--", "vitest", "--config=/usr/bin/npm"],
        "`--config=/usr/bin/npm` names a",
        None,
    ),
    "exec-prefix-install-word": (
        "npm",
        ["--prefix", "site", "exec", "--no", "--", "vitest", "ci"],
        "`ci` is an install word",
        None,
    ),
}

# Pre-link option, spec, and bare-call refusals: refused by C-12064 fetch_refusal
# before the outward-link check when present, and by the #9460 guard on 0.1.137.
# Tuple: (tool, args, legacy_reason, fetch_reason).
PRE_LINK_LAUNCH_REFUSALS: dict[str, tuple[str, list[str], str, str]] = {
    **{
        f"review-{case}": (tool, args, "is refused: as its own options", "is refused: as its own options")
        for case, (tool, args) in REVIEW_SHELL_CALLS.items()
    },
    "npx-p-npm": ("npx", ["-p", "npm", "npm", "ci"], "`-p` is refused", "`-p` is refused"),
    "npx-package-eq": ("npx", ["--package=npm@10", "npm", "ci"], "`--package` is refused", "`--package` is refused"),
    "npx-yes-npm-ci": ("npx", ["--yes", "npm", "ci"], "`npm` is not on the allowlist", "`--yes` is refused"),
    "npx-npm-version-spec": (
        "npx",
        ["npm@10", "install"],
        "`npm@10` is not on the allowlist",
        "`npm@10` is not a bare local binary name",
    ),
    "npx-absolute-npm": (
        "npx",
        ["/usr/bin/npm", "ci"],
        "`/usr/bin/npm` is not on the allowlist",
        "`/usr/bin/npm` is not a bare local binary name",
    ),
    "npx-escaped-npm": (
        "npx",
        ["/usr/bin/n\\pm", "c\\i"],
        "`/usr/bin/n\\pm` is not on the allowlist",
        "`/usr/bin/n\\pm` is not a bare local binary name",
    ),
    "npx-quoted-npm": (
        "npx",
        ["'npm'", "ci"],
        "`'npm'` is not on the allowlist",
        "`'npm'` is not a bare local binary name",
    ),
    "npx-ansi-c-quoted": ("npx", ["-c", "$'\\x6epm' ci"], "`-c` is refused", "`-c` is refused"),
    "npx-parameter-expansion": ("npx", ["-c", "x=npm; ${x} ci"], "`-c` is refused", "`-c` is refused"),
    "npx-command-substitution": ("npx", ["--call", "$(printf npm) ci"], "`--call` is refused", "`--call` is refused"),
    "npx-eval": ("npx", ["-c", "eval 'n''pm ci'"], "`-c` is refused", "`-c` is refused"),
    "npx-shell-option": ("npx", ["--shell=/bin/sh", "vitest"], "`--shell` is refused", "`--shell` is refused"),
    "npx-script-shell": (
        "npx",
        ["--script-shell", "/usr/bin/npm", "vitest"],
        "`--script-shell` is refused",
        "`--script-shell` is refused",
    ),
    "npx-node-options": (
        "npx",
        ["--node-options=--require=./x.js", "vitest"],
        "`--node-options` is refused",
        "`--node-options` is refused",
    ),
    "npx-unknown-option": (
        "npx",
        ["--loglevel", "silent", "vitest"],
        "`--loglevel` is refused",
        "`--loglevel` is refused",
    ),
    "npx-terminator-then-shell": (
        "npx",
        ["--", "sh", "-c", "npm ci"],
        "`sh` is not on the allowlist",
        "requires `--no` or `--no-install`",
    ),
    "npx-alias-spec": (
        "npx",
        ["vitest@npm:pnpm"],
        "`vitest@npm:pnpm` is not on the allowlist",
        "`vitest@npm:pnpm` is not a bare local binary name",
    ),
    "npx-git-spec": (
        "npx",
        ["github:someone/vitest"],
        "`github:someone/vitest` is not on the allowlist",
        "`github:someone/vitest` is not a bare local binary name",
    ),
    "npx-foreign-scope": (
        "npx",
        ["@someone/vitest"],
        "`@someone/vitest` is not on the allowlist",
        "`@someone/vitest` is not a bare local binary name",
    ),
    "npx-script-extension": (
        "npx",
        ["./tools/pnpm.cjs", "store", "path"],
        "`./tools/pnpm.cjs` is not on",
        "`./tools/pnpm.cjs` is not a bare local binary name",
    ),
    "npx-version-then-pnpm": (
        "npx",
        ["--version", "pnpm", "install"],
        "`--version` is refused",
        "`--version` is refused",
    ),
    "npx-prefix-swallows-option": (
        "npx",
        ["--prefix", "-c", "npm ci"],
        "`--prefix` must be followed",
        "`--prefix` must be followed",
    ),
    "exec-package-npm": (
        "npm",
        ["exec", "--package=npm", "--", "npm", "ci"],
        "`--package` is refused",
        "`--package` is refused",
    ),
    "exec-call-after-program": ("npm", ["exec", "vitest", "-c", "npm ci"], "`-c` is refused", "`-c` is refused"),
    "exec-call-before-subcommand": ("npm", ["-c", "npm ci", "exec", "vitest"], "`-c` is refused", "`-c` is refused"),
    "exec-without-program": ("npm", ["exec"], "npm exec names no program", "npm exec names no program"),
    "exec-after-read-only-word": (
        "npm",
        ["--json", "exec", "run", "-c", "npm ci"],
        "`--json` is refused",
        "`--json` is refused",
    ),
}


def _write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


def _git(cwd: Path, *args: str) -> None:
    """Run git from ``/usr/bin`` with no inherited config and no detached maintenance.

    ``git worktree add`` creates ``.git/worktrees/<id>`` and only then opens
    ``locked``. ``git worktree prune`` deletes that directory while ``gitdir``
    is still absent, and the open then fails with ENOENT (exit 128). ``git
    commit`` detaches ``maintenance run --auto``, which can run that prune.
    The environment below is replaced, not updated, so a caller's ``GIT_*``,
    ``XDG_*`` or ``LU_*`` cannot point this git at another repository, and
    ``maintenance.auto=false`` stops the detach.
    """
    env = {
        "PATH": "/usr/bin:/bin",
        "HOME": str(cwd),
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
        # An empty value copies no template, so no hook is installed, and it
        # does not need a directory from the parent environment.
        "GIT_TEMPLATE_DIR": "",
        "GIT_CONFIG_COUNT": "3",
        "GIT_CONFIG_KEY_0": "maintenance.auto",
        "GIT_CONFIG_VALUE_0": "false",
        "GIT_CONFIG_KEY_1": "gc.auto",
        "GIT_CONFIG_VALUE_1": "0",
        "GIT_CONFIG_KEY_2": "gc.autodetach",
        "GIT_CONFIG_VALUE_2": "false",
        "GIT_AUTHOR_NAME": "Test",
        "GIT_AUTHOR_EMAIL": "test@example.invalid",
        "GIT_COMMITTER_NAME": "Test",
        "GIT_COMMITTER_EMAIL": "test@example.invalid",
    }
    try:
        subprocess.run(["git", *args], cwd=cwd, env=env, check=True, capture_output=True, timeout=60)
    except subprocess.CalledProcessError as exc:
        exc.add_note(f"fixture git stdout: {exc.stdout!r}")
        exc.add_note(f"fixture git stderr: {exc.stderr!r}")
        raise


def _private_checkout(tmp_path: Path, prefix: str) -> Path:
    """A new directory under ``tmp_path``. Pytest reuses one tmp basename across parameters."""
    return Path(tempfile.mkdtemp(prefix=prefix, dir=tmp_path))


def _populate_local_bins(node_modules_dir: Path, names: Sequence[str]) -> None:
    """Create dummy local executables under ``<node_modules>/.bin/<name>``."""
    bin_dir = node_modules_dir / ".bin"
    bin_dir.mkdir(parents=True, exist_ok=True)
    for name in names:
        target = bin_dir / name
        target.write_text(
            '#!/usr/bin/env bash\nprintf "local-bin:%s:%s\\n" "$(basename "$0")" "$*"\n',
            encoding="utf-8",
        )
        target.chmod(0o755)


def _scratch_checkouts(tmp_path: Path, name: str = "task") -> tuple[Path, Path]:
    """A real primary checkout with real node_modules and a dispatch git worktree named ``name``."""
    primary = _private_checkout(tmp_path, "primary-")
    _git(primary, "init", "-q", "-b", "main")
    _git(primary, "commit", "-q", "--allow-empty", "-m", "init")
    _write_json(primary / "package.json", {"name": "primary", "workspaces": ["packages/*"]})
    for folder in (primary / "node_modules", primary / "site" / "node_modules"):
        folder.mkdir(parents=True)
        (folder / SENTINEL).write_text("keep\n", encoding="utf-8")
        (folder / "dep").mkdir()
        _populate_local_bins(folder, sorted(npm_guard.EXEC_PROGRAMS))

    worktree = primary / ".worktrees" / "dispatch" / "agent" / name
    _git(primary, "worktree", "add", "-q", "--detach", str(worktree))
    _write_json(worktree / "package.json", {"name": "worktree", "workspaces": ["packages/*"]})
    _write_json(worktree / "packages" / "kit" / "package.json", {"name": "@lu/kit"})
    _write_json(worktree / "site" / "package.json", {"name": "site"})
    (worktree / "site" / "src").mkdir()
    return primary, worktree


def _release_ephemeral_layout(layout: dict[str, Path]) -> None:
    """Delete a layout that was allocated outside pytest's temporary directory."""
    ephemeral = layout.get("ephemeral_root")
    if ephemeral is not None:
        shutil.rmtree(ephemeral, ignore_errors=True)


def _ancestor_has_outward_link(path: Path) -> bool:
    cached = _OUTWARD_ANCESTOR.get(path)
    if cached is None:
        cached = bool(npm_guard.outward_links(path))
        _OUTWARD_ANCESTOR[path] = cached
    return cached


def _root_outside_protected_ancestors(preferred_root: Path) -> tuple[Path, bool]:
    """``(directory, delete_when_finished)``.

    ``preferred_root`` is used when no ancestor has an outward ``node_modules``
    link. A basetemp inside a dispatch worktree is protected: the shim walks
    every ancestor, so the fixture is created outside those ancestors instead.
    That directory comes from the managed temp lease. Production shim rules
    are unchanged.
    """
    ancestors = (preferred_root, *preferred_root.parents)
    if not any(_ancestor_has_outward_link(ancestor) for ancestor in ancestors):
        return preferred_root, False
    # The name TMPDIR is what the temp-path lint accepts. Call the scratch
    # root only when TMPDIR is unset, so a bad scratch root cannot reject a
    # usable TMPDIR.
    TMPDIR = os.environ.get("TMPDIR")
    if TMPDIR is None:
        TMPDIR = os.fspath(ensure_scratch_root())
    candidate = Path(
        tempfile.mkdtemp(
            prefix="npm-shim-unprotected-",
            dir=TMPDIR,
        )
    )
    candidate_ancestors = (candidate, *candidate.parents)
    if any(_ancestor_has_outward_link(ancestor) for ancestor in candidate_ancestors):
        shutil.rmtree(candidate, ignore_errors=True)
        raise RuntimeError("no fixture directory outside a protected node_modules ancestor")
    return candidate, True


def _release_shim_dir(root: Path) -> Path:
    """The shim directory of a release package copied under ``root``, with the interpreter library it sources."""
    shim_dir = root / "lu_machinery" / "agent_runtime" / "shims"
    shim_dir.mkdir(parents=True)
    library = root / "lu_machinery" / "lib"
    library.mkdir()
    shutil.copy2(INTERPRETER_LIBRARY, library / INTERPRETER_LIBRARY.name)
    return shim_dir


def _build_layout(tmp_path: Path, worktree_name: str = "task") -> dict[str, Path]:
    """Scratch primary + dispatch worktree with symlinked node_modules folders.

    When ``tmp_path`` sits under an outward ``node_modules`` link, the tree is
    allocated outside that ancestor. Callers delete ``ephemeral_root`` when set.
    """
    root, relocated = _root_outside_protected_ancestors(tmp_path)
    # A relocated root is already a private directory. Otherwise the tooling
    # repo, fake binaries and log would keep fixed names under a tmp pytest
    # reuses across parameters.
    if not relocated:
        root = _private_checkout(root, "layout-")
    tooling = root / "tooling"
    shim_dir = _release_shim_dir(tooling)
    _git(tooling, "init", "-q", "-b", "main")
    shutil.copy2(SHIM_SOURCE, shim_dir / "npm")
    shutil.copy2(NPX_SOURCE, shim_dir / "npx")
    shutil.copy2(GUARD_SOURCE, shim_dir.parent / "npm_guard.py")
    (tooling / ".venv" / "bin").mkdir(parents=True)
    (tooling / ".venv" / "bin" / "python").symlink_to(sys.executable)

    fake_bin = root / "fakebin"
    fake_bin.mkdir()
    for name in ("npm", "npx"):
        fake = fake_bin / name
        fake.write_text(FAKE_TOOL, encoding="utf-8")
        fake.chmod(0o755)

    primary, worktree = _scratch_checkouts(root, worktree_name)
    (worktree / "node_modules").symlink_to(primary / "node_modules")
    (worktree / "site" / "node_modules").symlink_to(primary / "site" / "node_modules")

    layout = {
        "tmp": root,
        "shim_dir": shim_dir,
        "fake_bin": fake_bin,
        "primary": primary,
        "worktree": worktree,
        "log": root / "fake-npm.log",
    }
    if relocated:
        layout["ephemeral_root"] = root
    return layout


@pytest.fixture()
def layout(tmp_path: Path, request: pytest.FixtureRequest) -> dict[str, Path]:
    built = _build_layout(tmp_path)
    request.addfinalizer(lambda: _release_ephemeral_layout(built))
    return built


def _make_real(layout: dict[str, Path]) -> None:
    """Replace the worktree's symlinks with real, worktree-local folders."""
    for relative in ("node_modules", "site/node_modules"):
        link = layout["worktree"] / relative
        link.unlink()
        link.mkdir()
        (link / "local.txt").write_text("local\n", encoding="utf-8")
        _populate_local_bins(link, sorted(npm_guard.EXEC_PROGRAMS))


def _run(
    layout: dict[str, Path],
    tool: str,
    args: list[str],
    cwd: Path,
    extra_env: dict[str, str] | None = None,
    *,
    shim: bool = True,
):
    tool_path = (layout["shim_dir"] if shim else layout["fake_bin"]) / tool
    path_entries = [str(layout["shim_dir"]), str(layout["fake_bin"]), "/usr/bin", "/bin"]
    env = {
        "PATH": os.pathsep.join(path_entries),
        "HOME": str(layout["tmp"]),
        "FAKE_NPM_LOG": str(layout["log"]),
        "FAKE_NPM_SAFE_ROOT": str(layout["tmp"]),
    }
    env.update(extra_env or {})
    return subprocess.run(
        [str(tool_path), *args], cwd=cwd, env=env, capture_output=True, text=True, check=False, timeout=60
    )


def _sentinels_intact(layout: dict[str, Path]) -> bool:
    primary = layout["primary"]
    return (primary / "node_modules" / SENTINEL).is_file() and (primary / "site" / "node_modules" / SENTINEL).is_file()


def _fake_calls(layout: dict[str, Path]) -> list[str]:
    return layout["log"].read_text(encoding="utf-8").splitlines() if layout["log"].exists() else []


def _assert_refused(layout: dict[str, Path], proc: subprocess.CompletedProcess[str]) -> None:
    assert proc.returncode == 1, proc.stderr
    assert "refused" in proc.stderr and "#9460" in proc.stderr
    assert "unlink " in proc.stderr and "Safe alternative" in proc.stderr
    assert _fake_calls(layout) == []
    assert _sentinels_intact(layout)


def _assert_fetch_refused(layout: dict[str, Path], proc: subprocess.CompletedProcess[str]) -> None:
    assert proc.returncode == 1, proc.stderr
    assert "refused" in proc.stderr and "(C-12064)" in proc.stderr
    assert _fake_calls(layout) == []
    assert _sentinels_intact(layout)


def _assert_passed_through(layout, proc, tool: str, args: list[str], cwd: Path, exit_code: int) -> None:
    assert proc.returncode == exit_code, proc.stderr
    assert proc.stdout == f"fake-{tool}-stdout {' '.join(args)}\n"
    assert _fake_calls(layout) == [f"{tool}\t{cwd}\t{' '.join(args)}"]


def _fake_prefix_override(args: list[str]) -> tuple[bool, str | None]:
    """Mirror the fake's parser: version/help returns before the containment check.

    Returns ``(reached_check, prefix directory or None)``.
    """
    target: str | None = None
    index = 0
    while index < len(args):
        arg = args[index]
        if arg in {"--version", "-v", "--help", "-h"}:
            return False, None
        if arg in {"--prefix", "-C"}:
            target = args[index + 1] if index + 1 < len(args) else ""
            index += 2
            continue
        if arg.startswith("--prefix=") or arg.startswith("-C="):
            target = arg.split("=", 1)[1]
        index += 1
    return True, target


def _assert_unresolved_prefix_refused(layout, proc, tool: str, args: list[str], cwd: Path) -> bool:
    """A prefix whose directory does not exist fails ``realpath`` and the fake exits 99.

    The shim still passed the call through: the fake logged it and did not delete.
    """
    reached, target = _fake_prefix_override(args)
    if not reached or target is None:
        return False
    prefix_dir = Path(target) if Path(target).is_absolute() else cwd / target
    if prefix_dir.exists():
        return False
    assert proc.returncode == 99, proc.stderr
    assert proc.stdout == ""
    assert proc.stderr.startswith("fake-npm refused:")
    assert "#9460" not in proc.stderr
    assert _fake_calls(layout) == [f"{tool}\t{cwd}\t{' '.join(args)}"]
    assert _sentinels_intact(layout)
    return True


# --- refusals in a worktree whose node_modules links outward -----------------


@pytest.mark.parametrize("command", DENOMINATOR, ids=" ".join)
@pytest.mark.parametrize("location", sorted(LOCATIONS))
def test_destructive_command_through_symlink_is_refused(layout, command, location):
    relative_cwd, placement = LOCATIONS[location]
    proc = _run(layout, "npm", [*command, *placement], layout["worktree"] / relative_cwd)
    _assert_refused(layout, proc)


@pytest.mark.parametrize("command", EQUIVALENTS, ids=" ".join)
@pytest.mark.parametrize("relative_cwd", [".", "site"])
def test_equivalent_tree_writers_through_symlink_are_refused(layout, command, relative_cwd):
    """Defect class: npm aliases or option-prefixed tree writers bypass outward-link or C-12064 refusal."""
    cwd = layout["worktree"] / relative_cwd
    proc = _run(layout, "npm", command, cwd)
    if _HAS_FETCH_GUARD and tuple(command) in C12064_PRE_LINK_NPM_ARGS:
        _assert_fetch_refused(layout, proc)
    else:
        _assert_refused(layout, proc)


@pytest.mark.parametrize("case", sorted(REVIEW_BYPASSES))
def test_review_bypass_shapes_are_refused(layout, case):
    args, env, relative_cwd = REVIEW_BYPASSES[case]
    if case == "extglob-workspace-member":
        _write_json(layout["worktree"] / "package.json", {"name": "worktree", "workspaces": ["packages/@(kit|app)"]})
    _assert_refused(layout, _run(layout, "npm", args, layout["worktree"] / relative_cwd, env))


@pytest.mark.parametrize("case", sorted(GLOBAL_SHAPES))
def test_global_installs_are_refused_while_the_link_exists(layout, case):
    args, env = GLOBAL_SHAPES[case]
    if case == "npmrc-global":
        (layout["worktree"] / ".npmrc").write_text("global=true\n", encoding="utf-8")
    proc = _run(layout, "npm", args, layout["worktree"], env)
    _assert_refused(layout, proc)
    assert "global installs (-g)" in proc.stderr
    assert "run the command outside this worktree" in proc.stderr


@pytest.mark.parametrize(
    "tool,args,legacy_reason,fetch_reason,local_bin,is_pre_link",
    [
        pytest.param(tool, args, reason, reason, local_bin, False, id=case)
        for case, (tool, args, reason, local_bin) in sorted(LINK_ALLOWLIST_LAUNCH_REFUSALS.items())
    ]
    + [
        pytest.param(tool, args, legacy_reason, fetch_reason, None, True, id=case)
        for case, (tool, args, legacy_reason, fetch_reason) in sorted(PRE_LINK_LAUNCH_REFUSALS.items())
    ]
    + [
        pytest.param(
            "npx",
            args,
            f"`{args[0]}` is not on the allowlist",
            f"`{args[0]}` is not a bare local binary name",
            None,
            True,
            id=case,
        )
        for case, args in CLAUDE_NPX_REFUSALS.items()
    ],
)
@pytest.mark.parametrize("relative_cwd", [".", "site"])
def test_npx_and_npm_exec_outside_the_closed_rule_are_refused(
    layout, tool, args, legacy_reason, fetch_reason, local_bin, is_pre_link, relative_cwd
):
    """Defect class: disallowed npx/npm exec options, specs, non-allowlisted bins, or install args bypass the shim guard."""
    if local_bin is not None:
        _populate_local_bins(layout["primary"] / "node_modules", [local_bin])
        _populate_local_bins(layout["primary"] / "site" / "node_modules", [local_bin])
    proc = _run(layout, tool, args, layout["worktree"] / relative_cwd)
    if is_pre_link and _HAS_FETCH_GUARD:
        _assert_fetch_refused(layout, proc)
        assert fetch_reason in proc.stderr
    else:
        _assert_refused(layout, proc)
        assert legacy_reason in proc.stderr
        assert "only run allowlisted programs" in proc.stderr


@pytest.mark.parametrize("case", sorted(FALSE_REFUSALS))
def test_unclassifiable_read_only_calls_are_refused_with_the_reason(layout, case):
    """Defect class: unclassifiable or option-prefixed npm calls silently pass through instead of refusing with a reason."""
    args, reason = FALSE_REFUSALS[case]
    cwd = layout["worktree"]
    proc = _run(layout, "npm", args, cwd)
    if _HAS_FETCH_GUARD and tuple(args) in C12064_PRE_LINK_NPM_ARGS:
        _assert_fetch_refused(layout, proc)
    else:
        _assert_refused(layout, proc)
    assert reason in proc.stderr


def test_link_beside_its_own_directory_is_refused(layout):
    """Inward to the worktree but outside ``site``: from the ``site`` ancestor it points outward."""
    worktree = layout["worktree"]
    (worktree / "node_modules").unlink()
    (worktree / "node_modules").mkdir()
    (worktree / "site" / "node_modules").unlink()
    (worktree / "vendor" / "node_modules").mkdir(parents=True)
    (worktree / "site" / "node_modules").symlink_to(worktree / "vendor" / "node_modules")
    proc = _run(layout, "npm", ["ci"], worktree / "site")
    assert proc.returncode == 1 and _fake_calls(layout) == []
    assert f"outside {worktree / 'site'}." in proc.stderr


def test_one_outward_link_is_enough(layout):
    worktree = layout["worktree"]
    (worktree / "node_modules").unlink()
    (worktree / "node_modules").mkdir()
    proc = _run(layout, "npm", ["ci"], worktree)
    _assert_refused(layout, proc)
    assert f"unlink {worktree / 'site' / 'node_modules'}`" in proc.stderr


def test_dangling_outward_link_is_refused(layout):
    worktree = layout["worktree"]
    (worktree / "node_modules").unlink()
    (worktree / "node_modules").symlink_to(layout["tmp"] / "missing")
    (worktree / "site" / "node_modules").unlink()
    _assert_refused(layout, _run(layout, "npm", ["ci"], worktree))
    assert not (layout["tmp"] / "missing").exists()


def test_run_script_calling_npm_ci_is_refused_through_path(layout):
    """A run-script's inner `npm ci` resolves through PATH, so the shim sees it."""
    proc = _run(layout, "npm", ["run", "reinstall"], layout["worktree"], {"FAKE_RUN_ACTION": "nested-ci"})
    assert proc.returncode == 1
    assert "refused `npm ci`" in proc.stderr
    assert _fake_calls(layout) == [f"npm\t{layout['worktree']}\trun reinstall"]
    assert _sentinels_intact(layout)


# --- calls that run ------------------------------------------------------------


@pytest.mark.parametrize("args", READ_ONLY, ids=lambda value: " ".join(value) or "bare")
@pytest.mark.parametrize("relative_cwd", [".", "site"])
def test_read_only_calls_pass_through_in_a_protected_worktree(layout, args, relative_cwd):
    """Defect class: safe read-only npm calls and exact early exits are wrongly blocked in a protected worktree."""
    cwd = layout["worktree"] / relative_cwd
    early = any(flag in args for flag in ("--version", "-v", "--help", "-h"))
    proc = _run(layout, "npm", args, cwd, {"FAKE_NPM_EXIT": "7"})
    if _assert_unresolved_prefix_refused(layout, proc, "npm", args, cwd):
        return
    _assert_passed_through(layout, proc, "npm", args, cwd, 0 if early else 7)
    if not early:
        assert proc.stderr == "fake-npm-stderr\n"
    assert _sentinels_intact(layout)


def _launch_id(value):
    return value if isinstance(value, str) else " ".join(value)[:60]


@pytest.mark.parametrize("tool,args", LAUNCHES, ids=_launch_id)
@pytest.mark.parametrize("relative_cwd", [".", "site"])
def test_npx_and_npm_exec_launching_a_tool_pass_through(layout, tool, args, relative_cwd):
    """Defect class: safe --no/--no-install local-bin npx/npm exec calls are blocked or alter args, stdio, or exit code."""
    _assert_forwarded_unchanged(layout, tool, args, layout["worktree"] / relative_cwd)


@pytest.mark.parametrize(
    "relative_bin",
    ["node_modules/.bin/vitest", "site/node_modules/.bin/vitest"],
    ids=["root-local-bin", "site-local-bin"],
)
def test_direct_local_bin_execution_keeps_shim_guard_enforced(layout, relative_bin):
    """Defect class: directly executing node_modules/.bin/<tool> bypasses the npm shim when the tool invokes npm ci."""
    worktree = layout["worktree"]
    local_bin = worktree / relative_bin
    local_bin.write_text("#!/usr/bin/env bash\nexec npm ci\n", encoding="utf-8")
    local_bin.chmod(0o755)
    env = {
        "PATH": os.pathsep.join([str(layout["shim_dir"]), str(layout["fake_bin"]), "/usr/bin", "/bin"]),
        "HOME": str(layout["tmp"]),
        "FAKE_NPM_LOG": str(layout["log"]),
        "FAKE_NPM_SAFE_ROOT": str(layout["tmp"]),
    }
    proc = subprocess.run(
        [str(local_bin)],
        cwd=worktree,
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    _assert_refused(layout, proc)
    assert "agent npm shim refused `npm ci`" in proc.stderr


def test_claude_adapter_requires_native_binary(layout, monkeypatch):
    from lu_machinery.agent_runtime.adapters import claude as claude_adapter

    monkeypatch.setattr(claude_adapter, "_default_claude_bin", lambda: None)
    monkeypatch.setattr(claude_adapter.shutil, "which", lambda name, *a, **k: "/usr/bin/npx" if name == "npx" else None)
    with pytest.raises(claude_adapter.ClaudeCliUnavailableError) as exc:
        claude_adapter.ClaudeAdapter().build_invocation(
            prompt="Fix the build.",
            mode="workspace-write",
            cwd=layout["worktree"],
            model="claude-sonnet-5-5",
            task_id="task-9460",
            session_id=None,
            tool_config={},
        )
    assert exc.value.reason == "missing"


def _assert_forwarded_unchanged(layout, tool: str, args: list[str], cwd: Path) -> None:
    for name in ("npm", "npx"):
        (layout["fake_bin"] / name).write_text(
            '#!/usr/bin/env bash\nprintf "%s\\0" "$@" > "$FAKE_NPM_LOG"\ncat\necho "fake-stderr" >&2\nexit 9\n',
            encoding="utf-8",
        )
    proc = subprocess.run(
        [str(layout["shim_dir"] / tool), *args],
        cwd=cwd,
        env={
            "PATH": f"{layout['shim_dir']}:{layout['fake_bin']}:/usr/bin:/bin",
            "HOME": str(layout["tmp"]),
            "FAKE_NPM_LOG": str(layout["log"]),
            "FAKE_NPM_SAFE_ROOT": str(layout["tmp"]),
        },
        input="piped\n",
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    assert (proc.returncode, proc.stdout, proc.stderr) == (9, "piped\n", "fake-stderr\n")
    assert layout["log"].read_text(encoding="utf-8").split("\0")[:-1] == args
    assert _sentinels_intact(layout)


ANYTHING = [
    list(args)
    for args in dict.fromkeys(
        tuple(args)
        for args in DENOMINATOR
        + EQUIVALENTS
        + [args for args, _, _ in REVIEW_BYPASSES.values()]
        + [args for args, _ in GLOBAL_SHAPES.values()]
        + [args for args, _ in FALSE_REFUSALS.values()]
    )
]


@pytest.mark.parametrize("args", ANYTHING, ids=" ".join)
def test_any_call_passes_through_with_real_node_modules(layout, args):
    """Defect class: real worktree-local node_modules wrongly blocks non-exec npm calls or bypasses C-12064 fetch_refusal."""
    _make_real(layout)
    cwd = layout["worktree"]
    proc = _run(layout, "npm", args, cwd, {"FAKE_NPM_EXIT": "5"})
    if _HAS_FETCH_GUARD and tuple(args) in C12064_PRE_LINK_NPM_ARGS:
        _assert_fetch_refused(layout, proc)
        return
    early = any(flag in args for flag in ("--version", "-v", "--help", "-h"))
    if _assert_unresolved_prefix_refused(layout, proc, "npm", args, cwd):
        return
    _assert_passed_through(layout, proc, "npm", args, cwd, 0 if early else 5)
    if not early:
        assert proc.stderr == "fake-npm-stderr\n"
    assert _sentinels_intact(layout)


@pytest.mark.parametrize("command", DENOMINATOR, ids=" ".join)
@pytest.mark.parametrize("location", sorted(LOCATIONS))
def test_destructive_command_into_real_node_modules_installs(layout, command, location):
    _make_real(layout)
    relative_cwd, placement = LOCATIONS[location]
    cwd = layout["worktree"] / relative_cwd
    args = [*command, *placement]
    proc = _run(layout, "npm", args, cwd, {"FAKE_NPM_EXIT": "5"})
    _assert_passed_through(layout, proc, "npm", args, cwd, 5)
    assert proc.stderr == "fake-npm-stderr\n"
    assert _sentinels_intact(layout)


def test_symlinks_inside_the_same_worktree_pass(layout):
    """Each link stays inside the directory holding it (``site/node_modules`` inside ``site``).

    Changed with the filesystem walk: without a git root there is no worktree
    boundary, so a link is inward only relative to every ancestor that holds it;
    ``site/node_modules`` pointing to ``vendor/`` beside ``site`` is now refused.
    """
    worktree = layout["worktree"]
    for relative in ("node_modules", "site/node_modules"):
        link = worktree / relative
        link.unlink()
        (link.parent / "vendor" / "node_modules").mkdir(parents=True)
        link.symlink_to(link.parent / "vendor" / "node_modules")
    proc = _run(layout, "npm", ["ci"], worktree / "site", {"FAKE_NPM_EXIT": "4"})
    _assert_passed_through(layout, proc, "npm", ["ci"], worktree / "site", 4)
    assert _sentinels_intact(layout)


def _elsewhere_outside_protected_trees(preferred_root: Path) -> tuple[Path, bool]:
    """A directory whose ancestors have no outward ``node_modules`` link.

    Returns the directory and whether the caller must delete it. A child of
    ``preferred_root`` stays with pytest when that root is already unprotected.
    """
    root, relocated = _root_outside_protected_ancestors(preferred_root)
    if relocated:
        return root, True
    elsewhere = root / "elsewhere"
    elsewhere.mkdir()
    return elsewhere, False


def test_outside_any_worktree_passes_through(layout):
    """No ancestor has an outward link, so there is nothing to protect and the call runs.

    A local ``node_modules`` stops the fake's parent walk, and ``FAKE_NPM_SAFE_ROOT``
    is this directory. ``npm ci`` may empty only that directory.
    """
    elsewhere, cleanup = _elsewhere_outside_protected_trees(layout["tmp"])
    try:
        (elsewhere / "node_modules").mkdir()
        proc = _run(
            layout,
            "npm",
            ["ci"],
            elsewhere,
            {"FAKE_NPM_EXIT": "6", "FAKE_NPM_SAFE_ROOT": str(elsewhere)},
        )
        _assert_passed_through(layout, proc, "npm", ["ci"], elsewhere, 6)
        assert _sentinels_intact(layout)
    finally:
        if cleanup:
            shutil.rmtree(elsewhere, ignore_errors=True)


# --- the fake, invoked directly, refuses to delete outside its safe root -------


# --- the real npm, harmless calls against scratch directories only -----------


def _real_npm() -> str | None:
    for entry in os.environ.get("AGENT_ORIGINAL_PATH", os.environ.get("PATH", "")).split(os.pathsep):
        if not entry or entry.endswith(os.path.join("agent_runtime", "shims")):
            continue
        candidate = Path(entry) / "npm"
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return str(candidate)
    return None


def _run_real(
    layout: dict[str, Path], args: list[str], cwd: Path, tool: str = "npm", *, shim: bool = True
) -> subprocess.CompletedProcess[str]:
    real_npm = Path(_real_npm())
    path_entries = [str(layout["shim_dir"]), str(real_npm.parent), "/usr/bin", "/bin"]
    env = {
        "PATH": os.pathsep.join(path_entries if shim else path_entries[1:]),
        "HOME": str(layout["tmp"]),
        "npm_config_update_notifier": "false",
        "npm_config_offline": "true",
    }
    return subprocess.run(
        [str(layout["shim_dir"] / tool) if shim else str(real_npm.parent / tool), *args],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
    )


@pytest.mark.skipif(_real_npm() is None, reason="needs a real npm to execute a package.json run-script")
def test_real_npm_run_script_inner_npm_ci_hits_the_shim(layout):
    """Real npm builds the run-script PATH from the caller's PATH, keeping the shim first."""
    worktree = layout["worktree"]
    _write_json(worktree / "package.json", {"name": "worktree", "scripts": {"reinstall": "npm ci"}})
    proc = _run_real(layout, ["run", "reinstall"], worktree)
    assert proc.returncode != 0
    assert "refused `npm ci`" in proc.stderr
    assert _sentinels_intact(layout)


def _lockable(layout: dict[str, Path]) -> None:
    """Give the worktree and site/ a package.json and an empty lockfile, so real `npm ci` runs offline."""
    for folder, name in ((layout["worktree"], "worktree"), (layout["worktree"] / "site", "site")):
        _write_json(folder / "package.json", {"name": name, "version": "1.0.0"})
        _write_json(
            folder / "package-lock.json",
            {"name": name, "version": "1.0.0", "lockfileVersion": 3, "requires": True, "packages": {"": {}}},
        )


def _escaped_npm_ci(args: list[str], real_npm: Path) -> list[str]:
    """The review's shell text with the real npm's directory: the shell turns `n\\pm c\\i` into `npm ci`."""
    return [arg.replace("/usr/bin/", f"{real_npm.parent}/") for arg in args]


@pytest.mark.skipif(_real_npm() is None, reason="needs a real npm")
@pytest.mark.parametrize("case", sorted(REVIEW_SHELL_CALLS))
@pytest.mark.parametrize("relative_cwd", [".", "site"])
def test_real_npm_escaped_shell_call_is_refused(layout, case, relative_cwd):
    """The review's eight reproductions: through the shim real npm never runs and the sentinel survives."""
    _lockable(layout)
    tool, args = REVIEW_SHELL_CALLS[case]
    args = _escaped_npm_ci(args, Path(_real_npm()))
    proc = _run_real(layout, args, layout["worktree"] / relative_cwd, tool)
    assert proc.returncode == 1, proc.stderr
    assert "is refused: as its own options" in proc.stderr
    assert _sentinels_intact(layout)


# --- shim plumbing --------------------------------------------------------------


@pytest.mark.parametrize("enclosing_checkout", [False, True], ids=["standalone", "enclosing-checkout"])
def test_missing_project_interpreter_fails_closed(layout, enclosing_checkout):
    """Exit 127 when the tooling checkout has no project interpreter.

    The shim resolves that checkout from its own ``.git`` marker without asking
    Git, so an enclosing checkout's interpreter is never borrowed: a ``.git``
    directory on the tooling checkout makes it the primary.
    """
    if enclosing_checkout:
        _git(layout["tmp"], "init", "-q", "-b", "main")
        parent_interpreter = layout["tmp"] / ".venv" / "bin" / "python"
        parent_interpreter.parent.mkdir(parents=True)
        parent_interpreter.symlink_to(sys.executable)
        assert os.access(parent_interpreter, os.X_OK)
    tooling = layout["shim_dir"].parents[2]
    (tooling / ".venv" / "bin" / "python").unlink()
    _git(tooling, "init", "-q", "-b", "main")
    proc = _run(layout, "npm", ["ls"], layout["worktree"])
    assert proc.returncode == 127
    assert "cannot find the project interpreter" in proc.stderr
    assert _fake_calls(layout) == []


def test_shim_never_resolves_itself_as_the_real_tool(layout):
    env = {
        "PATH": os.pathsep.join([str(layout["shim_dir"]), "/usr/bin", "/bin"]),
        "AGENT_ORIGINAL_PATH": os.pathsep.join([str(layout["shim_dir"]), "/nonexistent"]),
        "HOME": str(layout["tmp"]),
        "AGENT_REAL_NPM": str(layout["shim_dir"] / "npm"),
    }
    proc = subprocess.run(
        [str(layout["shim_dir"] / "npm"), "ls"],
        cwd=layout["tmp"],
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    assert proc.returncode == 127
    assert "could not locate the real npm" in proc.stderr


# --- unit tests of the guard ---------------------------------------------------


@pytest.mark.parametrize(
    "tool,args,allowed",
    [
        ("npm", [], True),
        ("npm", ["--prefix", "site"], True),
        ("npm", ["-g"], True),
        ("npm", ["--", "ls"], True),
        ("npm", ["--json", "ls"], True),
        ("npm", ["ci", "--version"], True),
        ("npm", ["ci", "--", "--version"], False),
        ("npm", ["--version", "true", "ci"], False),
        ("npm", ["-v=false", "ci"], False),
        ("npm", ["--prefix", "-v", "ci"], False),
        ("npm", ["--json", "true", "inst"], False),
        ("npm", ["--json", "ls", "left-pad"], False),
        ("npm", ["--json", "config", "get"], False),
        ("npm", ["version", "--json"], True),
        ("npm", ["cache", "clean"], False),
        ("npm", ["LS"], False),
        ("npx", ["--version"], True),
        # Adapted for the closed exec rule (each was allowed by the text-classifying rule):
        # no program, a --package or -c option, or a program off the allowlist now refuses.
        ("npx", ["-y", "--version"], False),
        ("npx", [], False),
        ("npx", ["--package=@scope/tool@1.2.3", "tool"], False),
        ("npx", ["npm-check-updates"], False),
        ("npx", ["-c", "tool run build"], False),
        ("npm", ["exec"], False),
        ("npm", ["--json", "exec", "ls"], False),
        ("npx", ["--no", "--", "vitest", "--reporter=verbose"], True),
        ("npx", ["--package=npm@10", "tool"], False),
        ("npx", ["-c=npm ci"], False),
        ("npx", ["NPM"], False),
        ("npx", ["Vitest"], False),
        ("npx", ["vitest.cmd"], False),
        ("npx", ["pnpm.exe"], False),
        ("npx", ["npm:pnpm@9"], False),
        ("npx", ["vitest", "--save=install"], False),
        ("npx", ["--no", "--", "vitest", "-c", "x"], True),
        ("npx", ["--prefix", "site", "--no", "--", "vitest"], True),
        ("npx", ["-C=site", "--no", "--", "vitest"], True),
        ("npx", ["--prefix"], False),
        ("npx", ["--no-install", "vitest"], True),
        ("npx", ["--no-fund", "vitest"], False),
        ("npx", ["--no-fund", "--no-install", "--", "vitest"], True),
        ("npx", ["@anthropic-ai/claude-code@latest"], False),
        ("npx", ["@anthropic-ai/claude-code/../npm"], False),
        ("npx", ["@anthropic-ai/claude-code@npm:npm"], False),
        ("npx", ["vitest@"], False),
        ("npm", ["exec", "--no-fund", "--no", "--", "vitest"], True),
        ("npm", ["--no", "exec", "--", "vitest"], False),
        ("npm", ["exec", "--no", "--", "vitest", "-c", "npm ci"], True),
        ("npm", ["exec", "--no-install", "vitest", "--", "-c", "npm ci"], True),
        ("npm", ["exec", "--", "tool", "audit", "fix"], False),
        ("npm", ["run", "x", "ci"], False),
        ("npm", ["run", "x"], True),
        ("npm", ["--json", "true", "exec", "vitest"], False),
    ],
    ids=lambda value: value if isinstance(value, str) else (" ".join(value) if isinstance(value, list) else str(value)),
)
def test_refusal_reason(tool, args, allowed):
    """Defect class: npm_guard.refusal_reason misclassifies safe local-bin/read-only calls or allows unsafe exec/install forms."""
    assert (npm_guard.refusal_reason(tool, args) is None) is allowed


# --- C-12064 pre-link fetch guard & cache isolation (when supported) -----------


@pytest.mark.skipif(not _HAS_FETCH_GUARD, reason="requires C-12064 fetch_refusal in npm_guard")
@pytest.mark.parametrize("worktree_mode", ["linked", "plain"])
@pytest.mark.parametrize(
    "tool,args,expected_reason",
    [
        pytest.param("npx", ["vitest"], "requires `--no` or `--no-install`", id="bare-npx"),
        pytest.param("npm", ["exec", "--", "vitest"], "requires `--no` or `--no-install`", id="bare-npm-exec"),
        pytest.param("npm", ["x", "vitest"], "requires `--no` or `--no-install`", id="bare-npm-x"),
        pytest.param("npm", ["exe", "vitest"], "requires `--no` or `--no-install`", id="bare-npm-exe"),
        pytest.param("npx", ["-y", "--no-fund", "--", "vitest", "run"], "`-y` is refused", id="npx-short-yes"),
        pytest.param(
            "npm",
            ["--prefix=site", "exec", "--yes", "--no-fund", "--", "tsc", "--noEmit"],
            "`--yes` is refused",
            id="exec-long-yes",
        ),
        pytest.param(
            "npx",
            ["--no", "--", "vitest@3", "run"],
            "`vitest@3` is not a bare local binary name",
            id="npx-version-spec",
        ),
        pytest.param(
            "npx",
            ["--no", "--", "@scope/vitest"],
            "`@scope/vitest` is not a bare local binary name",
            id="npx-scoped-spec",
        ),
        pytest.param(
            "npx",
            ["--no", "--", "./node_modules/.bin/vitest", "run"],
            "`./node_modules/.bin/vitest` is not a bare local binary name",
            id="npx-path-spec",
        ),
        pytest.param("npx", ["---", "vitest", "-c", "x"], "`---` is refused", id="npx-triple-dash"),
        pytest.param("npm", ["exec", "eslint", "--version"], "`--version` is refused", id="exec-3arg-version"),
        pytest.param(
            "npm",
            ["create", "remote-app"],
            "fetches and executes a remote initializer package",
            id="npm-create-remote",
        ),
    ],
)
def test_c12064_fetch_guard_refuses_unsafe_exec_in_plain_and_linked_worktrees(
    layout, worktree_mode, tool, args, expected_reason
):
    """Defect class: bare npx/npm exec without --no, -y/--yes, version/scoped/path specs, or remote initializers fetch remote packages (C-12064)."""
    if worktree_mode == "plain":
        _make_real(layout)
    proc = _run(layout, tool, args, layout["worktree"])
    _assert_fetch_refused(layout, proc)
    assert f"agent {tool} shim refused" in proc.stderr
    assert expected_reason in proc.stderr


@pytest.mark.skipif(not _HAS_FETCH_GUARD, reason="requires C-12064 fetch_refusal in npm_guard")
@pytest.mark.parametrize("worktree_mode", ["linked", "plain"])
@pytest.mark.parametrize(
    "tool,args",
    [
        pytest.param("npx", ["--no", "--", "vitest", "run"], id="npx-missing-bin"),
        pytest.param("npm", ["--prefix", "site", "exec", "--no", "--", "vitest", "run"], id="exec-prefix-missing-bin"),
    ],
)
def test_c12064_missing_local_bin_is_refused(layout, worktree_mode, tool, args):
    """Defect class: npx/npm exec with --no -- <allowlisted-tool> passes through when node_modules/.bin/<tool> is absent (C-12064)."""
    if worktree_mode == "plain":
        _make_real(layout)
    for owner in (layout["primary"], layout["worktree"]):
        (owner / "node_modules" / ".bin" / "vitest").unlink(missing_ok=True)
        (owner / "site" / "node_modules" / ".bin" / "vitest").unlink(missing_ok=True)
    proc = _run(layout, tool, args, layout["worktree"])
    _assert_fetch_refused(layout, proc)
    assert "no local `node_modules/.bin/vitest` found" in proc.stderr


@pytest.mark.skipif(not _HAS_FETCH_GUARD, reason="requires C-12064 fetch_refusal in npm_guard")
def test_c12064_nopt_equals_option_before_subcommand_refused_in_linked_worktree(layout):
    """Defect class: --opt=word before an npm subcommand splits under nopt and bypasses the linked-worktree guard (C-12064)."""
    for args in (["--loglevel=warn", "test"], ["--yes=ci", "ls"]):
        proc = _run(layout, "npm", args, layout["worktree"])
        _assert_refused(layout, proc)


@pytest.mark.skipif(not _HAS_FETCH_GUARD, reason="requires C-12064 fetch_refusal in npm_guard")
def test_c12064_shim_isolates_exec_cache_and_preserves_non_exec_cache(layout):
    """Defect class: approved exec calls inherit ambient npm_config_cache/NPM_CONFIG_CACHE or non-exec npm calls lose their cache (C-12064)."""
    for name in ("npm", "npx"):
        (layout["fake_bin"] / name).write_text(
            '#!/usr/bin/env bash\nprintf "%s|%s\\n" "${npm_config_cache-unset}" "${NPM_CONFIG_CACHE-unset}"\n',
            encoding="utf-8",
        )
    ambient = str(layout["tmp"] / "ambient-cache")
    for tool, args in (
        ("npx", ["--no", "--", "tsc", "--noEmit"]),
        ("npm", ["--prefix", "site", "exec", "--no", "--", "tsc", "--noEmit"]),
    ):
        proc = _run(
            layout,
            tool,
            args,
            layout["worktree"],
            {"npm_config_cache": ambient, "NPM_CONFIG_CACHE": ambient},
        )
        assert proc.returncode == 0, proc.stderr
        assert proc.stdout == "/dev/null/npx-disabled|unset\n"
    proc = _run(layout, "npm", ["run", "build"], layout["worktree"], {"NPM_CONFIG_CACHE": ambient})
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == f"unset|{ambient}\n"


def test_outward_links_reports_the_symlink_and_its_target(layout):
    worktree, primary = layout["worktree"], layout["primary"]
    assert npm_guard.outward_links(worktree) == [
        (worktree / "node_modules", primary / "node_modules"),
        (worktree / "site" / "node_modules", primary / "site" / "node_modules"),
    ]
    assert npm_guard.outward_links(primary) == []


def test_outward_link_through_a_symlinked_parent_names_the_parent(layout):
    worktree, primary = layout["worktree"], layout["primary"]
    shutil.rmtree(worktree / "site")
    (worktree / "site").symlink_to(primary / "site")
    (worktree / "node_modules").unlink()
    assert npm_guard.outward_links(worktree) == [(worktree / "site", primary / "site" / "node_modules")]


def test_walk_ignores_git_environment(layout, monkeypatch):
    """Adapted from the git-root test: the walk reads only the filesystem, so GIT_* cannot steer it."""
    worktree, primary = layout["worktree"], layout["primary"]
    monkeypatch.setenv("GIT_DIR", str(primary / ".git"))
    monkeypatch.setenv("GIT_WORK_TREE", str(layout["tmp"]))
    assert [link for _, link, _ in npm_guard.protected_links([worktree / "site" / "src"])] == [
        worktree / "node_modules",
        worktree / "site" / "node_modules",
    ]
    assert npm_guard.protected_links([layout["tmp"]]) == []
    assert npm_guard.protected_links([primary / "site"]) == []


# --- the protected worktree is found by walking the filesystem ----------------
# Each shape below made the a36195414c guard (git's reported root) let `npm ci`
# through to the fake, which then emptied the shared folder.


def test_nested_repository_does_not_hide_the_worktree_link(layout):
    """A repository at site/src made git report it as the root, hiding site/node_modules."""
    nested = layout["worktree"] / "site" / "src"
    _git(nested, "init", "-q", "-b", "main")
    proc = _run(layout, "npm", ["ci", "--ignore-scripts", "--no-audit", "--no-fund"], nested)
    _assert_refused(layout, proc)
    assert f"unlink {layout['worktree'] / 'site' / 'node_modules'}" in proc.stderr


def test_core_worktree_redirect_does_not_hide_the_worktree_link(layout):
    worktree = layout["worktree"]
    elsewhere = layout["tmp"] / "elsewhere"
    elsewhere.mkdir()
    _git(worktree, "config", "extensions.worktreeConfig", "true")
    _git(worktree, "config", "--worktree", "core.worktree", str(elsewhere))
    _assert_refused(layout, _run(layout, "npm", ["ci"], worktree / "site"))


@pytest.mark.parametrize("relative_cwd", [".", "site"])
def test_worktree_root_ending_in_a_space_is_protected(tmp_path, relative_cwd):
    space_layout = _build_layout(tmp_path, "task ")
    try:
        worktree = space_layout["worktree"]
        assert str(worktree).endswith(" ")
        proc = _run(space_layout, "npm", ["ci"], worktree / relative_cwd)
        _assert_refused(space_layout, proc)
        assert f"outside {worktree}." in proc.stderr
        assert npm_guard.main(["npm", "ci"], cwd=worktree / relative_cwd) == 1
    finally:
        _release_ephemeral_layout(space_layout)


def test_logical_working_directory_through_the_link_is_protected(layout):
    """Physically inside the primary's node_modules, logically inside the worktree: $PWD reveals the link."""
    logical = layout["worktree"] / "node_modules" / "dep"
    _assert_refused(layout, _run(layout, "npm", ["ci"], logical, {"PWD": str(logical)}))


def test_symlinked_working_directory_is_protected(layout):
    alias = layout["tmp"] / "alias"
    alias.symlink_to(layout["worktree"])
    _assert_refused(layout, _run(layout, "npm", ["ci"], alias / "site", {"PWD": str(alias / "site")}))


def test_unreadable_working_directory_allows_only_read_only_calls(layout):
    """A deleted cwd might lie in a protected worktree; npm cannot run there either, so refuse writes."""
    gone = layout["worktree"] / "site" / "gone"
    script = 'cd "$1" && rmdir "$1" && "$2" "${@:3}"'
    base = [str(layout["shim_dir"] / "npm")]
    env = {
        "PATH": f"{layout['shim_dir']}:{layout['fake_bin']}:/usr/bin:/bin",
        "HOME": str(layout["tmp"]),
        "FAKE_NPM_LOG": str(layout["log"]),
        "FAKE_NPM_SAFE_ROOT": str(layout["tmp"]),
    }
    for args, refused in ((["ci"], True), (["--version"], False)):
        gone.mkdir()
        proc = subprocess.run(
            ["bash", "-c", script, "bash", str(gone), *base, *args],
            env=env,
            capture_output=True,
            text=True,
            check=False,
            timeout=60,
        )
        if refused:
            assert proc.returncode == 1, proc.stderr
            assert "working directory cannot be read" in proc.stderr
            assert _fake_calls(layout) == []
        else:
            assert (proc.returncode, proc.stdout) == (0, "fake-npm-stdout --version\n"), proc.stderr
    assert _sentinels_intact(layout)


def test_outward_symlink_loop_is_refused(layout):
    worktree, tmp = layout["worktree"], layout["tmp"]
    (tmp / "loop-a").symlink_to(tmp / "loop-b")
    (tmp / "loop-b").symlink_to(tmp / "loop-a")
    (worktree / "node_modules").unlink()
    (worktree / "node_modules").symlink_to(tmp / "loop-a")
    (worktree / "site" / "node_modules").unlink()
    (worktree / "site" / "node_modules").symlink_to(worktree / "site" / "node_modules")
    proc = _run(layout, "npm", ["ci"], worktree / "site")
    _assert_refused(layout, proc)
    assert f"unlink {worktree / 'node_modules'}`" in proc.stderr


def test_walk_survives_deep_paths_and_unreadable_ancestors(layout):
    worktree = layout["worktree"]
    expected = [worktree / "node_modules", worktree / "site" / "node_modules"]
    deep = worktree / "site" / Path(*["d"] * 3000)
    assert len(str(deep)) > 4096
    assert [link for _, link, _ in npm_guard.protected_links([deep])] == expected
    if os.geteuid() == 0:
        pytest.skip("root ignores directory permissions")
    locked = worktree / "site" / "locked"
    locked.mkdir()
    locked.chmod(0)
    try:
        assert npm_guard.outward_links(locked / "inner") == []
        assert [link for _, link, _ in npm_guard.protected_links([locked / "inner"])] == expected
    finally:
        locked.chmod(0o755)


# --- the shim's interpreter and real-tool lookup --------------------------------


def _linked_shim_checkout(tmp_path: Path) -> tuple[Path, Path]:
    """A primary checkout holding the shim and a .venv, plus a linked worktree without a .venv."""
    main_root = _private_checkout(tmp_path, "shim-primary-")
    shim_dir = _release_shim_dir(main_root)
    shutil.copy2(SHIM_SOURCE, shim_dir / "npm")
    shutil.copy2(NPX_SOURCE, shim_dir / "npx")
    shutil.copy2(GUARD_SOURCE, shim_dir.parent / "npm_guard.py")
    (main_root / ".gitignore").write_text(".venv/\n", encoding="utf-8")
    _git(main_root, "init", "-q", "-b", "main")
    _git(main_root, "add", ".")
    _git(main_root, "commit", "-q", "-m", "shim")
    (main_root / ".venv" / "bin").mkdir(parents=True)
    (main_root / ".venv" / "bin" / "python").symlink_to(sys.executable)
    linked = main_root / ".worktrees" / "dispatch" / "agent" / "task"
    _git(main_root, "worktree", "add", "-q", "--detach", str(linked))
    assert not (linked / ".venv").exists()
    return main_root, linked / shim_dir.relative_to(main_root)


@pytest.mark.parametrize("git_env", [{}, {"GIT_DIR": "/nonexistent", "GIT_WORK_TREE": "/nonexistent"}], ids=str)
def test_linked_worktree_shim_uses_the_main_checkout_interpreter(layout, git_env):
    _, linked_shims = _linked_shim_checkout(layout["tmp"])
    env = {
        "PATH": f"{linked_shims}:{layout['fake_bin']}:/usr/bin:/bin",
        "HOME": str(layout["tmp"]),
        "FAKE_NPM_LOG": str(layout["log"]),
        "FAKE_NPM_SAFE_ROOT": str(layout["tmp"]),
        **git_env,
    }
    proc = subprocess.run(
        [str(linked_shims / "npm"), "--version"],
        cwd=layout["tmp"],
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    assert (proc.returncode, proc.stdout) == (0, "fake-npm-stdout --version\n"), proc.stderr


@pytest.mark.parametrize("stamped", [True, False], ids=["stamped-interpreter", "gitfile-lookup"])
def test_runner_merge_guard_npm_version_runs_from_a_linked_worktree(layout, stamped):
    from lu_machinery.agent_runtime import runner
    from lu_machinery.common.repo_root import project_interpreter

    _, linked_shims = _linked_shim_checkout(layout["tmp"])
    env = runner._apply_merge_guard(
        mode="danger",
        env={
            "PATH": f"{layout['fake_bin']}:/usr/bin:/bin",
            "HOME": str(layout["tmp"]),
            "FAKE_NPM_LOG": str(layout["log"]),
            "FAKE_NPM_SAFE_ROOT": str(layout["tmp"]),
        },
    )
    # The runner stamps the project interpreter; unstamped, the shim reads the worktree's gitfile.
    assert env["LEARN_UKRAINIAN_PYTHON"] == str(project_interpreter())
    if not stamped:
        env.pop("LEARN_UKRAINIAN_PYTHON")
    env["PATH"] = env["PATH"].replace(str(runner._SHIMS_DIR), str(linked_shims), 1)
    npm = shutil.which("npm", path=env["PATH"])
    assert npm == str(linked_shims / "npm")
    proc = subprocess.run(
        [npm, "--version"], cwd=layout["tmp"], env=env, capture_output=True, text=True, check=False, timeout=60
    )
    assert (proc.returncode, proc.stdout) == (0, "fake-npm-stdout --version\n"), proc.stderr


def test_pinned_real_tool_does_not_bypass_the_guard(layout):
    proc = _run(layout, "npm", ["ci"], layout["worktree"], {"AGENT_REAL_NPM": str(layout["fake_bin"] / "npm")})
    _assert_refused(layout, proc)


# --- the npx wrapper and AGENT_SHIM_TOOL ----------------------------------------


def _run_path(layout: dict[str, Path], tool_path: Path, args: list[str], cwd: Path, extra_env=None):
    env = {
        "PATH": f"{layout['shim_dir']}:{layout['fake_bin']}:/usr/bin:/bin",
        "HOME": str(layout["tmp"]),
        "FAKE_NPM_LOG": str(layout["log"]),
        "FAKE_NPM_SAFE_ROOT": str(layout["tmp"]),
        **(extra_env or {}),
    }
    return subprocess.run(
        [str(tool_path), *args], cwd=cwd, env=env, capture_output=True, text=True, check=False, timeout=60
    )
NPX_REFUSALS: dict[str, tuple[list[str], str, str, str | None, bool]] = {
    **{
        case: (args, reason, reason, local_bin, False)
        for case, (tool, args, reason, local_bin) in LINK_ALLOWLIST_LAUNCH_REFUSALS.items()
        if tool == "npx"
    },
    **{
        case: (args, legacy_reason, fetch_reason, None, True)
        for case, (tool, args, legacy_reason, fetch_reason) in PRE_LINK_LAUNCH_REFUSALS.items()
        if tool == "npx"
    },
}


def test_npx_wrapper_runs_its_sibling_shim_whatever_path_says(layout):
    """Defect class: npx wrapper looks up npm via PATH instead of physical sibling, reaching unguarded real npm."""
    _populate_local_bins(layout["primary"] / "node_modules", ["sh"])
    proc = _run_path(
        layout,
        layout["shim_dir"] / "npx",
        ["--no", "--", "sh", "-c", "npm ci"],
        layout["worktree"],
        {"PATH": f"{layout['fake_bin']}:{layout['shim_dir']}:/usr/bin:/bin"},
    )
    _assert_refused(layout, proc)
    assert "agent npx shim refused" in proc.stderr


def _copied_npx(layout: dict[str, Path], sibling: str, *, guard: bool = True) -> Path:
    """The npx wrapper copied into another shim directory whose sibling `npm` is ``sibling``."""
    tooling = layout["tmp"] / "copied-tooling"
    shim_dir = _release_shim_dir(tooling)
    shutil.copy2(NPX_SOURCE, shim_dir / "npx")
    if guard:
        shutil.copy2(GUARD_SOURCE, shim_dir.parent / "npm_guard.py")
    (tooling / ".venv" / "bin").mkdir(parents=True)
    (tooling / ".venv" / "bin" / "python").symlink_to(sys.executable)
    npm = shim_dir / "npm"
    if sibling == "symlink-to-real-npm":
        npm.symlink_to(layout["fake_bin"] / "npm")
    elif sibling == "regular-file-without-marker":
        shutil.copy2(layout["fake_bin"] / "npm", npm)
    elif sibling == "symlink-to-the-shim":
        npm.symlink_to(SHIM_SOURCE)
    else:
        assert sibling == "shim"
        shutil.copy2(SHIM_SOURCE, npm)
    return shim_dir / "npx"


def _assert_npx_unguarded_refused(layout: dict[str, Path], proc: subprocess.CompletedProcess[str]) -> None:
    assert proc.returncode == 127, proc.stderr
    assert "is not the guarded npm shim" in proc.stderr and "refusing to run npx unguarded" in proc.stderr
    assert proc.stdout == ""
    assert _fake_calls(layout) == []
    assert _sentinels_intact(layout)


NPX_DESTROYER = ["ci", "--ignore-scripts", "--no-audit", "--no-fund", "--offline"]


@pytest.mark.parametrize(
    "sibling,guard",
    [
        ("symlink-to-real-npm", True),
        ("symlink-to-real-npm", False),
        ("regular-file-without-marker", True),
        ("symlink-to-the-shim", True),
        ("shim", False),
    ],
    ids=str,
)
@pytest.mark.parametrize("args", [NPX_DESTROYER, ["--version"]], ids=" ".join)
def test_copied_npx_beside_anything_but_the_guarded_shim_fails_closed(layout, sibling, guard, args):
    """Review reproduction: a copied wrapper must never run a sibling that is not the guarded npm shim."""
    proc = _run_path(layout, _copied_npx(layout, sibling, guard=guard), args, layout["worktree"])
    _assert_npx_unguarded_refused(layout, proc)


def test_copied_npx_beside_the_guarded_shim_works_as_before(layout):
    """Defect class: copied npx beside the guarded npm shim fails to refuse destructive calls or blocks --version."""
    npx = _copied_npx(layout, "shim")
    proc = _run_path(layout, npx, NPX_DESTROYER, layout["worktree"])
    if _HAS_FETCH_GUARD:
        _assert_fetch_refused(layout, proc)
    else:
        _assert_refused(layout, proc)
    assert "agent npx shim refused" in proc.stderr
    proc = _run_path(layout, npx, ["--version"], layout["worktree"])
    _assert_passed_through(layout, proc, "npx", ["--version"], layout["worktree"], 0)


HOSTILE_TOOL_VALUES = ["", "rm", "../npm", "npx; true", "NPX", "npx\n", "/usr/bin/npx"]


@pytest.mark.parametrize("value", HOSTILE_TOOL_VALUES, ids=repr)
def test_hostile_shim_tool_value_leaves_the_npm_shim_as_npm(layout, value):
    env = {"AGENT_SHIM_TOOL": value}
    proc = _run(layout, "npm", ["--version"], layout["worktree"], env)
    _assert_passed_through(layout, proc, "npm", ["--version"], layout["worktree"], 0)
    layout["log"].unlink()
    proc = _run(layout, "npm", ["ci"], layout["worktree"], env)
    _assert_refused(layout, proc)
    assert "agent npm shim refused `npm ci`" in proc.stderr


@pytest.mark.parametrize("case", sorted(NPX_REFUSALS))
def test_shim_tool_npx_on_the_npm_shim_is_still_guarded_as_npx(layout, case):
    """Defect class: setting AGENT_SHIM_TOOL=npx on the npm shim bypasses npx guard refusal."""
    args, legacy_reason, fetch_reason, local_bin, is_pre_link = NPX_REFUSALS[case]
    if local_bin is not None:
        _populate_local_bins(layout["primary"] / "node_modules", [local_bin])
    proc = _run(layout, "npm", args, layout["worktree"], {"AGENT_SHIM_TOOL": "npx"})
    if is_pre_link and _HAS_FETCH_GUARD:
        _assert_fetch_refused(layout, proc)
        assert fetch_reason in proc.stderr and "agent npx shim refused" in proc.stderr
    else:
        _assert_refused(layout, proc)
        assert legacy_reason in proc.stderr and "agent npx shim refused" in proc.stderr


@pytest.mark.parametrize("tool,extra_env", [("npx", {}), ("npm", {"AGENT_SHIM_TOOL": "npx"})], ids=str)
def test_real_tool_never_inherits_the_shim_tool_variable(layout, tool, extra_env):
    """Defect class: AGENT_SHIM_TOOL leaks into the real npx child process so an inner npm runs as npx."""
    (layout["fake_bin"] / "npx").write_text(
        '#!/usr/bin/env bash\nprintf "%s\\n" "${AGENT_SHIM_TOOL-unset}"\n', encoding="utf-8"
    )
    proc = _run(layout, tool, ["--no", "--", "vitest"], layout["worktree"], extra_env)
    assert (proc.returncode, proc.stdout) == (0, "unset\n"), proc.stderr


# --- wiring: dispatched shells resolve npm/npx to the shim ---------------------


def test_runner_merge_guard_path_resolves_npm_to_the_shim():
    from lu_machinery.agent_runtime import runner

    env = runner._apply_merge_guard(mode="danger", env={"PATH": "/usr/bin:/bin"})
    assert shutil.which("npm", path=env["PATH"]) == str(runner._SHIMS_DIR / "npm")


# --- git fixture diagnostic reporting (#10408) ---------------------------------


def test_git_diagnostics_dg02_fail_alias_rendering(tmp_path: Path) -> None:
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "config", "alias.diag-fail", "!echo diag-fail-out; echo diag-fail-err >&2; exit 128")
    with pytest.raises(subprocess.CalledProcessError) as exc_info:
        _git(tmp_path, "diag-fail")
    exc = exc_info.value
    assert (exc.returncode, exc.cmd, exc.stdout, exc.stderr) == (
        128,
        ["git", "diag-fail"],
        b"diag-fail-out\n",
        b"diag-fail-err\n",
    )
    rendered = exc_info.exconly()
    assert "fixture git stdout: b'diag-fail-out\\n'" in rendered
    assert "fixture git stderr: b'diag-fail-err\\n'" in rendered
    traceback_repr = str(exc_info.getrepr())
    assert "fixture git stdout: b'diag-fail-out\\n'" in traceback_repr
    assert "fixture git stderr: b'diag-fail-err\\n'" in traceback_repr
