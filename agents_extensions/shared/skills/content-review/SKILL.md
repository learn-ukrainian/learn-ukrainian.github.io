---
name: content-review
description: Review built CORE module pedagogy, language, activities, and vocabulary. Use seminar-content-review for seminar content.
argument-hint: <path-to-module.md | track slug>
effort: xhigh
---

# Content Review: $ARGUMENTS

For GPT-6.2 Sol (`gpt-6.2-sol`), use `high`, including advisory and
escalation turns. This overrides the shared effort above for Sol only;
other providers retain their effort rules and explicit overrides.

**Core A1 refused (#10171):** Refuse any request targeting core A1 (`a1`, `a1-v1`, `curriculum/l2-uk-en/plans/a1/`, or other obsolete core A1 inputs); stop before reading those files. This skill covers plans under `curriculum/l2-uk-en/plans/{track}/` (A2–C2) and V7-built modules.
Fresh-build lessons are reviewed under Contract 2
(`docs/epics/fresh-build-review-contracts.md`) with the `lesson-review` skill (WP 24),
not with this skill.

## Parse Arguments

The user provides one of these argument patterns:

1. **Full path**: `curriculum/l2-uk-en/a2/aspect-concept.md`
2. **Track + slug**: `a2 aspect-concept`
3. **Track + sequence**: `a2 1`

Parse the arguments to locate the module's files:

- **Content markdown**: `curriculum/l2-uk-en/{track}/{slug}.md`
- **Activities YAML**: `curriculum/l2-uk-en/{track}/activities/{slug}.yaml`
- **Vocabulary YAML**: `curriculum/l2-uk-en/{track}/vocabulary/{slug}.yaml` (if it exists)
- **Meta YAML**: `curriculum/l2-uk-en/{track}/meta/{slug}.yaml`
- **Plan YAML**: `curriculum/l2-uk-en/plans/{track}/{slug}.yaml`

If a track + sequence is given, find the slug by reading plan files to match `sequence:`.

## Execute

Load the `verify-ukrainian` skill before making any Ukrainian language verdict.
The only supported `SKILL.md` SHA-256 digests during the release transition are
`5f0d7741a274849177f5cd69fe67d6011092fff0127f6d14654b758d81279b2e`
(Machinery 0.1.132) and
`552b5e8c931776736caa460f9f68cb9360b8777f42c22f5d9806558260f73b49`
(the Machinery PR #2896 candidate).
Check the bytes of your deployed copy against the digest for the installed Machinery
release. If the copy is missing or stale, call `mcp__sources__get_verify_ukrainian_skill`
and compare its `sha256` with that same digest before following the returned `markdown`.
If no copy matches, mark the language review INCONCLUSIVE.

Read and follow the full content review prompt at [content-review-prompt.md](content-review-prompt.md).
Its review rules (#10665) apply `agents_extensions/shared/rules/ukrainian-linguistics.md` §8:
every sourced Ukrainian error blocks (grade F), one finding per error class lists every
occurrence, an allegation the available tools do not confirm is not a blocking finding,
and an unavailable required Sources check makes the review INCONCLUSIVE, which still blocks.

Save a write-enabled review to `curriculum/l2-uk-en/{track}/audit/{slug}-content-review.md`.
For a read-only review, return the report in the task response.

Reference issue #730.
