import { HANDWRITING_SLANT, layoutHandwriting } from '../../../../components/letterStrokes';
import type { DrawnScene, LessonPicture } from '../../../../trail-post/lesson/lesson';

// The people and the places from lesson 22 are copied unchanged (ec933eaf76fe). `parts` only cuts them into layers.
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
const denys = draw('Andrii', '#913640', '#562c22', 'part') + path('M-48 69H48V78H-48Z', gold, 1);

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
const rain = (w: number, h: number) => Array.from({ length: 34 }, (_, i) =>
  `<path d="M${(i * 223 + i * i * 7) % w} ${(i * 149 + 11) % h}l-5 15" stroke="#fff" stroke-opacity=".6" stroke-width="2" fill="none"/>`).join('');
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
function detail(who: Person, feature: 'eye' | 'eyes' | 'hair' | 'face' | 'beard') {
  const layers = only(who);
  const pale = (body: string) => `<g opacity=".25">${body}</g>`;
  const zoom = (box: string, body: string) => `<svg x="-70" y="-70" width="140" height="140" viewBox="${box}"><rect x="-70" y="-70" width="140" height="140" fill="#ffcb97"/>${body}</svg>`;
  if (feature === 'eye') return zoom('-1 -15 30 30', layers.eyes);
  if (feature === 'eyes') return zoom('-30 -29 60 60', pale(layers.nose) + layers.eyes);
  if (feature === 'hair') return layers.back + pale(layers.coat + layers.trim) + `<g>${layers.skin}</g>` + `<path d="M-32 -6C-51 -17 -46 15 -32 14C-24 55 25 55 32 14C46 15 51 -17 32 -6Q34 -42 0 -42Q-35 -42 -32 -6Z" fill="#fff" opacity=".75"/>` + pale(layers.eyes + layers.nose + layers.mouth) + layers.fringe;
  if (feature === 'face') return pale(layers.back + layers.coat + layers.trim) + layers.skin + layers.eyes + layers.nose + layers.mouth + pale(layers.fringe);
  return pale(layers.coat + layers.trim + layers.skin + layers.fringe + layers.eyes + layers.nose) + layers.beard;
}
const tile = (body: string, n = 0) => `<svg width="140" height="140" viewBox="-70 -70 140 140"><rect x="-70" y="-70" width="140" height="140" fill="#e8f1ec"/>${body}</svg>`
  + `<rect x="1.5" y="1.5" width="137" height="137" fill="none" stroke="${ink}" stroke-width="3"/>`
  + (n ? dot(20, 20, 15, ink) + `<text x="20" y="27" text-anchor="middle" font-family="Arial, sans-serif" font-size="20" font-weight="700" fill="#fff">${n}</text>` : '');
export const close = (feature: Parameters<typeof detail>[1]) => image(tile(detail('Ostap', feature)), 140, 140);
// ---------- New in this lesson ----------

type Mood = 'solemn' | 'sad' | 'glad';
/** The album portrait with another mouth. Everything else in the face and the clothes stays the same. */
function face(who: Person, mood: Mood) {
  const mouth = { solemn: path('M-9 24H9', 'none', 2.6), sad: path('M-10 28Q0 19 10 28', 'none', 2.6), glad: only(who).mouth }[mood];
  return Object.values({ ...only(who), mouth }).join('');
}
const sky = (w: number, h: number, colour = '#bcd3d8') => `<rect width="${w}" height="${h}" fill="${colour}"/>`;
/** An umbrella with its handle at 0,0. */
const umbrella = (scale = 1, tilt = 0) => `<g transform="rotate(${tilt}) scale(${scale})">` + path('M0 8V-150', 'none', 5) + path('M0 8q0 14 12 12', 'none', 5)
  + path('M-104 -132Q-92 -222 0 -226Q92 -222 104 -132Q86 -148 69 -132Q52 -148 35 -132Q17 -148 0 -132Q-17 -148 -35 -132Q-52 -148 -69 -132Q-86 -148 -104 -132Z', pine)
  + path('M0 -226V-134M0 -226Q-34 -196 -35 -134M0 -226Q34 -196 35 -134', 'none', 2) + [-52, 0, 52].map(x => flower(x, -166)).join('') + '</g>';
