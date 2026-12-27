import { HANDWRITING_SLANT, layoutHandwriting } from '../../../../components/letterStrokes';
import type { DrawnScene, LessonPicture } from '../../../../trail-post/lesson/lesson';

const ink = '#392224';
const paper = '#fff2ce';
const red = '#b93322';
const gold = '#ffbc42';
const blue = '#285a99';
const pine = '#146052';
const skin = '#ffcb97';
/** A colour of art.css. It has a value for the day and one for the night. */
const v = (name: string) => `var(--art-${name})`;
const path = (d: string, fill = 'none', w = 3) =>
  `<path d="${d}" fill="${fill}" stroke="${ink}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round"/>`;
const dot = (x: number, y: number, r: number, colour: string) => `<circle cx="${x}" cy="${y}" r="${r}" fill="${colour}"/>`;
const oval = (x: number, y: number, rx: number, ry: number, fill: string, w = 3) => `<ellipse cx="${x}" cy="${y}" rx="${rx}" ry="${ry}" fill="${fill}" stroke="${ink}" stroke-width="${w}"/>`;
const at = (x: number, y: number, body: string, scale = 1) => `<g transform="translate(${x} ${y}) scale(${scale})">${body}</g>`;
const card = (x: number, y: number, w: number, h: number, fill: string, weight = 3) =>
  `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="7" fill="${fill}" stroke="${ink}" stroke-width="${weight}"/>`;
const plain = (x: number, y: number, w: number, h: number, fill: string) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${fill}"/>`;
const flower = (x: number, y: number) => at(x, y, [-6, 6].map(i => dot(i, 0, 5, paper) + dot(0, i, 5, paper)).join('') + dot(0, 0, 4, gold));
const frame = (inner: string, w = 600, h = 400) => `<svg width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">${inner}</svg><rect x="1.5" y="1.5" width="${w - 3}" height="${h - 3}" fill="none" stroke="${ink}" stroke-width="3"/>`;
const small = (alt: string, inner: string, w = 280, h = 210): LessonPicture => ({
  alt, src: 'data:image/svg+xml,' + encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">${inner}</svg>`),
});

// ---------- People. Nina, Taras and Oksana come unchanged from lesson 25. ----------

