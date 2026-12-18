/**
 * Defect class: retired folk lesson or reading URLs drop out of Astro's redirect
 * map or leave legacy reading cards on /readings/ (#13928, #14078).
 */
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, expect, it } from 'vitest';

const SITE_ROOT = resolve(__dirname, '../..');
const redirectsData = JSON.parse(
  readFileSync(resolve(SITE_ROOT, 'src/data/folk-legacy-redirects.json'), 'utf8'),
) as { folk: string[]; readings: string[] };
const astroConfig = readFileSync(resolve(SITE_ROOT, 'astro.config.mjs'), 'utf8');
const readingsIndex = readFileSync(resolve(SITE_ROOT, 'src/pages/readings/index.astro'), 'utf8');
const homePage = readFileSync(resolve(SITE_ROOT, 'src/pages/index.astro'), 'utf8');
const courseLayout = readFileSync(resolve(SITE_ROOT, 'src/layouts/CourseLayout.astro'), 'utf8');

describe('retired folk and readings redirect configuration (#13928, #14078)', () => {
  it('lists all 40 retired folk slugs and 43 retired reading slugs without duplicates', () => {
    expect(redirectsData.folk).toHaveLength(40);
    expect(new Set(redirectsData.folk).size).toBe(40);
    expect(redirectsData.readings).toHaveLength(43);
    expect(new Set(redirectsData.readings).size).toBe(43);
  });

  it('wires both folk and reading legacy redirects into site/astro.config.mjs', () => {
    expect(astroConfig).toContain('./src/data/folk-legacy-redirects.json');
    expect(astroConfig).toContain('legacyFolkRedirects.folk.map((slug) => [`/folk/${slug}`, \'/folk/\'])');
    expect(astroConfig).toContain('legacyFolkRedirects.readings.map((slug) => [`/readings/${slug}`, \'/readings/\'])');
  });

  it('renders /readings/ as a short rebuild notice with no reading list or search box', () => {
    expect(readingsIndex).toContain('k="readings.intro"');
    expect(readingsIndex).not.toContain('data-reading');
    expect(readingsIndex).not.toContain('id="readings-q"');
    expect(readingsIndex).not.toContain('getCollection');
  });

  it('removes retired /readings/ card from home page and header menu from CourseLayout (defect class: retired_readings_nav_leak)', () => {
    expect(homePage).not.toContain('href="/readings/"');
    expect(homePage).not.toContain('home.cardReadingsDesc');
    expect(courseLayout).not.toContain("href: '/readings/'");
  });
});
