// Test-only Astro project. Nothing under src/pages imports this module. The real
// catalog has no environment variable, URL or build mode that can expose a draft.
import { execFileSync } from 'node:child_process';
import {
  cpSync,
  mkdirSync,
  mkdtempSync,
  readdirSync,
  readFileSync,
  symlinkSync,
  writeFileSync,
} from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

// Both reader fixtures build without astro.config.mjs, so mount the same static route here.
export function mountReaderCovers(root) {
  mkdirSync(join(root, 'src/pages/covers'));
  writeFileSync(
    join(root, 'src/pages/covers/[...story].webp.ts'),
    "export { getStaticPaths, GET } from '../../trail-post/entrance/cover';\n",
  );
}

export function buildFixture({ realTimeline = false } = {}) {
  const root = mkdtempSync(join(tmpdir(), 'trail-post-stories-'));
  symlinkSync(resolve('node_modules'), join(root, 'node_modules'), 'dir');
  for (const path of [
    'pages/bio',
    'pages/hist',
    'pages/whats-new',
    'data/bio/retired.mjs',
    'data/bio/series.json',
    'data/history/eras.json',
    'data/whats-new.json',
    realTimeline ? 'data/bio/entries' : 'data/bio/entries/danylo-romanovych',
    'data/arc-a1.json',
    'trail-post',
    'lib/a1-entry.ts',
    'lib/activity-retry.ts',
    'lib/public-tracks.ts',
    'lib/public-tracks.mjs',
    'lib/public-tracks-core.mjs',
    'lib/public-tracks-core.d.mts',
    'lib/i18n',
  ]) {
    cpSync(join('src', path), join(root, 'src', path), { recursive: true });
  }
  mountReaderCovers(root);
  const data = join(root, 'src/data/bio');
  const entriesDir = join(data, 'entries');
  const first = join(entriesDir, 'danylo-romanovych');
  const save = (path, value) => writeFileSync(path, JSON.stringify(value));
  const original = JSON.parse(readFileSync(join(first, 'entry.json'), 'utf8'));
  save(join(first, 'entry.json'), { ...original, published: true });
  if (realTimeline) {
    const seriesPath = join(data, 'series.json');
    const series = JSON.parse(readFileSync(seriesPath, 'utf8'));
    for (const slug of readdirSync(entriesDir).sort()) {
      const file = join(entriesDir, slug, 'entry.json');
      const entry = JSON.parse(readFileSync(file, 'utf8'));
      if (!entry.published && !series.order.includes(entry.person)) series.order.push(entry.person);
      save(file, { whats_new: original.whats_new, ...entry, published: true });
    }
    save(seriesPath, series);
    cpSync('src/data/bio/people.json', join(data, 'people.json'));
    cpSync('src/data/bio/timeline.json', join(data, 'timeline.json'));
  } else {
    addTestReaders(data, first, original, save);
  }
  for (const slug of readdirSync(entriesDir)) writeFixtureVersion(root, 'bio/' + slug);
  execFileSync(resolve('node_modules/.bin/astro'), ['build'], { cwd: root, stdio: 'pipe' });
  return root;
}

// The isolated builds publish drafts and invented readers. Only they get test editions.
export function writeFixtureVersion(root, page) {
  const directory = join(root, 'page-versions', page);
  mkdirSync(directory, { recursive: true });
  const record = {
    schema: 'page-versions.v1',
    page,
    selected: { version: '0.9', date: '2026-12-26', change: 'Test edition.', sha256: '0'.repeat(64) },
    kept: [],
  };
  writeFileSync(join(directory, 'index.json'), JSON.stringify(record));
}

function addTestReaders(data, first, original, save) {
  const second = join(data, 'entries/fixture');
  mkdirSync(second);
  // Use the supplied licensed photographs, with their credits. All story data
  // below are test labels, not claims about a second historical person.
  const [opening, picture] = original.pictures;
  for (const { file } of [opening, picture]) {
    for (const suffix of ['.webp', '@2x.webp'])
      cpSync(join(first, file + suffix), join(second, file + suffix));
  }
  const paragraph = (n, label) => ({
    n,
    text: [label, { word: 0, label: 'слова' }],
    evidence: '<strong>Evidence ' + n + '</strong>',
  });
  const relative = (name) => ({ name, note: '<p>' + name + '</p>' });
  save(join(second, 'entry.json'), {
    published: true,
    person: 900,
    whats_new: { ...original.whats_new, en_title: 'Test reader' },
    title: 'Test reader',
    role: 'Fixture',
    period: 'II',
    era: 'pine',
    duration: '2 parts',
    opening,
    chapters: [
      { number: 'I', title: 'First part', paragraphs: [paragraph(7, 'First ')] },
      { number: 'II', title: 'Last part', paragraphs: [paragraph(23, 'Other ')] },
    ],
    maps: [
      '<svg class="geo" viewBox="0 0 360 292" aria-hidden="true"><g data-place="42"><circle class="pin" cx="70" cy="85" r="4"/><text x="80" y="85">A</text></g><g data-place="53"><circle class="pin" cx="210" cy="150" r="4"/><text x="220" y="150">B</text></g></svg>',
    ],
    stops: [
      { paragraph: 7, pin: 42, town: 'A', date: 'I', map: 0, approx: false },
      { paragraph: 23, pin: 53, town: 'B', date: 'II', map: 0, approx: true },
    ],
    glossary: [{ word: 'Test term', meaning: 'Test meaning', source: 'Test source' }],
    years: [{ paragraph: 23, date: 'II', event: 'A turning point', link: 'Last part' }],
    family: {
      before: [relative('Before')],
      beside: [{ name: 'Test reader', note: '' }],
      after: [relative('After')],
    },
    world: ['World event'],
    witness: ['<p>First-hand account</p>'],
    unknown: '<p>Open question</p>',
    sourceIntro: 'Test references',
    sources: [
      { id: 'ev1', title: 'Evidence', body: [] },
      { id: 'credit', title: 'Credits', body: [] },
    ],
    pictures: [picture],
    visit: ['<p>Visit</p>'],
    media: ['<p>Recording</p>'],
    sentence: ['Keep this sentence.'],
    attribution: 'Attribution',
    exercises: [
      '<section><h2>Exercise</h2><button data-reveal aria-expanded="false" aria-controls="extra">Reveal</button><p id="extra">Answer</p></section>',
    ],
  });
  const seriesPath = join(data, 'series.json');
  const series = JSON.parse(readFileSync(seriesPath, 'utf8'));
  save(seriesPath, { ...series, order: [10, 55, 900] });
  const title = JSON.parse(readFileSync('src/data/bio/people.json', 'utf8')).find(
    (p) => p.n === 55,
  ).name;
  const middle = join(data, 'entries/middle');
  cpSync(second, middle, { recursive: true });
  const fixture = JSON.parse(readFileSync(join(second, 'entry.json'), 'utf8'));
  save(join(middle, 'entry.json'), { ...fixture, person: 55, title });
  save(join(data, 'people.json'), [
    { n: 10, name: original.title },
    { n: 55, name: title },
    { n: 900, name: 'Test reader' },
    { n: 980, name: 'Future reader' },
  ]);
  save(join(data, 'timeline.json'), {
    dates: [10, 55, 900, 980].map((n) => ({
      n,
      years: 'Test ' + (1000 + n),
      source: 'https://example.org/' + n,
      checked: true,
      stage: n === 10 ? 'danylo' : 'banned-word',
    })),
  });
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  console.log(join(buildFixture({ realTimeline: true }), 'dist'));
}