type Person = 'Nina' | 'Taras' | 'Oksana' | 'Barista' | 'Customer' | 'Pupil';
const olive = '#6d7b35';
/** Coat, hair colour and cut. */
const looks: Record<Person, [coat: string, hair: string, cut: 'bob' | 'part' | 'curls' | 'long' | 'beard' | 'crop']> = {
  Nina: [blue, '#5b2b22', 'bob'],
  Taras: [olive, '#9a9892', 'part'],
  Oksana: ['#2c8087', '#2d2530', 'curls'],
  Barista: [paper, '#c4572b', 'long'],
  Customer: ['#7a3b5e', '#2b2226', 'beard'],
  Pupil: ['#8c5a9e', '#c98a3c', 'crop'],
};
const cap = path('M-41 -20Q-40 -56 2 -56Q42 -54 41 -20Q0 -34 -41 -20Z', '#4b4f58') + path('M-41 -20Q-4 -36 36 -23L54 -15Q20 -24 -41 -20Z', '#4b4f58');
const collar = path('M-27 39L-14 65L0 52L14 65L27 39L0 47Z', '#e7d7b0');
const trims: Partial<Record<Person, string>> = {
  Taras: collar,
  Customer: '',
  Barista: path('M-30 91V58H30V91Z', pine) + path('M-24 58L-20 38M24 58L20 38', 'none', 5),
  Pupil: [-1, 1].map(s => path(`M${s * 36} 46V90`, 'none', 11) + `<path d="M${s * 36} 46V90" stroke="${red}" stroke-width="6"/>`).join(''),
};
function portrait(who: Person) {
  const [coat, hair, cut] = looks[who];
  const back = cut === 'long' || cut === 'bob' ? path(`M-43 ${cut === 'long' ? 77 : 39} Q-52 -55 0 -49 Q48 -54 44 ${cut === 'long' ? 77 : 39}Z`, hair)
    : cut === 'curls' ? [-1, 1].map(s => dot(29 * s, -20, 20, hair) + dot(35 * s, 4, 17, hair) + dot(27 * s, 24, 18, hair)).join('') : '';
  const fringe = cut === 'crop' ? 'M-36 0Q-48 -40 -15 -44L-8 -52L1 -46L15 -50Q45 -42 35 0L26 -23L11 -19L14 -27L-20 -17L-27 -25Z'
    : cut === 'beard' ? 'M-36 2Q-44 -52 0 -46Q43 -44 36 2L27 -17Q1 -42 -26 -18Z'
    : 'M-37 3Q-50 -43 -5 -47Q39 -51 37 2Q18 -8 12 -30Q2 -13 -25 -12Z';
  return back + path('M-64 91Q-63 42 -14 37L0 42L14 37Q64 41 64 91Z', coat) + (trims[who] ?? flower(31, 65))
    + path('M-32 -6C-51 -17 -46 15 -32 14C-24 55 25 55 32 14C46 15 51 -17 32 -6Q34 -42 0 -42Q-35 -42 -32 -6Z', skin) + path(fringe, hair)
    + [-1, 1].map(s => dot(s * 14, 1, 5, ink) + dot(s * 14, 1, 2.8, ink) + dot(s * 14 + 1, 0, 1.3, '#fff') + path(`M${s * 8} -8q${s * 6} -4 ${s * 13} 0`, 'none', 2.5) + dot(s * 23, 12, 5, '#ed9468')).join('')
    + path('M0 4l-3 7h5', 'none', 2)
    + (cut === 'beard' ? path('M-33 9Q-15 24 0 14Q16 24 33 9Q38 57 1 77Q-35 55 -33 9Z', hair) + path('M-14 41L-6 55M13 39L7 58', 'none', 1.8) : '')
    + path('M-10 21Q0 29 10 21', 'none', 2.6)
    + (who === 'Taras' ? cap : who === 'Oksana' ? [-1, 1].map(s => dot(s * 41, 22, 5, gold)).join('') : '');
}
/** Nina from behind, with the same bob. */
const ninaBack = path('M-15 22V56H15V22Z', skin) + path('M-64 91Q-63 46 -17 42Q0 52 17 42Q64 46 64 91Z', blue)
  + path('M-43 39Q-52 -55 0 -49Q48 -54 44 39Q22 47 0 44Q-22 47 -43 39Z', '#5b2b22') + '<path d="M-22 -32Q-9 -42 11 -41M-31 -12Q-31 -22 -25 -27" fill="none" stroke="#9b5a45" stroke-width="4" stroke-linecap="round"/>';
/** A whole person, copied from lesson 22. `tall` is the height above the ground at y = 0. */
function standing(body: string, coat: string, tall: number, size = .62) {
  const hem = -tall * .38;
  const seam = -tall + 136 * size; // where the portrait ends
  return [-1, 1].map(s => path(`M${s * 24 * size} ${hem}V-7h${s * 15}`, 'none', 21 * size + 5)).join('')
    + path(`M${-64 * size} ${seam - 2}L${-68 * size} ${hem}H${68 * size}L${64 * size} ${seam - 2}Z`, coat) + at(0, -tall + 45 * size, body, size)
    + plain(-61 * size, seam - 4, 122 * size, 8, coat);
}
const figure = (who: Person, x: number, y: number, tall: number, size = .62) => at(x, y, standing(portrait(who), looks[who][0], tall, size));
const face = (who: Person, x: number, y: number, scale: number) => at(x, y, portrait(who), scale);
const hand = (x: number, y: number, r = 9) => `<circle cx="${x}" cy="${y}" r="${r}" fill="${skin}" stroke="${ink}" stroke-width="3"/>`;
const arm = (d: string, colour: string, x: number, y: number, w = 15) => [[ink, w + 6], [colour, w]].map(([stroke, width]) =>
  `<path d="${d}" fill="none" stroke="${stroke}" stroke-width="${width}" stroke-linecap="round" stroke-linejoin="round"/>`).join('') + hand(x, y, w * .62);

