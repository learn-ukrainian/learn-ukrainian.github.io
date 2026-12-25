/**
 * View-model helpers for WordAtlasArticle (shared by the React port).
 * Logic lifted from the former WordAtlasArticle.astro frontmatter.
 */

import { CHROME_STRINGS } from "../i18n/chrome";
import {
  atlasNoteDetail,
  displayGloss,
  preserveEsumWitness,
  resolveHeritageBoxes,
  standardAlternatives,
  SURZHYK_TO_AVOID_SOURCE,
  usageSourceProof,
  type UsageLabel,
  type UsageSourceProof,
  type WarningSeverity,
} from "./heritage-severity";
import {
  dominantMarkerLabel,
  isFullyMarkedLemma,
  morphologyFormCountLabel,
  registerBadgeLabel,
} from "./register-markers";
import { pluralizeUk } from "../i18n/plural";
import type { EntryRecord, LexiconEntry } from "./atlas-data-source";
import { getEffectiveHeteronyms } from "./curated-heteronyms";
import type { LandingEntry } from "./search";
import { safeHref } from "./safe-url";
import { formatOrigin } from "./format-origin";
import exampleStressCorrections from "./example-stress-corrections.json";
import { withholdLegacySovietCitations, type AtlasSovietContrast } from "./soviet-citation-withholding";
import { isPublicTrack } from "../public-tracks-core.mjs";

export interface DefinitionCard {
  id: string;
  source: string;
  source_pill?: string;
  note?: string;
  definitions: string[];
  source_url?: string;
  sovietization_risk?: number;
  sovietization_keywords?: string[];
  flag_note?: string;
}

export interface SourcedText {
  text: string;
  source: string;
  stages?: Array<{ period: string; word: string; note?: string }>;
}

export interface SynonymGloss {
  text: string;
}

export interface SynonymMember {
  lemma: string;
  stressed: string;
  gloss?: SynonymGloss;
}

export interface SynonymSet {
  id: number;
  pos?: string;
  gloss?: SynonymGloss;
  members: SynonymMember[];
}

export interface NounParadigm {
  kind: "noun";
  cases: Record<string, { singular: string; plural: string }>;
}

export interface VerbParadigm {
  kind: "verb";
  infinitive?: string;
  tenses?: Record<string, Record<string, Record<string, string>>>;
  imperative?: Record<string, Record<string, string>>;
  past?: Record<string, string>;
  impersonal?: string;
}

export interface ParticipleParadigm {
  kind: "participle";
  voice: "active" | "passive";
  aspect: "perfective" | "imperfective";
  verb?: string;
  verb_url_slug?: string;
}

export type MorphologyParadigm = NounParadigm | VerbParadigm | ParticipleParadigm | { kind: "other" };

export interface TextAttribution {
  source: string;
  source_file?: string;
  source_title?: string;
  source_url?: string;
  locator?: string;
}

export interface EnrichmentExample extends TextAttribution {
  uk: string;
  en: string;
}

export interface Enrichment {
  stress?: { form: string; source: string };
  cefr?: { level: string; source: string; text?: string; pos?: string };
  morphology?: {
    pos: string;
    form_count: number;
    forms: Array<{ form: string; label: string; stress?: string }>;
    printed?: Array<Array<{ text: string; form: boolean; cols: number; rows: number }>>;
    paradigm?: MorphologyParadigm;
    stress?: { source: string; forms: Record<string, string> };
    source: string;
    marked_forms?: Array<{
      form: string;
      label: string;
      marker: string;
      marker_label: string;
      stress?: string;
    }>;
    marked_form_count?: number;
  };
  meaning?: {
    definitions: string[];
    source: string;
    synonyms?: string[];
    note?: string;
    sovietization_risk?: number;
    sovietization_keywords?: string[];
  };
  definition_cards?: DefinitionCard[];
  etymology?: SourcedText;
  literary_attestation?: {
    text: string;
    source: string;
    source_label?: string;
    chunk_id?: string;
    source_url?: string;
  };
  translation?: {
    en: string[]; source: string; pos?: string;
    attributions?: Array<TextAttribution & { text: string }>;
  };
  examples?: EnrichmentExample[];
  /** Verb pedagogy strip (#7471): aspect, aspect partner, present/future
   * stems, and case government -- rendered as a short summary, never a
   * conjugation table (VESUM Морфологія owns that). */
  verb_pedagogy?: {
    aspect?: "imperfective" | "perfective";
    aspect_partner?: { lemma: string; url_slug?: string; source: string };
    stems?: { present_future: string[]; source: string; locator?: string };
    government?: Array<{ label: string; source: string; locator?: string }>;
  };
  sources?: string[];
  textbooks?: Array<{ title: string; text?: string; tag?: string; url?: string }>;
  external_materials?: Array<{
    group?: string;
    title: string;
    description?: string;
    tag?: string;
    url?: string;
    kind?: string;
  }>;
}

export interface HeritageAttestation {
  source: string;
  ref: string;
  detail?: string;
}

export interface CuratedCalque {
  kind: "participle" | "phrasal" | "sense_restricted" | "lexical";
  corrections: string[];
  note: string;
  noteUk?: string;
  evidence?: string[];
  source: string[];
  calque_sense?: string;
  authentic_sense?: string;
}

export interface ReverseCalque {
  calque: string;
  kind: "participle" | "phrasal" | "sense_restricted" | "lexical";
  note: string;
  noteUk?: string;
  source: string[];
  calque_sense?: string;
}

export interface HeritageStatus {
  esum_referent?: string;
  classification: string;
  attestations: HeritageAttestation[];
  is_russianism: boolean;
  russian_shadow: boolean;
  warning_severity?: WarningSeverity;
  vesum_attested?: boolean;
  calque_warning?: { detail?: string; standard_alternatives?: string[] } | null;
  curated_calque?: CuratedCalque | null;
  "§6_note"?: {
    corrections: string[];
    note: string;
    noteUk?: string;
    source: string[];
    citation?: string;
  } | null;
  reverse_calques?: ReverseCalque[] | null;
}

export interface LexiconSections {
  synonyms?: { items: string[]; source: string; source_urls?: string[]; synsets?: SynonymSet[] };
  antonyms?: { items: string[]; source: string; source_urls?: string[] };
  homonyms?: {
    items: Array<{ word: string; gloss: string; pos?: string; homonym_no?: number }>;
    source: string;
    source_urls?: string[];
  };
  paronyms?: {
    items: Array<{ word: string; distinction?: string; exam_provenance?: string[] }>;
    source: string;
    source_urls?: string[];
  };
  idioms?: {
    items: Array<{
      text?: string;
      phrase: string;
      definition: string;
      source: string;
      source_url?: string;
    }>;
    source: string;
    source_urls?: string[];
  };
  proverbs?: {
    items: Array<{
      text: string;
      gloss?: string;
      source: string;
      source_url?: string;
    }>;
    source: string;
    source_urls?: string[];
  };
  /** Davydov-family usage / style-norm essays (#6463 davydov; #6460 linguistic_norm, khreshchatyk; voloschak/foreign_shtepa full notes when corrective). */
  usage_notes?: {
    items: Array<{
      title?: string;
      text: string;
      source: string;
      source_url?: string;
    }>;
    source: string;
    source_urls?: string[];
  };
  /** Compact orthography/Holoskevych/orthoepy form strip (#6465). */
  form_notes?: {
    items: Array<{
      dictionary: "orthography" | "holoskevych" | "orthoepy";
      text: string;
      source: string;
      source_url?: string;
    }>;
    source: string;
    source_urls?: string[];
  };
}

export interface CourseUsage {
  track: string;
  module_num: number;
  slug: string;
  context: string;
}

export interface LexiconEntryView {
  lemma: string;
  url_slug: string;
  gloss: string | null;
  entry_type?: string | null;
  form_of?: { lemma: string; url_slug: string } | null;
  pos: string | null;
  ipa: string | null;
  pronunciation?: { ipa: string; source: string } | null;
  primary_source: string;
  course_usage: CourseUsage[];
  sections?: LexiconSections | null;
  enrichment?: Enrichment | null;
  heritage_status?: HeritageStatus | null;
  wiki_reference?: {
    wikipedia?: { title: string; summary: string; url: string };
    wiktionary_url?: string;
    wikisource_url?: string | null;
    attribution: string;
  } | null;
  heteronyms?: LexiconEntryView[] | null;
  distinction_note?: string | null;
  short_label?: string | null;
  headword?: string | null;
  soviet_colonization_context?: AtlasSovietContrast;
}

/** Minimal canonical article shape needed for learner-facing Atlas backlinks. */
export interface AtlasLinkCatalogEntry {
  slug: string;
  lemma: string;
  entry_type?: string | null;
  pos?: string | null;
  gloss?: string | null;
  /** Producer-verified gerund parent; never derived from the entry spelling. */
  gerund_parent?: string | null;
  /** Parent verb of a passive participle whose gloss is not in the catalog. */
  participle_parent?: string | null;
  enrichment?: Pick<Enrichment, "morphology"> | null;
}

export interface AtlasLinkCatalogAlias {
  alias: string;
  target_slug: string;
}

/** Injectable catalog keeps link resolution unit-testable without opening atlas.db. */
export interface AtlasLinkCatalog {
  entries: readonly AtlasLinkCatalogEntry[];
  aliases?: readonly AtlasLinkCatalogAlias[];
}

export interface ParticipleLink {
  lemma: string;
  slug: string;
}

export interface GerundLink {
  lemma: string;
  slug: string;
}

export const CASE_ROWS = [
  { key: "називний", label: "Називний" },
  { key: "родовий", label: "Родовий" },
  { key: "давальний", label: "Давальний" },
  { key: "знахідний", label: "Знахідний" },
  { key: "орудний", label: "Орудний" },
  { key: "місцевий", label: "Місцевий" },
  { key: "кличний", label: "Кличний" },
] as const;

export const PERSON_ROWS = [
  { key: "1", label: "1 особа" },
  { key: "2", label: "2 особа" },
  { key: "3", label: "3 особа" },
] as const;

