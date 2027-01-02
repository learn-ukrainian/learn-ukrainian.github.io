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
const small = (alt: string, inner: string, w = 280, h = 210): LessonPicture => ({
  alt, src: 'data:image/svg+xml,' + encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">${inner}</svg>`),
});
// Portraits from the family album in lesson 26.
type Person = 'Hanna' | 'Ostap' | 'Mariia' | 'Bohdan' | 'Andrii' | 'Olena' | 'Marko' | 'Iryna' | 'Sofiia' | 'Nina';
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
// Wallpaper, shelf, radio and table from lesson 24.
const wallpaper = '#f3e3bd';
const wood = '#c98f5a';
const hand = (x: number, y: number, r = 9) => `<circle cx="${x}" cy="${y}" r="${r}" fill="#ffcb97" stroke="${ink}" stroke-width="3"/>`;
const radio = path('M26 -34L58 -78', 'none', 4) + card(-62, -34, 124, 68, '#8c4634') + dot(-28, 0, 23, paper) + [-10, 0, 10].map(y => `<path d="M-46 ${y}h36" stroke="${ink}" stroke-width="2.5"/>`).join('')
  + `<rect x="8" y="-20" width="42" height="14" fill="${gold}" stroke="${ink}" stroke-width="2"/>` + dot(18, 14, 7, ink) + dot(40, 14, 7, ink);
const room = (behind: string, onTable: string) => `<rect width="578" height="354" fill="${wallpaper}"/>` + Array.from({ length: 10 }, (_, i) => `<path d="M${28 + i * 58} 0V280" stroke="#ead6a6" stroke-width="10"/>`).join('')
  + behind + `<rect x="-4" y="266" width="586" height="92" fill="${wood}" stroke="${ink}" stroke-width="3"/>` + onTable;
const shelf = card(430, 78, 136, 12, wood) + at(498, 43, radio, .98);
// The drinks from lesson 27.
const espresso = '#4a2a1c';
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
const bottle = path('M-9 -108H9V-78Q24 -66 24 -48V0H-24V-48Q-24 -66 -9 -78Z', '#6b1c35') + card(-18, -44, 36, 28, paper, 2) + plain(-7, -112, 14, 12, '#d8a24a');
const beer = path('M26 -60Q58 -60 54 -36Q50 -14 26 -18', 'none', 8) + path('M-28 -72V-2H28V-72Z', '#eeb03c') + [-18, -2, 14, 26, -28].map(x => oval(x, -74, 12, 10, '#fffaf0', 2)).join('') + path('M-12 -52V-16M4 -52V-16', 'none', 2);
const milkJug = path('M18 -34Q38 -34 34 -18Q30 -6 18 -8', 'none', 5) + path('M-20 -46Q-14 -34 -22 -18Q-24 0 -12 0H12Q24 0 22 -18Q16 -34 20 -46Z', milk) + `<path d="M-19 -18Q0 -10 19 -18" fill="none" stroke="${blue}" stroke-width="4"/>`;
const icon = (inner: string) => small('', `<rect x="1.5" y="1.5" width="137" height="137" rx="7" fill="#fdf6e6" stroke="${ink}" stroke-width="3"/>${inner}`, 140, 140).src;
export const icons = {
  kava: icon(at(64, 100, cup(espresso))),
  chai: icon(at(68, 114, teaGlass)),
  moloko: icon(at(66, 116, milkJug, 1.75)),
  voda: icon(at(70, 114, glass(water))),
  kakao: icon(at(62, 116, mug('#7b4a30') + steam(-78), .92)),
  kompot: icon(at(62, 124, jug(compote), .84)),
  pyvo: icon(at(60, 114, beer)),
  vyno: icon(at(70, 128, bottle)),
};
const drinkAlt = {
  voda: 'A clear glass of water.', moloko: 'A little white milk jug with a blue stripe.',
  kakao: 'Cocoa steaming in a yellow mug.', kompot: 'Dark red kompot with pieces of fruit in the jug.',
  pyvo: 'A foamy mug of beer.', vyno: 'A tall bottle of wine.',
  chai: 'Tea in a glass with a handle and a tea bag.', kava: 'Black coffee in a cup on a saucer.',
};
export const drink = (k: keyof typeof drinkAlt) => ({ src: icons[k], alt: drinkAlt[k] });

