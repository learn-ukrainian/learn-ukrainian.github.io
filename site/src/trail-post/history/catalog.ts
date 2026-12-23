// The published history lessons, as far as the entrance needs them.
import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
import { z } from 'astro/zod';

const text = z.string().trim().min(1);
const lessonSchema = z.object({
  published: z.literal(true),
  year: z.int(),
  title: text,
  period: text,
  // The time alone, short enough for a list, such as "1240" or "XI–XIII століття".
  when: text.optional(),
  // The main places, such as ["Київ"].
  place: z.array(text).nonempty().optional(),
  cover: z.object({ file: z.string().regex(/^[a-z0-9-]+$/) }).optional(),
  whats_new: z.object({ uk: text }),
  sections: z.array(z.object({ blocks: z.array(z.unknown()) })),
});
const mapSchema = z.object({ type: z.literal('map'), stops: z.array(z.object({ name: text })) });

const root = join(process.cwd(), 'src/data/history/lessons');

export function loadPublished(directory = root) {
  if (!existsSync(directory)) return [];
  return readdirSync(directory)
    .sort()
    .flatMap((slug) => {
      const data: unknown = JSON.parse(readFileSync(join(directory, slug, 'lesson.json'), 'utf8'));
      if (z.object({ published: z.boolean() }).parse(data).published !== true) return [];
      const lesson = lessonSchema.parse(data);
      const places = lesson.sections
        .flatMap((section) => section.blocks)
        .flatMap((block) => mapSchema.safeParse(block).data?.stops ?? [])
        .map((stop) => stop.name);
      return [{ ...lesson, slug, places }];
    })
    .sort((a, b) => a.year - b.year);
}

export function readPicture(slug: string, filename: string) {
  return readFileSync(join(root, slug, filename));
}
