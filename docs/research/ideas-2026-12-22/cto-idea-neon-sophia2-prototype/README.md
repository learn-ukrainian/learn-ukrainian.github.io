# «Стіни Софії» — Combined Prototype (`cto-idea-neon-sophia2`)

Standalone HTML prototype combining **Opus 5.6's «Ваше ім’я на стіні Софії»** (PR `#14240`) with **Neon's «Стіни Софії»** epigraphic explorer.

## Zero stored portal data

Nothing from `saintsophia.dh.gu.se` is stored in this folder: no readings, translations, commentaries, dates, wall positions, personal names from records, or images. Curated voices store only 10 integer record IDs paired with neutral Learn Ukrainian thematic labels.

- **Online:** the browser queries the portal's public REST API (`https://saintsophia.dh.gu.se/api/inscriptions/search/` and `/api/inscriptions/inscription/<id>/?depth=1`) directly, credits the portal prominently, and links every inscription to its record page (`https://saintsophia.dh.gu.se/inscriptions/id/<id>`) and the portal home.
- **Offline / portal unavailable:** displays an explicit unavailable message with a Retry button and portal link, while keeping Learn Ukrainian's own VESUM/ULIF-verified grammar bridge (dative `-ові/-еві`, vocative, modern↔historical name table, and verified live links to `/a2/dative-nouns/`, `/a2/vocative-expanded/`, `/a1/sounds-letters-and-hello/`, `/lexicon/`, `/bio/danylo-romanovych/`, `/practice/`) usable offline.
- **Testing the outage state while online:** click **«Симулювати недоступність порталу»** in the header.

## How to run

Open `index.html` directly in any modern browser at desktop (`1440×900`) or phone (`390×844`) width—no build step or local server is required.
