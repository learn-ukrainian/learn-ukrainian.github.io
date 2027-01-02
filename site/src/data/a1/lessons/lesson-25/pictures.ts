import { HANDWRITING_SLANT, layoutHandwriting } from '../../../../components/letterStrokes';
import type { DrawnScene, LessonPicture } from '../../../../trail-post/lesson/lesson';

// The people come unchanged from the contact sheet of lesson 22 (d1799eb588). `parts` only cuts the portraits into layers.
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
const looks: Record<Person, [coat: string, hair: string, cut: string]> = {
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
function parts(who: Person, coat: string, hair: string, cut: string): Record<Layer, string> {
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
/** A whole person, copied from lesson 22. `tall` is the height above the ground at y = 0. */
function standing(body: string, coat: string, tall: number, size = .62) {
  const hem = -tall * .38;
  const seam = -tall + 136 * size; // where the portrait ends
  return [-1, 1].map(s => path(`M${s * 24 * size} ${hem}V-7h${s * 15}`, 'none', 21 * size + 5)).join('')
    + path(`M${-64 * size} ${seam - 2}L${-68 * size} ${hem}H${68 * size}L${64 * size} ${seam - 2}Z`, coat) + at(0, -tall + 45 * size, body, size)
    + `<rect x="${-61 * size}" y="${seam - 4}" width="${122 * size}" height="8" fill="${coat}"/>`
    + [-1, 1].map(s => path(`M${s * 42 * size} ${seam - 12 * size}V${hem - (hem - seam) * .25}`, 'none', 2)).join('');
}

// ---------- New people: the neighbours and the man who walks past ----------

type Guest = 'Taras' | 'Oksana' | 'Pavlo';
const olive = '#6d7b35';
const teal = '#2c8087';
const orange = '#cf7a2e';
const cap = path('M-41 -20Q-40 -56 2 -56Q42 -54 41 -20Q0 -34 -41 -20Z', '#4b4f58') + path('M-41 -20Q-4 -36 36 -23L54 -15Q20 -24 -41 -20Z', '#4b4f58');
const collar = path('M-27 39L-14 65L0 52L14 65L27 39L0 47Z', '#e7d7b0');
const guests: Record<Guest, { coat: string; body: string }> = {
  Taras: { coat: olive, body: Object.values({ ...parts('Ostap', olive, '#9a9892', 'part'), trim: collar }).join('') + cap },
  Oksana: { coat: teal, body: draw('Olena', teal, '#2d2530', 'curls') + [-1, 1].map(s => dot(s * 41, 22, 5, gold)).join('') },
  Pavlo: { coat: orange, body: Object.values({ ...parts('Ostap', orange, '#8a4b22', 'beard'), trim: '' }).join('') },
};
const body = (who: Person | Guest) => (who in guests ? guests[who as Guest].body : portrait(who as Person));
const coat = (who: Person | Guest) => (who in guests ? guests[who as Guest].coat : looks[who as Person][0]);
const figure = (who: Person | Guest, x: number, y: number, tall: number, size = .62) => at(x, y, standing(body(who), coat(who), tall, size));
const face = (who: Person | Guest, x: number, y: number, scale: number) => at(x, y, body(who), scale);

const hand = (x: number, y: number, r = 9) => `<circle cx="${x}" cy="${y}" r="${r}" fill="#ffcb97" stroke="${ink}" stroke-width="3"/>`;
const arm = (d: string, colour: string, x: number, y: number) => [[ink, 21], [colour, 15]].map(([stroke, w]) =>
  `<path d="${d}" fill="none" stroke="${stroke}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round"/>`).join('') + hand(x, y);
/** The yellow bubble of lesson 24: its point shows who speaks. */
const bubble = (x: number, y: number, inside: string, left = true, scale = 1) => at(x, y, path(left ? 'M-30 18L-52 44L-8 25Z' : 'M30 18L52 44L8 25Z', '#ffe14d')
  + `<ellipse rx="42" ry="28" fill="#ffe14d" stroke="${ink}" stroke-width="3"/><path d="${left ? 'M-28 15L-12 22' : 'M28 15L12 22'}" stroke="#ffe14d" stroke-width="7"/>${inside}`, scale);
const speaking = [-17, 0, 17].map(d => dot(d, 0, 5, ink)).join('');

// ---------- The front of the house ----------

const wall = '#e9c98d';
const tree = (x: number, y: number, s = 1) => at(x, y, path('M0 0V-74', 'none', 12) + dot(0, -98, 42, pine), s);
const door = (x: number, y: number, open: boolean) => at(x, y, card(-72, -226, 144, 226, '#7d4a2f') + (open ? `<rect x="-60" y="-214" width="120" height="214" fill="#f6e2ae"/>` + path('M-60 -214L-98 -200V8L-60 0Z', '#a9603a')
  : `<rect x="-60" y="-214" width="120" height="214" fill="#a9603a"/>` + card(-44, -198, 88, 78, '#8c4a2c') + card(-44, -102, 88, 82, '#8c4a2c') + dot(48, -104, 7, gold)));
const windowPane = (x: number, y: number) => card(x, y, 92, 104, '#9ed2d6') + path(`M${x + 46} ${y}V${y + 104}M${x} ${y + 52}H${x + 92}`, 'none', 3) + card(x - 6, y + 104, 104, 12, paper);
const front = (open = false) => `<rect width="600" height="400" fill="${wall}"/>` + Array.from({ length: 7 }, (_, i) => `<path d="M0 ${44 + i * 44}H600" stroke="#dcb776" stroke-width="3"/>`).join('')
  + windowPane(40, 74) + windowPane(468, 74) + door(300, 318, open) + `<rect y="316" width="600" height="84" fill="#b9b09a"/>` + card(202, 312, 196, 20, '#d8cdb2');
const frame = (inner: string, w = 600, h = 400) => `<svg width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">${inner}</svg><rect x="1.5" y="1.5" width="${w - 3}" height="${h - 3}" fill="none" stroke="${ink}" stroke-width="3"/>`;
const camera = (count: string) => path('M0 -8L-52 104M0 -8L52 104M0 -8V108', 'none', 8) + card(-46, -68, 92, 62, '#3a3b45') + dot(-10, -37, 21, '#9fb7bd') + dot(-10, -37, 12, '#24211f')
  + `<rect x="17" y="-60" width="24" height="24" fill="${gold}" stroke="${ink}" stroke-width="2"/><text x="29" y="-42" text-anchor="middle" font-family="Arial, sans-serif" font-size="17" font-weight="700" fill="${ink}">${count}</text>`;
/** A place in the photo where nobody is standing yet. */
const gap = (x: number, y: number, tall: number) => `<path d="M${x - 34} ${y}V${y - tall + 78}Q${x - 34} ${y - tall + 56} ${x - 16} ${y - tall + 52}A26 28 0 1 1 ${x + 16} ${y - tall + 52}Q${x + 34} ${y - tall + 56} ${x + 34} ${y - tall + 78}V${y}Z" fill="#fff8e2" fill-opacity=".7" stroke="${ink}" stroke-width="4" stroke-dasharray="9 9"/>`;

export const cover: DrawnScene = {
  width: 600, height: 400,
  svg: frame(front() + figure('Mariia', 148, 366, 214) + figure('Marko', 232, 370, 172, .56) + gap(312, 366, 236) + gap(396, 366, 218) + figure('Nina', 478, 366, 212) + at(546, 300, camera('10'), .84)),
  alt: 'Mariia, Marko and Nina wait in front of a house door for a photo. Between them are two dashed outlines where nobody is standing. A camera with the number 10 on its timer is ready on a tripod.',
};

// ---------- Where is everybody? ----------

const small = (alt: string, inner: string, w = 280, h = 210): LessonPicture => ({ alt, src: image(inner, w, h) });
const floor = (fill: string) => `<rect width="280" height="210" fill="#cfe0da"/><rect y="164" width="280" height="46" fill="${fill}" stroke="${ink}" stroke-width="3"/>`;
const headphones = path('M-42 2Q-44 -58 0 -58Q44 -58 42 2', 'none', 8) + [-1, 1].map(s => card(s * 42 - 9, -14, 18, 32, red)).join('');
export const rooms = {
  listeners: small('Marko and Sofiia sit side by side on a sofa with headphones on. Their mouths are closed.', floor('#c98f5a') + card(22, 62, 236, 112, '#7f9a6b') + at(92, 104, portrait('Marko') + headphones, .84) + at(188, 112, portrait('Sofiia') + headphones, .74)),
  thinking: small('Bohdan sits in front of six closed boxes with his chin on his hand.', floor('#c98f5a') + ([[150, 116], [206, 116], [150, 72], [206, 72], [150, 28], [206, 28]] as const).map(([x, y]) => card(x, y, 54, 44, '#d8a24a') + path(`M${x} ${y + 14}H${x + 54}`, 'none', 2.5)).join('')
    + face('Bohdan', 78, 92, 1.02) + arm('M136 180Q134 154 104 142', looks.Bohdan[0], 100, 138)),
  walking: small('Taras and Oksana walk side by side past the trees in a park. Taras has a phone at his ear, and the speech bubble is his.', `<rect width="280" height="210" fill="#cfe5ea"/>` + tree(24, 172) + tree(262, 172) + `<rect y="164" width="280" height="46" fill="#9fb06f"/><path d="M-4 204Q140 176 284 198V214H-4Z" fill="#e0cb98"/>`
    + figure('Taras', 104, 202, 150, .54) + card(124, 62, 11, 25, '#24211f', ink, 2) + figure('Oksana', 180, 202, 138, .52) + bubble(160, 30, speaking, true, .72)),
};

// ---------- At the door ----------

/** The hall: Olena has opened the door, and Nina stands outside in the light. */
export const arrival: DrawnScene = {
  width: 600, height: 400,
  alt: 'The door from inside. Olena has just opened it, and Nina stands on the step and waves. Behind Olena another door leads to a dark room, and nobody can be seen in it.',
  svg: frame(`<rect width="600" height="400" fill="#d9e3cf"/><rect y="330" width="600" height="70" fill="#c98f5a" stroke="${ink}" stroke-width="3"/>` + card(330, 40, 190, 294, '#7d4a2f') + `<rect x="344" y="54" width="162" height="280" fill="#bfe3ea"/><rect x="344" y="270" width="162" height="64" fill="#9fb06f"/>` + path('M506 54L572 34V354L506 334Z', '#a9603a')
    + card(40, 70, 118, 264, '#7d4a2f') + `<rect x="50" y="80" width="98" height="254" fill="#3d3a46"/>` + figure('Nina', 424, 346, 236, .68) + arm('M458 236Q492 214 486 176', looks.Nina[0], 486, 170) + figure('Olena', 250, 372, 256, .74)),
};
/** The step in front of the house, seen from the garden. */
export const neighbours: DrawnScene = {
  width: 600, height: 400,
  alt: 'Later, in front of the house. Taras in a flat cap and Oksana with dark curls have come through the garden. Olena points to Taras, and Nina stands beside her.',
  svg: frame(front(true) + tree(20, 330, .9) + figure('Nina', 108, 378, 226, .66) + figure('Olena', 206, 378, 234, .68) + arm('M244 266Q292 262 322 252', looks.Olena[0], 330, 250) + figure('Taras', 414, 378, 262, .72) + figure('Oksana', 520, 378, 236, .7)),
};

/** Talking about somebody, or to somebody: the bubble always points at the speaker. */
export function talk(kind: 'about' | 'to', who: 'Taras' | 'Oksana'): LessonPicture {
  const about = kind === 'about';
  return {
    alt: about ? `Olena talks to Nina. In her speech bubble is a small portrait of ${who}.` : `Nina and ${who} face each other. The speech bubble is Nina’s.`,
    src: image(`<rect width="480" height="250" fill="${about ? '#d9e8e2' : wall}"/>` + (about ? face('Olena', 110, 156, 1.02) + face('Nina', 372, 156, 1.02)
      + path('M176 110L150 136L206 122Z', '#ffe14d') + `<ellipse cx="240" cy="70" rx="76" ry="60" fill="#ffe14d" stroke="${ink}" stroke-width="3"/>` + face(who, 240, 62, .56)
      : face('Nina', 110, 156, 1.02) + face(who, 372, 156, 1.02) + bubble(210, 70, speaking, true, 1.3)) + `<rect x="1.5" y="1.5" width="477" height="247" fill="none" stroke="${ink}" stroke-width="3"/>`, 480, 250),
  };
}

// ---------- Handwriting, with the comma and the exclamation mark that the shared letters lack ----------

const mark = { ',': ['M4 57 Q7 62 1 70', 12], '!': ['M9 14 L5 48 M4 59 h.1', 14], '?': ['M2 22 Q6 8 14 12 Q22 20 10 32 Q5 38 6 48 M4 59 h.1', 24] } as const;
export function byHand(text: string) {
  let x = 0;
  const strokes: string[] = [];
  for (const piece of text.split(/([,!?])/).filter(Boolean)) {
    if (piece in mark) {
      const [d, width] = mark[piece as keyof typeof mark];
      strokes.push(`<path transform="translate(${x} 0)" d="${d}"/>`);
      x += width;
    } else {
      const words = piece.trim();
      const { width, strokes: drawn } = layoutHandwriting(words);
      const start = x ? x - 8 : 0;
      strokes.push(...drawn.map(({ d, x: left }) => `<path transform="translate(${start + left} 0)" d="${d}"/>`));
      x = start + width;
    }
  }
  return { width: x + 14, svg: `<g transform="${HANDWRITING_SLANT}" stroke="#193757" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" fill="none">${strokes.join('')}</g>` };
}
/** One or two joined lines on ruled paper. */
export function ruled(...texts: string[]): DrawnScene {
  const drawn = texts.map(byHand);
  const width = Math.max(...drawn.map(line => line.width)) + 10;
  const height = 92 * texts.length;
  return {
    width, height, alt: `Joined handwriting for ${texts.join(' ')}`,
    svg: `<rect width="${width}" height="${height}" fill="#fffae8"/>` + drawn.map((line, i) => `<g transform="translate(0 ${i * 92})"><path d="M0 36H${width}M0 60H${width}" stroke="#99bbd2"/>${line.svg}</g>`).join(''),
  };
}
/** An envelope with its greeting in place of a name and an address. */
export function envelope(...texts: string[]): LessonPicture {
  const drawn = texts.map(byHand);
  const scale = Math.min(1.1, 392 / Math.max(...drawn.map(line => line.width)));
  const top = texts.length > 1 ? 62 : 104;
  return {
    alt: `The envelope says ${texts.join(' ')}`,
    src: image(`<rect width="480" height="270" fill="#c98f5a"/>` + card(16, 16, 448, 238, '#fffae8') + path('M18 20L240 96L462 20', 'none', 2.5).replace(`stroke="${ink}"`, 'stroke="#d3c08d"')
      + drawn.map((line, i) => at(44, top + i * 86, line.svg, scale)).join(''), 480, 270),
  };
}

// ---------- Prints from the shelf ----------

const cat = (fur: string, old: boolean) => path('M-30 -22L-34 -58L-12 -40Q0 -44 12 -40L34 -58L30 -22Q36 8 0 14Q-36 8 -30 -22Z', fur) + [-13, 13].map(x => (old ? path(`M${x - 7} -16q7 6 14 0`, 'none', 3) : dot(x, -16, 5, '#5b8f3a') + dot(x, -16, 2.4, ink))).join('')
  + path('M-3 -5H3L0 -1Z', '#d8836d', 2) + path('M-10 -2L-32 -6M-10 2L-31 6M10 -2L32 -6M10 2L31 6', 'none', 1.8);
export const cats = (old: boolean): LessonPicture => small(old ? 'A print of a big grey cat. It is asleep on a cushion.' : 'A print of a very small ginger kitten. Its eyes are wide open.', floor(old ? '#c98f5a' : '#9fb06f')
  + (old ? path('M46 176Q140 146 236 176Q246 204 140 204Q36 204 46 176Z', red) + path('M62 164Q80 96 158 104Q226 112 222 166Q140 188 62 164Z', '#9b9ba1') + at(94, 134, cat('#9b9ba1', true), 1.02) + path('M222 160Q252 140 236 118', 'none', 12)
    : path('M118 170Q112 122 140 118Q168 122 162 170Z', '#e09a4b') + at(140, 118, cat('#e09a4b', false), .72)));

const rucksack = [-1, 1].map(s => path(`M${s * 36} 46V90`, 'none', 11) + `<path d="M${s * 36} 46V90" stroke="${red}" stroke-width="6"/>`).join('');
const yurko = draw('Andrii', '#4d8a5c', '#241d22', 'part') + rucksack;
const daryna = draw('Olena', '#8c5a9e', '#c98a3c', 'bob') + rucksack;
export const school = {
  friend: small('Marko stands beside a boy with black hair. Both have rucksacks on.', `<rect width="280" height="210" fill="#d9e8e2"/>` + at(90, 116, portrait('Marko') + rucksack, .98) + at(192, 116, yurko, .98)),
  girl: small('Marko stands beside a girl with fair hair. Both have rucksacks on.', `<rect width="280" height="210" fill="#f3e3bd"/>` + at(90, 116, portrait('Marko') + rucksack, .98) + at(192, 116, daryna, .98)),
};

/** The photo that Olena wants to take again: four friends in the same doorway, twenty-five years younger. */
const youngTaras = Object.values({ ...parts('Ostap', olive, '#5a4636', 'part'), trim: collar }).join('');
const youngBohdan = Object.values({ ...parts('Bohdan', looks.Bohdan[0], looks.Bohdan[1], 'crop'), extras: '' }).join('');
const old = (inner: string, coatOf: string, x: number, tall: number, size = .64) => at(x, 366, standing(inner, coatOf, tall, size));
export const oldPrint: DrawnScene = {
  width: 600, height: 400,
  alt: 'A brown old photo of four young people in front of the same door. Behind them, at the two edges of the photo, a man with a hat and a woman with a bag are walking past.',
  svg: frame(front() + at(48, 340, standing(draw('Ostap', '#6b6b6b', '#4a4038', 'crop') + path('M-52 -26H52M-34 -28Q-30 -62 0 -60Q30 -62 34 -28Z', '#4b4f58', 5), '#6b6b6b', 206, .52))
    + at(556, 340, standing(draw('Olena', '#8a8172', '#4a3a30', 'bob'), '#8a8172', 194, .5)) + card(512, 262, 28, 30, '#6b4a35')
    + old(youngBohdan, looks.Bohdan[0], 180, 246) + old(Object.values({ ...parts('Mariia', ...looks.Mariia) }).join(''), looks.Mariia[0], 262, 220) + old(draw('Olena', teal, '#2d2530', 'curls'), teal, 344, 222) + old(youngTaras, olive, 428, 244)
    + `<rect width="600" height="400" fill="#a8763e" fill-opacity=".45"/>`),
};
const serif = (x: number, y: number, text: string, size = 28, weight = 700) => `<text x="${x}" y="${y}" font-family="Georgia, 'Noto Serif', serif" font-size="${size}" font-weight="${weight}" fill="${ink}">${text}</text>`;
/** What is written on its back. */
export const oldBack: DrawnScene = {
  width: 480, height: 330,
  alt: 'The back of the old photo. Under the word чолові́к stand Ім\'я́ and Прі́звище, each with an empty line. Under the word жі́нка stand the same two words, and their lines are empty too.',
  svg: `<rect x="1.5" y="1.5" width="477" height="327" rx="7" fill="#f3e3bd" stroke="${ink}" stroke-width="3"/><path d="M24 164H456" stroke="#c9a96c" stroke-width="2"/>`
    + ['чолові\u0301к', 'жі\u0301нка'].map((word, i) => at(0, i * 156, serif(30, 50, word, 32) + ["Ім'я\u0301", 'Прі\u0301звище'].map((label, j) => serif(30, 94 + j * 40, label, 26, 400) + `<path d="M190 ${98 + j * 40}H446" stroke="${ink}" stroke-width="2.5"/>`).join(''))).join(''),
};

// ---------- Ten seconds ----------

const row = (last: string) => figure('Taras', 92, 368, 244, .66) + figure('Oksana', 164, 372, 222, .64) + figure('Mariia', 236, 372, 220, .64) + figure('Bohdan', 312, 368, 244, .66) + last + figure('Nina', 468, 372, 218, .64)
  + figure('Marko', 200, 392, 148, .5) + figure('Sofiia', 276, 394, 112, .44)
  + at(276, 352, card(-17, -15, 34, 30, '#cfe0dc', ink, 2) + at(0, 6, cat('#9b9ba1', true), .36));
const passing = figure('Pavlo', 552, 360, 226, .6);
/** Everybody is in place except the person behind the camera. */
export const almost: DrawnScene = {
  width: 600, height: 400, svg: frame(front() + row(gap(392, 370, 218)) + passing),
  alt: 'Everybody stands in front of the door: Taras, Oksana, Mariia, Bohdan and Nina, with Marko and Sofiia in front. Sofiia is holding a photo of the grey cat. Pavlo with a ginger beard is at the right edge. Between Bohdan and Nina there is one dashed outline where nobody is standing.',
};
export const complete: DrawnScene = {
  width: 600, height: 400, svg: frame(front() + row(figure('Olena', 392, 372, 222, .64)) + passing),
  alt: 'The finished photo. Olena now stands between Bohdan and Nina, and the last gap has gone.',
};

// ---------- Small pictures for the word cards ----------

const tile = (inner: string, fill = '#fdf6e6') => image(`<rect x="1.5" y="1.5" width="137" height="137" rx="7" fill="${fill}" stroke="${ink}" stroke-width="3"/>${inner}`, 140, 140);
const skin = '#ffcb97';
export const icon = {
  taras: tile(face('Taras', 70, 72, .84), '#acd6c6'),
  oksana: tile(face('Oksana', 70, 72, .84), '#acd6c6'),
  // A hand that points at a print, and one that waves somebody over.
  here: tile(card(84, 34, 44, 58, '#a9dbd1') + dot(106, 56, 10, skin) + path('M92 88Q106 64 120 88Z', red, 2) + path('M12 84H40L48 66Q54 62 58 68L54 78H76Q83 82 76 88H56Q60 94 54 98Q56 104 48 106H26L12 112Z', skin)),
  over: tile(path('M46 128V96Q34 82 34 66L30 46Q32 38 38 42L46 62V30Q50 22 56 30L58 58L62 26Q68 20 72 28L70 60L80 34Q87 30 88 38L82 66L92 54Q100 52 98 60Q92 84 80 98V128Z', skin) + path('M124 34Q116 66 104 78M104 60V80L122 76', 'none', 5)),
  quick: tile(dot(70, 76, 46, ink) + dot(70, 76, 40, paper) + path('M70 76V46M70 76L92 90', 'none', 5) + card(60, 14, 20, 14, red) + path('M112 34L122 24', 'none', 6)),
  quiet: tile(face('Bohdan', 64, 74, .86) + path('M64 122V94', 'none', 17) + `<path d="M64 122V94" stroke="${skin}" stroke-width="11" stroke-linecap="round"/>`),
  pupil: tile(at(70, 74, yurko, .84), '#d9e8e2'),
  girlPupil: tile(at(70, 74, daryna, .84), '#f3e3bd'),
};
