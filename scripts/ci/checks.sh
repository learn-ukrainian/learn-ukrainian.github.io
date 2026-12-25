#!/usr/bin/env bash
# Lint and content-contract gates of the CI "Checks" job, in one place.
#
# Every check runs even when an earlier one fails, so one run reports every
# red check; the script exits non-zero if any failed. Needs the project .venv
# (python-ci-env), root `npm ci`, and full git history (origin/main diffs).
# Inputs from the event: EVENT_NAME, BASE_SHA, HEAD_SHA (all optional).
set -uo pipefail

failed=()
check() {
  local name="$1"
  shift
  echo "::group::${name}"
  if "$@"; then
    echo "::endgroup::"
  else
    echo "::endgroup::"
    echo "::error::${name} failed"
    failed+=("$name")
  fi
}

# Start a check now and report it at the end: the slow ratchets run beside the checks below.
bg_names=()
bg_pids=()
if [[ -n "${RUNNER_TEMP:-}" ]]; then
  bg_logs="$RUNNER_TEMP/checks-beside"
  mkdir -p "$bg_logs" || exit 1
else
  TMPDIR="${TMPDIR:-$PWD}"
  bg_logs="$(mktemp -d "$TMPDIR/.checks-beside.XXXXXXXX")" || exit 1
  trap 'rm -r -- "$bg_logs"' EXIT
  # Keep child scratch (including ESLint's Node compile cache) under the same cleanup.
  export TMPDIR="$bg_logs"
fi
check_beside() {
  local name="$1"
  shift
  "$@" >"$bg_logs/${#bg_pids[@]}" 2>&1 &
  bg_names+=("$name")
  bg_pids+=("$!")
}
finish_beside() {
  local status=0
  wait "${bg_pids[$1]}" || status=$?
  cat "$bg_logs/$1"
  return "$status"
}