export const IMPERATIVE_ROWS = [
  { key: "2-singular", label: "2 особа", number: "однина", person: "2" },
  { key: "1-plural", label: "1 особа (мн.)", number: "множина", person: "1" },
  { key: "2-plural", label: "2 особа (мн.)", number: "множина", person: "2" },
] as const;

export const PAST_ROWS = [
  { key: "чол.", label: "чол." },
  { key: "жін.", label: "жін." },
  { key: "сер.", label: "сер." },
  { key: "множина", label: "множина" },
] as const;

/**
 * Format a past form with conditional particle «би / б» (named construction, #7608).
 * Standard Ukrainian orthography: after vowels -> «б», after consonants -> «би».
 */
export function formatConditionalForm(pastForm: string | undefined | null): string {
  if (!pastForm?.trim()) return "";
  return pastForm
    .split(" / ")
    .map((variant) => {
      const trimmed = variant.trim();
      if (!trimmed) return "";
      const clean = trimmed.normalize("NFD").replace(/[\u0300-\u036f]/g, "");
      const lastChar = clean.slice(-1).toLowerCase();
      const isVowel = /[аеєиіїоуюя]/.test(lastChar);
      return `${trimmed} ${isVowel ? "б" : "би"}`;
    })
    .filter(Boolean)
    .join(" / ");
}

/**
 * Format 3rd person imperative construction: «(не)хай» + 3sg/3pl present (#7608).
 */
export function formatKhayImperative(form: string | undefined | null): string {
  if (!form?.trim()) return "";
  return form
    .split(" / ")
    .map((variant) => {
      const trimmed = variant.trim();
      if (!trimmed) return "";
      return `(не)хай ${trimmed}`;
    })
    .filter(Boolean)
    .join(" / ");
}

const BUDU_FORMS = {
  однина: { "1": "буду", "2": "будеш", "3": "буде" },
  множина: { "1": "будемо", "2": "будете", "3": "будуть" },
} as const;

export function buildFutureTenseNumbers(args: {
  infinitive?: string | null;
  futureNumbers?: Record<string, Record<string, string>> | null;
  presentNumbers?: Record<string, Record<string, string>> | null;
  aspect?: "imperfective" | "perfective" | null;
  formatForm?: (form: string | undefined | null) => string;
}): Record<string, Record<string, string>> | null {
  const { infinitive, futureNumbers, presentNumbers, aspect, formatForm } = args;
  const inf = infinitive?.trim();
  const isButy = inf === "бути";

  const hasSyntheticImperf = Object.values(futureNumbers ?? {}).some((num) =>
    Object.values(num).some((f) =>
      /(?:тиму|тимеш|тиме|тимемо|тимете|тимуть)\b/u.test(
        f.normalize("NFD").replace(/[\u0300-\u036f]/g, ""),
      ),
    ),
  );

  const hasPresent = Boolean(
    presentNumbers &&
      Object.values(presentNumbers).some((num) =>
        Object.values(num).some((f) => Boolean(f?.trim())),
      ),
  );

  const isImperfective =
    aspect === "imperfective" ||
    (aspect !== "perfective" && (hasSyntheticImperf || hasPresent));

  const canHaveAnalytic = Boolean(inf && !isButy && isImperfective);

  const result: Record<string, Record<string, string>> = {
    однина: {},
    множина: {},
  };

  let hasAny = false;
  const infDisplay = (formatForm && inf ? formatForm(inf) : inf) || "";

  for (const number of ["однина", "множина"] as const) {
    for (const person of ["1", "2", "3"] as const) {
      const syntheticRaw = futureNumbers?.[number]?.[person]?.trim();
      const synthetic =
        syntheticRaw && formatForm ? formatForm(syntheticRaw) : syntheticRaw;
      const analytic = canHaveAnalytic ? `${BUDU_FORMS[number][person]} ${infDisplay}` : undefined;

      const forms: string[] = [];
      if (analytic) forms.push(analytic);
      if (synthetic && synthetic !== analytic) forms.push(synthetic);

      if (forms.length > 0) {
        result[number][person] = forms.join(" / ");
        hasAny = true;
      }
    }
  }

  return hasAny ? result : null;
}

/** Ukrainian track labels for «У курсі» (CEFR codes stay Latin; seminar tracks are localized). */
export const TRACK_LABELS_UK: Record<string, string> = {
  a1: "A1",
  a2: "A2",
  b1: "B1",
  b2: "B2",
  c1: "C1",
  c2: "C2",
  folk: "Фольклор",
  hist: "Історія",
  istorio: "Історіографія",
  bio: "Біографії",
  lit: "Література",
  oes: "Давня східнослов'янська",
  ruth: "Руська",
};

export const CONTEXT_LABELS_UK: Record<string, string> = {
  built_vocabulary: "вивчається",
  plan_required: "обов'язкова",
  plan_recommended: "рекомендована",
  surzhyk_to_avoid: "остерігайтеся",
};

export const MARKED_LEARNER_NOTE =
  "Це нестандартні або стилістично забарвлені форми, які трапляються в поезії, фольклорі та давніших текстах. Вони не належать до сучасної літературної норми.";

/** Short row labels for the compact form/pronunciation strip (#6465). */
export const FORM_NOTE_LABELS: Record<string, string> = {
  orthography: "Правопис",
  holoskevych: "Голоскевич, 1929",
  orthoepy: "Орфоепія",
};

export const TRANSLATION_SOURCE_LABELS: Record<string, string> = {
  learner_english_gloss: "Anna Ohoiko",
  agy_en_proposal: "модельний переклад",
};

export function formatTranslationSource(source: string | null | undefined): string | null {
  if (!source) return null;
  return TRANSLATION_SOURCE_LABELS[source] ?? source;
}

// Titles and public credit URLs: docs/l2-uk-direct/textbook-selection.yaml resource_credit.
const OHOIKO_BOOKS: Record<string, { title: string; url: string }> = {
  "anna-ohoiko-1000-words-2nd-ed": {
    title: "1000 Most Useful Ukrainian Words",
    url: "https://www.ukrainianlessons.com/1000words/",
  },
  "anna-ohoiko-500-verbs": {
    title: "500+ Ukrainian Verbs: Conjugation and Examples of Use",
    url: "https://www.ukrainianlessons.com/verbs/",
  },
};

export type ArticleAttribution =
  | { kind: "ordinary"; source: string; locator: string }
  | { kind: "quotation"; source: string; title: string | null; href: string | null; locator: string };

export function articleAttribution(input: TextAttribution, example = false): ArticleAttribution {
  const source = input.source || CHROME_STRINGS.uk["atlas.sourceUnknown"];
  const locator = input.locator || "";
  const ohoiko = source === "Anna Ohoiko" || source === "learner_english_gloss";
  if (!ohoiko && input.source) return { kind: "ordinary", source, locator };
  // Only the example's own strict legacy locator can identify its book. A
  // neighboring example never supplies provenance for a translation term.
  const legacyBook = example && /^ohoiko-1000-words entry [1-9]\d*$/.test(locator)
    ? "anna-ohoiko-1000-words-2nd-ed"
    : example && /^ohoiko-500-verbs entry [1-9]\d*$/.test(locator)
      ? "anna-ohoiko-500-verbs" : "";
  const sourceFile = input.source_file || legacyBook;
  const book = ohoiko && Object.hasOwn(OHOIKO_BOOKS, sourceFile) ? OHOIKO_BOOKS[sourceFile] : null;
  // FMU's producer declares an episode title and URL on this term, without a
  // book source_file. A strict own-record locator distinguishes that schema.
  const episodeTitle = ohoiko && !sourceFile && /^fmu-booster-ep-(?:0[1-9]|[1-9]\d+)$/.test(locator)
    ? input.source_title : null;
  return {
    kind: "quotation",
    source: ohoiko ? "Anna Ohoiko" : source,
    title: book?.title ?? episodeTitle ?? null,
    href: book ? safeHref(input.source_url || book.url) : safeHref(input.source_url),
    locator,
  };
}

export function translationAttributions(translation: NonNullable<Enrichment["translation"]>, term: string): ArticleAttribution[] {
  const credits = translation.attributions?.filter((credit) => credit.text === term) ?? [];
  if (credits.length) return credits.map((credit) => articleAttribution(credit));
  // The old marker covers a merged array with unknown per-term origins.
  const source = translation.source === "learner_english_gloss" ? "" : translation.source;
  return [articleAttribution({ source })];
}

const MORPHOLOGY_SUPPRESSED_TYPES = new Set([
  "multiword_term",
  "expression",
  "phraseologism",
  "proverb",
]);

const MIRROR_HOSTS = new Set(["slovnyk.me", "goroh.pp.ua", "sum.in.ua"]);

export function formatIpa(value: string | null | undefined) {
  const trimmed = value?.trim();
  if (!trimmed) return null;
  return trimmed.startsWith("[") || trimmed.startsWith("/") ? trimmed : `[${trimmed}]`;
}

const POS_LABELS: Record<string, string> = {
  "іменник": "іменник",
  "дієслово": "дієслово",
  "прикметник": "прикметник",
  "прислівник": "прислівник",
  "присл": "прислівник",
  "числівник": "числівник",
  "прийменник": "прийменник",
  "приймен": "прийменник",
  "сполучник": "сполучник",
  "спол": "сполучник",
  "частка": "частка",
  "службове слово": "службове слово",
  noun: "іменник",
  verb: "дієслово",
  adj: "прикметник",
  adjective: "прикметник",
  adverb: "прислівник",
  adv: "прислівник",
  phrase: "фраза",
  pron: "займенник",
  pronoun: "займенник",
  prep: "прийменник",
  preposition: "прийменник",
  conj: "сполучник",
  conjunction: "сполучник",
  particle: "частка",
  interjection: "вигук",
  numeral: "числівник",
  num: "числівник",
  function: "службове слово",
};

