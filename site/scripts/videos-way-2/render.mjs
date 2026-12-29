import { Buffer } from 'node:buffer';
import console from 'node:console';
import process from 'node:process';
import { execFileSync, spawn } from 'node:child_process';
import { once } from 'node:events';
import { readFile, writeFile, mkdir, stat } from 'node:fs/promises';
import { basename, join, resolve } from 'node:path';
import { pipeline } from 'node:stream/promises';
import { parseArgs } from 'node:util';
import { launchHardenedChromium } from '../../e2e/support/hardened-browser.mjs';
import { pickLanguage, timeEdition } from './timing.mjs';
import { makePlayer } from './player.mjs';

const help = `Render a local illustrated film with Playwright, Chrome and ffmpeg.
Use for timed scenes and stills. The narrator can be a checked synthetic take.

node render.mjs [--scene scenes/sofia.json] [--language uk|en] [--format wide|upright] [options]
  --scene FILE   JSON timeline (default scenes/sofia.json beside the script)
  --language L   uk (default) or en, for the words on screen and the timing
  --format NAME  wide (1920×1080, default) or upright (1080×1920)
  --out DIR      output directory (default current directory, replaces same names)
  --pages N      simultaneous capture pages, 1–6 (default 4)
  --voice FILE   aligned narration WAV, starting at zero (default no narrator)
  --silent       movie without any audio track, for a later mix with --score
  --sheet        contact sheet at changes and cue midpoints instead of a movie
  --score        add the scene's music to both full MP4s in --out by stream copy
  --at SEC       single PNG at a time such as 12.5 instead of a movie
  --from SEC     first second of movie (default 0, nearest frame)
  --to SEC       exclusive end (default film duration, nearest frame)
  --help         print this guide and exit

node render.mjs --sheet --format upright
node render.mjs --language en --voice narrator.wav --out english
node render.mjs --language en --format upright --silent --out films
node render.mjs --from 35 --to 45 --out previews
node render.mjs --score --voice narrator.wav --out films

Outputs: NAME-FORMAT.mp4 or NAME-FORMAT-sheet.jpg or NAME-FORMAT-SEC.png,
NAME.LANGUAGE.vtt (both languages with narration) and cues.md. NAME ends in -en for English. Use a separate --out per voice. Give --score
the same --voice file to keep narration. Music lives in --out (optional for a render,
required for --score, which writes NAME-FORMAT-scored.mp4). Drawings and
recordings live in art/ and sound/ beside the script. See SOURCES.md.
Exit codes: 0 success, 1 invalid input or render failure.`;

const root = import.meta.dirname;
const fps = 30;
async function data(file, type) {
  return 'data:' + type + ';base64,' + (await readFile(file)).toString('base64');
}
async function resources(film) {
  const art = {};
  async function visit(o) {
    if (o.layers) await Promise.all(o.layers.map(visit));
    if (o.tool) await visit(o.tool);
    if (o.art) {
      const file = join(root, 'art', o.art);
      art[o.art] = o.art.endsWith('.svg')
        ? await readFile(file, 'utf8')
        : await data(file, 'image/jpeg');
    }
  }
  await Promise.all(film.shots.map(visit));
  const fonts = {};
  for (const [set, range] of [
    ['cyrillic', 'U+0400-052F'],
    ['latin', 'U+0000-03FF,U+2000-206F'],
  ])
    fonts[range] = await data(join(root, 'font', `alegreya-${set}-500-normal.woff2`), 'font/woff2');
  return { film, art, fonts };
}
function vtt(cues) {
  const stamp = (t) => new Date(Math.round(t * 1000)).toISOString().slice(11, 23);
  return (
    'WEBVTT\n\n' +
    cues
      .map(
        (c) =>
          stamp(c.start) +
          ' --> ' +
          stamp(c.end) +
          '\n' +
          c.text.replaceAll('&', '&amp;').replaceAll('<', '&lt;') +
          '\n',
      )
      .join('\n')
  );
}

