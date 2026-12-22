# KubeSim Prototype (Real-Data Browser Incident Triage)

Interactive prototype for [`../cto-idea-neon-kubesim2.md`](../cto-idea-neon-kubesim2.md).

## What it demonstrates

- **Compiled from real repository data (no hand lists):** `build_data.py` reads real `setup.sh` manifests, `verify.sh` assertions, and `solution.sh` fixes from `kube-dojo/kubedojo-labs` (`cka-5.2-application-failures` steps 1–4 and `cka-5.6-services` steps 1–2), joins EN/UK lesson frontmatter from `kube-dojo/kube-dojo.github.io`, and links exact Daily Dojo unit IDs from `src/data/daily/*.ts`.
- **Works offline and over HTTP:** Fetches `./data/incidents.json` over HTTP and falls back cleanly to `./data/offline-mirror.js` when opened directly from disk (`file://`).
- **Ukrainian-first bilingual UI:** Learner-facing interface, incident briefs, hints, and debriefs default to VESUM/ULIF-verified Ukrainian (with an instant `UA / EN` switch), while `kubectl` commands, YAML, and cluster output stay in English per `kube-dojo/src/content/docs/uk/glossary.md`.
- **Phone and desktop usable:** Combines a real `kubectl` terminal (`k` alias, history, quick inspection chips) with a live YAML manifest editor (`kubectl apply`) and Daily Dojo lapse recommendations (`kubedojo-daily-v1` + `kubedojo-daily-stats-v1`, read-only).

## Run locally

- Open `index.html` directly in any browser (works offline via `data/offline-mirror.js`), or serve this directory over local HTTP so `index.html` fetches `./data/incidents.json`.
- Rebuild real data from sibling `kube-dojo` and `kubedojo-labs` checkouts:
  ```bash
  .venv/bin/python docs/research/ideas-2026-12-22/cto-idea-neon-kubesim2-prototype/build_data.py \
    --kube-dojo-dir ../kube-dojo --labs-dir ../kubedojo-labs
  ```
- Run the deterministic engine and data verification suite:
  ```bash
  node docs/research/ideas-2026-12-22/cto-idea-neon-kubesim2-prototype/verify_demo.mjs
  ```
