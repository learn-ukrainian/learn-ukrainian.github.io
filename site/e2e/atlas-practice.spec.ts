import type { Page } from '@playwright/test';
import type { PracticeSessionSnapshot } from '../src/lib/lexicon/srs';
import { expect, test } from './support/hardened-browser.mjs';

function trackConsoleErrors(page: Page): string[] {
  const errors: string[] = [];
  page.on('console', (message) => {
    if (message.type() === 'error') errors.push(message.text());
  });
  page.on('pageerror', (error) => {
    errors.push(error.message);
  });
  return errors;
}

/**
 * Drive sync + deck filter live in the Settings drawer (`practice-settings-drawer`,
 * opened by the visible `practice-settings-toggle`); its `practice-secondary-tools`
 * `<details>` is only visible and interactive while the drawer is open. Deck chips and
 * the "Manage Decks" action live inside it — open it before touching either.
 * Idempotent: a caller can invoke it repeatedly within one test.
 */
async function openSecondaryTools(page: Page): Promise<void> {
  const drawer = page.getByTestId('practice-settings-drawer');
  if (!(await drawer.isVisible())) {
    await page.getByTestId('practice-settings-toggle').click();
  }
  await expect(drawer).toBeVisible();
  await expect(drawer).not.toHaveAttribute('inert');
  await expect(page.getByTestId('practice-secondary-tools')).toHaveAttribute('open', '');
}

/** Pick a deck chip inside the Settings drawer, then close it so its backdrop stops intercepting the dashboard. */
async function selectDeckInSettings(page: Page, name: RegExp): Promise<void> {
  await openSecondaryTools(page);
  await page.getByTestId('practice-secondary-tools').getByRole('button', { name }).click();
  await page.getByTestId('settings-drawer-close').click();
  await expect(page.getByTestId('practice-settings-drawer')).toBeHidden();
}

test('browse supports category, letter, and in-letter filter entry points without dumping all cards', async ({ page }) => {
  await page.goto('/lexicon/browse/');

  const cards = page.locator('.atlas-index-item');
  await expect(cards).toHaveCount(0);
  await expect(page.getByText(/Оберіть літеру алфавіту/)).toBeVisible();

  const search = page.locator('[data-index-search]');
  await expect(search).toBeDisabled();

  await page.locator('[data-chip="avoid"]').click();
  await expect.poll(() => cards.count()).toBeGreaterThanOrEqual(1);
  expect(new URL(page.url()).searchParams.get('cls')).toBe('avoid');
  await expect(page.getByRole('heading', { name: 'уникати' })).toBeVisible();
  await expect(search).toBeEnabled();

  await page.locator('[data-chip="avoid"]').click();
  await expect.poll(() => new URL(page.url()).searchParams.has('cls')).toBe(false);
  await page.locator('[data-letter="О"]').click();
  await expect.poll(() => cards.count()).toBeGreaterThanOrEqual(1);
  await expect(page.getByRole('heading', { name: 'О', exact: true })).toBeVisible();
  expect(new URL(page.url()).searchParams.get('letter')).toBe('О');
  await expect(search).toBeEnabled();
  await search.fill('офіс');
  await expect(page.locator('.atlas-index-link', { hasText: 'офіс' })).toBeVisible();
  expect(new URL(page.url()).searchParams.get('q')).toBe('офіс');

  await search.fill('');
  await expect.poll(() => new URL(page.url()).searchParams.has('q')).toBe(false);
  await page.locator('[data-letter="Д"]').click();
  await expect.poll(() => cards.count()).toBeGreaterThanOrEqual(1);
  await expect(page.getByRole('heading', { name: 'Д', exact: true })).toBeVisible();
  expect(new URL(page.url()).searchParams.get('letter')).toBe('Д');
});

async function expectPlayableMixed(page: Page, level: string) {
  await expect(page.getByTestId('practice-session-progress')).toHaveText('0/8');
  const stage = page.locator('.lexicon-practice-stage');
  await expect(stage.locator('button:enabled:not(.practice-report button), input:enabled').first()).toBeVisible();
  await expect(stage.locator('.practice-empty-state, .lexicon-cloze-wrapper')).toHaveCount(0);
  expect(await readMixedSessionSnapshot(page)).toMatchObject({ level, deckId: 'all', plannedTotal: 8 });
}

for (const viewport of [{ width: 1280, height: 800 }, { width: 390, height: 844 }]) {
  for (const level of ['A1', 'A2', 'B1', 'B2', 'C1']) {
    test(`dictionary omits cloze and starts playable mixed practice at ${level} / ${viewport.width}px`, async ({ page }) => {
      await page.setViewportSize(viewport);
      await page.addInitScript(value => localStorage.setItem('lu-learner-level', value), level);
      await page.goto('/practice/');
      await expect(page.getByTestId('practice-dashboard-hero').getByRole('button', { name: level, exact: true }))
        .toHaveAttribute('aria-pressed', 'true');
      await expect(page.locator('button[data-mode="stress"]')).toHaveAttribute('data-mode-count', /^[1-9]\d*$/);
      await expect(page.locator('button[data-mode="cloze"]')).toHaveCount(0);
      await page.getByTestId('practice-start-session').click();
      await expectPlayableMixed(page, level);
    });
  }

  test(`stale cloze resume opens mixed without carrying over cloze progress at ${viewport.width}px`, async ({ page }) => {
    await page.setViewportSize(viewport);
    await page.goto('/practice/');
    await page.locator('button[data-mode="stress"]').click();
    await expect(page.getByTestId('practice-stress')).toBeVisible();
    await page.evaluate(() => {
      const session = JSON.parse(localStorage.getItem('lu-practice-session')!);
      session.byMode = { cloze: { ...session.byMode.stress, modeFilter: 'cloze', completed: 3 } };
      localStorage.setItem('lu-practice-session', JSON.stringify(session));
    });
    await page.goto('/practice/?resume=cloze');
    await expectPlayableMixed(page, 'A1');
  });

  test(`teacher deck retains cloze inventory and playable sessions at ${viewport.width}px`, async ({ page }) => {
    await page.setViewportSize(viewport);
    await page.goto('/practice/');
    await page.getByTestId('practice-active-deck-chip').click();
    await page.getByTestId('practice-deck-option-virtual_teacher_table').click();
    await expect(page.getByTestId('teacher-deck-kind-cloze')).toBeVisible();
    await page.getByTestId('teacher-deck-start').click();
    await expect(page.getByTestId('teacher-deck-session')).toBeVisible();
  });
}

test('practice mode switch starts the selected mode without inheriting the unfinished one', async ({ page }) => {
  await page.goto('/practice/');

  await page.locator('button[data-mode="stress"]').click();
  await expect(page.locator('[data-testid="practice-stress"]')).toBeVisible();
  await page.locator('.stress-vowel').first().click();
  await page.getByTestId('practice-advance-button').click();
  await expect(page.getByTestId('practice-session-progress')).toContainText('1/');
  await page.getByRole('button', { name: /Додому|Home/ }).click();

  // The K3 dashboard preserves mode snapshots but exposes only the primary mixed resume CTA.
  // Switching to a different mode starts fresh instead of inheriting the unfinished session.
  await page.locator('button[data-mode="classify"]').click();

  await expect(page.getByTestId('practice-classify')).toBeVisible();
  await expect(page.locator('[data-testid="practice-stress"]')).toBeHidden();
  await expect(page.locator('[data-testid="practice-session-progress"]')).toContainText('0/');
});

for (const [path, label] of [
  ['/practice/', 'plain practice page'],
  ['/practice/?lemmaId=%D0%BA%D0%B0%D0%B2%D0%B0', 'deep-link practice page'],
] as const) {
  test(`${label} hides the static error fallback after practice loads (#4984, #4946)`, async ({ page }) => {
    await page.goto(path);

    await expect(page.locator('#lexicon-practice-mount .lexicon-practice')).toBeVisible();
    await expect(page.locator('#lexicon-practice-fallback')).toBeHidden();
  });
}

test('all СУМ-11 definition cards are hidden from word pages (Soviet dictionary)', async ({ page }) => {
  // прапор carries a *flagged* (sovietization_risk>0) СУМ-11 definition card. Assert
  // BOTH the flagged and clean СУМ-11 classes are absent, so a regression that rendered
  // the flagged card as a clean `.sum11` card can't sneak through (agy review 2026-06-26).
  await page.goto('/lexicon/прапор/');
  await expect(page.locator('h1.word-title')).toContainText('прапор');
  await expect(page.locator('.def-card.sum11, .def-card.sum11-flagged')).toHaveCount(0);

  // вареник carries a *clean* (risk==0) СУМ-11 card. Hide-all (2026-06-25) drops it too;
  // the meaning block (rendered as a СУМ-20 card) still gives the learner a definition, so
  // the page is never left definition-less.
  await page.goto('/lexicon/вареник/');
  await expect(page.locator('h1.word-title')).toContainText('вареник');
  await expect(page.locator('.def-card.sum11, .def-card.sum11-flagged')).toHaveCount(0);
  await expect(page.locator('.def-card.sum20')).toHaveCount(1);
});

test('Atlas shell hides the 404 hero only for rendered word pages', async ({ page }) => {
  await page.goto('/lexicon/прапор/');
  await expect(page.locator('h1.word-title')).toBeVisible();
  await expect(page.locator('.lu-hero:visible').filter({ hasText: 'Page Not Found' })).toHaveCount(0);

  await page.goto('/definitely-not-a-real-page/');
  await expect(page.locator('.lu-hero:visible').filter({ hasText: 'Page Not Found' })).toHaveCount(1);
});

for (const path of ['/lexicon/', '/words-of-the-day/', '/lexicon/browse/']) {
  test(`${path} loads without console errors`, async ({ page }) => {
    const consoleErrors = trackConsoleErrors(page);

    await page.goto(path);
    await expect(page.locator('body')).toBeVisible();

    expect(consoleErrors).toEqual([]);
  });
}

test('practice page shows UA fallback when LexiconPractice island chunk fails to load (#4694)', async ({ page }) => {
  // Route-abort the island's dynamic chunk (identified by stem in filename, stable across
  // builds) to simulate the exact astro-island pre-React failure mode:
  // "Failed to fetch dynamically imported module". This fires the 'astro:hydration-error'
  // event (and/or watchdog) before any React code or its error boundary can run.
  //
  // Astro 7.1+ retries a failed island import once with `?astro-retry=<ts>` after 1s
  // (importWithRetry). A glob ending in `.js` misses that retry URL and the island
  // hydrates successfully — match on the LexiconPractice stem with or without query.
  await page.route(/LexiconPractice[^/]*\.js(?:\?|$)/, (route) => route.abort());
  // The fallback is chrome text: pin the Ukrainian locale it must render in.
  await page.addInitScript(() => window.localStorage.setItem('lu-chrome-locale', 'uk'));

  await page.goto('/practice/');

  // Expect the static UA fallback (error listener path is fast; no reliance on 10s timeout).
  // Allow for Astro's 1s import retry before hydration-error fires.
  const fallback = page.locator('#lexicon-practice-fallback');
  await expect(fallback).toBeVisible({ timeout: 8000 });
  await expect(fallback).toContainText('Не вдалося завантажити практику');
  const retryBtn = page.getByRole('button', { name: 'Спробувати ще раз' });
  await expect(retryBtn).toBeVisible();

  // Mount wrapper is hidden on failure; fallback is swapped in.
  await expect(page.locator('#lexicon-practice-mount')).toHaveAttribute('hidden', '');
});

async function prepareResumableMixedSession(page: Page): Promise<void> {
  await page.goto('/practice/');
  // Wait for the idle dashboard to settle and the primary CTA to be actionable.
  await expect(page.getByTestId('practice-start-session')).toBeVisible();
  await page.getByTestId('practice-start-session').click();
  // Confirm the exercise stage rendered.
  await expect(page.locator('.lexicon-practice-stage')).toBeVisible();
  // Return home to persist a resumable mixed snapshot.
  await page.getByRole('button', { name: /Додому|Home/ }).click();
  await expect(page.getByTestId('practice-start-session')).toBeVisible();
}