const DEFINITION_POS_HEADER = String.raw`(?:^|[\n;]|\|\|)\s*(?:\d+\s*[.)》]\s*)?(?:[–—-]\s*)?`;
const DEFINITION_POS_MARKERS: Array<[RegExp, string]> = [
  [new RegExp(`${DEFINITION_POS_HEADER}(?:іменник|noun)(?=$|[\\s,;:])`, "imu"), "іменник"],
  [new RegExp(`${DEFINITION_POS_HEADER}(?:дієслово|verb)(?=$|[\\s,;:])`, "imu"), "дієслово"],
  [new RegExp(`${DEFINITION_POS_HEADER}(?:прикметник|adjective)(?=$|[\\s,;:])`, "imu"), "прикметник"],
  [new RegExp(`${DEFINITION_POS_HEADER}(?:прислівник|присл\\.|adverb)(?=$|[\\s,;:])`, "imu"), "прислівник"],
  [new RegExp(`${DEFINITION_POS_HEADER}(?:числівник|numeral)(?=$|[\\s,;:])`, "imu"), "числівник"],
  [new RegExp(`${DEFINITION_POS_HEADER}(?:прийменник|приймен\\.|preposition)(?=$|[\\s,;:])`, "imu"), "прийменник"],
  [new RegExp(`${DEFINITION_POS_HEADER}(?:сполучник|спол\\.|conjunction)(?=$|[\\s,;:])`, "imu"), "сполучник"],
  [new RegExp(`${DEFINITION_POS_HEADER}(?:частка|particle)(?=$|[\\s,;:])`, "imu"), "частка"],
];

function normalizePosLabels(value: string | null | undefined) {
  const text = value?.trim();
  if (!text) return [];
  return text
    .split(/\s*(?:[,;/|+]|\b(?:or|або|і|та)\b)\s*/iu)
    .map((part) => part.trim())
    .filter(Boolean)
    .map((part) => {
      const key = part.toLocaleLowerCase("uk");
      const alias = Object.keys(POS_LABELS).find(
        (candidate) =>
          key === candidate ||
          key.startsWith(`${candidate}:`) ||
          key.startsWith(`${candidate}.`) ||
          key.startsWith(`${candidate} `),
      );
      return alias ? { label: POS_LABELS[alias]!, known: true } : { label: part, known: false };
    });
}

function definitionCardPosLabels(cards: DefinitionCard[] | undefined) {
  const labels: string[] = [];
  for (const card of cards ?? []) {
    for (const definition of card.definitions ?? []) {
      for (const [pattern, label] of DEFINITION_POS_MARKERS) {
        if (pattern.test(definition) && !labels.includes(label)) labels.push(label);
      }
    }
  }
  return labels;
}

export function formatPos(
  pos: string | null | undefined,
  morphologyPos: string | null | undefined,
  signals: {
    cefrPos?: string | null;
    translationPos?: string | null;
    definitionCards?: DefinitionCard[];
  } = {},
) {
  const labels: string[] = [];
  const fallbackLabels: string[] = [];
  const addSignal = (value: string | null | undefined) => {
    for (const normalized of normalizePosLabels(value)) {
      const target = normalized.known ? labels : fallbackLabels;
      if (!target.includes(normalized.label)) target.push(normalized.label);
    }
  };

  // Preserve the learner-facing precedence: VESUM morphology first, article
  // metadata second, then the remaining enrichment signals.
  addSignal(morphologyPos);
  addSignal(pos);
  addSignal(signals.cefrPos);
  addSignal(signals.translationPos);
  for (const label of definitionCardPosLabels(signals.definitionCards)) addSignal(label);

  return (labels.length > 0 ? labels : fallbackLabels).join(" · ") || null;
}

export function expressionLikeEntryTypeLabel(entryType: string | null | undefined) {
  const labels: Record<string, string> = {
    expression: "вираз",
    phraseologism: "фразеологізм",
    proverb: "прислів'я",
    multiword_term: "термін",
  };
  return entryType ? labels[entryType] ?? null : null;
}

export function isSum11DefinitionCard(card: DefinitionCard) {
  return (
    card.id.includes("sum11") ||
    card.source.includes("СУМ-11") ||
    Boolean(card.source_pill?.includes("СУМ-11"))
  );
}

export function shouldRenderDefinitionCard(card: DefinitionCard) {
  // Exclude Soviet-era SUM-11 cards from modern definition cards.
  // Historical SUM-11 evidence is routed into the contextual soviet_colonization_context box.
  return hasArticleText(card.source) && !isSum11DefinitionCard(card);
}

const RUSALKA_CLASS_LEMMAS = new Set([
  "русалка",
  "русалки",
  "мавка",
  "мавки",
  "нявка",
  "нявки",
]);

const WIKI_RUSALKA_KIN_RE =
  /спор[іі]днен\w{0,8}\s+(?:із|з)\s+русалк|інш(?:а|ою)\s+назва(?:ою)?\s+русалк|тотожн\w{0,8}\s+(?:із|з)\s+русалк/i;
const WIKI_LESSER_SPIRIT_RE = /нижч(?:ий|а|і)\s+дух/i;
const WIKI_RUSALKA_STEM_RE = /русалк/i;

function stripWikiStress(text: string): string {
  return text.replaceAll("\u0301", "");
}

export function normalizeAtlasLemma(lemma: string): string {
  return stripWikiStress(lemma).trim().toLocaleLowerCase("uk");
}

/** Normalize a relation label without changing the text shown to the learner. */
export function normalizeAtlasLookupText(value: string): string {
  return normalizeAtlasLemma(value.replace(/\([^)]*\)/gu, "").replace(/\s+/gu, " "));
}

export interface AtlasLinkResolver {
  resolve(text: string, excludeSlug?: string | null): string | null;
  resolveSlug(slug: string, excludeSlug?: string | null): string | null;
  isAmbiguous(text: string): boolean;
}

export interface AtlasSearchArticleRow {
  l: string;
  s: string;
  g: string | null;
  t?: string;
  /** Compact source-backed gerund → infinitive parent emitted by the producer. */
  p?: string;
}

export interface AtlasSearchAliasRow {
  a: string;
  s: string;
}

/** What the published headword list does not carry: held slugs, and the parent verb of gerunds and participles. */
export interface AtlasLinkCatalogOverlay {
  excludedSlugs: readonly string[];
  gerundParents: Readonly<Record<string, string>>;
  participleParents: Readonly<Record<string, string>>;
}

/**
 * Link catalog of a page drawn in the browser. `rows` is `/lexicon/landing-search.json`, which names
 * every published headword; `aliases` holds only the rows this article asked for.
 */
export function buildAtlasLinkCatalogFromLandingRows(
  rows: readonly LandingEntry[],
  aliases: readonly AtlasSearchAliasRow[],
  overlay?: AtlasLinkCatalogOverlay | null,
): AtlasLinkCatalog {
  const excluded = new Set(overlay?.excludedSlugs);
  return {
    entries: rows
      .map(([lemma, , , slug = lemma]) => ({
        lemma,
        slug,
        entry_type: "lemma",
        gerund_parent: overlay?.gerundParents[slug],
        participle_parent: overlay?.participleParents[slug],
      }))
      .filter(({ slug }) => !excluded.has(slug)),
    aliases: aliases
      .filter((row) => !excluded.has(row.s))
      .map((row) => ({ alias: row.a, target_slug: row.s })),
  };
}

/**
 * Every text the article resolves against the link catalog, as lookup keys. No keys and no aspect
 * partner means the page needs no catalog. A new `atlasLinkTargetForText` call needs its text here.
 */
export function atlasLinkLookupKeys(
  record: EntryRecord,
  overlay?: AtlasLinkCatalogOverlay | null,
): string[] {
  const entry = record.entry as unknown as LexiconEntryView;
  const texts: Array<string | null | undefined> = [];
  const heteronyms = getEffectiveHeteronyms(record) as unknown as LexiconEntryView[] | null;
  for (const { sections, enrichment } of [entry, ...(heteronyms ?? [])]) {
    texts.push(
      ...(sections?.synonyms?.items ?? []),
      ...(sections?.synonyms?.synsets ?? []).flatMap((set) => set.members.map((member) => member.lemma)),
      ...(sections?.antonyms?.items ?? []),
      ...(sections?.paronyms?.items ?? []).map((item) => item.word),
    );
    const paradigm = enrichment?.morphology?.paradigm;
    if (paradigm?.kind === "participle") texts.push(paradigm.verb);
  }
  // Gerunds and participles point at this article by its headword or by one of its aliases.
  const names = new Set([entry.lemma, ...record.aliases.map(({ alias }) => alias)].map(normalizeAtlasLookupText));
  for (const parents of [overlay?.gerundParents, overlay?.participleParents]) {
    texts.push(...Object.values(parents ?? {}).filter((parent) => names.has(normalizeAtlasLookupText(parent))));
  }
  return [...new Set(texts.map((text) => normalizeAtlasLookupText(text ?? "")).filter(Boolean))];
}

export function buildAtlasLinkCatalogFromSearchRows(
  articles: readonly AtlasSearchArticleRow[],
  aliases: readonly AtlasSearchAliasRow[] = [],
): AtlasLinkCatalog {
  return {
    entries: articles.map((row) => ({
      lemma: row.l,
      slug: row.s,
      entry_type: row.t ?? "lemma",
      gloss: row.g,
      gerund_parent: row.p,
    })),
    aliases: aliases.map((row) => ({ alias: row.a, target_slug: row.s })),
  };
}

const EMPTY_ATLAS_LINK_CATALOG: AtlasLinkCatalog = { entries: [], aliases: [] };

interface AtlasLinkIndexes {
  entriesBySlug: Map<string, AtlasLinkCatalogEntry[]>;
  canonicalSlugs: Set<string>;
  directTargets: Map<string, Set<string>>;
  aliasTargets: Map<string, Set<string>>;
}

const ATLAS_LINK_INDEX_CACHE = new WeakMap<AtlasLinkCatalog, AtlasLinkIndexes>();

function isCanonicalAtlasEntry(entry: AtlasLinkCatalogEntry): boolean {
  return (
    Boolean(entry.slug.trim() && entry.lemma.trim()) &&
    entry.entry_type !== null &&
    entry.entry_type !== "form_route"
  );
}

function posVariants(entries: AtlasLinkCatalogEntry[]): Set<string> {
  const variants = new Set<string>();
  for (const entry of entries) {
    const pos = entry.pos?.trim();
    if (!pos) continue;
    for (const value of pos.split(/\s*(?:[,;/|+])\s*|\s+(?:or|або)\s+/iu)) {
      const normalized = normalizeAtlasLemma(value);
      if (normalized) variants.add(normalized);
    }
  }
  return variants;
}

