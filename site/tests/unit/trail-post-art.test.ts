// @vitest-environment node

import { readdirSync, readFileSync } from 'node:fs';
import { join, relative, resolve } from 'node:path';
import { describe, expect, test } from 'vitest';
import { buildOrnamentSpriteMarkup, type MarkId } from '../../src/trail-post/art/motifs';
import register from '../../src/trail-post/art/register.json';
import { scene, type SceneId } from '../../src/trail-post/art/scenes';

const ART = resolve(__dirname, '../../src/trail-post/art');

interface Entry {
  subject?: string;
  sources?: { object?: string; place?: string; url?: string }[];
  licence?: string;
  fits?: string;
}
type Drawing = { file?: string; description?: string };
interface Register {
  marks: Record<string, Entry & Drawing>;
  scenes: Record<string, Entry & { day?: Drawing; night?: Drawing }>;
  studies: Record<string, Entry & Drawing>;
}

const ELEMENTS = new Set(
  'svg g defs symbol use path circle ellipse rect line polyline polygon clipPath'.split(' '),
);

const NAMESPACES = ['http://www.w3.org/2000/svg', 'http://www.w3.org/1999/xlink'];
const COMMENT_OR_TAG = /<!--(?:(?!--)[^<>])*-->|<\/?([\w:-]+)((?:\s+[\w:-]+="[^"<>]*")*)\s*\/?>/g;

/**
 * What makes a drawing unsafe: anything that can run, load or lead out of the file.
 * It reads whole tags with double-quoted attributes; what does not fit that form is a fault too.
 */
function unsafeParts(svg: string): string[] {
  const found: string[] = [];
  const rest = svg.replace(COMMENT_OR_TAG, (_, element?: string, attributes = '') => {
    if (element && !ELEMENTS.has(element)) found.push(element);
    for (const [attribute, name, value] of attributes.matchAll(/([\w:-]+)="([^"]*)"/g)) {
      if (/^xmlns(:xlink)?$/.test(name) && NAMESPACES.includes(value)) continue;
      const outside = /\/\/|[&\\']|url\((?!#)/i.test(value) || (/href$/i.test(name) && !value.startsWith('#'));
      const css = name === 'style' && !/^(--[\w-]+:[#\w.%-]+(;|$))*$/.test(value);
      if (/^on/i.test(name) || outside || css) found.push(attribute);
    }
    // A space, so that the pieces around a tag cannot join into a new one.
    return ' ';
  });
  if (/[<>]/.test(rest)) found.push(rest.trim());
  return found;
}

/** Every fault of the register and its drawings, one line each. `files` maps a path from art/ to its SVG. */
function artFaults({ marks, scenes, studies }: Register, files: Record<string, string>): string[] {
  const faults: string[] = [];
  const named = new Map<string, string>();
  const drawing = (id: string, { file, description }: Drawing = {}) => {
    if (!file) return void faults.push(`${id}: no drawing`);
    if (!description?.trim()) faults.push(`${id}: no description`);
    if (!(file in files)) faults.push(`${id}: no file ${file}`);
    if (named.has(file)) faults.push(`${id}: ${file} belongs to ${named.get(file)} too`);
    named.set(file, id);
  };
  const entry = (id: string, { subject, sources, licence }: Entry) => {
    if (!subject?.trim()) faults.push(`${id}: no subject`);
    if (!licence?.trim()) faults.push(`${id}: no licence`);
    if (!sources?.length) faults.push(`${id}: no source`);
    for (const { object, place, url } of sources ?? []) {
      if (!object?.trim()) faults.push(`${id}: no object`);
      if (!place?.trim()) faults.push(`${id}: no place`);
      if (!url?.startsWith('https://')) faults.push(`${id}: no source link`);
    }
  };
  for (const [id, item] of [...Object.entries(marks), ...Object.entries(studies)]) {
    entry(id, item);
    drawing(id, item);
  }
  for (const [id, item] of Object.entries(scenes)) {
    entry(id, item);
    if (!item.fits?.trim()) faults.push(`${id}: no note where it fits`);
    drawing(`${id} by day`, item.day);
    drawing(`${id} by night`, item.night);
    if (item.day?.file && files[item.day.file] === files[item.night?.file ?? '']) {
      faults.push(`${id}: day and night are the same drawing`);
    }
  }
  for (const [file, svg] of Object.entries(files)) {
    if (!named.has(file)) faults.push(`${file}: no entry in the register`);
    for (const part of unsafeParts(svg)) faults.push(`${file}: unsafe ${part}`);
  }
  return faults;
}

function drawingsOnDisk(): Record<string, string> {
  const files: Record<string, string> = {};
  for (const folder of [ART, join(ART, '../bio')]) {
    for (const name of readdirSync(folder, { recursive: true, encoding: 'utf8' })) {
      if (name.endsWith('.svg')) {
        const path = join(folder, name);
        files[relative(ART, path)] = readFileSync(path, 'utf8');
      }
    }
  }
  return files;
}

describe('Trail Post art register', () => {
  test('every drawing has a full entry, a day and a night, and nothing that runs or loads (defect class: art_without_source_or_night)', () => {
    expect(artFaults(register, drawingsOnDisk())).toEqual([]);
  });

  test('names each fault (defect class: art_check_passes_a_bad_drawing)', () => {
    const svg = (inner: string) => `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">${inner}</svg>`;
    const full = {
      subject: 'Leaf',
      sources: [{ object: 'Egg', place: 'Kosmach', url: 'https://example.org/' }],
      licence: 'CC BY-SA 4.0',
    };
    const leaf = { ...full, file: 'leaf.svg', description: 'A leaf.' };
    const day = { file: 'mill-day.svg', description: 'A mill.' };
    const night = { file: 'mill-night.svg', description: 'A mill at night.' };
    const files = { 'leaf.svg': svg('<path d="M0 0"/>'), 'mill-day.svg': svg('<g/>'), 'mill-night.svg': svg('<g id="n"/>') };
    const good = { marks: { leaf }, scenes: { mill: { ...full, fits: 'A1.', day, night } }, studies: {} };
    expect(artFaults(good, files)).toEqual([]);

    expect(artFaults(good, { ...files, 'new.svg': svg('') })).toEqual(['new.svg: no entry in the register']);
    expect(artFaults({ ...good, scenes: { mill: { ...full, fits: 'A1.', day } } }, files)).toEqual([
      'mill by night: no drawing',
      'mill-night.svg: no entry in the register',
    ]);
    expect(artFaults(good, { ...files, 'mill-night.svg': files['mill-day.svg'] })).toEqual([
      'mill: day and night are the same drawing',
    ]);
    expect(artFaults({ ...good, marks: { leaf: { ...leaf, sources: [], licence: '' } } }, files)).toEqual([
      'leaf: no licence',
      'leaf: no source',
    ]);
    for (const bad of [
      '<script>alert(1)</script>',
      '<g onload="alert(1)"/>',
      '<g id="a"onclick="alert(1)"/>',
      '<image href="photo.png"/>',
      '<use href="https://example.org/a.svg#b"/>',
      "<use xlink:href='//example.org/a.svg#b'/>",
      '<use href="data:image/svg+xml,x"/>',
      '<path fill="url(https://example.org/a#b)"/>',
      '<path fill="url(&#104;ttps:x)"/>',
      '<style>@import "a.css";</style>',
      '<foreignObject/>',
      '<g a=1 xmlns="http://www.w3.org/2000/svg"onload="alert(1)"/>',
      `<g style="background-image:image-set('http:example.org/x.png' 1x)"/>`,
      `<g mask="image-set('x.png' 1x)"/>`,
      '<g data-a="<!--" onload="alert(1)" data-b="-->"/>',
      '<!-- --!><script>alert(1)</script><!-- -->',
    ]) {
      expect(artFaults(good, { ...files, 'leaf.svg': svg(bad) }), bad).not.toEqual([]);
    }
  });

  test('a page gets the marks it asks for and the addresses of one scene (defect class: art_register_name_does_not_load)', () => {
    const marks = Object.keys(register.marks) as MarkId[];
    for (const id of marks) {
      const sprite = buildOrnamentSpriteMarkup([id]);
      expect(sprite.match(/<symbol /g), id).toHaveLength(1);
      expect(sprite, id).toMatch(/viewBox="0 0 \d+ \d+"/);
    }
    for (const id of Object.keys(register.scenes) as SceneId[]) {
      const { day, night } = scene(id);
      expect(day.src, id).toMatch(/\.svg/);
      expect(night.src, id).toMatch(/\.svg/);
      expect(day.src, id).not.toBe(night.src);
    }
    // The Örnek study is kept with its record and stays out of every page.
    expect(marks).not.toContain('blue-rose');
  });
});
