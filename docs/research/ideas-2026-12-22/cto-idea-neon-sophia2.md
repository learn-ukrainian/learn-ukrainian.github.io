# «Стіни Софії» — Your Name and a Thousand Years of Voices on the Walls of Saint Sophia

**Date:** 2026-12-22  
**Card:** `agentic-machinery/machinery#3178` (combined Saint Sophia proposal; builds on PR `#14240`, `#14225`, `#14227`)  
**Author:** Gemini 4 Neon High (`agy/cto-idea-neon-sophia2`)  
**Prototype:** [`cto-idea-neon-sophia2-prototype/index.html`](./cto-idea-neon-sophia2-prototype/index.html) (zero stored portal data; live Saint Sophia REST API online, VESUM/ULIF-verified Learn Ukrainian grammar bridge offline; verified at `1440×900` desktop and `390×844` phone)

---

## Summary

Combine **Opus 5.6's «Ваше ім’я на стіні Софії»** (PR `#14240`) with **Neon's «Стіни Софії»** epigraphic gallery into one calm, museum-grade page at `/sophia/` on `TrailPostShell.astro`.

The page opens with the personal hook visitors remember—**type your name and see who scratched it into Saint Sophia Cathedral's plaster centuries ago**—then opens naturally into **10 curated human voices** (fetched live by integer record ID only) and a **live Century, Language & Genre explorer** across the portal's catalogue (4,563 live records on 2026-12-22). Every inscription connects straight to our Ukrainian curriculum: A2 dative (`-ові/-еві`), A2/B1 vocative (`Го́споди`, `грі́шнику`), A1 alphabet lessons (beside 565 medieval alphabet scratches), Word Atlas (`/lexicon/`), Trail Post biographies (`/bio/danylo-romanovych/`), and the forthcoming Saint Sophia history lesson «Стіни Софії говорять» (`#14189`).

**Non-negotiable rule:** we store **none** of the Saint Sophia inscriptions portal's data—no readings, translations, dates, wall positions, commentaries, name lists, or images. Every inscription loads live from the portal's public REST API (only if their terms allow), credits the portal prominently, links directly to each record page and the portal home, and states plainly whenever the portal is slow or unreachable. Our page is a doorway to the portal's scholarship, never a mirror or replacement.

---

## What the user sees and can do, step by step

All learner-facing UI, buttons, and linguistic explanations are in VESUM- and ULIF-verified Ukrainian. Inside each inscription card, a collapsed toggle optionally shows the portal's own English translation (explicitly marked as AI-translated by the portal).

### 1. Search your name («Ваше ім’я на стіні»)

