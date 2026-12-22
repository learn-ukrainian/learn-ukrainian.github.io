# Bold Ideas Proposal — Gemini Neon

**Date:** 2026-12-22  
**Card:** `agentic-machinery/machinery#3178`  
**Author seat:** Gemini Neon (`agy/cto-idea-neon`)  
**Working prototype:** [`neon-prototype/index.html`](./neon-prototype/index.html) (standalone, offline-capable HTML built from verified Sources corpus records)

---

## What I Checked Before Proposing

To avoid duplicating active work or proposing infrastructure we do not have, I inspected the live sites, open issues across all three repositories, existing plans/designs, and the actual Sources databases:

- **Live sites (HTTP 200 verified):**
  - `https://learn-ukrainian.github.io/` (`/`, `/bio/`, `/bio/danylo-romanovych/`, `/practice/`, `/lexicon/`, `/etymology/`, `/readings/`, `/a1/`): 8 published Trail Post biographies (`site/src/data/bio/entries/`), 395 people in `people.json`, Word Atlas (`/lexicon/`), Practice Hub (`/practice/`), and `/readings/` currently a stub while `#14078` rebuilds the anthology.
  - `https://kube-dojo.github.io/` (`/`, `/uk/`, `/daily/`, `/k8s/`, `/ai/`, `/cloud/`, `/progress/`): `1,097` English docs and `562` Ukrainian docs (`1,659` total), `48` Daily Dojo packs (`src/data/daily/`), and `144` Killercoda lab scenarios (`97` `kubernetes-kubeadm-1node` + `47` `ubuntu`, `491` steps total) in `kubedojo-labs/`.
- **Open issues checked (290 total across three repos):**
  - `learn-ukrainian/learn-ukrainian.github.io`: **117 open issues** — notably `#4387` / `#8312` / `#9860` / `#13448` (Word Atlas cards, static per-word «Russification exposed» section, machine-readable Atlas export), `#11151` / `#8407` (Practice Hub decks), `#4542` (Hramatka teacher lesson service), `#14078` (Readings anthology), `#14189` (single history North Star lesson `E02` on Saint Sophia inscriptions + `E12`), `#13903` (Trail Post design).
  - `kube-dojo/kube-dojo`: **50 open issues** — notably `#2272` (content upgrade), `#4080` / `#4417` (Daily Dojo closed-book Q&A packs), `#4772` (one isolated Ukrainian `kubectl` lab), `#4773` (Cloud Atlas / Kube Isles visual design), `#4776` / `#4783`–`#4786` (Kubernetes 1.38 upgrades), `#4777` (CKNE prep track).
  - `agentic-machinery/machinery`: **123 open issues** — fleet reliability, pacing, telemetry, sandbox, and hygiene work.
