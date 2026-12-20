#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export LU_PRODUCT_ROOT="$ROOT"
bootstrap_python="${LEARN_UKRAINIAN_PYTHON:-${LEARN_UKRAINIAN_PRIMARY_REPO_ROOT:+$LEARN_UKRAINIAN_PRIMARY_REPO_ROOT/.venv/bin/python}}"
case "$bootstrap_python" in
  /*) ;;
  *) echo "Set LEARN_UKRAINIAN_PYTHON to an absolute trusted interpreter path" >&2; exit 2 ;;
esac
source "$("$bootstrap_python" -I -c 'from lu_machinery.common.repo_root import machinery_path; print(machinery_path("lib/launcher_core.sh"))')"

for arg in "$@"; do
  case "$arg" in
    --) break ;;
    --force) launcher_error "CTO launchers reject --force; run --help."; exit 2 ;;
    -h|--help)
      printf 'CTO defaults (these replace the generic driver defaults below): --epic epics --effort high;\n'
      printf '  --model claude-opus-5-5 unless --model or LAUNCHER_MODEL is given.\n'
      printf '  --force is refused.\n'
      ;;
  esac
done
# The lane and default model are wrapper options: scope re-entry and successors
# replay the caller's argv, and this wrapper adds them exactly once. The model is
# a --model option because launcher cores before machinery #2643 admit Opus only
# from the command line; a caller's --model comes later and wins.
LC_WRAPPER_LAUNCHER_ARGS=(--epic epics --model "${LAUNCHER_MODEL:-claude-opus-5-5}")
LAUNCHER_EFFORT="${LAUNCHER_EFFORT:-high}" \
launcher_main claude driver "$@"