// One eighth has gone. A cherry sits in the middle of each of the seven remaining portions.
const cherry = oval(0, 0, 7, 7, '#ac2036', 2) + dot(-2, -2, 2, '#fff3d4');
const icing = '#fff6db';
const sponge = '#e6a14e';
const filling = '#a53644';
const plate = oval(0, 0, 122, 49, '#fdfbf1') + oval(0, 0, 110, 41, '#c6e4df', 2);
const cake = plate
  + at(0, -70, path('M-100 0V58A100 40 0 0 0 26 97V39ZM87 20V78Q100 70 100 58V0Z', sponge)
    + path('M-100 25A100 40 0 0 0 26 64V74A100 40 0 0 1 -100 35ZM87 45Q100 37 100 25V35Q100 47 87 55Z', filling, 1.5)
    + path('M0 0L87 20V78L0 58ZM0 0L26 39V97L0 58Z', '#ffdb8d')
    + path('M0 25L87 45V55L0 35ZM0 25L26 64V74L0 35Z', filling, 1.5)
    + path('M26 39A100 40 0 1 1 87 20L0 0Z', icing)
    + Array.from({ length: 7 }, (_, i) => {
      const start = (75 + 45 * i) * Math.PI / 180;
      const middle = start + Math.PI / 8;
      return path(`M0 0L${100 * Math.cos(start)} ${40 * Math.sin(start)}`, 'none', 1.6)
        + at(76 * Math.cos(middle), 30 * Math.sin(middle) - 5, cherry);
    }).join(''));
const slice = path('M-58 -30L43 -42V5L-58 15Z', '#ffda94')
  + path('M-58 -10L43 -22V-13L-58 -1Z', filling, 1.5)
  + path('M43 -42Q65 -48 49 -65V-18Q63 -6 43 5Z', sponge)
  + path('M-58 -30L49 -65Q67 -47 43 -42Z', icing) + at(28, -52, cherry);
const teapot = path('M-30 -14Q0 -28 30 -14Q34 26 0 28Q-34 26 -30 -14Z', red)
  + path('M-30 -4Q-52 -12 -48 -22M30 -8q24 0 6 24', 'none', 6) + dot(0, -24, 6, gold) + hand(38, 6, 9);
const palm = path('M-22 60L-25 34L-47 4Q-49 -7 -39 -5L-24 8L-31 -32Q-31 -44 -20 -40L-12 -12L-14 -51Q-10 -64 -2 -54L2 -15L7 -49Q12 -58 18 -48L16 -10L24 -32Q34 -41 35 -26L30 19Q28 32 19 39V60Z', skin);
const knife = path('M-96 0Q-76 25 0 13V0Z', '#c5d6d6') + card(0, -4, 88, 21, ink) + dot(12, 6, 3, gold);
const sleeve = path('M-30 52H27L42 176H-38Z', looks.Bohdan[0]) + path('M-28 52H25V67H-28Z', paper);
const grasp = path('M18 60L-17 55Q-22 43 -35 27L-42 9Q-41 -1 -26 9L-17 16L-22 -8Q-21 -23 -6 -17Q1 -24 9 -17Q23 -18 25 -10Q38 -8 34 8L26 35Z', skin)
  + path('M-6 -17L-2 2M9 -17L12 3M25 -10L25 5', 'none', 2.5);
const windowLight = card(32, 24, 145, 128, v('sky')) + dot(75, 58, 18, v('glow'))
  + path('M32 122L70 96L102 117L146 87L177 107V152H32Z', v('hill'))
  + path('M104 24V152M32 86H177', 'none', 5)
  + [36, 56, 76].map((y, i) => dot(123 + i * 18, y, 3, v('star'))).join('');

export function atTea(later: boolean): DrawnScene {
  const guests = windowLight + shelf
    + at(167, 146, portrait('Mariia'), 1.45) + at(146, 231, teapot, 1.12)
    + at(391, 156, portrait('Nina'), 1.5)
    + at(393, 252, cup(espresso), .81) + hand(437, 226, 12);
  const cloth = plain(0, 266, 578, 180, '#eab467')
    + [278, 411].map(y => plain(0, y, 578, 19, pine)
      + Array.from({ length: 20 }, (_, i) => at(13 + i * 29, y + 9, path('M-10 0L0 -7L10 0L0 7Z', paper, 1.2) + dot(0, 0, 3, red))).join('')).join('');
  const table = cloth + at(62, 310, jug(compote), .78) + at(263, 302, cake, .93)
    + at(155, 378, plate + (later ? dot(-16, 5, 4, sponge) + dot(18, -5, 3, filling) + dot(4, 9, 3, sponge) : slice), .88)
    + at(411, 358, '<g transform="rotate(22)">' + knife + '</g>')
    + (later ? at(449, 373, '<g transform="rotate(-23)">' + grasp + sleeve + '</g>')
      : at(509, 246, palm + sleeve, 1.32));
  return {
    width: 578, height: 438, svg: room(guests, table),
    alt: later
      ? 'Nina smiles over her cup. Seven slices are left. From his place beside an empty plate, Bohdan reaches for the cake knife.'
      : 'Bohdan holds up a hand. He has one slice on his plate. Seven are left on the cake stand.',
  };
}

const sweet = path('M-20 0L-44 -16L-40 16ZM20 0L44 -16L40 16Z', gold) + oval(0, 0, 24, 16, red) + flower(0, 0);
const paperTable = plain(0, 0, 280, 210, '#f9e3ae') + plain(0, 155, 280, 55, wood);
const seat = (alt: string, who: Person, object: string) =>
  small(alt, paperTable + at(140, 80, portrait(who), 1.25) + object);
