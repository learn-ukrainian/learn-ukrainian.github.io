import { HANDWRITING_SLANT, layoutHandwriting, letterImage } from '../../../../components/letterStrokes';
import type { DrawnScene, LessonPicture } from '../../../../trail-post/lesson/lesson';

const ink = '#38251e';
const paper = '#fff4d9';
const red = '#b63824';
const teal = '#176353';
const gold = '#f1b238';
const at = (x: number, y: number, drawing: string, scale = 1, angle = 0) =>
  `<g transform="translate(${x} ${y}) rotate(${angle}) scale(${scale})">${drawing}</g>`;
const line = (d: string, fill = 'none', stroke = ink, width = 3) =>
  `<path d="${d}" fill="${fill}" stroke="${stroke}" stroke-width="${width}" stroke-linecap="round" stroke-linejoin="round"/>`;
const dot = (x: number, y: number, r: number, fill = ink) => `<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}"/>`;
const box = (x: number, y: number, w: number, h: number, fill: string, r = 0) =>
  `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${fill}"/>`;
const repeat = (n: number, draw: (i: number) => string) => Array.from({ length: n }, (_, i) => draw(i)).join('');
const picture = (body: string, alt: string, width = 300, height = 180): LessonPicture => ({
  alt, src: 'data:image/svg+xml,' + encodeURIComponent(
    `<svg xmlns="http://www.w3.org/2000/svg" width="${width * 2}" height="${height * 2}" viewBox="0 0 ${width} ${height}">${body}</svg>`,
  ),
});

function sitter(coat: string, hair: string, style: 'bun' | 'beard' | 'fringe') {
  return (style === 'bun' ? dot(15, -28, 16, hair) : '')
    + line('M-34 74 Q-33 24 0 25 Q33 24 34 74 Z', coat)
    + line('M-16 30 L0 47 L16 30 M0 47 V72', 'none', paper, 5)
    + line('M-26 -5 Q-26 -35 0 -35 Q26 -35 26 -6 V6 Q24 32 0 32 Q-26 30 -26 -5Z', '#f7be84')
    + (style === 'fringe' ? line('M-27 4 Q-36 -36 2 -36 Q34 -36 27 3 L16 -14 L13 -6 L2 -16 L-7 -7 L-14 -14Z', hair)
      : line('M-26 3 Q-37 -36 0 -36 Q32 -39 26 3 Q16 -5 11 -22 Q-4 -9 -21 -9Z', hair))
    + dot(-10, 0, 3) + dot(10, 0, 3)
    + (style === 'beard' ? line('M-24 6 Q0 25 24 6 Q23 35 0 35 Q-23 34 -24 6Z', hair) : '')
    + line('M-6 13 Q0 19 6 13', 'none', style === 'beard' ? paper : ink, 2);
}
const mother = sitter(red, '#6d3423', 'bun');
const father = sitter(teal, ink, 'beard');
const child = sitter(gold, '#9d4c27', 'fringe');
const feline = (tail: string, body: string, head: string) => line('M18 18 Q43 24 36 -6', 'none', tail, 9)
  + line('M-20 27 Q-22 -8 0 -8 Q22 -8 22 27Z', body)
  + line('M-22 -10 L-22 -35 L-9 -24 Q0 -27 10 -24 L22 -35 V-7 Q21 10 0 10 Q-22 8 -22 -10Z', head)
  + dot(-10, -12, 3) + dot(10, -12, 3) + dot(0, -6, 2)
  + line('M-5 -3 L-27 -6 M5 -3 L27 -6 M-5 0 L-26 4 M5 0 L26 4', 'none', ink, 1.5);
const cat = feline('#bd5d25', '#df7628', gold);
const sky = box(0, 0, 300, 180, '#95d5cb') + dot(240, 40, 26, gold)
  + line('M0 113 Q75 35 147 106 Q235 50 300 94 V180 H0Z', '#789747', 'none');
const water = box(0, 118, 300, 62, '#236c94') + repeat(8, i =>
  at(i * 35, 136 + (i % 3) * 13, line('M0 0 Q12 6 27 0', 'none', paper)));
