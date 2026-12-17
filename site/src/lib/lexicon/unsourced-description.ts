import type { LexiconEntry } from "./atlasDb.ts";
import { displayGloss, preserveEsumWitness, type UsageLabel } from "./heritage-severity.ts";

const CYRILLIC_LETTER = /(?=\p{L})\p{Script=Cyrillic}/gu;
const LATIN_LETTER = /(?=\p{L})\p{Script=Latin}/gu;
const ENGLISH_HEAD = /^[\s\p{P}\p{N}]*[A-Z]?[a-z]{3,}\b/u;
const ENGLISH_TRANSLATION = /(?:^|\s)to [a-z]{2,}\b|[—–]\s+[a-z]{3,}\b/u;
const UNBOUND_LABEL: UsageLabel = { code: null, scope: "none", authority: [], evidence: null, reason: "" };

/** Project the legacy description field, which has no source of its own. */
export function withholdUnsourcedDescription(gloss: string | null | undefined): string | null {
  if (!gloss?.trim()) return null;

  // An aside can contain a Latin species name or a Ukrainian usage qualifier.
  const prose = gloss.replace(/\([^()]*\)/gu, " ");
  const cyrillic = prose.match(CYRILLIC_LETTER)?.length ?? 0;
  const latin = prose.match(LATIN_LETTER)?.length ?? 0;
  const ukrainian = (cyrillic > 0 && latin === 0) || (
    (cyrillic > latin || cyrillic + latin === 0) &&
    (gloss.match(CYRILLIC_LETTER)?.length ?? 0) > (gloss.match(LATIN_LETTER)?.length ?? 0)
  );
  // Bilingual entries can have more Cyrillic in their usage labels and examples.
  if (!ukrainian || ENGLISH_HEAD.test(prose) || ENGLISH_TRANSLATION.test(prose)) return gloss;

  // Preserve a whole Atlas note, including notes already formatted in search data.
  return displayGloss(gloss, UNBOUND_LABEL)?.text.startsWith("примітка Атласу:") ? gloss : null;
}

export function projectEntryDescription(entry: LexiconEntry): LexiconEntry {
  const gloss = withholdUnsourcedDescription(entry.gloss);
  if (gloss === entry.gloss) return entry;
  return { ...entry, gloss, heritage_status: preserveEsumWitness(entry.heritage_status, entry.lemma, entry.gloss) };
}
