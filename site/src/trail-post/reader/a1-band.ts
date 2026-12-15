import { existsSync, readFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

export type TrailPostUiCue = 'paired' | 'uk';

export interface A1ImmersionBand {
  readonly key: string;
  readonly maxModule: number;
}

export interface A1UiCueResolution {
  readonly cue: TrailPostUiCue;
  readonly bandKey: string;
  readonly firstUkOnlyPosition: number;
}

export class TrailPostBandError extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'TrailPostBandError';
  }
}

export const A1_UK_ONLY_BAND_KEY = 'a1-m35-54';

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
 * Parse the ordered A1 module bands from `IMMERSION_POLICIES["a1"]` in
 * `scripts/curriculum/pedagogy_config.py` so the UI cue boundary has one
 * canonical source of truth.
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

export function loadA1ImmersionBands(configPath = DEFAULT_PEDAGOGY_CONFIG_PATH): readonly A1ImmersionBand[] {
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
 * Return the first A1 lesson position that enters `a1-m35-54` (Ukrainian-only interface).
 */
export function getA1UkOnlyBoundary(configPath = DEFAULT_PEDAGOGY_CONFIG_PATH): number {
  const bands = loadA1ImmersionBands(configPath);
  const targetIdx = bands.findIndex((band) => band.key === A1_UK_ONLY_BAND_KEY);
  if (targetIdx === -1) {
    throw new TrailPostBandError(`Band "${A1_UK_ONLY_BAND_KEY}" not found in A1 immersion policies.`);
  }
  if (targetIdx === 0) {
    return 1;
  }
  const previousBand = bands[targetIdx - 1];
  return previousBand.maxModule + 1;
}

/**
 * Resolve Trail Post A1 interface cue mode (`paired` vs `uk`) for a 1-based lesson position.
 * Fails closed on non-integer or non-positive positions.
 */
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
  };
}

/**
 * Parse a lesson route pathname to detect A1 tracks (`a1` or `a1-v1`) and
 * return the normalized content collection ID (without leading/trailing slashes).
 */
export function parseA1LessonRoute(pathname: string): { track: 'a1' | 'a1-v1'; routeId: string } | null {
  const trimmed = pathname.replace(/^\/+|\/+$/g, '');
  if (!trimmed) return null;
  const parts = trimmed.split('/');
  const track = parts[0];
  if ((track !== 'a1' && track !== 'a1-v1') || parts.length < 2) {
    return null;
  }
  return { track, routeId: trimmed };
}
