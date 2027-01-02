import { HANDWRITING_SLANT, layoutHandwriting } from '../../../../components/letterStrokes';
import type { DrawnScene, LessonPicture } from '../../../../trail-post/lesson/lesson';

const ink = '#392224';
const paper = '#fff2ce';
const red = '#b93322';
const gold = '#ffbc42';
const blue = '#285a99';
const pine = '#146052';
const skin = '#ffcb97';
const wood = '#a9603a';
const cream = '#f3e3bd';
/** A colour of art.css. It has a value for the day and one for the night. */
const v = (name: string) => `var(--art-${name})`;
const path = (d: string, fill = 'none', w = 3) =>
  `<path d="${d}" fill="${fill}" stroke="${ink}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round"/>`;
const line = (d: string, colour: string, w = 3) => `<path d="${d}" fill="none" stroke="${colour}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round"/>`;
const dot = (x: number, y: number, r: number, colour: string) => `<circle cx="${x}" cy="${y}" r="${r}" fill="${colour}"/>`;
const oval = (x: number, y: number, rx: number, ry: number, fill: string, w = 3) => `<ellipse cx="${x}" cy="${y}" rx="${rx}" ry="${ry}" fill="${fill}" stroke="${ink}" stroke-width="${w}"/>`;
const at = (x: number, y: number, body: string, scale = 1, turn = 0) => `<g transform="translate(${x} ${y}) rotate(${turn}) scale(${scale})">${body}</g>`;
const card = (x: number, y: number, w: number, h: number, fill: string, weight = 3) =>
  `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="7" fill="${fill}" stroke="${ink}" stroke-width="${weight}"/>`;
const plain = (x: number, y: number, w: number, h: number, fill: string) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${fill}"/>`;
const flower = (x: number, y: number) => at(x, y, [-6, 6].map(i => dot(i, 0, 5, paper) + dot(0, i, 5, paper)).join('') + dot(0, 0, 4, gold));
const frame = (inner: string, w = 600, h = 400) => `<svg width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">${inner}</svg><rect x="1.5" y="1.5" width="${w - 3}" height="${h - 3}" fill="none" stroke="${ink}" stroke-width="3"/>`;
const small = (alt: string, inner: string, w = 280, h = 210): LessonPicture => ({
  alt, src: 'data:image/svg+xml,' + encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">${inner}</svg>`),
});

// ---------- People. The family comes unchanged from lesson 25, Petro, Olha and Anna from lesson 19. ----------

type Person = 'Hanna' | 'Ostap' | 'Mariia' | 'Bohdan' | 'Andrii' | 'Olena' | 'Marko';
const looks: Record<Person, [coat: string, hair: string, cut: string]> = {
  Hanna: [pine, '#ece4ca', 'scarf'],
  Ostap: [blue, '#e1d8c2', 'beard'],
  Mariia: ['#92355c', '#9d4c26', 'curls'],
  Bohdan: ['#374467', '#30222a', 'part'],
  Andrii: [pine, '#392524', 'crop'],
  Olena: [red, '#7a4a21', 'long'],
  Marko: [gold, '#e7aa4b', 'crop'],
};
type Layer = 'back' | 'coat' | 'trim' | 'skin' | 'fringe' | 'eyes' | 'nose' | 'beard' | 'mouth' | 'extras';
const portrait = (who: Person) => draw(who, ...looks[who]);
const draw = (who: Person, coat: string, hair: string, cut: string) => Object.values(parts(who, coat, hair, cut)).join('');
/** The layers of a portrait from the back to the front. Together they are the album portrait. */
function parts(who: Person, coat: string, hair: string, cut: string): Record<Layer, string> {
  const iris = who === 'Andrii' || who === 'Marko' ? '#3d888f' : ink;
  const long = cut === 'long' || cut === 'bob';
  const end = cut === 'long' ? 77 : 39;
  const back = long ? path(`M-43 ${end} Q-52 -55 0 -49 Q48 -54 44 ${end}Z`, hair)
    : cut === 'scarf' ? path('M-51 49 Q-49 -56 0 -53 Q50 -54 53 49 L0 65Z', red)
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
    + (who === 'Mariia' ? [-1, 1].map(s => `<circle cx="${15*s}" cy="2" r="11" fill="none" stroke="${ink}" stroke-width="3"/>`).join('') + path('M-4 0H4') : ''),
  };
}
const petro = draw('Bohdan', blue, '#724636', 'crop') + path('M-29 -22L-36 0L-35 -19Z M28 -22L35 0L34 -19Z', '#d2c1aa', 1);
const olha = draw('Mariia', pine, '#512a29', 'bob') + path('M-31 -26Q-3 -55 32 -25', 'none', 6) + flower(28, -29);
const anna = draw('Olena', '#39778a', '#b76a2a', 'long') + path('M-33 -23Q0 -53 34 -22', 'none', 5) + dot(-29, -22, 6, gold);