// ---------- Drinks. Each stands on y = 0. ----------

const espresso = '#4a2a1c';
const latte = '#c99566';
const tea = '#cf7a24';
const compote = '#a02338';
const milk = '#fffdf4';
const water = '#c4e4ee';
const steam = (y: number, colour = '#8d8a86') => `<path d="${[-14, 0, 14].map(x => `M${x} ${y}q-8 -9 0 -18t0 -18`).join('')}" fill="none" stroke="${colour}" stroke-width="4" stroke-linecap="round"/>`;
const cup = (drink: string) => oval(0, -3, 54, 9, paper) + path('M35 -44Q64 -48 58 -28Q52 -13 27 -17', 'none', 7) + path('M-38 -54Q-36 -6 -16 -4H16Q36 -6 38 -54Z', paper)
  + `<path d="M-35 -32Q0 -22 35 -32" fill="none" stroke="${blue}" stroke-width="4"/>` + oval(0, -54, 38, 11, paper) + oval(0, -53, 30, 7, drink, 2);
const mug = (drink: string) => path('M34 -50Q66 -52 62 -30Q58 -10 32 -14', 'none', 8) + path('M-36 -64V-8Q-36 0 -26 0H26Q36 0 36 -8V-64Z', gold) + oval(0, -64, 36, 10, gold) + oval(0, -63, 29, 7, drink, 2);
const ice = [[-9, -58, 12], [9, -48, -14], [-5, -36, 20]].map(([x, y, turn]) => `<rect x="-7" y="-7" width="14" height="14" rx="2" transform="translate(${x} ${y}) rotate(${turn})" fill="#f4fcff" stroke="#6d9fb2" stroke-width="2"/>`).join('');
const glass = (drink: string, cold = false) => path('M-27 -88L-21 0H21L27 -88Z', '#eef7f6') + `<path d="M-24 -70L-19.500 -3H19.500L24 -70Z" fill="${drink}"/>` + `<ellipse cx="0" cy="-70" rx="24" ry="5" fill="${drink}" stroke="${ink}" stroke-width="1.500"/>`
  + (cold ? ice : '') + `<path d="M-16 -60L-13 -14" stroke="#fff" stroke-width="4" stroke-linecap="round" opacity=".7"/>` + `<ellipse cx="0" cy="-88" rx="27" ry="6" fill="none" stroke="${ink}" stroke-width="3"/>`;
/** A glass with a handle and the tag of a tea bag, so nobody takes it for the compote. */
const teaGlass = path('M24 -60Q52 -60 48 -38Q44 -20 21 -24', 'none', 6) + glass(tea) + path('M-20 -84Q-40 -78 -36 -54', 'none', 1.8) + card(-45, -54, 18, 20, '#f6d36b', 2);
const fruit = [[-20, -12, red], [-4, -10, '#5e1430'], [13, -13, red], [24, -9, '#e7a23c'], [3, -21, '#e7a23c'], [-12, -25, '#5e1430']].map(([x, y, c]) => `<circle cx="${x}" cy="${y}" r="8" fill="${c}" stroke="${ink}" stroke-width="1.500"/>`).join('');
const jug = (drink: string, inside = fruit) => path('M36 -98Q82 -98 74 -58Q68 -30 46 -34', 'none', 9) + path('M-38 -122Q-30 -90 -46 -62Q-58 -6 -32 0H32Q58 -6 46 -62Q30 -90 38 -118L52 -126Z', '#eef7f6')
  + `<path d="M-37 -80Q-52 -52 -46 -22Q-42 -4 -31 -3H31Q42 -4 46 -22Q52 -52 37 -80Z" fill="${drink}"/>` + inside;