const shop = sky + box(14, 33, 272, 138, '#c96736') + box(23, 45, 254, 117, '#ffe4a0')
  + repeat(5, i => box(32 + 49 * i, 75, 39, i === 2 ? 87 : 65, teal))
  + repeat(11, i => box(18 + 24 * i, 33, 24, 37, i % 2 ? red : paper, 6))
  + at(273, 141, child, .48);
const kyiv = sky + repeat(9, i => box(i * 35, 83 - (i % 3) * 14, 32, 62, i % 2 ? '#c35633' : paper))
  + repeat(3, i => at(79 + 35 * i, i === 1 ? 44 : 60,
    box(-16, 0, 32, 70, paper) + line('M-17 0 Q-20 -9 0 -25 Q20 -9 17 0Z', gold) + box(-5, 9, 10, 20, teal, 5)));
const bridge = water + line('M0 106 H300 M15 133 Q68 78 123 133 Q180 78 236 133 Q270 96 300 121', 'none', ink, 6);
const city = kyiv + bridge;
/** The view inside the folded sheet: the same bridge, now with two people on it. The fold runs down the middle. */
const inside = kyiv + at(38, 53, sitter('#236c94', '#934923', 'fringe'), .8) + at(246, 53, sitter(teal, ink, 'bun'), .8)
  + bridge + `<path d="M150 0V180" stroke="${ink}" stroke-width="1.5" stroke-dasharray="5 5" opacity=".55"/>`;
/** Mum in red, Dad in green, a child and the cat on the bank. The river and the golden domes are behind them. */
const family = kyiv + water + box(0, 150, 300, 30, '#ebcc94') + at(40, 88, mother) + at(118, 88, father) + at(250, 108, child, .66) + at(184, 134, cat, .8);
const sea = box(0, 0, 300, 180, '#91d6db') + dot(236, 49, 26, gold) + box(0, 88, 300, 65, '#236c94')
  + water + line('M78 104 H182 L159 124 H98Z', red) + line('M130 96 V18 L76 96Z M139 96 V36 L177 96Z', paper);
const small = sky + box(0, 132, 300, 48, '#dbad78') + at(95, 123, cat, .55)
  + line('M162 37 H232 L219 142 H177Z', red) + line('M230 54 Q287 39 266 86 L223 105', 'none', red, 12);
const portrait = sky + at(145, 108, cat, 1.85) + line('M117 129 L170 142 L171 124 L117 144Z', red);

// More prints for the wall: the poppy, the cinema and the food, in the same line and colours.
const poppy = box(0, 0, 300, 180, '#95d5cb') + line('M0 150 Q80 128 150 146 Q230 160 300 138 V180 H0Z', '#789747', 'none')
  + line('M150 176 Q158 140 149 104', 'none', teal, 6) + line('M152 146 Q176 140 186 122 Q168 122 152 140Z', teal)
  + line('M150 104 Q92 118 96 62 Q112 28 150 48 Q190 28 204 62 Q208 118 150 104Z', red)
  + line('M150 48 Q138 74 150 100 M150 48 Q166 74 150 100', 'none', ink, 2) + dot(150, 78, 13, ink)
  + repeat(8, i => `<g transform="rotate(${i * 45} 150 78)">${line('M150 60 V55', 'none', gold, 3)}</g>`);
const cinema = box(0, 0, 300, 180, ink) + box(36, 14, 228, 92, '#95d5cb') + dot(222, 38, 14, gold)
  + line('M36 88 L92 44 L136 82 L182 34 L264 92 V106 H36Z', '#789747', 'none') + line('M36 14 H264 V106 H36Z', 'none', paper, 6)
  + repeat(2, row => repeat(7 - row, i => at(28 + 40 * i + row * 20, 128 + row * 28,
    dot(0, -8, 10, row ? teal : gold) + line('M-15 22 V8 Q0 -6 15 8 V22Z', red))));
const table = box(0, 0, 300, 180, '#f5cb91') + box(0, 126, 300, 54, '#c96736');
const bread = table + line('M70 122 Q58 70 104 62 H196 Q242 70 230 122 Q228 138 212 138 H88 Q72 138 70 122Z', '#c47a35')
  + repeat(3, i => line(`M${106 + i * 36} 74 q14 14 8 34`, 'none', paper, 5));
