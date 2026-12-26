import { expect, test } from './support/hardened-browser.mjs';

test('a refused reader module leaves the exercise tappable without reloading the page', async ({ page }) => {
  const reader = /\/_astro\/StoryReader\.[^/]+\.js(?:\?|$)/;
  const requests: string[] = [];
  await page.route(reader, (route) => {
    requests.push(route.request().url());
    return requests.length === 1 ? route.abort('connectionreset') : route.continue();
  });

  await page.goto('/bio/nestor/');
  await expect.poll(() => requests.length).toBe(2);
  expect(requests[1]).not.toBe(requests[0]);
  const card = page.locator('#practice .card').first();
  await page.locator('#practice > summary').click();
  await card.click();
  await expect(card).toHaveAttribute('aria-expanded', 'true');
  const answer = await card.getAttribute('aria-controls');
  await expect(page.locator('#' + answer)).toBeVisible();
  expect(requests).toHaveLength(2);
});
