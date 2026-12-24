#!/usr/bin/env bash
# Make a cloud session of Claude Code a workplace for this repository: the pinned uv, Python and
# lu-machinery, and the commit checks. Runs in the environment's setup script and again at the start of a
# session; a repeat run takes seconds. Guide: docs/runbooks/cloud-agents.md
set -euo pipefail

repo="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd -P)"

# First, so that a setup which stops below leaves hooks that refuse a commit, never an unchecked one.
bash "$repo/scripts/cloud/install_hooks.sh"

# uv refuses this project when its version differs from the pin. Install the pinned one over the image's own,
# from outside the project, where the pin does not apply yet.
uv_pin="$(sed -n 's/^required-version = "==\([0-9.]*\)"$/\1/p' "$repo/pyproject.toml")"
if [[ -z "$uv_pin" ]]; then
  echo "cloud setup: pyproject.toml pins no uv version" >&2
  exit 1
fi
if [[ "$(cd / && uv --version | cut -d' ' -f2)" != "$uv_pin" ]]; then
  (cd / && UV_TOOL_BIN_DIR="$(dirname "$(command -v uv)")" uv tool install --quiet --force "uv==$uv_pin")
fi

# The environment CI installs. --locked checks every download against uv.lock, the lu-machinery release wheel
# included. The three machine-learning wheels are left out as in CI: no unit test imports them. It lies outside
# the clone, because the push gate refuses untracked Python files in it and a fresh clone would lose it.
cd "$repo"
UV_PROJECT_ENVIRONMENT="$HOME/.lu-cloud/venv" uv sync --locked --python "$(cat .python-version)" \
  --no-install-package torch --no-install-package torchvision --no-install-package open-clip-torch
ln -sfnT "$HOME/.lu-cloud/venv" .venv
git clean -fdXq packages/v4-runtime # what building that package left behind

# Fetch the commit checks now, the secret scan among them, so the snapshot of the environment holds them.
.venv/bin/python -m pre_commit install-hooks

echo "cloud setup: ready ($(uv --version), $(.venv/bin/python --version)," \
  "lu-machinery $(.venv/bin/python -c 'import importlib.metadata as m; print(m.version("lu-machinery"))'))"