async function assertFirstViewportPracticeCTAs(page: Page, locale: 'en' | 'uk'): Promise<void> {
  const start = page.getByTestId('practice-start-session');
  const reset = page.locator('button[data-reset-mode="mixed"]');

  for (const control of [start, reset]) {
    await expect(control).toBeVisible();
    const box = await control.boundingBox();
    expect(box).not.toBeNull();
    const top = box!.y;
    const bottom = box!.y + box!.height;
    expect(top).toBeGreaterThanOrEqual(0);
    expect(bottom).toBeLessThanOrEqual(768);
  }

  // Accessible names must match the active chrome locale only (no slash duplicates).
  // With a resumable Mixed snapshot (D5), the primary CTA is the REAL resume action
  // ("Resume session" / "Продовжити заняття") and the secondary is the danger-outline
  // reset ("Start over" / "Почати наново").
  if (locale === 'en') {
    await expect(page.getByRole('button', { name: 'Resume session' })).toBeVisible();
    await expect(page.getByRole('button', { name: 'Start over' })).toBeVisible();
    await expect(page.getByRole('button', { name: /Start session|Почати заняття|Почати наново/ })).toHaveCount(0);
  } else {
    await expect(page.getByRole('button', { name: 'Продовжити заняття' })).toBeVisible();
    await expect(page.getByRole('button', { name: 'Почати наново' })).toBeVisible();
    await expect(page.getByRole('button', { name: /Start session|Resume session|Почати заняття/ })).toHaveCount(0);
  }

  // The words disclosure begins closed and the 3D preview remains visible.
  const details = page.getByTestId('practice-daily-details');
  await expect(details).not.toHaveAttribute('open');
  await expect(page.locator('.flashcard.daily-preview-card')).toBeVisible();

  // The one-column visual hierarchy is the actual DOM/tab order, not a CSS
  // placement trick that would make keyboard navigation disagree with the page.
  await expect.poll(async () =>
    page.locator('.k3-practice-dashboard > [data-testid]').evaluateAll(
      (elements) => elements.map((element) => element.getAttribute('data-testid')),
    ),
  ).toEqual([
    'practice-dashboard-hero',
    'practice-dashboard-stats',
    'practice-dashboard-words',
    'practice-dashboard-session',
    'practice-dashboard-secondary',
  ]);
}

test('HARD-1: English setup dashboard shows start and resume CTAs without scroll at 1366x768', async ({ page, context }) => {
  await context.clearCookies();
  await page.goto('/practice/');
  await page.evaluate(() => {
    window.localStorage.setItem('lu-chrome-locale', 'en');
    document.documentElement.setAttribute('data-theme', 'light');
  });
  await prepareResumableMixedSession(page);

  await page.setViewportSize({ width: 1366, height: 768 });
  await page.reload();
  await page.waitForLoadState('networkidle');

  const scrollY = await page.evaluate(() => window.scrollY);
  expect(scrollY).toBe(0);

  await assertFirstViewportPracticeCTAs(page, 'en');
});

test('HARD-2: Ukrainian setup dashboard shows start and resume CTAs without scroll at 1366x768', async ({ page, context }) => {
  await context.clearCookies();
  await page.goto('/practice/');
  await page.evaluate(() => {
    window.localStorage.setItem('lu-chrome-locale', 'uk');
    document.documentElement.setAttribute('data-theme', 'dark');
  });
  await prepareResumableMixedSession(page);

  await page.setViewportSize({ width: 1366, height: 768 });
  await page.reload();
  await page.waitForLoadState('networkidle');

  const scrollY = await page.evaluate(() => window.scrollY);
  expect(scrollY).toBe(0);

  await assertFirstViewportPracticeCTAs(page, 'uk');
});

/**
 * #6544: the active deck must be discoverable above the fold without expanding
 * the folded Sync & decks panel (#6336 HARD-1/HARD-2 layout). Does not touch
 * mode-count assertions (those are owned by in-flight #6533).
 */
test('A4d: active-deck chip is visible above the fold without opening Sync & decks', async ({ page, context }) => {
  await context.clearCookies();
  await page.addInitScript(() => window.localStorage.setItem('lu-chrome-locale', 'en'));
  await page.setViewportSize({ width: 1366, height: 768 });
  await page.goto('/practice/');
  await page.waitForLoadState('networkidle');
  await page.evaluate(() => window.scrollTo(0, 0));

  const chip = page.getByTestId('practice-active-deck');
  await expect(chip).toBeVisible();
  await expect(page.getByTestId('practice-active-deck-chip')).toContainText(/All Words|Всі слова/);

  // The Settings drawer (and its secondary tools) is closed and inert until the learner opens it.
  const secondary = page.getByTestId('practice-secondary-tools');
  await expect(page.getByTestId('practice-settings-drawer')).toHaveAttribute('inert', '');
  await expect(secondary).toBeHidden();
  await expect(secondary).not.toHaveAttribute('open');

  const box = await chip.boundingBox();
  expect(box).not.toBeNull();
  expect(box!.y).toBeGreaterThanOrEqual(0);
  expect(box!.y + box!.height).toBeLessThanOrEqual(768);

  await page.getByTestId('practice-active-deck-chip').click();
  await expect(page.getByTestId('practice-active-deck-menu')).toBeVisible();
  await page.getByTestId('practice-deck-option-virtual_teacher_lesson').click();
  await expect(page.getByTestId('practice-active-deck-chip')).toContainText(/Curated Deck|Відібрана добірка/);
  await expect(page.getByTestId('practice-daily-deck-title')).toContainText('Curated Deck');
  // Switching via the above-fold menu must not force-open the bottom panel.
  await expect(secondary).not.toHaveAttribute('open');
});

test('practice stress mode renders word-shaped vowel buttons for an N-vowel word', async ({ page }) => {
  await page.goto('/practice/');

  await page.locator('button[data-mode="stress"]').click();
  const stress = page.locator('[data-testid="practice-stress"]');
  await expect(stress).toBeVisible();
  await expect.poll(() => stress.locator('.stress-vowel').count()).toBeGreaterThanOrEqual(2);

  // Selecting a vowel locks the control and shows a verdict marker.
  const firstVowel = stress.locator('.stress-vowel').first();
  await firstVowel.click();
  await expect(firstVowel).toBeDisabled();
  await expect(stress.locator('[data-testid="practice-stress-verdict"]')).toBeVisible();
});

test('Stress mode and ZNO decks remain available after choosing A2', async ({ page, context }) => {
  await context.clearCookies();
  await page.goto('/practice/');

  await page.getByTestId('practice-dashboard-hero').getByRole('button', { name: 'A2', exact: true }).click();
  await expect(page.locator('button[data-mode="stress"]')).toBeVisible();
  // ZNO deck count tracks ZNO_PRACTICE_DECK_META (site/src/components/ZnoPractice.tsx);
  // update both counts together when decks are added/removed.
  await expect(page.locator('button[data-zno-deck="true"]')).toHaveCount(9);
  // A2 has 17 dictionary paronym exercises, below the 20 needed for its own card.
  await expect(page.locator('button[data-mode="paronym"]')).toHaveCount(0);
  await expect(page.locator('button[data-mode="cloze"]')).toHaveCount(0);
  await expect(page.locator('button[data-mode]:not([data-mode="culture-error-correction"])')).toHaveCount(15);
  await expect(page.locator('button[data-mode="culture-error-correction"]')).toBeVisible();
  await page.locator('button[data-mode="zno-orthography"]').click();
  await expect(page.getByTestId('practice-zno-session')).toBeVisible();
  await expect(page.getByTestId('zno-practice-item')).toBeVisible();
  await page.getByTestId('zno-practice-item').getByRole('button').first().click();
  await expect(page.getByTestId('zno-practice-verdict')).toBeVisible();
});



// --- Practice UX batch — design delta 2026-07-26 (A1-A7) ---

/**
 * `Mixed` mode opens on any of the 11 exercise types (D3: session-seeded, not fixed).
 * Flashcards and every "pick one option" mode (choice/classify/synonym/paradigm/
 * paronym/heritage) share simple, quick completions; the rest (matching/cloze/
 * stress) are not needed here, so retry with a fresh session-seeded draw instead
 * of teaching this helper all 11 interaction shapes.
 */
async function completeOneEasyMixedItem(page: Page): Promise<void> {
  for (let attempt = 0; attempt < 8; attempt += 1) {
    await expect(page.locator('.lexicon-practice-stage')).toBeVisible();
    const flashcard = page.locator('[data-activity="flashcard"]');
    const mcOption = page.locator('.mc-opt').first();
    if (await flashcard.isVisible().catch(() => false)) {
      await flashcard.click();
      await page.locator('[data-rate="good"]').click();
      await expect(page.getByTestId('practice-advance-button')).toBeVisible();
      return;
    }
    if (await mcOption.isVisible().catch(() => false)) {
      await mcOption.click();
      await expect(page.getByTestId('practice-advance-button')).toBeVisible();
      return;
    }
    // Going home without completing anything leaves a resumable snapshot, so the
    // primary CTA would now RESUME this exact (unhandled-type) session instead of
    // drawing fresh — use the reset control (D5) to force a genuinely new draw.
    await page.getByRole('button', { name: /Додому|Home/ }).click();
    const reset = page.locator('button[data-reset-mode="mixed"]');
    if (await reset.isVisible().catch(() => false)) {
      await reset.click();
    } else {
      await page.getByTestId('practice-start-session').click();
    }
  }
  throw new Error('Could not reach an easily-completable mixed-mode item after 8 tries');
}

async function prepareResumableMixedSessionWithProgress(page: Page): Promise<void> {
  await page.goto('/practice/');
  await expect(page.getByTestId('practice-start-session')).toBeVisible();
  await page.getByTestId('practice-start-session').click();
  await expect(page.locator('.lexicon-practice-stage')).toBeVisible();
  // Advance one item so the resumable snapshot carries real progress — this lets
  // A3 tell "resumed with prior progress" apart from "reset back to 0".
  await completeOneEasyMixedItem(page);
  await page.getByTestId('practice-advance-button').click();
  await page.getByRole('button', { name: /Додому|Home/ }).click();
  await expect(page.getByTestId('practice-start-session')).toBeVisible();
}

test('A1: the practice Words-of-the-Day zone shows the same 12 as /words-of-the-day/ for the same level and day', async ({ page, context }) => {
  await context.clearCookies();

  await page.addInitScript(() => window.localStorage.setItem('lu-learner-level', 'A1'));

  await page.goto('/words-of-the-day/');
  await expect(page.locator('.lexicon-daily-item')).not.toHaveCount(0);
  const atlasLemmas = await page.locator('.lexicon-daily-lemma').allTextContents();

  await page.goto('/practice/');
  await page.getByTestId('practice-daily-summary').click();
  const practiceLemmas = await page.locator('.daily-deck-row .row-lemma').allTextContents();

  expect(practiceLemmas.length).toBe(atlasLemmas.length);
  expect(new Set(practiceLemmas)).toEqual(new Set(atlasLemmas));
});

test('A1b: the Words-of-the-Day preview card renders a real word and gloss on real data, not "—" (#5852)', async ({ page, context }) => {
  await context.clearCookies();

  await page.addInitScript(() => window.localStorage.setItem('lu-learner-level', 'A1'));

  await page.goto('/practice/');

  const card = page.locator('.daily-preview-card');
  await expect(card).toBeVisible();
  const front = card.locator('.flashcard-front .flashcard-word');
  await expect(front).toBeVisible();
  await expect(front).not.toHaveText('—');
  expect(((await front.textContent()) ?? '').trim().length).toBeGreaterThan(0);

  await card.click();
  await expect(card).toHaveAttribute('data-flipped', 'true');
  const back = card.locator('.flashcard-back .flashcard-word');
  await expect(back).not.toHaveText('—');
  expect(((await back.textContent()) ?? '').trim().length).toBeGreaterThan(0);
});



test('A2: starting two sessions back-to-back yields different item sequences', async ({ page, context }) => {
  await context.clearCookies();

  async function captureFirstThreeStressItems(): Promise<string[]> {
    await page.goto('/practice/');
    await page.locator('button[data-mode="stress"]').click();
    const words: string[] = [];
    for (let i = 0; i < 3; i += 1) {
      const card = page.getByTestId('practice-stress');
      await expect(card).toBeVisible();
      words.push((await card.locator('.practice-stress-word').textContent()) ?? '');
      await card.locator('.stress-vowel').first().click();
      await page.getByTestId('practice-advance-button').click();
    }
    await page.getByRole('button', { name: /Додому|Home/ }).click();
    return words;
  }

  const first = await captureFirstThreeStressItems();
  const second = await captureFirstThreeStressItems();

  expect(second).not.toEqual(first);
});