const juice = table + line('M112 42 H188 L177 140 H123Z', paper) + line('M116 64 H184 L176 136 H124Z', '#dc842c')
  + line('M156 96 L178 22 L200 16', 'none', red, 7);
const phone = table + line('M112 20 H188 Q198 20 198 30 V148 Q198 158 188 158 H112 Q102 158 102 148 V30 Q102 20 112 20Z', ink)
  + box(110, 32, 80, 108, '#95d5cb', 4) + dot(150, 149, 5, paper) + line('M116 126 L142 88 L160 110 L172 96 L184 126Z', '#789747');
const soup = table + line('M70 80 H230 Q226 150 150 150 Q74 150 70 80Z', paper) + line('M70 80 Q70 58 150 58 Q230 58 230 80 Q230 102 150 102 Q70 102 70 80Z', '#a3203a')
  + dot(146, 78, 13, paper) + repeat(6, i => line(`M${98 + i * 19} ${72 + (i % 3) * 8} l8 -4`, 'none', '#789747', 4));
/** The same soup from straight above, so close that the rim of the bowl is outside the picture. */
const swirl = box(0, 0, 300, 180, '#f5cb91') + dot(150, 90, 118, '#a3203a')
  + line('M150 90 q9 -10 17 2 q6 18 -16 23 q-30 3 -34 -25 q0 -36 36 -39 q46 2 48 42 q-2 44 -50 51', 'none', paper, 11);
const grey = box(0, 0, 300, 180, '#f5cb91') + line('M52 176 Q48 130 92 134 H206 Q250 130 246 176Z', teal) + at(145, 104, feline('#6f7a80', '#8d989d', '#c3cbce'), 1.7);
const school = sky + box(40, 56, 220, 112, paper) + line('M30 58 L150 16 L270 58Z', red) + dot(150, 42, 10, gold)
  + repeat(2, row => repeat(4, i => i === 1 || i === 2 ? '' : box(58 + 54 * i, 72 + 44 * row, 28, 30, '#236c94')))
  + box(126, 92, 48, 76, teal, 3) + dot(166, 132, 3, gold) + repeat(3, i => at(116 + i * 34, 82, line('M-9 0 H9 L0 -9Z', gold)))
  + [22, 280].map(x => at(x, 170, line('M0 0 V-34', 'none', ink, 5) + dot(0, -46, 18, '#789747'))).join('');
const cafe = sky + box(30, 40, 240, 132, '#c96736') + repeat(9, i => box(28 + 27 * i, 32, 27, 30, i % 2 ? red : paper, 7))
  + box(48, 82, 104, 62, '#ffe4a0') + line('M76 100 H116 V114 Q114 132 96 132 T76 114Z', paper) + line('M116 104 Q130 104 126 114 T114 120', 'none', ink, 3)
  + line('M88 94 q-5 -6 0 -11 M102 94 q-5 -6 0 -11', 'none', ink, 2.500) + box(184, 82, 50, 90, teal, 3) + dot(226, 130, 3, gold);
const tower = box(0, 0, 300, 180, '#95d5cb') + repeat(6, i => box(i * 52, 60 - (i % 2) * 22, 46, 130, i % 2 ? '#c35633' : paper)
  + repeat(3, r => box(i * 52 + 9, 76 + r * 26, 10, 14, '#236c94') + box(i * 52 + 27, 76 + r * 26, 10, 14, '#236c94')));
const train = box(0, 0, 300, 180, ink) + box(0, 146, 300, 34, '#ebcc94') + box(18, 40, 264, 106, '#236c94', 16) + box(18, 104, 264, 10, gold)
  + repeat(4, i => box(34 + 62 * i, 58, 46, 36, '#ffe4a0', 5)) + repeat(5, i => dot(48 + 51 * i, 148, 9, paper));
const pals = sky + at(85, 84, father, 1.25) + at(216, 84, sitter('#236c94', '#934923', 'fringe'), 1.25);
const man = sky + at(150, 84, father, 1.3);
const woman = sky + at(150, 84, mother, 1.3);

