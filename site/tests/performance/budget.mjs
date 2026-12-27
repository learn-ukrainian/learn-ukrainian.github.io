import { globSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { gzipSync } from 'node:zlib';

// The public sample from the first run, including both slow history pages.
// CI builds the A1 word card but does not publish the full static Atlas.
const samples = [
  '/', '/a1/', '/bio/', '/hist/', '/hist/era/hetmanate/',
  '/empty-reference/', '/etymology/', '/folk-stories/', '/lexicon/',
  '/missing-content/', '/practice/', '/privacy/', '/readings/', '/search/',
  '/sophia-names/', '/whats-new/', '/words-of-the-day/',
];

export function checkSize(file, limitKiB) {
  const size = gzipSync(readFileSync(file)).length;
  if (size > limitKiB * 1024) throw Error(`${file}: ${size} gzip bytes exceeds ${limitKiB} KiB`);
  return size;
}

export function sample(root) {
  const paths = new Set(samples);
  for (const path of paths) checkSize(join(root, path, 'index.html'), 32);
  // Size-check every lesson and illustration-heavy article. Also time the
  // heaviest document of each kind even when a new page takes that place.
  for (const [pattern, limit, pinned] of [
    ['a1/lesson-*/index.html', 64, ['/a1/lesson-01/']],
    ['bio/*/index.html', 96, ['/bio/bohdan-khmelnytskyi/']],
    ['hist/*/index.html', 96, ['/hist/konotop-1659/', '/hist/pereiaslav-1654/']],
    ['lexicon/a1/*/index.html', 32, []],
  ]) {
    const files = globSync(pattern, { cwd: root }).sort();
    if (!files.length) throw Error('Missing built pages: ' + pattern);
    const sizes = files.map(file => checkSize(join(root, file), limit));
    const largest = files[sizes.indexOf(Math.max(...sizes))];
    for (const path of pinned) paths.add(path);
    paths.add('/' + largest.slice(0, -'index.html'.length));
  }
  return [...paths];
}

export function checkTime(path, times) {
  if (times.length !== 5 || !times.every(t => Number.isFinite(t) && t > 0)) {
    throw Error(path + ': missing successful visits');
  }
  const median = times.toSorted((a, b) => a - b)[2];
  if (median >= 1000) throw Error(`${path}: ${median} ms, expected under 1000 ms`);
  return median;
}