test('A3: a stored in-progress session shows Продовжити + Почати наново; Почати наново clears it and starts fresh', async ({ page, context }) => {
  await context.clearCookies();
  await page.addInitScript(() => window.localStorage.setItem('lu-chrome-locale', 'uk'));
  await prepareResumableMixedSessionWithProgress(page);

  await expect(page.getByRole('button', { name: 'Продовжити заняття' })).toBeVisible();
  const resetBtn = page.getByRole('button', { name: 'Почати наново' });
  await expect(resetBtn).toBeVisible();

  await resetBtn.click();

  await expect(page.locator('.lexicon-practice-stage')).toBeVisible();
  await expect(page.getByTestId('practice-session-progress')).toContainText('0/');

  // The stored snapshot was discarded, not resumed-with-progress: going home again
  // reoffers the primary CTA as a fresh start-state pairing (no prior 1/N carried over).
  await page.getByRole('button', { name: /Додому|Home/ }).click();
  await expect(page.getByRole('button', { name: 'Продовжити заняття' })).toBeVisible();
});



test('A4: Далі sits in the top status row next to the counter and is clickable without scrolling at 1366x768', async ({ page, context }) => {
  await context.clearCookies();
  await page.setViewportSize({ width: 1366, height: 768 });
  await page.goto('/practice/');

  await page.locator('button[data-mode="stress"]').click();
  await page.locator('.stress-vowel').first().click();

  // Exactly one Next control, living in the status bar next to the n/N pill.
  await expect(page.getByTestId('practice-advance-button')).toHaveCount(1);
  const statusBarNext = page.locator('.lexicon-practice-stage-bar').getByTestId('practice-advance-button');
  await expect(statusBarNext).toBeVisible();

  // The status bar (with Далі) sits at the very top of the exercise stage, so it is
  // reachable without scrolling. The scroll-to-top reset (on answering) settles
  // asynchronously (a browser reflow/scroll-anchoring tick after the result
  // renders), so poll rather than reading the geometry the instant the button
  // appears.
  await expect.poll(async () => (await statusBarNext.boundingBox())?.y).toBeGreaterThanOrEqual(0);
  const box = await statusBarNext.boundingBox();
  expect(box).not.toBeNull();
  expect(box!.y + box!.height).toBeLessThanOrEqual(768);

  await statusBarNext.press('Enter');
  await expect(statusBarNext).toBeHidden();
  await expect(page.getByTestId('practice-session-progress')).toContainText('1/');
});

/**
 * F1/F2 (PR #5837 review): route disjoint fixture decks for the A1/A2 core
 * shards so "the accepted level drives the session" is provable from ITEM CONTENT, not
 * merely from a request having fired for the right URL — a same-tick closure bug could
 * silently replay the stale level's pool while the request log still looks correct.
 * `depleteLowerLevel` is called right before the level switch so the (real, harmless)
 * background lower-level merge a higher level kicks off can never dilute the accepted
 * level's pool back into ambiguous territory.
 */
async function mockDisjointLevelFixtures(
  page: Page,
  a1Lemmas: readonly string[] = ['вода'],
): Promise<{ depleteLowerLevel(level: 'A1' | 'A2'): void }> {
  const depleted = new Set<'A1' | 'A2'>();
  for (const level of ['A1', 'A2'] as const) {
    const lemmas = level === 'A1' ? a1Lemmas : ['абетка'];
    for (const [kind, key] of [['index', 'items'], ['lexemes', 'lexemes'], ['stress', 'stress']] as const) {
      await page.route(`**/lexicon/practice-${kind}.${level}.json`, async (route) => {
        const response = await route.fetch();
        const shard = await response.json();
        shard[key] = depleted.has(level) ? [] : shard[key].filter((item: { lemmaId: string }) => lemmas.includes(item.lemmaId));
        if (kind === 'index') shard[key] = shard[key].map((item: object) => ({ ...item, modes: ['stress'] }));
        await route.fulfill({ response, json: shard });
      });
    }
  }
  return { depleteLowerLevel: (level) => depleted.add(level) };
}

async function readMixedSessionSnapshot(
  page: Page,
): Promise<Pick<PracticeSessionSnapshot, 'level' | 'deckId' | 'dateSeed' | 'plannedTotal'> | null> {
  return page.evaluate(() => {
    const raw = window.localStorage.getItem('lu-practice-session');
    return raw ? JSON.parse(raw).byMode?.mixed ?? null : null;
  });
}

test('A5: switching level with a session in progress offers a fresh session; accepting starts one from the chosen set', async ({ page, context }) => {
  await context.clearCookies();
  const fixtures = await mockDisjointLevelFixtures(page);
  await prepareResumableMixedSession(page);
  // The A1 setup session is over; deplete A1 so A2's background lower-level merge (which
  // always fetches A1 as a lower level) cannot reintroduce it into the accepted pool.
  fixtures.depleteLowerLevel('A1');
  // #6544: the switch-session offer lives above the fold next to the active-deck chip
  // (no longer buried inside practice-secondary-tools).

  await page.getByTestId('practice-dashboard-hero').getByRole('button', { name: 'A2', exact: true }).click();

  const offer = page.getByTestId('practice-switch-session-offer');
  await expect(offer).toBeVisible();

  await page.getByTestId('practice-switch-session-accept').click();

  await expect(page.locator('.lexicon-practice-stage')).toBeVisible();
  await expect(page.getByTestId('practice-session-progress')).toContainText('0/');

  // F1/F2: the persisted snapshot must record the ACCEPTED level, and the first
  // presented item must be drawn from the ACCEPTED (A2) pool — not the stale A1 one.
  const snapshot = await readMixedSessionSnapshot(page);
  expect(snapshot?.level).toBe('A2');
  await expect(page.locator('.lexicon-practice-stage')).toContainText('абетка');
});

test('A5c: choosing a deck from the custom-deck manager while a session is active also offers a fresh session (finding 2 bypass)', async ({ page, context }) => {
  await context.clearCookies();
  // The All Words pool is larger than the one-word deck even in this controlled build.
  await mockDisjointLevelFixtures(page, ['вода', 'або', 'мама', 'автобус']);
  await page.addInitScript(() => {
    window.localStorage.setItem(
      'learn_ukrainian_custom_sets_v1',
      JSON.stringify([
        {
          id: 'e2e-custom-deck',
          title: 'E2E Custom Deck',
          description: '',
          lemma_keys: ['вода'],
          created_at: '2026-01-01T00:00:00.000Z',
          updated_at: '2026-01-01T00:00:00.000Z',
          device_id: 'e2e-device',
          revision: 1,
        },
      ]),
    );
  });
  await prepareResumableMixedSession(page);
  const allWords = await readMixedSessionSnapshot(page);
  expect(allWords?.deckId).toBe('all');
  expect(allWords?.plannedTotal).toBeGreaterThan(2);
  await openSecondaryTools(page);

  await page.getByRole('button', { name: /Manage Decks|Менеджер колод/ }).click();
  // The manager is a modal dialog (it suspends the Settings drawer); its Practice action is the only one in scope.
  await page.getByRole('dialog').getByRole('button', { name: /Practice|Практика/ }).click();

  // The custom-deck manager's own "Practice" action must route through the SAME guarded
  // switch flow as the level/deck chips — it must not silently swap the active deck out
  // from under the in-progress session (finding 2's bypass).
  const offer = page.getByTestId('practice-switch-session-offer');
  await expect(offer).toBeVisible();

  await page.getByTestId('practice-switch-session-accept').click();

  await expect(page.locator('.lexicon-practice-stage')).toBeVisible();
  // The single word keeps its stress drill. Dictionary cloze no longer adds a second card.
  await expect(page.getByTestId('practice-session-progress')).toHaveText('0/1');
  await expect(page.locator('.lexicon-practice-stage')).toContainText('вода');
  await expect(page.getByTestId('practice-stress').locator('.practice-stress-word')).toHaveAttribute('aria-label', 'вода');

  const snapshot = await readMixedSessionSnapshot(page);
  expect(snapshot?.deckId).toBe('e2e-custom-deck');
  expect(snapshot?.plannedTotal).toBe(1);
});

test('A5b: declining the switch offer reverts the selection and leaves the session untouched', async ({ page, context }) => {
  await context.clearCookies();
  await page.addInitScript(() => window.localStorage.setItem('lu-chrome-locale', 'uk'));
  await prepareResumableMixedSession(page);

  await page.getByRole('button', { name: 'A2' }).click();
  await expect(page.getByTestId('practice-switch-session-offer')).toBeVisible();

  await page.getByTestId('practice-switch-session-decline').click();

  await expect(page.getByTestId('practice-switch-session-offer')).toBeHidden();
  const levelA1 = page.getByTestId('practice-dashboard-hero').getByRole('button', { name: 'A1', exact: true });
  await expect(levelA1).toHaveClass(/active/);
  // The resumable Mixed snapshot from setup is untouched by the decline.
  await expect(page.getByRole('button', { name: 'Продовжити заняття' })).toBeVisible();
});

test('layout shift when the daily deck replaces its placeholder stays under 4px', async ({ page, context }) => {
  // Defect class: layout shift when the daily deck replaces its placeholder.
  // The placeholder holds the loaded deck's chrome, so the session card below it
  // does not jump when the picks arrive. Fresh learner, both widths the outcome names.
  // 2026-12-09 is the A1 day whose first pool pick is тема, a row with no example.
  // A loaded lexeme that adds ipa or an example then omits the report row. The
  // page reserves that height in CSS. The clock makes that case the one this
  // assertion measures, on every run.
  await context.clearCookies();
  await page.clock.install({ time: new Date('2026-12-09T12:00:00Z') });

  for (const viewport of [
    { width: 390, height: 844, name: '390x844' },
    { width: 1366, height: 768, name: '1366x768' },
  ]) {
    let releasePool: () => void = () => {};
    const poolGate = new Promise<void>((resolve) => {
      releasePool = resolve;
    });
    await page.route('**/lexicon/daily-pool.json', async (route) => {
      await poolGate;
      await route.continue();
    });
    await page.setViewportSize({ width: viewport.width, height: viewport.height });
    await page.goto('/practice/');
    await expect(page.getByTestId('practice-daily-deck-loading')).toBeVisible();
    await expect(page.getByTestId('practice-dashboard-session')).toBeVisible();
    const before = await page.getByTestId('practice-dashboard-session').boundingBox();
    releasePool();
    await expect(page.getByTestId('practice-daily-deck')).toBeVisible();
    const after = await page.getByTestId('practice-dashboard-session').boundingBox();
    await page.unroute('**/lexicon/daily-pool.json');
    expect(before, `${viewport.name} session card before the deck loads`).not.toBeNull();
    expect(after, `${viewport.name} session card after the deck loads`).not.toBeNull();
    const moved = after!.y - before!.y;
    expect(Math.abs(moved), `${viewport.name} session card moved ${moved}px`).toBeLessThan(4);
  }
});

test('A6: the session-box estimate stays inside the card at 1366x768 and 390x844', async ({ page, context }) => {
  await context.clearCookies();

  for (const viewport of [{ width: 1366, height: 768 }, { width: 390, height: 844 }]) {
    await page.setViewportSize(viewport);
    await page.goto('/practice/');

    // Wait until the daily deck has replaced its placeholder, then read every rect in
    // one frame. Separate boundingBox() calls can straddle that swap.
    await expect(page.getByTestId('practice-daily-deck')).toBeVisible();
    await expect(page.getByTestId('practice-dashboard-session')).toBeVisible();
    await expect(page.getByTestId('practice-session-scope')).toBeVisible();

    const { card, estimate, budgetTops } = await page.evaluate(() => {
      const rect = (element: Element | null) => {
        const box = element?.getBoundingClientRect();
        return box ? { x: box.x, y: box.y, width: box.width, height: box.height } : null;
      };
      return {
        card: rect(document.querySelector('[data-testid="practice-dashboard-session"]')),
        estimate: rect(document.querySelector('[data-testid="practice-session-scope"]')),
        budgetTops: Array.from(document.querySelectorAll('.k3-session-budgets button')).map(
          (button) => button.getBoundingClientRect().y,
        ),
      };
    });

    expect(card).not.toBeNull();
    expect(estimate).not.toBeNull();
    expect(estimate!.x).toBeGreaterThanOrEqual(card!.x - 1);
    expect(estimate!.x + estimate!.width).toBeLessThanOrEqual(card!.x + card!.width + 1);
    expect(estimate!.y + estimate!.height).toBeLessThanOrEqual(card!.y + card!.height + 1);

    // The session-size pills (10 / 20 / until-clear) stay on one row at every width.
    expect(budgetTops.length).toBeGreaterThan(1);
    expect(new Set(budgetTops).size).toBe(1);
  }
});

