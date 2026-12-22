// @vitest-environment node
import { readFileSync } from 'node:fs';
import { experimental_AstroContainer as AstroContainer } from 'astro/container';
import { expect, test } from 'vitest';
import index from '../../src/data/sophia-names/index.json';
import Page from '../../src/pages/sophia-names/index.astro';
import TrailPostShell from '../../src/trail-post/shell/TrailPostShell.astro';
import {
  dates, inscriptions, isUnsure, languageTag, nearby, normalize, order, spellings, wallWord, type Names, type Records,
} from '../../src/pages/sophia-names/_names';

const names = index.names as Names;
const records = index.records as unknown as Records;
const known = spellings(names);

// The policy every Trail Post page had before this page could add origins.
const SHARED_POLICY =
  "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' https://learn-ukrainian.goatcounter.com; font-src 'self'; connect-src 'self' https://learn-ukrainian.goatcounter.com; object-src 'none'; base-uri 'self';";
const policyTag = (policy: string) => `<meta http-equiv="Content-Security-Policy" content="${policy}">`;

test('defect class: a visitor name in another alphabet, case or apostrophe finds nothing', () => {
  for (const [typed, name] of [
    ['John', 'Іван'], [' олена ', 'Олена'], ['Іва́н', 'Іван'], ['Дем’ян', "Дем'ян"], ['Ганна', 'Анна (Ганна)'],
    ['Oksana', 'Ксенія (Оксана)'], ['MARK', 'Марко'],
  ]) {
    expect(known.get(normalize(typed)), typed).toBe(name);
  }
  expect(nearby('Зенон', known)).toContain('Захар');
});

test('defect class: a saint is shown as a visitor', () => {
  // Captions and prayers to saints that an earlier index listed as people.
  for (const id of [179, 181, 183, 501, 730, 1095, 2067, 2068, 2811, 3208, 4076, 4187, 4251]) {
    expect(records, String(id)).not.toHaveProperty(String(id));
  }
  // Records that name both a saint and a person keep only the person.
  expect(names['Микола'].ids).not.toContain(4181);
  expect(names['Петро'].ids).toContain(4181);
  expect(names['Іван'].ids).not.toContain(2183);
  expect(names['Йона'].ids).toContain(2183);
});

test('defect class: portal texts or image addresses leak into the repository', () => {
  for (const [id, facts] of Object.entries(records)) {
    expect(facts, id).toHaveLength(4);
    expect(facts[2], id).toMatch(/^[\w.-]+$/);
    expect(facts[2] in index.panels, id).toBe(true);
  }
  expect(Object.keys(index).sort()).toEqual(['names', 'panels', 'records', 'total']);
  expect(JSON.stringify(index)).not.toMatch(/https?:|<p>|Господи/);
});

test('defect class: the dative box appears on a record that does not belong to the name', () => {
  for (const [name, entry] of Object.entries(names)) {
    for (const id of entry.ids) expect(records, name).toHaveProperty(String(id));
    if (!entry.dative) continue;
    expect(entry.dative, name).toMatch(/[оеє]ві$/);
    expect(entry.ids, name).toEqual(expect.arrayContaining(entry.ending!));
    expect(entry.ending, name).toContain(order(entry, records)[0]);
  }
});

test('defect class: editors’ brackets hide the name or its ending on the wall', () => {
  expect(wallWord('Г(оспод)и помози рабоу своемоу Ма[рк]ови, грѣшномоу')).toBe('Маркови');
  expect(wallWord('Г(оспод)и помоzи рабоу своємоу Пєтро/в/ви')).toBe('Пєтровви');
  expect(wallWord('Марко')).toBe('');
});

test('defect class: counts, dates and doubtful readings are misreported', () => {
  expect([1, 2, 5, 11, 21, 138].map(inscriptions)).toEqual([
    '1 напис', '2 написи', '5 написів', '11 написів', '21 напис', '138 написів',
  ]);
  expect([dates([1019, 1019, '', 0]), dates([1175, 1315, '', 0]), dates([1025, null, '', 0])]).toEqual([
    '1019', '1175–1315', 'від 1025',
  ]);
  expect(['Валентин (?)', 'Станіслав/Стефан', 'Марко'].map(isUnsure)).toEqual([true, true, false]);
  expect([languageTag('https://iso639-3.sil.org/code/chu'), languageTag(null)]).toEqual(['cu', 'und']);
});

test('defect class: portal origins widen the policy of other pages, or this page cannot reach the portal', async () => {
  const container = await AstroContainer.create();
  const other = await container.renderToString(TrailPostShell, {
    props: { title: 'Життєписи', section: { name: 'Життєписи', href: '/bio/' } },
  });
  expect(other).toContain(policyTag(SHARED_POLICY));
  const page = await container.renderToString(Page);
  expect(page).toContain(
    policyTag(
      SHARED_POLICY.replace(/(img-src [^;]+)/, '$1 https://img.dh.gu.se https://data.dh.gu.se').replace(
        /(connect-src [^;]+)/, '$1 https://saintsophia.dh.gu.se',
      ),
    ),
  );
  expect(page).toContain('<meta name="robots" content="noindex">');
});

test('defect class: the hidden page is listed in the sitemap', () => {
  expect(readFileSync('astro.config.mjs', 'utf8')).toContain("pathname !== '/sophia-names/'");
});