const jacket = '#8a6b3c';
const strangerIn = (mouth?: string) => Object.values({ ...parts('Andrii', jacket, '#b5652f', 'part'), ...(mouth ? { mouth } : {}) }).join('');
/** A bent arm in a sleeve, from the shoulder over the elbow to the hand. */
const arm = (d: string, colour: string, x: number, y: number) => [[ink, 21], [colour, 15]].map(([stroke, w]) => `<path d="${d}" fill="none" stroke="${stroke}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round"/>`).join('')
  + `<circle cx="${x}" cy="${y}" r="9" fill="#ffcb97" stroke="${ink}" stroke-width="3"/>`;
const puddle = (x: number, y: number, w: number) => `<ellipse cx="${x}" cy="${y}" rx="${w}" ry="7" fill="#8fc0cc"/>`;
const walk = (body: string) => sky(592, 368) + path('M0 120Q150 70 300 112Q460 66 592 116V240H0Z', '#7fa07a', 0) + bricks(-4, 178, 600, 128)
  + `<rect y="302" width="592" height="66" fill="#c9b48c"/>` + puddle(300, 330, 60) + puddle(520, 350, 46) + body + rain(592, 368);
const print = (body: string, w = 600, h = 376) => card(1, 1, w - 2, h - 2, paper) + `<svg x="11" y="11" width="${w - 22}" height="${h - 22}" viewBox="0 0 592 368" preserveAspectRatio="xMidYMid slice">${body}</svg>`;
const mariia = (mood: Mood, tall: number, size: number) => standing(face('Mariia', mood), looks.Mariia[0], tall, size);

/** Two consecutive photos of Mariia. The coat and the face are the same; she and the mouth have moved. */
export const waiting: DrawnScene = {
  width: 600, height: 376,
  svg: print(walk(at(170, 356, mariia('solemn', 236, .74)) + at(222, 250, umbrella(.98)) + arm('M208 212Q206 246 222 238', looks.Mariia[0], 222, 234)
    + at(486, 356, standing(strangerIn(path('M-9 25Q0 20 9 25', 'none', 2.6)), jacket, 250, .74))
    + `<g transform="translate(486 104) rotate(-7)">${card(-52, -12, 104, 20, paper)}</g>` + arm('M446 206Q420 160 442 116', jacket, 442, 113) + arm('M526 206Q552 158 530 104', jacket, 530, 102))),
  alt: 'The first photo. A woman with red-brown curls, glasses and a wine-red coat stands alone under a green umbrella. She isn’t smiling. On the right a young man without an umbrella holds a folder over his head in the rain.',
};
export const sharing: DrawnScene = {
  width: 600, height: 376,
  svg: print(walk(at(214, 356, mariia('glad', 236, .74)) + at(376, 356, standing(strangerIn(), jacket, 250, .74)) + at(300, 256, umbrella(1.04, 10)) + arm('M252 214Q270 250 300 236', looks.Mariia[0], 302, 236))),
  alt: 'The next photo. The same woman in the same coat is smiling. She holds the umbrella over the young man, and the rain falls on her own shoulder.',
};
export const cover: DrawnScene = {
  width: 600, height: 400,
  svg: card(6, 6, 588, 388, '#bcd3d8') + `<svg x="9" y="9" width="582" height="382" viewBox="9 9 582 382">` + path('M6 170Q150 100 310 160Q460 90 594 150V394H6Z', '#7fa07a', 0)
    + bricks(4, 250, 592, 150) + at(300, 296, face('Mariia', 'solemn'), 1.5) + at(438, 396, umbrella(1.62, -14)) + rain(600, 400) + '</svg>',
  alt: 'A woman with red-brown curls, glasses and a wine-red coat stands under a green umbrella in the rain. She isn’t smiling.',
};

/** Ostap more than fifty years ago. The face, the hair cut and the beard are those of today, in black. */
const bicycle = [365, 505].map(x => `<circle cx="${x}" cy="296" r="50" fill="none" stroke="${ink}" stroke-width="6"/>` + path(`M${x - 48} 296H${x + 48}M${x} 248V344M${x - 34} 262L${x + 34} 330M${x - 34} 330L${x + 34} 262`, 'none', 1) + dot(x, 296, 5, ink)).join('')
  + `<path d="M365 296L384 206M380 224H456L430 296L380 224M430 296H505L456 224L450 206" fill="none" stroke="${red}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>`
  + path('M384 206L388 192H352', 'none', 6) + card(430, 198, 42, 10, ink) + dot(430, 296, 9, ink);