test('A6b: dashboard session estimate narrows to the selected custom deck before any session starts (PR #5837 fix-round-2)', async ({
  page,
  context,
}) => {
  await context.clearCookies();

  // Soft CEFR makes every published level eligible, so mock every index shard to keep the
  // full-level estimate deterministic: eight controlled A1 cards, no background-level drift.
  await page.route('**/lexicon/practice-index.*.json', (route) => {
    const { pathname } = new URL(route.request().url());
    const level = pathname.match(/practice-index\.([A-Z0-9]+)\.json$/)?.[1] ?? 'A1';
    const items = level === 'A1'
      ? ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h'].map((suffix) => ({
          lemmaId: `e2eScope${suffix}`,
          lemma: `e2eScope${suffix}`,
          cefr: 'A1',
          modes: ['stress'],
          hasCloze: false,
          clozeIds: [],
          newOrder: 0,
        }))
      : [];
    return route.fulfill({
      contentType: 'application/json',
      body: JSON.stringify({ deckVersion: 'e2e-scope-fixture', level, items }),
    });
  });
  await page.addInitScript(() => {
    window.localStorage.setItem(
      'learn_ukrainian_custom_sets_v1',
      JSON.stringify([
        {
          id: 'e2e-scope-deck',
          title: 'E2E Scope Deck',
          description: '',
          lemma_keys: ['e2eScopea'],
          created_at: '2026-01-01T00:00:00.000Z',
          updated_at: '2026-01-01T00:00:00.000Z',
          device_id: 'e2e-device',
          revision: 1,
        },
      ]),
    );
  });

  await page.goto('/practice/');

  const estimate = page.getByTestId('practice-session-scope');
  // Before selecting the custom deck, the estimate reports the full-level soft-CEFR scope.
  await expect(estimate).toContainText('8 нових');

  await selectDeckInSettings(page, /E2E Scope Deck/);

  // F1-F3 (PR #5837) scoped the two SESSION-start paths to the chosen deck via
  // filterIndexByDeckFilter; the dashboard estimate — visible before a session even
  // starts — must narrow the same way, not keep describing the unfiltered level.
  await expect(estimate).toContainText('1 нов');
});

test('A7: word cards render the level exactly once', async ({ page, context }) => {
  await context.clearCookies();
  await page.addInitScript(() => window.localStorage.setItem('lu-learner-level', 'A1'));
  // Learner level is soft guidance: the real date-seeded pool may legitimately
  // put an A2+ word first. Freeze this assertion's input so it tests duplicate
  // CEFR rendering rather than today's selection order.
  await page.route('**/lexicon/daily-pool.json', (route) =>
    route.fulfill({
      contentType: 'application/json',
      body: JSON.stringify([
        { lemma: 'слово', slug: 'a7-level-once', gloss: 'word', cefr: 'A1' },
      ]),
    }),
  );
  await page.goto('/practice/');

  // Wait for the real daily deck (not the loading placeholder's bare "—" card).
  await expect(page.getByTestId('practice-daily-deck')).toBeVisible();
  const front = page.locator('.daily-preview-card .flashcard-front');
  await expect(front).toBeVisible();
  await expect(front).not.toHaveText('—');

  const occurrences = await front.evaluate(
    (node) => (node.textContent?.split('A1').length ?? 1) - 1,
  );
  expect(occurrences).toBe(1);
});

// --- D10 (design delta amendment, 2026-07-27): deck-scoped daily picks ---

function customSetFixture(id: string, title: string, lemmaKeys: string[]) {
  return {
    id,
    title,
    description: '',
    lemma_keys: lemmaKeys,
    created_at: '2026-01-01T00:00:00.000Z',
    updated_at: '2026-01-01T00:00:00.000Z',
    device_id: 'e2e-device',
    revision: 1,
  };
}

test('A8a: an Atlas-only custom-deck key gets its route while a true orphan stays unlinked', async ({
  page,
  context,
}) => {
  await context.clearCookies();
  const catDeck = customSetFixture('e2e-d10-cat', 'E2E D10 Cat Deck', ['кіт']);
  const orphanDeck = customSetFixture('e2e-d10-orphan', 'E2E D10 Orphan Deck', ['вигаданий термін']);
  await page.route(/\/lexicon\/practice-(index|lexemes|cloze)\.(A1|A2|B1|B2|C1)\.json$/, async (route) => {
    const { pathname } = new URL(route.request().url());
    if (pathname.endsWith('practice-index.A1.json')) {
      await route.fulfill({
        contentType: 'application/json',
        body: JSON.stringify({
          deckVersion: 'e2e-d10',
          level: 'A1',
          items: [],
        }),
      });
      return;
    }
    if (pathname.endsWith('practice-lexemes.A1.json')) {
      await route.fulfill({
        contentType: 'application/json',
        body: JSON.stringify({ deckVersion: 'e2e-d10', level: 'A1', lexemes: [] }),
      });
      return;
    }
    if (pathname.endsWith('practice-cloze.A1.json')) {
      await route.fulfill({ contentType: 'application/json', body: JSON.stringify({ cloze: [] }) });
      return;
    }
    await route.fulfill({ status: 404, contentType: 'application/json', body: '{}' });
  });
  await page.route('**/lexicon/browse/%D0%9A.json', (route) =>
    route.fulfill({
      contentType: 'application/json',
      body: JSON.stringify([{ l: 'кіт', s: 'кіт', g: 'cat', t: 'lemma', c: 'A1' }]),
    }),
  );
  await page.addInitScript(([catSet, orphanSet]) => {
    window.localStorage.setItem('lu-learner-level', 'A1');
    window.localStorage.setItem('learn_ukrainian_custom_sets_v1', JSON.stringify([catSet, orphanSet]));
  }, [catDeck, orphanDeck] as const);

  await page.goto('/practice/');

  await selectDeckInSettings(page, /E2E D10 Cat Deck/);
  await expect(page.getByTestId('practice-daily-deck-title')).toContainText('E2E D10 Cat Deck');
  const catCard = page.locator('.daily-preview-card');
  await expect(catCard).toContainText('кіт');
  await expect(page.getByTestId('practice-preview-atlas-link')).toHaveAttribute(
    'href',
    '/lexicon/%D0%BA%D1%96%D1%82/',
  );
  await catCard.click();
  await expect(catCard).toContainText('Meaning unavailable.');
  await expect(catCard).not.toContainText('noun');

  await selectDeckInSettings(page, /E2E D10 Orphan Deck/);
  await expect(page.getByTestId('practice-daily-deck-title')).toContainText('E2E D10 Orphan Deck');
  await expect(page.locator('.daily-preview-card')).toContainText('вигаданий термін');
  await expect(page.getByTestId('practice-preview-atlas-link')).toHaveCount(0);

});

/** Opens the daily-zone disclosure (idempotent — `PracticeDailyDeck` can remount and
 * reset `detailsOpen` across a deck switch) and reads the full featured word list. */
async function readDailyDeckWords(page: Page): Promise<string[]> {
  await expect(page.getByTestId('practice-daily-deck')).toBeVisible();
  const summary = page.getByTestId('practice-daily-summary');
  if ((await summary.getAttribute('aria-expanded')) !== 'true') {
    await summary.click();
  }
  const rows = page.locator('.daily-deck-row .row-lemma');
  await expect(rows.first()).toBeVisible();
  return rows.allTextContents();
}

test('A8: two different custom decks show different daily-zone sets, each drawn from its own deck', async ({
  page,
  context,
}) => {
  await context.clearCookies();
  const deckAlpha = customSetFixture('e2e-d10-alpha', 'E2E D10 Alpha Deck', [
    'e2eD10Alpha1',
    'e2eD10Alpha2',
    'e2eD10Alpha3',
  ]);
  const deckBeta = customSetFixture('e2e-d10-beta', 'E2E D10 Beta Deck', [
    'e2eD10Beta1',
    'e2eD10Beta2',
    'e2eD10Beta3',
  ]);
  await page.addInitScript(
    ([alpha, beta]) => {
      window.localStorage.setItem('learn_ukrainian_custom_sets_v1', JSON.stringify([alpha, beta]));
    },
    [deckAlpha, deckBeta] as const,
  );

  await page.goto('/practice/');

  await selectDeckInSettings(page, /E2E D10 Alpha Deck/);
  await expect(page.getByTestId('practice-daily-deck-title')).toContainText('E2E D10 Alpha Deck');
  const alphaWords = await readDailyDeckWords(page);
  // Both fixture decks have fewer than 12 words — the zone shows all of them (D10 edge case).
  expect(new Set(alphaWords)).toEqual(new Set(deckAlpha.lemma_keys));

  await selectDeckInSettings(page, /E2E D10 Beta Deck/);
  await expect(page.getByTestId('practice-daily-deck-title')).toContainText('E2E D10 Beta Deck');
  const betaWords = await readDailyDeckWords(page);
  expect(new Set(betaWords)).toEqual(new Set(deckBeta.lemma_keys));

  expect(alphaWords.some((word) => betaWords.includes(word))).toBe(false);
});

test('A9a: a deck-scoped daily set is stable within a day and rotates across days', async ({ page, context }) => {
  await context.clearCookies();
  const words = Array.from({ length: 20 }, (_, i) => `e2eD10Rot${i}`);
  const deck = customSetFixture('e2e-d10-rot', 'E2E D10 Rotation Deck', words);
  await page.addInitScript((set) => {
    window.localStorage.setItem('learn_ukrainian_custom_sets_v1', JSON.stringify([set]));
  }, deck);

  async function selectDeckAndReadWords(clockTime: string): Promise<string[]> {
    await page.clock.setFixedTime(new Date(clockTime));
    await page.goto('/practice/');
    await selectDeckInSettings(page, /E2E D10 Rotation Deck/);
    await expect(page.getByTestId('practice-daily-deck-title')).toContainText('E2E D10 Rotation Deck');
    return readDailyDeckWords(page);
  }

  await page.clock.install({ time: new Date('2026-07-20T12:00:00.000Z') });
  const day1First = await selectDeckAndReadWords('2026-07-20T12:00:00.000Z');
  expect(day1First.length).toBe(12);

  // Same calendar day, different time of day: stability.
  const day1Second = await selectDeckAndReadWords('2026-07-20T18:00:00.000Z');
  expect(new Set(day1Second)).toEqual(new Set(day1First));

  // A different calendar day: rotation (20-word pool makes a same-12 collision negligible).
  const day2 = await selectDeckAndReadWords('2026-07-21T12:00:00.000Z');
  expect(new Set(day2)).not.toEqual(new Set(day1First));
});

test('A9b: the All-Words daily set is stable within a day and rotates across days', async ({ page, context }) => {
  await context.clearCookies();
  await page.addInitScript(() => window.localStorage.setItem('lu-learner-level', 'A1'));

  async function readAllWordsAt(clockTime: string): Promise<string[]> {
    await page.clock.setFixedTime(new Date(clockTime));
    await page.goto('/practice/');
    return readDailyDeckWords(page);
  }

  await page.clock.install({ time: new Date('2026-07-20T12:00:00.000Z') });
  const day1First = await readAllWordsAt('2026-07-20T12:00:00.000Z');
  expect(day1First.length).toBeGreaterThan(0);

  const day1Second = await readAllWordsAt('2026-07-20T18:00:00.000Z');
  expect(new Set(day1Second)).toEqual(new Set(day1First));

  const day2 = await readAllWordsAt('2026-07-21T12:00:00.000Z');
  expect(new Set(day2)).not.toEqual(new Set(day1First));
});