const bodies = {
  woman: [woman, 'A woman in red with her hair up'], man: [man, 'A man in green with a beard'],
  bread: [bread, 'A round-ended loaf with three cuts across the top'], juice: [juice, 'A tall glass of something orange with a straw'],
  cat: [portrait, 'A ginger animal with whiskers and a red bow'], poppy: [poppy, 'A red flower with a dark centre in a green field'],
  cinema: [cinema, 'Rows of people in the dark face a big bright screen'], sea: [sea, 'A sailing boat on open water'],
  city: [city, 'Golden domes and a bridge over a wide river'], inside: [inside, 'Two people on the bridge, one in blue and one in green. Golden domes stand behind them.'],
  pals: [pals, 'A man in green with a beard beside someone in blue'], family: [family, 'A family beside a wide river with golden domes on the far bank. From left to right, a woman in red, a man in green, a ginger cat and a child in yellow'],
  shop: [shop, 'Tall shelves behind a striped awning'], small: [small, 'A kitten beside a much taller mug'],
  phone: [phone, 'A flat screen in a dark case'], soup: [soup, 'A bowl of red soup on a table, with a spoonful of sour cream in the middle and dill on top'],
  swirl: [swirl, 'A red circle with a white swirl in the middle, seen from above'],
  grey: [grey, 'A grey animal with whiskers on a green cushion'],
  school: [school, 'A building with a wide door and coloured flags'], cafe: [cafe, 'A cup on a sign beside a door with a striped awning'],
  streets: [tower, 'Tall buildings packed close together'], train: [train, 'A blue train at an underground platform'],
} as const;
export type Print = keyof typeof bodies;
export const prints = Object.fromEntries(Object.entries(bodies).map(([name, [body, alt]]) => [name, picture(body, alt)])) as Record<Print, LessonPicture>;

/** A row of prints with a number or a letter under each, on the wall of the exhibition. Its colours follow the theme. */
function numbered(names: Print[], alt: string, label = (i: number) => String(i + 1)): DrawnScene {
  const across = 4;
  const rows = Math.ceil(names.length / across);
  const height = 18 + rows * 128;
  return {
    width: 600, height, alt,
    svg: `<rect width="600" height="${height}" fill="var(--art-wall)"/>` + names.map((name, i) => at(18 + (i % across) * 144, 18 + Math.floor(i / across) * 128,
      box(-6, -6, 144, 92, paper, 3) + `<svg x="0" y="0" width="132" height="80" viewBox="0 0 300 180">${bodies[name][0]}</svg>`
      + `<circle cx="66" cy="98" r="15" fill="var(--art-milk)" stroke="var(--art-ink)" stroke-width="2"/><text x="66" y="104.500" text-anchor="middle" font-family="system-ui,sans-serif" font-size="18" font-weight="700" fill="var(--art-ink)">${label(i)}</text>`)).join(''),
  };
}
export const wall = numbered(['poppy', 'man', 'juice', 'sea', 'cat', 'woman', 'cinema', 'bread'],
  'Eight prints with numbers. 1 is a red flower, 2 a man, 3 an orange drink, 4 a sailing boat, 5 a ginger animal with whiskers, 6 a woman, 7 a dark hall with a screen, 8 a loaf.');
/** Letters, because the eight prints of the long wall have the numbers. */
export const pointing = numbered(['bread', 'woman', 'phone', 'man'], 'Four prints with letters. A is a loaf, B a woman, C a flat screen in a case, D a man.', i => 'ABCD'[i]);
export const loose = numbered(['pals', 'train', 'bread', 'streets'], 'Four prints with numbers. 1 is a man with a beard beside a friend, 2 a train underground, 3 a loaf, 4 tall buildings.');

/** Keeps a print inside its own frame. */
const cut = (body: string) => `<svg width="300" height="180" viewBox="0 0 300 180">${body}</svg>`;
const print = (body: string) => box(-9, -9, 318, 198, paper) + body;
/** Somebody seen from behind. */
const back = (x: number, y: number, coat: string, hair: string, scale = 1) => at(x, y, line('M-40 90 Q-38 26 0 24 Q38 26 40 90 Z', coat) + dot(0, 0, 27, hair), scale);
const plate = (x: number, y: number, text: string) => `<circle cx="${x}" cy="${y}" r="17" fill="var(--art-milk)" stroke="var(--art-ink)" stroke-width="2"/>`
  + `<text x="${x}" y="${y + 6.5}" text-anchor="middle" font-family="system-ui,sans-serif" font-size="19" font-weight="700" fill="var(--art-ink)">${text}</text>`;
