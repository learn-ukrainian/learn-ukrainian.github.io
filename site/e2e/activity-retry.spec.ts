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

test('Astro shares a failed renderer across visible exercises and the quiz accepts a tap', async ({ page }) => {
  const renderer = /\/_astro\/client\.[^/]+\.js(?:\?|$)/;
  const requests: string[] = [];
  await page.route(renderer, (route) => {
    requests.push(route.request().url());
    return route.request().url().includes('?') ? route.continue() : route.abort('connectionreset');
  });
  await page.goto('/a1/lesson-01/');
  const exercises = page.locator('astro-island[component-url*="/Quiz."]');
  await exercises.evaluateAll(async (islands) => {
    for (const island of islands) {
      // A frame callback runs before paint. Scrolling again there can skip the
      // intersection which triggers Astro's client:visible hydration.
      const exercise = island.firstElementChild!;
      await new Promise<void>((resolve) => {
        const observer = new IntersectionObserver(([entry]) => {
          if (!entry.isIntersecting) return;
          observer.disconnect();
          resolve();
        });
        observer.observe(exercise);
        exercise.scrollIntoView({ block: 'center', behavior: 'instant' });
      });
    }
  });
  await expect(page.locator('astro-island[component-url*="/Quiz."][ssr]')).toHaveCount(0);
  const quiz = exercises.first();
  await quiz.locator('[data-activity="quiz-options"] button').first().click();
  await expect(quiz.locator('[data-activity="quiz-feedback"]')).toBeVisible();
  expect(requests.filter(url => url.includes('?'))).toHaveLength(1);
});
