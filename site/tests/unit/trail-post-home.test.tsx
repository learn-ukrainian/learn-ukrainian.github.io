// @vitest-environment node

import { readdirSync, readFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { describe, expect, test } from 'vitest';
import { A1_NON_MODULE_SLUGS, A1_UNITS } from '../../src/data/a1-v1-modules';
import {
  A1_GROUP_ORNAMENTS,
  A1_ORNAMENT_IDS,
  A1_ORNAMENT_PROVENANCE,
  A1_SCENE_PROVENANCE,
  TrailPostMotifError,
  buildOrnamentSpriteMarkup,
  extractDecorativeSvgInner,
} from '../../src/trail-post/art/motifs';
import { resolveA1RouteUiCue } from '../../src/trail-post/frame/a1-ui-cue';
import {
  A1_UK_ONLY_BAND_KEY,
  TrailPostBandError,
  getA1UkOnlyBoundary,
  resolveA1UiCue,
} from '../../src/trail-post/reader/a1-band';
import {
  buildTrailPostFooterLinks,
  buildTrailPostHeaderLinks,
  buildTrailPostMenuDestinations,
  isTrailPostA1HomePath,
  isTrailPostA1LessonPath,
  isTrailPostA1Path,
} from '../../src/trail-post/frame/route-scope';
import {
  TrailPostA1HomeError,
  buildA1HomeModel,
  extractPublishedA1V1Slugs,
} from '../../src/trail-post/home/a1-home-data';

const SITE_ROOT = resolve(__dirname, '../..');
const A1_V1_DOCS_DIR = join(SITE_ROOT, 'src/content/docs/a1-v1');
const TRAIL_POST_ROOT = join(SITE_ROOT, 'src/trail-post');

function readPublishedDiskSlugs(): Set<string> {
  const slugs = new Set<string>();
  for (const name of readdirSync(A1_V1_DOCS_DIR)) {
    if (!/\.mdx?$/.test(name)) continue;
    const slug = name.replace(/\.mdx?$/, '');
    if (A1_NON_MODULE_SLUGS.has(slug)) continue;
    slugs.add(slug);
  }
  return slugs;
}

function collectFilesRecursive(dir: string): string[] {
  const results: string[] = [];
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    const full = join(dir, entry.name);
    if (entry.isDirectory()) {
      results.push(...collectFilesRecursive(full));
    } else if (entry.isFile()) {
      results.push(full);
    }
  }
  return results;
}

