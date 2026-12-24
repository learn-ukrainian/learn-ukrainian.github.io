/**
 * Scenes of the Trail Post art register, each with a drawing for day and one for night.
 *
 * `?url&no-inline` makes Vite write each drawing as its own file with a hashed name, so a page
 * carries two addresses and the browser loads only the drawing that it shows.
 */

import register from './register.json';

export type SceneId = keyof typeof register.scenes;
export interface ScenePrint { readonly src: string; readonly alt: string }

const FILES = import.meta.glob<string>(['./bend-*.svg', './scenes/*.svg', '../bio/songbook*.svg'], {
  query: '?url&no-inline',
  import: 'default',
  eager: true,
});

function print({ file, description }: { file: string; description: string }): ScenePrint {
  const src = FILES[file.startsWith('.') ? file : `./${file}`];
  if (!src) throw new Error(`The register names a scene that has no file: ${file}`);
  return { src, alt: description };
}

/** `scene('bend')` gives the address and the English description of both drawings. */
export function scene(id: SceneId): { readonly day: ScenePrint; readonly night: ScenePrint } {
  const { day, night } = register.scenes[id];
  return { day: print(day), night: print(night) };
}

const bend = scene('bend');

export const A1_SCENE_URLS = Object.freeze({ day: bend.day.src, night: bend.night.src });
