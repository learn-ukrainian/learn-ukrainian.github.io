// @vitest-environment node
/**
 * #11943 — A1 v9 exemplar word card page (`/lexicon/a1/<slug>/`) rendering and
 * fail-closed source-loss validation.
 *
 * Defect classes:
 * - `/lexicon/a1/бачити/` drops the stressed headword, named dictionary source,
 *   admitted example attribution, or stressed paradigm forms when rendered.
 * - The loader silently renders a card whose meaning source, example provenance,
 *   stress evidence, VESUM form IDs, ULIF entry, or cross-family decision was stripped.
 */
import { experimental_AstroContainer as AstroContainer } from 'astro/container';
import { describe, expect, test } from 'vitest';
import A1WordCardPage from '../lexicon/a1/[slug].astro';
import {
  A1V9SiteCardError,
  a1V9StaticPaths,
  loadA1V9SiteCards,
  validateA1V9SiteCard,
  type A1V9SiteCard,
} from '../../lib/lexicon/a1-v9-cards';

describe('A1 v9 exemplar word card page (/lexicon/a1/бачити/)', () => {
  test('renders the committed exemplar card with all sourced fields visible', async () => {
    const paths = a1V9StaticPaths();
    const exemplar = paths.find((entry) => entry.params.slug === 'бачити');
    expect(exemplar).toBeDefined();

    const container = await AstroContainer.create({
      astroConfig: { site: 'https://learn-ukrainian.github.io' },
    });
    const html = await container.renderToString(A1WordCardPage as never, {
      props: exemplar!.props,
      request: new Request('https://learn-ukrainian.github.io/lexicon/a1/бачити/'),
    });

    expect(html).toContain('data-a1-word-card="wc_ypzn1h33by3s"');
    expect(html).toContain('ба́чити');
    expect(html).toContain('Сприймати очима, спостерігати.');
    expect(html).toContain('СУМ-20 (дзеркало)');
    expect(html).toContain('Я його у вікно бачила.');
    expect(html).toContain('Українська література, 9 клас (Заболотний)');
    expect(html).toContain('ба́чу');
    expect(html).toContain('ба́чиш');
    expect(html).toContain('ба́чив');
    expect(html).toContain('ба́чила');
    expect(html).toContain('ВЕСУМ');
    expect(html).toContain('Українським правописом (2019)');
    expect(html).toContain('УМІФ');
    expect(html).toContain('2.1.');
    expect(html).toContain('3.');
  });

  test.each([
    [
      'missing named dictionary source',
      (card: A1V9SiteCard) => {
        card.meaning.source.table = 'unsourced';
      },
      'meaning_source_missing',
    ],
    [
      'missing meaning definition locator',
      (card: A1V9SiteCard) => {
        card.meaning.definition_locator = '';
      },
      'meaning_locator_missing',
    ],
    [
      'missing example list',
      (card: A1V9SiteCard) => {
        card.examples = [];
      },
      'example_source_missing',
    ],
    [
      'missing example passage digest',
      (card: A1V9SiteCard) => {
        card.examples[0]!.passage.chunk_sha256 = '';
      },
      'example_provenance_missing',
    ],
    [
      'unapproved example review',
      (card: A1V9SiteCard) => {
        card.examples[0]!.review.verdict = 'PENDING';
      },
      'example_review_missing',
    ],
    [
      'missing headword stress evidence',
      (card: A1V9SiteCard) => {
        card.stress.readings[0]!.evidence = [];
      },
      'stress_source_missing',
    ],
    [
      'missing VESUM form id on attested form',
      (card: A1V9SiteCard) => {
        delete card.forms.tables[0]!.rows[0]!.cells[0]!.forms[0]!.vesum_form_id;
      },
      'forms_source_missing',
    ],
    [
      'missing ULIF stress evidence on form',
      (card: A1V9SiteCard) => {
        card.forms.tables[0]!.rows[0]!.cells[0]!.forms[0]!.stress_evidence = [];
      },
      'form_stress_source_missing',
    ],
    [
      'missing ULIF identity entry',
      (card: A1V9SiteCard) => {
        card.provenance.ulif_entries = [];
      },
      'ulif_source_missing',
    ],
    [
      'same-family decision approval',
      (card: A1V9SiteCard) => {
        card.provenance.decision.approved_by.family = card.provenance.decision.picked_by.family;
      },
      'decision_provenance_missing',
    ],
  ])('refuses card when %s', (_label, mutate, expectedCode) => {
    const [baseline] = loadA1V9SiteCards();
    const copy = structuredClone(baseline!);
    mutate(copy);
    expect(() => validateA1V9SiteCard(copy)).toThrow(A1V9SiteCardError);
    expect(() => validateA1V9SiteCard(copy)).toThrow(expectedCode);
  });
});