const hand = (x: number, y: number, r = 11) => `<circle cx="${x}" cy="${y}" r="${r}" fill="${skin}" stroke="${ink}" stroke-width="3"/>`;
const arm = (d: string, colour: string) => line(d, ink, 25) + line(d, colour, 19);
/** A person with a phone at the ear. */
const onPhone = (who: Person) => portrait(who) + arm('M54 88Q72 62 46 34', looks[who][0]) + card(34, -17, 13, 38, '#24211f', 2) + hand(44, 20, 11);
/** Marko looks down at the floor and keeps his mouth shut. */
const markoLooks = () => {
  const { back, coat, trim, skin: face, fringe, nose } = parts('Marko', ...looks.Marko);
  const eyes = [-1, 1].map(s => oval(s * 14, 2, 7, 6.5, '#fff', 1.8) + dot(s * 14 + 2.6, 5, 3.8, '#3d888f') + dot(s * 14 + 2.8, 5.4, 2.2, ink)
    + path(`M${s * 7} -12q${s * 7} -5 ${s * 14} 1`, 'none', 2.5) + dot(s * 23, 14, 5, '#ed9468')).join('');
  return coat + trim + `<g transform="rotate(9 0 42)">${back + face + fringe + eyes + nose + path('M-7 24H8', 'none', 2.6)}</g>`;
};

// ---------- The cat of the house ----------

const fur = '#4b4652';
const catHead = (mood: 'awake' | 'asleep') => path('M-30 -22L-34 -58L-12 -40Q0 -44 12 -40L34 -58L30 -22Q36 8 0 14Q-36 8 -30 -22Z', fur)
  + `<path d="M0 -38L7 -14Q21 2 12 8Q0 14 -12 8Q-21 2 -7 -14Z" fill="#fffaf0"/>`
  + [-14, 14].map(x => mood === 'awake' ? dot(x, -17, 6.5, '#d8e06a') + dot(x, -17, 3, ink) : line(`M${x - 7} -16q7 6 14 0`, '#fffaf0', 3)).join('')
  + path('M-3 -5H3L0 -1Z', '#d8836d', 2) + path('M-12 -1L-36 -6M-12 3L-35 7M12 -1L36 -6M12 3L35 7', 'none', 1.8);
/** Sits and looks up. */
const catSits = path('M22 62Q66 66 58 30', 'none', 14) + line('M22 62Q66 66 58 30', fur, 8) + path('M-30 66Q-38 10 0 4Q38 10 30 66Z', fur) + `<path d="M-12 20Q0 12 12 20L9 52H-9Z" fill="#fffaf0"/>`
  + [-13, 13].map(x => oval(x, 64, 12, 7, '#fffaf0', 2.5)).join('') + at(0, -4, catHead('awake'), .92);

// ---------- Food. A side view stands on y = 0. ----------

const fish = path('M34 0L58 -20Q52 0 58 20Z', '#d38b45') + path('M-52 0Q-24 -30 14 -20Q32 -14 40 0Q32 14 14 20Q-24 30 -52 0Z', '#e6a95c') + path('M-28 -17Q-18 0 -28 17', 'none', 2.5)
  + path('M-12 -8q6 8 0 16M4 -10q6 10 0 20M20 -7q5 7 0 14', 'none', 2) + dot(-37, -4, 3.4, ink);
