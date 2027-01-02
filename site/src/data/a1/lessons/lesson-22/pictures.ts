import { HANDWRITING_SLANT, layoutHandwriting } from '../../../../components/letterStrokes';
import type { DrawnScene, LessonPicture } from '../../../../trail-post/lesson/lesson';

// Portraits copied unchanged from lesson 18 (3beee69ed1e). `parts` only cuts them into layers.
type Person = 'Hanna' | 'Ostap' | 'Mariia' | 'Bohdan' | 'Andrii' | 'Olena' | 'Marko' | 'Iryna' | 'Sofiia' | 'Nina';

const ink = '#392224';
const paper = '#fff2ce';
const red = '#b93322';
const gold = '#ffbc42';
const blue = '#285a99';
const pine = '#146052';
const path = (d: string, fill = 'none', w = 3) =>
  `<path d="${d}" fill="${fill}" stroke="${ink}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round"/>`;
const dot = (x: number, y: number, r: number, colour: string) => `<circle cx="${x}" cy="${y}" r="${r}" fill="${colour}"/>`;
const at = (x: number, y: number, body: string, scale = 1) => `<g transform="translate(${x} ${y}) scale(${scale})">${body}</g>`;
const card = (x: number, y: number, w: number, h: number, fill: string, stroke = ink, weight = 3) =>
  `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="7" fill="${fill}" stroke="${stroke}" stroke-width="${weight}"/>`;
const flower = (x: number, y: number) => at(x, y, [-6, 6].map(i => dot(i, 0, 5, paper) + dot(0, i, 5, paper)).join('') + dot(0, 0, 4, gold));
const image = (svg: string, w: number, h: number) =>
  'data:image/svg+xml,' + encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">${svg}</svg>`);

// Coat, hair colour and cut of each person, as in the album.
export const looks: Record<Person, [coat: string, hair: string, cut: string]> = {
  Hanna: [pine, '#ece4ca', 'scarf'],
  Ostap: [blue, '#e1d8c2', 'beard'],
  Mariia: ['#92355c', '#9d4c26', 'curls'],
  Bohdan: ['#374467', '#30222a', 'part'],
  Andrii: [pine, '#392524', 'crop'],
  Olena: [red, '#7a4a21', 'long'],
  Marko: [gold, '#e7aa4b', 'crop'],
  Iryna: ['#634893', '#ecbd6c', 'long'],
  Sofiia: [red, '#bf783b', 'tails'],
  Nina: [blue, '#5b2b22', 'bob'],
};
const portrait = (who: Person) => draw(who, ...looks[who]);
type Layer = 'back' | 'coat' | 'trim' | 'skin' | 'fringe' | 'eyes' | 'nose' | 'beard' | 'mouth' | 'extras';
const draw = (who: Person, coat: string, hair: string, cut: string) => Object.values(parts(who, coat, hair, cut)).join('');
/** The layers of a portrait from the back to the front. Together they are the album portrait. */
export function parts(who: Person, coat: string, hair: string, cut: string): Record<Layer, string> {
  const skin = '#ffcb97';
  const iris = who === 'Andrii' || who === 'Marko' ? '#3d888f' : ink;
  const long = cut === 'long' || cut === 'bob';
  const end = cut === 'long' ? 77 : 39;
  const back = long ? path(`M-43 ${end} Q-52 -55 0 -49 Q48 -54 44 ${end}Z`, hair)
    : cut === 'scarf' ? path('M-51 49 Q-49 -56 0 -53 Q50 -54 53 49 L0 65Z', red)
    : cut === 'tails' ? dot(-38, -28, 17, hair) + dot(38, -28, 17, hair)
    : cut === 'curls' ? [-1, 1].map(s => dot(29*s, -20, 20, hair) + dot(35*s, 4, 17, hair) + dot(27*s, 24, 18, hair)).join('') : '';
  const fringe = cut === 'crop' ? 'M-36 0Q-48 -40 -15 -44L-8 -52L1 -46L15 -50Q45 -42 35 0L26 -23L11 -19L14 -27L-20 -17L-27 -25Z'
    : cut === 'beard' ? 'M-36 2Q-44 -52 0 -46Q43 -44 36 2L27 -17Q1 -42 -26 -18Z'
    : 'M-37 3Q-50 -43 -5 -47Q39 -51 37 2Q18 -8 12 -30Q2 -13 -25 -12Z';
  const trim = who === 'Marko' ? path('M-52 67H52V78H-52Z', blue, 0)
    : who === 'Andrii' ? path('M-27 39L-14 65L0 52L14 65L27 39L0 47Z', paper)
    : who === 'Bohdan' ? path('M-19 39L0 83L19 39Z', paper) + path('M-8 46H8L4 57L7 67L0 80L-7 67L-4 57Z', red, 1)
    : cut === 'scarf' ? path('M-44 35Q0 68 44 35L0 82Z', red) + flower(0, 62)
    : flower(31, 65);
  return {
    back, coat: path('M-64 91Q-63 42 -14 37L0 42L14 37Q64 41 64 91Z', coat), trim,
    skin: path('M-32 -6C-51 -17 -46 15 -32 14C-24 55 25 55 32 14C46 15 51 -17 32 -6Q34 -42 0 -42Q-35 -42 -32 -6Z', skin),
    fringe: path(fringe, hair),
    eyes: [-1, 1].map(s => dot(s*14, 1, 5, iris) + dot(s*14, 1, 2.8, ink) + dot(s*14+1, 0, 1.3, '#fff')
      + path(`M${s*8} -8q${s*6} -4 ${s*13} 0`, 'none', 2.5) + dot(s*23, 12, 5, '#ed9468')).join(''),
    nose: path('M0 4l-3 7h5', 'none', 2),
    beard: (cut === 'beard' ? path('M-33 9Q-15 24 0 14Q16 24 33 9Q38 57 1 77Q-35 55 -33 9Z', hair) + path('M-14 41L-6 55M13 39L7 58', 'none', 1.8) : ''),
    mouth: path('M-10 21Q0 29 10 21', 'none', 2.6),
    extras: (who === 'Bohdan' ? path('M-16 20Q-11 12 0 15Q12 11 16 20L0 18Z', hair, 1) : '')
    + (who === 'Mariia' ? [-1, 1].map(s => `<circle cx="${15*s}" cy="2" r="11" fill="none" stroke="${ink}" stroke-width="3"/>`).join('') + path('M-4 0H4') : '')
    + (cut === 'tails' ? flower(33, -29) : ''),
  };
}