const guest = sitter('#236c94', '#5b2f1f', 'fringe');
/** The boy has the cat on a postcard, and people stand before the big print. The number is the one of the long wall. */
export const postcard: DrawnScene = {
  width: 600, height: 300,
  alt: 'A small boy holds up a postcard with a ginger cat on it. Beside him a woman in blue points along the wall. There, behind other visitors, hangs print 5 with the same cat.',
  svg: '<rect width="600" height="300" fill="var(--art-wall)"/><rect y="272" width="600" height="28" fill="var(--art-ground)"/>'
    + at(322, 26, print(cut(portrait)), .82) + plate(350, 50, '5')
    + back(384, 176, teal, ink, 1.2) + back(470, 150, red, '#6d3423', 1.4) + back(556, 178, gold, '#5b2f1f', 1.2)
    + line('M148 226 L136 290 H256 L244 226 Z', '#236c94') + at(196, 128, guest, 1.5) + line('M232 218 Q276 208 300 168', 'none', '#236c94', 22) + dot(303, 160, 11, '#f7be84')
    + at(78, 216, child, 1.05) + at(100, 214, box(-4, -4, 98, 62, paper, 2) + `<svg width="90" height="54" viewBox="0 0 300 180">${portrait}</svg>`, 1, -6) + dot(108, 262, 8, '#f7be84'),
};

// The colours follow the place in the row, so only the words say what is open.
const sign = (x: number, y: number, name: string, state: string, i: number) => at(x, y,
  `<rect width="138" height="112" rx="5" fill="var(--art-${i % 3 ? 'glow' : 'far'})" stroke="var(--art-ink)" stroke-width="3"/>`
  + `<rect width="138" height="36" rx="5" fill="${i % 2 ? teal : '#63342b'}" stroke="var(--art-ink)" stroke-width="3"/>`
  + `<text x="69" y="26" text-anchor="middle" font-family="system-ui,sans-serif" font-weight="800" font-size="${name.length > 7 ? 19 : 22}" fill="${paper}">${name}</text>`
  + line('M36 72 L69 48 L102 72', 'none', 'var(--art-ink)', 2.500)
  + `<rect x="7" y="70" width="124" height="30" rx="4" fill="${paper}" stroke="${ink}" stroke-width="2.500"/><text x="69" y="91" text-anchor="middle" font-family="system-ui,sans-serif" font-weight="800" font-size="17" fill="${ink}">${state}</text>`);
const shops: [string, boolean][] = [
  ['МЕТРО', true], ['РЕСТОРАН', false], ['МАГАЗИН', true], ['КІНО', false],
  ['ТУАЛЕТ', false], ['КАФЕ', true], ['ШКОЛА', true],
];
export const street: DrawnScene = {
  width: 600, height: 262,
  alt: 'Seven doors along a street, each with a hanging sign. '
    + shops.map(([name, open]) => `${name}, ${open ? 'ВІДЧИНЕНО' : 'ЗАЧИНЕНО'}`).join('. ') + '.',
  svg: `<rect width="600" height="262" fill="var(--art-sky)"/><rect y="236" width="600" height="26" fill="var(--art-ground)"/>`
    + shops.map(([name, open], i) => sign(i < 4 ? 12 + i * 146 : 85 + (i - 4) * 146, i < 4 ? 10 : 132, name, open ? 'ВІДЧИНЕНО' : 'ЗАЧИНЕНО', i)).join(''),
};

/** Two doors with a letter each. The letters stay with the doors when the answer buttons change places. */
export function doors(left: string, right: string): LessonPicture {
  const door = (x: number, word: string, id: string) => at(x, 12, box(0, 0, 206, 166, teal, 7) + box(12, 12, 182, 142, '#80bfb3')
    + `<text x="103" y="37" text-anchor="middle" font-family="system-ui,sans-serif" font-weight="800" font-size="23" fill="${ink}">${id}</text>`
    + box(8, 46, 190, 50, paper) + `<text x="103" y="82" text-anchor="middle" font-family="system-ui,sans-serif" font-weight="800" font-size="${word.length > 7 ? 27 : 32}" fill="${ink}">${word}</text>`
    + box(166, 112, 12, 31, gold, 6));
  return picture(door(10, left, 'A') + door(244, right, 'B'), `Door A on the left reads ${left}. Door B on the right reads ${right}.`, 460, 190);
}

