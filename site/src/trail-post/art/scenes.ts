/**
 * Asset URLs for the Trail Post A1 river-bend scene (day: Hutsul horse,
 * Ivan Honchar Museum record 1584; night: Kosmach bird, record 1695).
 *
 * Imported via `?url` so Vite emits content-hashed static files and the
 * browser loads only the active theme's asset at a time.
 */

import bendDayUrl from './bend-day.svg?url';
import bendNightUrl from './bend-night.svg?url';

export const A1_SCENE_URLS = Object.freeze({
  day: bendDayUrl,
  night: bendNightUrl,
});