const iceBig = at(0, -6, ice, 1.25);
const bottle = path('M-9 -108H9V-78Q24 -66 24 -48V0H-24V-48Q-24 -66 -9 -78Z', '#6b1c35') + card(-18, -44, 36, 28, paper, 2) + plain(-7, -112, 14, 12, '#d8a24a');
const beer = path('M26 -60Q58 -60 54 -36Q50 -14 26 -18', 'none', 8) + path('M-28 -72V-2H28V-72Z', '#eeb03c') + [-18, -2, 14, 26, -28].map(x => oval(x, -74, 12, 10, '#fffaf0', 2)).join('') + path('M-12 -52V-16M4 -52V-16', 'none', 2);
/** A paper cup without a lid. */
const paperCup = (drink: string, name = '') => path('M-30 -84L-21 0H21L30 -84Z', paper) + path('M-27.500 -62L-23.500 -20H23.500L27.500 -62Z', '#c98f5a', 2) + oval(0, -84, 30, 8, paper) + oval(0, -83, 24, 5, drink, 2) + name;
/** The compote to take away: a tall clear cup. */
const redCup = glass(compote) + at(0, 0, fruit, .52);
const cubes = [-13, 13].map(x => `<rect x="${x - 10}" y="-20" width="20" height="20" rx="3" fill="#fff" stroke="${ink}" stroke-width="2.500"/>`).join('');
const milkJug = path('M18 -34Q38 -34 34 -18Q30 -6 18 -8', 'none', 5) + path('M-20 -46Q-14 -34 -22 -18Q-24 0 -12 0H12Q24 0 22 -18Q16 -34 20 -46Z', milk) + `<path d="M-19 -18Q0 -10 19 -18" fill="none" stroke="${blue}" stroke-width="4"/>`;
const crossed = (thing: string, y: number) => thing + [[ink, 11], [red, 6]].map(([stroke, w]) => `<path d="M-27 ${y + 25}L27 ${y - 25}M-27 ${y - 25}L27 ${y + 25}" stroke="${stroke}" stroke-width="${w}" stroke-linecap="round"/>`).join('');
const noMilk = crossed(milkJug, -23);
const noSugar = crossed(cubes, -10);
const dill = [[-30, -5], [-14, 4], [8, -7], [26, 3], [-2, 8]].map(([x, y]) => `<path d="M${x} ${y}l7 -5m-7 5l8 1m-8 -1l2 -8" stroke="#3d7a37" stroke-width="2.500" stroke-linecap="round"/>`).join('');
const borshch = path('M-62 -34Q-54 0 -24 4H24Q54 0 62 -34Z', paper) + `<path d="M-55 -20Q0 6 55 -20" fill="none" stroke="${pine}" stroke-width="5" stroke-dasharray="7 7"/>` + oval(0, -34, 62, 17, paper) + oval(0, -33, 53, 12, '#ad1f3d', 2)
  + at(0, -34, `<ellipse cx="4" cy="0" rx="17" ry="6" fill="#fff"/>${dill}`);

// ---------- The café ----------

const cream = '#ecd9ae';
const wood = '#a9603a';
const tiles = plain(0, 0, 600, 400, cream) + Array.from({ length: 4 }, (_, i) => `<path d="M0 ${40 + i * 62}H600" stroke="#dcc48f" stroke-width="3"/>`).join('');
const counterTop = (y: number, w = 600, h = 400) => plain(0, y, w, h - y, wood) + `<rect x="-4" y="${y}" width="${w + 8}" height="20" fill="#d9a06a" stroke="${ink}" stroke-width="3"/>`;
const pane = (x: number, y: number, w: number, h: number) => card(x, y, w, h, '#9ed2d6') + path(`M${x + w / 2} ${y}V${y + h}`) + card(x - 6, y + h, w + 12, 12, paper);
const table = (x: number, y: number, w: number, floor: number) => path(`M${x} ${y + 8}V${floor}`, 'none', 14) + card(x - w / 2, y, w, 17, '#d9a06a');