export const portraits = {
  nina: seat('Nina with her cup of coffee.', 'Nina', at(149, 194, cup(espresso), 1.08)),
  mariia: seat('Mariia with her red teapot.', 'Mariia', at(148, 153, teapot, 1.48)),
  children: small('Marko and Sofiia with three wrapped sweets.', paperTable + at(82, 77, portrait('Marko'), 1.07)
    + at(199, 98, portrait('Sofiia'), .87) + [57, 140, 223].map(x => at(x, 180, sweet, .85)).join('')),
  marko: seat('Marko draws the cake in pencil.', 'Marko', card(60, 127, 144, 78, '#fffaf3')
    + at(127, 170, path('M-41 -9V10Q0 37 41 10V-9') + oval(0, -9, 41, 12, 'none') + dot(0, -20, 5, ink), .9)
    + path('M165 172L219 105L230 115L176 180L160 186Z', gold) + hand(199, 142, 12)),
};
const bar = card(-54, -75, 108, 150, '#602f23')
  + [-33, 0, 33].map(x => [-54, -19, 16, 51].map(y => card(x - 15, y - 16, 30, 32, '#925139', 2)
    + path(`M${x - 9} ${y + 6}V${y - 10}h18`, 'none', 1.4)).join('')).join('');
const bowl = oval(-32, -40, 35, 35, '#ffe29c') + oval(33, -40, 34, 34, '#f59680') + oval(0, -71, 34, 34, icing)
  + at(0, -106, cherry) + path('M-75 -40Q-63 25 0 26Q63 25 75 -40Z', blue) + flower(0, -9);
export const chocolate = small('Chocolate in an open wrapper marked “Чудо́вий смак!”', paperTable
  + at(140, 90, bar) + card(35, 88, 210, 94, pine) + flower(57, 136) + flower(223, 136)
  + `<text x="140" y="126" text-anchor="middle" fill="${paper}" font-family="serif" font-size="29" font-weight="bold">Чудо́вий<tspan x="140" dy="32">смак!</tspan></text>`);
export const dessert = small('A bowl of ice cream and one wrapped sweet.', paperTable + at(128, 141, bowl) + at(215, 181, sweet));
const biscuit = card(-35, -29, 70, 58, '#df8f43') + [-20, 0, 20].map(x => dot(x, 0, 3, ink)
  + path(`M${x} -20l5 8h-10ZM${x - 3} 14l4 7h-9Z`, '#fff', 1)).join('');
export const biscuits = small('White salt crystals on golden biscuits.', paperTable + at(140, 124, plate)
  + at(95, 113, biscuit) + at(176, 113, biscuit) + at(135, 66, biscuit));

function photo(cafe: boolean) {
  const building = plain(0, 0, 280, 210, '#a2d9e3') + dot(236, 36, 22, gold) + plain(0, 175, 280, 35, '#c9ae83')
    + card(22, 38, 236, 137, cafe ? '#e48850' : '#f6d594') + card(46, 75, 100, 74, pine) + card(173, 73, 61, 102, '#643329')
    + (cafe ? Array.from({ length: 10 }, (_, i) => card(15 + i * 25, 29, 25, 39, i % 2 ? red : paper, 2)).join('')
      + at(94, 135, cup(espresso), .77) : path('M10 55L140 7L270 55Z', '#854540')
      + path('M34 61H158L125 109V142H66V109Z', red) + at(96, 129, plate + slice, .33))
    + flower(205, 103);
  return small(cafe ? 'A café with a striped awning and a cup in the window.' : 'A restaurant with red curtains and a slice of cake on display.', building);
}
export const places = { cafe: photo(true), restaurant: photo(false) };
const foods = {
  shokolad: { src: icon(at(70, 70, bar, .78)), alt: 'A bar of chocolate.' },
  morozyvo: { src: icon(at(70, 107, bowl, .83)), alt: 'Ice cream in a blue bowl.' },
  tort: { src: icon(at(70, 79, plate + slice, .53)), alt: 'A slice of cake.' },
};
export const favourites = (key: 'chai' | 'kava' | 'moloko' | keyof typeof foods) =>
  key === 'chai' || key === 'kava' || key === 'moloko' ? drink(key) : foods[key];

// Two clauses on separate ruled lines keep both joins in люблю large enough on a phone.
const lines = ['Я люблю чай', 'але не люблю каву.'].map(text => layoutHandwriting(text));
const width = Math.max(...lines.map(line => line.width)) + 22;
export const joined: DrawnScene = {
  width, height: 184, alt: 'Joined handwriting for Я люблю чай, але не люблю каву.',
  svg: plain(0, 0, width, 184, '#fffae8') + lines.map((row, i) =>
    `<g transform="translate(0 ${i * 92})"><path d="M0 36H${width}M0 60H${width}" stroke="#99bbd2"/>`
    + `<g transform="${HANDWRITING_SLANT}" stroke="#193757" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" fill="none">`
    + row.strokes.map(({ d, x }) => `<path transform="translate(${x} 0)" d="${d}"/>`).join('')
    + (i ? '' : `<path transform="translate(${row.width} 0)" d="M4 57 Q7 62 1 70"/>`) + '</g></g>').join(''),
};