test.describe('daily preview UTC boundary', () => {
  test.use({ timezoneId: 'UTC' });

  test('keeps a displayable daily card on both sides of midnight when the pool has orphaned rows', async ({ page, context }) => {
    await context.clearCookies();
    const dailyPool = [
      { lemma: 'видиме-один', slug: 'visible-one', gloss: 'visible one', cefr: 'A1' },
      { lemma: 'видиме-два', slug: 'visible-two', gloss: 'visible two', cefr: 'A1' },
      { lemma: 'сирота', slug: 'orphaned-row', gloss: 'orphaned row', cefr: 'A1' },
    ];
    const lexemes = dailyPool.slice(0, 2).map((word) => ({
      lemmaId: word.slug,
      lemma: word.lemma,
      lemmaPlain: word.lemma,
      ipa: null,
      gloss: word.gloss,
      pos: 'noun',
      cefr: word.cefr,
      heritage: null,
      severity: null,
      paradigm: { cases: {} },
    }));

    await page.route('**/lexicon/daily-pool.json', (route) =>
      route.fulfill({ contentType: 'application/json', body: JSON.stringify(dailyPool) }),
    );
    await page.route('**/lexicon/practice-lexemes.A1.json', (route) =>
      route.fulfill({
        contentType: 'application/json',
        body: JSON.stringify({ deckVersion: 'daily-boundary-fixture', level: 'A1', lexemes }),
      }),
    );
    await page.clock.install({ time: new Date('2026-07-26T23:55:00.000Z') });
    await page.addInitScript(() => {
      window.localStorage.clear();
      window.localStorage.setItem('lu-learner-level', 'A1');
    });

    for (const { instant, expectedWord } of [
      { instant: '2026-07-26T23:55:00.000Z', expectedWord: 'видиме-два' },
      { instant: '2026-07-27T00:05:00.000Z', expectedWord: 'сирота' },
    ]) {
      await page.clock.setFixedTime(new Date(instant));
      await page.goto('/practice/');

      const front = page.locator('.daily-preview-card .flashcard-front');
      await expect(page.getByTestId('practice-daily-deck')).toBeVisible();
      await expect(front).toContainText(expectedWord);
      await expect(front).not.toHaveText('—');
    }
  });
});

test('practice hub renders 3-track layout, launches 10 POS mechanics drill, and toggles settings drawer', async ({ page }) => {
  await page.goto('/practice/');

  // 1. Verify Track 2 & 10 POS Mechanics grid
  const grammarTrack = page.getByTestId('practice-track-grammar');
  await expect(grammarTrack).toBeVisible();

  const nounCard = page.getByTestId('practice-card-mechanics-noun');
  await expect(nounCard).toBeVisible();

  // 2. Launch noun mechanics drill
  await nounCard.click();
  const session = page.getByTestId('practice-mechanics-session');
  await expect(session).toBeVisible();
  await expect(page.getByTestId('practice-mechanics-prompt')).toBeVisible();

  // Return back to tracks
  await page.getByTestId('practice-mechanics-back-button').click();
  await expect(session).toHaveCount(0);
  await expect(grammarTrack).toBeVisible();

  // 3. Settings drawer toggle
  const settingsToggle = page.getByTestId('practice-settings-toggle');
  await expect(settingsToggle).toBeVisible();
  await settingsToggle.click();

  const drawer = page.getByTestId('practice-settings-drawer');
  await expect(drawer).toHaveClass(/open/);
  await expect(page.getByTestId('practice-settings-backdrop')).toBeVisible();

  // Close drawer
  await page.getByTestId('settings-drawer-close').click();
  await expect(drawer).not.toHaveClass(/open/);
  await expect(page.getByTestId('practice-settings-backdrop')).toHaveCount(0);
});

test('seeded localStorage progress survives the move to /practice/ (#8328)', async ({ page }) => {
  const today = new Date();
  const lastPracticeDate = `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, '0')}-${String(today.getDate()).padStart(2, '0')}`;
  await page.addInitScript((date) => {
    window.localStorage.setItem('lu-learner-level', 'B1');
    window.localStorage.setItem(
      'lu-lexicon-practice-streak',
      JSON.stringify({ version: 1, current: 5, lastPracticeDate: date }),
    );
  }, lastPracticeDate);

  await page.goto('/practice/');

  await expect(page.locator('.k3-levels button[aria-pressed="true"]')).toHaveText(/B1/);
  await expect(page.locator('.k3-stat-value', { hasText: '🔥' })).toHaveText('🔥 5');
  expect(await page.evaluate(() => window.localStorage.getItem('lu-learner-level'))).toBe('B1');
});

for (const oldPath of ['/words-of-the-day/practice/', '/lexicon/practice/']) {
  test(`legacy URL ${oldPath} redirects to /practice/ (#8328)`, async ({ page }) => {
    await page.goto(oldPath);
    await page.waitForURL((url) => url.pathname === '/practice/');
    expect(new URL(page.url()).pathname).toBe('/practice/');
  });
}

test('saved learning progress (SRS reviews and in-progress session) survives legacy redirect to /practice/ (#8328)', async ({ page, context }) => {
  test.setTimeout(60000);
  await context.clearCookies();
  // 1. Prepare an active session with real progress and reviews
  await prepareResumableMixedSessionWithProgress(page);

  // Read stored session and SRS state before navigation
  const sessionBefore = await page.evaluate(() => window.localStorage.getItem('lu-practice-session'));
  const srsBefore = await page.evaluate(() => window.localStorage.getItem('lu-lexicon-srs'));
  expect(sessionBefore).not.toBeNull();
  expect(srsBefore).not.toBeNull();

  // Verify dashboard offers resume button
  const resumeBtn = page.getByRole('button', { name: /Продовжити|Resume/ });
  await expect(resumeBtn).toBeVisible();

  // 2. Navigate via legacy redirect URL (/words-of-the-day/practice/)
  await page.goto('/words-of-the-day/practice/');
  await page.waitForURL((url) => url.pathname === '/practice/');
  expect(new URL(page.url()).pathname).toBe('/practice/');

  // 3. Verify retained reviews and session progress
  const sessionAfter = await page.evaluate(() => window.localStorage.getItem('lu-practice-session'));
  const srsAfter = await page.evaluate(() => window.localStorage.getItem('lu-lexicon-srs'));
  expect(sessionAfter).toBe(sessionBefore);
  expect(srsAfter).toBe(srsBefore);

  // 4. Resume the session and verify progress was retained (1/, not 0/)
  const resumeAfterRedirect = page.getByRole('button', { name: /Продовжити|Resume/ });
  await expect(resumeAfterRedirect).toBeVisible();
  await resumeAfterRedirect.click();

  await expect(page.locator('.lexicon-practice-stage')).toBeVisible();
  await expect(page.getByTestId('practice-session-progress')).toContainText('1/');
});

// #10706 binds the WAV's declared або / або́ identity, not pronunciation quality.
const AUDIO_FILE = 'f451ecae99efb39c3af48fd70b23edfa00d22ce483cc9f0c525200f286f6b7fb.wav';
const AUDIO_FIXTURE = new URL('../../tests/fixtures/audio/pronunciation.wav', import.meta.url).pathname;
// The comparison's current article uses WordAtlasPageShell and remounts on pageshow.
const STATIC_ATLAS_AUDIO_PATH = '/lexicon-v2/compare/kliuch-1/';
type AudioObservation = { element: HTMLMediaElement; events: string[]; promises: string[]; times: number[] };
declare global {
  interface Window {
    practiceAudioProbe: { media: AudioObservation[]; loop: boolean; speech: { lang: string; text: string; local: boolean; events: string[] }[] };
  }
}
async function observePracticeAudio(page: Page, loop = false): Promise<void> {
  await page.addInitScript(({ loop }) => {
    localStorage.setItem('lu-chrome-locale', 'en');
    localStorage.setItem('lu-learner-level', 'A1');
    window.practiceAudioProbe = { media: [], speech: [], loop };
    const nativePause = HTMLMediaElement.prototype.pause;
    HTMLMediaElement.prototype.pause = function () {
      window.practiceAudioProbe.media.find((entry) => entry.element === this)?.events.push('pause()');
      nativePause.call(this);
    };
    const nativePlay = HTMLMediaElement.prototype.play;
    HTMLMediaElement.prototype.play = function () {
      let record = window.practiceAudioProbe.media.find((entry) => entry.element === this);
      if (!record) {
        const observed = { element: this, events: [] as string[], promises: [] as string[], times: [] as number[] };
        record = observed;
        window.practiceAudioProbe.media.push(observed);
        for (const name of ['playing', 'pause', 'ended', 'error', 'timeupdate', 'emptied']) this.addEventListener(name, () => {
          observed.events.push(name);
          observed.times.push(this.currentTime);
        });
      }
      this.loop = window.practiceAudioProbe.loop;
      const observed = record;
      const promise = nativePlay.call(this);
      void promise.then(() => observed.promises.push('fulfilled'), (error: unknown) => observed.promises.push(error instanceof DOMException ? error.name : String(error)));
      return promise;
    };
    if (window.speechSynthesis) {
      const nativeSpeak = speechSynthesis.speak.bind(speechSynthesis);
      speechSynthesis.speak = (utterance) => {
        const record = { lang: utterance.lang, text: utterance.text, local: utterance.voice?.localService === true, events: [] as string[] };
        window.practiceAudioProbe.speech.push(record);
        if (!record.local) throw new Error('Remote speech is outside #10706 execution');
        for (const name of ['start', 'end', 'error']) utterance.addEventListener(name, () => record.events.push(name));
        nativeSpeak(utterance);
      };
    }
  }, { loop });
  // Specific fixture routes override this refusal before any navigation.
  await page.route('**/*', (route) => new URL(route.request().url()).hostname === '127.0.0.1' ? route.continue() : route.abort());
}
async function routeGoodAudio(page: Page): Promise<void> {
  await page.route('**/audio/pronunciation/manifest.json', (route) => route.fulfill({ json: { schemaVersion: 1, entries: { 'або': { file: AUDIO_FILE } } } }));
  await page.route(`**/${AUDIO_FILE}`, (route) => route.fulfill({ path: AUDIO_FIXTURE, contentType: 'audio/wav', headers: { 'Cache-Control': 'no-store' } }));
}
function audioButton(page: Page) { return page.locator('[data-pronunciation-lemma] button'); }
async function audioLearningState(page: Page) {
  return page.evaluate(() => ({ srs: localStorage.getItem('lu-lexicon-srs'), session: localStorage.getItem('lu-practice-session') }));
}
async function nativePlaying(page: Page): Promise<void> {
  await expect.poll(() => page.evaluate(() => window.practiceAudioProbe.media.some((record) =>
    record.events.includes('playing') && record.promises.includes('fulfilled') && !record.element.paused && record.element.currentTime > 0,
  ))).toBe(true);
  await expect(audioButton(page)).toHaveText('Stop pronunciation');
  await expect(audioButton(page)).toHaveAttribute('aria-busy', 'false');
  await expect(page.locator('[data-pronunciation-lemma] [role="status"]')).toBeEmpty();
}
async function oldAudioStopped(page: Page): Promise<void> {
  await expect.poll(() => page.evaluate(() => {
    const record = window.practiceAudioProbe.media[0];
    return { paused: record.element.paused, time: record.element.currentTime, pauseCalled: record.events.includes('pause()') };
  })).toEqual({ paused: true, time: 0, pauseCalled: true });
}

async function observedAudioVoices(page: Page) {
  return page.evaluate(async () => {
    if (!window.speechSynthesis) return { supported: false, voices: [] };
    let previous = '';
    let stable = 0;
    for (let i = 0; i < 20; i++) {
      const inventory = speechSynthesis.getVoices().map((voice) => ({ lang: voice.lang, name: voice.name, local: voice.localService }));
      const fingerprint = JSON.stringify(inventory);
      stable = fingerprint === previous ? stable + 1 : 0;
      previous = fingerprint;
      if (stable >= 5) return { supported: true, voices: inventory };
      await new Promise((resolve) => setTimeout(resolve, 100));
    }
    throw new Error('Native speech inventory kept changing during observation');
  });
}

/** Passes the ten seconds the player waits for a voice. D01 sits them out in real time. */
async function expectAudioExpired(page: Page) {
  await page.clock.fastForward(10_000);
  // The page clock runs on afterwards, so a longer timeout here would accept a player that waits too long.
  await expect(page.locator('[data-pronunciation-lemma] [role="status"]')).toHaveText('Audio did not start. Try again.', { timeout: 2000 });
}

