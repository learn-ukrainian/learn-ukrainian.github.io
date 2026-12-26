# Working Prototype — «Мовний рентген» + UA-GEC Exercise + Word Atlas + Practice Hub

> **Saved without its data.** The folder `data/` is written by `build_data.py` and is one megabyte, so it is not kept
> here. To run the demo, fetch it from the closed draft #14247 first, from the root of the repository. Do not commit it.
>
> ```bash
> git fetch origin refs/pull/14247/head
> git archive bbb2c41f36a89767930baf2c2f52985c6fda828e docs/research/ideas-2026-12-22/cto-idea-neon-xray2-prototype/data \
>   | tar -x --strip-components=4 -C docs/research/ideas-2026-12-22/text-xray
> ```

Interactive prototype for [`proposal.md`](proposal.md) showing four distinct screens running over **one shared engine (`engine.js`)** and **one shared data/rule layer (`data/*.json`)** built directly from project data:

1. **Перевірити текст** — Paste or edit any Ukrainian text for live ULIF stress (with honest homograph refusal), `#9603`-scoped calque and Russianism checks, Heritage Shield (1907) protection, CEFR tinting, inline Atlas card inspection, and one-tap export to Practice Hub.
2. **Знайти й виправити** — The classic find-and-fix exercise over **6 verbatim, real human-annotated UA-GEC passages** (`A2`, `B1`, `B2–C1`, CC BY 4.0 — never invented Ukrainian). Supports **solo by level** and **teacher test picker** (filter by level and error type, copy a shareable static URL `?screen=exercise&test=<id>`). The same engine, VESUM forms, and shared calque rules grade student answers.
3. **Картка Атласу** — Real Word Atlas cards (`279` entries extracted from `data/atlas.db` + `#9603` `usageSources` + ULIF stress + VESUM forms; zero SUM-11, zero Russian sources).
4. **Практика** — Fail-closed (`#6073`) Practice Hub `CustomSet` (`learn_ukrainian_custom_sets_v1`) with playable `heritage`, `stress`, and `cloze` drills built from either the user's text or completed UA-GEC exercises.

## Files

- [`index.html`](index.html), [`styles.css`](styles.css), [`app.js`](app.js) — UI shell (zero linguistic data packed into `index.html`).
- [`engine.js`](engine.js) — Shared Ukrainian tokenizer, ULIF/VESUM form resolver, `#9603` rule matcher, UA-GEC exercise grader, and Practice Hub `CustomSet` builder.
- [`build_data.py`](build_data.py) — Deterministic builder extracting `./data/*.json` (and `./data/offline-mirror.js` for `file://` fallback) directly from `registry/lexicon/heritage_pairs.yaml`, `site/src/data/lexicon-browse-meta.json`, `data/atlas.db`, `data/vesum.db`, `data/sources.db`, `data/movne_pytannya.db`, and `data/ua-gec/`.
- [`verify_demo.mjs`](verify_demo.mjs) — Automated verification suite.
- [`preview-desktop.png`](preview-desktop.png), [`preview-exercise-desktop.png`](preview-exercise-desktop.png), [`preview-phone.png`](preview-phone.png), [`preview-exercise-phone.png`](preview-exercise-phone.png) — Headless Chrome renders at desktop (`1366×850`) and phone (`390×844`) widths.

## How to Run

### Local HTTP server (fetches `./data/*.json` shards over HTTP, mirroring live site)

```bash
.venv/bin/python -m http.server 8080 --directory docs/research/ideas-2026-12-22/text-xray
# Open http://localhost:8080/
# Or open a teacher-shared UA-GEC exercise directly:
# http://localhost:8080/?screen=exercise&test=uagec-b1-office-1026
```

### Offline direct open

Open `index.html` directly in any browser (uses `data/offline-mirror.js` automatically when `file://` blocks `fetch()`).

### Rebuild data shards & run verification

```bash
.venv/bin/python docs/research/ideas-2026-12-22/text-xray/build_data.py
node docs/research/ideas-2026-12-22/text-xray/verify_demo.mjs
```
