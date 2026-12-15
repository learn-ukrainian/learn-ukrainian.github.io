/**
 * Route-level A1 interface cue resolver for the Trail Post page frame.
 *
 * Delegates the A1 immersion boundary (`paired` through lesson 34, `uk` from
 * lesson 35) to `../reader/a1-band.ts`, the single source of truth.
 */

import { A1_UNITS } from '../../data/a1-v1-modules';
import {
  TrailPostBandError,
  getA1UkOnlyBoundary,
  loadA1ImmersionBands,
  resolveA1UiCue,
  type A1UiCueResolution,
} from '../reader/a1-band';
import { normalizeTrailPostPath } from './route-scope';

export interface A1RouteUiCueResolution extends A1UiCueResolution {
  readonly position: number | null;
}

const SLUG_TO_POSITION: ReadonlyMap<string, number> = new Map(
  A1_UNITS.flatMap((group) => group.items.map((item) => [item.slug, item.num] as const)),
);

/**
 * Resolve the Trail Post UI cue for an `/a1-v1/` or `/a1-v1/<slug>/` route.
 * Home (`/a1-v1/`) is always `paired`; lessons derive their position from
 * `A1_UNITS` and read the boundary from `reader/a1-band.ts`.
 */
export function resolveA1RouteUiCue(
  currentPath: string,
  configPath?: string,
): A1RouteUiCueResolution {
  const canonical = normalizeTrailPostPath(currentPath);
  if (canonical === '/a1-v1/') {
    const bands = loadA1ImmersionBands(configPath);
    const firstUkOnlyPosition = getA1UkOnlyBoundary(configPath);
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
    return {
      ...resolveA1UiCue(position, configPath),
      position,
    };
  }
  throw new TrailPostBandError(`Route "${canonical}" is not an A1 course route.`);
}
