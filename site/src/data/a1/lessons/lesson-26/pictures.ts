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

// The entrances and portrait details from lesson 22.

const raincoat = '#9aa7ad';
const black = '#17151d';
const brown = '#5a3526';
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
const bricks = (x: number, y: number, w: number, h: number) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="#b9654a" stroke="${ink}" stroke-width="3"/>`
  + Array.from({ length: Math.floor(h / 18) }, (_, row) => `<path d="M${x + 4} ${y + 18 * row + 18}H${x + w - 4}" stroke="#8c4634" stroke-width="2"/>`
    + Array.from({ length: Math.floor(w / 46) }, (_, i) => `<path d="M${x + 24 + i * 46 + row % 2 * 20} ${y + 18 * row + 2}v14" stroke="#8c4634" stroke-width="2"/>`).join('')).join('');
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
/** Four age cards. The name and the figure stay in view. */
export const ageCards: DrawnScene = {
  width: 520, height: 420, alt: 'Four cards. Marko is 11, Anna is 12, Denys is 15 and Olena is 18.',
  svg: ([['Marko', portrait('Marko'), 11], ['Anna', girl, 12], ['Denys', boy, 15], ['Olena', portrait('Olena'), 18]] as const).map(([name, body, age], i) =>
    at(8 + i % 2 * 256, 8 + Math.floor(i / 2) * 206, card(0, 0, 246, 196, paper) + `<svg x="8" y="8" width="136" height="136" viewBox="-68 -66 136 136"><rect x="-68" y="-66" width="136" height="136" fill="#acd6c6"/>${body}</svg>`
      + `<text x="194" y="98" text-anchor="middle" font-family="Georgia, serif" font-size="58" font-weight="700" fill="${ink}">${age}</text>`
      + `<text x="123" y="178" text-anchor="middle" font-family="Georgia, serif" font-size="27" font-weight="700" fill="${ink}">${name}</text>`)).join(''),
};
// Lesson 20. The aunt and uncle beside their children.
const petro = draw('Bohdan', blue, '#724636', 'crop')
  + path('M-29 -22L-36 0L-35 -19Z M28 -22L35 0L34 -19Z', '#d2c1aa', 1);
const olha = draw('Mariia', pine, '#512a29', 'bob') + path('M-31 -26Q-3 -55 32 -25', 'none', 6)
  + flower(28, -29);
// Lesson 25. The same front door.
const wall = '#e9c98d';
const door = (x: number, y: number, open: boolean) => at(x, y, card(-72, -226, 144, 226, '#7d4a2f') + (open ? `<rect x="-60" y="-214" width="120" height="214" fill="#f6e2ae"/>` + path('M-60 -214L-98 -200V8L-60 0Z', '#a9603a')
  : `<rect x="-60" y="-214" width="120" height="214" fill="#a9603a"/>` + card(-44, -198, 88, 78, '#8c4a2c') + card(-44, -102, 88, 82, '#8c4a2c') + dot(48, -104, 7, gold)));
const windowPane = (x: number, y: number) => card(x, y, 92, 104, '#9ed2d6') + path(`M${x + 46} ${y}V${y + 104}M${x} ${y + 52}H${x + 92}`, 'none', 3) + card(x - 6, y + 104, 104, 12, paper);
const front = (open = false) => `<rect width="600" height="400" fill="${wall}"/>` + Array.from({ length: 7 }, (_, i) => `<path d="M0 ${44 + i * 44}H600" stroke="#dcb776" stroke-width="3"/>`).join('')
  + windowPane(40, 74) + windowPane(468, 74) + door(300, 318, open) + `<rect y="316" width="600" height="84" fill="#b9b09a"/>` + card(202, 312, 196, 20, '#d8cdb2');
const frame = (inner: string, w = 600, h = 400) => `<svg width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">${inner}</svg><rect x="1.5" y="1.5" width="${w - 3}" height="${h - 3}" fill="none" stroke="${ink}" stroke-width="3"/>`;
// Lesson 24. The book, speech bubbles and snapshots.
const straight = path('M-9 24H9', 'none', 2.6);
const smile = path('M-10 21Q0 29 10 21', 'none', 2.6);
const denys = (draw('Andrii', '#913640', '#562c22', 'part') + path('M-48 69H48V78H-48Z', gold, 1)).replace(smile, straight);
const wallpaper = '#f3e3bd';
const wood = '#c98f5a';
const cover1 = '#285a99';
/** Somebody who is reading aloud has an open mouth. */
const aloud = path('M-9 19Q0 23 9 19Q8 31 0 31Q-8 31 -9 19Z', '#8a2f2a', 2.4);
const reads = (who: Person) => Object.values({ ...only(who), mouth: aloud }).join('');
const hand = (x: number, y: number, r = 9) => `<circle cx="${x}" cy="${y}" r="${r}" fill="#ffcb97" stroke="${ink}" stroke-width="3"/>`;
const arm = (d: string, colour: string, x: number, y: number) => [[ink, 21], [colour, 15]].map(([stroke, w]) =>
  `<path d="${d}" fill="none" stroke="${stroke}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round"/>`).join('') + hand(x, y);