async function assertNativeFallback(page: Page) {
  const inventory = await observedAudioVoices(page);
  await test.info().attach('native-voice-inventory.json', { body: JSON.stringify(inventory), contentType: 'application/json' });
  const localUkrainian = inventory.voices.some((voice) => voice.local && voice.lang.toLowerCase().startsWith('uk'));
  const before = await audioLearningState(page);
  await page.clock.install();
  await audioButton(page).click();
  if (localUkrainian) {
    await expect.poll(() => page.evaluate(() => window.practiceAudioProbe.speech.some((entry) => entry.local && entry.lang === 'uk-UA' && entry.events.includes('start')))).toBe(true);
  } else if (inventory.supported && inventory.voices.length === 0) {
    await expect(audioButton(page)).toHaveAccessibleName('Stop pronunciation');
    await expect(audioButton(page)).toHaveAttribute('aria-busy', 'true');
    await expect(page.locator('[data-pronunciation-lemma] [role="status"]')).toBeEmpty();
    expect(await page.evaluate(() => window.practiceAudioProbe.speech)).toEqual([]);
    test.info().annotations.push({ type: 'native-empty-catalog', description: 'UNKNOWN native Ukrainian capability: empty inventory is not absence proof; finite attempt expiry is observed separately' });
    await expectAudioExpired(page);
    await expect(audioButton(page)).toHaveText('Play pronunciation');
    await expect(audioButton(page)).toHaveAttribute('aria-busy', 'false');
  } else {
    await expect(page.locator('[data-pronunciation-lemma] [role="status"]')).toHaveText('Audio unavailable. Try again.');
    await expect(audioButton(page)).toHaveText('Play pronunciation');
    expect(await page.evaluate(() => window.practiceAudioProbe.speech)).toEqual([]);
  }
  expect(await audioLearningState(page)).toEqual(before);
  return inventory;
}

async function lateNativeFailure(page: Page) {
  const previousErrors = await page.evaluate(() => window.practiceAudioProbe.media[0].events.filter((event) => event === 'error').length);
  await page.evaluate(async () => {
    const old = window.practiceAudioProbe.media[0].element;
    old.src = '/audio/pronunciation/prior-attempt-invalid.wav';
    old.load();
    await old.play().catch(() => {});
  });
  await expect.poll(() => page.evaluate(() => window.practiceAudioProbe.media[0].events.filter((event) => event === 'error').length)).toBe(previousErrors + 1);
  await expect.poll(() => page.evaluate(() => window.practiceAudioProbe.media[0].promises)).toContain('NotSupportedError');
  await nativePlaying(page);
}

async function openAtlasAudio(page: Page, path = '/lexicon/або/'): Promise<void> {
  const manifest = page.waitForResponse((response) => response.url().endsWith('/audio/pronunciation/manifest.json'));
  await page.goto(path);
  await expect(page.locator('[data-pronunciation-lemma]')).toBeVisible();
  await expect(page.locator('[data-atlas-client-article][data-atlas-link-catalog="loading"]')).toHaveCount(0);
  await manifest;
  await page.evaluate(() => new Promise<void>((resolve) => requestAnimationFrame(() => requestAnimationFrame(() => resolve()))));
}

test.describe('#10706 audio:', () => {
  test.afterEach(async ({ page }, info) => {
    const observation = await page.evaluate(() => ({
      url: location.pathname,
      media: window.practiceAudioProbe?.media.map((record) => ({
        events: record.events, promises: record.promises, times: record.times,
        src: record.element.currentSrc || record.element.src, paused: record.element.paused,
        time: record.element.currentTime, duration: record.element.duration, error: record.element.error?.code,
      })),
      speech: window.practiceAudioProbe?.speech,
    })).catch(() => ({ unavailable: true }));
    await info.attach('native-observation.json', { body: JSON.stringify(observation), contentType: 'application/json' });
  });

  for (const activation of ['pointer', 'Enter', 'Space'] as const) {
    test(`P01 playback and completion / ${activation}`, async ({ page }) => {
      // The fixture is 9728/22050 s. Hold it in a loop so it cannot end between
      // the separate playback observations, then release the loop so completion
      // still waits on the native ended event.
      await observePracticeAudio(page, true);
      await routeGoodAudio(page);
      await openAtlasAudio(page);
      expect(await page.evaluate(() => window.practiceAudioProbe.media)).toEqual([]);
      const before = await audioLearningState(page);
      if (activation === 'pointer') await audioButton(page).click();
      else { await audioButton(page).focus(); await page.keyboard.press(activation); }
      await nativePlaying(page);
      const decoded = await page.evaluate(() => {
        const record = window.practiceAudioProbe.media[0];
        return { resource: new URL(record.element.currentSrc).pathname, duration: record.element.duration };
      });
      expect(decoded.resource).toBe(`/audio/pronunciation/${AUDIO_FILE}`);
      expect(decoded.duration).toBeCloseTo(9728 / 22050, 5);
      expect(await audioLearningState(page)).toEqual(before);
      await page.evaluate(() => { window.practiceAudioProbe.media[0].element.loop = false; });
      await expect.poll(() => page.evaluate(() => window.practiceAudioProbe.media[0].events)).toContain('ended');
      await expect(audioButton(page)).toHaveText('Play pronunciation');
      expect(await audioLearningState(page)).toEqual(before);
    });
  }

  test('P02 explicit native stop resets playback', async ({ page }) => {
    await observePracticeAudio(page, true);
    await routeGoodAudio(page);
    await openAtlasAudio(page);
    const before = await audioLearningState(page);
    await audioButton(page).click();
    await nativePlaying(page);
    await audioButton(page).click();
    await oldAudioStopped(page);
    await expect(audioButton(page)).toHaveText('Play pronunciation');
    expect(await audioLearningState(page)).toEqual(before);
  });

  for (const fault of ['404', 'network', '500'] as const) {
    test(`P05 manifest ${fault} and subsequent-mount ${fault === '404' ? 'permanent cache' : 'retry'}`, async ({ page }) => {
      await observePracticeAudio(page, true);
      await page.route(`**/${AUDIO_FILE}`, (route) => route.fulfill({ path: AUDIO_FIXTURE, contentType: 'audio/wav' }));
      let requests = 0;
      await page.route('**/audio/pronunciation/manifest.json', (route) => {
        requests++;
        if (requests > 1) return route.fulfill({ json: { schemaVersion: 1, entries: { 'ключ': { file: AUDIO_FILE } } } });
        return fault === 'network' ? route.abort('failed') : route.fulfill({ status: Number(fault), body: '' });
      });
      // A failed request has no response; the mounted fallback itself is the settle oracle.
      await page.goto(STATIC_ATLAS_AUDIO_PATH);
      await expect(page.locator('[data-word-atlas] [data-pronunciation-lemma="ключ"]')).toBeVisible();
      await expect.poll(() => requests).toBe(1);
      await assertNativeFallback(page);
      const refreshed = fault === '404' ? undefined : page.waitForResponse((response) =>
        response.url().endsWith('/audio/pronunciation/manifest.json') && response.ok());
      await page.evaluate(() => {
        window.dispatchEvent(new PageTransitionEvent('pagehide'));
        window.dispatchEvent(new PageTransitionEvent('pageshow'));
      });
      await expect(page.locator('[data-pronunciation-lemma]')).toBeVisible();
      if (fault === '404') {
        await assertNativeFallback(page);
        expect(requests).toBe(1);
      } else {
        await (await refreshed)?.finished();
        await expect.poll(() => requests).toBe(2);
        await page.evaluate(() => new Promise<void>((resolve) => requestAnimationFrame(() => requestAnimationFrame(() => resolve()))));
        await audioButton(page).click();
        await nativePlaying(page);
      }
    });
  }

  for (const [parent, name, body] of [
    ['P06', 'malformed JSON', '{'],
    ['P06', 'invalid schema', JSON.stringify({ schemaVersion: 2, entries: {} })],
    ['P07', 'empty manifest', JSON.stringify({ schemaVersion: 1, entries: {} })],
    ['P07', 'uncovered manifest', JSON.stringify({ schemaVersion: 1, entries: { unrelated: { file: AUDIO_FILE } } })],
    ['P07', 'unsafe entry', JSON.stringify({ schemaVersion: 1, entries: { 'або': { file: '../unsafe.wav' } } })],
  ]) {
    test(`${parent} ${name} preserves truthful fallback and learning state`, async ({ page }) => {
      await observePracticeAudio(page);
      const mediaRequests: string[] = [];
      await page.route('**/audio/pronunciation/**', (route) => {
        if (route.request().url().endsWith('/manifest.json')) return route.fulfill({ body, contentType: 'application/json' });
        mediaRequests.push(route.request().url());
        return route.abort();
      });
      await openAtlasAudio(page);
      await assertNativeFallback(page);
      expect(mediaRequests).toEqual([]);
      expect(await page.evaluate(() => window.practiceAudioProbe.media)).toEqual([]);
    });
  }

  for (const fault of ['P08 clip404', 'P09 undecodable bytes']) {
    test(`${fault} then SAME-mounted native retry ignores late old native failure`, async ({ page }) => {
      await observePracticeAudio(page, true);
      await routeGoodAudio(page);
      let requests = 0;
      await page.route(`**/${AUDIO_FILE}`, (route) => {
        requests++;
        if (requests === 1) return route.fulfill(fault.startsWith('P08')
          ? { status: 404, body: '' }
          : { status: 200, body: 'not a decodable WAV', contentType: 'audio/wav' });
        return route.fulfill({ path: AUDIO_FIXTURE, contentType: 'audio/wav', headers: { 'Cache-Control': 'no-store' } });
      });
      await page.route('**/prior-attempt-invalid.wav', (route) => route.fulfill({ body: 'invalid prior attempt', contentType: 'audio/wav' }));
      await openAtlasAudio(page);
      const root = await page.locator('[data-pronunciation-lemma]').elementHandle();
      const before = await audioLearningState(page);
      await audioButton(page).click();
      await expect(page.locator('[data-pronunciation-lemma] [role="status"]')).toHaveText('Audio unavailable. Try again.');
      await expect.poll(() => page.evaluate(() => window.practiceAudioProbe.media[0].events)).toContain('error');
      expect(await audioLearningState(page)).toEqual(before);
      await audioButton(page).click();
      await nativePlaying(page);
      expect(await root!.evaluate((element) => element.isConnected)).toBe(true);
      await lateNativeFailure(page);
      await expect(page.locator('[data-pronunciation-lemma] [role="status"]')).toBeEmpty();
      expect(await audioLearningState(page)).toEqual(before);
      expect(requests).toBeGreaterThanOrEqual(2);
    });
  }

  test('P11 observed native inventory, language and controlled empty availability retry', async ({ page }) => {
    await observePracticeAudio(page);
    await page.route('**/audio/pronunciation/manifest.json', (route) => route.fulfill({ json: { schemaVersion: 1, entries: {} } }));
    await openAtlasAudio(page);
    test.setTimeout(60000);
    const nativeInventory = await assertNativeFallback(page);
    if (!nativeInventory.voices.some((voice) => voice.local && voice.lang.toLowerCase().startsWith('uk'))) {
      test.info().annotations.push({ type: 'native-local-positive', description: 'N/A: observed device inventory offers no local Ukrainian voice; empty catalog capability remains UNKNOWN; no remote speech requested' });
    }
    await page.evaluate(() => {
      const nativeGetVoices = speechSynthesis.getVoices.bind(speechSynthesis);
      Reflect.set(window, 'restoreNativeVoices', () => { speechSynthesis.getVoices = nativeGetVoices; });
      speechSynthesis.getVoices = () => [];
    });
    const before = await audioLearningState(page);
    await audioButton(page).click();
    await expect(audioButton(page)).toHaveAccessibleName('Stop pronunciation');
    await expect(audioButton(page)).toHaveAttribute('aria-busy', 'true');
    await expect(page.locator('[data-pronunciation-lemma] [role="status"]')).toBeEmpty();
    await page.evaluate(() => {
      Reflect.get(window, 'restoreNativeVoices')();
      speechSynthesis.dispatchEvent(new Event('voiceschanged'));
    });
    if (nativeInventory.voices.some((voice) => voice.local && voice.lang.toLowerCase().startsWith('uk'))) {
      await expect.poll(() => page.evaluate(() => window.practiceAudioProbe.speech.some((entry) => entry.events.includes('start')))).toBe(true);
      await audioButton(page).click();
    } else if (!nativeInventory.supported || nativeInventory.voices.length > 0) {
      await expect(page.locator('[data-pronunciation-lemma] [role="status"]')).toHaveText('Audio unavailable. Try again.');
    } else {
      await expectAudioExpired(page);
      await expect(audioButton(page)).toHaveAttribute('aria-busy', 'false');
    }
    await assertNativeFallback(page);
    expect(await audioLearningState(page)).toEqual(before);
  });

  test('P11 controlled non-Ukrainian inventory never substitutes a voice', async ({ page }) => {
    await observePracticeAudio(page);
    await page.addInitScript(() => {
      // A boundary fixture only; it makes no claim about device voice availability.
      speechSynthesis.getVoices = () => [{ lang: 'en-US', localService: true, name: 'boundary English' } as SpeechSynthesisVoice];
    });
    await page.route('**/audio/pronunciation/manifest.json', (route) => route.fulfill({ json: { schemaVersion: 1, entries: {} } }));
    await openAtlasAudio(page);
    await assertNativeFallback(page);
    expect(await page.evaluate(() => window.practiceAudioProbe.speech)).toEqual([]);
  });

  test('P11 late native catalog observation after cancel cannot resurrect a cancelled request', async ({ page }) => {
    await observePracticeAudio(page);
    await page.addInitScript(() => {
      const native = speechSynthesis.getVoices.bind(speechSynthesis);
      Reflect.set(window, 'restoreNativeVoices', () => { speechSynthesis.getVoices = native; });
      speechSynthesis.getVoices = () => [];
    });
    await page.route('**/audio/pronunciation/manifest.json', (route) => route.fulfill({ json: { schemaVersion: 1, entries: {} } }));
    await openAtlasAudio(page);
    const before = await audioLearningState(page);
    await audioButton(page).click();
    await expect(audioButton(page)).toHaveAccessibleName('Stop pronunciation');
    await expect(audioButton(page)).toHaveAttribute('aria-busy', 'true');
    await expect(page.locator('[data-pronunciation-lemma] [role="status"]')).toBeEmpty();
    await audioButton(page).click();
    await page.evaluate(() => {
      Reflect.get(window, 'restoreNativeVoices')();
      speechSynthesis.dispatchEvent(new Event('voiceschanged'));
    });
    const inventory = await observedAudioVoices(page);
    await test.info().attach('late-native-catalog.json', { body: JSON.stringify(inventory), contentType: 'application/json' });
    expect(await page.evaluate(() => window.practiceAudioProbe.speech)).toEqual([]);
    expect(await audioLearningState(page)).toEqual(before);
    await expect(audioButton(page)).toHaveAccessibleName('Play pronunciation');
    await expect(audioButton(page)).toHaveAttribute('aria-busy', 'false');
  });

  test('P10 held native play / native abort then SAME-mounted retry', async ({ page }) => {
    await observePracticeAudio(page, true);
    await routeGoodAudio(page);
    await page.route('**/prior-attempt-invalid.wav', (route) => route.fulfill({ body: 'invalid prior attempt', contentType: 'audio/wav' }));
    let release!: () => void;
    const held = new Promise<void>((resolve) => { release = resolve; });
    let requests = 0;
    await page.route(`**/${AUDIO_FILE}`, async (route) => {
      requests++;
      if (requests === 1) await held;
      await route.fulfill({ path: AUDIO_FIXTURE, contentType: 'audio/wav', headers: { 'Cache-Control': 'no-store' } });
    });
    await openAtlasAudio(page);
    const root = await page.locator('[data-pronunciation-lemma]').elementHandle();
    const before = await audioLearningState(page);
    await audioButton(page).click();
    await expect.poll(() => requests).toBe(1);
    await expect(audioButton(page)).toHaveAccessibleName('Stop pronunciation');
    await expect(audioButton(page)).toHaveAttribute('aria-busy', 'true');
    await page.evaluate(() => window.practiceAudioProbe.media[0].element.load());
    await expect.poll(() => page.evaluate(() => window.practiceAudioProbe.media[0].promises)).toContain('AbortError');
    await expect(page.locator('[data-pronunciation-lemma] [role="status"]')).toHaveText('Audio unavailable. Try again.');
    await audioButton(page).click();
    await nativePlaying(page);
    expect(await root!.evaluate((element) => element.isConnected)).toBe(true);
    release();
    await page.evaluate(() => new Promise<void>((resolve) => requestAnimationFrame(() => requestAnimationFrame(() => resolve()))));
    await nativePlaying(page);
    await lateNativeFailure(page);
    expect(await audioLearningState(page)).toEqual(before);
    await audioButton(page).click();
    await expect.poll(() => page.evaluate(() => {
      const current = window.practiceAudioProbe.media.at(-1)!;
      return { paused: current.element.paused, time: current.element.currentTime, pauseCalled: current.events.includes('pause()') };
    })).toEqual({ paused: true, time: 0, pauseCalled: true });
  });

  test('P10 held play / explicit pending stop and same-mounted retry', async ({ page }) => {
    await observePracticeAudio(page, true);
    await routeGoodAudio(page);
    let release!: () => void;
    const held = new Promise<void>((resolve) => { release = resolve; });
    let requests = 0;
    await page.route(`**/${AUDIO_FILE}`, async (route) => {
      if (++requests === 1) await held;
      await route.fulfill({ path: AUDIO_FIXTURE, contentType: 'audio/wav' });
    });
    await openAtlasAudio(page);
    const root = await page.locator('[data-pronunciation-lemma]').elementHandle();
    const before = await audioLearningState(page);
    await audioButton(page).click();
    await expect.poll(() => requests).toBe(1);
    await expect(audioButton(page)).toHaveAccessibleName('Stop pronunciation');
    await expect(audioButton(page)).toHaveAttribute('aria-busy', 'true');
    await audioButton(page).click();
    await oldAudioStopped(page);
    await expect(audioButton(page)).toHaveAccessibleName('Play pronunciation');
    await expect(audioButton(page)).toHaveAttribute('aria-busy', 'false');
    await audioButton(page).click();
    await nativePlaying(page);
    release();
    await expect.poll(() => page.evaluate(() => window.practiceAudioProbe.media[0].promises)).toContain('AbortError');
    await nativePlaying(page);
    expect(await root!.evaluate((element) => element.isConnected)).toBe(true);
    expect(await audioLearningState(page)).toEqual(before);
  });
  test('P04 actual rendered route departure cancels native audio', async ({ page }) => {
    await observePracticeAudio(page, true);
    await routeGoodAudio(page);
    await openAtlasAudio(page);
    await audioButton(page).click();
    await nativePlaying(page);
    await page.evaluate(() => {
      // Register after the real controller so its departure cleanup runs first.
      window.addEventListener('pagehide', () => {
        const record = window.practiceAudioProbe.media[0];
        sessionStorage.setItem('audio-departure', JSON.stringify({
          pauseCalled: record.events.includes('pause()'),
          paused: record.element.paused,
          time: record.element.currentTime,
        }));
      });
    });
    await page.locator('a[href="/lexicon/"]:visible').first().click();
    await expect(page).toHaveURL(/\/lexicon\/$/);
    const departure = await page.evaluate(() => JSON.parse(sessionStorage.getItem('audio-departure') ?? 'null'));
    await test.info().attach('departure.json', { body: JSON.stringify(departure), contentType: 'application/json' });
    expect(departure).toEqual({ pauseCalled: true, paused: true, time: 0 });
  });
});

