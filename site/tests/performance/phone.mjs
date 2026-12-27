import console from 'node:console';
import { clearTimeout, setTimeout } from 'node:timers';
import { URL } from 'node:url';
import { launchHardenedChromium } from '../../e2e/support/hardened-browser.mjs';
import { preview } from 'vite';

import { checkTime, sample } from './budget.mjs';
import { resolve } from 'node:path';

const menu = 'details:is(.tp-menu,.lu-mobile-menu,.site-menu)';
const visits = 5;

async function visit(browser, origin, path) {
  const context = await browser.newContext({
    viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true,
    deviceScaleFactor: 1, colorScheme: 'light', serviceWorkers: 'block',
  });
  try {
    const page = await context.newPage();
    // Playwright's default timeout excludes page.evaluate. A stuck image decode must fail the visit.
    const deadline = setTimeout(() => page.close().catch(() => {}), 12_000);
    page.once('close', () => clearTimeout(deadline));
    page.setDefaultTimeout(10_000);
    const cdp = await context.newCDPSession(page);
    await cdp.send('Network.enable');
    await cdp.send('Network.setCacheDisabled', { cacheDisabled: true });
    await cdp.send('Network.emulateNetworkConditions', {
      offline: false, latency: 60, downloadThroughput: 1_125_000, uploadThroughput: 1_125_000,
      connectionType: 'cellular4g',
    });
    await cdp.send('Emulation.setCPUThrottlingRate', { rate: 4 });
    const response = await page.goto(origin + path, { waitUntil: 'commit' });
    if (!response.ok() || decodeURI(new URL(response.url()).pathname) !== decodeURI(path)) throw Error(path + ' HTTP ' + response.status());
    const start = response.request().timing().startTime;
    // The etymology notice navigates to the Atlas. Include both navigations.
    if (path === '/etymology/') await page.waitForURL(origin + '/lexicon/', { waitUntil: 'commit' });
    const point = await page.evaluate(async (menu) => {
      const { document, MutationObserver, performance, requestAnimationFrame } = globalThis;
      const visible = (el) => {
        if (!el.checkVisibility({ contentVisibilityAuto: true, visibilityProperty: true, opacityProperty: true })) return false;
        const r = el.getBoundingClientRect();
        return r.width && r.height && r.bottom > 0 && r.top < globalThis.innerHeight && r.right > 0 && r.left < globalThis.innerWidth;
      };
      const frame = () => new Promise(requestAnimationFrame);
      let button;
      while (!performance.getEntriesByName('first-contentful-paint').length ||
             ![...document.querySelectorAll('main h1,main h2,main p')].some(el => visible(el) && el.innerText.trim()) ||
             !(button = [...document.querySelectorAll(menu + ' > summary')].find(visible))) {
        if (performance.now() > 5000) throw Error('Missing visible text or mobile menu');
        await frame();
      }
      await Promise.all([...document.images].filter(visible).map(img => img.decode()));
      await frame();
      const box = button.getBoundingClientRect();
      const details = button.parentElement;
      if (details.open) throw Error('Menu already open');
      const opened = new MutationObserver(() => {
        if (details.open) {
          performance.mark('menu-open');
          opened.disconnect();
        }
      });
      opened.observe(details, { attributes: true, attributeFilter: ['open'] });
      return [box.x + box.width / 2, box.y + box.height / 2];
    }, menu);
    await page.touchscreen.tap(...point);
    await page.waitForSelector(menu + '[open] a');
    return await page.evaluate(start => Math.round(globalThis.performance.timeOrigin - start +
      globalThis.performance.getEntriesByName('menu-open')[0].startTime), start);
  } finally {
    await context.close();
  }
}

export async function check(root, paths) {
  const server = await preview({
    configFile: false, appType: 'mpa', build: { outDir: root },
    preview: { host: '127.0.0.1', port: 0 },
  });
  try {
    const browser = await launchHardenedChromium();
    try {
      const origin = 'http://127.0.0.1:' + server.httpServer.address().port;
      const times = new Map(paths.map(path => [path, []]));
      for (let pass = 0; pass < visits; pass++) {
        for (const [path, row] of times) row.push(await visit(browser, origin, path));
      }
      for (const [path, row] of times) console.log(path, row);
      for (const [path, row] of times) checkTime(path, row);
    } finally { await browser.close(); }
  } finally { await server.close(); }
}

if (import.meta.main) {
  const root = resolve('dist');
  await check(root, sample(root));
}
