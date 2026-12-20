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

# Launcher cores through 0.1.141 name Sonnet 5.5 as the settings model in their help.
for arg in "$@"; do
  case "$arg" in
    --) break ;;
    -h|--help)
      printf 'Default model without --model or LAUNCHER_MODEL: the project settings model, claude-opus-5-5\n'
      printf '(this replaces any other project settings model named below).\n'
      break
      ;;
  esac
done
# Model/effort: inject only when --model / --effort (or LAUNCHER_MODEL /
# LAUNCHER_EFFORT) are set. Otherwise Claude Code resolves its model from
# settings (repository default: Opus 5.5) or a resumed
# session. Explicit named agents stay pinned; the driver launcher pins Opus.
launcher_main claude interactive "$@"