test('P04 idle immediate switches, unchanged no-ops, unpublished-level refusal and unconfigured refresh', async ({ page }) => {
  await page.goto('/practice/');
  await page.getByTestId('practice-active-deck-chip').click();
  await page.getByTestId('practice-deck-option-all').click();
  await page.getByTestId('practice-dashboard-hero').getByRole('button', { name: 'A1', exact: true }).click();
  await expect(page.getByTestId('practice-switch-session-offer')).toHaveCount(0);
  await expect(page.getByTestId('practice-dashboard-hero').getByRole('button', { name: /C2/, exact: false })).toBeDisabled();
  await page.getByTestId('practice-dashboard-hero').getByRole('button', { name: 'A2', exact: true }).click();
  expect(await page.evaluate(() => localStorage.getItem('lu-learner-level'))).toBe('A2');
  await expect(page.getByTestId('practice-switch-session-offer')).toHaveCount(0);
  await page.getByTestId('practice-active-deck-chip').click();
  await page.getByTestId('practice-deck-option-virtual_teacher_lesson').click();
  await expect(page.getByTestId('practice-active-deck-chip')).toContainText('Curated');
  await expect(page.getByTestId('practice-switch-session-offer')).toHaveCount(0);
  await page.getByTestId('practice-settings-toggle').click();
  await expect(page.getByTestId('practice-drive-sync-section')).toHaveCount(0);
  await test.info().attach('refresh-applicability.json', { body: JSON.stringify({ customSetRefresh: 'N/A in this unconfigured artifact: actual Drive sync control absent; no fabricated storage event', pendingRefreshStarted: false }), contentType: 'application/json' });
});

test('#10706 A3 D01 actual native empty catalog expires and permits retry', async ({ page }) => {
  await observePracticeAudio(page);
  await page.route('**/audio/pronunciation/manifest.json', (route) => route.fulfill({ json: { schemaVersion: 1, entries: {} } }));
  await openAtlasAudio(page);
  const inventory = await observedAudioVoices(page);
  await test.info().attach('actual-native-inventory.json', { body: JSON.stringify(inventory), contentType: 'application/json' });
  // This host-path check must expose its applicability, never inject native availability.
  test.skip(!inventory.supported || inventory.voices.length !== 0, 'Requires actual empty native inventory');
  const before = await audioLearningState(page);
  await audioButton(page).click();
  await expect(audioButton(page)).toHaveAttribute('aria-busy', 'true');
  await expect(page.locator('[data-pronunciation-lemma] [role="status"]')).toHaveText('Audio did not start. Try again.', { timeout: 12000 });
  await expect(audioButton(page)).toHaveAccessibleName('Play pronunciation');
  await expect(audioButton(page)).toHaveAttribute('aria-busy', 'false');
  expect(await page.evaluate(() => window.practiceAudioProbe.speech)).toEqual([]);
  await audioButton(page).click();
  await expect(audioButton(page)).toHaveAttribute('aria-busy', 'true');
  await audioButton(page).click();
  await expect(audioButton(page)).toHaveAccessibleName('Play pronunciation');
  expect(await audioLearningState(page)).toEqual(before);
});

// A3 controls exercise the built consumer. Injected availability is never native speech proof.
async function a3SpeechControl(page: Page, preloaded = false, media = false, path?: string) {
  await observePracticeAudio(page);
  await page.addInitScript(({ preloaded, media }) => {
    if (media) {
      const attempts: { element: HTMLMediaElement; resolve: () => void; reject: () => void; error: () => void }[] = [];
      HTMLMediaElement.prototype.play = function () {
        const error = this.onerror;
        return new Promise<void>((resolve, reject) => {
          attempts.push({ element: this, resolve, reject: () => reject(new Error('injected media failure')), error: () => error?.call(this, new Event('error')) });
        });
      };
      Reflect.set(window, 'a3Media', {
        signal: (action: 'resolve' | 'reject' | 'error', index = 0) => attempts[index][action](),
        snapshot: () => attempts.map(({ element }) => ({ paused: element.paused, time: element.currentTime })),
      });
    }
    let available = preloaded;
    let cancels = 0;
    const submitted: SpeechSynthesisUtterance[] = [];
    const voice = { default: false, lang: 'uk-UA', localService: true, name: 'A3 injected Ukrainian', voiceURI: 'a3-control' };
    class ControlledUtterance {
      lang = '';
      voice: SpeechSynthesisVoice | null = null;
      onstart: (() => void) | null = null;
      onend: (() => void) | null = null;
      onerror: (() => void) | null = null;
      constructor(public text: string) {}
    }
    Reflect.set(window, 'SpeechSynthesisUtterance', ControlledUtterance);
    speechSynthesis.getVoices = () => available ? [voice] : [];
    speechSynthesis.speak = (utterance) => {
      submitted.push(utterance);
      // Capture the actual submitted callback too, to challenge invalidation after detachment.
      Reflect.set(utterance, 'savedStart', utterance.onstart);
    };
    speechSynthesis.cancel = () => { cancels++; };
    Reflect.set(window, 'a3Control', {
      voices: (value = true) => { available = value; speechSynthesis.dispatchEvent(new Event('voiceschanged')); },
      start: (index = submitted.length - 1) => Reflect.get(submitted[index], 'savedStart')?.(),
      error: () => Reflect.apply(submitted.at(-1)!.onerror!, submitted.at(-1)!, []),
      snapshot: () => ({ count: submitted.length, cancels, selected: submitted.map((utterance) => ({ text: utterance.text, lang: utterance.lang, voice: utterance.voice?.name })) }),
    });
  }, { preloaded, media });
  await page.route('**/audio/pronunciation/manifest.json', (route) => route.fulfill({ json: { schemaVersion: 1, entries: {} } }));
  if (media) await routeGoodAudio(page);
  await openAtlasAudio(page, path);
  await page.clock.install({ time: 0 });
  await page.clock.pauseAt(0);
}
async function a3Signal(page: Page, signal: 'voices' | 'start' | 'error', index?: number) {
  await page.evaluate(({ signal, index }) => Reflect.get(window, 'a3Control')[signal](index), { signal, index });
}
async function a3Snapshot(page: Page) {
  return page.evaluate(() => Reflect.get(window, 'a3Control').snapshot());
}
async function a3Expired(page: Page) {
  await expect(audioButton(page)).toHaveAccessibleName('Play pronunciation');
  await expect(audioButton(page)).toHaveAttribute('aria-busy', 'false');
  await expect(page.locator('[data-pronunciation-lemma] [role="status"]')).toHaveText('Audio did not start. Try again.');
}

