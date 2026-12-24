#!/usr/bin/env bash
# The commit checks of a cloud session: git_hook.sh <pre-commit|commit-msg|pre-push> <Git's own arguments>.
# They are the checks of .githooks/ without the parts that need our servers (docs/runbooks/cloud-agents.md).
set -euo pipefail

stage="$1"
shift
root="$(git rev-parse --show-toplevel)"
launcher="$root/scripts/pre_commit/project_python.sh"
config="$root/.pre-commit-config.yaml"
hook_dir="$(git rev-parse --path-format=absolute --git-common-dir)/hooks"

run_stage() {
  bash "$launcher" -m pre_commit hook-impl -c "$config" --hook-type "$stage" --hook-dir "$hook_dir" -- "$@"
}

case "$stage" in
  pre-commit)
    run_stage "$@"
    ;;
  commit-msg)
    bash "$launcher" "$root/scripts/cloud/scan_messages.py" --file "$1"
    run_stage "$@"
    ;;
  pre-push)
    updates="$(cat)" # empty when there is nothing to push
    feed() { [[ -z "$updates" ]] || printf '%s\n' "$updates"; }
    feed | bash "$launcher" "$root/scripts/cloud/scan_messages.py" --push "$2"
    feed | bash "$launcher" "$root/.githooks/check-pytest-stamp.py" "$@"
    # The type check of an earlier commit leaves a cache that the gate would refuse as an untracked input.
    git -C "$root" clean -fdXq .mypy_cache
    # The secret, leak and X-Agent checks over every outgoing commit.
    feed | bash "$launcher" "$root/.githooks/pre_push_gate.py" --launcher "$launcher" --config "$config" "$@"
    if command -v git-lfs >/dev/null; then
      feed | git lfs pre-push "$@"
    fi
    ;;
  *)
    echo "git_hook.sh: unknown stage $stage" >&2
    exit 2
    ;;
esac