const dish = oval(0, 0, 62, 20, '#fffdf6') + oval(0, -1, 47, 13, '#e8e2cf', 1.8);
const onDish = (food: string) => dish + food;
const fishDish = onDish(at(0, -5, fish, .86));
const grains = (n: number, rx: number, ry: number, colour: string, edge: string) => Array.from({ length: n }, (_, i) => {
  const r = Math.sqrt((i + .5) / n);
  return `<ellipse cx="${(rx * r * Math.cos(i * 2.4)).toFixed(1)}" cy="${(ry * r * Math.sin(i * 2.4)).toFixed(1)}" rx="3.4" ry="2.3" transform="rotate(${i * 47 % 180} ${(rx * r * Math.cos(i * 2.4)).toFixed(1)} ${(ry * r * Math.sin(i * 2.4)).toFixed(1)})" fill="${colour}" stroke="${edge}" stroke-width=".9"/>`;
}).join('');
const bowlOf = (inside: string, colour = blue) => path('M-48 -30Q-44 0 -20 4H20Q44 0 48 -30Z', colour) + line('M-42 -15Q0 4 42 -15', paper, 3) + oval(0, -30, 48, 14, '#fffdf6') + inside;
const porridge = bowlOf(oval(0, -30, 39, 10, '#8f5f36', 2) + at(0, -31, grains(46, 35, 8, '#b98350', '#6b4324')));
const leaves = ([[-20, -4, 20], [0, -11, -10], [20, -4, -30], [-6, 2, 60], [12, 4, 100]] as const).map(([x, y, turn]) => at(x, y, path('M-15 0Q-8 -14 6 -11Q18 -9 16 0Q18 9 5 11Q-8 13 -15 0Z', '#6fae4a', 2) + line('M-10 0H10', '#d8edc0', 1.6), 1, turn)).join('');
const tomato = (x: number, y: number) => at(x, y, dot(0, 0, 9, ink) + dot(0, 0, 7.4, '#d9432f') + dot(-2.5, 0, 1.6, '#ffd9a0') + dot(2.5, 1, 1.6, '#ffd9a0'));
const cucumber = (x: number, y: number) => at(x, y, dot(0, 0, 9, '#2f6b35') + dot(0, 0, 7, '#d9eeb4') + [0, 1, 2].map(i => dot(3 * Math.cos(i * 2.1), 3 * Math.sin(i * 2.1), 1.1, '#8aa85c')).join(''));
const salad = leaves + tomato(-14, -8) + tomato(14, 2) + cucumber(3, -5) + cucumber(-22, 5);
const saladDish = onDish(at(0, -8, salad, .92));
// Glasses, cups and the bowl of borshch as in lesson 27.
const tea = '#cf7a24';
const water = '#c4e4ee';
const juice = '#f39a2d';
const steam = (y: number, colour = '#8d8a86') => line([-14, 0, 14].map(x => `M${x} ${y}q-8 -9 0 -18t0 -18`).join(''), colour, 4);
const glass = (drink: string) => path('M-27 -88L-21 0H21L27 -88Z', '#eef7f6') + `<path d="M-24 -70L-19.500 -3H19.500L24 -70Z" fill="${drink}"/>` + `<ellipse cx="0" cy="-70" rx="24" ry="5" fill="${drink}" stroke="${ink}" stroke-width="1.500"/>`
  + line('M-16 -60L-13 -14', '#ffffffb3', 4) + `<ellipse cx="0" cy="-88" rx="27" ry="6" fill="none" stroke="${ink}" stroke-width="3"/>`;
const teaGlass = path('M24 -60Q52 -60 48 -38Q44 -20 21 -24', 'none', 6) + glass(tea) + path('M-20 -84Q-40 -78 -36 -54', 'none', 1.8) + card(-45, -54, 18, 20, '#f6d36b', 2);
const juiceGlass = glass(juice) + dot(20, -86, 13, ink) + dot(20, -86, 11, '#f7b34c');
const cup = (drink: string) => oval(0, -3, 54, 9, paper) + path('M35 -44Q64 -48 58 -28Q52 -13 27 -17', 'none', 7) + path('M-38 -54Q-36 -6 -16 -4H16Q36 -6 38 -54Z', paper)
  + line('M-35 -32Q0 -22 35 -32', blue, 4) + oval(0, -54, 38, 11, paper) + oval(0, -53, 30, 7, drink, 2);
const milkJug = path('M18 -34Q38 -34 34 -18Q30 -6 18 -8', 'none', 5) + path('M-20 -46Q-14 -34 -22 -18Q-24 0 -12 0H12Q24 0 22 -18Q16 -34 20 -46Z', '#fffdf4') + line('M-19 -18Q0 -10 19 -18', blue, 4);
const dill = [[-30, -5], [-14, 4], [8, -7], [26, 3], [-2, 8]].map(([x, y]) => line(`M${x} ${y}l7 -5m-7 5l8 1m-8 -1l2 -8`, '#3d7a37', 2.5)).join('');
const borshch = path('M-62 -34Q-54 0 -24 4H24Q54 0 62 -34Z', paper) + `<path d="M-55 -20Q0 6 55 -20" fill="none" stroke="${pine}" stroke-width="5" stroke-dasharray="7 7"/>` + oval(0, -34, 62, 17, paper) + oval(0, -33, 53, 12, '#ad1f3d', 2)
  + at(0, -34, `<ellipse cx="4" cy="0" rx="17" ry="6" fill="#fff"/>${dill}`);