test.describe('#10706 A3 injected startup controls:', () => {
  for (const scenario of ['D02 preactivation empty', 'D03 repeated empty', 'D04 voice before boundary', 'D05 voice after boundary', 'D06 cancel', 'D07 supersession', 'D08 stale retry', 'D09 speech never starts', 'D10 start at 9999', 'D11 duplicate voices', 'D12 error and retry']) {
    test(scenario, async ({ page }) => {
      const supersession = scenario.startsWith('D07');
      await a3SpeechControl(
        page,
        ['D08', 'D09', 'D10', 'D12'].some((id) => scenario.startsWith(id)),
        false,
        supersession ? STATIC_ATLAS_AUDIO_PATH : undefined,
      );
      const before = await audioLearningState(page);
      if (scenario.startsWith('D02')) {
        await page.evaluate(() => speechSynthesis.dispatchEvent(new Event('voiceschanged')));
        await page.clock.runFor(20000);
        expect((await a3Snapshot(page)).count).toBe(0);
      }
      await audioButton(page).click();
      await expect(audioButton(page)).toHaveAttribute('aria-busy', 'true');
      if (scenario.startsWith('D03')) {
        for (const elapsed of [3000, 4000, 2999]) {
          await page.clock.runFor(elapsed);
          await page.evaluate(() => speechSynthesis.dispatchEvent(new Event('voiceschanged')));
          await expect(audioButton(page)).toHaveAttribute('aria-busy', 'true');
        }
      } else await page.clock.runFor(9999);
      if (scenario.startsWith('D04') || scenario.startsWith('D11')) {
        await a3Signal(page, 'voices');
        if (scenario.startsWith('D11')) await a3Signal(page, 'voices');
        expect((await a3Snapshot(page)).count).toBe(1);
      }
      if (scenario.startsWith('D04') || scenario.startsWith('D10')) {
        await a3Signal(page, 'start');
        expect((await a3Snapshot(page)).selected).toEqual([{ text: 'або́', lang: 'uk-UA', voice: 'A3 injected Ukrainian' }]);
        await page.clock.runFor(20000);
        await expect(audioButton(page)).toHaveAttribute('aria-busy', 'false');
        await expect(audioButton(page)).toHaveAccessibleName('Stop pronunciation');
        await expect(page.locator('[data-pronunciation-lemma] [role="status"]')).toBeEmpty();
      } else if (scenario.startsWith('D06') || supersession) {
        if (supersession) {
          await page.evaluate(() => window.dispatchEvent(new PageTransitionEvent('pagehide')));
          // The server-rendered button stays in the DOM while its controller is detached.
          await audioButton(page).dispatchEvent('click');
          await expect(audioButton(page)).toHaveAttribute('aria-busy', 'false');
          await page.evaluate(() => window.dispatchEvent(new PageTransitionEvent('pageshow')));
        } else {
          await audioButton(page).click();
        }
        await page.clock.runFor(20000);
        await a3Signal(page, 'voices');
        expect((await a3Snapshot(page)).count).toBe(0);
        await expect(audioButton(page)).toHaveAccessibleName('Play pronunciation');
        await expect(page.locator('[data-pronunciation-lemma] [role="status"]')).toBeEmpty();
        if (supersession) {
          await audioButton(page).click();
          expect((await a3Snapshot(page)).count).toBe(1);
        }
      } else if (scenario.startsWith('D12')) {
        await a3Signal(page, 'error');
        await expect(page.locator('[data-pronunciation-lemma] [role="status"]')).toHaveText('Audio unavailable. Try again.');
        await audioButton(page).click();
        await page.clock.runFor(9999);
        await expect(audioButton(page)).toHaveAttribute('aria-busy', 'true');
        await page.clock.runFor(1);
        await a3Expired(page);
      } else {
        await expect(audioButton(page)).toHaveAttribute('aria-busy', 'true');
        await page.clock.runFor(1);
        await a3Expired(page);
        if (scenario.startsWith('D05')) {
          await a3Signal(page, 'voices');
          expect((await a3Snapshot(page)).count).toBe(0);
        }
        if (scenario.startsWith('D08')) {
          await audioButton(page).click();
          await a3Signal(page, 'start', 0);
          await expect(audioButton(page)).toHaveAttribute('aria-busy', 'true');
          await page.clock.runFor(9999);
          await expect(audioButton(page)).toHaveAttribute('aria-busy', 'true');
          await page.clock.runFor(1);
          await a3Expired(page);
          expect((await a3Snapshot(page)).cancels).toBe(2);
        }
        if (scenario.startsWith('D09')) expect((await a3Snapshot(page)).cancels).toBe(1);
        if (scenario.startsWith('D11')) expect((await a3Snapshot(page)).count).toBe(1);
      }
      expect(await audioLearningState(page)).toEqual(before);
    });
  }
});

async function a3MediaSignal(page: Page, action: 'resolve' | 'reject' | 'error', index = 0) {
  await page.evaluate(({ action, index }) => Reflect.get(window, 'a3Media').signal(action, index), { action, index });
}
test.describe('#10706 A3 injected media controls:', () => {
  for (const settlement of ['resolve', 'reject'] as const) {
    test(`D13 stalled media expiry and late ${settlement} cannot affect retry`, async ({ page }) => {
      await a3SpeechControl(page, true, true);
      const before = await audioLearningState(page);
      await audioButton(page).click();
      await page.clock.runFor(9999);
      await expect(audioButton(page)).toHaveAttribute('aria-busy', 'true');
      await page.clock.runFor(1);
      await a3Expired(page);
      expect(await page.evaluate(() => Reflect.get(window, 'a3Media').snapshot())).toEqual([{ paused: true, time: 0 }]);
      await audioButton(page).click();
      await a3MediaSignal(page, settlement);
      await page.clock.runFor(9999);
      await expect(audioButton(page)).toHaveAttribute('aria-busy', 'true');
      expect((await a3Snapshot(page)).count).toBe(0);
      await page.clock.runFor(1);
      await a3Expired(page);
      expect(await audioLearningState(page)).toEqual(before);
    });
  }
  test('D13 media resolved at 9999 survives startup boundary', async ({ page }) => {
    await a3SpeechControl(page, true, true);
    const before = await audioLearningState(page);
    await audioButton(page).click();
    await page.clock.runFor(9999);
    await a3MediaSignal(page, 'resolve');
    await page.clock.runFor(20000);
    await expect(audioButton(page)).toHaveAccessibleName('Stop pronunciation');
    await expect(audioButton(page)).toHaveAttribute('aria-busy', 'false');
    await expect(page.locator('[data-pronunciation-lemma] [role="status"]')).toBeEmpty();
    expect(await audioLearningState(page)).toEqual(before);
  });
});

// F1 fault injection proves error handling in the built consumer, not native speech quality.
test('F1 CDN media failure plus throwing speech fallback reports error promptly and preserves learning state', async ({ page }) => {
  const uncaught: string[] = [];
  page.on('pageerror', (error) => uncaught.push(error.message));
  await observePracticeAudio(page, true);
  await page.addInitScript(() => {
    let faults = 0;
    Reflect.set(window, 'f1SpeechFaults', () => faults);
    speechSynthesis.getVoices = () => { faults++; throw new Error('F1 injected catalog failure'); };
  });
  await page.route('**/audio/pronunciation/manifest.json', (route) => route.fulfill({ json: {
    schemaVersion: 1, entries: { 'або': { file: AUDIO_FILE } },
  } }));
  let requests = 0;
  await page.route(`**/${AUDIO_FILE}`, (route) => {
    requests++;
    return requests === 1 ? route.fulfill({ status: 404, body: '' })
      : route.fulfill({ path: AUDIO_FIXTURE, contentType: 'audio/wav' });
  });
  await openAtlasAudio(page);
  const before = await audioLearningState(page);
  await audioButton(page).click();
  await expect(page.locator('[data-pronunciation-lemma] [role="status"]')).toHaveText('Audio unavailable. Try again.', { timeout: 3000 });
  await expect(audioButton(page)).toHaveAccessibleName('Play pronunciation');
  await expect(audioButton(page)).toHaveAttribute('aria-busy', 'false');
  expect(await audioLearningState(page)).toEqual(before);
  expect(uncaught).toEqual([]);
  // The locked build selects CDN fallback only when this build input is nonempty.
  expect(await page.evaluate(() => Reflect.get(window, 'f1SpeechFaults')())).toBe(process.env.PUBLIC_AUDIO_CDN_URL ? 1 : 0);
  await audioButton(page).click();
  await nativePlaying(page);
  await audioButton(page).click();
  await expect.poll(() => page.evaluate(() => {
    const record = window.practiceAudioProbe.media.at(-1)!;
    return { paused: record.element.paused, time: record.element.currentTime, stopped: record.events.includes('pause()') };
  })).toEqual({ paused: true, time: 0, stopped: true });
  await expect(audioButton(page)).toHaveAccessibleName('Play pronunciation');
  expect(await audioLearningState(page)).toEqual(before);
  expect(uncaught).toEqual([]);
  await test.info().attach('f1-browser-control.json', { body: JSON.stringify({ requests, uncaught, media: await page.evaluate(() => window.practiceAudioProbe.media.map((record) => ({ src: record.element.src, events: record.events, promises: record.promises }))) }), contentType: 'application/json' });
});



for (const viewport of [{ width: 1280, height: 800 }, { width: 390, height: 844 }]) {
  test(`item report keeps its public identity through grading at ${viewport.width}px (#10704)`, async ({ page }) => {
    await page.setViewportSize(viewport);
    await page.addInitScript(() => localStorage.setItem('lu-learner-level', 'B1'));
    await page.goto('/practice/');
    await page.evaluate(() => localStorage.setItem('private-report-test-progress', 'private-answer-sentinel'));
    await page.locator('button[data-mode="paronym"]').click();
    const report = page.locator('.lexicon-practice-stage .practice-report');
    await expect(report).toBeVisible();
    const action = report.getByRole('button');
    await action.focus();
    await page.keyboard.press('Enter');
    await expect(report).toContainText(/public on GitHub|публічним на GitHub/);
    const link = report.getByRole('link');
    const href = (await link.getAttribute('href'))!;
    const url = new URL(href);
    expect(url.origin + url.pathname).toBe('https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/new');
    expect(url.searchParams.get('template')).toBe('');
    const body = url.searchParams.get('body')!;
    expect(body.split('\n').map((line) => line.split(': ')[0])).toEqual(['deck', 'version', 'digest', 'item', 'type', 'interface-locale', 'public-prompt-reference-id']);
    expect(body).not.toMatch(/private-report-test-progress|private-answer-sentinel/);
    expect(body.split('\n')).toContain('type: paronym');
    const item = decodeURIComponent(body.split('\n').find((line) => line.startsWith('item: '))!.slice('item: '.length));
    expect(item).toMatch(/^[^:]+:paronym:.+$/u);
    await page.getByTestId('practice-paronym').locator('.mc-opt').first().click();
    await expect(page.getByTestId('practice-paronym-feedback')).toBeVisible();
    const atlasHref = await page.getByTestId('practice-paronym').locator('a[href^="/lexicon/"]').getAttribute('href');
    const lemmaId = decodeURIComponent(new URL(atlasHref!, page.url()).pathname.split('/')[2]);
    expect(item.split(':').slice(0, 2)).toEqual([lemmaId, 'paronym']);
    await expect(link).toHaveAttribute('href', href);
    expect(await action.evaluate((element) => element.getBoundingClientRect().height)).toBeGreaterThanOrEqual(44);
    await page.context().route('https://github.com/**', (route) => route.fulfill({ status: 200, contentType: 'text/plain', body: 'Navigation intercepted. No issue submitted.' }));
    const popupPromise = page.waitForEvent('popup');
    await link.focus();
    await page.keyboard.press('Enter');
    const popup = await popupPromise;
    await popup.waitForLoadState();
    expect(popup.url()).toBe(href);
    await expect(popup.locator('body')).toContainText('No issue submitted.');
    await popup.close();
  });
}