1. A visitor opens `/sophia/`. Directly under the title stands a prominent credit and link to **«Написи Святої Софії»** (`https://saintsophia.dh.gu.se/`, created by the National Conservation Area "St. Sophia of Kyiv", the National Museum of the History of Ukraine, and the University of Gothenburg).
2. Above the fold sits one search field with starter chips (*Марко*, *Іван*, *Олена*, *Борис*, *Володимир*, *Анна*, *Роман*, *Василь*). A notice beneath the input states that the typed name goes directly to the portal to perform the search; shareable URLs keep the name after `#` so browsers never send it to our site.
3. The visitor enters a Ukrainian name (any case form, with or without stress marks) or Latin name (searching the portal's English translations) and clicks **«Знайти»**.
   - Reuses PR `#14240`'s proven stem + case-ending matching, dual NFC + NFD queries (needed because the portal stores decomposed `й`/`ї` in many records), surname exclusion, and automatic saint filter (with an explicit caveat that automated filtering can miss edge cases).
   - Adds our own compact modern↔historical name equivalence table (*Іван ↔ Йоанн*, *Юрій ↔ Георгій*, *Степан ↔ Стефан*, *Семен ↔ Симеон*, *Федір ↔ Феодор*, *Микола ↔ Миколай*, *Василь ↔ Василій*, *Данило ↔ Даниїл*, *Ганна ↔ Анна*—all modern forms and historical variants verified in VESUM/ULIF except the portal's translation spelling *Йоанн*, paired with VESUM-attested *Іоанн* / *Йоан*) so searching *Іван* immediately offers a one-tap chip to also search *Йоанн* without silently multiplying API traffic.
4. The live inscription card presents:
   - A prominent top CTA button: **«Подивитися запис № … на порталі «Написи Святої Софії» ↗»**, linking directly to `https://saintsophia.dh.gu.se/inscriptions/id/<id>`.
   - **Three reading layers:** (a) original wall reading (`interpretative_edition` / `transcription`, normalizing private-use historical glyphs `Ѳ`, `ѳ`, `ꙗ` with ISO language tag), (b) modern Ukrainian translation (`translation_ukr`) with optional AI-translated English (`translation_eng`), and (c) expandable scholarly commentary (`comments_ukr`).
   - **Korniienko drawing (`CC BY-NC`) and live IIIF wall photo (`900px`)** side by side, each with an individual fallback if an image fails.
   - **Date range and wall panel** (`min_year`–`max_year`, guarding upstream outliers such as `max_year: 13015`, plus `panel.title`), an uncertainty notice when scholars mark `(?)` or alternate readings, previous/next arrows, and a one-tap **«Скопіювати посилання»** share button.

### 2. Cross the Living Language Bridge

Inside each inscription card, our own verified rules connect medieval Kyiv to living Ukrainian:

- **Dative (`-ові / -еві`):** When a wall inscription shows a dative name after *рабу своєму* differing only in historical `и` vs. modern `і` (*Маркови → Марко́ві*, *Іванови → Іва́нові*, *Петрови → Петро́ві*), a highlighted callout pairs both forms and links to `/a2/dative-nouns/`.
- **Vocative (`Го́споди`, `грі́шнику`):** When the translation includes a vocative address (*Господи*, *грішниче*), a concise callout explains Ukraine's living seventh case (*кличний відмінок*) and links to `/a2/vocative-expanded/` and `/b1/vocative-formal/`.
- **Word Atlas pills:** Common Ukrainian words in the translation (*писа́ти*, *стіна́*, *допомогти́*, *ім’я́*, *рука́*, *сло́во*, *син*, *рік*, *день*, *абе́тка*, *лі́тера*) appear as clickable chips opening live Word Atlas pages (`/lexicon/<slug>/`).

### 3. Explore deeper on the same page

Two peer tabs beside **«Ваше ім’я»** (`#voices` and `#explore`) extend the experience without clutter:

1. **«Обрані голоси» (10 Curated Voices):** Stored in our repo as **integer record IDs only** (`88`, `96`, `1033`, `1970`, `2318`, `3226`, `1387`, `2781`, `53`, `926`) plus our own neutral Ukrainian thematic labels and course links (medieval agreement, scribe's prayer, short woman's prayer, everyday colloquial dispute, living dative signature, court appeal, multilingual southern traveler, reflection on writing, European visitor's commemoration, and early dated signature—zero portal text, dates, places, or personal names stored). Selecting a card fetches that single record live via `/api/inscriptions/inscription/<id>/?depth=1`.
2. **«Століття, мови й жанри» (Live Explorer):** Queries `/api/inscriptions/search/` (`limit=6` per page) across:
   - **Languages:** Ukrainian (`language=5`), Church Slavonic (`1`), Polish (`4`), Ancient Greek (`3`), Latin (`2`), Armenian (`15`), Mixed (`13`), Modern Greek (`16`), accompanied by a P9-compliant historical-linguistics note clarifying that *давньоруська мова* (*руська* = Київська Русь) belongs to Kyivan Rus', not modern Russia.
   - **Centuries (`XI`–`XVII ст.`):** Filters by earliest paleographic date (`min_year__gte` & `min_year__lte`), explaining that scholars date graffiti as ranges.
   - **Genres:** Prayers (`genre=1`), Commemorations (`29`), **Alphabets (`7`, linking to `/a1/sounds-letters-and-hello/` so A1 learners see medieval Kyivans practicing Cyrillic on the plaster)**, Signatures (`27`), Musical notations (`31`), and Curses (`16`).

### 4. Women on these walls, history gateway, and outage handling

- **«Жінки на цих стінах»:** Retained from PR `#14240`, updated to attribute the ~3-in-100 figure to our December 2026 count of the portal's catalogue, link to the portal search, and lazily load four women's voices (*Олена*, *Марфа*, *Анна*, *Уляна*).
- **History gateway:** Links prominently to `#14189` «Стіни Софії говорять» (one empty constant until published) and `/bio/danylo-romanovych/`.
- **Slow or unavailable portal:** Shows a slow-response notice after 4 seconds and a clear unavailable state after 20 seconds or on HTTP/network failure, with a **«Спробувати ще раз»** button and a prominent link to `https://saintsophia.dh.gu.se/`. Beneath it, our own **offline-capable Learn Ukrainian grammar reference** (ULIF-stressed dative/vocative table, historical↔modern name pairs, and live lesson/Atlas links—zero portal data) remains fully usable.

---

## What it reads

Every inscription loads live in the browser. Zero portal records, metadata, or images are stored in our repo, build output, or test fixtures.

- **Live name & explorer search:** `GET https://saintsophia.dh.gu.se/api/inscriptions/search/?depth=1&limit=<n>&q=<query>&language=<id>&genre=<id>&min_year__gte=<y>&min_year__lte=<y>` (CORS `access-control-allow-origin: *` verified 2026-12-22).
- **Live curated voice by ID:** `GET https://saintsophia.dh.gu.se/api/inscriptions/inscription/<id>/?depth=1` (10 integer IDs only; zero portal text/dates/panels stored).
- **Live vocabularies:** `GET https://saintsophia.dh.gu.se/api/inscriptions/language/?limit=50` and `GET https://saintsophia.dh.gu.se/api/inscriptions/genre/?limit=50`.
- **Live imagery & links:** `https://img.dh.gu.se/saintsophia/...` (IIIF crops), `https://data.dh.gu.se/saintsophia/korniienkoimages/...` (`CC BY-NC` drawings), `https://saintsophia.dh.gu.se/inscriptions/id/<id>`, and `https://saintsophia.dh.gu.se/` (under page-scoped CSP `origins` in `TrailPostShell.astro`).
- **Existing site shell & PR `#14240` base:** `site/src/trail-post/shell/{TrailPostShell.astro,tokens.css,shell.css,Band.astro}`, `site/astro.config.mjs`, and PR `#14240` (`site/src/pages/sophia-names/{_names.ts,index.astro}`, unit and E2E specs).
- **Our own linguistic & course links:** VESUM and ULIF (verified via `sources` MCP at authoring time), `/a2/dative-nouns/`, `/a2/vocative-expanded/`, `/b1/vocative-formal/`, `/a1/sounds-letters-and-hello/`, `/lexicon/<slug>/`, `/bio/danylo-romanovych/`, `/practice/`, and the future `#14189` lesson path.

**Source policy:** Zero Russian or Russian-language sources; zero СУМ-11 anywhere.

---

## The smallest first version worth shipping

Build directly on PR `#14240`'s foundation (~5–7 days, zero new servers) in two slices:

1. **Slice 1 — Unified `/sophia/` page (hidden via `noindex` and sitemap exclusion until operator GO):** evolve PR `#14240`'s `_names.ts` and `index.astro` into `/sophia/` on `TrailPostShell.astro`; add the name-pair prompt, vocative bridge, Word Atlas pills, 10-ID **Curated Voices** tab, live **Century / Language / Genre** explorer, December 2026 women's attribution, and offline grammar table. Keep zero portal data in tests (synthetic unit fixtures and mocked Playwright routes) plus axe accessibility and `1440px`/`390px` light/dark checks.
2. **Slice 2 — Public launch (after operator GO on API terms and `#14189` readiness):** wire the `#14189` lesson link constant, lift `noindex` and sitemap exclusion, and link `/sophia/` from `#14189` and Trail Post navigation.

---

## How we will know users benefit

1. **Pre-launch gates:** zero stored portal data; 100% of Ukrainian copy verified with VESUM and ULIF; 0 axe violations, `>= 44px` tap targets, and zero horizontal overflow at `1440×900` and `390×844` (light and dark); Playwright proof of live rendering and 4s-slow / 20s-timeout / portal-down states.
2. **Post-launch outcomes (30 days, privacy-safe GoatCounter events only—never logging typed names):**
   - `>= 15%` of sessions click through to `saintsophia.dh.gu.se` (confirming real discovery of the portal).
   - `>= 20%` of visitors who view an inscription open a second Learn Ukrainian page (`/a2/dative-nouns/`, `/a2/vocative-expanded/`, `/a1/sounds-letters-and-hello/`, `/lexicon/`, `/bio/danylo-romanovych/`, or `#14189`).
   - Visitors explore beyond one name lookup (opening Curated Voices or the Century/Language Explorer).

---

## Risks

- **No formal API terms or record licence published by GRIDH:** docs say the REST APIs exist "to make the data open and reusable" and drawings carry `CC BY-NC`, but no formal Terms of Use or rate limits exist. *Mitigation:* keep `/sophia/` hidden (`noindex`) until the operator confirms terms or writes to the Gothenburg team.
- **Portal latency, downtime, or request load:** PR `#14240` measured `0.4–3s` (`7s` for 2-letter «Ян»). *Mitigation:* require `>= 2` characters, fetch curated voices one at a time on click, paginate explorer at `limit=6`, cancel stale fetches with `AbortController`, cache only in session memory, and show 4s slow / 20s down notices with Retry.
- **Upstream data quirks:** decomposed NFD `й`/`ї`, private-use glyphs (`\ue026`, `\ue027`, `\ue02f`), outlier `max_year: 13015`, AI-translated English. *Mitigation:* keep NFC+NFD queries, `oldLetters()`, `last > 2100` guard, and explicit AI-translation disclosure.
- **Saint filter & sparse women's records:** automated exclusion can miss edge cases; only ~3% of named records name a woman. *Mitigation:* state both caveats plainly and feature four women's voices.
- **API schema drift:** upstream fields could change. *Mitigation:* defensive field parsing, per-image fallbacks, and a lightweight periodic smoke check.

---

## What the council must decide

| # | Decision | Options | Recommendation |
| --- | --- | --- | --- |
| **1** | **API terms & outreach** | A. Rely on GRIDH's published "open and reusable" notice; B. Contact the Gothenburg / St. Sophia team before lifting `noindex` | **B (operator-only external contact):** build hidden, confirm terms and invite reciprocal linking before public launch |
| **2** | **Route & PR `#14240`** | A. Supersede `/sophia-names/` with unified `/sophia/` (keeping PR `#14240` code & credit); B. Keep two separate pages | **A:** one `/sophia/` doorway links name search directly to centuries, languages, and curated voices |
| **3** | **Curated record IDs** | A. Store 10 integer record IDs (`[88, 96, ...]`) + our own neutral thematic labels; B. Store zero IDs and use live search | **A:** follows the record-ID-only data policy, stores zero portal text/dates/names/metadata, and keeps `#14189` story links stable |
| **4** | **Entrance language** | A. Ukrainian-only learner UI (matching `/bio/` & `#14189`) + optional portal-English toggle; B. Bilingual UK+EN entrance chrome (as in PR `#14240`) | **A** for Trail Post consistency; choose **B** only if `/sophia/` should act as a bilingual landing page for non-Ukrainian visitors |
| **5** | **Launch timing** | A. Publish with `#14189` «Стіни Софії говорять»; B. Launch earlier with the lesson link hidden | **A:** launching together turns name search into the opening doorway of the history lesson |
