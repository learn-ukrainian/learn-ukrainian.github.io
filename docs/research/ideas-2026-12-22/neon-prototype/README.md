# Working Demo — «Мовний рентген» (X-Ray + Word Atlas + Practice Hub as One Tool)

Standalone, offline-capable, phone-sized interactive prototype for Idea #1 in [`../neon.md`](../neon.md), updated to show **Text X-Ray (`/lexicon/xray/`)**, **Word Atlas (`/lexicon/<slug>/`)**, and **Practice Hub (`/practice/`)** operating as a single tool on one shared rule source.

![Desktop render of the unified X-Ray + Atlas prototype](./preview.png)

![Phone-sized (390×844) render of X-Ray, Atlas Card, and Practice Hub Deck](./preview-phone.png)

## What Is Inside

- [`index.html`](./index.html) — Zero-dependency offline browser workbench backed by **213 real Word Atlas cards** (`data/atlas.db` + `lexicon-browse-meta.json` `#9603` `usageSources` + ULIF MCP), **252 verified Sources tokens**, **5 SHA-256-bound `PracticeHeritageItem` drills** verbatim from `registry/lexicon/heritage_pairs.yaml`, and **145 ULIF `PracticeStressItem` vowel-tap drills** matching `PracticeStress.tsx`. Zero external requests; zero Russian sources; zero СУМ-11.
- [`verify_demo.mjs`](./verify_demo.mjs) — Automated Node.js check verifying JS syntax, real Atlas card & `#9603` `usageSources` integrity, 9/9 calque detection & 1-click fix convergence, 0 false positives on clean Ukrainian, Heritage Shield protection, ULIF homograph refusal, exact Practice Hub `CustomSet` / `PracticeHeritageItem` / `PracticeStressItem` schemas, and zero Russian / СУМ-11 leakage.
- [`preview.png`](./preview.png) — Headless Chrome desktop render (`1366×850`).
- [`preview-phone.png`](./preview-phone.png) — Headless Chrome phone render (`390×844`) showing the 3-view mobile flow.

## How to View and Run

### 1. Open directly in any browser (zero setup)

Open `docs/research/ideas-2026-12-22/neon-prototype/index.html` directly from your file manager or serve the folder locally:

```bash
/home/ops/learn-ukrainian/.venv/bin/python -m http.server 8080 --directory docs/research/ideas-2026-12-22/neon-prototype
# Then open http://localhost:8080/
```

### 2. What to try in the live demo

1. **1. Рентген (`/lexicon/xray/`):** On Sample 1 (*Лист із офісу*), inspect 9 `#9603`-scoped calques/Russianisms, 2 Heritage Shield words (*надіюся*, *листопаді*), and dotted amber ULIF homographs (*замок*, *дорога*, *роботи*). Click **«Виправити»** to rewrite in place.
2. **2. Картка Атласу (`/lexicon/<slug>/`):** Tap **any word** in the text (e.g., *міроприємстві*, *вірна*, *замок*, *надіюся*, *відчинити*) or tap **«Картка Атласу»** on any finding to open its real Word Atlas card with ULIF stress, VESUM morphology forms, `#9603` digest-bound usage box, meaning, synonyms, course appearances, clickable replacement jump, and `/practice/?lemmaId=<slug>` link.
3. **3. Практика (`learn_ukrainian_custom_sets_v1`):** Tap **«У Практику →»** to inspect the `#6073` fail-closed attestation bar, save the `CustomSet` JSON into `localStorage` under Practice Hub's exact key `learn_ukrainian_custom_sets_v1`, and play live drills in the three currently enabled Practice modes (`heritage`, `stress`, and `document-context` `cloze`).
4. **Phone check:** Resize to `390×844` — the 3-tab top navigation (`1. Рентген` · `2. Картка Атласу` · `3. Практика`) switches cleanly with 44 px+ touch targets and zero horizontal overflow.

### 3. Run the automated verification script

```bash
node docs/research/ideas-2026-12-22/neon-prototype/verify_demo.mjs
```
