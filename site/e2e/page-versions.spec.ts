import { readFileSync } from 'node:fs';
import { test, expect } from './support/hardened-browser.mjs';

for (const path of ['bio/danylo-romanovych', 'hist/baturyn-1708', 'a1/lesson-01']) {
  for (const width of [390, 1280]) {
    test(`${path} at ${width}px shows the selected edition without clipping or proof details`, async ({ page }) => {
      await page.setViewportSize({ width, height: 844 });
      await page.goto(`/${path}/`);
      const line = page.locator('footer [data-page-version]');
      await expect(line).toBeVisible();
      const { selected } = JSON.parse(readFileSync(`page-versions/${path}/index.json`, 'utf8'));
      const label = path.startsWith('a1/') ? 'Version' : 'Версія';
      await expect(line).toHaveText(`${label} ${selected.version} · ${selected.date} · ${selected.change}`);
      await page.evaluate(() => document.fonts.ready);
      await line.scrollIntoViewIfNeeded();
      await expect(line).toBeInViewport({ ratio: 1 });
      expect(await line.evaluate(el => el.scrollWidth <= el.clientWidth)).toBe(true);
    });
  }
}