function cueSheet(film, lines, silent) {
  const guide = [
    '# The walls of Saint Sophia',
    '',
    `Score file for this cut: \`${film.music}\`. Duration ${film.duration} seconds at ${fps} fps.`,
    silent
      ? 'Silent picture guide, no audio track.'
      : film.narrator
        ? 'With narration.'
        : 'Without narration.',
    '',
    ...(silent
      ? []
      : (film.sound ?? []).map(
          (c) => `Effect \`${c.file}\` at ${c.at}–${(c.at + c.duration).toFixed(2)} s.`,
        )),
    '',
    '| Seconds | Picture | Music |',
    '| --- | --- | --- |',
    ...film.score.map(
      ([start, picture, music], i) =>
        `| ${start}–${film.score[i + 1]?.[0] ?? film.duration} | ${picture} | ${music} |`,
    ),
    '',
  ];
  if (lines.length) {
    const peak = lines.findIndex((l) => l.highPoint);
    if (peak >= 0 && lines[peak + 1]) {
      guide.push(
        `**High point at ${lines[peak].start} s.** ${lines[peak].en}`,
        `Leave ${lines[peak].end}–${lines[peak + 1].start} s completely silent.`,
        '',
      );
    }
    const events = [
      ...lines.map((l) => [l.start, l.end, 'Voice', l[film.language].replaceAll('́', '')]),
      ...film.cues.map((c) => [c.start, c.end, 'Read', c.text]),
    ].sort(([a], [b]) => a - b);
    guide.push(
      '## Words and pauses',
      '',
      'The voice rests outside the voice intervals. Leave the last five seconds silent.',
      '',
      '| Seconds | Track | Words |',
      '| --- | --- | --- |',
      ...events.map(([a, b, track, words]) => `| ${a}–${b} | ${track} | ${words} |`),
      '',
    );
  }
  return guide.join('\n');
}

// Share each recording between its trims. Mix on the full timeline before
// trimming, so that excerpts retain the same fades, offsets and loudness.
function audio(film, start, end, music) {
  const inputs = [],
    filters = [],
    mixes = [];
  const clips = (film.sound ?? []).map((c) => ({
    ...c,
    db: (c.db ?? 0) - (film.narrator ? 4 : 0),
  }));
  for (const c of film.cues) {
    if (c.voice !== null) clips.push({ file: c.voice, at: c.start, duration: c.end - c.start });
  }
  for (const file of new Set(clips.map((c) => c.file))) {
    const index = inputs.length / 2 + 1;
    inputs.push('-i', join(root, 'sound', file));
    const trims = [];
    for (const c of clips.filter((c) => c.file === file)) {
      for (let j = 0; j < (c.count ?? 1); j++) {
        const input = '[a' + mixes.length + ']',
          output = '[m' + mixes.length + ']';
        const at = c.at + j * (c.every ?? 0),
          d = c.duration,
          fade = c.out ?? 0.02;
        const src = c.offsets ? c.offsets[j % c.offsets.length] : (c.offset ?? 0);
        trims.push(input);
        filters.push(
          input +
            `atrim=start=${src}:duration=${d},asetpts=PTS-STARTPTS,` +
            (c.highpass ? `highpass=f=${c.highpass},` : '') +
            `afade=t=in:d=${c.in ?? 0.01},afade=t=out:st=${d - fade}:d=${fade},` +
            `volume=${c.db ?? 0}dB,adelay=${Math.round(at * 48000)}S:all=1` +
            output,
        );
        mixes.push(output);
      }
    }
    filters.push(
      `[${index}:a]aresample=48000,aformat=channel_layouts=stereo,asplit=${trims.length}` +
        trims.join(''),
    );
  }
  for (const [file, label] of [
    [film.narrator, 'voice'],
    [music, 'score'],
  ]) {
    if (!file) continue;
    const index = inputs.length / 2 + 1;
    inputs.push('-i', file);
    filters.push(
      `[${index}:a:0]aresample=48000,aformat=channel_layouts=stereo,asetpts=PTS-STARTPTS[${label}]`,
    );
    mixes.push('[' + label + ']');
  }
  filters.push(`anullsrc=r=48000:cl=stereo:d=${film.duration}[bed]`);
  filters.push(
    `[bed]${mixes.join('')}amix=inputs=${1 + mixes.length}:duration=first:normalize=0,` +
      `aresample=192000,alimiter=limit=0.56:level=false:latency=true,aresample=48000,` +
      `atrim=start=${start}:end=${end},asetpts=PTS-STARTPTS[mix]`,
  );
  return [
    ...inputs,
    '-filter_complex_threads',
    '1',
    '-filter_complex',
    filters.join(';'),
    '-map',
    '0:v',
    '-map',
    '[mix]',
  ];
}

