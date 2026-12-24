import type { AxeBuilder } from '@axe-core/playwright';
import type { Page } from '@playwright/test';

/**
 * Everything `axe` reports against the page as it is now.
 *
 * Two settings make a scan more than twice as fast with the same findings (#13671). axe lists only violations
 * instead of every element that passed. And it opens no second tab to join the results of frames, unless the
 * page has frames: "legacy mode" cannot look into frames of another origin.
 */
export async function axeViolations(page: Page, axe: AxeBuilder) {
  const { violations } = await axe
    .options({ resultTypes: ['violations'] })
    .setLegacyMode(page.frames().length === 1)
    .analyze();
  return violations;
}