export const young: DrawnScene = {
  width: 600, height: 376,
  svg: card(4, 4, 592, 368, paper) + card(17, 17, 566, 342, '#e3cf9f') + path('M18 262Q180 226 330 258Q460 236 582 262V358H18Z', '#a9a46a', 0)
    + at(232, 350, standing(draw('Ostap', '#7d6a45', black, 'beard'), '#7d6a45', 306, .82)) + bicycle + arm('M272 146L292 206L348 197', '#7d6a45', 352, 194),
  alt: 'A very old photo. Ostap has black hair and a long black beard. He holds the handlebars of a red bicycle.',
};

/** Marko twice. The kite is stuck in a tree, then it flies. */
const kite = (x: number, y: number, tilt: number) => `<g transform="translate(${x} ${y}) rotate(${tilt})">` + path('M0 -46L32 0L0 52L-32 0Z', red) + path('M0 -46V52M-32 0H32', 'none', 2) + path('M0 52q14 16 0 30t0 30', 'none', 3) + '</g>';
const tree = path('M196 300V150', 'none', 20) + dot(196, 92, 62, pine) + dot(150, 130, 42, pine) + dot(240, 130, 42, pine);
export const marko = (mood: 'sad' | 'glad'): LessonPicture => ({
  alt: mood === 'sad' ? 'Marko’s kite is stuck in a tree. The corners of his mouth turn down.' : 'Ten minutes later the kite is high in the sky. Marko is smiling.',
  ...picture(sky(280, 300, '#cfe5ea') + `<rect y="262" width="280" height="38" fill="#7fa07a"/>` + tree
    + (mood === 'sad' ? kite(196, 86, 28) : path('M112 214Q60 130 62 84', 'none', 2) + kite(62, 60, -14))
    + at(mood === 'sad' ? 74 : 104, 226, face('Marko', mood), .84), 280, 300),
});

/** The same grey cat, asleep and with a ball of wool. */
const fur = '#a9adb0';
const stripes = (d: string) => path(d, 'none', 5);
const catHead = (asleep: boolean) => path('M-34 -14L-34 -48L-12 -32Q0 -36 12 -32L34 -48L34 -14Q42 26 0 28Q-42 26 -34 -14Z', fur) + stripes('M-9 -30V-18M0 -32V-17M9 -30V-18')
  + (asleep ? path('M-22 -1q7 7 14 0M8 -1q7 7 14 0', 'none', 3) : [-1, 1].map(s => dot(s * 15, -2, 7, gold) + dot(s * 15, -2, 3.4, ink)).join(''))
  + path('M-4 9H4L0 13Z', '#ed9468', 2) + path('M0 13q-6 8 -12 3M0 13q6 8 12 3M-24 10L-50 6M-24 14L-50 18M24 10L50 6M24 14L50 18', 'none', 2);
export const cat = (asleep: boolean): LessonPicture => ({
  alt: asleep ? 'A grey cat lies asleep on a red cushion.' : 'The same grey cat leaps after a ball of blue wool.',
  ...picture(`<rect width="280" height="210" fill="#f3e3bd"/><rect y="168" width="280" height="42" fill="#c98f5a"/>`
    + (asleep ? path('M20 176Q24 146 140 148Q256 146 260 176Q256 200 140 200Q24 200 20 176Z', red) + path('M62 166Q52 92 142 92Q236 92 230 166Q150 182 62 166Z', fur) + stripes('M140 94V116M164 95V118M188 100V122')
      + path('M226 156Q240 178 196 176Q160 174 150 168', 'none', 15) + at(84, 142, catHead(true))
      : path('M206 92Q258 70 246 26', 'none', 15) + path('M84 108Q92 66 160 66Q214 70 216 104Q200 128 150 124Q104 128 84 108Z', fur) + stripes('M140 68V88M162 68V90M184 74V94')
      + path('M104 116L62 146M124 122L92 158M196 112L226 146M180 120L204 158', 'none', 13) + at(84, 78, catHead(false)) + dot(38, 164, 22, blue) + path('M22 156Q38 146 54 160M20 168Q38 158 56 172M58 176Q90 190 132 182', 'none', 2)), 280, 210),
});

