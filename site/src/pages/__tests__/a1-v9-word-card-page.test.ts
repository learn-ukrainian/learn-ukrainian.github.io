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
 * - A level or lesson number stands on the page; a pointed-to meaning, a form after a preposition or an
 *   unattested stress is shown without its source or note.
 * - The harder word of a sentence is not marked or has no meaning under it, a Tatoeba sentence goes without its
 *   contributor and licence, a form of ULIF without its source, or a name has empty headings or no kind.
 * - A definition names several meanings of another word and the page shows one of them, or several without numbers.
 * - An idiom without its meaning or source is shown, a coarse one stands among the first ten, or their number is wrong.
 * - Of two cards with one spelling, one hides the other, has no lasting address, or stops the build (#15283).
 * - Exported senses or examples omit or forge durable `ws_` sense identities or hide unresolved reasons (#15282).
 */
import { experimental_AstroContainer as AstroContainer } from 'astro/container';
import { Window } from 'happy-dom';
import { describe, expect, test } from 'vitest';
import A1WordCardPage from '../lexicon/a1/[slug].astro';
import {
  A1V9SiteCardError,
  a1V9StaticPaths,
  loadA1V9SiteCards,
  type A1V9SpellingPage,
  validateA1V9SiteCard,
  type A1V9SiteCard,
} from '../../lib/lexicon/a1-v9-cards';

// Values as the real export writes them for «кафе» and «я».
const reference = {
  target: "кав'ярня",
  number: 1,
  shades: 0,
  definition: 'Невеличкий ресторан, де подають відвідувачам каву, чай, закуски тощо; кафе.',
  definition_locator: 'slovnyk_me_entries:195015 [26:101]',
  definition_sha256: 'b104611a3a4a7e91bc0fe12be19b40ee5b24fdc51f13ea48fdd36745305302cd',
  source: { table: 'slovnyk_me_entries', label: 'Великий тлумачний словник (ВТС)', id: 195015 },
};
const prepositional = {
  plain: 'до мене',
  display: 'до ме́не',
  origin: 'synthesized' as const,
  rule: 'ulif_prepositional_variant',
  condition: 'з прийменником',
  stress_state: 'marked',
  stress_evidence: ['ulif_forms:4351973'],
};

// Values as the export writes them for «касирка», «лінивий», «лютий» and «Харків».
const markedWord = {
  word: 'довідатися',
  text_parts: ['Касирка біжить ', 'довідатися', ', в чому справа.'],
  gloss: {
    lemma: 'довідатися',
    definition: 'Одержувати відомості про кого-, що-небудь; дізнаватися.',
    definition_locator: 'slovnyk_me_entries:175745 [127:182]',
    source_label: 'СУМ-20',
    pointer: { text: 'див. довідуватися.', target: 'довідуватися', source_label: 'Великий тлумачний словник (ВТС)' },
  },
};
const tatoeba = { contributor: 'deniko', license: 'CC BY 2.0 FR' };
const ulifForm = {
  plain: 'люті',
  display: 'лю́ті',
  origin: 'ulif' as const,
  ulif_form_id: 1890796,
  stress_state: 'marked',
  stress_evidence: ['ulif_forms:1890796'],
};
const markWord = (card: A1V9SiteCard) =>
  Object.assign(card.examples![0]!, {
    text: markedWord.text_parts.join(''),
    above_level: structuredClone(markedWord),
  }).above_level;
const fromTatoeba = (card: A1V9SiteCard) => {
  const [example] = card.examples!;
  const credit = 'Tatoeba, речення 6928296, deniko, CC BY 2.0 FR';
  Object.assign(example!, { tatoeba: { ...tatoeba }, source_label: credit, attribution: credit });
  Object.assign(example!.passage, { table: 'tatoeba', id: 6928296 });
  return example!.tatoeba!;
};
const makeName = (card: A1V9SiteCard) => {
  for (const key of ['meaning', 'examples'] as const) delete card[key];
  for (const key of ['dictionary', 'decision'] as const) delete card.provenance[key];
  const name_kind = { label: 'географічна назва', source: 'vesum:1', note: '(місто в Україні)', note_source: 'ulif:1' };
  return Object.assign(card, { card_kind: 'name' as const, name_kind }).name_kind;
};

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

    const dom = new (new Window().DOMParser)().parseFromString(html, 'text/html');
    const primaryDef = dom.querySelector('[data-meaning-definition]')!;
    expect(primaryDef.getAttribute('data-sense-id')).toBe('s2');
    expect(primaryDef.getAttribute('data-canonical-sense-id')).toBe('ws_5v0mwxs1yer7');
    expect(primaryDef.getAttribute('data-sense-identity-reason')).toBeNull();
    const otherS1 = dom.querySelector('li[data-sense-id="s1"]')!;
    expect(otherS1.getAttribute('data-canonical-sense-id')).toBe('ws_17wpc2ke7e00');
    const exampleEl = dom.querySelector('[data-example-sense="s2"]')!;
    expect(exampleEl.getAttribute('data-canonical-sense-id')).toBe('ws_5v0mwxs1yer7');
  });

  test('exposes explicit unresolved reason without a fake ws_ attribute when a sense is unresolved (#15282)', async () => {
    const dom = await renderCard((card) => {
      card.meaning!.canonical_sense_id = null;
      card.meaning!.sense_identity.sense_id = null;
      card.meaning!.sense_identity.reason = 'not_allocated';
      card.examples![0]!.canonical_sense_id = null;
      card.examples![0]!.sense_identity = structuredClone(card.meaning!.sense_identity);
      const secondary = card.meaning!.other_senses[0]!;
      secondary.canonical_sense_id = null;
      secondary.sense_identity.sense_id = null;
      secondary.sense_identity.parent_sense_id = null;
      secondary.sense_identity.reason = 'another_homonym';
    });
    const primaryDef = dom.querySelector('[data-meaning-definition]')!;
    expect(primaryDef.getAttribute('data-sense-id')).toBe('s2');
    expect(primaryDef.getAttribute('data-canonical-sense-id')).toBeNull();
    expect(primaryDef.getAttribute('data-sense-identity-reason')).toBe('not_allocated');
    const exampleEl = dom.querySelector('[data-example-sense="s2"]')!;
    expect(exampleEl.getAttribute('data-canonical-sense-id')).toBeNull();
    expect(exampleEl.getAttribute('data-sense-identity-reason')).toBe('not_allocated');
    const secondaryEl = dom.querySelector('li[data-sense-id="s1"]')!;
    expect(secondaryEl.getAttribute('data-canonical-sense-id')).toBeNull();
    expect(secondaryEl.getAttribute('data-sense-identity-reason')).toBe('another_homonym');
  });

  test('shows every meaning that a definition names, in order, with its number', async () => {
    const card = structuredClone(loadA1V9SiteCards()[0]!);
    // Values as the export writes them for «класно».
    const good = { ...reference, target: 'класний', number: 4, definition: 'Який досяг високого рівня майстерності.' };
    const nice = { ...good, number: 5, definition: 'Дуже гарний; чудовий.' };
    const other = { ...nice, number: 6, source: { ...good.source, label: 'СУМ-20' } };
    Object.assign(card.meaning!, { definition: 'Присл. до кла́сний 4, 5.', references: [good, nice, other] });
    const container = await AstroContainer.create({ astroConfig: { site: 'https://learn-ukrainian.github.io' } });
    const html = await container.renderToString(A1WordCardPage as never, {
      props: a1V9StaticPaths({ schema: 'a1-v9-site-cards.v1', cards: [card] })[0]!.props,
      request: new Request('https://learn-ukrainian.github.io/lexicon/a1/бачити/'),
    });
    const dom = new (new Window().DOMParser)().parseFromString(html, 'text/html');
    const lines = [...dom.querySelectorAll('[data-meaning-reference] p')].map((p) =>
      p.textContent!.replace(/\s+/g, ' ').trim(),
    );
    expect(lines).toEqual([
      'класний 4 — Який досяг високого рівня майстерності.',
      'класний 5 — Дуже гарний; чудовий.',
      'Джерело: Великий тлумачний словник (ВТС)',
      'класний 6 — Дуже гарний; чудовий.',
      'Джерело: СУМ-20',
    ]);
    delete (nice as { number?: number }).number;
    expect(() => validateA1V9SiteCard(card)).toThrow('meaning_reference_source_missing');
  });

  test('shows a pointed-to meaning with its source, and marks a stress that is not attested', async () => {
    const card = structuredClone(loadA1V9SiteCards()[0]!);
    Object.assign(card.meaning!, { definition: 'Те саме, що кав\'я́рня.', references: [{ ...reference, via: 'ресторан' }] });
    const cell = card.forms.tables[0]!.rows[0]!.cells[0]!;
    const [form] = cell.forms;
    cell.obligation = 'optional';
    cell.forms = [
      { ...form!, display: 'почитано', stress_state: 'unresolved:ulif_slot_omitted', stress_evidence: [] },
      { ...prepositional },
    ];
    const container = await AstroContainer.create({ astroConfig: { site: 'https://learn-ukrainian.github.io' } });
    const html = await container.renderToString(A1WordCardPage as never, {
      props: a1V9StaticPaths({ schema: 'a1-v9-site-cards.v1', cards: [card] })[0]!.props,
      request: new Request('https://learn-ukrainian.github.io/lexicon/a1/бачити/'),
    });
    const dom = new (new Window().DOMParser)().parseFromString(html, 'text/html');
    const meaning = dom.querySelector('[data-meaning-section]')!;
    expect(meaning.querySelector('[data-meaning-definition]')!.textContent).toContain('Те саме, що кав\'я́рня.');
    expect(meaning.querySelector('[data-meaning-source]')!.textContent).toContain('СУМ-20 (дзеркало)');
    expect(meaning.querySelector('[data-meaning-reference]')!.textContent).toMatch(/ресторан →\s+кав'ярня —\s+Невеличкий ресторан.*ВТС/s);
    const shown = dom.querySelector('[data-paradigm-table] td')!.textContent!;
    expect(shown).toMatch(/почитано \(наголос не засвідчено\)\s+або до ме́не \(з прийменником\)/);
    expect(dom.querySelectorAll('[data-forms-section]')[0]!.textContent!.match(/не засвідчено/g)).toHaveLength(1);
    expect(dom.querySelector('[data-sources-section]')!.textContent).toMatch(/ВТС.*форми з прийменником — за УМІФ/s);
  });

  const renderCard = async (change: (card: A1V9SiteCard) => unknown) => {
    const card = structuredClone(loadA1V9SiteCards()[0]!);
    change(card);
    const container = await AstroContainer.create({ astroConfig: { site: 'https://learn-ukrainian.github.io' } });
    const html = await container.renderToString(A1WordCardPage as never, {
      props: a1V9StaticPaths({ schema: 'a1-v9-site-cards.v1', cards: [card] })[0]!.props,
      request: new Request('https://learn-ukrainian.github.io/lexicon/a1/бачити/'),
    });
    return new (new Window().DOMParser)().parseFromString(html, 'text/html');
  };

  test('marks the harder word and explains it directly under the sentence', async () => {
    const dom = await renderCard(markWord);
    const quote = dom.querySelector('[data-examples-section] blockquote')!;
    expect(quote.textContent!.trim()).toBe('«Касирка біжить довідатися, в чому справа.»');
    expect([...quote.querySelectorAll('mark')].map((mark) => mark.textContent)).toEqual(['довідатися']);
    expect(quote.nextElementSibling!.textContent).toMatch(
      /довідатися — див\. довідуватися\..*ВТС.*довідуватися — Одержувати.*СУМ-20/s,
    );
    expect(dom.querySelector('[data-sources-section]')!.textContent).toContain('ВТС');
  });

  test('accepts the marked word as the sentence prints it: capital, stress mark, curly apostrophe', async () => {
    const dom = await renderCard((card) => {
      const marked = markWord(card);
      Object.assign(marked, { word: "з'явитися", text_parts: ['', 'З’яви́тися', ' — '] });
      card.examples![0]!.text = 'З’яви́тися — ';
    });
    expect(dom.querySelector('mark')!.textContent).toBe('З’яви́тися');
  });

  test('credits a Tatoeba sentence with its number, contributor and licence', async () => {
    const credit = (await renderCard(fromTatoeba)).querySelector('[data-example-source]')!;
    expect(credit.textContent!.replace(/\s+/g, ' ').trim()).toBe(
      'Джерело: Tatoeba, речення 6928296, deniko, CC BY 2.0 FR',
    );
    expect([...credit.querySelectorAll('a')].map((link) => link.getAttribute('href'))).toEqual([
      'https://tatoeba.org/uk/sentences/show/6928296',
      'https://creativecommons.org/licenses/by/2.0/fr/',
    ]);
  });

  test('shows a form that only ULIF prints and names ULIF among the sources of the forms', async () => {
    const dom = await renderCard((card) => card.forms.tables[0]!.rows[0]!.cells[0]!.forms.push({ ...ulifForm }));
    expect(dom.querySelector('[data-paradigm-table] td')!.textContent).toContain('або лю́ті');
    const formSources = (page: typeof dom) =>
      [...page.querySelectorAll('[data-sources-section] dt')].find((dt) => dt.textContent === 'Форми слова')!
        .nextElementSibling!.textContent;
    expect(formSources(dom)).toContain('УМІФ');
    expect(formSources(await renderCard(() => undefined))).not.toContain('УМІФ');
  });

  test('shows a name by its kind and forms, without a heading for a meaning or an example', async () => {
    const dom = await renderCard(makeName);
    expect(dom.querySelector('[data-grammar-meta]')!.textContent).toContain('географічна назва (місто в Україні)');
    expect(dom.querySelector('title')!.textContent).toContain('ба́чити');
    expect([...dom.querySelectorAll('article h2')].map((h2) => h2.textContent)).toEqual(['Форми слова', 'Джерела картки']);
    expect([...dom.querySelectorAll('dt')].map((dt) => dt.textContent)).toEqual(['Власна назва', 'Форми слова', 'Наголос']);
  });

  test('names no level and no lesson', async () => {
    const container = await AstroContainer.create({ astroConfig: { site: 'https://learn-ukrainian.github.io' } });
    const html = await container.renderToString(A1WordCardPage as never, {
      props: a1V9StaticPaths()[0]!.props,
      request: new Request('https://learn-ukrainian.github.io/lexicon/a1/бачити/'),
    });
    const dom = new (new Window().DOMParser)().parseFromString(html, 'text/html');
    expect(dom.querySelector('title')!.textContent).not.toMatch(/A1|А1/);
    expect(dom.querySelector('.a1-word-page')!.textContent).not.toMatch(/A1|А1|Урок/);
  });

  test.each([
    [
      'missing named dictionary source',
      (card: A1V9SiteCard) => {
        card.meaning!.source.table = 'unsourced';
      },
      'meaning_source_missing',
    ],
    [
      'missing meaning definition locator',
      (card: A1V9SiteCard) => {
        card.meaning!.definition_locator = '';
      },
      'meaning_locator_missing',
    ],
    [
      'missing primary sense identity metadata',
      (card: A1V9SiteCard) => {
        delete (card.meaning as { sense_identity?: unknown }).sense_identity;
      },
      'sense_identity_missing',
    ],
    [
      'local sense id forged as canonical ws_ id',
      (card: A1V9SiteCard) => {
        card.meaning!.canonical_sense_id = 's2';
        card.meaning!.sense_identity.sense_id = 's2';
      },
      'sense_identity_invalid',
    ],
    [
      'mismatched canonical_sense_id vs sense_identity.sense_id',
      (card: A1V9SiteCard) => {
        card.meaning!.canonical_sense_id = 'ws_17wpc2ke7e00';
      },
      'sense_identity_mismatch',
    ],
    [
      'duplicate ws_ id across primary and secondary senses',
      (card: A1V9SiteCard) => {
        card.meaning!.other_senses[0]!.canonical_sense_id = card.meaning!.canonical_sense_id;
        card.meaning!.other_senses[0]!.sense_identity.sense_id = card.meaning!.canonical_sense_id;
      },
      'sense_identity_duplicate',
    ],
    [
      'example canonical_sense_id disagrees with primary meaning',
      (card: A1V9SiteCard) => {
        card.examples![0]!.canonical_sense_id = 'ws_17wpc2ke7e00';
      },
      'example_sense_identity_mismatch',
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
        card.examples![0]!.passage.chunk_sha256 = '';
      },
      'example_provenance_missing',
    ],
    [
      'unapproved example review',
      (card: A1V9SiteCard) => {
        card.examples![0]!.review.verdict = 'PENDING';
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
      'a required form without an attested stress',
      (card: A1V9SiteCard) => {
        const cell = card.forms.tables[0]!.rows[0]!.cells[0]!;
        cell.obligation = 'required';
        Object.assign(cell.forms[0]!, { stress_state: 'unresolved:ulif_slot_omitted', stress_evidence: [] });
      },
      'form_stress_source_missing',
    ],
    [
      'a form after a preposition under an unknown rule',
      (card: A1V9SiteCard) => {
        card.forms.tables[0]!.rows[0]!.cells[0]!.forms.push({ ...prepositional, rule: 'guessed' });
      },
      'forms_source_missing',
    ],
    [
      'a pointed-to meaning without its article',
      (card: A1V9SiteCard) => {
        card.meaning!.references = [reference, { ...reference, source: { ...reference.source, id: 0 } }];
      },
      'meaning_reference_source_missing',
    ],
    [
      'a meaning whose article is not among the sources of the card',
      (card: A1V9SiteCard) => {
        delete card.provenance.dictionary;
      },
      'meaning_source_missing',
    ],
    [
      'a marked word without a meaning',
      (card: A1V9SiteCard) => {
        markWord(card).gloss.definition = '';
      },
      'marked_word_meaning_missing',
    ],
    [
      'a pointer without its source under a marked word',
      (card: A1V9SiteCard) => {
        markWord(card).gloss.pointer.source_label = '';
      },
      'marked_word_pointer_missing',
    ],
    [
      'a marked word of another sentence',
      (card: A1V9SiteCard) => {
        markWord(card);
        card.examples![0]!.text = 'Касирка біжить.';
      },
      'marked_word_not_in_the_sentence',
    ],
    [
      'a mark on another word of the sentence',
      (card: A1V9SiteCard) => {
        markWord(card).text_parts = ['Касирка ', 'біжить', ' довідатися, в чому справа.'];
      },
      'marked_word_not_in_the_sentence',
    ],
    [
      'a Tatoeba sentence credited to somebody else',
      (card: A1V9SiteCard) => {
        fromTatoeba(card).contributor = 'other';
      },
      'tatoeba_credit_missing',
    ],
    [
      'a Tatoeba sentence with the number of another one',
      (card: A1V9SiteCard) => {
        fromTatoeba(card);
        card.examples![0]!.passage.id = 1;
      },
      'tatoeba_credit_missing',
    ],
    [
      'a Tatoeba sentence without its contributor',
      (card: A1V9SiteCard) => {
        fromTatoeba(card).contributor = '';
        card.examples![0]!.attribution = 'Tatoeba, речення 6928296, , CC BY 2.0 FR';
      },
      'tatoeba_credit_missing',
    ],
    [
      'a Tatoeba sentence under another licence',
      (card: A1V9SiteCard) => {
        fromTatoeba(card).license = 'CC0';
        card.examples![0]!.attribution = 'Tatoeba, речення 6928296, deniko, CC0';
      },
      'tatoeba_credit_missing',
    ],
    [
      'a ULIF form with the stress of another row',
      (card: A1V9SiteCard) => {
        card.forms.tables[0]!.rows[0]!.cells[0]!.forms.push({ ...ulifForm, ulif_form_id: 1 });
      },
      'forms_source_missing',
    ],
    [
      'a name whose kind has no source',
      (card: A1V9SiteCard) => {
        makeName(card).source = '';
      },
      'name_kind_source_missing',
    ],
    [
      'a name whose note has no source',
      (card: A1V9SiteCard) => {
        makeName(card).note_source = '';
      },
      'name_note_source_missing',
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
        card.provenance.decision!.approved_by.family = card.provenance.decision!.picked_by.family;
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

describe('A1 v9 page of a spelling with several words (#15283)', () => {
  // Fixture: two approved words of one spelling. No two real cards of one spelling are finished yet.
  const make = (card_id: string, slug: string, pos_label: string, lesson: number) => {
    const card = structuredClone(loadA1V9SiteCards()[0]!);
    Object.assign(card, { card_id, slug, headword: slug, display_headword: slug, lesson });
    card.grammar.pos_label = pos_label;
    Object.assign(card.meaning!, { definition: `${slug}, ${pos_label}`, qualifier: '' });
    return card;
  };
  const control = loadA1V9SiteCards()[0]!;
  const cards = [
    make('wc_zcbh1yxrx2hd', 'так', 'частка', 2),
    make('wc_tdpr4c96sg4p', 'так', 'прислівник', 2),
    make('wc_medpnn5g4x38', 'та', 'сполучник', 20),
    make('wc_hqegd3tewbkh', 'той', 'займенник', 20),
    make('wc_qp5msqsb9fzq', 'друг', 'іменник', 38),
    control,
  ];
  const linked_forms = [
    { card_id: 'wc_r77bd1r6a8t2', slug: 'та', word: 'та', target_card_id: 'wc_hqegd3tewbkh' },
    { card_id: 'wc_026n2mjexcaz', slug: 'друга', word: 'друга', target_card_id: 'wc_qp5msqsb9fzq' },
  ];
  const doc = { schema: 'a1-v9-site-cards.v1', cards, linked_forms };

  const render = async (page: A1V9SpellingPage) => {
    const container = await AstroContainer.create({ astroConfig: { site: 'https://learn-ukrainian.github.io' } });
    const html = await container.renderToString(A1WordCardPage as never, {
      props: { page },
      request: new Request(`https://learn-ukrainian.github.io/lexicon/a1/${page.slug}/`),
    });
    return new (new Window().DOMParser)().parseFromString(html, 'text/html');
  };
  const pageOf = (slug: string, source: unknown = doc) =>
    a1V9StaticPaths(source).find((entry) => entry.params.slug === slug)!.props.page;

  test('one address shows both words, each under its own anchor and reachable from the top', async () => {
    expect(a1V9StaticPaths(doc).map((entry) => entry.params.slug)).toEqual(['бачити', 'друг', 'друга', 'та', 'так', 'той']);
    const dom = await render(pageOf('так'));
    for (const [id, definition] of [
      ['wc_tdpr4c96sg4p', 'так, прислівник'],
      ['wc_zcbh1yxrx2hd', 'так, частка'],
    ]) {
      const entry = dom.getElementById(`entry-${id}`)!;
      expect(entry.querySelector('[data-meaning-definition]')!.textContent!.trim()).toBe(definition);
      expect(entry.querySelector('[data-forms-section] table')).not.toBeNull();
      expect(dom.querySelector(`a[href="#entry-${id}"]`)).not.toBeNull();
    }
    expect(dom.querySelectorAll('h1')).toHaveLength(1);
    const ids = [...dom.querySelectorAll('[id]')].map((element) => element.id);
    expect(new Set(ids).size).toBe(ids.length);
  });

  test('a linked form leads to its card, beside another word or alone', async () => {
    const shared = await render(pageOf('та'));
    expect(shared.querySelectorAll('article[data-a1-word-card]')).toHaveLength(1);
    expect(shared.querySelector('a[href="/lexicon/a1/той/#entry-wc_hqegd3tewbkh"]')).not.toBeNull();
    const alone = await render(pageOf('друга'));
    expect(alone.querySelectorAll('article[data-a1-word-card]')).toHaveLength(0);
    expect(alone.querySelector('a[href="/lexicon/a1/друг/#entry-wc_qp5msqsb9fzq"]')).not.toBeNull();
  });

  test('a single card keeps its heading and gets its anchor', async () => {
    expect(pageOf('бачити')).toEqual(a1V9StaticPaths()[0]!.props.page);
    const dom = await render(pageOf('бачити'));
    expect(dom.querySelector('h1')!.textContent).toBe('ба́чити');
    expect(dom.getElementById(`entry-${control.card_id}`)).not.toBeNull();
  });

  test('the order of the document does not matter', () => {
    const reversed = { ...doc, cards: [...cards].reverse(), linked_forms: [...linked_forms].reverse() };
    expect(JSON.stringify(a1V9StaticPaths(reversed))).toBe(JSON.stringify(a1V9StaticPaths(doc)));
  });

  test.each([
    ['the same card twice', { ...doc, cards: [...cards, cards[0]] }, 'duplicate_card_id'],
    ['a linked form without its card', { ...doc, cards: [control] }, 'linked_form_target_missing'],
  ])('refuses %s', (_label, broken, code) => {
    expect(() => a1V9StaticPaths(broken)).toThrow(code);
  });
});

describe('idioms on a card (#14568)', () => {
  const source = { label: 'Словники України (УМІФ НАН України)', citation: '«Словники України online»' };
  const idiom = (n: number, marks: string[] = []) => ({
    variants: [
      { text: `ідіома ${n}`, entries: ['бачити#1'] },
      { text: `чужа ${n}`, entries: ['око#1'] },
      ...Array.from({ length: n === 2 ? 11 : 1 }, (_, v) => ({ text: `варіант ${n}-${v}`, entries: ['бачити#1'] })),
    ],
    articles: [{ note: 'зневажл.', senses: [{ number: null, note: '', text: `Значення ${n}.` }] }],
    marks,
    source: 'ulif',
  });
  const keys = Array.from({ length: 13 }, (_, n) => `k${n}`);
  const idiomsDoc = () => ({
    schema: 'a1-v9-site-idioms.v1',
    sources: { ulif: source },
    idioms: Object.fromEntries(keys.map((key, n) => [key, idiom(n, n === 1 ? ['лайл.'] : [])])),
  });
  const cardsDoc = (names: string[]) => {
    const card = structuredClone(loadA1V9SiteCards()[0]!);
    card.idioms = names.map((key) => ({ key, entry: 'бачити#1' }));
    return { schema: 'a1-v9-site-cards.v1', cards: [card] };
  };
  const render = async (names: string[]) => {
    const container = await AstroContainer.create({ astroConfig: { site: 'https://learn-ukrainian.github.io' } });
    const html = await container.renderToString(A1WordCardPage as never, {
      props: a1V9StaticPaths(cardsDoc(names), idiomsDoc())[0]!.props,
      request: new Request('https://learn-ukrainian.github.io/lexicon/a1/бачити/'),
    });
    return new (new Window().DOMParser)().parseFromString(html, 'text/html');
  };

  test('shows ten in the order of the card, no coarse one, and the number of all', async () => {
    const dom = await render(keys);
    const section = dom.querySelector('[data-idioms-section]')!;
    const shown = [...section.querySelectorAll('[data-idiom]')];
    expect(shown.map((item) => item.getAttribute('data-idiom'))).toEqual(keys.filter((key) => key !== 'k1').slice(0, 10));
    expect(section.querySelector('h2')!.textContent).toContain('(13)');
    for (const part of ['ідіома 0', 'зневажл.', 'Значення 0.', source.label]) expect(shown[0]!.textContent).toContain(part);
    expect(dom.querySelector('[data-sources-section]')!.textContent).toContain(source.citation);
  });

  test('prints the variants of this card in one entry, the first ten and their number', async () => {
    const [few, many] = [...(await render(['k0', 'k2'])).querySelectorAll('[data-idiom] .a1-word-card__definition')];
    expect(few!.querySelector('strong')!.textContent).toBe('ідіома 0; варіант 0-0');
    expect(few!.textContent).not.toContain('…');
    const shown = many!.querySelector('strong')!.textContent!.split('; ');
    expect(shown).toEqual(['ідіома 2', ...Array.from({ length: 9 }, (_, v) => `варіант 2-${v}`)]);
    expect(many!.textContent).toContain('… (12)');
  });

  test('a card without an idiom to show has no idioms section', async () => {
    for (const names of [[], ['k1']]) expect((await render(names)).querySelector('[data-idioms-section]')).toBeNull();
  });

  test.each([
    ['the idioms document', () => undefined, 'idioms_doc_missing'],
    ['the idiom', () => ({ ...idiomsDoc(), idioms: {} }), 'idiom_meaning_missing'],
    ['its meaning', () => ({ ...idiomsDoc(), idioms: { k0: { ...idiom(0), articles: [] } } }), 'idiom_meaning_missing'],
    ['a variant of its own', () => ({ ...idiomsDoc(), idioms: { k0: { ...idiom(0), variants: [] } } }), 'idiom_variant_missing'],
    ['its source', () => ({ ...idiomsDoc(), sources: {} }), 'idiom_source_missing'],
  ])('stops the build when a card names an idiom without %s', (_label, doc, code) => {
    // `null` stands for a missing file: `undefined` would select the default document.
    expect(() => a1V9StaticPaths(cardsDoc(['k0']), doc() ?? null)).toThrow(code);
  });
});