/** Behind the counter: Nina’s back, both hands full, and a closed door. */
export const cover: DrawnScene = {
  width: 600, height: 400,
  alt: 'The café from behind the counter. Nina has her back to us, a steaming paper cup in her left hand and a tall cup of something red in her right. She’s looking at the closed door. At the window table Taras is getting up, and Oksana is sitting behind a bowl of borshch.',
  svg: frame(plain(0, 0, 600, 400, v('wall'))
    + `<rect x="24" y="34" width="246" height="150" rx="7" fill="${v('sky')}" stroke="${v('ink')}" stroke-width="4"/>` + `<circle cx="226" cy="72" r="19" fill="${v('glow')}"/>`
    + `<g class="art-night" fill="${v('star')}">${[[60, 62], [118, 84], [168, 56], [92, 116]].map(([x, y]) => `<circle cx="${x}" cy="${y}" r="3"/>`).join('')}</g>`
    + `<path d="M26 182V150Q90 118 150 146T268 134V182Z" fill="${v('hill')}"/><path d="M147 34V184M18 186H276" stroke="${v('ink')}" stroke-width="5"/>`
    + `<rect x="446" y="42" width="142" height="312" rx="5" fill="${v('roof')}" stroke="${v('ink')}" stroke-width="4"/><rect x="474" y="64" width="96" height="128" fill="${v('sky')}" stroke="${v('ink')}" stroke-width="4"/><rect x="474" y="214" width="96" height="114" fill="${v('bark')}" stroke="${v('ink')}" stroke-width="4"/>`
    + `<path d="M460 150v30" stroke="${v('gold')}" stroke-width="9" stroke-linecap="round"/>`
    + figure('Taras', 188, 372, 258, .72) + face('Oksana', 72, 206, .82) + table(124, 270, 236, 372) + at(82, 268, borshch, .7) + arm('M150 236Q132 246 142 262', olive, 142, 264, 13)
    + at(352, 256, ninaBack, 1.32) + at(272, 300, paperCup(latte) + steam(-98, v('cloud')), .92) + at(450, 300, redCup, 1.02)
    + arm('M286 356Q262 340 270 292', blue, 272, 282) + arm('M418 356Q452 344 451 292', blue, 450, 280)
    + plain(0, 354, 600, 46, v('plaster')) + `<path d="M0 354H600" stroke="${v('ink')}" stroke-width="5"/>`),
};

/** Barista and Nina at the counter, with the jug that Nina asks about. */
export const counter: DrawnScene = {
  width: 600, height: 400,
  alt: 'A barista with long red hair and a green apron stands on the left. Nina, in blue, is on the right. On the counter between them are clean cups and a tall jug of something dark red with fruit at the bottom.',
  svg: frame(tiles + card(24, 44, 112, 12, wood) + [44, 80, 116].map(x => at(x, 44, mug(paper), .4)).join('') + face('Barista', 168, 176, 1.32) + face('Nina', 474, 176, 1.32) + counterTop(282)
    + at(322, 300, jug(compote), 1.14) + at(62, 304, cup(paper), .74) + at(232, 306, cup(paper), .74) + at(398, 304, glass('#eef7f6'), .72)),
};

const spot = (inner: string, extra = '') => plain(0, 0, 280, 210, cream) + counterTop(150, 280, 210) + at(112, 164, inner, 1.35) + at(226, 164, extra, 1.1);
export const cups = {
  milk: small('A cup of light brown coffee beside a small milk jug.', spot(cup(latte), milkJug)),
  black: small('A cup of black coffee. The small milk jug beside it is crossed out.', spot(cup(espresso), noMilk)),
  sugar: small('A cup of coffee beside two sugar cubes.', spot(cup(espresso), cubes)),
  plain: small('A cup of coffee. The two sugar cubes beside it are crossed out.', spot(cup(espresso), noSugar)),
};
/** The five orders of the gap exercise. */
export const orders = {
  milk: cups.milk,
  teaPlain: small('A glass of tea. The two sugar cubes beside it are crossed out.', spot(teaGlass, noSugar)),
  black: cups.black,
  teaSugar: small('A glass of tea beside two sugar cubes.', spot(teaGlass, cubes)),
  water: small('A glass of water.', spot(glass(water))),
};