const soup = bowlOf(oval(0, -30, 39, 10, '#e8b94a', 2) + [[-20, -31], [-4, -34], [14, -29], [25, -32]].map(([x, y]) => dot(x, y, 4, '#e0752d')).join('') + [[-11, -28], [6, -30], [18, -34]].map(([x, y]) => line(`M${x} ${y}l5 -3`, '#3d7a37', 2.5)).join(''), red);
const riceHeap = path('M-32 -2Q-26 -34 0 -34Q26 -34 32 -2Q0 8 -32 -2Z', '#fffef8') + at(0, -15, grains(34, 24, 12, '#ffffff', '#b9ad94'));
const rice = onDish(riceHeap);
const potato = (x: number, y: number, turn: number) => at(x, y, path('M-17 0Q-16 -13 0 -13Q17 -12 17 1Q15 13 -2 12Q-18 11 -17 0Z', '#f2cd62', 2.5) + line('M-7 -5q4 -3 8 -1', '#fff3c4', 2.5), 1, turn);
const potatoes = potato(-22, -8, 8) + potato(20, -8, -14) + potato(0, -18, 4) + potato(0, 1, -6) + at(0, -10, dill, .8);
const drumstick = path('M24 6L50 20Q60 16 59 25Q62 33 52 31Q46 38 42 29L20 15Z', '#fff6e2', 2.5) + path('M-38 -4Q-40 -28 -12 -28Q16 -27 30 8Q28 20 14 19Q-34 22 -38 -4Z', '#b9692c') + line('M-26 -8Q-24 -19 -10 -19', '#e0a35c', 4);
const chicken = onDish(at(-6, -8, drumstick, .9));
/** A half-moon with pleats along its round edge. */
const varenyk = (x: number, y: number, turn = 0) => at(x, y, path('M-28 8Q-24 -20 0 -20Q24 -20 28 8Q0 15 -28 8Z', '#fbe9bd', 2.5) + path('M-21 -7l5 4M-13 -15l4 6M0 -19v7M13 -15l-4 6M21 -7l-5 4', 'none', 1.8), 1, turn);
const varenyky = varenyk(-28, 0, -6) + varenyk(26, 0, 8) + varenyk(0, -13, 2) + varenyk(-2, 8, -3);
const pasta = [[-22, -6, 24], [2, -14, -18], [22, -5, 40], [-8, 2, -30], [14, 5, 12], [-28, 6, 80]].map(([x, y, turn]) => at(x, y, card(-14, -5, 28, 10, '#f5cf6b', 2) + oval(12, 0, 3, 4.6, '#b98a33', 1.4), 1, turn)).join('');
const mushroom = path('M-9 -4Q-12 22 -13 28Q0 34 13 28Q12 22 9 -4Z', '#f7ecd6') + path('M-38 0Q-36 -36 0 -36Q36 -36 38 0Q0 9 -38 0Z', '#a4592d') + line('M-22 -14Q-16 -25 -4 -27', '#d9a274', 4);
const pizza = path('M-50 -34Q0 -56 50 -34L0 60Z', '#f3c45c') + path('M-54 -32Q0 -64 54 -32L49 -23Q0 -48 -49 -23Z', '#c67f3b') + dot(-20, -14, 6, '#d9432f') + dot(20, -13, 6, '#d9432f') + dot(-1, 34, 6, '#d9432f') + at(0, 0, mushroom, .55);
const lard = path('M-62 14Q-64 -20 -40 -22H40Q64 -20 62 14Q58 26 44 26H-44Q-60 26 -62 14Z', '#6b4128') + [[-28, -7], [4, -9], [34, -6]].map(([x, y]) => at(x, y, path('M-17 14Q-20 -12 -8 -14H9Q20 -12 17 14Z', '#fffaf2', 2.5) + line('M-14 5H14', '#eeb0a4', 4) + line('M-15 13H15', '#c98f5a', 3))).join('');
const cubes = [-13, 13].map(x => `<rect x="${x - 10}" y="-20" width="20" height="20" rx="3" fill="#fff" stroke="${ink}" stroke-width="2.500"/>`).join('');
// Cake, chocolate, ice cream and sweets as in lesson 28.
const cherry = oval(0, 0, 7, 7, '#ac2036', 2) + dot(-2, -2, 2, '#fff3d4');
const slice = path('M-58 -30L43 -42V5L-58 15Z', '#ffda94') + path('M-58 -10L43 -22V-13L-58 -1Z', '#a53644', 1.5) + path('M43 -42Q65 -48 49 -65V-18Q63 -6 43 5Z', '#e6a14e') + path('M-58 -30L49 -65Q67 -47 43 -42Z', '#fff6db') + at(28, -52, cherry);
const bar = card(-54, -75, 108, 150, '#602f23') + [-33, 0, 33].map(x => [-54, -19, 16, 51].map(y => card(x - 15, y - 16, 30, 32, '#925139', 2) + path(`M${x - 9} ${y + 6}V${y - 10}h18`, 'none', 1.4)).join('')).join('');
const iceCream = oval(-32, -40, 35, 35, '#ffe29c') + oval(33, -40, 34, 34, '#f59680') + oval(0, -71, 34, 34, '#fff6db') + at(0, -106, cherry) + path('M-75 -40Q-63 25 0 26Q63 25 75 -40Z', blue) + flower(0, -9);
const sweet = path('M-20 0L-44 -16L-40 16ZM20 0L44 -16L40 16Z', gold) + oval(0, 0, 24, 16, red) + flower(0, 0);

// ---------- Six photos on Hanna’s wall ----------