const encodeAudio = ['-movflags', '+faststart', '-c:a', 'aac', '-b:a', '256k', '-ac', '2'];

// Always mix from the scene recordings, so replacing music never layers
// two scores. Reject preview excerpts before writing either scored file.
function scoreBoth(stem, film, music) {
  const films = [
    ['wide', 1920, 1080],
    ['upright', 1080, 1920],
  ];
  for (const [format, w, h] of films) {
    const probe = execFileSync('ffprobe', [
      '-v',
      'error',
      '-select_streams',
      'v:0',
      '-show_entries',
      'stream=width,height,duration',
      '-of',
      'json',
      stem + '-' + format + '.mp4',
    ]);
    const [v] = JSON.parse(probe).streams;
    if (v?.width !== w || v.height !== h || Number(v.duration) !== film.duration)
      throw Error('Expected a full ' + format + ' film');
  }
  for (const [format] of films) {
    const name = stem + '-' + format;
    execFileSync('ffmpeg', [
      '-v',
      'error',
      '-y',
      '-i',
      name + '.mp4',
      ...audio(film, 0, film.duration, music),
      '-c:v',
      'copy',
      ...encodeAudio,
      name + '-scored.mp4',
    ]);
  }
}

async function movie(pages, film, first, last, file, music, silent) {
  const proc = spawn(
    'ffmpeg',
    [
      '-hide_banner',
      '-loglevel',
      'error',
      '-y',
      '-threads',
      '1',
      '-f',
      'image2pipe',
      '-framerate',
      String(fps),
      '-c:v',
      'mjpeg',
      '-i',
      'pipe:0',
      ...(silent ? ['-an'] : audio(film, first / fps, last / fps, music)),
      '-c:v',
      'libx264',
      '-threads',
      '2',
      '-preset',
      'veryfast',
      '-pix_fmt',
      'yuv420p',
      '-crf',
      '18',
      '-maxrate',
      '3500k',
      '-bufsize',
      '7000k',
      '-colorspace',
      'bt709',
      '-color_primaries',
      'bt709',
      '-color_trc',
      'bt709',
      '-vf',
      'scale=out_color_matrix=bt709:out_range=tv',
      ...(silent ? ['-movflags', '+faststart'] : encodeAudio),
      file,
    ],
    { stdio: ['pipe', 'ignore', 'inherit'] },
  );
  async function* capture() {
    for (let n = first; n < last; n += pages.length) {
      const frames = await Promise.all(
        pages
          .slice(0, last - n)
          .map((page, j) => page.evaluate((t) => globalThis.frame(t), (n + j) / fps)),
      );
      for (const frame of frames) yield Buffer.from(frame, 'base64');
      if ((n - first) % (pages.length * 50) === 0) console.log(n + '/' + last);
    }
  }
  try {
    const [[code]] = await Promise.all([once(proc, 'close'), pipeline(capture(), proc.stdin)]);
    if (code !== 0) throw Error('ffmpeg failed');
  } finally {
    if (proc.exitCode === null) proc.kill();
  }
}