const picture = (body: string, w: number, h: number) => ({ src: image(body, w, h) });
const only = (who: Person) => parts(who, ...looks[who]);
export const head = (who: Person) => image(dot(60, 60, 59, '#acd6c6') + at(60, 56, portrait(who), .94), 120, 120);

// The two cousins, copied unchanged from lesson 20 (041e2081f05).
const boy = draw('Andrii', '#913640', '#562c22', 'part') + path('M-48 69H48V78H-48Z', gold, 1);
const girl = draw('Olena', '#39778a', '#b76a2a', 'long') + path('M-33 -23Q0 -53 34 -22', 'none', 5) + dot(-29, -22, 6, gold);

// ---------- The contact sheet: a wet walk round Lutsk Castle ----------

const raincoat = '#9aa7ad';
/** A head from behind. The hair is as long as it is from the front, so both men have short hair. */
const heads = {
  part: 'M-36 4Q-47 -50 0 -48Q47 -50 36 4Q34 17 25 23Q13 29 0 26Q-13 29 -25 23Q-34 17 -36 4Z',
  crop: 'M-36 4Q-46 -46 -8 -48Q46 -52 36 4Q31 17 17 15Q0 21 -17 15Q-31 17 -36 4Z',
  long: 'M-39 4Q-48 -50 0 -48Q48 -50 39 4L47 84Q24 95 0 86Q-24 95 -47 84Z',
};
function behind(cut: keyof typeof heads, hair: string, coat: string, shine = '') {
  const skin = '#ffcb97';
  return path('M-15 22V56H15V22Z', skin) + path('M-64 91Q-63 46 -17 42Q0 52 17 42Q64 46 64 91Z', coat)
    + (cut === 'long' ? '' : path('M-33 -4Q-49 -10 -44 9Q-42 17 -33 14Q-26 38 0 38Q26 38 33 14Q42 17 44 9Q49 -10 33 -4Z', skin))
    + path(heads[cut], hair) + (shine ? path('M-20 -30Q-9 -41 9 -40M-25 -13Q-24 -21 -19 -25', 'none', 0).replaceAll(`stroke="${ink}" stroke-width="0"`, `stroke="${shine}" stroke-width="4"`) : '');
}
const black = '#17151d';
const brown = '#5a3526';
export const backs = { Andrii: behind('crop', brown, raincoat, '#a06a48'), Bohdan: behind('part', black, raincoat, '#56607e') };