const wallPhoto = (x: number, y: number, name: string, inner: string) => at(x, y, card(-86, -82, 172, 176, wood) + card(-75, -71, 150, 128, '#acd6c6', 2)
  + `<svg x="-74" y="-70" width="148" height="126" viewBox="-74 -62 148 126">${inner}</svg>`
  + `<text y="84" text-anchor="middle" font-family="Georgia, 'Noto Serif', serif" font-size="${name.length > 10 ? 18 : 22}" font-weight="700" fill="${paper}">${name}</text>`);
export const photos: DrawnScene = {
  width: 600, height: 400,
  alt: 'Six framed photos on a wall. In the top row are Olena, Bohdan, and Bohdan and Mariia together. In the bottom row are Ostap, Olha and Anna.',
  svg: frame(plain(0, 0, 600, 400, cream) + Array.from({ length: 11 }, (_, i) => `<path d="M${22 + i * 56} 0V400" stroke="#ead6a6" stroke-width="10"/>`).join('')
    + wallPhoto(104, 98, 'Olena', portrait('Olena')) + wallPhoto(300, 98, 'Bohdan', portrait('Bohdan')) + wallPhoto(496, 98, 'Bohdan and Mariia', at(-30, 6, portrait('Bohdan'), .78) + at(32, 12, portrait('Mariia'), .76))
    + wallPhoto(104, 290, 'Ostap', portrait('Ostap')) + wallPhoto(300, 290, 'Olha', olha) + wallPhoto(496, 290, 'Anna', anna)),
};
const album = (inner: string) => plain(0, 0, 280, 210, '#a9dbd1') + card(14, 12, 252, 186, paper) + `<svg x="24" y="22" width="232" height="166" viewBox="-116 -74 232 166">${plain(-116, -74, 232, 166, '#acd6c6')}${inner}</svg>`;
export const captionPhotos = {
  sister: small('A photo of Olena. Marko’s head is just visible in the corner.', album(at(0, 0, portrait('Olena')) + at(-92, 74, portrait('Marko'), .7))),
  parents: small('A photo of Bohdan and Mariia side by side.', album(at(-48, 0, portrait('Bohdan'), .98) + at(50, 8, portrait('Mariia'), .94))),
};

// ---------- At the table ----------

/** The kitchen from the front. Only the fish and the cat change between the two pictures. */
function kitchen(stolen: boolean, night = false) {
  const [wall, sky, floor] = night ? [v('wall'), v('sky'), v('bark')] : ['#cfe0d2', '#f3b98b', '#c98f5a'];
  return plain(0, 0, 600, 400, wall) + plain(0, 318, 600, 82, floor) + `<path d="M0 318H600" stroke="${ink}" stroke-width="3"/>`
    + `<rect x="196" y="16" width="208" height="112" rx="6" fill="${sky}" stroke="${ink}" stroke-width="4"/><path d="M300 16V128M196 72H404" stroke="${ink}" stroke-width="4"/>`
    + (night ? `<circle cx="372" cy="42" r="14" fill="${v('glow')}"/><g fill="${v('star')}" class="art-night"><circle cx="222" cy="40" r="3"/><circle cx="262" cy="56" r="3"/><circle cx="330" cy="34" r="3"/></g>` : dot(246, 104, 17, '#d9532c'))
    + at(106, 160, stolen ? markoLooks() : portrait('Marko'), 1.16) + at(300, 146, onPhone('Bohdan'), 1.3) + at(494, 158, portrait('Olena'), 1.2)
    + path('M70 306V394M530 306V394', 'none', 20) + line('M70 306V394M530 306V394', wood, 13)
    + path('M46 236H554L590 304H10Z', '#e4b070') + card(8, 302, 584, 17, wood)
    + at(116, 286, porridge, .92) + at(300, 276, stolen ? dish : fishDish, 1.12) + at(470, 278, saladDish) + at(550, 292, glass(water), .62) + at(392, 292, glass(water), .62)
    + (stolen ? path('M392 370Q440 372 432 338', 'none', 15) + line('M392 370Q440 372 432 338', fur, 9) + path('M302 386Q300 334 350 332Q402 334 400 386Z', fur) + at(238, 370, fish, .94, -4)
      + at(300, 358, catHead('awake'), .74) + [270, 292].map(x => oval(x, 376, 12, 7, '#fffaf0', 2.5)).join('')
      : at(330, 356, catSits, .62));
}
export const cover: DrawnScene = {
  width: 600, height: 400, svg: frame(kitchen(true, true)),
  alt: 'Three people behind a kitchen table. Bohdan has a phone at his ear and looks straight ahead. The plate in front of him is empty. Olena is on the right. On the left Marko looks down, and under the table a black and white cat has a whole fish between its paws.',
};
export const before: DrawnScene = {
  width: 600, height: 400, svg: frame(kitchen(false)),
  alt: 'Marko, Bohdan and Olena at the kitchen table. Marko has a blue bowl of something brown. Bohdan is on the phone, with a whole fish on his plate and a glass of water beside it. Olena has a green salad and a glass of water. A black and white cat sits under the table and looks up.',
};
export const after: DrawnScene = {
  width: 600, height: 400, svg: frame(kitchen(true)),
  alt: 'The same kitchen a minute later. Bohdan’s plate is empty, and the cat has the whole fish. Marko has noticed.',
};