const lines = (x: number, y: number, w: number, n: number, gap = 9) => Array.from({ length: n }, (_, i) =>
  `<path d="M${x} ${y + i * gap}h${i === n - 1 ? w * .6 : w}" stroke="${ink}" stroke-width="2" stroke-linecap="round"/>`).join('');
/** An open book flat on the table, its pages towards the readers. The middle of its fold is at 0,0. */
const openBook = path('M-104 -20L-96 -28Q-44 -40 0 -24Q44 -40 96 -28L104 -20V34Q48 24 0 40Q-48 24 -104 34Z', cover1)
  + path('M0 -24Q-44 -40 -94 -28V24Q-46 14 0 30Q46 14 94 24V-28Q44 -40 0 -24Z', paper) + path('M0 -24V30', 'none', 2.5) + lines(-82, -18, 66, 4, 10) + lines(16, -18, 66, 4, 10);
/** The same book held upright: the others see its blue cover. */
const heldBook = path('M-66 -40Q-30 -50 0 -38Q30 -50 66 -40V34Q30 24 0 36Q-30 24 -66 34Z', cover1) + path('M0 -38V36', 'none', 2.5) + flower(-33, -5) + flower(33, -5);
const radio = path('M26 -34L58 -78', 'none', 4) + card(-62, -34, 124, 68, '#8c4634') + dot(-28, 0, 23, paper) + [-10, 0, 10].map(y => `<path d="M-46 ${y}h36" stroke="${ink}" stroke-width="2.5"/>`).join('')
  + `<rect x="8" y="-20" width="42" height="14" fill="${gold}" stroke="${ink}" stroke-width="2"/>` + dot(18, 14, 7, ink) + dot(40, 14, 7, ink);
const note = (x: number, y: number, scale = 1) => at(x, y, path('M0 0V-34L20 -40V-6', 'none', 4) + `<ellipse cx="-7" cy="1" rx="9" ry="7" fill="${ink}"/><ellipse cx="13" cy="-5" rx="9" ry="7" fill="${ink}"/>`, scale);
/** The yellow bubble stands beside the person who speaks. Its point shows the mouth; a question has a question mark. */
const bubble = (x: number, y: number, asks: boolean, left = true, scale = 1) => at(x, y, path(left ? 'M-30 18L-52 44L-8 25Z' : 'M30 18L52 44L8 25Z', '#ffe14d')
  + `<ellipse rx="42" ry="28" fill="#ffe14d" stroke="${ink}" stroke-width="3"/><path d="${left ? 'M-28 15L-12 22' : 'M28 15L12 22'}" stroke="#ffe14d" stroke-width="7"/>`
  + (asks ? `<text y="15" text-anchor="middle" font-family="Georgia, serif" font-size="42" font-weight="700" fill="${ink}">?</text>` : [-17, 0, 17].map(d => dot(d, 0, 5, ink)).join('')), scale);