/** A closed sheet: the back page looks out below the front one, and the fold is on the left. */
const folded = line('M-9 -9 L-9 189 L303 207 L318 200 L318 189 Z', '#dcc797', ink, 2) + print(cut(city)) + line('M-9 -9 V189', 'none', ink, 4);
/** The two prints that the card could belong to. They stay side by side on a phone. */
export const pair: DrawnScene = {
  width: 600, height: 226, alt: 'Two prints side by side on a wall. On the left a folded sheet, closed, has golden domes and a bridge over a wide river on its front. On the right is a sailing boat on open water.',
  svg: '<rect width="600" height="226" fill="var(--art-wall)"/>' + at(24, 28, folded, .87, 0) + at(315, 28, print(cut(sea)), .87, 0),
};

/** Nina stands at the desk with one hand out. Two prints hang behind it, and the card lies between them. */
const visitor = line('M-46 172 Q-50 78 0 72 Q50 78 46 172Z', '#236c94') + at(0, 34, sitter('#236c94', '#5b2f1f', 'fringe'), 1.02)
  + line('M34 92 Q70 98 92 84', 'none', '#236c94', 20) + dot(98, 81, 9, '#f7be84') + line('M-40 96 Q-58 120 -44 150', 'none', gold, 8);
const host = at(0, 34, sitter(red, '#33241c', 'bun'), 1.02);
export const cover: DrawnScene = {
  width: 600, height: 400, alt: 'A visitor in a blue coat stops at a desk. A woman in red sits behind it. On the wall are a print of a city with golden domes and a print of the sea. A small card with writing on it lies on the floor.',
  svg: '<rect width="600" height="400" fill="var(--art-wall)"/>' + repeat(13, i => `<rect x="${i * 48}" y="0" width="3" height="300" fill="var(--art-plaster)" opacity=".5"/>`)
    + at(38, 28, print(cut(city)), .72, -2) + at(344, 28, print(cut(sea)), .72, 2)
    + '<rect y="300" width="600" height="100" fill="var(--art-ground)"/>'
    + at(196, 356, line('M0 14 L20 -8 H88 L74 14Z', paper, ink, 2.500) + line('M22 -1 q9 -6 17 0 t17 0 M17 7 q8 -6 15 0 t24 0', 'none', '#12305c', 2.500))
    + at(424, 178, host, 1.12) + at(132, 180, visitor, 1.18)
    + `<rect x="262" y="292" width="330" height="22" rx="4" fill="var(--art-brown)" stroke="${ink}" stroke-width="3"/><rect x="282" y="314" width="292" height="86" fill="var(--art-bark)" stroke="${ink}" stroke-width="3"/>`
    + at(330, 292, line('M-30 0 L-24 -10 H24 L30 0Z', paper) + line('M0 -10 V0', 'none', ink, 2)) + at(540, 292, line('M-14 0 V-26 H14 V0Z', gold) + repeat(3, i => line(`M${-6 + i * 6} -26 V-${44 + i * 5}`, 'none', [red, teal, ink][i], 4))),
};

function writing(text: string) {
  const { strokes } = layoutHandwriting(text);
  return `<g transform="${HANDWRITING_SLANT}" fill="none" stroke="#12305c" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round">`
    + strokes.map(({ d, x }) => `<path transform="translate(${x} 0)" d="${d}"/>`).join('') + '</g>';
}

/** The card from the floor: two lines by hand on a slip with ruled lines. */
export const looseCard: LessonPicture = picture(box(0, 0, 340, 180, '#fff', 8)
  + [66, 140].map(y => line(`M12 ${y}H328`, 'none', '#9bc3e6', 1.500)).join('') + at(20, 6, writing('Марія')) + at(20, 80, writing('мої друзі')),
  'A white card with two lines in blue ink, one word on the first and two on the second', 340, 180);