/** A person from the front in the clothes of the walk. Both men wear the same raincoat, done up to the neck. */
function dressed(who: Person) {
  const layers = only(who);
  const wet = who === 'Andrii' || who === 'Bohdan';
  return Object.values({
    ...layers,
    ...(wet ? { fringe: layers.fringe.replaceAll(looks[who][1], who === 'Andrii' ? brown : black), coat: layers.coat.replaceAll(looks[who][0], raincoat), trim: path('M-31 41L-13 67L0 54L13 67L31 41L0 48Z', raincoat) + path('M0 56V90', 'none', 2.5) } : {}),
    ...(who === 'Iryna' ? { extras: [-1, 1].map(s => path(`M${39 * s} 4Q${50 * s} 46 ${44 * s} 88Q${31 * s} 96 ${22 * s} 86Q${36 * s} 48 ${31 * s} 16Z`, looks.Iryna[1])).join('') } : {}),
  }).join('');
}
/** A whole person. `tall` is the height above the ground at y = 0. */
function standing(body: string, coat: string, tall: number, size = .62) {
  const hem = -tall * .38;
  const seam = -tall + 136 * size; // where the portrait ends
  return [-1, 1].map(s => path(`M${s * 24 * size} ${hem}V-7h${s * 15}`, 'none', 21 * size + 5)).join('')
    + path(`M${-64 * size} ${seam - 2}L${-68 * size} ${hem}H${68 * size}L${64 * size} ${seam - 2}Z`, coat) + at(0, -tall + 45 * size, body, size)
    + `<rect x="${-61 * size}" y="${seam - 4}" width="${122 * size}" height="8" fill="${coat}"/>`
    + [-1, 1].map(s => path(`M${s * 42 * size} ${seam - 12 * size}V${hem - (hem - seam) * .25}`, 'none', 2)).join('');
}
const front5 = (who: Person, tall: number) => standing(dressed(who), who === 'Andrii' || who === 'Bohdan' ? raincoat : looks[who][0], tall);
const bricks = (x: number, y: number, w: number, h: number) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="#b9654a" stroke="${ink}" stroke-width="3"/>`
  + Array.from({ length: Math.floor(h / 18) }, (_, row) => `<path d="M${x + 4} ${y + 18 * row + 18}H${x + w - 4}" stroke="#8c4634" stroke-width="2"/>`
    + Array.from({ length: Math.floor(w / 46) }, (_, i) => `<path d="M${x + 24 + i * 46 + row % 2 * 20} ${y + 18 * row + 2}v14" stroke="#8c4634" stroke-width="2"/>`).join('')).join('');
const rain = (w: number, h: number) => Array.from({ length: 34 }, (_, i) =>
  `<path d="M${(i * 223 + i * i * 7) % w} ${(i * 149 + 11) % h}l-5 15" stroke="#fff" stroke-opacity=".6" stroke-width="2" fill="none"/>`).join('');
const strip = (x: number, y: number, text = '', tilt = 0, scale = 1) => `<g transform="translate(${x} ${y}) rotate(${tilt}) scale(${scale})">`
  + `<rect x="-52" y="-19" width="104" height="38" fill="${paper}" stroke="${ink}" stroke-width="3"/>`
  + `<text y="10" text-anchor="middle" font-family="Georgia, 'Noto Serif', serif" font-size="29" font-weight="700" fill="${ink}">${text}</text></g>`;

/** The five people by the wall. The two men stand level and are equally tall. Only `turned` changes between the two photos. */
const wall = (turned: boolean) => `<rect width="592" height="368" fill="#bcd3d8"/>` + path('M0 150Q120 100 250 138Q400 92 592 140V260H0Z', '#7fa07a', 0)
  + path('M0 196Q170 168 330 200Q450 218 592 184V214Q440 240 320 220Q170 194 0 222Z', '#8fc0cc', 0)
  + bricks(-4, 214, 600, 92) + `<rect y="302" width="592" height="66" fill="#c9b48c"/>`
  + ([['Andrii', 270], ['Bohdan', 388]] as const).map(([who, x]) => at(x, 334, standing(turned ? dressed(who) : backs[who], raincoat, 272))).join('')
  + at(66, 358, front5('Mariia', 212)) + at(164, 358, front5('Ostap', 222)) + at(510, 358, front5('Iryna', 262)) + rain(592, 368);
const ring = (x: number, y: number, r: number) => [ink, '#fff84d'].map((stroke, j) => `<circle cx="${x}" cy="${y}" r="${r}" fill="none" stroke="${stroke}" stroke-width="${j ? 6 : 12}"/>`).join('');
const frame = (body: string) => card(1, 1, 598, 374, '#24211f') + `<g transform="translate(4 4)"><svg width="592" height="368" viewBox="0 0 592 368">${body}</svg></g>`;
export const photo = (turned: boolean, ringed = false): DrawnScene => ({
  width: 600, height: 376, svg: frame(wall(turned) + (ringed ? ring(510, 128, 47) : '')),
  alt: (turned ? 'The same place a moment later. The two tall men have turned round to the camera. The one on the left has cropped dark hair and light eyes. The one on the right has short black hair and dark eyes.'
    : 'Five people by a brick wall in the rain. Two equally tall men in the same grey raincoat look over the wall, away from the camera. Both have short hair. The man on the left has dark brown hair and the man on the right has black hair.')
    + (ringed ? ' A ring marks the woman beside the men.' : ' In front of them are a smiling woman in glasses, a man with a long beard and a tall woman with long fair hair.'),
});

/** The heads of the two men, close enough for a phone. */
export const pair = (side: 'left' | 'right'): LessonPicture => ({
  alt: 'Two men in grey raincoats face the camera. The one on the left has cropped dark hair and light eyes. The one on the right has short black hair, a moustache and dark eyes.' + ` The ring marks the man on the ${side}.`,
  ...picture(`<rect width="480" height="250" fill="#bcd3d8"/><path d="M0 130Q150 70 270 118Q390 80 480 122V250H0Z" fill="#7fa07a"/>`
    + (['Andrii', 'Bohdan'] as const).map((who, i) => at(130 + 220 * i, 112, dressed(who), 1.5)).join('')
    + ring(side === 'left' ? 130 : 350, 108, 92), 480, 250),
});

/** A tall gateway and a low doorway, with the same man as a measure. */
export const doorway = (low: boolean): LessonPicture => {
  const h = low ? 118 : 262;
  return {
    alt: low ? 'A doorway that reaches only to the man’s shoulders.' : 'A gateway far taller than the man beside it.',
    ...picture(`<rect width="240" height="300" fill="#bcd3d8"/>` + bricks(0, 8, 240, 270) + `<rect y="276" width="240" height="24" fill="#c9b48c"/>`
      + path(`M22 278V${278 - h + 42}Q22 ${278 - h} 67 ${278 - h}Q112 ${278 - h} 112 ${278 - h + 42}V278Z`, '#3a2a28', 4)
      + at(172, 290, standing(dressed('Andrii'), raincoat, 160, .46)), 240, 300),
  };
};

// ---------- Details ----------

/** One feature in full colour on a pale face. */
function detail(who: Person, feature: 'eye' | 'eyes' | 'hair' | 'face' | 'beard', young = false) {
  const layers = young ? parts(who, looks[who][0], black, looks[who][2]) : only(who);
  const pale = (body: string) => `<g opacity=".25">${body}</g>`;
  const zoom = (box: string, body: string) => `<svg x="-70" y="-70" width="140" height="140" viewBox="${box}"><rect x="-70" y="-70" width="140" height="140" fill="#ffcb97"/>${body}</svg>`;
  if (feature === 'eye') return zoom('-1 -15 30 30', layers.eyes);
  if (feature === 'eyes') return zoom('-30 -29 60 60', pale(layers.nose) + layers.eyes);
  if (feature === 'hair') return layers.back + pale(layers.coat + layers.trim) + `<g>${layers.skin}</g>` + `<path d="M-32 -6C-51 -17 -46 15 -32 14C-24 55 25 55 32 14C46 15 51 -17 32 -6Q34 -42 0 -42Q-35 -42 -32 -6Z" fill="#fff" opacity=".75"/>` + pale(layers.eyes + layers.nose + layers.mouth + layers.beard) + layers.fringe;
  if (feature === 'face') return pale(layers.back + layers.coat + layers.trim) + layers.skin + layers.eyes + layers.nose + layers.mouth + layers.extras + pale(layers.fringe + layers.beard);
  return pale(layers.coat + layers.trim + layers.skin + layers.fringe + layers.eyes + layers.nose) + layers.beard;
}
const tile = (body: string, n = 0) => `<svg width="140" height="140" viewBox="-70 -70 140 140"><rect x="-70" y="-70" width="140" height="140" fill="#e8f1ec"/>${body}</svg>`
  + `<rect x="1.5" y="1.5" width="137" height="137" fill="none" stroke="${ink}" stroke-width="3"/>`
  + (n ? dot(20, 20, 15, ink) + `<text x="20" y="27" text-anchor="middle" font-family="Arial, sans-serif" font-size="20" font-weight="700" fill="#fff">${n}</text>` : '');
export const close = (feature: Parameters<typeof detail>[1]) => image(tile(detail('Ostap', feature)), 140, 140);
/** Five people for the exercise, in another order than the word cards. The beard is Ostap’s from the older photo. */
export const five: DrawnScene = {
  width: 480, height: 312,
  svg: ([['Andrii', 'eyes'], ['Iryna', 'hair'], ['Ostap', 'beard'], ['Marko', 'eye'], ['Mariia', 'face']] as const).map(([who, feature], i) =>
    at(6 + i % 3 * 162 + (i > 2 ? 81 : 0), 6 + Math.floor(i / 3) * 158, tile(detail(who, feature, who === 'Ostap'), i + 1))).join(''),
  alt: 'Five numbered details. 1 is both eyes, 2 is long fair hair, 3 is a long black beard, 4 is one light eye and 5 is a whole face with glasses.',
};

const shades = { black, dark: '#6b3e2a', fair: looks.Iryna[1] };
/** A lock of hair, long or short, in one of three shades. */
export const lock = (shade: keyof typeof shades, long = true) => {
  const end = long ? 128 : 62;
  return image(tile('').replace('#e8f1ec', '#fdf6e6') + at(70, 6, [-26, -9, 9, 26].map((x, i) =>
    path(`M${x - 11} 8Q${x - 15} ${end * .5} ${x - 6} ${end - i % 2 * 7}Q${x + 13} ${end * .55} ${x + 11} 8Z`, shades[shade], 2.5)).join('') + path('M-42 4H42V16H-42Z', red)), 140, 140);
};

/** A caption by hand above three heads from behind, A, B and C. */
export function handCaption(text: string, looksOf: [keyof typeof heads, string][]): LessonPicture {
  const { width, strokes } = layoutHandwriting(text);
  const scale = Math.min(1, 440 / width);
  const names = { part: 'short hair', crop: 'cropped hair', long: 'hair below the shoulders' };
  const colours: Record<string, string> = { [brown]: 'dark', [shades.dark]: 'dark', [shades.fair]: 'fair' };
  return {
    alt: `The caption says ${text}. Three heads from behind. ` + looksOf.map(([cut, hair], i) => `${'ABC'[i]} has ${names[cut].replace('hair', `${colours[hair]} hair`)}.`).join(' '),
    ...picture(`<rect width="480" height="272" rx="7" fill="#fffae8"/><path d="M0 46H480M0 70H480" stroke="#99bbd2"/>`
      + at(16, 10, `<g transform="${HANDWRITING_SLANT}" stroke="#193757" stroke-width="2.6" stroke-linecap="round" fill="none">`
        + strokes.map(({ d, x }) => `<path transform="translate(${x + 26} 0)" d="${d}"/>`).join('') + '</g>', scale)
      + looksOf.map(([cut, hair], i) => at(8 + i * 158, 112, `<svg width="148" height="152" viewBox="-74 -62 148 152"><rect x="-74" y="-62" width="148" height="152" fill="#d9e8e2"/>${behind(cut, hair, blue)}</svg>`
        + dot(20, 20, 15, ink) + `<text x="20" y="27" text-anchor="middle" font-family="Arial, sans-serif" font-size="20" font-weight="700" fill="#fff">${'ABC'[i]}</text>`)).join(''), 480, 272),
  };
}
export const hair = { brown, dark: shades.dark, fair: shades.fair };

// ---------- The older print, the age cards and the strip ----------

/** Ostap with a black beard and Andrii as a little boy. */
export const older: DrawnScene = {
  width: 600, height: 376,
  alt: 'An older photo. A man with a long black beard stands beside a little boy in green who reaches to his waist.',
  svg: card(4, 4, 592, 368, paper) + card(17, 17, 566, 342, '#e3cf9f') + path('M18 262Q180 226 330 258Q460 236 582 262V358H18Z', '#a9a46a', 0)
    + at(250, 350, standing(draw('Ostap', blue, black, 'beard'), blue, 316, .84)) + at(392, 350, standing(portrait('Andrii'), pine, 150, .56)),
};
/** Four age cards. The name and the figure stay in view. */
export const ageCards: DrawnScene = {
  width: 520, height: 420, alt: 'Four cards. Marko is 11, Anna is 12, Denys is 15 and Olena is 18.',
  svg: ([['Marko', portrait('Marko'), 11], ['Anna', girl, 12], ['Denys', boy, 15], ['Olena', portrait('Olena'), 18]] as const).map(([name, body, age], i) =>
    at(8 + i % 2 * 256, 8 + Math.floor(i / 2) * 206, card(0, 0, 246, 196, paper) + `<svg x="8" y="8" width="136" height="136" viewBox="-68 -66 136 136"><rect x="-68" y="-66" width="136" height="136" fill="#acd6c6"/>${body}</svg>`
      + `<text x="194" y="98" text-anchor="middle" font-family="Georgia, serif" font-size="58" font-weight="700" fill="${ink}">${age}</text>`
      + `<text x="123" y="178" text-anchor="middle" font-family="Georgia, serif" font-size="27" font-weight="700" fill="${ink}">${name}</text>`)).join(''),
};
/** Marko beside Iryna, both with fair hair. */
export const fair: DrawnScene = {
  width: 600, height: 300, alt: 'Marko in a striped top and Iryna in purple. Both have fair hair.',
  svg: card(4, 4, 592, 292, paper) + card(17, 17, 566, 266, '#a9dbd1') + `<svg x="19" y="19" width="562" height="262" viewBox="0 0 562 262">`
    + path('M0 180Q150 120 320 176Q450 130 562 170V262H0Z', '#67935d', 0) + at(180, 160, portrait('Marko'), 1.32) + at(390, 128, dressed('Iryna'), 1.62) + '</svg>',
};
export const twoChildren = { boy: head('Marko'), girl: head('Sofiia') };

/** Nina with the strip that has come off. The two men behind it cannot be told apart by their coats. */
export const cover: DrawnScene = {
  width: 600, height: 400, alt: 'A paper strip with the word та́то lies between two tall men in the same grey raincoat, seen from behind.',
  svg: card(6, 6, 588, 388, '#bcd3d8') + `<svg x="9" y="9" width="582" height="382" viewBox="9 9 582 382">` + path('M6 200Q150 130 310 186Q460 120 594 180V394H6Z', '#7fa07a', 0)
    + at(168, 168, backs.Andrii, 1.86) + at(432, 168, backs.Bohdan, 1.86) + bricks(4, 334, 592, 70) + rain(592, 320) + '</svg>' + strip(300, 312, 'та́то', -5, 1.75),
};
/** The strip back in its place, for the end of the lesson. */
export const restored: DrawnScene = {
  ...photo(true), svg: frame(wall(true) + strip(388, 210, 'та́то', -3)),
  alt: 'The strip та́то is back under the man with black hair.',
};