/** A plate from above, with a fork beside it. */
const fork = path('M30 60V24M22 60V30Q22 74 30 74Q38 74 38 60V30M30 74V166', 'none', 4);
const above = (cloth: string, food: string) => plain(0, 0, 280, 210, cloth) + line('M0 24H280M0 186H280', '#ffffff80', 5) + fork + dot(154, 105, 86, ink) + dot(154, 105, 83, '#fffdf6') + dot(154, 105, 62, '#e8e2cf') + at(154, 105, food);
export const plates = {
  fish: small('A plate from above with a whole fried fish on it.', above('#4d8a8f', at(0, 0, fish, 1.32, -14) + at(26, 38, dill, .9))),
  kasha: small('A bowl from above, full of cooked brown grains.', above('#b8644a', dot(0, 0, 58, ink) + dot(0, 0, 55, '#8f5f36') + grains(150, 51, 51, '#b98350', '#6b4324') + card(-10, -12, 21, 18, '#ffe37a', 2))),
  salad: small('A plate from above with green leaves, tomatoes and cucumber.', above('#c99a4a', at(0, 6, salad, 1.7))),
  water: small('A glass of water on a table.', plain(0, 0, 280, 210, cream) + plain(0, 150, 280, 60, wood) + line('M0 150H280', ink) + at(140, 178, glass(water), 1.6)),
};

// ---------- The word on the bag and the word in the line ----------

const print = (x: number, y: number, text: string, size: number, fill = ink) => `<text x="${x}" y="${y}" text-anchor="middle" font-family="Arial, 'Noto Sans', sans-serif" font-size="${size}" font-weight="700" fill="${fill}">${text}</text>`;
export const bag = small('A blue bag with a fish on it. The word ри́ба is printed on the bag.', plain(0, 0, 280, 210, cream) + plain(0, 164, 280, 46, wood) + line('M0 164H280', ink)
  + path('M72 26L82 16L98 26L114 16L130 26L146 16L162 26L178 16L194 26L206 16V188H72Z', '#4b88b8') + card(84, 48, 110, 48, paper) + print(139, 83, 'ри́ба', 34) + at(139, 138, fish, .86));

const tile = (inner: string, fill = '#fdf6e6') => small('', `<rect x="1.5" y="1.5" width="137" height="137" rx="7" fill="${fill}" stroke="${ink}" stroke-width="3"/>${inner}`, 140, 140).src;
export const icons = {
  sup: tile(at(70, 112, soup + steam(-48), 1.06)),
  rys: tile(at(70, 94, rice, .98)),
  kartoplia: tile(at(70, 90, onDish(potatoes), 1.02)),
  kurka: tile(at(70, 92, chicken, 1.02)),
  varenyk: tile(at(70, 80, varenyk(0, 0), 1.9)),
  makarony: tile(at(70, 90, onDish(at(0, -6, pasta, 1.2)), 1.02)),
  pitsa: tile(at(70, 68, pizza)),
  hryb: tile(at(70, 74, mushroom, 1.34)),
  hrechka: tile(at(70, 98, porridge, 1.24)),
  kasha: tile(at(70, 98, bowlOf(oval(0, -30, 39, 10, '#f3e2b3', 2) + path('M-24 -30q8 -5 15 0t15 0t14 0', 'none', 1.6) + card(-8, -38, 16, 9, '#ffcf4a', 2), pine), 1.24)),
  salo: tile(at(70, 70, lard, .98)),
  ryba: tile(at(68, 72, fish, 1.05)),
  salat: tile(at(70, 86, saladDish, 1.05)),
};

// ---------- Small prints ----------

export const buckwheat = small('Marko behind a big blue bowl of brown grains.', plain(0, 0, 280, 210, '#cfe0d2') + at(140, 88, portrait('Marko'), 1.2) + plain(0, 168, 280, 42, wood) + line('M0 168H280', ink) + at(140, 196, porridge, 1.3));
export const onBread = small('Ostap smiles behind a board with thin white slices on dark bread.', plain(0, 0, 280, 210, '#e9dcb9') + at(140, 74, portrait('Ostap'), 1.1) + plain(0, 158, 280, 52, wood) + line('M0 158H280', ink) + at(140, 180, lard, 1.1));
export const slicePrint = small('A slice of pizza on a board and a mushroom beside it. There’s a slice of the same mushroom on the pizza.', plain(0, 0, 280, 210, '#a9cfc4') + card(18, 16, 156, 178, '#d9a06a') + at(96, 104, pizza, 1.3) + at(226, 116, mushroom, 1.05));
const bubble = (inside: string) => path('M-52 34L-78 66L-22 46Z', '#ffe14d') + oval(0, 0, 76, 50, '#ffe14d') + line('M-50 32L-24 43', '#ffe14d', 7) + inside;
export const catSays = small('The black and white cat. In its speech bubble there’s a fish.', plain(0, 0, 280, 210, '#cfe0d2') + plain(0, 178, 280, 32, '#c98f5a') + line('M0 178H280', ink) + at(78, 126, catSits, 1.06) + at(196, 58, bubble(at(-3, 0, fish, .92))));