# Bug-oriented rules and unused JS/TS code (docs/runbooks/ci-gate.md).
check_beside "Bug-rule ratchet" .venv/bin/python scripts/audit/bug_rule_ratchet.py
eslint_bug_rules() {
  local counts=scripts/ci/eslint-suppressions.json landed old
  # ESLint checks unused suppressions only for files it still lints.
  node -e '
    const fs = require("node:fs");
    for (const file of Object.keys(JSON.parse(fs.readFileSync(process.argv[1], "utf8")))) {
      if (!fs.statSync(file, { throwIfNoEntry: false })?.isFile()) {
        console.error(`${file}: stale ESLint suppressions for a missing file. Run ESLint with --prune-suppressions.`);
        process.exitCode = 1;
      }
    }
  ' "$counts" || return 1
  node_modules/.bin/eslint -c scripts/ci/eslint-bug-rules.mjs --suppressions-location "$counts" \
    site packages scripts pocketbase tests || return 1
  # The first landing has no older counts; after it no count may grow.
  landed="$(git ls-tree --name-only origin/main -- "$counts")" || return 1
  [ -n "$landed" ] || return 0
  old="$(git show "origin/main:$counts")" || return 1
  jq -e --argjson old "$old" '[to_entries[] | .key as $file | .value | to_entries[]
    | select(.value.count > ($old[$file][.key].count // 0)) | "\($file): more \(.key) than on main"]
    | if . == [] then true else (.[] | halt_error(1)) end' "$counts"
}
check_beside "ESLint bug rules" eslint_bug_rules

# Lint only; `ruff format --check` is not a gate (~2,050 files differ).
# The machinery package directory is named from this file's unresolved location
# (design-v1 amendment 1). In this checkout it is scripts/ itself and adds no
# path; a renamed machinery package is linted beside the product scripts/ tree.
machinery_dir="$(basename -- "$(dirname -- "$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -L)")")"
machinery_ruff=()
[ "$machinery_dir" = scripts ] || machinery_ruff=("$machinery_dir/")
check "Ruff" .venv/bin/python -m ruff check "${machinery_ruff[@]}" scripts/ tests/ agents_extensions/

# Cryptographic curriculum manifest canary: runs before any generator to inspect untouched tree
check "Curriculum manifest canary" .venv/bin/python scripts/audit/curriculum_manifest_canary.py --check

plan_validate() {
  # pull_request: only when the v2 plan inputs changed; other events always.
  if [ "${EVENT_NAME:-}" = pull_request ] && [ -z "$(git diff --name-only origin/main...HEAD -- \
      curriculum/l2-uk-en/lesson-plans curriculum/l2-uk-en/evidence \
      schemas/module-plan-v2.schema.json scripts/curriculum/validate)" ]; then
    echo "No v2 plan inputs changed; skipping the v2 plan validator."
    return 0
  fi
  local level_dir status=0
  # The runner has no VESUM (data/vesum.db is not in the repo): the VESUM lookups of
  # gates C12 and C23 are declared not_checked and printed, never passed. Every other
  # strict failure still fails, and plan-promote never declares it.
  # Nor has it the host-local review state (findings database, dispatch records, Sources
  # ledger): a promoted plan's dispatch binding is declared not_checked and printed, and
  # its committed promotion chain (plan-review-status reviewed_promoted) is still checked.
  for level_dir in curriculum/l2-uk-en/lesson-plans/*/; do
    if find "$level_dir" -maxdepth 1 -name '*.yaml' ! -name '_*' | grep -q .; then
      .venv/bin/python -m scripts.curriculum.validate "$(basename "$level_dir")" --all --strict \
        --not-checked-when-unavailable vesum --not-checked-when-unavailable dispatch_records || status=1
    fi
  done
  return "$status"
}
check "Plan Validate (v2 plans)" plan_validate
# Generated arc landing, module pages and site/src/data/arc-a1.json (#8397).
check "Arc landing drift" .venv/bin/python -m scripts.build.build_arc_landing a1 --check

word_atlas_ratchet() {
  .venv/bin/python -m scripts.practice_deck.io || return 1
  local base_ref="${BASE_SHA:-origin/main}" deck deck_args=()
  for deck in site/public/lexicon/*.json; do
    deck_args+=(--practice-deck "$deck")
  done
  .venv/bin/python scripts/audit/lint_word_atlas.py \
    --manifest site/src/data/lexicon-manifest.json \
    "${deck_args[@]}" --base-ref "$base_ref" \
    --baseline scripts/audit/word_atlas_lint_baseline.json --ratchet --update-baseline || return 1
  git diff --exit-code -- scripts/audit/word_atlas_lint_baseline.json
}
check "Run Word Atlas sense-lint ratchet (#6437)" word_atlas_ratchet

lesson_schema_drift() {
  .venv/bin/python scripts/build/generate_lesson_schema.py && git diff --exit-code docs/lesson-schema.yaml
}
check "Lesson schema drift" lesson_schema_drift
check "Lesson text" .venv/bin/python scripts/audit/check_lesson_text.py --changed-vs-base origin/main
check "MDX source parity" .venv/bin/python scripts/audit/check_mdx_source_parity.py --changed-vs-base origin/main
check "MDX forward parity" .venv/bin/python scripts/audit/check_mdx_forward_parity.py --changed-vs-base origin/main
check "Teacher cloze content" .venv/bin/python scripts/audit/check_teacher_cloze_content.py
check "Locked module not published" .venv/bin/python scripts/audit/check_locked_module_not_published.py --changed-vs-base origin/main
check "MDX generation drift" .venv/bin/python scripts/audit/check_mdx_generation_drift.py --changed-vs-base origin/main
check "Atlas manifest freshness" .venv/bin/python scripts/lexicon/check_manifest_freshness.py
check "Atlas manifest enrichment" .venv/bin/python scripts/audit/check_atlas_manifest_enrichment.py
check "Static practice assets" .venv/bin/python scripts/audit/check_static_practice_assets.py
check "Bug autopsy fields and INDEX" .venv/bin/python scripts/audit/check_postmortems.py --check
check "Validate BIO preparation capsules and active holds" .venv/bin/python -m scripts.ci.bio_preparation_gate

for i in "${!bg_pids[@]}"; do
  check "${bg_names[$i]}" finish_beside "$i"
done

if [ "${#failed[@]}" -gt 0 ]; then
  printf 'Failed checks:\n'
  printf '  %s\n' "${failed[@]}"
  exit 1
fi
echo "All checks passed."
