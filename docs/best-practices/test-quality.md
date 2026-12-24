# Test Quality Best Practices

> **Scope:** every new or changed test in this repository (Python and JS/TS). Binding
> summary: `agents_extensions/shared/rules/workflow.md` § Tests (#11226).

---

## The rule

**The CTO approves a specific new test only when it names the defect class it can fail for
(in the test name or docstring) and falls in no D class.**

D1–D7 are "do not write". K1–K13 are "must test". K (protected) is evaluated first and
overrides every D class. Unresolved protection means keep the test.

Protection is for demonstrated behaviour, not blanket immunity for a directory; but a
K-tagged test is never deleted by the pruning pipeline, only proposed for critical-seat
review.

## Do not write (D1–D7)

All qualifiers of a class must hold. Each of the eleven
[test-prune categories](https://github.com/agentic-machinery/machinery/blob/main/agents_extensions/shared/skills/test-prune/references/categories.md)
(slug in backticks) falls in exactly one class below; the table after the list repeats the
mapping.

- **D1** asserts only what something else already enforces, and that enforcer is kept:
  a runtime-enforced schema/validator another kept test exercises, or a schema check, linter
  or type checker that CI already runs and that fails on the same defect (imports, types,
  syntax, schema-required fields: `lint-duplicate`), or the behaviour of Python, pytest or a
  third-party library, whose own suite owns it (`library-behaviour`). Python annotations are
  not runtime enforcement for untrusted input; schema-rejection tests (e.g. agentic-machinery/machinery `tests/api/test_fleet_board_v1.py:80-110`) stay.
- **D2** asserts only that a mock was called or got the arguments the test passed, or that a
  fake returned what the test told it to return (`mock-tautology`), where the call is not
  itself the contract. Interaction contracts stay: dispatch destination, read-only access, no network/process launch,
  exactly-once cleanup (e.g. `tests/test_mcp_sources_server.py:823-827`).
- **D3** import/smoke test duplicated by a behaviour test AND not a clean-process
  startup/packaging test (`tests/test_delegate_import_clean.py:11-28` and
  `tests/test_source_clis_entrypoint.py:44-58` stay).
- **D4** duplicate case or test: it takes a path with no new branch, boundary or input
  partition (`duplicate-parametrization`), runs only code and assertions another passing test
  already covers (`subsumed-by-coverage`), or is a slow end-to-end test whose assertions a
  unit test already makes (`slow-duplicate-integration`). Name the covering test. A
  different partition on the same code path is not a duplicate (Unicode NEL/LS/PS cases in
  `tests/test_cli_tail_timeouts.py:120-140` stay).
- **D5** speed claim (wall-clock "is fast"), fixed real sleep to force ordering, or other
  dependence on wall-clock time or an ordering race (`timing-flaky`).
  Bounded-liveness/stall guards and documented budgets stay until an equivalent
  replacement passes (agentic-machinery/machinery `tests/api/test_context_cost.py`,
  agentic-machinery/machinery `tests/api/test_fleet_board_ops.py:92-120`). Deterministic-clock tests are never
  "timer" tests.
- **D6** change-detector assertions: incidental words, headings or line counts of Markdown,
  rules, skills, help or messages (`prose-pinning`), or DOM, HTML, JSON key order or snapshot
  text no consumer reads (`structure-pinning`), or a constant, default or config value equal
  to its own literal (`config-echo`). Required CLI help sections and exit-code
  descriptions (`agents_extensions/shared/rules/cli-help-standard.md:11-26`; e.g.
  `tests/hygiene/test_retention_engine_cli_help.py:19-24`), operational messages that
  are contracts, and output another component reads stay.
- **D7** retired path or dead code (`dead-code`: a symbol no production path calls), only
  with verified absence of supported callers (`git grep`), compatibility/migration/rollback
  use and historical readers; a governing doc alone is not enough.

| Test-prune category | Class |
| --- | --- |
| `subsumed-by-coverage` | D4 |
| `config-echo` | D6 |
| `lint-duplicate` | D1 |
| `prose-pinning` | D6 |
| `mock-tautology` | D2 |
| `library-behaviour` | D1 |
| `structure-pinning` | D6 |
| `duplicate-parametrization` | D4 |
| `dead-code` | D7 |
| `slow-duplicate-integration` | D4 |
| `timing-flaky` | D5 |

K comes first for carve-outs: a clean-process import check is K10, a snapshot or structure
that is itself a public output or contract another component reads is K10, and a test tied
to a named bug is K7, so none of them is caught by a D class above.

## Must test (K1–K13, protected)

- **K1** security code (hooks, launchers, credentials, admission, sandbox, opsec scans,
  write/merge guards).
- **K2** shipping gates and audits.
- **K3** Ukrainian-language correctness (VESUM/sources, stress, morphology,
  Russian-shadow, word-card certification).
- **K4** persistence, migrations, storage topology, dataset integrity/export, lexdata.
- **K5** orchestration lifecycle and deterministic race fixes.
- **K6** external-format parsing and protocol translation.
- **K7** any identified regression test, any age.
- **K8** fixture mirrors for rules/prompt deploy checks.
- **K9** application lifecycle, resource cleanup (e.g.
  agentic-machinery/machinery `tests/api/test_context_cost.py`), bounded liveness, resource/call-count
  budgets.
- **K10** public CLI/API/output contracts, clean-process packaging/startup,
  dependency-patch guards, platform/environment isolation.
- **K11** test manifests/registries that name test files or node ids
  (`tests/test_repo_wide_marker_invariant.py` `KNOWN_REPO_WIDE_*`,
  `scripts/ci/history-tests.txt` + `lu_machinery/ci/split_tests.py:201-203`,
  `scripts/ci/components.json`, `lu_machinery/ci/pytest_shards.py` serial/perf lists and
  `SELECTION_DIGEST`, workflow path lists, `scripts/hygiene/store_access_baseline.json`,
  `lu_machinery/hygiene/lint_tmp_paths.py`): a deletion must update the manifest in the same PR
  or is refused.
- **K12** repo-wide AST/source-tree invariant scanners (`repo_wide` / `repo_invariant`
  markers).
- **K13** learner-facing frontend, e2e, accessibility, locale purity, MDX/Astro build
  contracts (`site/e2e`, `site/tests`); JS/TS deletion is out of scope until a TS rule set
  exists.

## Browser tests of pages (`site/e2e`)

A browser test that runs for every page makes every later pull request slower with each page
we add (#13671). Before you write one:

- **Data and finished HTML:** check them in a unit test or read the built files. No browser.
- **What shared code and styles do:** test one page of each kind.
- **What a single page can get wrong**, such as its pictures, width or contrast: test every page,
  but load it once and go through width, language and theme with the page's own switches. Opening
  a page with a stored choice is another path; test it on one page of each kind.
- Scan with `axeViolations` from `site/e2e/support/axe.ts`: the same findings, about twice as fast
  on a page without frames. It sets the options of the scan itself, so tell the builder only what
  to include or exclude.
- Move the page clock (`page.clock`) instead of waiting, and build a fixture once per worker, not
  once per test.
- When you make a test cheaper, break the page and see the new test fail where the old one did.

## In review

The `local-code-review` checklist (Step 5) asks every new test to name the defect class
it can fail for. A new or changed test in a D class is a finding the author fixes or
drops, raised under rule 6 of
[review policy §3](https://github.com/agentic-machinery/machinery/blob/main/agents_extensions/shared/skills/review-loop/references/policy.md#3-findings)
(machinery PR #2271 adds the rule). A test the diff leaves untouched is out of scope; the
weekly test-prune run owns it.