// ---------- Supper at Uncle Petro’s ----------

export const supper: DrawnScene = {
  width: 600, height: 400,
  alt: 'A photo of four people at a table. From left to right are Ostap with a bowl of borshch, Petro and Olha with a big plate of dumplings between them, and Anna with potatoes and a salad. Four glasses of tea are on the table, and a bowl of sugar cubes stands beside Ostap’s tea.',
  svg: frame(plain(0, 0, 600, 400, '#e9c98d') + [70, 190, 310, 430, 550].map(x => `<path d="M${x} 0V270" stroke="#dcb776" stroke-width="8"/>`).join('')
    + at(92, 152, portrait('Ostap'), 1.2) + at(232, 140, petro, 1.24) + at(368, 150, olha, 1.18) + at(506, 162, anna, 1.1)
    + path('M20 246H580L604 404H-4Z', '#f7efe0') + line('M10 382H590', red, 6) + line('M8 392H592', red, 3)
    + at(94, 316, borshch, .92) + at(302, 306, onDish(at(0, -8, varenyky, .95)), 1.62) + at(476, 326, onDish(at(-20, -4, potatoes, .62) + at(24, -5, salad, .56)), 1.12)
    + at(178, 316, teaGlass, .62) + at(222, 368, teaGlass, .62) + at(396, 368, teaGlass, .62) + at(560, 330, teaGlass, .62)
    + at(150, 366, path('M-32 -20Q-30 6 0 8Q30 6 32 -20Z', blue) + oval(0, -20, 32, 9, paper) + at(0, -14, cubes, .8) + at(0, -24, cubes, .8))),
};
export const dessert = small('A slice of cake, a bowl of ice cream, a bar of chocolate and two wrapped sweets.', plain(0, 0, 280, 210, '#f9e3ae') + plain(0, 150, 280, 60, wood) + line('M0 150H280', ink)
  + at(66, 164, dish + at(0, -4, slice, .72), .9) + at(152, 164, iceCream, .62) + at(232, 118, bar, .62) + at(120, 194, sweet, .6) + at(196, 194, sweet, .6));
export const cakePrint = small('One big slice of cake on a plate.', plain(0, 0, 280, 210, '#f3c9b5') + plain(0, 160, 280, 50, wood) + line('M0 160H280', ink) + at(140, 164, dish + at(0, -4, slice, .8), 1.62));
export const sweetsAndCoffee = small('Two pictures side by side. Marko and a girl have sweets in front of them. Bohdan and Mariia have cups of coffee.', plain(0, 0, 280, 210, '#cfe0d2')
  + at(40, 92, portrait('Marko'), .62) + at(100, 96, anna, .58) + at(176, 88, portrait('Bohdan'), .66) + at(240, 92, portrait('Mariia'), .64) + plain(0, 146, 280, 64, wood) + line('M0 146H280M138 0V210', ink)
  + at(40, 178, sweet, .62) + at(98, 178, sweet, .62) + at(176, 188, cup('#4a2a1c'), .6) + at(240, 188, cup('#4a2a1c'), .6));

// ---------- Handwriting ----------

/** One joined line. The pen lifts for the apostrophe, which the shared letters lack. */
function byHand(text: string) {
  const [first, rest] = text.split("'");
  const { width, strokes } = layoutHandwriting(first);
  const tail = rest ? layoutHandwriting(rest) : null;
  const drawn = [...strokes, ...(tail ? [{ x: width - 5, d: 'M6 22q2 5 -3 9' }, ...tail.strokes.map(({ d, x }) => ({ d, x: x + width - 21 }))] : [])];
  return { width: tail ? width + tail.width - 21 : width, svg: `<g transform="${HANDWRITING_SLANT}" stroke="#193757" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" fill="none">${drawn.map(({ d, x }) => `<path transform="translate(${x} 0)" d="${d}"/>`).join('')}</g>` };
}
export function ruled(...texts: string[]): DrawnScene {
  const drawn = texts.map(byHand);
  const width = Math.max(...drawn.map(row => row.width)) + 34;
  const height = 92 * texts.length;
  return {
    width, height, alt: `Joined handwriting for ${texts.join(' ')}`,
    svg: plain(0, 0, width, height, '#fffae8') + drawn.map((row, i) => at(0, i * 92, `<path d="M0 36H${width}M0 60H${width}" stroke="#99bbd2"/>` + at(24, 0, row.svg))).join(''),
  };
}

