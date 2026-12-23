// The twelve eras that the biographies and history share. See README.md here.
import { z } from 'astro/zod';
import data from '../../data/history/eras.json';

const text = z.string().trim().min(1);
const id = z.string().regex(/^[a-z][a-z0-9-]*$/);
const mark = z.enum(['lozenge', 'ram', 'grid', 'wind', 'paper', 'tulips', 'ridge', 'oak']);
const eraSchema = z
  .strictObject({
    id,
    name: text,
    years: text,
    line: text,
    // The museum object behind the drawing.
    art: z.strictObject({ object: text, url: z.url({ protocol: /^https$/ }) }).optional(),
    // War, terror, famine and occupation: no ornament. Every other era has a mark.
    quiet: z.literal(true).optional(),
    mark: mark.optional(),
    stages: z.array(z.strictObject({ id, from: z.int(), name: text })).nonempty(),
  })
  .refine((era) => Boolean(era.quiet) !== Boolean(era.mark), {
    message: 'An era is either quiet or has a mark',
  });
export type Era = z.infer<typeof eraSchema>;

export function parseEras(input: unknown): Era[] {
  const eras = z.array(eraSchema).nonempty().parse(input);
  const stages = eras.flatMap((era) => era.stages);
  if (new Set(eras.map((era) => era.id)).size !== eras.length) throw new Error('Duplicate era');
  if (new Set(stages.map((stage) => stage.id)).size !== stages.length)
    throw new Error('Duplicate stage');
  if (stages.some((stage, i) => i && stage.from <= stages[i - 1].from))
    throw new Error('Eras and stages must follow each other in time');
  return eras;
}

export const eras = parseEras(data);

/** The stage a year falls into. Years before our era are negative. */
export function stageOf(year: number): string {
  const stages = eras.flatMap((era) => era.stages);
  return (stages.findLast((stage) => stage.from <= year) ?? stages[0]).id;
}

/** The era of a year, for a link from a history lesson back to its era. */
export function eraOf(year: number): Era {
  const stage = stageOf(year);
  return eras.find((era) => era.stages.some((s) => s.id === stage))!;
}

export const eraHref = (era: Pick<Era, 'id'>) => '/hist/era/' + era.id + '/';
