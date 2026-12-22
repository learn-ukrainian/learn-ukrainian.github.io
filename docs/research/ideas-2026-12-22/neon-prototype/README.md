# Working Demo — «Мовний рентген» (Ukrainian Text X-Ray & Decolonization Clinic)

Standalone, offline-capable interactive prototype for Idea #1 in [`../neon.md`](../neon.md).

![Rendered preview of the Мовний рентген browser prototype](./preview.png)

## What Is Inside

- [`index.html`](./index.html) — Complete zero-dependency browser workbench powered by verified records extracted from our Sources corpus (`ulif_forms`, `vesum.db`, Borys Antonenko-Davydovych *Як ми говоримо*, *Movne Pytannia*, `puls_cefr`, `grac_frequency.db`, and Borys Hrinchenko 1907). Zero external requests; zero Russian sources; zero СУМ-11.
- [`verify_demo.mjs`](./verify_demo.mjs) — Automated Node.js check confirming JS validity, calque matching, Heritage Shield protection, homograph refusal, and 9/9 one-click fix convergence.
- [`preview.png`](./preview.png) — Headless Chrome render of `index.html` running on Sample 1 (`Лист із офісу`).

## How to View and Run

### 1. Open directly in any browser (zero setup)

Open `docs/research/ideas-2026-12-22/neon-prototype/index.html` directly from your file manager or serve the folder locally:

```bash
.venv/bin/python -m http.server 8080 --directory docs/research/ideas-2026-12-22/neon-prototype
# Then open http://localhost:8080/
```

### 2. What to try in the live demo

1. **Sample 1 (`Лист із офісу`):** Observe 9 live calques flagged with Borys Antonenko-Davydovych citations + VESUM `:bad` tags, 2 **Heritage Shield** badges (`надіюся`, `листопаді` — proving they are *not* Russianisms), and dotted amber homographs (`замок`, `дорога`, `роботи`).
2. **Click any red/amber highlight or sidebar finding:** Click **«Виправити»** to apply the idiomatic Ukrainian fix in place and watch the X-Ray, CEFR bar, and ULIF stress marks update immediately.
3. **Click any word:** Inspect its ULIF stress(es), homograph note, PULS CEFR level, Hrinchenko (1907) status, and direct link to Word Atlas (`/lexicon/<lemma>/`).
4. **Click `Build Practice Deck`:** Preview the FSRS-ready JSON deck generated automatically from the user's own text.
5. **Switch to Sample 2 (`Софія й мова`) or Sample 3 (`Сковорода й Грінченко`)** — or paste your own Ukrainian sentences into the editor.

### 3. Run the automated verification script

```bash
node docs/research/ideas-2026-12-22/neon-prototype/verify_demo.mjs
```