function uniqueTarget(
  slugs: Set<string>,
  entriesBySlug: Map<string, AtlasLinkCatalogEntry[]>,
): string | null {
  if (slugs.size !== 1) return null;
  const slug = [...slugs][0]!;
  const entries = entriesBySlug.get(slug) ?? [];
  if (entries.length === 0 || posVariants(entries).size > 1) return null;
  return slug;
}

function addLookupTarget(index: Map<string, Set<string>>, text: string, slug: string): void {
  const key = normalizeAtlasLookupText(text);
  if (!key || !slug.trim()) return;
  const targets = index.get(key) ?? new Set<string>();
  targets.add(slug);
  index.set(key, targets);
}

function atlasLinkIndexes(catalog: AtlasLinkCatalog): AtlasLinkIndexes {
  const cached = ATLAS_LINK_INDEX_CACHE.get(catalog);
  if (cached) return cached;

  const entriesBySlug = new Map<string, AtlasLinkCatalogEntry[]>();
  const canonicalSlugs = new Set<string>();
  const directTargets = new Map<string, Set<string>>();
  const aliasTargets = new Map<string, Set<string>>();

  for (const entry of catalog.entries) {
    if (!isCanonicalAtlasEntry(entry)) continue;
    const entries = entriesBySlug.get(entry.slug) ?? [];
    entries.push(entry);
    entriesBySlug.set(entry.slug, entries);
    canonicalSlugs.add(entry.slug);
    addLookupTarget(directTargets, entry.lemma, entry.slug);
  }
  for (const alias of catalog.aliases ?? []) {
    if (!canonicalSlugs.has(alias.target_slug)) continue;
    addLookupTarget(aliasTargets, alias.alias, alias.target_slug);
  }

  const indexes = { entriesBySlug, canonicalSlugs, directTargets, aliasTargets };
  ATLAS_LINK_INDEX_CACHE.set(catalog, indexes);
  return indexes;
}

/**
 * Build the article/alias resolver used by all learner-facing lexical links.
 * Direct article heads win over aliases; every non-unique target is rejected.
 */
export function buildAtlasLinkResolver(
  catalog: AtlasLinkCatalog = EMPTY_ATLAS_LINK_CATALOG,
  relatedSlugs: readonly string[] = [],
): AtlasLinkResolver {
  const { entriesBySlug, canonicalSlugs, directTargets, aliasTargets } = atlasLinkIndexes(catalog);
  const relationTargets = new Map<string, Set<string>>();

  for (const slug of relatedSlugs) {
    addLookupTarget(relationTargets, slug, slug);
  }

  const resolveIndexed = (
    index: Map<string, Set<string>>,
    key: string,
    excludeSlug?: string | null,
  ): string | null => {
    const targets = index.get(key);
    if (!targets) return null;
    const target = uniqueTarget(targets, entriesBySlug);
    if (!target || target === excludeSlug) return null;
    return target;
  };

  const hasAmbiguousIndexed = (index: Map<string, Set<string>>, key: string): boolean => {
    const targets = index.get(key);
    if (!targets) return false;
    return uniqueTarget(targets, entriesBySlug) === null;
  };

  return {
    resolve(text, excludeSlug) {
      const key = normalizeAtlasLookupText(text);
      if (!key) return null;
      // A direct head is authoritative, including when it is ambiguous or the
      // only result is the current page; do not fall through to an alias.
      if (directTargets.has(key)) return resolveIndexed(directTargets, key, excludeSlug);
      if (aliasTargets.has(key)) return resolveIndexed(aliasTargets, key, excludeSlug);

      const related = relationTargets.get(key);
      if (!related || related.size !== 1) return null;
      const target = [...related][0]!;
      return target === excludeSlug ? null : target;
    },
    resolveSlug(slug, excludeSlug) {
      if (!canonicalSlugs.has(slug) || slug === excludeSlug) return null;
      return uniqueTarget(new Set([slug]), entriesBySlug);
    },
    isAmbiguous(text) {
      const key = normalizeAtlasLookupText(text);
      if (!key) return false;
      if (directTargets.has(key)) return hasAmbiguousIndexed(directTargets, key);
      if (aliasTargets.has(key)) return hasAmbiguousIndexed(aliasTargets, key);
      return (relationTargets.get(key)?.size ?? 0) > 1;
    },
  };
}