const ring = (x: number, y: number, rx: number, ry: number) => [ink, '#fff84d'].map((stroke, j) => `<ellipse cx="${x}" cy="${y}" rx="${rx}" ry="${ry}" fill="none" stroke="${stroke}" stroke-width="${j ? 6 : 12}"/>`).join('');
type Frame = 'Dad' | 'Olena' | 'three' | 'children';
const framed: Record<Frame, { body: string; alt: string }> = {
  Dad: { alt: 'In the photo Bohdan is reading a book.', body: at(146, 106, reads('Bohdan'), 1.18) + at(146, 190, openBook, 1.05) },
  Olena: { alt: 'In the photo Olena is reading a book alone.', body: at(146, 106, reads('Olena'), 1.18) + at(146, 190, openBook, 1.05) },
  three: { alt: 'In the photo Olena, Marko and Sofiia are reading one book together.', body: at(228, 124, reads('Sofiia'), .72) + at(146, 116, reads('Marko'), .82) + at(60, 106, reads('Olena'), .96) + at(146, 194, openBook, 1.05) },
  children: { alt: 'In the photo Bohdan is reading a book. A ring marks Marko and Sofiia, who are sitting beside him with their mouths closed.', body: at(62, 108, reads('Bohdan'), .94) + at(62, 186, heldBook, .84) + at(166, 128, portrait('Marko'), .7) + at(240, 136, portrait('Sofiia'), .62) + ring(203, 130, 82, 66) },
};
/** A photo on the left and the person who looks at it on the right. The bubble shows which of them speaks. */
export function speaks(frame: Frame, speaker: 'Olena' | 'Nina', asks = false): LessonPicture {
  const inside = speaker === 'Olena' && frame !== 'children';
  const { alt, body } = framed[frame];
  const mouth = frame === 'three' ? [118, 44] : [212, 48];
  return {
    alt: `${alt} ${inside ? 'The speech bubble is Olena’s, inside the photo.' : `${speaker} stands outside the photo, and the speech bubble is hers.${asks ? ' It holds a question mark.' : ''}`}`,
    ...picture(`<rect width="480" height="250" fill="#d9e8e2"/>` + card(6, 6, 310, 238, paper) + `<svg x="15" y="15" width="292" height="220" viewBox="0 0 292 220"><rect width="292" height="220" fill="${wallpaper}"/><rect y="176" width="292" height="44" fill="${wood}"/>${body}</svg>`
      + (inside ? bubble(mouth[0] + 20, mouth[1], asks, true, .82) : at(408, 172, speaker === 'Nina' ? portrait('Nina') : portrait('Olena'), .98) + bubble(402, 60, asks, false, .95)), 480, 250),
  };
}

// ---------- Four more photos ----------

const small = (alt: string, body: string, w = 280, h = 210): LessonPicture => ({ alt, ...picture(body, w, h) });
const board = card(-78, -26, 156, 60, paper) + Array.from({ length: 24 }, (_, i) => (i + Math.floor(i / 8)) % 2 ? '' : `<rect x="${-72 + i % 8 * 18}" y="${-20 + Math.floor(i / 8) * 16}" width="18" height="16" fill="#8c4634"/>`).join('')
  + ([[-54, -4, paper], [-18, 12, ink], [36, -6, paper], [56, 12, ink]] as const).map(([x, y, fill]) => path(`M${x - 8} ${y + 6}H${x + 8}L${x + 4} ${y - 12}H${x - 4}Z`, fill, 2.5) + `<circle cx="${x}" cy="${y - 17}" r="6" fill="${fill}" stroke="${ink}" stroke-width="2.5"/>`).join('');
