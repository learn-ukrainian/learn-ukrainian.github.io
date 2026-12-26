// @vitest-environment node
import { execFileSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, rmSync, symlinkSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { expect, it } from 'vitest';
import { launchHardenedChromium } from '../../e2e/support/hardened-browser.mjs';
import { createGhPages404Server } from '../../scripts/serve-gh-pages-404.mjs';

const site = resolve(__dirname, '../..');

// Build the generator's current output, even before the published lessons are regenerated.
// A React-only render misses the static HTML Astro passes to islands as children.
function buildLesson(root: string) {
  const exercise = execFileSync(process.env.PYTHON || join(site, '../.venv/bin/python'), ['-c', `
from scripts.yaml_activities import ActivityParser, MarkTheWordsActivity
activity = MarkTheWordsActivity(title="Test", text="One two.", answers=["One"])
print(ActivityParser().to_mdx([activity]))
`], { cwd: resolve(site, '..'), encoding: 'utf8' });

  mkdirSync(join(root, 'src/pages'), { recursive: true });
  symlinkSync(join(site, 'node_modules'), join(root, 'node_modules'), 'dir');
  symlinkSync(join(site, 'src/components'), join(root, 'src/components'), 'dir');
  writeFileSync(join(root, 'astro.config.mjs'), `
    import mdx from '@astrojs/mdx';
    import react from '@astrojs/react';
    export default { integrations: [mdx(), react()] };
  `);
  writeFileSync(join(root, 'src/pages/index.mdx'), `
import MarkTheWords, { MarkTheWordsActivity } from '../components/MarkTheWords';

${exercise}
`);
  execFileSync(join(site, 'node_modules/.bin/astro'), ['build'], { cwd: root });
  writeFileSync(join(root, 'dist/404.html'), 'Not found');
}

it('keeps generated words tappable across the Astro island boundary and scores in Ukrainian', async () => {
  const root = mkdtempSync(join(tmpdir(), 'mark-the-words-'));
  try {
    buildLesson(root);
    const app = createGhPages404Server({ root: join(root, 'dist'), host: '127.0.0.1', port: 0 });
    await app.listen();
    try {
      const address = app.server.address();
      if (!address || typeof address === 'string') throw new Error('Missing local preview port');
      const browser = await launchHardenedChromium();
      try {
        const page = await browser.newPage({ hasTouch: true, locale: 'en-US' });
        await page.goto(`http://127.0.0.1:${address.port}/`);
        const word = page.getByRole('button', { name: 'One', exact: true });
        await word.tap();
        expect(await word.getAttribute('aria-pressed')).toBe('true');
        await page.getByRole('button', { name: 'Перевірити' }).tap();
        await page.getByText(/Чудово/).waitFor();
        await page.getByRole('button', { name: 'Спробувати знову' }).tap();
        expect(await word.getAttribute('aria-pressed')).toBe('false');
      } finally {
        await browser.close();
      }
    } finally {
      await app.close();
    }
  } finally {
    rmSync(root, { recursive: true });
  }
}, 60_000);
