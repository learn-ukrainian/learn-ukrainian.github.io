// @vitest-environment node
import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { afterAll, expect, test, vi } from 'vitest';
import { experimental_AstroContainer as AstroContainer } from 'astro/container';
import { Window } from 'happy-dom';
import Home from '../../src/pages/index.astro';
import { CHROME_STRINGS } from '../../src/lib/i18n/chrome';

// Fixture-own A1 publication state so live arc changes cannot make this suite drift.
vi.mock('../../src/data/arc-a1.json', async () => ({
  default: (await import('../fixtures/arc-a1/unpublished.json')).default,
}));

const windows: Window[] = [];

function parseHtml(html: string) {
  const window = new Window();
  windows.push(window);
  window.document.write(html);
  return window.document;
}

afterAll(async () => {
  await Promise.all(windows.map((window) => window.happyDOM.abort()));
});

test('main page links /bio/ and every published biography while excluding unpublished drafts (defect class: home_biographies_block_missing_landing_or_published_life_links)', async () => {
  const container = await AstroContainer.create();
  const doc = parseHtml(await container.renderToString(Home as any));

  const section = doc.querySelector('.home-biographies');
  expect(section, 'main page missing .home-biographies section').not.toBeNull();

  const heading = section!.querySelector('h2');
  expect(heading?.querySelector('[data-loc="en"]')?.textContent).toBe(
    CHROME_STRINGS.en['level.bio.name'],
  );
  expect(heading?.querySelector('[data-loc="uk"]')?.textContent).toBe(
    CHROME_STRINGS.uk['level.bio.name'],
  );

  const landingLink = section!.querySelector('a[href="/bio/"]');
  expect(landingLink, 'biographies section missing link to /bio/').not.toBeNull();
  expect(landingLink!.querySelector('[data-loc="en"]')?.textContent?.trim()).toBeTruthy();
  expect(landingLink!.querySelector('[data-loc="uk"]')?.textContent?.trim()).toBeTruthy();

  const allHomeHrefs = [...doc.querySelectorAll('a[href]')].map(
    (link) => link.getAttribute('href') ?? '',
  );
  const cardLinks = [...section!.querySelectorAll('.home-bio-card')];
  const cardByHref = new Map(cardLinks.map((link) => [link.getAttribute('href') ?? '', link]));

  const publishedSlugs: string[] = [];
  for (const slug of readdirSync('src/data/bio/entries').sort()) {
    const entry = JSON.parse(
      readFileSync(join('src/data/bio/entries', slug, 'entry.json'), 'utf8'),
    ) as { published: boolean; title: string };
    const href = `/bio/${slug}/`;
    if (entry.published) {
      publishedSlugs.push(slug);
      const card = cardByHref.get(href);
      expect(card, `main page biographies section missing published entry ${href}`).toBeDefined();
      expect(card!.querySelector('h3')?.textContent?.trim()).toBe(entry.title);
    } else {
      expect(allHomeHrefs, `main page leaked unpublished entry ${href}`).not.toContain(href);
    }
  }
  expect(publishedSlugs).toContain('danylo-romanovych');
  expect(publishedSlugs).toContain('vasyl-stus');
  expect(cardLinks).toHaveLength(publishedSlugs.length);
});

test('main page biographies block tracks the published catalog dynamically without hardcoding or leaking drafts (defect class: home_biographies_block_hardcoded_or_leaks_unpublished_life)', async () => {
  const sampleEntries = [
    {
      person: 10,
      slug: 'danylo-romanovych',
      title: 'Данило Романович',
      role: 'Король Русі',
      period: '1201–1264',
      duration: '9 частин',
    },
    {
      person: 55,
      slug: 'hryhorii-skovoroda',
      title: 'Григорій Сковорода',
      role: 'Філософ',
      period: '1722–1794',
      duration: '10 частин',
    },
  ];

  vi.resetModules();
  vi.doMock('../../src/trail-post/bio/catalog', () => ({
    catalog: () => ({ entries: sampleEntries, periods: [] }),
  }));
  try {
    const { default: MockedHome } = await import('../../src/pages/index.astro');
    const container = await AstroContainer.create();
    const doc = parseHtml(await container.renderToString(MockedHome as any));
    const section = doc.querySelector('.home-biographies');
    expect(section).not.toBeNull();
    expect(section!.querySelector('a[href="/bio/"]')).not.toBeNull();
    const hrefs = [...section!.querySelectorAll('.home-bio-card')].map((a) =>
      a.getAttribute('href'),
    );
    expect(hrefs).toEqual(['/bio/danylo-romanovych/', '/bio/hryhorii-skovoroda/']);
    expect(doc.body.innerHTML).not.toContain('/bio/vasyl-stus/');
  } finally {
    vi.doUnmock('../../src/trail-post/bio/catalog');
    vi.resetModules();
  }

  vi.doMock('../../src/trail-post/bio/catalog', () => ({
    catalog: () => ({ entries: [], periods: [] }),
  }));
  try {
    const { default: EmptyBioHome } = await import('../../src/pages/index.astro');
    const container = await AstroContainer.create();
    const doc = parseHtml(await container.renderToString(EmptyBioHome as any));
    expect(doc.querySelector('.home-biographies')).toBeNull();
    expect(doc.querySelectorAll('a[href^="/bio/"]')).toHaveLength(1);
    expect(doc.querySelector('a[href="/bio/"]')).not.toBeNull();
  } finally {
    vi.doUnmock('../../src/trail-post/bio/catalog');
    vi.resetModules();
  }
});