export const album = {
  question: small('Mariia looks round the kitchen door with a teapot in her hand. The speech bubble beside her has a question mark.', `<rect width="280" height="210" fill="${wallpaper}"/>` + card(22, -6, 150, 222, '#7fa07a') + card(92, -6, 80, 222, wood)
    + at(104, 118, portrait('Mariia'), 1.02) + at(176, 176, path('M-30 -14Q0 -28 30 -14Q34 26 0 28Q-34 26 -30 -14Z', red) + path('M-30 -4Q-52 -12 -48 -22M30 -8q24 0 6 24', 'none', 6) + dot(0, -24, 6, gold) + hand(38, 6, 9)) + bubble(214, 60, true, true, .95)),
  thinking: small('Denys sits at a chessboard with his chin on his hand. His mouth is closed.', `<rect width="280" height="210" fill="#cfe0da"/><rect y="156" width="280" height="54" fill="${wood}" stroke="${ink}" stroke-width="3"/>`
    + at(140, 84, denys, 1.06) + at(140, 168, board, 1.12) + arm('M208 160Q206 138 176 130', '#913640', 172, 126)),
  drawing: small('Marko holds a pencil over a sheet of paper. He has drawn a cat.', `<rect width="280" height="210" fill="#cfe0da"/><rect y="150" width="280" height="60" fill="${wood}" stroke="${ink}" stroke-width="3"/>` + at(140, 84, portrait('Marko'), 1.04)
    + `<g transform="translate(140 172) rotate(-3)">${card(-62, -30, 124, 62, '#fffdf4')}${path('M-26 -8L-24 -24L-14 -14Q-8 -16 -2 -14L8 -24L10 -8Q12 12 -8 14Q-28 12 -26 -8Z', 'none', 2.5)}${dot(-15, -3, 2.4, ink)}${dot(-1, -3, 2.4, ink)}${path('M-8 14Q30 6 34 24', 'none', 2.5)}</g>`
    + arm('M212 156Q214 166 196 172', gold, 194, 174) + path('M196 174L176 192', 'none', 7) + `<path d="M195 175L179 190" stroke="${red}" stroke-width="4"/>`),
  walking: small('Olena, Bohdan and Mariia walk past the trees in a park. The speech bubble is Olena’s.', `<rect width="280" height="210" fill="#cfe5ea"/>` + [26, 250].map(x => path(`M${x} 170V96`, 'none', 12) + dot(x, 70, 40, pine)).join('') + `<rect y="164" width="280" height="46" fill="#9fb06f"/><path d="M-4 204Q140 176 284 198V214H-4Z" fill="#e0cb98"/>`
    + at(212, 202, standing(portrait('Mariia'), looks.Mariia[0], 126, .5)) + at(148, 203, standing(portrait('Bohdan'), looks.Bohdan[0], 148, .5)) + at(80, 202, standing(portrait('Olena'), looks.Olena[0], 134, .5)) + bubble(132, 30, false, true, .7)),
};

// The timer keeps the frame fixed. Both children turn towards the open book.
export const music = small('Two notes rise from a radio.', at(126, 128, radio, 1.4) + note(210, 62) + note(75, 58));
const adult = (who: Person, x: number, height: number, body = portrait(who)) =>
  at(x, 355, standing(body, looks[who][0], height, .76));
function child(who: 'Marko' | 'Sofiia', x: number, height: number, angle: number) {
  const { coat, trim, ...face } = only(who);
  const turned = `<g transform="rotate(${angle} 0 42)">${Object.values(face).join('')}</g>`;
  return at(x, 384, standing(coat + trim + turned, looks[who][0], height, .61));
}

export function shot(reading: boolean): DrawnScene {
  const book = at(261, 176, heldBook + hand(-65, 6) + hand(65, 6), .82);
  return {
    width: 600, height: 400,
    alt: 'Five adults at the door. From left to right, a woman in red, a woman with glasses, a man with a moustache, a man in green and a woman in purple. A fair-haired boy stands in front on the left. A little girl stands between the last two adults. '
      + (reading ? 'The man with the moustache has opened a blue book. Both children lean towards him.' : 'All seven look straight at the camera.'),
    svg: frame(front() + adult('Olena', 55, 231) + adult('Mariia', 155, 242)
      + adult('Bohdan', 261, 278, reading ? reads('Bohdan') : portrait('Bohdan'))
      + adult('Andrii', 383, 278) + adult('Iryna', 527, 248) + (reading ? book : '')
      + child('Marko', 158, 177, reading ? 24 : 0) + child('Sofiia', 455, 122, reading ? -29 : 0)),
  };
}