describe('Trail Post A1 home data, art, and frame contracts', () => {
  test('derives all 8 groups, 55 lessons, bilingual titles, links, and ornaments from a1-v1-modules.ts and published pages (defect class: trail_post_a1_home_data_drift_or_wrong_ornament)', () => {
    const publishedSlugs = readPublishedDiskSlugs();
    const model = buildA1HomeModel({
      publishedSlugs,
      pageTitle: 'A1 · Перші кроки',
    });

    expect(model.levelCode).toBe('A1');
    expect(model.titleUk).toBe('Перші кроки');
    expect(model.titleEn).toBe('First steps');
    expect(model.groups).toHaveLength(A1_UNITS.length);

    const expectedTotal = A1_UNITS.reduce((sum, group) => sum + group.items.length, 0);
    expect(model.totalLessons).toBe(expectedTotal);
    expect(model.totalLessons).toBe(55);

    expect(model.firstLesson.num).toBe(1);
    expect(model.firstLesson.slug).toBe(A1_UNITS[0].items[0].slug);
    expect(model.firstLesson.href).toBe(`/a1-v1/${A1_UNITS[0].items[0].slug}/`);

    expect(model.groups.map((g) => [g.code, g.ornament])).toEqual([
      ['A1.1', 'lozenge'],
      ['A1.2', 'ram'],
      ['A1.3', 'grid'],
      ['A1.4', 'wind'],
      ['A1.5', 'paper'],
      ['A1.6', 'tulips'],
      ['A1.7', 'ridge'],
      ['A1.8', 'oak'],
    ]);

    const flattened = model.groups.flatMap((g) => g.lessons);
    expect(flattened).toHaveLength(55);
    const sourceFlattened = A1_UNITS.flatMap((g) => g.items);
    for (let i = 0; i < sourceFlattened.length; i += 1) {
      expect(flattened[i].num).toBe(sourceFlattened[i].num);
      expect(flattened[i].slug).toBe(sourceFlattened[i].slug);
      expect(flattened[i].href).toBe(`/a1-v1/${sourceFlattened[i].slug}/`);
      expect(flattened[i].titleUk).toBe(sourceFlattened[i].title);
      expect(flattened[i].titleEn).toBe(sourceFlattened[i].titleEn);
    }
  });

  test('stops the build when any listed lesson has no published page or invalid metadata (defect class: trail_post_a1_home_allows_broken_lesson_link)', () => {
    const publishedSlugs = readPublishedDiskSlugs();
    const missingOne = new Set(publishedSlugs);
    missingOne.delete('sounds-letters-and-hello');
    missingOne.delete('a1-finale');

    expect(() =>
      buildA1HomeModel({
        publishedSlugs: missingOne,
        pageTitle: 'A1 · Перші кроки',
      }),
    ).toThrow(TrailPostA1HomeError);
    expect(() =>
      buildA1HomeModel({
        publishedSlugs: missingOne,
        pageTitle: 'A1 · Перші кроки',
      }),
    ).toThrow(/sounds-letters-and-hello.*a1-finale/);

    // Draft pages in production are excluded and must also stop the build.
    const slugsWithDraft = extractPublishedA1V1Slugs(
      [...publishedSlugs].map((slug) => ({
        id: `a1-v1/${slug}.mdx`,
        data: slug === 'colors' ? { draft: true } : {},
      })),
      true,
    );
    expect(slugsWithDraft.has('colors')).toBe(false);
    expect(() =>
      buildA1HomeModel({
        publishedSlugs: slugsWithDraft,
        pageTitle: 'A1 · Перші кроки',
      }),
    ).toThrow(/colors/);

    // Unknown group code with no ornament assignment fails closed.
    expect(() =>
      buildA1HomeModel({
        units: [
          {
            unit: 'A1.9 [Невідома · Unknown]',
            items: [A1_UNITS[0].items[0]],
          },
        ],
        publishedSlugs,
        pageTitle: 'A1 · Перші кроки',
      }),
    ).toThrow(/No Trail Post ornament assignment/);
  });

  test('scopes Trail Post A1 frame strictly to /a1-v1/ and /a1-v1/<lesson>/ leaving all other routes untouched (defect class: trail_post_frame_leaks_to_non_a1_pages)', () => {
    expect(isTrailPostA1HomePath('/a1-v1/')).toBe(true);
    expect(isTrailPostA1HomePath('/a1-v1')).toBe(true);
    expect(isTrailPostA1LessonPath('/a1-v1/')).toBe(false);

    expect(isTrailPostA1LessonPath('/a1-v1/sounds-letters-and-hello/')).toBe(true);
    expect(isTrailPostA1Path('/a1-v1/sounds-letters-and-hello/')).toBe(true);

    for (const other of ['/', '/a1/', '/a1/introduction-to-ukrainian/', '/a2/', '/a2/a2-bridge/', '/b1/', '/b2/', '/lexicon/', '/practice/', '/search/', '/readings/']) {
      expect(isTrailPostA1Path(other), `expected ${other} to stay outside Trail Post A1 frame`).toBe(false);
    }
  });

  test('exposes all existing site destinations in the disclosure menu and keeps header/footer links valid (defect class: trail_post_nav_drops_existing_destinations)', () => {
    const menuHrefs = buildTrailPostMenuDestinations('/a1-v1/').map((item) => item.href);
    for (const required of [
      '/',
      '/a1-v1/',
      '/a2/',
      '/b1/',
      '/b2/',
      '/words-of-the-day/',
      '/practice/',
      '/lexicon/',
      '/bio/',
      '/search/',
      'https://github.com/learn-ukrainian/learn-ukrainian.github.io',
    ]) {
      expect(menuHrefs).toContain(required);
    }
    expect(menuHrefs).not.toContain('/readings/');

    const headerLinks = buildTrailPostHeaderLinks('/a1-v1/');
    expect(headerLinks.find((item) => item.href === '/a1-v1/')?.active).toBe(true);
    expect(buildTrailPostFooterLinks('/a1-v1/').map((item) => item.href)).toContain('/a1-v1/');
  });

  test('uses the Hutsul horse by day (Honchar 1584) and bird by night (Honchar 1695), hides decorative SVG text, and excludes the retired animal everywhere (defect class: trail_post_retired_animal_or_missing_credit_or_leaked_svg_title)', () => {
    const bendDay = readFileSync(join(TRAIL_POST_ROOT, 'art/bend-day.svg'), 'utf8');
    const bendNight = readFileSync(join(TRAIL_POST_ROOT, 'art/bend-night.svg'), 'utf8');

    expect(bendDay).toContain('Ivan Honchar Museum 1584');
    expect(bendDay).toContain('https://honchar.org.ua/collections/detail/1584');
    expect(bendDay).toContain('horse');
    expect(bendNight).toContain('Ivan Honchar Museum 1695');
    expect(bendNight).toContain('https://honchar.org.ua/collections/detail/1695');
    expect(bendNight).toContain('bird');
    expect(A1_SCENE_PROVENANCE.day.recordId).toBe('1584');
    expect(A1_SCENE_PROVENANCE.night.recordId).toBe('1695');

    // Clean decorative SVG extraction and provenance credits in motifs.ts.
    const extracted = extractDecorativeSvgInner(
      '<svg viewBox="0 0 64 64"><circle cx="32" cy="32" r="10"/></svg>',
    );
    expect(extracted).toBe('<circle cx="32" cy="32" r="10"/>');

    for (const id of A1_ORNAMENT_IDS) {
      expect(A1_ORNAMENT_PROVENANCE[id].source.length).toBeGreaterThan(0);
      expect(A1_ORNAMENT_PROVENANCE[id].url.startsWith('https://')).toBe(true);
    }

    const sprite = buildOrnamentSpriteMarkup([...A1_ORNAMENT_IDS, 'lozenge']);
    expect(sprite).toContain('aria-hidden="true"');
    const spriteLower = sprite.toLowerCase();
    for (const forbidden of ['<!--', '-->', '--!>', '<title', '</title', '<desc', '</desc']) {
      expect(spriteLower, `unexpected token ${forbidden} in ornament sprite`).not.toContain(forbidden);
    }
    for (const id of Object.values(A1_GROUP_ORNAMENTS)) {
      const matches = sprite.match(new RegExp(`id="tp-m-${id}"`, 'g')) ?? [];
      expect(matches).toHaveLength(1);
    }

    // Zero occurrences of the retired animal in any file name or content under src/trail-post/.
    const retiredPattern = new RegExp(['d', 'eer'].join(''), 'i');
    for (const filePath of collectFilesRecursive(TRAIL_POST_ROOT)) {
      expect(filePath, `retired animal in filename ${filePath}`).not.toMatch(retiredPattern);
      const text = readFileSync(filePath, 'utf8');
      expect(text, `retired animal in content of ${filePath}`).not.toMatch(retiredPattern);
    }
  });

  test('stops the build when a decorative ornament SVG contains comments, title, desc, or malformed wrapper (defect class: trail_post_svg_leaks_comment_or_metadata_into_sprite)', () => {
    const forbiddenSamples = [
      '<svg viewBox="0 0 64 64"><!-- credit --><circle cx="1" cy="1" r="1"/></svg>',
      '<svg viewBox="0 0 64 64"><!-- unclosed<circle cx="1" cy="1" r="1"/></svg>',
      '<svg viewBox="0 0 64 64"><circle cx="1" cy="1" r="1"/>--></svg>',
      '<svg viewBox="0 0 64 64"><circle cx="1" cy="1" r="1"/>--!></svg>',
      '<!-- leading --><svg viewBox="0 0 64 64"><circle cx="1" cy="1" r="1"/></svg>',
      '<svg viewBox="0 0 64 64"><title>Hidden</title><circle cx="1" cy="1" r="1"/></svg>',
      '<svg viewBox="0 0 64 64"><TITLE>Hidden</TITLE><circle cx="1" cy="1" r="1"/></svg>',
      '<svg viewBox="0 0 64 64"><desc>Details</desc><circle cx="1" cy="1" r="1"/></svg>',
      '<svg viewBox="0 0 64 64"><DESC>Details</DESC><circle cx="1" cy="1" r="1"/></svg>',
      '<svg viewBox="0 0 64 64"><circle cx="1" cy="1" r="1"/></title></svg>',
      '<svg viewBox="0 0 64 64"><circle cx="1" cy="1" r="1"/></desc></svg>',
      '<svgx viewBox="0 0 64 64"><circle cx="1" cy="1" r="1"/></svg>',
      '<circle cx="1" cy="1" r="1"/>',
    ];
    for (const badSvg of forbiddenSamples) {
      expect(() => extractDecorativeSvgInner(badSvg), badSvg).toThrow(TrailPostMotifError);
    }
  });

  test('scopes every CSS rule under [data-trail-post], sets design palette on --lu-* tokens, and leaves both extension slots empty (defect class: trail_post_css_leaks_or_missing_slots)', () => {
    const css = readFileSync(join(TRAIL_POST_ROOT, 'frame/trail-post-a1.css'), 'utf8');

    // Required day & night palette tokens from design specification.
    for (const token of [
      '--lu-bg: #faf5e8',
      '--lu-surface: #fffdf6',
      '--lu-surface-muted: #f3e7d2',
      '--lu-text: #123b35',
      '--lu-text-muted: #465e57',
      '--lu-primary: #a1341c',
      '--lu-accent: #a2351c',
      '--lu-on-accent: #fffdf6',
      '--lu-border: #616d61',
      '--tp-focus: #1146bf',
      '--lu-bg: #10232b',
      '--lu-surface: #19333b',
      '--lu-surface-muted: #264550',
      '--lu-text: #fff2d6',
      '--lu-text-muted: #c0d4cd',
      '--lu-primary: #ffb886',
      '--lu-accent: #ffb786',
      '--lu-on-accent: #12222d',
      '--lu-border: #a3b8b2',
      '--tp-focus: #ffe343',
      '@media (prefers-color-scheme: dark)',
    ]) {
      expect(css).toContain(token);
    }

    // Strip block comments and check every selector block contains [data-trail-post].
    const noComments = css.replace(/\/\*[\s\S]*?\*\//g, '');
    const selectorLines = noComments
      .split('\n')
      .map((line) => line.trim())
      .filter((line) => line.endsWith('{') && !line.startsWith('@'));
    expect(selectorLines.length).toBeGreaterThan(20);
    for (const line of selectorLines) {
      expect(line, `unscoped CSS selector: ${line}`).toContain('[data-trail-post]');
    }

    // Both documented empty extension slots and lesson .lu-content wrapper must exist.
    const homeSource = readFileSync(join(TRAIL_POST_ROOT, 'home/TrailPostA1Home.astro'), 'utf8');
    const frameSource = readFileSync(join(TRAIL_POST_ROOT, 'frame/TrailPostA1Frame.astro'), 'utf8');
    expect(homeSource).toContain('id="tp-home-resume-slot"');
    expect(homeSource).toContain('data-trail-post-slot="home-resume"');
    expect(frameSource).toContain('id="tp-lesson-saved-place-slot"');
    expect(frameSource).toContain('data-trail-post-slot="lesson-saved-place"');
    expect(frameSource).toContain('class="tp-lesson-body lu-content"');
    expect(css).toContain('--lu-blue: #6AA9FF');
  });

  test('resolves A1 UI cue boundary via reader/a1-band.ts (paired through lesson 34, uk from lesson 35) (defect class: trail_post_a1_ui_cue_boundary_wrong)', () => {
    expect(A1_UK_ONLY_BAND_KEY).toBe('a1-m35-54');
    expect(getA1UkOnlyBoundary()).toBe(35);

    expect(resolveA1UiCue(1).cue).toBe('paired');
    expect(resolveA1UiCue(34).cue).toBe('paired');
    expect(resolveA1UiCue(35)).toMatchObject({
      cue: 'uk',
      bandKey: 'a1-m35-54',
      firstUkOnlyPosition: 35,
    });
    expect(resolveA1UiCue(55).cue).toBe('uk');

    expect(resolveA1RouteUiCue('/a1-v1/')).toMatchObject({
      cue: 'paired',
      firstUkOnlyPosition: 35,
      position: null,
    });
    expect(resolveA1RouteUiCue('/a1-v1/where-from/')).toMatchObject({
      cue: 'paired',
      bandKey: 'a1-m25-34',
      firstUkOnlyPosition: 35,
      position: 34,
    });
    expect(resolveA1RouteUiCue('/a1-v1/checkpoint-places/')).toMatchObject({
      cue: 'uk',
      bandKey: 'a1-m35-54',
      firstUkOnlyPosition: 35,
      position: 35,
    });

    expect(() => resolveA1UiCue(0)).toThrow(TrailPostBandError);
    expect(() => resolveA1RouteUiCue('/a1-v1/unknown-slug/')).toThrow(TrailPostBandError);
    expect(() => resolveA1RouteUiCue('/a2/')).toThrow(TrailPostBandError);
  });
});