// ---------- Handwriting ----------

export function byHand(text: string) {
  const { width, strokes } = layoutHandwriting(text);
  return { width, svg: `<g transform="${HANDWRITING_SLANT}" stroke="#193757" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" fill="none">${strokes.map(({ d, x }) => `<path transform="translate(${x} 0)" d="${d}"/>`).join('')}</g>` };
}
/** One joined line on ruled paper. */
export function ruled(text: string): DrawnScene {
  const line = byHand(text);
  const width = line.width + 34;
  return {
    width, height: 92, alt: `Joined handwriting for ${text}`,
    svg: plain(0, 0, width, 92, '#fffae8') + `<path d="M0 36H${width}M0 60H${width}" stroke="#99bbd2"/>` + at(24, 0, line.svg),
  };
}
export const named = small('A paper cup with a name written on it by hand.', plain(0, 0, 280, 210, cream) + counterTop(160, 280, 210) + at(140, 174, paperCup(latte) + at(-13, -55, byHand('Ніна').svg, .27), 1.85));

// ---------- The board and the next customer ----------

const print = (x: number, y: number, text: string, size: number, fill = '#fff8e2') => `<text x="${x}" y="${y}" text-anchor="middle" font-family="Arial, 'Noto Sans', sans-serif" font-size="${size}" font-weight="700" fill="${fill}">${text}</text>`;
const onBoard: [string, string, number][] = [
  ['ка́ва', cup(espresso), .82], ['чай', teaGlass, .72], ['кака́о', mug('#7b4a30') + steam(-78, '#d5d0c4'), .66],
  ['молоко́', milkJug, 1.2], ['вода́', glass(water), .7], ['компо́т', jug(compote), .52],
  ['сік', glass('#f39a2d') + dot(20, -86, 13, '#f7b34c'), .68], ['пи́во', beer, .7], ['вино́', bottle, .58],
];
export const board: DrawnScene = {
  width: 600, height: 470,
  alt: `A drinks board without prices. Under the heading Напо́ї are nine drinks with a picture each: ${onBoard.map(([word]) => word).join(', ')}.`,
  svg: `<rect x="5" y="5" width="590" height="460" rx="10" fill="#24423c" stroke="#a9603a" stroke-width="10"/>` + print(300, 58, 'Напо́ї', 38, '#ffd873') + `<path d="M210 74H390" stroke="#ffd873" stroke-width="3"/>`
    + onBoard.map(([word, drawing, scale], i) => at(108 + (i % 3) * 192, 160 + Math.floor(i / 3) * 128, `<ellipse cx="0" cy="-30" rx="66" ry="44" fill="#e9dcb9"/>` + at(0, 2, drawing, scale) + print(0, 36, word, 27))).join(''),
};

// ---------- At the window ----------

const catFace = (fur: string) => path('M-30 -22L-34 -58L-12 -40Q0 -44 12 -40L34 -58L30 -22Q36 8 0 14Q-36 8 -30 -22Z', fur) + [-13, 13].map(x => path(`M${x - 7} -16q7 6 14 0`)).join('')
  + path('M-3 -5H3L0 -1Z', '#d8836d', 2) + path('M-10 -2L-32 -6M-10 2L-31 6M10 -2L32 -6M10 2L31 6', 'none', 1.8);