// ---------- Hanna rings again ----------

export const hannaCalls: DrawnScene = {
  width: 600, height: 360,
  alt: 'Hanna in a red headscarf sits at a table with a phone at her ear. In front of her are a steaming bowl of borshch and a glass of tea.',
  svg: frame(plain(0, 0, 600, 360, cream) + Array.from({ length: 11 }, (_, i) => `<path d="M${22 + i * 56} 0V280" stroke="#ead6a6" stroke-width="10"/>`).join('')
    + card(56, 40, 96, 92, wood) + card(66, 50, 76, 72, '#acd6c6', 2) + `<svg x="67" y="51" width="74" height="70" viewBox="-60 -56 120 114">${portrait('Olena')}</svg>`
    + at(300, 152, onPhone('Hanna'), 1.62) + plain(0, 276, 600, 84, wood) + line('M0 276H600', ink) + at(186, 326, borshch + steam(-56), 1.16) + at(436, 326, teaGlass, .96), 600, 360),
};
const setting = (alt: string, inner: string) => small(alt, plain(0, 0, 300, 150, '#4d8a8f') + card(14, 12, 272, 126, '#f7efe0') + inner, 300, 150);
export const tables = {
  fish: setting('A plate with a whole fish and a glass of water.', at(108, 92, fishDish, 1.18) + at(236, 124, glass(water), 1.02)),
  soup: setting('A bowl of steaming soup and a glass of tea.', at(104, 116, soup + steam(-48), 1.2) + at(228, 124, teaGlass, 1.02)),
  chicken: setting('A plate with a chicken leg and white rice, and a glass of orange juice.', at(108, 98, onDish(at(-24, -8, drumstick, .66) + at(26, -2, riceHeap, .74)), 1.4) + at(240, 124, juiceGlass, 1.02)),
};
const meal = (alt: string, food: string) => small(alt, plain(0, 0, 280, 210, cream) + plain(0, 140, 280, 70, '#4d8a8f') + line('M0 140H280', ink) + at(140, 168, food, 1.6));
/** What the learner can choose from. */
export const menu = {
  fish: meal('Fish on a plate.', fishDish),
  kasha: meal('A bowl of porridge.', porridge),
  soup: meal('A bowl of soup.', soup + steam(-48)),
  salad: meal('A plate of salad.', saladDish),
  chicken: meal('A chicken leg on a plate.', chicken),
  rice: meal('Rice on a plate.', rice),
  potatoes: meal('Boiled potatoes on a plate.', onDish(potatoes)),
  pasta: meal('Pasta on a plate.', onDish(at(0, -6, pasta, 1.2))),
  varenyky: meal('A plate of dumplings.', onDish(at(0, -6, varenyky, .8))),
  ice: meal('A bowl of ice cream.', at(0, -8, iceCream, .72)),
  water: meal('A glass of water.', glass(water)),
  tea: meal('A glass of tea.', teaGlass),
  milk: meal('A small jug of milk.', at(0, 0, milkJug, 1.6)),
};

/** The end of the evening: one big pot, and a cat on its back. */
export const emptyPot: DrawnScene = {
  width: 600, height: 380,
  alt: 'Marko and Olena look into a big pot. There’s nothing in it but a spoon. On the floor the black and white cat is asleep on its back, with a very round belly.',
  svg: frame(plain(0, 0, 600, 380, '#cfe0d2') + plain(0, 306, 600, 74, '#c98f5a') + line('M0 306H600', ink) + at(130, 122, markoLooks(), 1.16) + at(330, 118, portrait('Olena'), 1.2)
    + path('M46 216H414L436 252H24Z', '#e4b070') + card(22, 250, 416, 15, wood) + path('M54 264V368M406 264V368', 'none', 18) + line('M54 264V368M406 264V368', wood, 11)
    + path('M152 176Q132 180 140 200M312 176Q332 180 324 200', 'none', 10) + path('M152 168V230Q156 244 180 244H284Q308 244 312 230V168Z', red) + oval(232, 168, 80, 25, '#7f1f17') + oval(232, 170, 68, 18, '#3b2320', 2)
    + path('M214 178Q208 186 222 187Q238 186 232 177L286 118L278 112Z', '#e2e6e4')
    + path('M566 350Q596 340 584 306', 'none', 14) + line('M566 350Q596 340 584 306', fur, 8) + path('M458 354Q452 304 510 300Q572 302 572 352Q560 366 512 366Q466 366 458 354Z', fur) + `<path d="M476 344Q474 312 512 310Q552 312 552 344Q514 356 476 344Z" fill="#fffaf0"/>`
    + [[486, 306, -14], [538, 304, 12]].map(([x, y, turn]) => at(x, y, card(-7, -20, 14, 26, '#fffaf0', 2.5), 1, turn)).join('') + at(444, 346, catHead('asleep'), .72, -68), 600, 380),
};
