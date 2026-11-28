// @vitest-environment node
import { createHash } from 'node:crypto';
import { mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { experimental_AstroContainer as AstroContainer } from 'astro/container';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import ReviewPage from '../../src/pages/lexicon-review/a1/[...path].astro';
import {
  A1_CARD_REVIEW_ENV,
  A1_CARD_REVIEW_SCHEMA_VERSION,
  a1CardReviewStaticPaths,
  LITERARY_SOURCE_ID,
  UKRLIB_URL,
  VTS_NOT_CAPTURED,
  VTS_SOURCE_ID,
} from '../../src/lib/lexicon/a1-card-review';

const site = new URL('https://learn-ukrainian.github.io');
const INVENTORY_SHA = 'a'.repeat(64);

let scratch: string;
let savedEnv: string | undefined;

beforeEach(() => {
  scratch = mkdtempSync(join(tmpdir(), 'a1-card-review-'));
  savedEnv = process.env[A1_CARD_REVIEW_ENV];
  delete process.env[A1_CARD_REVIEW_ENV];
});

afterEach(() => {
  if (savedEnv === undefined) {
    delete process.env[A1_CARD_REVIEW_ENV];
  } else {
    process.env[A1_CARD_REVIEW_ENV] = savedEnv;
  }
  rmSync(scratch, { recursive: true, force: true });
});

function writeParity(payload: unknown): { path: string; sha256: string } {
  const path = join(scratch, 'parity.json');
  const raw = typeof payload === 'string' ? payload : JSON.stringify(payload, null, 2);
  writeFileSync(path, raw, 'utf8');
  return {
    path,
    sha256: createHash('sha256').update(Buffer.from(raw, 'utf8')).digest('hex'),
  };
}

interface SyntheticParityValue {
  field: string;
  source_id: string;
  source_label: string;
  locator: string;
  value: string | string[] | Record<string, unknown>;
  scope: string;
  source_key: string | null;
}

interface SyntheticParityCard {
  card_id: string;
  lemma: string;
  atlas_slug: string | null;
  status: 'complete' | 'held';
  version: string;
  values: SyntheticParityValue[];
  gap_ledger: Record<
    string,
    {
      outcome: 'filled' | 'held';
      reasons: string[];
      sources_searched: Record<string, { admitted: number; reasons: Record<string, number> }>;
    }
  >;
  holds: Array<{ reason: string; owner: string }>;
}

function syntheticParity(): {
  schema_version: string;
  inventory_sha256: string;
  cards: SyntheticParityCard[];
} {
  return {
    schema_version: A1_CARD_REVIEW_SCHEMA_VERSION,
    inventory_sha256: INVENTORY_SHA,
    cards: [
      {
        card_id: 'wc_complete0001',
        lemma: 'мама',
        atlas_slug: 'мама',
        status: 'complete',
        version: 'v_complete_01',
        values: [
          {
            field: 'stress',
            source_id: 'ulif',
            source_label: 'УЛІФ (Словники України)',
            locator: 'ulif_dictua_entries:1/canonical_headword',
            value: 'ма\u0301ма',
            scope: 'entry',
            source_key: null,
          },
          {
            field: 'definition_uk',
            source_id: 'sum20',
            source_label: 'СУМ-20 (офіційний)',
            locator: 'sum20:1/sense/1',
            value: 'Жінка стосовно її дітей.',
            scope: 'source_sense',
            source_key: '1:1',
          },
          {
            field: 'examples',
            source_id: LITERARY_SOURCE_ID,
            source_label: 'Леся Українка, Лісова пісня',
            locator: 'literary_corpus:42',
            value: 'Мама кликала додому.',
            scope: 'source_sense',
            source_key: '1:1',
          },
          {
            field: 'paradigm',
            source_id: 'vesum',
            source_label: 'ВЕСУМ',
            locator: 'forms_all:entry:10/v_rod',
            value: 'мами',
            scope: 'slot',
            source_key: 'noun:f:s:gen',
          },
          {
            field: 'antonyms',
            source_id: 'ulif',
            source_label: 'УЛІФ (антоніми)',
            locator: 'ulif_dictua_sections:5',
            value: {
              rows: [
                {
                  left: { text: 'мама' },
                  right: { text: 'тато' },
                },
              ],
            },
            scope: 'source_group',
            source_key: 'ant-1',
          },
          {
            field: 'wiki_reference',
            source_id: 'wiktionary',
            source_label: 'Вікісловник',
            locator: 'wiktionary:word:мама',
            value: 'https://uk.wiktionary.org/wiki/%D0%BC%D0%B0%D0%BC%D0%B0',
            scope: 'entry',
            source_key: null,
          },
          {
            field: 'soviet_colonization_context',
            source_id: 'sum11',
            source_label: 'СУМ-11',
            locator: 'sum11:99',
            value: {
              text: 'Радянський контрастний запис.',
              red_flag: true,
              sovietization_risk: 2,
              sovietization_keywords: 'колгосп, партія',
              ideological_markers: ['колгосп', 'партія'],
            },
            scope: 'context',
            source_key: null,
          },
        ],
        gap_ledger: {
          examples: {
            outcome: 'filled',
            reasons: [],
            sources_searched: { [LITERARY_SOURCE_ID]: { admitted: 1, reasons: {} } },
          },
        },
        holds: [],
      },
      {
        card_id: 'wc_examples0002',
        lemma: 'хата',
        atlas_slug: null,
        status: 'held',
        version: 'v_examples_02',
        values: [
          {
            field: 'stress',
            source_id: 'ulif',
            source_label: 'УЛІФ (Словники України)',
            locator: 'ulif_dictua_entries:2/canonical_headword',
            value: 'ха\u0301та',
            scope: 'entry',
            source_key: null,
          },
        ],
        gap_ledger: {
          definition_uk: {
            outcome: 'filled',
            reasons: [],
            sources_searched: { sum20: { admitted: 1, reasons: {} } },
          },
          examples: {
            outcome: 'held',
            reasons: ['required_examples'],
            sources_searched: {
              sum20: { admitted: 0, reasons: { 'no bound sense illustration': 1 } },
              [LITERARY_SOURCE_ID]: { admitted: 0, reasons: { 'example sense not decidable by code': 3 } },
            },
          },
        },
        holds: [{ reason: 'required_examples', owner: 'codex-atlas' }],
      },
      {
        card_id: 'wc_held00000003',
        lemma: 'вода',
        atlas_slug: null,
        status: 'held',
        version: 'v_held_03',
        values: [],
        gap_ledger: {
          definition_uk: {
            outcome: 'held',
            reasons: ['required_definition_uk'],
            sources_searched: {
              sum20: { admitted: 0, reasons: { capture_absent: 1 } },
              [VTS_SOURCE_ID]: { admitted: 0, reasons: { [VTS_NOT_CAPTURED]: 1 } },
            },
          },
          stress: {
            outcome: 'held',
            reasons: ['required_stress'],
            sources_searched: {
              ulif: { admitted: 0, reasons: { ulif_homonym_stress_ambiguous: 2 } },
            },
          },
        },
        holds: [
          { reason: 'required_definition_uk', owner: 'codex-atlas' },
          { reason: 'required_stress', owner: 'codex-atlas' },
        ],
      },
    ],
  };
}

async function renderEntry(entry: ReturnType<typeof a1CardReviewStaticPaths>[number]) {
  const container = await AstroContainer.create({ astroConfig: { site: site.href } });
  const pathname = entry.params.path
    ? `/lexicon-review/a1/${entry.params.path}/`
    : '/lexicon-review/a1/';
  return container.renderToString(ReviewPage, {
    params: entry.params,
    props: entry.props,
    request: new Request(new URL(pathname, site)),
  });
}

describe('A1 word-card review route', () => {
  it('review route emits nothing when unset and refuses missing, malformed or wrong-schema input with its reason', () => {
    // Defect class: a silently empty or wrong-input review build.
    expect(a1CardReviewStaticPaths()).toEqual([]);

    process.env[A1_CARD_REVIEW_ENV] = join(scratch, 'does-not-exist.json');
    expect(() => a1CardReviewStaticPaths()).toThrow(/Cannot read ATLAS_A1_CARD_REVIEW_PATH/);

    const malformed = writeParity('{not-json');
    process.env[A1_CARD_REVIEW_ENV] = malformed.path;
    expect(() => a1CardReviewStaticPaths()).toThrow(/Invalid JSON in ATLAS_A1_CARD_REVIEW_PATH/);

    const wrongSchema = writeParity({
      schema_version: 'atlas-a1-word-card-preview.v1',
      inventory_sha256: INVENTORY_SHA,
      cards: [],
    });
    process.env[A1_CARD_REVIEW_ENV] = wrongSchema.path;
    expect(() => a1CardReviewStaticPaths()).toThrow(/Unsupported schema_version "atlas-a1-word-card-preview\.v1"/);
  });

  it('card field outside the known section set refuses the build', () => {
    // Defect class: a projection section is silently dropped, so the owner approves a card without seeing it.
    const parity = syntheticParity();
    parity.cards[0]!.values.push({
      field: 'unmapped_future_section',
      source_id: 'vesum',
      source_label: 'ВЕСУМ',
      locator: 'forms_all:entry:10/extra',
      value: 'extra',
      scope: 'entry',
      source_key: null,
    });
    const written = writeParity(parity);
    expect(() => a1CardReviewStaticPaths(written.path)).toThrow(
      /Unknown card field "unmapped_future_section" on card "wc_complete0001"/,
    );
  });

  it('held card shows every hold reason, ВТС-not-captured and each held field\'s searched sources', async () => {
    // Defect class: a hidden hold or source gap makes a held card read as complete.
    const written = writeParity(syntheticParity());
    const paths = a1CardReviewStaticPaths(written.path);
    expect(paths.map((p) => p.params.path)).toEqual([
      undefined,
      'wc_complete0001',
      'wc_examples0002',
      'wc_held00000003',
    ]);

    const indexHtml = await renderEntry(paths[0]!);
    expect(indexHtml).toContain('1 complete · 2 held');
    expect(indexHtml).toContain('data-review-group="complete"');
    expect(indexHtml).toContain('data-review-group="held-examples-only"');
    expect(indexHtml).toContain('data-review-group="held-other"');
    expect(indexHtml).toContain('/lexicon-review/a1/wc_examples0002/');
    expect(indexHtml).toContain('examples');
    expect(indexHtml).toContain('definition uk, stress');

    const heldHtml = await renderEntry(paths[3]!);
    expect(heldHtml).toContain('Held · incomplete card');
    expect(heldHtml).toContain('required definition uk');
    expect(heldHtml).toContain('required stress');
    expect(heldHtml).toContain('codex-atlas');
    expect(heldHtml).toContain(VTS_NOT_CAPTURED);
    expect(heldHtml).toContain('capture_absent (1)');
    expect(heldHtml).toContain('ulif_homonym_stress_ambiguous (2)');
    expect(heldHtml).toContain('Atlas slug unbound');
  });

  it('values show source label, slot key and literary attribution; СУМ-11 only in occupation context with risk', async () => {
    // Defect class: a missing per-field source, or Soviet text shown as the norm.
    const written = writeParity(syntheticParity());
    const paths = a1CardReviewStaticPaths(written.path);
    const cardHtml = await renderEntry(paths[1]!);

    expect(cardHtml).toContain('ма\u0301ма');
    expect(cardHtml).toContain('wc_complete0001');
    expect(cardHtml).toContain('v_complete_01');
    expect(cardHtml).toContain('href="/lexicon/%D0%BC%D0%B0%D0%BC%D0%B0/"');
    expect(cardHtml).toContain('Open in Atlas');
    expect(cardHtml).toContain('СУМ-20 (офіційний)');
    expect(cardHtml).toContain('ВЕСУМ');
    expect(cardHtml).toContain('noun:f:s:gen');
    expect(cardHtml).toContain('УЛІФ (антоніми)');
    expect(cardHtml).toContain('тато');
    expect(cardHtml).toMatch(/<q\b[^>]*>\s*Мама кликала додому\.\s*<\/q>/);
    expect(cardHtml).toContain('Леся Українка, Лісова пісня');
    expect(cardHtml).toContain(`href="${UKRLIB_URL}"`);
    expect(cardHtml).toContain('>УкрЛіб</a>');
    expect(cardHtml).toContain('href="https://uk.wiktionary.org/wiki/%D0%BC%D0%B0%D0%BC%D0%B0"');
    expect(cardHtml).toContain('>Вікісловник</a>');

    // Occupation context is collapsed (<details> without open) and carries its risk badge.
    const detailsMatch = cardHtml.match(/<details class="occupation-context"[^>]*>[\s\S]*?<\/details>/);
    expect(detailsMatch).not.toBeNull();
    expect(detailsMatch![0]).not.toMatch(/<details[^>]*\bopen\b/);
    expect(detailsMatch![0]).toContain('СУМ-11 · Soviet-era dictionary, occupation context');
    expect(detailsMatch![0]).toContain('Risk 2');
    expect(detailsMatch![0]).toContain('Soviet ideological framing present.');
    expect(detailsMatch![0]).toContain('Радянський контрастний запис.');

    // Soviet text never appears outside the occupation-context disclosure.
    const outsideDetails = cardHtml.replace(detailsMatch![0], '');
    expect(outsideDetails).not.toContain('Радянський контрастний запис.');
    expect(outsideDetails).not.toContain('СУМ-11');
  });

  it('review pages are noindex, nofollow and escape source text', async () => {
    // Defect class: indexable review pages or injected source HTML (no set:html).
    const parity = syntheticParity();
    parity.cards[0]!.values.push({
      field: 'gloss_en',
      source_id: 'dmklinger',
      source_label: '<img src=x onerror=alert(1)>',
      locator: 'dmklinger_uk_en:7',
      value: ['<script>alert("xss")</script>'],
      scope: 'entry',
      source_key: null,
    });
    parity.cards[0]!.values.push({
      field: 'wiki_reference',
      source_id: 'wiktionary',
      source_label: 'Injected link',
      locator: 'wiktionary:word:bad',
      value: 'javascript:alert(1)',
      scope: 'entry',
      source_key: null,
    });
    const written = writeParity(parity);
    const paths = a1CardReviewStaticPaths(written.path);

    for (const entry of [paths[0]!, paths[1]!]) {
      const html = await renderEntry(entry);
      expect(html).toContain('<meta name="robots" content="noindex, nofollow">');
      expect(html).toContain('Review build: not certified, not published');
      expect(html).toContain(written.sha256);
      expect(html).toContain(INVENTORY_SHA);
      expect(html).not.toContain('github.com/learn-ukrainian/learn-ukrainian.github.io/issues');
    }

    const cardHtml = await renderEntry(paths[1]!);
    expect(cardHtml).not.toContain('<script>alert("xss")</script>');
    expect(cardHtml).toContain('&lt;script&gt;alert(&quot;xss&quot;)&lt;/script&gt;');
    expect(cardHtml).not.toContain('<img src=x onerror=alert(1)>');
    expect(cardHtml).toContain('&lt;img src=x onerror=alert(1)&gt;');
    expect(cardHtml).not.toContain('href="javascript:');
  });
});
