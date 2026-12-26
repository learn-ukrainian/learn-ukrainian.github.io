// Makes a film from a folder: film.json (the scenes), text.css (where the text stands), drawings and free recordings.
//
//   node site/scripts/videos/render.mjs site/scripts/videos/sofia-walls --out /tmp/film            both formats
//   node site/scripts/videos/render.mjs site/scripts/videos/sofia-walls --out /tmp/film --format tall
//   node site/scripts/videos/render.mjs site/scripts/videos/sofia-walls --out /tmp/film --sheet    frames with times only
//   node site/scripts/videos/render.mjs site/scripts/videos/sofia-walls --check                    text and pace only
//
// Needs Chrome and ffmpeg. sofia-walls/film.json is the example to copy; docs/design/own-videos.md says what we make
// and why. A film lasts 60 to 90 seconds unless its file says otherwise: "lasts": [20, 40]. Films are never committed.
import { execFileSync, spawn, spawnSync } from 'node:child_process';
import { existsSync } from 'node:fs';
import { mkdir, readFile, rm, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { parseArgs } from 'node:util';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO = path.resolve(HERE, '../../..');
export const SIZES = { wide: [1920, 1080], tall: [1080, 1920] };
const LIMIT_MB = 20;
// Learners read more slowly than native speakers: 12 characters a second after a moment to find the line.
export const readingTime = (say) => Math.max(2.5, 0.8 + say.length / 12);

/** A file of the repository, from Git when this checkout leaves it out. */
const tracked = async (file) =>
  existsSync(path.join(REPO, file))
    ? readFile(path.join(REPO, file))
    : execFileSync('git', ['show', `HEAD:${file}`], { cwd: REPO, maxBuffer: 64e6 });

const plain = (html) =>
  html
    .replace(/<[^>]+>/g, '')
    .replace(/&nbsp;|\u00a0|\u202f/g, ' ')
    .replace(/&amp;/g, '&')
    .replace(/&quot;/g, '"')
    .replace(/\s+/g, ' ')
    .trim();

const texts = (value) =>
  typeof value === 'string' ? [plain(value)] : value && typeof value === 'object' ? Object.values(value).flatMap(texts) : [];

/** Lines of the whole film with their times, in the order in which they are read. */
export function timedLines(film) {
  let start = 0;
  return film.shots
    .flatMap((shot) => {
      const from = start;
      start += shot.seconds;
      return (shot.text ?? []).map((line) => ({ ...line, shot: shot.id, from: from + line.at, to: from + line.at + line.for }));
    })
    .sort((a, b) => a.from - b.from);
}

export const filmLength = (film) => film.shots.reduce((sum, shot) => sum + shot.seconds, 0);

/** What is wrong with the scene file: text that the lesson does not have, text too fast to read, a wrong length. */
export function faults(film, lesson) {
  const found = [];
  const passages = texts(lesson);
  const length = filmLength(film);
  const [least, most] = film.lasts ?? [60, 90];
  if (length < least || length > most) found.push(`the film lasts ${length} s; it must last ${least} to ${most} s`);
  let start = 0;
  for (const shot of film.shots) {
    for (const line of shot.text ?? []) {
      const said = plain(line.say);
      const need = readingTime(said);
      const at = `${shot.id}, "${said}"`;
      if (!said) {
        found.push(`${shot.id}: a line without text`);
        continue;
      }
      if (line.for < need) found.push(`${at}: seen for ${line.for} s, a learner needs ${need.toFixed(1)} s`);
      if (line.at < 0 || line.at + line.for > shot.seconds + 0.001) found.push(`${at}: is seen outside its shot`);
      // A sentence cut out of a longer one may begin with a capital letter; nothing else may differ.
      const inside = said[0].toLowerCase() + said.slice(1);
      const whole = new RegExp(`(?<![\\p{L}’])(?:${RegExp.escape(said)}|${RegExp.escape(inside)})(?![\\p{L}’])`, 'u');
      if (!passages.some((p) => whole.test(p))) found.push(`${at}: the lesson does not say this`);
    }
    start += shot.seconds;
  }
  for (const format of Object.keys(SIZES)) {
    const lines = timedLines(film).filter((line) => !line.only || line.only === format);
    lines.slice(1).forEach((line, i) => {
      if (line.from < lines[i].to - 0.001) found.push(`${format}: "${line.say}" starts before "${lines[i].say}" has gone`);
    });
  }
  for (const sound of film.sound ?? []) {
    if (!sound.make && !(sound.file && sound.source && sound.licence)) found.push(`sound at ${sound.at} s: a recording needs its source and licence`);
    if (sound.fadeOut && !sound.for) found.push(`sound at ${sound.at} s: fadeOut needs "for", the length of the sound`);
  }
  return found;
}

const clock = (s) => {
  const ms = Math.round(s * 1000);
  const part = (n, size, long) => String(Math.floor(n / size)).padStart(long, '0');
  return `${part(ms, 3600000, 2)}:${part(ms % 3600000, 60000, 2)}:${part(ms % 60000, 1000, 2)}.${part(ms % 1000, 1, 3)}`;
};

export function subtitles(film) {
  const lines = timedLines(film).filter((line) => line.only !== 'tall');
  return `WEBVTT\n\n${lines.map((line, i) => `${i + 1}\n${clock(line.from)} --> ${clock(line.to)}\n${plain(line.say)}\n`).join('\n')}`;
}

/** Whose drawings and recordings the film uses. */
const credits = (film) => [...(film.credits ?? []), ...new Set((film.sound ?? []).filter((s) => s.file).map((s) => `${s.source} (${s.licence})`))];

/** What the film says and its credits, for people who read instead of watching. */
export function transcript(film) {
  const lines = timedLines(film).filter((line) => line.only !== 'tall');
  return `${[[film.title], lines.map((line) => plain(line.say)), credits(film)].map((part) => part.join('\n')).join('\n\n').trim()}\n`;
}

function run(command, args, feed) {
  return new Promise((done, fail) => {
    const child = spawn(command, args, { stdio: [feed ? 'pipe' : 'ignore', 'inherit', 'inherit'] });
    child.on('error', fail);
    child.on('exit', (code) => (code === 0 ? done() : fail(new Error(`${command} ended with code ${code}`))));
    feed?.(child.stdin);
  });
}

let stages = 0;

async function openStage(browser, dir, film, format) {
  const [width, height] = SIZES[format];
  const page = await browser.newPage({ viewport: { width, height } });
  page.on('pageerror', (error) => console.error(`page: ${error.message}`));
  const read = (file) => readFile(path.join(dir, file), 'utf8').then((text) => text.slice(text.indexOf('<svg')));
  const shots = await Promise.all(film.shots.map(async (shot) => ({ ...shot, svg: await read(shot.art[format] ?? shot.art) })));
  const wanted = new Set(shots.flatMap(({ svg }) => [...svg.matchAll(/data-include="([^"#]+)/g)].map((m) => m[1])));
  const drawings = Object.fromEntries(await Promise.all([...wanted].map(async (file) => [file, await read(file)])));
  const fonts = ['cyrillic', 'latin']
    .map((part) => `@font-face{font-family:film-${part};src:url("${pathToFileURL(path.join(HERE, `font/alegreya-${part}-500-normal.woff2`))}")}`)
    .join('');
  const css = (await Promise.all([path.join(HERE, 'stage.css'), path.join(dir, 'text.css')].map((file) => readFile(file, 'utf8')))).join('');
  // A page with a file address may load the fonts. Pages open side by side, so each has its own file.
  const html = path.join(film.work, `stage-${format}-${++stages}.html`);
  await writeFile(html, `<!doctype html><html lang="uk"><meta charset="utf-8"><style>${fonts}${css}</style><body class="${format}"><main id="stage"></main>`);
  await page.goto(pathToFileURL(html).href);
  await page.addScriptTag({ path: path.join(HERE, 'stage.js') });
  await page.evaluate(([f, name]) => window.build(f, name), [{ ...film, shots, drawings }, format]);
  return page;
}

async function checkRoom(page, format) {
  const [width, height] = SIZES[format];
  const boxes = await page.evaluate(() => window.textBoxes());
  const margin = 48;
  const cut = boxes.filter((b) => b.left < margin || b.top < margin || b.right > width - margin || b.bottom > height - margin);
  if (cut.length) throw new Error(`${format}: text outside the frame: ${JSON.stringify(cut)}`);
}

const frameAt = (page, t, options) => page.evaluate((s) => window.seek(s), t).then(() => page.screenshot(options));

async function takeFrames(browser, dir, film, format, pages, [from, to]) {
  const total = Math.round((to - from) * film.fps);
  const folder = path.join(film.work, `frames-${format}`);
  await rm(folder, { recursive: true, force: true });
  await mkdir(folder, { recursive: true });
  let next = 0;
  await Promise.all(
    Array.from({ length: pages }, async () => {
      const page = await openStage(browser, dir, film, format);
      while (next < total) {
        const n = next++;
        const name = path.join(folder, `${String(n).padStart(5, '0')}.jpg`);
        await frameAt(page, from + n / film.fps, { path: name, type: 'jpeg', quality: 96 });
      }
      await page.close();
    }),
  );
  return folder;
}

export async function mixSound(dir, film, file) {
  const length = filmLength(film);
  const inputs = [];
  const parts = [];
  (film.sound ?? []).forEach((sound, i) => {
    if (sound.make) inputs.push('-f', 'lavfi', '-i', sound.make);
    else inputs.push('-i', path.resolve(dir, sound.file));
    const chain = ['aresample=48000', 'aformat=channel_layouts=stereo'];
    if (sound.cut) chain.push(`atrim=${sound.cut[0]}:${sound.cut[1]}`, 'asetpts=PTS-STARTPTS');
    if (sound.filter) chain.push(sound.filter);
    if (sound.for) chain.push(`atrim=0:${sound.for}`);
    if (sound.fadeIn) chain.push(`afade=t=in:d=${sound.fadeIn}`);
    if (sound.fadeOut) chain.push(`afade=t=out:st=${sound.for - sound.fadeOut}:d=${sound.fadeOut}`);
    chain.push(`volume=${sound.gain ?? 0}dB`, `adelay=${Math.round(sound.at * 1000)}:all=1`);
    parts.push(`[${i}:a]${chain.join(',')}[s${i}]`);
  });
  if (!parts.length) return false;
  const names = parts.map((_, i) => `[s${i}]`).join('');
  const mix = `${names}amix=inputs=${parts.length}:normalize=0:duration=longest,apad,atrim=0:${length}[out]`;
  const raw = `${file}.raw.wav`;
  await run('ffmpeg', ['-v', 'error', '-y', ...inputs, '-filter_complex', `${parts.join(';')};${mix}`, '-map', '[out]', '-ar', '48000', '-c:a', 'pcm_f32le', raw]);
  // Measure once, then bring every film to the same loudness: -20 LUFS, quiet beside other films but clear on a phone.
  const goal = 'loudnorm=I=-20:LRA=11:TP=-1.5';
  const heard = spawnSync('ffmpeg', ['-hide_banner', '-i', raw, '-af', `${goal}:print_format=json`, '-f', 'null', '-'], { encoding: 'utf8' }).stderr;
  const is = JSON.parse(heard.slice(heard.lastIndexOf('{'), heard.lastIndexOf('}') + 1));
  const known = `measured_I=${is.input_i}:measured_LRA=${is.input_lra}:measured_TP=${is.input_tp}:measured_thresh=${is.input_thresh}:offset=${is.target_offset}`;
  await run('ffmpeg', ['-v', 'error', '-y', '-i', raw, '-af', `${goal}:${known}`, '-ar', '48000', file]);
  await rm(raw);
  return true;
}

async function encode(film, folder, sound, file, [from, to]) {
  await run('ffmpeg', [
    ...['-v', 'error', '-y', '-framerate', film.fps, '-i', path.join(folder, '%05d.jpg')],
    ...(sound ? ['-ss', from, '-t', to - from, '-i', sound] : []),
    ...['-c:v', 'libx264', '-preset', 'slow', '-tune', 'animation', '-crf', film.crf ?? 23, '-maxrate', '5M', '-bufsize', '10M'],
    ...['-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709'],
    ...['-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', '-metadata', `title=${film.title}`, '-metadata', `comment=${credits(film).join(' · ')}`, file],
  ].map(String));
}

/** The moments worth looking at: each change of scene and the beginning, middle and end of every line. */
export function moments(film, format) {
  const out = new Set();
  let start = 0;
  for (const shot of film.shots) {
    if (shot.fade && start) out.add(start - shot.fade / 2);
    out.add(start + 0.1);
    for (const line of (shot.text ?? []).filter((l) => !l.only || l.only === format)) {
      out.add(start + line.at + 0.5);
      out.add(start + line.at + line.for - 0.4);
    }
    for (const cue of shot.cues ?? [shot.seconds / 2]) out.add(start + cue);
    start += shot.seconds;
  }
  out.add(start - 0.05);
  const times = [...out].filter((t) => t >= 0).sort((a, b) => a - b);
  return times.filter((t, i) => i === 0 || t - times[i - 1] > 0.25);
}

async function makeSheets(browser, dir, film, format, pages, out) {
  const { default: sharp } = await import('sharp');
  const [w, h] = format === 'wide' ? [640, 360] : [324, 576];
  const columns = format === 'wide' ? 3 : 6;
  const rows = format === 'wide' ? 4 : 2;
  const times = moments(film, format);
  const cells = [];
  let next = 0;
  const work = async (_, n) => {
    const page = await openStage(browser, dir, film, format);
    if (n === 0) await checkRoom(page, format);
    while (next < times.length) {
      const at = next++;
      const t = times[at];
      const label = Buffer.from(`<svg width="${w}" height="26"><rect width="100%" height="100%" fill="#fff"/><text x="6" y="19" font-family="sans-serif" font-size="17">${t.toFixed(1)} s</text></svg>`);
      const picture = await sharp(await frameAt(page, t, { type: 'jpeg', quality: 95 })).resize(w, h).toBuffer();
      cells[at] = [picture, label];
    }
    await page.close();
  };
  await Promise.all(Array.from({ length: pages }, work));
  const size = columns * rows;
  for (let n = 0; n * size < cells.length; n++) {
    const parts = cells.slice(n * size, (n + 1) * size).flatMap(([picture, label], i) => {
      const left = (i % columns) * (w + 8);
      const top = Math.floor(i / columns) * (h + 34);
      return [{ input: label, left, top }, { input: picture, left, top: top + 26 }];
    });
    const canvas = sharp({ create: { width: columns * (w + 8), height: rows * (h + 34), channels: 3, background: '#fff' } });
    await canvas.composite(parts).jpeg({ quality: 88 }).toFile(path.join(out, `sheet-${format}-${n + 1}.jpg`));
  }
}

async function main() {
  const { values, positionals } = parseArgs({
    allowPositionals: true,
    options: {
      out: { type: 'string' },
      format: { type: 'string' },
      check: { type: 'boolean' },
      sheet: { type: 'boolean' },
      from: { type: 'string' },
      to: { type: 'string' },
      pages: { type: 'string', default: '4' },
      help: { type: 'boolean', short: 'h' },
    },
  });
  const [dir] = positionals;
  if (values.help || !dir) {
    const head = await readFile(fileURLToPath(import.meta.url), 'utf8');
    console.log(head.split('\nimport ')[0].replace(/^\/\/ ?/gm, ''));
    process.exit(values.help ? 0 : 2);
  }
  const film = JSON.parse(await readFile(path.join(dir, 'film.json'), 'utf8'));
  const lesson = JSON.parse(await tracked(film.lesson));
  const found = faults(film, lesson);
  if (found.length) {
    console.error(found.join('\n'));
    process.exit(1);
  }
  console.log(`${film.title}: ${filmLength(film)} s, ${timedLines(film).length} lines, text and pace in order`);
  if (values.check) return;
  if (!values.out) throw new Error('name a folder with --out');

  const out = path.resolve(values.out);
  film.work = path.join(out, 'work');
  await mkdir(film.work, { recursive: true });
  const formats = values.format ? [values.format] : Object.keys(SIZES);
  const span = [Number(values.from ?? 0), Number(values.to ?? filmLength(film))];
  const { launchHardenedChromium } = await import('../../e2e/support/hardened-browser.mjs');
  const browser = await launchHardenedChromium();
  try {
    if (values.sheet) {
      await Promise.all(formats.map((format) => makeSheets(browser, dir, film, format, Number(values.pages), out)));
      return;
    }
    await writeFile(path.join(out, `${film.id}.uk.vtt`), subtitles(film));
    await writeFile(path.join(out, `${film.id}.uk.txt`), transcript(film));
    const track = path.join(film.work, 'sound.wav');
    const sound = (await mixSound(dir, film, track)) && track;
    for (const format of formats) {
      const page = await openStage(browser, dir, film, format);
      await checkRoom(page, format);
      for (const [i, t] of (film.stills?.[format] ?? []).entries()) {
        await frameAt(page, t, { path: path.join(out, `${film.id}-${format}-still-${i + 1}.png`), type: 'png' });
      }
      await page.close();
      const folder = await takeFrames(browser, dir, film, format, Number(values.pages), span);
      const file = path.join(out, `${film.id}-${format}.mp4`);
      await encode(film, folder, sound, file, span);
      await rm(folder, { recursive: true });
      const mb = (await readFile(file)).length / 1e6;
      console.log(`${file}: ${mb.toFixed(1)} MB`);
      if (mb >= LIMIT_MB) throw new Error(`${file} is over ${LIMIT_MB} MB`);
    }
  } finally {
    await browser.close();
  }
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) await main();
