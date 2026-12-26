// Regression checks for incorrect spoken dates, night counts, and answers left visible after a change.
// Run with the site's installed dependencies and the project's hardened Chrome launcher.
import assert from 'node:assert/strict';
import { log } from 'node:console';
import { createRequire } from 'node:module';
import { URL } from 'node:url';
import { launchHardenedChromium } from '../../../../site/e2e/support/hardened-browser.mjs';

const requireSite = createRequire(new URL('../../../../site/package.json', import.meta.url));
const { AxeBuilder } = requireSite('@axe-core/playwright');
const demo = new URL('./index.html', import.meta.url);
const browser = await launchHardenedChromium();
try {
  for (const [width, height] of [[320, 640], [390, 844], [1280, 800]]) {
    const phone = width < 500;
    const page = await browser.newPage({ viewport: { width, height }, isMobile: phone, hasTouch: phone });
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    page.on('request', request => { if (/^https?:/.test(request.url())) errors.push('Unexpected network request'); });
    await page.goto(demo.href);
    const press = async control => phone ? control.tap() : control.press('Enter');
    const visible = () => page.locator('.answer:visible').allTextContents();
    const choose = (id, value) => page.locator('#' + id).selectOption(String(value));
    const fit = async () => assert.ok(
      await page.locator('html').evaluate(root => root.scrollWidth <= root.clientWidth), 'horizontal overflow',
    );
    const checkAccessibility = async () => {
      const { violations } = await new AxeBuilder({ page }).analyze();
      assert.deepEqual(violations.map(v => [v.id, v.nodes.map(node => node.target)]), []);
    };

    // The three pairs are in the A2 hotel dialogue, short questions and worked example.
    await fit();
    await checkAccessibility();
    assert.deepEqual(await visible(), ['З п’ятого березня.', 'До десятого березня.', 'П’ять ночей.']);
    await press(page.locator('#another'));
    assert.deepEqual(await visible(), ['З третього червня.', 'До одинадцятого червня.', 'Вісім ночей.']);
    await press(page.locator('#another'));
    assert.deepEqual(await visible(), ['З двадцять першого липня.', 'До двадцять четвертого липня.', 'Три ночі.']);

    // Rehearsal must hide the month name, answers and hints until each individual reveal.
    await press(page.locator('#practice'));
    const hidden = async () => {
      assert.deepEqual(await visible(), []);
      assert.equal(await page.locator('.note:visible').count(), 0);
      assert.equal(await page.locator('.show:visible').count(), 3);
      assert.equal(await page.locator('#change').isVisible(), false);
    };
    await hidden();
    assert.equal(await page.locator('#month option:checked').textContent(), '07');
    await press(page.locator('.show').first());
    assert.deepEqual(await visible(), ['З двадцять першого липня.']);
    await press(page.locator('#plus'));
    await hidden();
    for (const button of await page.locator('.show').all()) await press(button);
    assert.deepEqual(await visible(), ['З двадцять першого липня.', 'До двадцять п’ятого липня.', 'Чотири ночі.']);
    await press(page.locator('#change'));
    await hidden();
    for (const button of await page.locator('.show').all()) await press(button);
    assert.deepEqual(await visible(), ['З двадцять першого липня.', 'До двадцять шостого липня.', 'П’ять ночей.']);
    await press(page.locator('#model'));
    assert.equal(await page.locator('#month option:checked').textContent(), 'липня');

    // Leap year, shorter month, year boundary and the 11–14 exception.
    await choose('day', 31);
    await choose('year', 2028);
    await choose('month', 2);
    await choose('nights', 1);
    assert.equal(await page.locator('#minus').isDisabled(), true);
    assert.deepEqual(await visible(), ['З двадцять дев’ятого лютого.', 'До першого березня.', 'Одна ніч.']);
    await choose('year', 2027);
    assert.equal(await page.locator('#from').textContent(), '28.02.2027');
    assert.equal(await page.locator('#until').textContent(), '01.03.2027');
    await choose('month', 12);
    await choose('day', 31);
    await choose('nights', 12);
    assert.equal(await page.locator('#until').textContent(), '12.01.2028');
    assert.deepEqual(await visible(), ['З тридцять першого грудня.', 'До дванадцятого січня.', 'Дванадцять ночей.']);
    await fit();
    await choose('month', 11);
    assert.equal(await page.locator('#day').inputValue(), '30');
    for (const [n, ending] of [[2, 'ночі'], [11, 'ночей'], [13, 'ночей'], [14, 'ночей'], [20, 'ночей'],
      [21, 'ніч'], [22, 'ночі'], [24, 'ночі'], [25, 'ночей'], [31, 'ніч']]) {
      await choose('nights', n);
      assert.equal(await page.locator('article').last().locator('strong').innerText(), ending, String(n));
    }
    assert.equal(await page.locator('#plus').isDisabled(), true);
    await choose('day', 16);
    assert.equal((await visible())[0], 'Із шістнадцятого листопада.');
    await press(page.locator('#practice'));
    for (const button of await page.locator('.show').all()) await press(button);
    await press(page.locator('#change'));
    assert.equal(await page.locator('#nights').inputValue(), '30');
    await hidden();
    await press(page.locator('#minus'));
    assert.equal(await page.locator('#nights').inputValue(), '29');
    await press(page.locator('#another'));
    await hidden();
    await fit();
    await checkAccessibility();
    assert.deepEqual(errors, []);
    log(width + '×' + height, phone ? 'touch' : 'keyboard', 'PASS · replies, changes, rollovers, limits, fit, axe, offline');
    await page.context().close();
  }
} finally {
  await browser.close();
}