const ginger = '#e09a4b';
/** The café’s cat, asleep on a newspaper. */
const catOnPaper = path('M-78 12L-60 -18H66L82 12Z', '#f7f3e6') + path('M-66 5H-30M-20 5H16M28 5H70M58 -4H68', 'none', 2.5) + path('M-46 -8Q-40 -52 8 -50Q52 -46 50 -8Z', ginger) + path('M46 -10Q70 -16 58 -30', 'none', 11) + `<path d="M46 -10Q70 -16 58 -30" fill="none" stroke="${ginger}" stroke-width="6" stroke-linecap="round"/>` + at(-28, -18, catFace(ginger), .62);
const book = path('M-34 -4Q-16 -14 0 -4Q16 -14 34 -4V-34Q16 -44 0 -34Q-16 -44 -34 -34Z', '#dfe9ee') + path('M0 -34V-4');
export const windowTable: DrawnScene = {
  width: 600, height: 400,
  alt: 'Taras in his flat cap and Oksana with dark curls sit at the window. On their table are a bowl of borshch and a newspaper with a ginger cat asleep on it. Nina stands beside them with a paper cup and a tall red drink. At a small table in the corner a boy with fair hair and a rucksack is reading, with a mug beside his book.',
  svg: frame(plain(0, 0, 600, 400, cream) + pane(36, 30, 228, 128) + plain(0, 330, 600, 70, '#c98f5a') + path('M0 330H600') + figure('Nina', 366, 382, 262, .74)
    + at(334, 262, paperCup(latte) + steam(-98), .62) + at(404, 262, redCup, .62) + arm('M330 282Q314 262 332 246', blue, 334, 244, 12) + arm('M402 282Q424 264 406 246', blue, 404, 244, 12)
    + face('Taras', 82, 192, .96) + face('Oksana', 212, 198, .92) + table(152, 278, 290, 388) + at(74, 270, borshch, .76) + at(222, 270, catOnPaper, .9)
    + face('Pupil', 520, 214, .84) + table(520, 288, 142, 388) + at(500, 288, book, .9) + at(558, 288, mug(milk), .5)),
};

/** The four pictures of the caption quiz. */
export const table4 = {
  tea: small('A glass of tea with steam above it.', plain(0, 0, 280, 210, cream) + counterTop(150, 280, 210) + at(134, 172, teaGlass + steam(-100), 1.14)),
  water: small('A jug of clear water with large ice cubes in it.', plain(0, 0, 280, 210, cream) + counterTop(164, 280, 210) + at(134, 180, jug(water, iceBig), 1.2)),
  milk: small('A mug of milk with steam above it. A school book lies beside it.', plain(0, 0, 280, 210, cream) + counterTop(150, 280, 210) + at(92, 168, mug(milk) + steam(-80), 1.24) + at(208, 172, book, 1.25)),
  borshch: small('Oksana sits behind a full bowl of borshch with steam above it. She’s smiling, and her thumb is up.', plain(0, 0, 280, 210, cream) + face('Oksana', 164, 86, 1.02) + counterTop(172, 280, 210)
    + at(66, 188, borshch + steam(-56), .94) + arm('M214 164Q246 158 248 124', '#2c8087', 248, 112) + path('M242 104V82Q249 76 255 83V104', skin) + hand(248, 114, 13)),
};

// ---------- Order cards and what comes over the counter ----------

const slip = (alt: string, inner: string) => small(alt, plain(0, 0, 300, 150, '#d9a06a') + card(14, 12, 272, 126, '#fffae8') + inner, 300, 150);
export const slips = {
  coffee: slip('An order card: a cup of coffee, a milk jug and two sugar cubes that are crossed out.', at(74, 108, cup(espresso), .92) + at(166, 106, milkJug, 1.15) + at(238, 88, noSugar)),
  water: slip('An order card: a glass of water.', at(150, 124, glass(water), 1.08)),
  tea: slip('An order card: a glass of tea and two sugar cubes that are crossed out.', at(100, 122, teaGlass, 1.02) + at(214, 88, noSugar)),
};
const tray = (alt: string, inner: string) => small(alt, plain(0, 0, 220, 150, cream) + oval(110, 122, 98, 20, '#8a5a3a') + oval(110, 117, 90, 16, '#c98f5a', 2) + inner, 220, 150);
const alone = (inner: string) => at(106, 122, inner, 1.08);
const both = (inner: string) => at(82, 122, inner, 1.08) + at(166, 122, cubes, .95);
export const trays = {
  latte: tray('A tray with a cup of light brown coffee.', alone(cup(latte))),
  latteSugar: tray('A tray with a cup of light brown coffee and two sugar cubes.', both(cup(latte))),
  black: tray('A tray with a cup of black coffee.', alone(cup(espresso))),
  water: tray('A tray with a glass of water.', alone(glass(water))),
  milk: tray('A tray with a glass of milk.', alone(glass(milk))),
  tea: tray('A tray with a glass of tea.', alone(teaGlass)),
  teaSugar: tray('A tray with a glass of tea and two sugar cubes.', both(teaGlass)),
};

