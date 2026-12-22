# «Стіни Софії» — Combined Prototype (`cto-idea-neon-sophia2`)

Standalone HTML prototype combining **Opus 5.6's «Ваше ім’я на стіні Софії»** (PR `#14240`) with **Neon's «Стіни Софії»** epigraphic explorer.

## Zero stored portal data

Nothing from `saintsophia.dh.gu.se` is stored in this folder: no readings, translations, commentaries, dates, wall positions, name lists, or images.

- **Online:** the browser queries the portal's public REST API (`https://saintsophia.dh.gu.se/api/inscriptions/search/` and `/api/inscriptions/inscription/<id>/?depth=1`) directly, credits the portal prominently, and links every inscription to its record page (`https://saintsophia.dh.gu.se/inscriptions/id/<id>`) and the portal home.
- **Offline / portal unavailable:** shows an explicit unavailable message with a Retry button and portal link, while keeping Learn Ukrainian's own VESUM/ULIF-verified grammar bridge (dative `-ові/-еві`, vocative, historical↔modern name table, and verified live links to `/a2/dative-nouns/`, `/a2/vocative-expanded/`, `/a1/sounds-letters-and-hello/`, `/lexicon/`, `/bio/danylo-romanovych/`, `/practice/`) usable offline.
- **Testing the outage state while online:** click **«Симулювати недоступність порталу»** in the header.

## How to run

Open `index.html` directly in any modern browser (no build step or server required), or serve this folder locally with any static HTTP server.

## Automated phone & desktop verification

Run from the repository root (requires Playwright installed in `site/node_modules`):

```bash
NODE_PATH=site/node_modules node docs/research/ideas-2026-12-22/cto-idea-neon-sophia2-prototype/verify_demo.mjs
```

Screenshots (when enabled via `VERIFY_OUT_DIR`) are written only to a scratch directory outside Git so no live portal imagery is ever committed to the repository.
