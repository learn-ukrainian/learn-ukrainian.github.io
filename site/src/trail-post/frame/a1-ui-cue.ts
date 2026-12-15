/**
 * Canonical A1 interface cue boundary (`paired` through lesson 34, `uk` from lesson 35).
 *
 * Uses the exact `A1_UK_ONLY_BAND_KEY = 'a1-m35-54'` band boundary from the
 * A1 immersion schedule (`IMMERSION_POLICIES["a1"]`, matching `d1-a1-lesson`'s
 * `reader/a1-band.ts` naming and rule so both modules share one boundary and
 * can be merged cleanly without reading outside the site Frontend denominator).
 */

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

/**
 * Ordered A1 immersion bands matching `IMMERSION_POLICIES["a1"]`.
 * Kept in-tree under `site/` so the site never reads outside the Frontend
 * changed-path denominator (`tests/test_frontend_denominator_invariant.py`).
 */
export const A1_IMMERSION_BANDS: readonly A1ImmersionBand[] = Object.freeze([
  { key: 'a1-m01-03', maxModule: 3 },
  { key: 'a1-m04-06', maxModule: 6 },
  { key: 'a1-m07-14', maxModule: 14 },
  { key: 'a1-m15-24', maxModule: 24 },
  { key: 'a1-m25-34', maxModule: 34 },
  { key: A1_UK_ONLY_BAND_KEY, maxModule: 54 },
  { key: 'a1-m55+', maxModule: 10_000 },
]);

const SLUG_TO_POSITION: ReadonlyMap<string, number> = new Map(
  A1_UNITS.flatMap((group) => group.items.map((item) => [item.slug, item.num] as const)),
);

/**
 * First 1-based A1 lesson position entering `a1-m35-54` (Ukrainian-only interface).
 */
export function getA1UkOnlyBoundary(
  bands: readonly A1ImmersionBand[] = A1_IMMERSION_BANDS,
): number {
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
  bands: readonly A1ImmersionBand[] = A1_IMMERSION_BANDS,
): A1UiCueResolution {
  if (!Number.isInteger(position) || position < 1) {
    throw new TrailPostBandError(
      `Invalid A1 lesson position ${JSON.stringify(position)}; expected a positive integer.`,
    );
  }
  const firstUkOnlyPosition = getA1UkOnlyBoundary(bands);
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
  bands: readonly A1ImmersionBand[] = A1_IMMERSION_BANDS,
): A1UiCueResolution {
  const canonical = normalizeTrailPostPath(currentPath);
  const firstUkOnlyPosition = getA1UkOnlyBoundary(bands);
  if (canonical === '/a1-v1/') {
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
    return resolveA1UiCue(position, bands);
  }
  throw new TrailPostBandError(`Route "${canonical}" is not an A1 course route.`);
}