// ---------- The door ----------

/** Taras holds the door with his right hand. */
export const doorway: DrawnScene = {
  width: 600, height: 400,
  alt: 'The door is open. Taras stands beside it and holds it with his right hand. Nina is going out with the steaming cup in her left hand and the tall red drink in her right.',
  svg: frame(tiles + plain(0, 344, 600, 56, '#c98f5a') + path('M0 344H600') + card(48, 34, 236, 314, '#7d4a2f') + plain(62, 48, 208, 298, '#bfe3ea') + `<path d="M62 262Q130 226 270 252V346H62Z" fill="#7fa07a"/>` + path('M284 36L352 62V386L284 348Z', wood) + path('M298 70L338 84V196L298 188Z', '#9ed2d6')
    + at(164, 388, standing(ninaBack, blue, 262, .78)) + at(94, 262, paperCup(latte) + steam(-98), .7) + at(234, 262, redCup, .7) + arm('M124 270Q92 276 92 244', blue, 94, 242, 13) + arm('M204 270Q238 276 236 244', blue, 234, 242, 13)
    + figure('Taras', 452, 388, 286, .8) + arm('M410 220Q376 226 352 236', olive, 350, 238)),
};
const dark = '#26394a';
export const closed: DrawnScene = {
  width: 600, height: 330,
  alt: 'Night. A card with the word Добра́ніч! hangs on the café door. Inside, the room is dark, and the ginger cat is asleep on the windowsill.',
  svg: frame(plain(0, 0, 600, 330, '#3f5468') + card(212, -20, 200, 380, '#6b3a2a') + card(234, 22, 156, 210, dark) + path('M312 58L268 104M312 58L356 104', 'none', 2.5) + card(240, 100, 144, 58, paper) + print(312, 138, 'Добра́ніч!', 25, ink)
    + dot(396, 262, 8, gold) + card(450, 60, 126, 150, dark) + card(442, 206, 142, 14, paper) + at(520, 208, path('M-46 -2Q-40 -46 8 -44Q52 -40 50 -2Z', ginger) + at(-24, -14, catFace(ginger), .56), .86)
    + `<path d="M92 66a34 34 0 1 0 26 52a28 28 0 0 1 -26 -52Z" fill="#ffeeb7"/>` + [[40, 40], [160, 44], [182, 118], [36, 168], [128, 190]].map(([x, y]) => dot(x, y, 3, '#fff1cf')).join(''), 600, 330),
};

// ---------- Small pictures for the words ----------

const icon = (inner: string) => small('', `<rect x="1.5" y="1.5" width="137" height="137" rx="7" fill="#fdf6e6" stroke="${ink}" stroke-width="3"/>${inner}`, 140, 140).src;
export const icons = {
  kava: icon(at(64, 100, cup(espresso))),
  chai: icon(at(68, 114, teaGlass)),
  moloko: icon(at(66, 116, milkJug, 1.75)),
  voda: icon(at(70, 114, glass(water))),
  tsukor: icon(at(70, 98, cubes, 1.7)),
  kakao: icon(at(62, 116, mug('#7b4a30') + steam(-78), .92)),
  kompot: icon(at(62, 124, jug(compote), .84)),
  pyvo: icon(at(60, 114, beer)),
  vyno: icon(at(70, 128, bottle)),
};
