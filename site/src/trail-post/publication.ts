import { z } from 'astro/zod';

// Keep timestamps round-trippable through Date and valid as Atom date constructs.
const instant = z.iso
  .datetime({ offset: true })
  .refine(
    (value) =>
      /T\d\d:\d\d:\d\d(?:\.\d{1,3})?(?:Z|[+-]\d\d:\d\d)$/.test(value) &&
      Number.isFinite(Date.parse(value)),
    'Expected RFC 3339 timestamp with seconds and offset',
  );
export const text = z
  .string()
  .trim()
  .min(1)
  .regex(/^[\t\n\r\u0020-\uD7FF\uE000-\uFFFD\u{10000}-\u{10FFFF}]+$/u, 'Invalid XML character');

export const publication = z
  .strictObject({
    published: instant,
    updated: instant.optional(),
    en_title: text,
    uk: text,
    en: text,
  })
  .refine(({ published, updated }) => !updated || Date.parse(updated) >= Date.parse(published), {
    path: ['updated'],
    message: 'Revision precedes publication',
  });