const PASSIVE_PARTICIPLE_PARENT_RE =
  /^\s*(?:\d+\s*[.)]\s*)?Дієпр\.\s*пас\.?[\s\S]*?(?<![\p{L}\p{M}])до\s+([\p{L}\p{M}]+(?:['’ʼ-][\p{L}\p{M}]+)*)/iu;

function participleParent(entry: AtlasLinkCatalogEntry): string | null {
  const paradigm = entry.enrichment?.morphology?.paradigm;
  if (paradigm?.kind === "participle") {
    if (paradigm.voice !== "passive") return null;
    return paradigm.verb?.trim() || null;
  }
  if (entry.participle_parent) return entry.participle_parent;
  const match = entry.gloss?.match(PASSIVE_PARTICIPLE_PARENT_RE);
  return match?.[1]?.trim() || null;
}

/** Participle slug to parent verb, for the build-time overlay. */
export function participleParents(catalog: AtlasLinkCatalog): Record<string, string> {
  return Object.fromEntries(participleCandidates(catalog).map(({ slug, parent }) => [slug, parent]));
}

interface ParticipleCandidate extends ParticipleLink {
  parent: string;
}

const PARTICIPLE_CANDIDATE_CACHE = new WeakMap<AtlasLinkCatalog, ParticipleCandidate[]>();

function participleCandidates(catalog: AtlasLinkCatalog): ParticipleCandidate[] {
  const cached = PARTICIPLE_CANDIDATE_CACHE.get(catalog);
  if (cached) return cached;

  const candidates: ParticipleCandidate[] = [];
  for (const entry of catalog.entries) {
    if (!isCanonicalAtlasEntry(entry)) continue;
    const parent = participleParent(entry);
    if (parent) candidates.push({ lemma: entry.lemma, slug: entry.slug, parent });
  }
  PARTICIPLE_CANDIDATE_CACHE.set(catalog, candidates);
  return candidates;
}

/** Return published passive participle routes whose verified parent is `parentSlug`. */
export function buildParticipleLinks(
  catalog: AtlasLinkCatalog,
  resolver: AtlasLinkResolver,
  parentSlug: string,
): ParticipleLink[] {
  const links = new Map<string, ParticipleLink>();
  for (const candidate of participleCandidates(catalog)) {
    if (candidate.slug === parentSlug || resolver.resolve(candidate.parent) !== parentSlug) continue;
    links.set(candidate.slug, { lemma: candidate.lemma, slug: candidate.slug });
  }
  return [...links.values()].sort((left, right) => {
    const lemmaOrder = normalizeAtlasLookupText(left.lemma).localeCompare(
      normalizeAtlasLookupText(right.lemma),
      "uk",
    );
    return lemmaOrder || left.slug.localeCompare(right.slug);
  });
}

interface GerundCandidate extends GerundLink {
  parent: string;
}

const GERUND_CANDIDATE_CACHE = new WeakMap<AtlasLinkCatalog, GerundCandidate[]>();

function gerundCandidates(catalog: AtlasLinkCatalog): GerundCandidate[] {
  const cached = GERUND_CANDIDATE_CACHE.get(catalog);
  if (cached) return cached;

  const candidates: GerundCandidate[] = [];
  for (const entry of catalog.entries) {
    if (!isCanonicalAtlasEntry(entry)) continue;
    const parent = entry.gerund_parent?.trim();
    if (parent) candidates.push({ lemma: entry.lemma, slug: entry.slug, parent });
  }
  GERUND_CANDIDATE_CACHE.set(catalog, candidates);
  return candidates;
}

/** Return published gerund routes whose producer-verified parent is `parentSlug`. */
export function buildGerundLinks(
  catalog: AtlasLinkCatalog,
  resolver: AtlasLinkResolver,
  parentSlug: string,
): GerundLink[] {
  const links = new Map<string, GerundLink>();
  for (const candidate of gerundCandidates(catalog)) {
    // `resolve()` rejects missing and ambiguous parent heads, so a stale or
    // malformed compact hint cannot turn into a learner-facing backlink.
    if (candidate.slug === parentSlug || resolver.resolve(candidate.parent) !== parentSlug) continue;
    links.set(candidate.slug, { lemma: candidate.lemma, slug: candidate.slug });
  }
  return [...links.values()].sort((left, right) => {
    const lemmaOrder = normalizeAtlasLookupText(left.lemma).localeCompare(
      normalizeAtlasLookupText(right.lemma),
      "uk",
    );
    return lemmaOrder || left.slug.localeCompare(right.slug);
  });
}

export function isRusalkaClassLemma(lemma: string): boolean {
  return RUSALKA_CLASS_LEMMAS.has(normalizeAtlasLemma(lemma));
}

export function wikipediaLeadText(...parts: Array<string | null | undefined>): string {
  return parts
    .map((part) => {
      const raw = stripWikiStress(part ?? "").trim();
      if (!raw) return "";
      return raw.split(/(?<=[.!?])\s+/, 1)[0]?.trim() ?? "";
    })
    .filter(Boolean)
    .join(" ");
}

export function wikipediaLeadHasRusalkaKinFraming(
  ...parts: Array<string | null | undefined>
): boolean {
  const lead = wikipediaLeadText(...parts);
  if (!lead) return false;
  if (WIKI_RUSALKA_KIN_RE.test(lead)) return true;
  return WIKI_LESSER_SPIRIT_RE.test(lead) && WIKI_RUSALKA_STEM_RE.test(lead);
}

export function atlasWikipediaOkAsIntro(
  lemma: string,
  wiki: { description?: string; extract?: string; summary?: string } | null | undefined,
): boolean {
  if (!wiki) return false;
  if (isRusalkaClassLemma(lemma)) return true;
  return !wikipediaLeadHasRusalkaKinFraming(
    wiki.description,
    wiki.extract ?? wiki.summary,
  );
}

export function sanitizeWikiReference(
  lemma: string,
  wiki: LexiconEntryView["wiki_reference"] | null | undefined,
): LexiconEntryView["wiki_reference"] | null {
  if (!wiki) return null;
  const keepWikipedia = atlasWikipediaOkAsIntro(lemma, wiki.wikipedia);
  const next = keepWikipedia ? wiki : { ...wiki, wikipedia: undefined };
  if (!next.wikipedia && !next.wiktionary_url && !next.wikisource_url) {
    return null;
  }
  return next;
}

export function isModernDefinitionCard(card: DefinitionCard): boolean {
  if (isSum11DefinitionCard(card)) return false;
  const id = (card.id || "").toLowerCase();
  const source = (card.source || "").toLowerCase();
  if (id.includes("grinchenko") || source.includes("грінченко") || source.includes("словарь української мови")) {
    return false;
  }
  return true;
}

export function sourceClass(card: DefinitionCard) {
  if (card.id.includes("sum20")) return "sum20";
  if (card.id.includes("vts")) return "sum20";
  if (card.id.includes("grinchenko")) return "grinchenko";
  return card.id;
}

export function isMirrorUrl(url: string) {
  try {
    const host = new URL(url).hostname.replace(/^www\./, "");
    return MIRROR_HOSTS.has(host);
  } catch {
    return [...MIRROR_HOSTS].some((host) => url.includes(host));
  }
}

export function learnerFacingUrls(urls?: string[]) {
  return (urls ?? []).filter((url) => url && !isMirrorUrl(url) && Boolean(safeHref(url)));
}

export function sourceHost(url: string) {
  try {
    return new URL(url).hostname.replace(/^www\./, "");
  } catch {
    return "джерело";
  }
}

export function extractVerbParadigm(candidate: unknown): VerbParadigm | null {
  if (!candidate || typeof candidate !== "object") return null;
  if ("kind" in candidate && (candidate as { kind: unknown }).kind === "verb") {
    return candidate as VerbParadigm;
  }
  if ("entry" in candidate && (candidate as { entry: unknown }).entry && typeof (candidate as { entry: unknown }).entry === "object") {
    return extractVerbParadigm((candidate as { entry: unknown }).entry);
  }
  if ("enrichment" in candidate && (candidate as { enrichment: unknown }).enrichment && typeof (candidate as { enrichment: unknown }).enrichment === "object") {
    return extractVerbParadigm((candidate as { enrichment: unknown }).enrichment);
  }
  if ("morphology" in candidate && (candidate as { morphology: unknown }).morphology && typeof (candidate as { morphology: unknown }).morphology === "object") {
    const paradigm = (candidate as { morphology: { paradigm?: unknown } }).morphology?.paradigm;
    if (paradigm && typeof paradigm === "object" && "kind" in paradigm && (paradigm as { kind: string }).kind === "verb") {
      return paradigm as VerbParadigm;
    }
  }
  return null;
}

// Legacy curated readings predate the writer's pointer holds. Apply the
// same whole-definition boundary to both the hint and the card.
const POINTER_ONLY = /^(?:дія )?(?:в[іi]д|(?:прикм\. |однокр\. )?до|те ж, що|те саме, що|див\.):? ['’]?[\p{L}\u0301-]+['’]?[ \d]*\.?$/iu;

export function projectStressReading(reading: LexiconEntry): LexiconEntry {
  const own = (reading.enrichment ?? {}) as Enrichment;
  const cards = (reading.definition_cards === undefined ? own.definition_cards : reading.definition_cards) as DefinitionCard[] | null;
  const morphology = (reading.morphology === undefined ? own.morphology : reading.morphology) as Enrichment["morphology"];
  const result = { ...reading };
  if (cards) {
    const kept = cards.filter(shouldRenderDefinitionCard).map((card) => ({
      ...card, definitions: (card.definitions ?? []).filter((text) => !POINTER_ONLY.test(text.trim())),
    })).filter((card) => card.definitions.length);
    result.definition_cards = kept;
    if (kept.length !== cards.length || kept.some((card, i) => card.definitions.length !== cards[i].definitions.length)) {
      result.short_label = kept.flatMap((card) => card.definitions).join("; ");
    }
  }
  if (morphology && !morphology.printed) {
    const paradigm = morphology.paradigm;
    let count = morphology.forms?.filter((item) => hasArticleText(item.form)).length ?? 0;
    if (paradigm?.kind === "noun") {
      count = CASE_ROWS.flatMap(({ key }) => [paradigm.cases?.[key]?.singular, paradigm.cases?.[key]?.plural])
        .filter(hasArticleText).length;
    } else if (paradigm?.kind === "verb") {
      count = [
        paradigm.infinitive, paradigm.impersonal, ...Object.values(paradigm.past ?? {}),
        ...Object.values(paradigm.imperative ?? {}).flatMap((row) => Object.values(row)),
        ...Object.values(paradigm.tenses ?? {}).flatMap((tense) => Object.values(tense)).flatMap((row) => Object.values(row)),
      ].filter(hasArticleText).length;
    }
    const marked = morphology.marked_forms?.filter((item) => hasArticleText(item.form)).length ?? 0;
    result.morphology = count || marked ? { ...morphology, form_count: count, marked_form_count: marked } : null;
  }
  return result;
}

export function buildWordAtlasArticleView(
  record: EntryRecord,
  generatedAt: string,
  manifestVersion: string,
  atlasLinkCatalog?: AtlasLinkCatalog,
  partnerCandidate?: EntryRecord | LexiconEntry | Enrichment | VerbParadigm | null,
) {
  const rawEntry = withholdLegacySovietCitations(record.entry) as unknown as LexiconEntryView;
  const wikiReference = sanitizeWikiReference(rawEntry.lemma, rawEntry.wiki_reference);
  const entry =
    wikiReference === rawEntry.wiki_reference
      ? rawEntry
      : { ...rawEntry, wiki_reference: wikiReference };
  const enrichment = entry.enrichment ?? null;
  const examples = (enrichment?.examples ?? []).map((example) => {
    const correction = exampleStressCorrections.find((item) =>
      item.lemma === entry.lemma &&
      item.source === example.source &&
      item.locator === example.locator &&
      (example.source_file === undefined || item.sourceFile === example.source_file) &&
      item.originalUk === example.uk,
    );
    return { example, correctedUk: correction?.correctedUk };
  });
  const sections = entry.sections ?? null;
  const synonymSets = sections?.synonyms?.synsets ?? [];
  const heritage = entry.heritage_status ?? null;
  const rawDefinitionCards = enrichment?.definition_cards ?? [];
  const definitionCards = rawDefinitionCards.filter(shouldRenderDefinitionCard)
    .filter((card) => card.definitions?.some(hasArticleText) ||
      hasArticleText(card.note) || hasArticleText(card.flag_note));
  const letter = entry.lemma.charAt(0).toLocaleUpperCase("uk");
  const headerStress = enrichment?.stress?.form ?? null;
  const cefrLevel = enrichment?.cefr?.level ?? null;
  const paradigm = enrichment?.morphology?.paradigm ?? null;
  const nounParadigm = paradigm?.kind === "noun" ? paradigm : null;
  const verbParadigm = paradigm?.kind === "verb" ? paradigm : null;
  const rawParticipleParadigm = paradigm?.kind === "participle" ? paradigm : null;
  // An enrolled article can share a slug with a legacy catalog entry.
  // Never infer its register, derivatives or practice from that other record.
  const projected = Array.isArray(entry.heteronyms);
  const sourceProof = projected ? null : usageSourceProof(entry.lemma);
  const linkCatalog = projected ? EMPTY_ATLAS_LINK_CATALOG : atlasLinkCatalog ?? EMPTY_ATLAS_LINK_CATALOG;
  const linkResolver = buildAtlasLinkResolver(
    linkCatalog,
    projected ? [] : record.relations.map((relation) => relation.related_slug),
  );
  const participleParentSlug =
    rawParticipleParadigm?.voice === "passive" && rawParticipleParadigm.verb
      ? linkResolver.resolve(rawParticipleParadigm.verb, entry.url_slug) ??
        (!linkResolver.isAmbiguous(rawParticipleParadigm.verb)
          ? atlasLinkCatalog === undefined
            ? rawParticipleParadigm.verb_url_slug?.trim() || null
            : linkResolver.resolveSlug(rawParticipleParadigm.verb_url_slug ?? "", entry.url_slug)
          : null)
      : null;
  const participleParadigm = rawParticipleParadigm
    ? { ...rawParticipleParadigm, verb_url_slug: participleParentSlug ?? undefined }
    : null;
  const participleLinks = buildParticipleLinks(linkCatalog, linkResolver, entry.url_slug);
  const gerundLinks = buildGerundLinks(linkCatalog, linkResolver, entry.url_slug);
  const markedForms = enrichment?.morphology?.marked_forms ?? [];
  const markedFormGroups: Array<{ marker_label: string; forms: typeof markedForms }> = [];
  for (const form of markedForms) {
    let group = markedFormGroups.find((g) => g.marker_label === form.marker_label);
    if (!group) {
      group = { marker_label: form.marker_label, forms: [] };
      markedFormGroups.push(group);
    }
    group.forms.push(form);
  }
  const morphology = enrichment?.morphology ?? null;
  const isFullyMarked = isFullyMarkedLemma(morphology);
  const dominantRegisterLabel = isFullyMarked ? dominantMarkerLabel(markedForms) : null;
  const isExpressionLikeEntry = MORPHOLOGY_SUPPRESSED_TYPES.has(entry.entry_type ?? "");
  const suppressMorphology = isExpressionLikeEntry;
  const entryTypeLabel = expressionLikeEntryTypeLabel(entry.entry_type);
  const posLabel = formatPos(entry.pos, enrichment?.morphology?.pos, {
    cefrPos: enrichment?.cefr?.pos,
    translationPos: enrichment?.translation?.pos,
    definitionCards,
  });
  const headwordIpa = formatIpa(entry.pronunciation?.ipa ?? entry.ipa);
  const heritageBoxes = resolveHeritageBoxes(heritage?.esum_referent && !entry.gloss
    ? { ...entry, heritage_status: preserveEsumWitness(heritage, entry.lemma, heritage.esum_referent) as HeritageStatus }
    : entry, sourceProof);
  const etymologyStages = buildEtymologyStages(enrichment?.etymology, entry.lemma);
  const formattedOrigin = formatOrigin(enrichment?.etymology);
  const courseUsage = (entry.course_usage ?? [])
    .filter((usage) => isPublicTrack(usage.track))
    .sort((a, b) => {
      if (a.track !== b.track) return a.track.localeCompare(b.track);
      return a.module_num - b.module_num;
    });
  const textbookItems = enrichment?.textbooks ?? [];
  const externalGroups = groupExternalMaterials(enrichment?.external_materials ?? []);
  const componentLinks = record.renderContext.componentLinks;
  const atlasLinkTargetForText = (text: string) => linkResolver.resolve(text, entry.url_slug);
  const phraseHasGloss = Boolean(
    hasArticleText(entry.gloss) && definitionCards.length === 0 && !enrichment?.meaning?.definitions?.some(hasArticleText) && !hasArticleText(enrichment?.meaning?.note),
  );
  const shouldShowEditorialWarning = Boolean(heritageBoxes.red);
  const shouldShowHeritageDefense = Boolean(heritageBoxes.green);
  const styleNotes = buildStyleNotes(heritage, heritageBoxes.usageLabel, {
    gloss: entry.gloss ?? null,
    headword: entry.lemma,
    avoidListed: entry.primary_source === SURZHYK_TO_AVOID_SOURCE,
    sourceProof,
  });
  const statusBadges = buildStatusBadges({
    heritageBoxes,
    cefrLevel,
    enrichment,
    heritage,
    isFullyMarked,
    dominantRegisterLabel,
  });
  const renderable = renderedArticleLayers({
    entry, enrichment, sections, definitionCards, suppressMorphology,
    styleNotes, heritageBoxes, courseUsage, externalGroups,
  });
  const renderedTier = classifyRenderedArticleTier(renderable);
  const articleOverview = buildArticleOverview({
    sections,
    enrichment,
    externalGroups,
    definitionCards,
    phraseHasGloss,
    styleNotes,
    heritageBoxes,
    courseUsage,
    entry,
    isFullyMarked,
    suppressMorphology,
    renderable,
  });
  const sourceList = buildSourceList({
    entry,
    enrichment,
    definitionCards,
    sections,
    courseUsage,
  });
  const translationSource = formatTranslationSource(enrichment?.translation?.source);
  const verbPedagogy = enrichment?.verb_pedagogy ?? null;
  const rawPartnerSlug = verbPedagogy?.aspect_partner?.url_slug?.trim() || null;
  const resolvedAspectPartnerSlug = rawPartnerSlug
    ? linkResolver.resolveSlug(rawPartnerSlug, entry.url_slug)
    : null;
  const directPartnerParadigm =
    extractVerbParadigm(partnerCandidate) ??
    extractVerbParadigm(record.partnerRecord) ??
    extractVerbParadigm("partnerParadigm" in record ? record.partnerParadigm : null) ??
    extractVerbParadigm("partnerRecord" in record.renderContext ? record.renderContext.partnerRecord : null);
  const partnerCatalogEntry = resolvedAspectPartnerSlug
    ? linkCatalog.entries.find(
        (e) => e.slug === resolvedAspectPartnerSlug && isCanonicalAtlasEntry(e),
      ) ?? null
    : null;
  const catalogPartnerParadigm =
    partnerCatalogEntry?.enrichment?.morphology?.paradigm?.kind === "verb"
      ? partnerCatalogEntry.enrichment.morphology.paradigm
      : null;
  const partnerParadigm = directPartnerParadigm ?? catalogPartnerParadigm ?? null;
  const partnerEntry =
    partnerCatalogEntry ??
    (partnerCandidate && typeof partnerCandidate === "object" && "entry" in partnerCandidate
      ? (partnerCandidate.entry as unknown as AtlasLinkCatalogEntry)
      : null);
  const hasAspectPartner = Boolean(resolvedAspectPartnerSlug && partnerParadigm);
  const hasVerbPedagogy = Boolean(
    verbPedagogy &&
      (verbPedagogy.aspect ||
        verbPedagogy.aspect_partner ||
        verbPedagogy.stems ||
        (verbPedagogy.government?.length ?? 0) > 0),
  );
  const verbPedagogySources = verbPedagogy
    ? Array.from(
        new Set(
          [
            verbPedagogy.aspect ? "VESUM" : null,
            verbPedagogy.aspect_partner?.source,
            verbPedagogy.stems?.source,
            ...(verbPedagogy.government ?? []).map((item) => item.source),
          ].filter((value): value is string => Boolean(value)),
        ),
      ).join(", ")
    : "";
  const hasPractice = !projected && (record.renderContext.practiceLevels ?? []).length > 0;

  function stressDisplay(form: string | undefined | null) {
    if (!form) return "";
    return enrichment?.morphology?.stress?.forms?.[form] ?? form;
  }

  return {
    entry,
    enrichment,
    examples,
    sections,
    synonymSets,
    heritage,
    definitionCards,
    letter,
    headerStress,
    nounParadigm,
    verbParadigm,
    participleParadigm,
    participleLinks,
    gerundLinks,
    atlasLinkTargetForText,
    markedFormGroups,
    isFullyMarked,
    isExpressionLikeEntry,
    suppressMorphology,
    entryTypeLabel,
    posLabel,
    headwordIpa,
    heritageBoxes,
    etymologyStages,
    formattedOrigin,
    courseUsage,
    textbookItems,
    externalGroups,
    componentLinks,
    phraseHasGloss,
    glossDisplay: displayGloss(entry.gloss, heritageBoxes.usageLabel),
    shouldShowEditorialWarning,
    shouldShowHeritageDefense,
    styleNotes,
    statusBadges,
    articleOverview,
    renderable,
    renderedTier,
    sourceWaitingLayers: articleOverview.filter((card) =>
      !card.ready && SOURCE_WAITING_LAYERS.has(card.id)),
    sourceList,
    translationSource,
    verbPedagogy,
    hasVerbPedagogy,
    verbPedagogySources,
    resolvedAspectPartnerSlug,
    partnerEntry,
    partnerParadigm,
    hasAspectPartner,
    hasPractice,
    generatedAt,
    manifestVersion,
    stressDisplay,
  };
}

export type WordAtlasArticleView = ReturnType<typeof buildWordAtlasArticleView>;

function buildStatusBadges(args: {
  heritageBoxes: ReturnType<typeof resolveHeritageBoxes>;
  cefrLevel: string | null;
  enrichment: Enrichment | null;
  heritage: HeritageStatus | null;
  isFullyMarked: boolean;
  dominantRegisterLabel: string | null;
}) {
  const {
    heritageBoxes,
    cefrLevel,
    enrichment,
    isFullyMarked,
    dominantRegisterLabel,
  } = args;
  const badges: Array<{ className: string; label: string; title?: string }> = [];
  if (heritageBoxes.red) {
    badges.push({
      className: "heritage-warn",
      label: heritageBoxes.inline?.label ?? "⚠ Потребує українського відповідника",
    });
  } else if (heritageBoxes.yellow?.scope === "lemma") {
    // #9603: a sense- or phrase-scoped caution never becomes a headword badge.
    badges.push({ className: "heritage-warn", label: "Калькове застереження" });
  } else if (heritageBoxes.green) {
    badges.push({
      className: "heritage-ok",
      label: heritageBoxes.inline?.label ?? "✓ Засвідчена українська форма",
    });
  } else if (heritageBoxes.blue) {
    badges.push({ className: "heritage-warn", label: "СУМ-11: редакторський прапорець" });
  }
  if (cefrLevel) {
    badges.push({
      className: "cefr",
      label: `CEFR ${cefrLevel}${enrichment?.cefr?.source?.includes("estimated") ? " · орієнтовно" : ""}`,
    });
  }
  // Register badges follow the source-scoped label, not the raw classification.
  const usageCode = heritageBoxes.usageLabel.code;
  if (usageCode === "hist" || usageCode === "arch") {
    badges.push({
      className: "archaic",
      // #9603: the badge attributes the source marker; no current-usage claim.
      label: usageCode === "hist" ? `Історизм · ${heritageBoxes.usageLabel.authority.join(", ")}` : "Архаїзм",
      title: heritageBoxes.usageLabel.authority.join(", "),
    });
  }
  if (usageCode === "dial") {
    badges.push({
      className: "dialect",
      label: "Регіонально-літературне",
      title: heritageBoxes.usageLabel.authority.join(", "),
    });
  }
  if (isFullyMarked && dominantRegisterLabel) {
    badges.push({
      className: "register",
      label: registerBadgeLabel(dominantRegisterLabel),
    });
  }
  return badges;
}

function buildEtymologyStages(etymology: SourcedText | undefined, lemma: string) {
  if (!etymology) return [];
  if (etymology.stages?.length) {
    return etymology.stages.map((stage, index) => ({
      period: stage.period,
      word: stage.word,
      note: stage.note ?? etymology.text,
      className: index === etymology.stages!.length - 1 ? "modern" : "archaic",
    }));
  }
  return [
    {
      period: etymology.source,
      word: lemma,
      note: etymology.text,
      className: "modern",
    },
  ];
}

const USAGE_CLASS_LABELS_UK: Record<string, string> = {
  "authentic-archaism": "архаїзм",
  archaism: "архаїзм",
  dialect: "діалектизм",
  historism: "історизм",
  borrowing: "запозичення",
};

function asSentence(text: string): string {
  const trimmed = text.trim();
  return /[.!?…]$/u.test(trimmed) ? trimmed : `${trimmed}.`;
}

// #9603: the reverse record names the warned form (``calque``), the
// replacement (this headword) and its own scope note. Its citations are
// references, not an excerpt establishing the replacement.
function reverseCalqueNote(item: ReverseCalque, headword: string): string {
  const where =
    item.kind === "sense_restricted"
      ? item.calque_sense
        ? ` (лише в значенні: ${item.calque_sense})`
        : " (лише в окремому значенні)"
      : item.kind === "phrasal"
        ? " (у сполученні)"
        : "";
  const context = (item.noteUk || item.note || "").trim();
  const contextClause = context ? ` Примітка запису: ${asSentence(context)}` : "";
  const sources = item.source?.length ? ` Посилання запису: ${item.source.join(", ")}.` : "";
  return (
    `Запис Атласу подає «${headword}» як заміну для «${item.calque}»${where}.${contextClause}` +
    ` Застереження стосується «${item.calque}», а не цього слова.` +
    ` Витягу з нормативного джерела, який установлював би цю заміну та її обсяг, запис не містить.${sources}`
  );
}

const MAX_EVIDENCE_NOTES = 2;

function avoidListNote(usageLabel: UsageLabel, alternatives: string[]): string {
  const offered =
    usageLabel.scope !== "unresolved" && alternatives.length > 0
      ? ` Атлас пропонує відповідники: ${alternatives.join(", ")}; чи стосується це всього слова, окремого значення чи сполучення, запис не визначає.`
      : "";
  return `Слово внесено до переліку Атласу «суржик, якого слід уникати». Витягу з джерела, який стосувався б усього слова, запис не містить, тому слово не позначено як ненормативне.${offered}`;
}

// #9603: alternatives are a source's only with admitted source proof for the headword; otherwise they are Atlas's.
function alternativesClause(proof: UsageSourceProof | null, alternatives: string[]): string {
  if (proof?.corrections.length) {
    const locators = Array.from(new Set([...proof.judgments, ...proof.citations].map((item) => item.locator)));
    return `Джерело (${locators.join(", ")}) радить: ${proof.corrections.join(", ")}.`;
  }
  return alternatives.length > 0 ? `Атлас пропонує відповідники, не звірені з джерелом: ${alternatives.join(", ")}.` : "";
}

type StyleNoteContext = { gloss: string | null; headword?: string; avoidListed: boolean; sourceProof: UsageSourceProof | null };

function unresolvedNotes(heritage: HeritageStatus | null, usageLabel: UsageLabel, context: StyleNoteContext): string[] {
  const notes: string[] = [];
  const alternatives = standardAlternatives(heritage, context.gloss);
  const classLabel = USAGE_CLASS_LABELS_UK[heritage?.classification ?? ""];
  if (alternatives.length > 0) {
    // Source proof whose scope the record leaves open differs from no source proof at all.
    const why = context.sourceProof?.corrections.length ? "Запис Атласу не встановлює, чи це стосується всього слова, окремого значення чи сполучення" : "Перевіреного витягу з джерела запис не містить";
    notes.push(`${alternativesClause(context.sourceProof, alternatives)} ${why}, тому слово не позначено як русизм або кальку.`);
  } else if (classLabel && usageLabel.evidence) {
    // A source headword-slot marker that the modern card does not confirm for the whole word.
    notes.push(
      `${usageLabel.authority.join(", ")}: ${asSentence(usageLabel.evidence)} Сучасна тлумачна стаття про це слово не має такої позначки в заголовку або подає кілька значень чи омонімів, тому позначку «${classLabel}» не показано як ознаку всього слова.`,
    );
  } else if (classLabel) {
    notes.push(
      `Атлас не пов'язав класифікацію «${classLabel}» з позначкою джерела саме для цього слова й цього значення, тому її не показано як ознаку слова.`,
    );
  }
  // Citations stored with an old record are provenance, not checked source excerpts.
  for (const item of (heritage?.curated_calque?.evidence ?? []).slice(0, MAX_EVIDENCE_NOTES)) {
    const separator = item.indexOf(":");
    if (separator > 0) {
      notes.push(
        `Посилання запису Атласу, не звірене з джерелом (${item.slice(0, separator).trim()}): ${asSentence(item.slice(separator + 1))}`,
      );
    }
  }
  const atlasNote = atlasNoteDetail(heritage?.curated_calque?.noteUk ?? heritage?.["§6_note"]?.noteUk);
  if (atlasNote) notes.push(asSentence(atlasNote));
  return notes;
}

function buildStyleNotes(heritage: HeritageStatus | null, usageLabel: UsageLabel, context: StyleNoteContext) {
  const notes: string[] = [];
  if (heritage?.russian_shadow) {
    notes.push(
      "Морфологічна тінь російської форми: перевіряйте відмінювання за VESUM та Правописом 2019.",
    );
  }
  // #9603: stored Atlas prose is commentary, never a source excerpt, in every reader.
  const detail = atlasNoteDetail(heritage?.calque_warning?.detail);
  if (detail) notes.push(asSentence(detail));
  if (heritage?.curated_calque) {
    const note = atlasNoteDetail(heritage.curated_calque.note);
    const offered = alternativesClause(context.sourceProof, heritage.curated_calque.corrections);
    notes.push([note && asSentence(note), offered].filter(Boolean).join(" "));
  }
  // #9603: the avoid list is provenance; without bound evidence it stays a note.
  const boundCondemnation = usageLabel.scope === "lemma" && (usageLabel.code === "rus" || usageLabel.code === "calq");
  if (context.avoidListed && !boundCondemnation) {
    notes.push(avoidListNote(usageLabel, standardAlternatives(heritage, context.gloss)));
  }
  // Guidance whose scope the record does not establish stays a note.
  if (usageLabel.scope === "unresolved") {
    notes.push(...unresolvedNotes(heritage, usageLabel, context));
  }
  for (const item of heritage?.reverse_calques ?? []) {
    notes.push(reverseCalqueNote(item, context.headword ?? ""));
  }
  return notes;
}

function groupExternalMaterials(items: NonNullable<Enrichment["external_materials"]>) {
  const groups = new Map<string, NonNullable<Enrichment["external_materials"]>>();
  for (const item of items) {
    const key = item.group ?? item.kind ?? "Зовнішні матеріали";
    const bucket = groups.get(key) ?? [];
    bucket.push(item);
    groups.set(key, bucket);
  }
  return Array.from(groups.entries()).map(([name, materials]) => ({ name, materials }));
}

/** Content, rather than source labels or empty containers, controls rendering. */
function hasArticleText(value: string | null | undefined): boolean {
  return Boolean(value?.trim());
}

function hasMorphologyContent(morphology: Enrichment["morphology"]): boolean {
  if (!morphology) return false;
  if (hasArticleText(morphology.pos) || morphology.forms?.some((item) => hasArticleText(item.form)) ||
    morphology.marked_forms?.some((item) => hasArticleText(item.form))) return true;
  const paradigm = morphology.paradigm;
  if (paradigm?.kind === "noun") return Object.values(paradigm.cases ?? {})
    .some((row) => hasArticleText(row.singular) || hasArticleText(row.plural));
  if (paradigm?.kind === "participle") return hasArticleText(paradigm.verb) ||
    hasArticleText(paradigm.voice) || hasArticleText(paradigm.aspect);
  if (paradigm?.kind !== "verb") return false;
  return hasArticleText(paradigm.infinitive) || hasArticleText(paradigm.impersonal) ||
    Object.values(paradigm.tenses ?? {}).some((numbers) => Object.values(numbers)
      .some((persons) => Object.values(persons).some(hasArticleText))) ||
    Object.values(paradigm.imperative ?? {}).some((persons) => Object.values(persons).some(hasArticleText)) ||
    Object.values(paradigm.past ?? {}).some(hasArticleText);
}

function renderedArticleLayers(args: {
  entry: LexiconEntryView; enrichment: Enrichment | null; sections: LexiconSections | null;
  definitionCards: DefinitionCard[]; suppressMorphology: boolean; styleNotes: string[];
  heritageBoxes: ReturnType<typeof resolveHeritageBoxes>; courseUsage: CourseUsage[];
  externalGroups: ReturnType<typeof groupExternalMaterials>;
}) {
  const { entry, enrichment, sections, definitionCards, suppressMorphology,
    styleNotes, heritageBoxes, courseUsage, externalGroups } = args;
  const enrichedMeaning = hasArticleText(enrichment?.meaning?.source) && Boolean(
    enrichment?.meaning?.definitions?.some(hasArticleText) || hasArticleText(enrichment?.meaning?.note));
  return {
    meaning: definitionCards.length > 0 || enrichedMeaning || hasArticleText(entry.gloss),
    meaningSection: definitionCards.length > 0 || enrichedMeaning || hasArticleText(entry.gloss),
    enrichedMeaning,
    etymology: hasArticleText(enrichment?.etymology?.text) ||
      Boolean(enrichment?.etymology?.stages?.some((stage) => hasArticleText(stage.word))),
    morphology: !suppressMorphology && hasMorphologyContent(enrichment?.morphology),
    formNotes: Boolean(sections?.form_notes?.items?.some((item) => hasArticleText(item.text))),
    style: styleNotes.some(hasArticleText) || Object.values(heritageBoxes)
      .some((box) => box && typeof box === "object" && "body" in box && hasArticleText(box.body)),
    synonyms: Boolean(sections?.synonyms?.items?.some(hasArticleText) || sections?.antonyms?.items?.some(hasArticleText)),
    homonyms: Boolean(sections?.homonyms?.items?.some((item) => hasArticleText(item.word) || hasArticleText(item.gloss))),
    paronyms: Boolean(sections?.paronyms?.items?.some((item) => hasArticleText(item.word) || hasArticleText(item.distinction))),
    idioms: Boolean(sections?.idioms?.items?.some((item) => hasArticleText(item.phrase) || hasArticleText(item.text) || hasArticleText(item.definition))),
    proverbs: Boolean(sections?.proverbs?.items?.some((item) => hasArticleText(item.text))),
    usageNotes: Boolean(sections?.usage_notes?.items?.some((item) => hasArticleText(item.text))),
    literary: hasArticleText(enrichment?.literary_attestation?.text),
    course: courseUsage.length > 0,
    translation: Boolean(enrichment?.translation?.en?.some(hasArticleText)),
    wiki: hasArticleText(entry.wiki_reference?.wikipedia?.title) ||
      hasArticleText(entry.wiki_reference?.wikipedia?.summary) ||
      Boolean(safeHref(entry.wiki_reference?.wiktionary_url) || safeHref(entry.wiki_reference?.wikisource_url)),
    external: externalGroups.some((group) => group.materials.some((item) => hasArticleText(item.title) || hasArticleText(item.description))),
  };
}

export type RenderedArticleLayers = ReturnType<typeof renderedArticleLayers>;

/** Same eight buckets and five-bucket threshold as thin_page_report.py. */
export function classifyRenderedArticleTier(layers: RenderedArticleLayers): {
  tier: "bare" | "thin" | "rich"; richBuckets: number;
} {
  const richBuckets = [layers.meaning, layers.etymology, layers.morphology,
    layers.synonyms, layers.idioms, layers.literary, layers.translation, layers.wiki]
    .filter(Boolean).length;
  return { tier: !layers.meaning && !layers.translation ? "bare" : richBuckets < 5 ? "thin" : "rich", richBuckets };
}

// Only source-waiting states belong in the disclosure; course/style/selection do not.
const SOURCE_WAITING_LAYERS = new Set([
  "meaning", "etymology", "morphology", "formNotes", "synonyms", "homonyms", "paronyms",
  "idioms", "proverbs", "usageNotes", "literary", "translation", "wiki",
]);

function buildArticleOverview(args: {
  sections: LexiconSections | null;
  enrichment: Enrichment | null;
  externalGroups: ReturnType<typeof groupExternalMaterials>;
  definitionCards: DefinitionCard[];
  phraseHasGloss: boolean;
  styleNotes: string[];
  heritageBoxes: ReturnType<typeof resolveHeritageBoxes>;
  courseUsage: CourseUsage[];
  entry: LexiconEntryView;
  isFullyMarked: boolean;
  suppressMorphology: boolean;
  renderable: RenderedArticleLayers;
}) {
  const {
    sections,
    enrichment,
    externalGroups,
    definitionCards,
    phraseHasGloss,
    styleNotes,
    heritageBoxes,
    courseUsage,
    entry,
    isFullyMarked,
    suppressMorphology,
    renderable,
  } = args;
  const synonymCount =
    (sections?.synonyms?.items?.filter(hasArticleText).length ?? 0) +
    (sections?.antonyms?.items?.filter(hasArticleText).length ?? 0);
  const homonymCount = sections?.homonyms?.items?.filter((item) => hasArticleText(item.word) || hasArticleText(item.gloss)).length ?? 0;
  const paronymCount = sections?.paronyms?.items?.filter((item) => hasArticleText(item.word) || hasArticleText(item.distinction)).length ?? 0;
  const idiomCount = sections?.idioms?.items?.filter((item) => hasArticleText(item.phrase) || hasArticleText(item.text) || hasArticleText(item.definition)).length ?? 0;
  const proverbCount = sections?.proverbs?.items?.filter((item) => hasArticleText(item.text)).length ?? 0;
  const usageNoteCount = sections?.usage_notes?.items?.filter((item) => hasArticleText(item.text)).length ?? 0;
  const formNoteCount = sections?.form_notes?.items?.filter((item) => hasArticleText(item.text)).length ?? 0;
  const externalCount = externalGroups.reduce((total, group) => total + group.materials
    .filter((item) => hasArticleText(item.title) || hasArticleText(item.description)).length, 0);
  const translationCount = enrichment?.translation?.en?.filter(hasArticleText).length ?? 0;
  const styleNoteCount = styleNotes.filter(hasArticleText).length;
  const definitionCount =
    definitionCards.length + (renderable.enrichedMeaning ? 1 : 0) + (phraseHasGloss ? 1 : 0);
  const originCount = renderable.etymology ? 1 : 0;
  const cards = [
    {
      id: "meaning" as const,
      label: "Значення",
      detail:
        definitionCount > 0
          ? `${definitionCount} ${pluralizeUk(definitionCount, ["картка", "картки", "карток"])}`
          : "очікує джерело",
    },
    {
      id: "etymology" as const,
      label: "Походження",
      detail:
        originCount > 0
          ? `${originCount} ${pluralizeUk(originCount, ["картка", "картки", "карток"])}`
          : "очікує джерело",
    },
    {
      id: "morphology" as const,
      label: "Морфологія",
      detail: renderable.morphology && enrichment?.morphology
        ? enrichment.morphology.printed ? enrichment.morphology.source : morphologyFormCountLabel(enrichment.morphology, isFullyMarked)
        : Array.isArray(entry.heteronyms) ? "очікує джерело" : "очікує VESUM",
    },
    {
      id: "formNotes" as const,
      label: "Написання і вимова",
      detail:
        formNoteCount > 0
          ? `${formNoteCount} ${pluralizeUk(formNoteCount, ["джерело", "джерела", "джерел"])}`
          : "очікує джерело",
    },
    {
      id: "style" as const,
      label: "Стилістика",
      detail:
        styleNoteCount > 0
          ? `${styleNoteCount} ${pluralizeUk(styleNoteCount, ["нотатка", "нотатки", "нотаток"])}`
          : heritageBoxes.green
            ? "захист питомості"
            : "без нотаток",
    },
    {
      id: "synonyms" as const,
      label: "Синонімія",
      detail:
        synonymCount > 0
          ? `${synonymCount} ${pluralizeUk(synonymCount, ["позиція", "позиції", "позицій"])}`
          : "очікує джерело",
    },
    {
      id: "homonyms" as const,
      label: "Омонім",
      detail:
        homonymCount > 0
          ? `${homonymCount} ${pluralizeUk(homonymCount, ["позиція", "позиції", "позицій"])}`
          : "очікує джерело",
    },
    {
      id: "paronyms" as const,
      label: "Паронім",
      detail:
        paronymCount > 0
          ? `${paronymCount} ${pluralizeUk(paronymCount, ["позиція", "позиції", "позицій"])}`
          : "очікує джерело",
    },
    {
      id: "idioms" as const,
      label: "Фразеологія",
      detail:
        idiomCount > 0
          ? `${idiomCount} ${pluralizeUk(idiomCount, ["вираз", "вирази", "виразів"])}`
          : "очікує джерело",
    },
    {
      id: "proverbs" as const,
      label: "Приповідки",
      detail:
        proverbCount > 0
          ? `${proverbCount} ${pluralizeUk(proverbCount, ["приповідка", "приповідки", "приповідок"])}`
          : "очікує джерело",
    },
    {
      id: "usageNotes" as const,
      label: "Стиль і норма",
      detail:
        usageNoteCount > 0
          ? `${usageNoteCount} ${pluralizeUk(usageNoteCount, ["нарис", "нариси", "нарисів"])}`
          : "очікує джерело",
    },
    {
      id: "literary" as const,
      label: "Засвідчення",
      detail: renderable.literary ? "літературний корпус" : "очікує корпус",
    },
    {
      id: "course" as const,
      label: "Курс",
      detail:
        courseUsage.length > 0
          ? `${courseUsage.length} ${pluralizeUk(courseUsage.length, ["модуль", "модулі", "модулів"])}`
          : "поза курсом",
    },
    {
      id: "translation" as const,
      label: "Переклад",
      detail:
        translationCount > 0
          ? `${translationCount} англ.`
          : "очікує джерело",
    },
    {
      id: "wiki" as const,
      label: "Wikimedia",
      detail: entry.wiki_reference?.wikipedia
        ? "Wikipedia"
        : entry.wiki_reference
          ? "Wiktionary"
          : "очікує джерело",
    },
    {
      id: "external" as const,
      label: "Зовнішні",
      detail:
        externalCount > 0
          ? `${externalCount} ${pluralizeUk(externalCount, ["матеріал", "матеріали", "матеріалів"])}`
          : "очікує добірку",
    },
  ];
  return cards.filter((card) => !suppressMorphology || card.id !== "morphology")
    .map((card) => ({ ...card, ready: renderable[card.id] }));
}

function buildSourceList(args: {
  entry: LexiconEntryView;
  enrichment: Enrichment | null;
  definitionCards: DefinitionCard[];
  sections: LexiconSections | null;
  courseUsage: CourseUsage[];
}) {
  const { entry, enrichment, definitionCards, sections, courseUsage } = args;
  const sources = new Set<string>();
  const addMappedSource = (source: string | null | undefined) => {
    const label = formatTranslationSource(source) ?? source;
    if (label) sources.add(label);
  };
  for (const source of enrichment?.sources ?? []) addMappedSource(source);
  if (entry.pronunciation?.source) sources.add(entry.pronunciation.source);
  if (enrichment?.stress?.source) sources.add(enrichment.stress.source);
  if (enrichment?.cefr?.source) sources.add(enrichment.cefr.source);
  if (enrichment?.morphology?.source) sources.add(enrichment.morphology.source);
  if (enrichment?.meaning?.source) sources.add(enrichment.meaning.source);
  for (const card of definitionCards) sources.add(card.source);
  if (enrichment?.etymology?.source) sources.add(enrichment.etymology.source);
  if (sections?.synonyms?.source) sources.add(sections.synonyms.source);
  if (sections?.antonyms?.source) sources.add(sections.antonyms.source);
  if (sections?.homonyms?.source) sources.add(sections.homonyms.source);
  if (sections?.paronyms?.source) sources.add(sections.paronyms.source);
  if (sections?.idioms?.source) sources.add(sections.idioms.source);
  if (sections?.proverbs?.source) sources.add(sections.proverbs.source);
  if (sections?.usage_notes?.source) sources.add(sections.usage_notes.source);
  if (sections?.form_notes?.source) sources.add(sections.form_notes.source);
  if (enrichment?.literary_attestation?.source) sources.add(enrichment.literary_attestation.source);
  if (enrichment?.translation?.source) addMappedSource(enrichment.translation.source);
  for (const ex of enrichment?.examples ?? []) {
    if (ex.source) addMappedSource(ex.source);
  }
  if (courseUsage.length > 0) sources.add("curriculum_vocabulary");
  if (entry.wiki_reference?.wikipedia) sources.add("query_wikipedia");
  if (entry.wiki_reference?.wiktionary_url) sources.add("uk.wiktionary");
  return Array.from(sources).sort((a, b) => a.localeCompare(b, "uk"));
}