export const written = (text: string, alt: string): LessonPicture => ({ src: letterImage(text), alt });
export const cityCard: LessonPicture = { ...written('Я живу в Києві.', 'A card with one line in blue ink'), caption: '**Я живу́ в Ки́єві.** — I live in Kyiv.' };

const wallOf = (height: number) => `<rect width="600" height="${height}" fill="var(--art-wall)"/>`;
const deskAt = (y: number, height: number) => `<rect x="10" y="${y}" width="580" height="22" rx="4" fill="var(--art-brown)" stroke="${ink}" stroke-width="3"/><rect x="30" y="${y + 22}" width="540" height="${height - y - 22}" fill="var(--art-bark)" stroke="${ink}" stroke-width="3"/>`;
/** The card belongs to the opened sheet. */
export const together: DrawnScene = {
  width: 600, height: 244, alt: 'The opened picture with the two people on the bridge hangs on the wall again. The white card with the handwriting is beside it.',
  svg: wallOf(244) + at(30, 26, print(cut(inside))) + at(382, 74, box(0, 0, 340, 180, '#fff', 8) + [66, 140].map(y => line(`M12 ${y}H328`, 'none', '#9bc3e6', 1.500)).join('')
    + at(20, 6, writing('Марія')) + at(20, 80, writing('мої друзі')), .56),
};
/** The older man hands over the parcel. The slip with the name lies on the desk. */
export const delivery: DrawnScene = {
  width: 600, height: 300, alt: 'An older man with a grey beard holds out a parcel to a woman in red behind a desk. A printed slip and a pen lie between them.',
  svg: wallOf(300) + at(454, 104, sitter(red, '#33241c', 'bun'), 1.45) + at(120, 104, sitter(teal, '#c3cbce', 'beard'), 1.45)
    + deskAt(210, 300) + line('M160 176 Q196 186 222 172', 'none', teal, 22)
    + at(222, 130, box(0, 0, 110, 72, '#c98d4e', 4) + line('M0 0 H110 V72 H0Z M55 0 V72 M0 36 H110', 'none', ink, 2.500)) + dot(228, 172, 10, '#f7be84')
    + line('M420 180 Q380 190 344 172', 'none', red, 22) + dot(338, 170, 10, '#f7be84')
    + at(356, 212, line('M-34 0 L-24 -13 H34 L26 0Z', paper, ink, 2) + repeat(2, i => line(`M${-16 + i * 3} ${-4 - i * 4} H${20 + i * 3}`, 'none', '#7c6f66', 1.500)) + line('M46 -2 L70 -10', 'none', '#12305c', 4)),
};
/** The place of the last conversation: the guest book, the family by the river, and the bus stop outside. */
export const guestDesk: DrawnScene = {
  width: 600, height: 300, alt: 'An open guest book and a pen on a desk. On the wall above them is a photograph of a family beside a river. Through the window next to it you can see a bus stop.',
  svg: wallOf(300) + at(44, 28, print(cut(family)), .84)
    + `<rect x="356" y="20" width="204" height="168" fill="#b7e0dc" stroke="${ink}" stroke-width="6"/>` + box(359, 136, 198, 49, '#8f9a9c') + line('M359 136 H557', 'none', paper, 4)
    + line('M420 176 V66', 'none', ink, 6) + at(420, 60, box(-24, -26, 48, 40, '#236c94', 5) + box(-14, -18, 28, 20, paper, 4) + dot(-7, 5, 3.500, paper) + dot(7, 5, 3.500, paper) + line('M-14 -8 H14', 'none', '#236c94', 2))
    + line('M456 172 V112 H540 V172 M448 112 H548', 'none', teal, 6) + line('M466 152 H530', 'none', '#6d3423', 7)
    + line('M458 20 V188', 'none', ink, 5)
    + deskAt(228, 300) + at(250, 226, line('M0 0 L-66 -4 L-52 -22 Q-20 -28 0 -16 Q20 -28 52 -22 L66 -4 Z M0 0 V-16', paper, ink, 2.500) + line('M82 -4 L112 -14', 'none', '#12305c', 5)),
};