/** Mariia at forty in front of the university, with the card from that birthday. */
export const university: DrawnScene = {
  width: 600, height: 376,
  svg: print(sky(592, 368, '#cfe5ea') + `<rect y="306" width="592" height="62" fill="#7fa07a"/>` + path('M40 306V120H552V306Z', '#c0503c') + path('M196 122L296 52L396 122Z', paper)
    + [214, 252, 322, 360].map(x => card(x, 124, 18, 182, paper)).join('') + card(276, 220, 40, 86, '#5a3526')
    + [74, 128, 424, 478].flatMap(x => [150, 226].map(y => card(x, y, 34, 50, '#acd6c6'))).join('')
    + at(168, 362, mariia('glad', 250, .82)) + `<g transform="translate(452 300) rotate(5)">${card(-68, -44, 136, 92, paper)}${flower(-48, -26)}${flower(48, -26)}`
    + `<text y="26" text-anchor="middle" font-family="Georgia, serif" font-size="54" font-weight="700" fill="${ink}">40</text></g>`
    + ([[92, 40, 148, 'Гарний день'], [420, 104, 232, 'Великий університет']] as const).map(([x, y, w, label]) => at(x, y, card(-w / 2, -18, w, 36, paper)
      + `<text y="7" text-anchor="middle" font-family="Georgia, serif" font-size="21" font-weight="700" fill="${ink}">${label}</text>`)).join('')),
  alt: 'An older photo. Mariia smiles in front of a big red building with four white columns. Paper labels name the university and the nice day. A birthday card on the photo says 40.',
};

/** The album portrait of Denys with the mouth he has in every photo. */
const denysSerious = denys.replace(path('M-10 21Q0 29 10 21', 'none', 2.6), path('M-9 24H9', 'none', 2.6));
export const denysHead = image(dot(60, 60, 59, '#acd6c6') + at(60, 56, denysSerious, .94), 120, 120);
/** The three people of the last exercise, with their names. */
export const three: DrawnScene = {
  width: 600, height: 236, alt: 'Three portraits with names. Mariia has curls and glasses. Bohdan has black hair and a moustache. Denys is a boy with dark hair and a straight face.',
  svg: ([['Mariia', portrait('Mariia')], ['Bohdan', portrait('Bohdan')], ['Denys', denysSerious]] as const).map(([name, body], i) =>
    at(6 + i * 199, 6, card(0, 0, 190, 224, paper) + `<svg x="11" y="11" width="168" height="160" viewBox="-70 -66 140 133"><rect x="-70" y="-66" width="140" height="133" fill="#acd6c6"/>${body}</svg>`
      + `<text x="95" y="206" text-anchor="middle" font-family="Georgia, serif" font-size="27" font-weight="700" fill="${ink}">${name}</text>`)).join(''),
};

/** The photo that opens the next lesson. */
export const book: DrawnScene = {
  width: 600, height: 340, alt: 'Bohdan opens a thick blue book at a table.',
  svg: print(sky(592, 368, '#f3e3bd') + at(296, 178, portrait('Bohdan'), 1.7) + `<rect y="296" width="592" height="72" fill="#c98f5a"/>`
    + path('M296 262Q240 232 172 246V330Q240 316 296 344Q352 316 420 330V246Q352 232 296 262Z', paper) + path('M296 262V344', 'none', 3)
    + path('M172 246L162 252V340Q240 326 296 352Q352 326 430 340V252L420 246V330Q352 316 296 344Q240 316 172 330Z', blue)
    + [272, 290, 308].map(y => path(`M192 ${y}Q236 ${y - 8} 278 ${y + 8}M314 ${y + 8}Q356 ${y - 8} 400 ${y}`, 'none', 1.8)).join(''), 600, 340),
};

/** One handwritten comment on the back of a photo. */
export function comment(text: string): LessonPicture {
  const { width, strokes } = layoutHandwriting(text);
  const scale = Math.min(1.25, 440 / width);
  return {
    alt: text,
    ...picture(`<rect width="480" height="130" rx="7" fill="#fffae8"/><path d="M0 ${20 + 36 * scale}H480M0 ${20 + 60 * scale}H480" stroke="#99bbd2"/>`
      + at(22, 20, `<g transform="${HANDWRITING_SLANT}" stroke="#193757" stroke-width="2.6" stroke-linecap="round" fill="none">`
        + strokes.map(({ d, x }) => `<path transform="translate(${x + 14} 0)" d="${d}"/>`).join('') + '</g>', scale), 480, 130),
  };
}