- **Plans, research docs, and Sources corpus inspected:**
  - `docs/plans/`, `docs/research/` (including `history/history-design-v3-check-2026-12-20.md` — 117 planned history stories), `curriculum/l2-uk-en/plans/`, and `kube-dojo/docs/design/design.md`.
  - **Sources corpus (`sources.db` + auxiliary SQLite stores):** VESUM (`6,970,759` inflected forms, including `279,483` `:bad` non-normative forms across `13,756` lemmas), ULIF (`4,742,272` stressed paradigm forms across `269,269` entries), `historical_source_records` (`4,157` Saint Sophia Cathedral inscriptions across `183` architectural panels with `4,156` IIIF crop URLs and `3,233` Korniienko tracings), `literary_texts` (`145,820` chunks, including `797` chunks of Burdo & Videiko's *Trypilska kultura*), `textbooks` (`56,892` chunks), `grinchenko` (`67,275` pre-Soviet 1907 entries), `esum_etymology` (`36,177` entries + `134,836` cognate forms), `puls_cefr` (`5,939` entries: A1 `962`, A2 `1,386`, B1 `2,164`, B2 `1,194`, C1 `233`), `grac_frequency` (`42,110` frequency items), `style_guide` (`342` Borys Antonenko-Davydovych *Як ми говоримо* entries), `movne_pytannya` (`789` curated word pairs, including `29` explicit `not_russianism` verdicts), `movaua` (`580` usage pairs), `ua_gec_errors` (`8,937` annotated real errors: `5,024` `G/Case`, `2,397` `F/Calque`, `1,057` `G/Gender`, `459` `F/Collocation`), and `zno_tasks` (`1,646` tasks).

**Novelty check:** None of the three ideas below exists in any open issue or active plan across all three repositories.

---

## Top 3 Ideas, Ranked

### 1. «Мовний рентген» — Ukrainian Text X-Ray & Decolonization Clinic (`learn-ukrainian.github.io/xray/`)

*Status in open issues: **Not proposed anywhere.** `#9860` adds a static section to individual Word Atlas cards; `#13448` exports Atlas for AI clients; `#4542` builds a separate teacher lesson generator. Nothing lets a human paste arbitrary Ukrainian text into the site for instant, source-cited stress, calque, heritage, and CEFR analysis.*

#### What a learner, teacher, or reader sees

A clean, zero-login, zero-tracking page at `/xray/` where anyone pastes **any** Ukrainian text — a news article, a work email, a school essay, a Telegram post, or a poem — and toggles four live layers that run 100% locally in the browser:

1. **Live Stress Overlay («Наголоси»):** Every unambiguous word receives its exact ULIF stress mark (*наді́юся*, *листопа́ді*, *про́тягом*, *вага́тися*). Multi-stress homographs (*за́мок / замо́к*, *доро́га / дорога́*, *робо́ти / ро́боти*, *книжки́ / кни́жки*, *бра́ти / брати́*) get a subtle dotted indicator and a side-panel explanation instead of a silent guess.
2. **Decolonization & Calque Clinic («Кальки й пастки»):** Highlights Russianisms, bureaucratic calques, and paronym traps (*приймати участь → брати участь*, *міроприємство → захід/подія*, *співпадати → збігатися*, *я рахую, що → я вважаю, що*, *відкрити вікно → відчинити вікно*, *включити світло → увімкнути світло*, *вірна відповідь → правильна відповідь*) with verbatim explanations from Borys Antonenko-Davydovych (*Як ми говоримо*), *Movne Pytannia*, and VESUM `:bad` — plus a one-click **«Виправити»** button that rewrites the text live.
3. **Heritage Shield («Це не росіянізм!»):** Combats hypercorrection by flagging genuine Ukrainian words that switchers frequently panic about (*надіятися*, *свободний*, *горня/горнятко*, *листопад*, *вагатися*) and proving their authenticity via Borys Hrinchenko (1907), VESUM, and the 29 explicit `not_russianism` verdicts already in `movne_pytannya`.
4. **CEFR Readability Map & 1-Click Practice Deck:** Colors words by PULS CEFR (`A1`–`C1`), shows the text's level distribution bar, links every word to its Word Atlas card (`/lexicon/<lemma>/`), and converts the user's flagged calques, homographs, and `B1+` vocabulary into a personal FSRS deck inside `/practice/` (`localStorage`) in one click.

> **Working Demo — How to View & Run:**
> - **Interactive browser demo:** Open [`neon-prototype/index.html`](./neon-prototype/index.html) directly in any browser (zero build step, zero network calls) or run `.venv/bin/python -m http.server 8080 --directory docs/research/ideas-2026-12-22/neon-prototype` and visit `http://localhost:8080/`. See [`neon-prototype/README.md`](./neon-prototype/README.md) for a guided walkthrough and [`neon-prototype/preview.png`](./neon-prototype/preview.png) for a live rendered screenshot.
> - **Automated verification:** Run `node docs/research/ideas-2026-12-22/neon-prototype/verify_demo.mjs` to verify JS syntax, 9/9 calque detection and one-click fix convergence on the workplace sample, 0 false positives on the clean Kyiv sample, Hrinchenko (1907) Heritage Shield protection, and ULIF homograph refusal on 252 verified Sources-corpus tokens.

#### Why it matters

Right now, our richest linguistic moat — `6.97M` VESUM forms, `4.74M` stressed ULIF forms, `279K` VESUM `:bad` forms, `67K` pre-Soviet Hrinchenko entries, Antonenko-Davydovych, *Movne Pytannia*, `8.9K` real UA-GEC errors, and `5.9K` PULS CEFR ratings — is locked behind an internal MCP server or exposed one word at a time. Meanwhile, millions of Ukrainians actively transitioning from Russian to Ukrainian, diaspora learners reading real news, and teachers preparing authentic readings have **no free, private, ad-free, decolonized tool on the web** that cites Ukrainian academic authorities (and never СУМ-11 or Russian sources). A single public utility that turns *any* Ukrainian text into a stressed, decolonized, CEFR-mapped, FSRS-connected study sheet will bring recurring organic traffic straight into our lessons, Word Atlas, and Practice Hub every single day.

#### What of our resources it uses

- **Corpus:** `ulif_forms`, `vesum.db` (including `:bad` markers), `style_guide` (Antonenko-Davydovych), `movne_pytannya.db`, `movaua.db`, `ua_gec_errors` (development + held-out evaluation split), `grinchenko`, `puls_cefr`, and `grac_frequency.db`. Zero Russian sources; zero СУМ-11.
- **Fleet & compute:** Parallel curation and cross-family verification across our frontier model seats (Claude Opus/Sonnet, Codex Astra/Sol, and Gemini Neon) to compile ~1,500 precision-checked multi-word calque/paronym rules + ~200 heritage-shield cards, each verified deterministically against VESUM/ULIF/Hrinchenko via `sources` MCP; static shard compilation on existing build hosts.
- **Hosting:** Zero new servers, zero API costs. Precompiled gzipped static JSON/prefix shards (~1.5–3 MB for top 40,000 inflected forms + full clinic rules + PULS CEFR) served on GitHub Pages and lazy-loaded only when `/xray/` opens. User text never leaves the browser.

#### Effort and risk

- **Effort:** Medium (~10–14 days for v1: 3 days shard compiler + tokenizer/matcher engine; 5 days parallel fleet curation & cross-family verification of the 1,500-rule clinic + 200 heritage-shield entries; 3 days Astro/Trail Post UI + `/practice/` FSRS bridge + Playwright tests).
- **Risks & mitigations:**
  - *False positives on legitimate Ukrainian (hypercorrection harm):* Mitigated by requiring every clinic rule to pass an automated Hrinchenko 1907 + literary-corpus + held-out UA-GEC precision gate (`>= 95%` precision; zero flags on clean classical/modern Ukrainian benchmark paragraphs).
  - *Client payload bloat:* Mitigated by splitting into an instant core shard (~350 KB gzipped: top 15K GRAC lemmas + clinic rules + PULS CEFR) and on-demand alphabetic stress shards for rare inflections.
  - *Stress homograph errors:* Mitigated by explicit refusal to guess — ambiguous forms are visibly marked with all ULIF variants so the tool never teaches a wrong stress.

#### First concrete step we can start today

Write a single deterministic Python shard-builder script (`scripts/xray/build_shards.py`) that compiles (a) the top 25,000 GRAC-ranked inflected forms with unambiguous ULIF stress + homograph flags + PULS CEFR + Hrinchenko flags, and (b) an initial 100-rule clinic table seeded from `style_guide` + `movne_pytannya.db`, then benchmark its precision/recall on the held-out `ua_gec_errors` `F/Calque` partition (`2,397` real calques) and a clean-text negative control from `literary_texts`.

#### How we would know it worked

1. **Automated linguistic accuracy gate (pre-launch):** `>= 95%` precision on the held-out UA-GEC `F/Calque` benchmark, `<= 0.5%` false-positive rate on 500 clean Ukrainian literary/news paragraphs, and `100%` stress fidelity against ULIF (zero guessed homographs).
2. **Learner/user adoption (30 days post-launch via existing privacy-safe GoatCounter analytics):** `/xray/` ranks in the top 5 landing pages on `learn-ukrainian.github.io`, with measurable click-through from `/xray/` into `/lexicon/<lemma>/` and `/practice/` FSRS decks.

---

### 2. «Стіни Софії» — The Walls of Saint Sophia: 1,000 Years of Voices in Stone (`learn-ukrainian.github.io/sophia/`)

*Status in open issues: **Not proposed anywhere.** `#14189` plans one static history lesson (`E02`) citing a handful of inscriptions. The other ~4,140 records in `historical_source_records` sit invisible inside `sources.db`.*

#### What a learner, teacher, or reader sees

An interactive, bilingual (Ukrainian + English) epigraphic gallery and timeline at `/sophia/` unlocking the **4,157** real graffiti inscriptions scratched into the plaster of Saint Sophia Cathedral in Kyiv between **1010 and the 1700s**:

- **Century & Language Scrubber (`1010 → 1700`):** Slide across seven centuries (`2,409` 11th-c., `485` 12th-c., `976` 16th-c., `141` 17th-c. records) and watch **10 languages on the same Kyiv walls** light up side by side — Church Slavonic (`1,306`), **Ukrainian (`588`)**, Polish (`286`), Ancient Greek (`150`), Latin (`34`), Armenian (`32`), Mixed (`10`), Greek (`10`), Low German (`1`), plus Glagolitic script (`1`).
- **Curated Human Voices:** Filter by what real people actually scratched on the walls — `874` Prayers (*«Господи, поможи рабі своїй Марії»*, `#2318`), `813` Commemorations (*«Року 1643 був тут Єжи Шпорак»*, `#53`), `527` Alphabets (medieval learners practicing Cyrillic right on the cathedral plaster!), `214` Signatures, `15` Musical notations, a scribe praying for a steady hand (*«Господи, поможи рабу своєму Петру кульгавому писати все добре»*, `#1970`, 1425–1500), and a 15th-century boundary dispute (*«А межа де буде?»*, `#3226`).
- **Three Synchronized Reading Layers:** Clicking any inscription opens (1) the original wall transcription with a direct citation link to the primary Saint Sophia / University of Gothenburg record and IIIF wall crop (`4,156` URLs already stored), (2) a diplomatic & linguistic-continuity note highlighting living Kyivan vernacular features (vocative forms, phonetic shifts, everyday lexicon), and (3) verified modern Ukrainian (`1,917` stored) + English (`1,610` stored) translations linked straight into our Word Atlas and Trail Post biographies/history stories.
- **Shareable Citation Cards:** One-click clean quote cards for teachers, journalists, and diaspora readers showing an 11th–17th-century Kyiv wall voice with full scholarly provenance.

#### Why it matters

Russia's foundational imperial lie is that Ukrainian is a "19th-century invention" or a provincial dialect of Russian. Inside our database sits **4,157 pieces of physical counter-evidence carved into Kyiv's oldest cathedral**, proving both a thousand years of continuous local vernacular literacy and Kyiv's identity as a cosmopolitan European capital visited by Greeks, Armenians, Poles, and Latin speakers. Turning this already-ingested archive into a museum-grade public exhibit in our Trail Post visual language creates an unforgettable flagship page that teachers assign, international readers share, and learners explore alongside History (`E02`) and Biographies.

#### What of our resources it uses

- **Corpus:** `historical_source_records` (`4,157` records already in `sources.db`, including `183` architectural panels, `4,156` IIIF URLs, `3,233` Korniienko tracings, `1,917` UK translations, `1,610` EN translations, `2,956` UK commentaries, `2,706` EN commentaries) + VESUM/ULIF for modern-Ukrainian lemma cross-links + Trail Post biographies & history index.
- **Fleet & compute:** Automated data-hygiene pass (quarantining upstream anomalies like `max_year=13015` on `#58` and contextualizing the 10 later imperial-era Russian-labeled scratches as historical witnesses, never norms); parallel curation by Gemini Neon, Claude Opus/Sonnet, and Codex Astra/Sol to craft 60–100 "Featured Voices" deep commentary cards and verify every linguistic note through `sources` MCP + cross-family review.
- **Hosting:** Static JSON index (~1.2 MB gzipped) + Astro page on GitHub Pages; primary imagery linked/referenced via existing `saintsophia.dh.gu.se` provenance URLs (respecting upstream attribution and zero bulk mirror bloat).

#### Effort and risk

- **Effort:** Low-to-Medium (~7–10 days: 2 days data-cleaning & static JSON compiler; 4 days fleet curation & cross-family scholarly verification of 60–100 Featured Voices + thematic essays; 3 days Trail Post interactive UI).
- **Risks & mitigations:**
  - *Upstream metadata anomalies or untranslated fragments (`1,718` rows have no language label; `max_year=13015` on `#58`):* Mitigated by surfacing the verified ~1,600 fully translated bilingual records in the main explorer, quarantining anomalous dates, and labeling fragmentary inscriptions honestly rather than hallucinating translations.
  - *Terminology & decolonization accuracy:* Strictly follow historical-linguistics rules — "Old East Slavic" / *давньоруська мова* (clarifying *руська* = Kyivan Rus', never "Old Russian"), with zero Russian-language scholarship cited.
  - *External IIIF image link rot or hotlinking terms:* Link cleanly to the authoritative `saintsophia.dh.gu.se/inscriptions/inscription/<id>/` record and verify IIIF display policy before embedding any remote crop.

#### First concrete step we can start today

Run a deterministic audit and export script over `historical_source_records` to produce a clean `sophia-curated-candidates.json` manifest: validate date bounds (`1010–1800`), separate the `1,500+` bilingual translated inscriptions by century/language/genre, select the top 30 human-interest "Featured Voices" (spanning 11th–17th c. Ukrainian, Old East Slavic/Church Slavonic, Greek, Armenian, Polish, and Latin), and verify every link and attribution field.

#### How we would know it worked

1. **Scholarly integrity:** `100%` of Featured Voices pass cross-family fact-check against `historical_source_records` and `saintsophia.dh.gu.se` with zero fabricated readings, zero date anomalies, and verified attributions.
2. **Reader engagement & reach:** Measurable inbound referrals and shares to `/sophia/`, high interaction depth (timeline/theme filter usage), and click-throughs from `/sophia/` into the `E02` history story and Trail Post biographies.

---

### 3. «KubeSim» — Zero-Cluster Browser Incident Triage Simulator for KubeDojo (`kube-dojo.github.io/incidents/` & `/uk/incidents/`)

*Status in open issues: **Not proposed anywhere.** Daily Dojo (`#4417`, `#4080`) is closed-book recall Q&A; `kubedojo-labs/` (`144` labs) runs externally on Killercoda (third-party account, 60–90 s VM startup, English-only); `#4772` scopes only one isolated Ukrainian `kubectl` lab; `#4773` is the Cloud Atlas / Kube Isles visual redesign.*

#### What a learner, teacher, or reader sees

An instant **"Debug this incident"** button embedded directly on KubeDojo lesson pages and on dedicated `/incidents/` and `/uk/incidents/` hubs:

- **Opens in `<100 ms` with zero servers and zero logins:** Works completely offline once loaded — on a laptop, tablet, behind a corporate firewall, or on intermittent mobile connectivity in Ukraine.
- **Real `kubectl` Triage Loop in the Browser:** Learners face a realistic broken cluster snapshot compiled from our `144` verified lab scenarios and Kubernetes 1.38 changes (`#4783`–`#4786`) — `CrashLoopBackOff`, `ImagePullBackOff`, `Pending` scheduler taint/affinity failure, Service `503` selector mismatch, `NetworkPolicy` egress block, `RBAC` WebSocket permission denial (K8s 1.38), or in-place Pod resize failure. They run real inspection commands (`kubectl get`, `kubectl describe`, `kubectl logs`, `kubectl get events`, `kubectl get endpoints`, `kubectl auth can-i`), diagnose the root cause from simulated events/logs, edit the broken YAML manifest or run `kubectl patch` / `apply`, and watch the deterministic reconciliation engine transition the workload to `Running 1/1` — graded immediately by deterministic assertions mirroring `verify.sh`.
- **First-Class Bilingual English + Ukrainian Mode:** Follows KubeDojo's Ukrainian glossary rules natively — `kubectl` commands, flags, and YAML stay in authentic English, while incident briefs, diagnostic hints, and root-cause debriefs render in verified Ukrainian (`/uk/incidents/`), immediately giving Ukrainian cloud engineers hands-on CKA/CKAD/CKS/CKNE troubleshooting practice before the 15 February 2027 CKNE deadline (`#4777`).

#### Why it matters

KubeDojo already has `1,659` pages (`1,097` EN + `562` UK), `48` Daily Dojo packs, and `144` Killercoda labs, yet there is a steep cliff between reading prose and launching an external Killercoda VM (login wall, 60–90 s boot wait, session caps, English-only). Most Kubernetes exam and on-call skill is **diagnostic muscle memory**: knowing *which* `kubectl` command reveals the root cause and *which* YAML field fixes it. A deterministic client-side cluster simulator eliminates the external sandbox friction entirely, works offline during blackouts, upgrades KubeDojo from a textbook into an interactive troubleshooting dojo, and pairs seamlessly with Cloud Atlas / Kube Isles (`#4773`) and Daily Dojo (`#4417`).

#### What of our resources it uses

- **Existing curriculum & lab specs:** The `97` Kubernetes lab directories (`491` total steps with `setup.sh` + `verify.sh`) in `kubedojo-labs/`, KubeDojo's verified Kubernetes 1.38 upgrade notes (`#4783`–`#4786`), and `src/content/docs/uk/glossary.md`.
- **Fleet & compute:** Codex (Astra/Sol) and Claude (Opus/Sonnet) build the compact deterministic TypeScript cluster state-machine + `kubectl` command interpreter + YAML diff/patch evaluator (~1,200 LOC, zero backend); parallel fleet workers author 40–60 bilingual EN/UK incident snapshots compiled from existing labs, each validated by automated Vitest unit tests (broken state fails check → reference fix passes check) and cross-family review; Ukrainian debriefs checked via `sources` MCP (`verify-ukrainian`).
- **Hosting:** Pure static TypeScript/JS bundle on GitHub Pages — zero new servers, zero VM billing, zero third-party quota dependencies.

#### Effort and risk

- **Effort:** Medium (~12–16 days for v1: 5 days deterministic state-machine + `kubectl` parser + accessible terminal/YAML UI; 5 days converting 30 core CKA/CKAD/CKS/CKNE/K8s-1.38 incidents in EN + UK with automated solution tests; 3–4 days integration into Starlight/Cloud Atlas + Playwright E2E checks).
- **Risks & mitigations:**
  - *Trying to emulate all of Kubernetes (scope creep):* Mitigated strictly by scoping to the **exact 12 `kubectl` verbs** and **8 core resource kinds** (`Pod`, `Deployment`, `Service`, `Endpoints`/`EndpointSlice`, `ConfigMap`, `Secret`, `NetworkPolicy`, `Role`/`RoleBinding` + `Node`/`Event`) used in real CKA/CKAD/CKS/CKNE triage, with honest messaging pointing to the full Killercoda lab for kernel/etcd/kubeadm work.
  - *Teaching inaccurate `kubectl` behavior:* Mitigated by validating every incident's simulated `kubectl` output format and K8s 1.38 semantics against the real Kubernetes API specification and pinning automated tests per scenario.

#### First concrete step we can start today

Build a minimal TypeScript engine prototype in `kube-dojo` implementing 5 `kubectl` commands (`get`, `describe`, `logs`, `patch`, `apply`) over a JSON cluster snapshot for **3 high-value incidents** — (1) CKA 2.1 `CrashLoopBackOff` / broken command, (2) CKA 3.1 `Service` selector mismatch (`0` endpoints), and (3) K8s 1.38 RBAC WebSocket permission change (`#4785`) — with both EN and UK briefs and Vitest proofs that the initial snapshot fails health checks and the target patch heals it.

#### How we would know it worked

1. **Deterministic correctness:** `100%` of shipped incidents pass automated broken→fixed state-transition tests and KubeDojo's Ukrainian glossary/linguistics checks.
2. **Learner completion & conversion:** Track incident start-to-solve completion rate on both `/incidents/` and `/uk/incidents/` (target `>= 40%` solve rate on first 30 incidents, with zero third-party login drop-off) and higher return-visit rates compared to static lesson pages.

---

## Single Strongest Recommendation

Build **#1: «Мовний рентген» (Ukrainian Text X-Ray & Decolonization Clinic)** first — starting today. While «Стіни Софії» is a breathtaking cultural showcase and «KubeSim» removes KubeDojo's biggest friction cliff, **«Мовний рентген» is the only project that turns our single deepest, most unrepeatable technical asset — 6.97M VESUM forms, 4.74M stressed ULIF forms, 279K `:bad` markers, 67K pre-Soviet Hrinchenko entries, Antonenko-Davydovych, *Movne Pytannia*, 8.9K UA-GEC errors, and 5.9K PULS CEFR levels — into an everyday public utility for every Ukrainian speaker, switcher, learner, and teacher on Earth.** Nothing on the web combines live ULIF stress (with honest homograph refusal), primary-source decolonization coaching, an anti-hypercorrection Hrinchenko Heritage Shield, and one-click CEFR-to-FSRS practice decks — running 100% client-side on GitHub Pages with zero server cost and total privacy. It directly advances the core decolonization mission, converts every pasted news article or email into a funnel back into our lessons and Word Atlas, makes ideal parallel use of our multi-model fleet (Claude, Codex, and Gemini) for high-precision rule curation and cross-family verification, and is already proven viable by the working prototype in [`neon-prototype/index.html`](./neon-prototype/index.html).
