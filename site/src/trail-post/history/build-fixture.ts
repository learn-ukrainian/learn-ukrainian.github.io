// Test-only build of the history section. The real pages have no environment
// variable, URL or build mode that shows a lesson before its publication.
//   node src/trail-post/history/build-fixture.ts [lessons folder]
import { mountReaderCovers, writeFixtureVersion } from '../bio/build-fixture.mjs';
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

export function buildFixture(lessons = 'src/data/history/lessons') {
  const root = mkdtempSync(join(tmpdir(), 'trail-post-history-'));
  symlinkSync(resolve('node_modules'), join(root, 'node_modules'), 'dir');
  for (const path of [
    'pages/hist',
    'trail-post',
    'data/bio',
    'data/history/eras.json',
    'lib/a1-entry.ts',
    'lib/activity-retry.ts',
    'data/arc-a1.json',
    'lib/public-tracks.ts',
    'lib/public-tracks.mjs',
    'lib/public-tracks-core.mjs',
    'lib/public-tracks-core.d.mts',
    'lib/i18n',
  ])
    cpSync(join('src', path), join(root, 'src', path), { recursive: true });
  mountReaderCovers(root);
  const target = join(root, 'src/data/history/lessons');
  mkdirSync(target, { recursive: true });
  cpSync(lessons, target, { recursive: true });
  for (const slug of readdirSync(target)) {
    writeFixtureVersion(root, 'hist/' + slug);
    const file = join(target, slug, 'lesson.json');
    const lesson = JSON.parse(readFileSync(file, 'utf8'));
    const whats_new = {
      published: '2026-12-23T00:00:00Z',
      en_title: 'Test',
      uk: 'Перевірка',
      en: 'Test',
    };
    writeFileSync(file, JSON.stringify({ whats_new, ...lesson, published: true }));
  }
  execFileSync(resolve('node_modules/.bin/astro'), ['build'], { cwd: root, stdio: 'pipe' });
  return root;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href)
  console.log(join(buildFixture(process.argv[2]), 'dist'));