async function main() {
  const options = Object.fromEntries(
    ['scene', 'language', 'out', 'from', 'to', 'at', 'format', 'pages', 'voice'].map((k) => [
      k,
      { type: 'string' },
    ]),
  );
  const { values: opt } = parseArgs({
    options: {
      ...options,
      help: { type: 'boolean' },
      sheet: { type: 'boolean' },
      score: { type: 'boolean' },
      silent: { type: 'boolean' },
    },
  });
  if (opt.help) return console.log(help);
  const scene = opt.scene ?? join(root, 'scenes/sofia.json');
  const film = JSON.parse(await readFile(scene, 'utf8'));
  pickLanguage(film, opt.language ?? 'uk');
  const script = film.script ? JSON.parse(await readFile(join(root, film.script), 'utf8')) : [];
  const lines = film.timing
    ? timeEdition(film, script, JSON.parse(await readFile(join(root, film.timing), 'utf8')))
    : script;
  if (opt.voice != null) {
    const duration = execFileSync('ffprobe', [
      '-v',
      'error',
      '-select_streams',
      'a:0',
      '-show_entries',
      'stream=duration',
      '-of',
      'csv=p=0',
      resolve(opt.voice),
    ]);
    if (!(Math.abs(Number(duration) - film.duration) < 1 / fps))
      throw Error('Expected narration aligned to the full film, including silence');
    film.narrator = resolve(opt.voice);
  }
  for (const c of film.cues)
    if (c.voice !== null && !(typeof c.voice === 'string' && c.voice.trim()))
      throw Error('Expected voice to be null or a recording filename at ' + c.start);
  const format = opt.format ?? 'wide',
    count = Number(opt.pages ?? 4);
  const first = Math.round(Number(opt.from ?? 0) * fps),
    last = Math.round(Number(opt.to ?? film.duration) * fps);
  const still = opt.at != null;
  if (
    !['wide', 'upright'].includes(format) ||
    !Number.isInteger(count) ||
    count < 1 ||
    count > 6 ||
    !(0 <= first && first < last && last <= film.duration * fps) ||
    (still && (!(+opt.at >= 0 && +opt.at < film.duration) || opt.sheet)) ||
    ((still || opt.sheet || opt.score) && (opt.from != null || opt.to != null)) ||
    (opt.score && (still || opt.sheet || opt.format || opt.pages)) ||
    (opt.silent && (opt.voice != null || opt.score || still || opt.sheet))
  )
    throw Error('Invalid options. See --help');
  const out = resolve(opt.out ?? '.'),
    stem = join(out, basename(film.name ?? scene, '.json'));
  const name = stem + '-' + format;
  let music;
  if (film.music && !still && !opt.sheet && !opt.silent) {
    music = join(out, film.music);
    try {
      await stat(music);
    } catch (e) {
      if (e.code !== 'ENOENT') throw e;
      if (!opt.score) console.log('No music file. Rendering recordings only.');
      music = undefined;
    }
  }
  async function writeGuide() {
    // Translation follows the voice clock of this cut, even after scoring a silent picture.
    const languages = film.narrator && lines.length ? ['uk', 'en'] : [film.language];
    for (const language of languages) {
      const subtitles = language === film.language ? [...film.cues] : [];
      if (film.narrator)
        for (const { start, end, ...row } of lines)
          subtitles.push({ start, end, text: row[language].replaceAll('́', '') });
      subtitles.sort((a, b) => a.start - b.start);
      await writeFile(stem + '.' + language + '.vtt', vtt(subtitles));
    }
    if (film.score) await writeFile(join(out, 'cues.md'), cueSheet(film, lines, opt.silent));
  }
  if (opt.score) {
    if (!music) throw Error('Missing music for --score');
    scoreBoth(stem, film, music);
    return writeGuide();
  }
  const bundle = await resources(film);
  const browser = await launchHardenedChromium();
  try {
    async function prepare(side) {
      const page = await browser.newPage();
      await page.evaluate(makePlayer, { ...bundle, format: side });
      return page;
    }
    // Both layouts must validate, even for a single still.
    await (await prepare(format === 'wide' ? 'upright' : 'wide')).close();
    const page = await prepare(format);
    await mkdir(out, { recursive: true });
    await writeGuide();
    if (opt.sheet) {
      const times = [
        ...new Set([...film.changes, ...film.cues.map((c) => (c.start + c.end) / 2)]),
      ].sort((a, b) => a - b);
      await writeFile(
        name + '-sheet.jpg',
        await page.evaluate((ts) => globalThis.sheet(ts), times),
        'base64',
      );
    } else if (still) {
      await writeFile(
        name + '-' + Number(opt.at) + '.png',
        await page.evaluate((t) => globalThis.frame(t, 'png'), +opt.at),
        'base64',
      );
    } else {
      const extra = await Promise.all(Array.from({ length: count - 1 }, () => prepare(format)));
      await movie([page, ...extra], film, first, last, name + '.mp4', music, opt.silent);
    }
  } finally {
    await browser.close();
  }
}
main().catch((e) => {
  console.error(e.message);
  process.exitCode = 1;
});
