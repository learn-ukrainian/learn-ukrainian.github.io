# CLAUDE.md

Learn Ukrainian is a free Ukrainian curriculum (A1–C2 plus history, biography and literature tracks)
with a public Astro site. It is permanently non-commercial (decided 2026-04-19), so non-commercial
licences (CC BY-NC, RAIL-NC) are acceptable.

## Operator Contract

- Rules core: injected at launch as `<rules-core>`. If it is missing, load
  `curl -s 'http://localhost:8765/api/rules?scope=core&format=markdown'`. It binds.
- [`AGENTS.md`](AGENTS.md) holds the shared repository rules. Read it too.
- Load further rules by task: `/api/rules?scope=task:<name>`, names in `.claude/rules/task-scoped-reading.md`.
  `scope=full` starts with the operator's contract, `operator-expectations.md`.
- The operator's standing rules and open decisions are in issue #14207.
- Models and routing: the model catalog (`lu_machinery/config/model_catalog.yaml` and its runtime
  override) and `/api/rules?scope=task:routing`. Do not write model names here.

Shared rules, skills and `lu_machinery` come from the installed `lu-machinery` release pinned in
`pyproject.toml`; change them in the machinery repository. Product rules live in `agents_extensions/`.
`.claude/` is a deployed copy.

## Where things are

| Need | Look in |
| --- | --- |
| Any document, data store or resource | `docs.find` (below), then [`docs/README.md`](docs/README.md) |
| Module order and slugs; plans | `curriculum/l2-uk-en/curriculum.yaml`; `curriculum/l2-uk-en/plans/` |
| Core A1–B2 (fresh-build engine) | [`fresh-build-build-program.md`](docs/epics/fresh-build-build-program.md) |
| Tracks still on V7 | [`v7-design-and-corpus.md`](docs/best-practices/v7-design-and-corpus.md) |
| A1/A2 presentation, before any build | [`ulp-presentation-pattern.md`](docs/best-practices/ulp-presentation-pattern.md) |
| Biographies | [How one biography is made](docs/bio-epic/how-history-and-biographies-were-made.md#how-one-biography-is-made) |
| Source material we already hold | [`corpus-inventory.md`](docs/corpus-inventory.md) |
| Scripts; engineering standards; decisions | [`SCRIPTS.md`](docs/SCRIPTS.md); `docs/best-practices/`; `docs/decisions/` |
| L1-agnostic course (`l2-uk-direct`) | `docs/l2-uk-direct/` |

## Commands

Dispatch worktrees have no `.venv` and are sparse: `curriculum/` and most site data are left out, so
a missing path may still be tracked (`git ls-tree HEAD <path>`).

```bash
PY="$(git rev-parse --path-format=absolute --git-common-dir)/../.venv/bin/python"
"$PY" -m lu_machinery.docs.find "<query>"        # search docs, data stores and code
"$PY" -m pytest tests/<file>.py -q               # affected tests only; CI runs the full suite
"$PY" -m ruff check <files>
"$PY" -m scripts.build.fresh.cli --help          # core A1–B2 lessons
"$PY" scripts/build/v7_build.py <level> <slug> --worktree
"$PY" scripts/audit_module.py <module.md>
npm run dev:starlight                            # site on port 4321; build:starlight builds it
```

Setup: [`CONTRIBUTING.md`](CONTRIBUTING.md#installation).

## Never

- Guess a Ukrainian form, stress or meaning. Use the `verify-ukrainian` skill and the `sources` tools.
- Use Russian-language sources or СУМ-11.
- Change an accepted module, or publish a new page for the first time, without operator approval.
- Edit in the primary checkout or push to `main`. Work in `.worktrees/dispatch/<agent>/<task>/`.
- Hand-edit `.claude/`. Edit `agents_extensions/`, then run `npm run agents:deploy`.
- Run or extend the V3–V6 pipelines.
- Put secrets, host details or private words in this public repository.

Write plainly and lead with the result.