const label = (x: number, y: number, text: string, size = 25) =>
  `<text x="${x}" y="${y}" font-family="Georgia, serif" font-weight="700" font-size="${size}" text-anchor="middle" fill="${ink}">${text}</text>`;
export const strip: DrawnScene = {
  width: 600, height: 100,
  alt: 'Back row from left, Olena, Mariia, Bohdan, Andrii and Iryna. In front, Marko to the left and Sofiia to the right.',
  svg: card(2, 2, 596, 96, paper) + path('M14 50H586', 'none', 1)
    + label(55, 35, 'Olena') + label(155, 35, 'Mariia') + label(261, 35, 'Bohdan')
    + label(383, 35, 'Andrii') + label(527, 35, 'Iryna') + label(158, 83, 'Marko') + label(455, 83, 'Sofiia'),
};

const token = (x: number, y: number, body: string, name: string) =>
  at(x, y, card(-60, -55, 120, 139, paper) + at(0, -6, body, .6) + label(0, 74, name, 23));

export const tree: DrawnScene = {
  width: 600, height: 482,
  alt: 'Bohdan and Mariia have three children, Marko, Olena and Andrii. Andrii and Iryna have a daughter, Sofiia.',
  svg: card(2, 2, 596, 478, '#a9dbd1')
    + path('M130 64H324M227 64V153M78 212V153H376V212H522M227 153V212M449 212V387', 'none', 5)
    + token(130, 62, portrait('Bohdan'), 'Bohdan') + token(324, 62, portrait('Mariia'), 'Mariia')
    + token(78, 223, portrait('Marko'), 'Marko') + token(227, 223, portrait('Olena'), 'Olena')
    + token(376, 223, portrait('Andrii'), 'Andrii') + token(522, 223, portrait('Iryna'), 'Iryna')
    + token(449, 385, portrait('Sofiia'), 'Sofiia'),
};

const badge = (x: number, y: number, letter: string) => at(x, y, dot(0, 0, 21, ink) + dot(0, 0, 18, paper) + label(0, 9, letter));
const car = path('M-122 28V0Q-122 -12 -88 -18L-58 -60H54L90 -18Q122 -15 122 0V28Z', gold)
  + path('M-74 -19L-50 -51H-6V-19Z M5 -19V-51H48L75 -19Z', '#c4e6f4')
  + [-72, 72].map(x => dot(x, 26, 22, ink) + dot(x, 26, 10, paper)).join('');
export const outing: DrawnScene = {
  width: 600, height: 416,
  alt: 'A is beside Petro in blue and B beside Olha in green. Denys and Anna stand in front of them. C marks the yellow shape on the right. D and E are beside Olena and Andrii in the foreground.',
  svg: frame(card(2, 2, 596, 412, '#bcd3d8') + path('M2 142Q120 28 350 110Q480 58 598 96V414H2Z', '#7fa07a', 0)
    + at(105, 261, standing(petro, blue, 228, .65)) + at(235, 261, standing(olha, pine, 209, .65))
    + at(104, 302, standing(boy, '#913640', 158, .57)) + at(229, 302, standing(girl, '#39778a', 145, .55))
    + at(445, 149, car, 1.12) + at(318, 318, portrait('Olena'), 1.12) + at(482, 302, portrait('Andrii'), 1.3)
    + badge(43, 61, 'A') + badge(295, 74, 'B') + badge(445, 156, 'C') + badge(216, 358, 'D') + badge(568, 280, 'E'), 600, 416),
};

export const envelopes: DrawnScene = {
  width: 600, height: 200,
  alt: 'Three open envelopes, from left to right with one print, three prints and a thick stack of prints.',
  svg: [1, 3, 10].map((n, i) => at(100 + i * 200, 104,
    path('M-90 0L0 -78L90 0V86H-90Z', '#bc8342')
    + Array.from({ length: n }, (_, j) => at((j - n / 2) * 5, j * 6,
      card(-52, -94, 104, 137, paper) + card(-44, -86, 88, 110, '#acd6c6') + at(0, -44, portrait('Olena'), .66))).join('')
    + path('M-90 0L0 44L90 0V86H-90Z', gold) + path('M-90 86L0 34L90 86', gold))).join(''),
};
