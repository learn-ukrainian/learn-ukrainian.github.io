/**
 * Guard test for the Trail Post A1 private preview string table.
 *
 * Defect classes caught:
 * 1. Missing or empty Ukrainian/English partner or mismatched table key.
 * 2. Stress mark (combining acute U+0301 or grave U+0300, including precomposed
 *    forms exposed by NFD) leaked into interface text.
 * 3. Latin homoglyph or letter mixed inside a Cyrillic word token.
 * 4. Fragment-concatenation template placeholder (`{...}`) embedded in a string.
 */

import { describe, expect, test } from 'vitest';
import {
  TRAIL_POST_STRINGS,
  type TrailPostStringKey,
} from '@site/src/trail-post/strings';

const STRESS_MARKS_RE = /[\u0300\u0301]/;
const WORD_TOKEN_RE = /[\p{Script=Cyrillic}\p{Script=Latin}\p{M}'’]+/gu;
const HAS_CYRILLIC_RE = /\p{Script=Cyrillic}/u;
const HAS_LATIN_RE = /\p{Script=Latin}/u;
const SINGLE_LATIN_HOMOGLYPH_RE = /^[aieocpxyAIEOCPXY]$/;
const TEMPLATE_PLACEHOLDER_RE = /\{[^}]*\}/;

describe('Trail Post A1 preview strings', () => {
  test('rejects empty/missing partners, stress marks, mixed Latin-in-Cyrillic words, and template placeholders', () => {
    const keys = Object.keys(TRAIL_POST_STRINGS) as TrailPostStringKey[];
    expect(keys.length).toBeGreaterThan(0);

    for (const key of keys) {
      const entry = TRAIL_POST_STRINGS[key];

      expect(entry.key, `mismatched key property for ${key}`).toBe(key);
      expect(typeof entry.uk, `missing Ukrainian partner for ${key}`).toBe('string');
      expect(typeof entry.en, `missing English partner for ${key}`).toBe('string');
      expect(entry.uk.trim().length, `empty Ukrainian partner for ${key}`).toBeGreaterThan(0);
      expect(entry.en.trim().length, `empty English partner for ${key}`).toBeGreaterThan(0);
      expect(entry.where.trim().length, `empty placement for ${key}`).toBeGreaterThan(0);

      const ukNfd = entry.uk.normalize('NFD');
      const enNfd = entry.en.normalize('NFD');
      expect(
        STRESS_MARKS_RE.test(ukNfd),
        `stress mark found in Ukrainian UI string "${key}": ${entry.uk}`,
      ).toBe(false);
      expect(
        STRESS_MARKS_RE.test(enNfd),
        `stress mark found in English UI string "${key}": ${entry.en}`,
      ).toBe(false);

      expect(
        TEMPLATE_PLACEHOLDER_RE.test(entry.uk),
        `template placeholder found in Ukrainian UI string "${key}": ${entry.uk}`,
      ).toBe(false);
      expect(
        TEMPLATE_PLACEHOLDER_RE.test(entry.en),
        `template placeholder found in English UI string "${key}": ${entry.en}`,
      ).toBe(false);

      const tokens = ukNfd.match(WORD_TOKEN_RE) ?? [];
      for (const token of tokens) {
        const hasMixedScripts = HAS_CYRILLIC_RE.test(token) && HAS_LATIN_RE.test(token);
        expect(
          hasMixedScripts,
          `Latin letter found inside Cyrillic word "${token.normalize('NFC')}" in "${key}"`,
        ).toBe(false);
        expect(
          SINGLE_LATIN_HOMOGLYPH_RE.test(token),
          `standalone Latin homoglyph "${token}" found in Ukrainian string "${key}"`,
        ).toBe(false);
      }
    }
  });
});
