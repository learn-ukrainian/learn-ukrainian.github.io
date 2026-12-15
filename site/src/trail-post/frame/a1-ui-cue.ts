/**
 * Canonical A1 interface cue boundary (`paired` through lesson 34, `uk` from lesson 35).
 *
 * Uses the exact `A1_UK_ONLY_BAND_KEY = 'a1-m35-54'` band boundary from
 * `scripts/curriculum/pedagogy_config.py` (matching `d1-a1-lesson`'s
 * `reader/a1-band.ts` naming and rule so both modules share one boundary and
 * can be merged cleanly).
 */

import { existsSync, readFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { A1_UNITS } from '../../data/a1-v1-modules';
import { normalizeTrailPostPath } from './route-scope';

export type TrailPostUiCue = 'paired' | 'uk';

export interface A1ImmersionBand {
  readonly key: string;
  readonly maxModule: number;
}

export interface A1UiCueResolution {
  readonly cue: TrailPostUiCue;
  readonly bandKey: string;
  readonly firstUkOnlyPosition: number;
  readonly position: number | null;
}

export class TrailPostBandError extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'TrailPostBandError';
  }
}

export const A1_UK_ONLY_BAND_KEY = 'a1-m35-54';

const SLUG_TO_POSITION: ReadonlyMap<string, number> = new Map(
  A1_UNITS.flatMap((group) => group.items.map((item) => [item.slug, item.num] as const)),
);

function resolveDefaultPedagogyConfigPath(): string {
  if (import.meta.url.startsWith('file:')) {
    const fromModule = resolve(
      dirname(fileURLToPath(import.meta.url)),
      '../../../../scripts/curriculum/pedagogy_config.py',
    );
    if (existsSync(fromModule)) return fromModule;
  }
  const fromSiteCwd = resolve(process.cwd(), '../scripts/curriculum/pedagogy_config.py');
  if (existsSync(fromSiteCwd)) return fromSiteCwd;
  const fromRepoCwd = resolve(process.cwd(), 'scripts/curriculum/pedagogy_config.py');
  if (existsSync(fromRepoCwd)) return fromRepoCwd;
  return fromSiteCwd;
}

const DEFAULT_PEDAGOGY_CONFIG_PATH = resolveDefaultPedagogyConfigPath();
const bandsCache = new Map<string, readonly A1ImmersionBand[]>();

/**
 * Parse ordered A1 bands from `IMMERSION_POLICIES["a1"]` in
 * `scripts/curriculum/pedagogy_config.py`.
 */
export function parseA1ImmersionBandsFromSource(source: string): readonly A1ImmersionBand[] {
  const startIdx = source.indexOf('IMMERSION_POLICIES');
  if (startIdx === -1) {
    throw new TrailPostBandError('IMMERSION_POLICIES not found in pedagogy_config.py.');
  }
  const a1SectionMatch = source
    .slice(startIdx)
    .match(/"a1"\s*:\s*\(([\s\S]*?)\n\s*\),\s*\n\s*"a2"\s*:/);
  if (!a1SectionMatch) {
    throw new TrailPostBandError('IMMERSION_POLICIES["a1"] block not found in pedagogy_config.py.');
  }

  const block = a1SectionMatch[1];
  const entryRe = /"key"\s*:\s*"([^"]+)"[\s\S]*?"max_module"\s*:\s*(-?[\d_]+)/g;
  const bands: A1ImmersionBand[] = [];
  for (const match of block.matchAll(entryRe)) {
    const key = match[1];
    const maxModule = Number(match[2].replace(/_/g, ''));
    if (!Number.isInteger(maxModule) || maxModule < 0) continue;
    bands.push({ key, maxModule });
  }

  if (bands.length === 0) {
    throw new TrailPostBandError('No positive A1 immersion bands parsed from pedagogy_config.py.');
  }
  return Object.freeze(bands);
}

export function loadA1ImmersionBands(
  configPath = DEFAULT_PEDAGOGY_CONFIG_PATH,
): readonly A1ImmersionBand[] {
  const cached = bandsCache.get(configPath);
  if (cached) return cached;

  let source: string;
  try {
    source = readFileSync(configPath, 'utf8');
  } catch (error) {
    throw new TrailPostBandError(
      `Unable to read A1 immersion bands from ${configPath}: ${error instanceof Error ? error.message : String(error)}`,
    );
  }

  const parsed = parseA1ImmersionBandsFromSource(source);
  bandsCache.set(configPath, parsed);
  return parsed;
}

/**
 * First 1-based A1 lesson position entering `a1-m35-54` (Ukrainian-only interface).
 */
export function getA1UkOnlyBoundary(configPath = DEFAULT_PEDAGOGY_CONFIG_PATH): number {
  const bands = loadA1ImmersionBands(configPath);
  const targetIdx = bands.findIndex((band) => band.key === A1_UK_ONLY_BAND_KEY);
  if (targetIdx === -1) {
    throw new TrailPostBandError(
      `Band "${A1_UK_ONLY_BAND_KEY}" not found in A1 immersion policies.`,
    );
  }
  if (targetIdx === 0) return 1;
  return bands[targetIdx - 1].maxModule + 1;
}

export function resolveA1UiCue(
  position: number,
  configPath = DEFAULT_PEDAGOGY_CONFIG_PATH,
): A1UiCueResolution {
  if (!Number.isInteger(position) || position < 1) {
    throw new TrailPostBandError(
      `Invalid A1 lesson position ${JSON.stringify(position)}; expected a positive integer.`,
    );
  }
  const bands = loadA1ImmersionBands(configPath);
  const firstUkOnlyPosition = getA1UkOnlyBoundary(configPath);
  const matched = bands.find((band) => position <= band.maxModule) ?? bands[bands.length - 1];
  const cue: TrailPostUiCue = position >= firstUkOnlyPosition ? 'uk' : 'paired';
  return {
    cue,
    bandKey: matched.key,
    firstUkOnlyPosition,
    position,
  };
}

/**
 * Resolve the Trail Post UI cue for an `/a1-v1/` or `/a1-v1/<slug>/` route.
 * Home (`/a1-v1/`) is always `paired`; lessons derive their position from `A1_UNITS`.
 */
export function resolveA1RouteUiCue(
  currentPath: string,
  configPath = DEFAULT_PEDAGOGY_CONFIG_PATH,
): A1UiCueResolution {
  const canonical = normalizeTrailPostPath(currentPath);
  const firstUkOnlyPosition = getA1UkOnlyBoundary(configPath);
  if (canonical === '/a1-v1/') {
    const bands = loadA1ImmersionBands(configPath);
    return {
      cue: 'paired',
      bandKey: bands[0].key,
      firstUkOnlyPosition,
      position: null,
    };
  }
  const parts = canonical.replace(/^\/+|\/+$/g, '').split('/');
  if (parts.length === 2 && parts[0] === 'a1-v1') {
    const position = SLUG_TO_POSITION.get(parts[1]);
    if (position === undefined) {
      throw new TrailPostBandError(
        `A1 lesson route "${canonical}" is not listed in site/src/data/a1-v1-modules.ts.`,
      );
    }
    return resolveA1UiCue(position, configPath);
  }
  throw new TrailPostBandError(`Route "${canonical}" is not an A1 course route.`);
}
