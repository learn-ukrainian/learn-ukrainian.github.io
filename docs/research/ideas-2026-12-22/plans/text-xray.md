# Plan: Text X-Ray

Proposal: PR #14247. Status: plan for council review, then the operator's decision.

**Recommendation: ship the find-and-fix exercise first, and the "check my own text" screen second.** The
proposal builds both together. The exercise uses a fixed set of passages, so every answer can be reviewed
before launch. No review can cover every text a learner might paste, and the full version of that screen also
needs files that are not online.

## 1. What the user gets

**First: «Знайди помилки».** The learner reads a real passage that a Ukrainian wrote and an editor corrected.
They tap a word that looks wrong and type a better one:

> …входила у топ-20 обсерваторій **світі**…

They type «світу» and see **«Правильно!»** with a short reason. If their answer differs from the editor's, they
see **«Наш варіант: світу»** and the reason. If they tap a word the editor left alone, they see **«Тут редактор
нічого не виправляв.»** A teacher can share a link to one passage.

**Second: «Рентген тексту».** The learner pastes their own text. Known traps are marked with a source and a
suggestion, for example «міроприємство» → «захід». The text never leaves the device.

## 2. Smallest first version

- **12 passages** at A2, B1 and B2–C1: the prototype's six and six more, each reviewed in full.
- One page, `/practice/find-and-fix/`, opened from a card beside «Культура мовлення» in Practice.
- Links that open one passage.

**Second version:** the paste screen, with calques and protected Ukrainian words only. It uses the 11 rules and
5 protected words already in the prototype, and more only as each is reviewed.

**Later:** stress marks and CEFR levels for any text; Word Atlas cards; sending words to a Practice deck; 30 to
45 passages.

**Why stress and levels wait.** The proposal relies on "existing" word-form files at `/lexicon/vesum-forms/`.
The code that reads them exists, but on 22 December the live site returned 404 for them. I found no workflow
that builds them, and `scripts/lexicon/README.md` says they are not part of the normal data step. The size
limit is 60 MB compressed for VESUM forms alone, and stress would need a second set. The proposed home for that
set, #8312, is parked.

## 3. Data it reads

| Data | Where | Version |
| --- | --- | --- |
| Passages and corrections | UA-GEC (CC BY 4.0) in `data/ua-gec/`, which is not in Git | First |
| Forms and rules behind each correction | VESUM, ULIF, Правопис 2019, Антоненко-Давидович, through Sources | First, during review |
| Published passages | New file `site/src/data/practice-find-and-fix.json` | First |
| Trap rules | `registry/lexicon/heritage_pairs.yaml`, `scripts/lexicon/calque_corrections.py` | Second |
| Protected words | `data/movne_pytannya.db`, Грінченко in `data/sources.db` | Second |

## 4. Work slices

| PR | Files | Builder | Reviewer |
| --- | --- | --- | --- |
| 1. Twelve passages | `scripts/practice/build_find_and_fix.py`, `site/src/data/practice-find-and-fix.json`, `tests/test_build_find_and_fix.py` | Neon for code; Astra writes the explanations | Native Opus 5.6 |
| 2. The exercise | `site/src/components/practice/FindAndFix.tsx`, `site/src/pages/practice/find-and-fix.astro`, a card in `site/src/components/practice/CoursesTrack.tsx`, unit and browser tests | Neon | Opus 5.6 |
| Second A. Rules | `registry/lexicon/xray_rules.yaml`, `scripts/lexicon/build_xray_rules.py`, tests | Neon | Opus 5.6 |
| Second B. Paste screen | `site/src/lib/lexicon/xray-engine.ts`, `site/src/pages/lexicon/xray.astro`, tests | Neon | Opus 5.6 |

If Opus 5.6 is not yet a listed reviewer for Ukrainian, use native Opus 5.5.

The exercise belongs in Practice, not in the Word Atlas as proposed. The Atlas is a slow lane and its issue is
parked, while Practice already has 432 single-sentence corrections to sit beside.

## 5. Acceptance tests

**PR 1**
- Each passage matches its UA-GEC document exactly, and each correction sits at the right position.
- Only texts marked as not sensitive and originally written in Ukrainian are used.
- Every accepted answer is in VESUM. Every reason has a source that the reviewer opened.
- Optional style choices are left out. The prototype counts «вже» → «уже» as an error to find. That change is
  about pleasant sound, and both words are in VESUM. It also cites Правопис § 20, but the у/в rule is in § 23.

**PR 2**
- **Answers are checked by rule:** the typed text is compared with a fixed list of accepted answers, ignoring
  capitals, apostrophe style and stress marks. No model takes part.
- A different answer is never called wrong Ukrainian. The page shows our version and a way to report a good
  answer that we missed.
- A correction of several words can be selected and fixed as one.
- A shared link opens the right passage, and an unknown one shows a clear message.
- Works at 390 and 1,366 pixels wide, by touch and keyboard, with the phone keyboard open.

**Second version**
- On 500 clean Ukrainian paragraphs, at most 0.5% get a false mark. On held-out UA-GEC calques, at least 95% of
  marks are right. If either fails, the screen does not ship.
- «Вірний друг» and «відкрити крамницю» are never marked.
- A test confirms that pasted text is never sent anywhere.

## 6. Effort

| Work | Worker-hours | Pool |
| --- | ---: | --- |
| PR 1 | 4 | Gemini (Neon) |
| Explanations | 1 | Codex (Astra) |
| PR 2 | 3 | Gemini (Neon) |
| Reviews | 2 | Claude b |
| Second version, both PRs | 7 | Gemini (Neon) |

PR 1 takes longest because every passage is checked one by one.

## 7. Dependencies, risks and decisions

- **UA-GEC records its editors' choices.** Some are taste, and some errors were missed. So the page says what
  the editor changed, and never claims that the rest is perfect.
- **A false alarm teaches a learner to avoid good Ukrainian.** This is the main risk of the paste screen and
  the reason it comes second, behind a numeric gate.
- **PR 1 needs `data/ua-gec/` and `data/vesum.db`.** Neither was in the data folder I could read, so the
  coordinator must place the task where both exist.
- **The proposal's council question about where stress files live** can wait until stress and levels are wanted.

**Operator decides:** first publication of each of the two pages. Hosting for word files is a later decision
and may involve cost.

## 8. Proposed slot

Last of the four ideas. It needs the most careful Ukrainian review, and biographies and history need the same
reviewers first. It can move up if Gemini capacity is idle, since Neon builds it.
