import { HANDWRITING_SLANT, layoutHandwriting } from '../../../../components/letterStrokes';
import type { DrawnScene, LessonPicture } from '../../../../trail-post/lesson/lesson';

// Original drawings for the evening course. The people and the badges keep their looks in every picture.
const ink = '#472a23';
const paper = '#fff4d9';
const red = '#bd4021';
const green = '#176353';
const blue = '#2265a2';
const gold = '#efab32';
const skin = '#f4be90';
const c = (name: string) => `var(--art-${name})`;
const at = (x: number, y: number, body: string, scale = 1, turn = 0) =>
  `<g transform="translate(${x} ${y}) rotate(${turn}) scale(${scale})">${body}</g>`;
const path = (d: string, fill = 'none', width = 2.6, stroke = ink) =>
  `<path d="${d}" fill="${fill}" stroke="${stroke}" stroke-width="${width}" stroke-linecap="round" stroke-linejoin="round"/>`;
const box = (x: number, y: number, w: number, h: number, fill: string, r = 0, width = 2.6) =>
  `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${fill}" stroke="${ink}" stroke-width="${width}"/>`;
const plain = (x: number, y: number, w: number, h: number, fill: string) =>
  `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${fill}"/>`;
const dot = (x: number, y: number, r: number, fill = ink, width = 0) =>
  `<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}" stroke="${ink}" stroke-width="${width}"/>`;
const repeat = (n: number, draw: (i: number) => string) => Array.from({ length: n }, (_, i) => draw(i)).join('');
const picture = (body: string, alt: string, width = 300, height = 180): LessonPicture => ({
  alt, src: 'data:image/svg+xml,' + encodeURIComponent(
    `<svg xmlns="http://www.w3.org/2000/svg" width="${width * 2}" height="${height * 2}" viewBox="0 0 ${width} ${height}">${body}</svg>`,
  ),
});

/** Head and shoulders on a base at y = 100; the face is about 50 wide. */
const people = {
  olena: { coat: red, hair: '#7a4a21', style: 'long' },
  andrii: { coat: green, hair: '#33241c', style: 'short' },
  nina: { coat: blue, hair: '#5b2b22', style: 'bob' },
  other: { coat: gold, hair: '#c98a3d', style: 'bun' },
} as const;
function person(who: keyof typeof people) {
  const { coat, hair, style } = people[who];
  const back = {
    long: path('M-31 6Q-38 -42 0 -42Q38 -42 31 6L36 52H-36Z', hair),
    bob: path('M-33 18Q-40 -43 0 -43Q40 -43 33 18Q20 28 0 26Q-20 28 -33 18Z', hair),
    bun: dot(0, -44, 14, hair, 2.6),
    short: '',
  }[style];
  const top = {
    long: path('M-27 2Q-32 -37 0 -37Q32 -37 27 2Q22 -12 6 -22Q-8 -6 -27 2Z', hair),
    bob: path('M-28 -2Q-30 -38 0 -38Q30 -38 28 -2Q14 -13 0 -13Q-14 -13 -28 -2Z', hair),
    bun: path('M-27 0Q-33 -37 0 -37Q33 -37 27 0Q20 -20 0 -22Q-20 -20 -27 0Z', hair),
    short: path('M-27 0Q-35 -38 -2 -38Q33 -40 27 0Q22 -8 19 -20Q0 -12 -19 -20Q-22 -8 -27 0Z', hair),
  }[style];
  return back
    + path('M-50 100Q-52 44 -16 38H16Q52 44 50 100Z', coat)
    + path('M-10 22V40Q0 52 10 40V22Z', skin)
    + (style === 'short' ? path('M-16 38L0 56L16 38', 'none', 5, paper) + path('M0 56V98', 'none', 5, paper)
      : path('M-16 38Q0 62 16 38', 'none', 5, paper))
    + path('M-26 -8Q-26 -36 0 -36Q26 -36 26 -8V4Q22 30 0 30Q-22 30 -26 4Z', skin)
    + top + dot(-10, 0, 2.8) + dot(10, 0, 2.8)
    + path('M0 2L-2 9H2', 'none', 1.8) + path('M-8 16Q0 23 8 16', 'none', 2.2)
    + (style === 'bun' ? path('M-20 0a10 9 0 1 0 20 0a10 9 0 1 0 -20 0M0 0a10 9 0 1 0 20 0a10 9 0 1 0 -20 0', 'none', 2) : '');
}

const text = (x: number, y: number, size: number, words: string) =>
  `<text x="${x}" y="${y}" text-anchor="middle" font-family="Arial, 'Noto Sans', sans-serif" font-size="${size}" font-weight="700" fill="${ink}">${words}</text>`;
/** A name badge, 250 × 140. The dots of the ribbon are the only ornament, so the names stay easy to read. */
const badge = (lines: readonly string[], ribbon = red) =>
  box(0, 0, 250, 140, paper, 10) + path('M1 30V11Q1 1 11 1H239Q249 1 249 11V30Z', ribbon)
  + box(105, 9, 40, 10, '#38251e', 5, 0) + repeat(4, i => dot(24 + 20 * i, 15, 3, gold) + dot(166 + 20 * i, 15, 3, gold))
  + path('M22 82H228M22 124H228', 'none', 1.4, '#b79a78')
  + lines.map((line, i) => text(125, 73 + 42 * i, 30, line)).join('');

const sun = `<g class="art-day">${`<circle cx="104" cy="112" r="21" fill="${c('glow')}"/>`}</g>`
  + `<path class="art-night" d="M112 88A24 24 0 1 0 128 124A20 20 0 0 1 112 88Z" fill="${c('glow')}"/>`;
const photo = plain(0, 0, 112, 84, paper) + plain(6, 6, 100, 72, '#95d5cb')
  + `<clipPath id="a1-10-photo"><rect x="6" y="6" width="100" height="72"/></clipPath><g clip-path="url(#a1-10-photo)">${at(33, 42, person('olena'), 0.62)}${at(79, 40, person('andrii'), 0.62)}</g>`
  + `<rect width="112" height="84" fill="none" stroke="${ink}" stroke-width="2.6"/>`;

/** The desk at the entrance. The window goes dark with the site; the lamp and the people stay. */
export const cover: DrawnScene = {
  width: 600, height: 400,
  alt: 'Nina and Olena stand at the entrance desk of an evening course. Andrii holds the list. Two badges on the desk have the same first name, Ніна.',
  svg: [
    `<rect width="600" height="400" fill="${c('wall')}"/>`,
    repeat(8, i => `<path d="M${40 + i * 76} 0V300" stroke="${c('gold')}" stroke-width="2" opacity=".35"/>`),
    // The window over the town
    `<rect x="40" y="46" width="150" height="150" fill="${c('sky')}"/>`, sun,
    `<path d="M40 176Q82 140 122 168Q160 146 190 166V196H40Z" fill="${c('hill')}"/>`,
    `<g fill="${c('star')}"><circle cx="66" cy="76" r="3"/><circle cx="158" cy="72" r="3"/><circle cx="172" cy="118" r="2.4"/></g>`,
    path('M40 46H190V196H40ZM115 46V196M40 120H190', 'none', 7, '#63342b'),
    // The photograph on the wall
    at(446, 52, photo, 1.02, 3), dot(504, 56, 5, red, 1.6),
    // The lamp
    path('M300 0V38', 'none', 4), path('M262 66Q266 38 300 36Q334 38 338 66Z', red), `<path d="M268 68H332L352 110H248Z" fill="${c('glow')}" opacity=".55"/>`,
    // Visitors on the left, Andrii behind the desk
    at(118, 218, person('nina'), 1.28), at(236, 216, person('olena'), 1.22), at(430, 206, person('andrii'), 1.32),
    // The desk
    `<path d="M0 306H600V400H0Z" fill="${c('bark')}"/><path d="M0 306H600" stroke="${ink}" stroke-width="4"/>`,
    `<path d="M0 384H600M0 372H600" stroke="${c('gold')}" stroke-width="2.4"/>`,
    at(66, 316, badge(['Ніна']), 0.5, -5), at(214, 312, badge(['Ніна'], green), 0.5, 4),
    // The list in Andrii's hands
    at(384, 288, box(0, 0, 118, 84, '#fffaf0', 3) + path('M14 18H78M14 34H92M14 50H70M14 66H86', 'none', 4, '#a0a686') + path('M98 14l4 5l8 -10M98 46l4 5l8 -10', 'none', 3, green), 1, -4),
    path('M376 322Q366 330 370 342Q374 352 392 348Q398 338 392 326Q386 318 376 322Z', skin), path('M514 314Q524 322 520 334Q516 344 498 340Q492 330 498 318Q504 310 514 314Z', skin),
    // A bell
    path('M536 340Q538 316 558 316Q578 316 580 340Z', gold), dot(558, 312, 4, ink), path('M530 342H586', 'none', 5),
  ].join(''),
};

/** The two badges as they lie on the desk. Letters in the page can be hidden for practice. */
export const pair: DrawnScene = {
  width: 580, height: 170, alt: 'Two badges with the same first name. One has the surname Коваленко, the other Мельник.',
  svg: at(20, 14, badge(['Ніна', 'Коваленко'])) + at(310, 14, badge(['Ніна', 'Мельник'], green)),
};
const arrow = (y: number) => path(`M2 ${y}H22M15 ${y - 7}L23 ${y}L15 ${y + 7}`, 'none', 5, red);
const marked = (lines: string[], row: 0 | 1, ribbon: string, alt: string) =>
  picture(at(30, 8, badge(lines, ribbon)) + arrow(row ? 114 : 72), alt, 300, 158);
/** One badge starts with the first name, the other with the surname. The arrow shows the line in question. */
export const fields = {
  nameFirst: (row: 0 | 1) => marked(['Ніна', 'Коваленко'], row, red, `Badge with Ніна above Коваленко. The arrow points to the ${row ? 'bottom' : 'top'} line.`),
  surnameFirst: (row: 0 | 1) => marked(['Мельник', 'Олена'], row, blue, `Badge with Мельник above Олена. The arrow points to the ${row ? 'bottom' : 'top'} line.`),
};

const sky = plain(0, 0, 300, 180, '#95d5cb');
export const couple = picture(
  sky + path('M0 128Q76 74 150 116Q232 70 300 112V180H0Z', '#789747', 0) + at(96, 82, person('olena'), 1.05) + at(208, 78, person('andrii'), 1.05),
  'A woman with long hair in red and a man in green',
);
const mug = box(-9, -10, 18, 20, paper, 3) + path('M9 -5Q18 -4 9 6', 'none', 3);
export const coffee = picture(
  plain(0, 0, 300, 180, '#f7dda4') + path('M0 44H300', 'none', 3, gold) + at(92, 86, person('other'), 1.05) + at(210, 84, person('andrii'), 1.05)
    + plain(0, 158, 300, 22, '#9b4b28') + at(150, 148, mug) + at(26, 148, mug),
  'A woman with round glasses and Andrii at the coffee table',
);
const pin = (ribbon: string) => box(-19, -11, 38, 24, paper, 3, 2) + path('M-18 -4V-10H18V-4Z', ribbon, 1.4) + text(0, 9, 12, 'Ніна');
export const ninas = picture(
  plain(0, 0, 300, 180, '#95d5cb') + at(92, 84, person('nina'), 1.1) + at(208, 84, person('other'), 1.1)
    + at(62, 158, pin(red)) + at(238, 158, pin(green)),
  'Nina and the woman with round glasses. Both badges say Ніна.',
);
/** A pear-shaped dome of a Kyiv church on its drum, with the lantern and the cross above it. */
const dome = (w: number) =>
  box(-w * 0.62, -w * 0.7, w * 1.24, w * 0.9, paper, 0, 2)
  + path(`M${-w * 0.7} ${-w * 0.7}C${-w * 1.25} ${-w * 1.5} ${-w * 0.35} ${-w * 1.75} ${-w * 0.2} ${-w * 2.2}H${w * 0.2}C${w * 0.35} ${-w * 1.75} ${w * 1.25} ${-w * 1.5} ${w * 0.7} ${-w * 0.7}Z`, gold, 2)
  + path(`M${-w * 0.2} ${-w * 2.2}Q${-w * 0.42} ${-w * 2.6} 0 ${-w * 2.85}Q${w * 0.42} ${-w * 2.6} ${w * 0.2} ${-w * 2.2}Z`, gold, 1.8)
  + path(`M0 ${-w * 2.85}V${-w * 3.5}M${-w * 0.2} ${-w * 3.2}H${w * 0.2}`, 'none', 2);
export const tiles = {
  metro: picture(sky + plain(0, 150, 300, 30, '#f9e3ae')
    + path('M84 150V92Q84 78 98 78H202Q216 78 216 92V150Z', '#f9e3ae') + path('M102 150V96H198V150Z', '#172e2c')
    + path('M112 150L134 104H166L188 150Z', '#6ca4b9') + path('M118 138H182M124 126H176M129 115H171', 'none', 3)
    + path('M116 66L132 16L150 48L168 16L184 66H168L163 46L150 68L137 46L132 66Z', '#65be86'), 'Stairs going down under a big green letter М'),
  restaurant: picture(plain(0, 0, 300, 180, '#9b4b28') + dot(150, 94, 66, paper, 3) + dot(150, 94, 46, '#f7dda4', 2)
    + path('M126 98Q130 72 154 78Q180 76 176 102Q160 116 138 110Q126 108 126 98Z', green) + dot(144, 92, 7, red, 1.6) + dot(162, 98, 7, gold, 1.6)
    + path('M58 32V64Q58 72 50 72Q42 72 42 64V32M50 32V152', 'none', 7, paper) + path('M248 152V32Q230 52 236 92H248', paper, 5, paper), 'A plate of food between a fork and a knife'),
  man: picture(plain(0, 0, 300, 180, '#f7dda4') + at(150, 84, person('andrii'), 1.3), 'Andrii’s portrait'),
  woman: picture(plain(0, 0, 300, 180, '#6ca4b9') + at(150, 84, person('olena'), 1.3), 'Olena’s portrait'),
  country: picture(plain(0, 0, 300, 180, '#fff1cf') + path('M74 20V172', 'none', 8, '#9b4b28')
    + path('M78 26Q128 10 172 28Q214 44 252 28V82Q214 98 172 82Q128 66 78 82Z', blue) + path('M78 82Q128 66 172 82Q214 98 252 82V136Q214 152 172 136Q128 120 78 136Z', '#f3c332') + dot(74, 16, 7, gold, 2.6), 'A flag with a blue half above a yellow half'),
  capital: picture(sky + dot(252, 38, 18, gold) + path('M0 126Q80 84 150 112Q220 84 300 122V180H0Z', '#387a62')
    + box(84, 84, 132, 58, paper) + repeat(3, i => path(`M${104 + i * 38} 128V110Q${112 + i * 38} 100 ${120 + i * 38} 110V128Z`, green, 1.8))
    + at(103, 84, dome(14)) + at(197, 84, dome(14)) + at(150, 84, dome(21))
    + plain(0, 142, 300, 38, blue) + repeat(6, i => path(`M${16 + i * 48} ${156 + (i % 2) * 10}q9 6 20 0`, 'none', 3, paper)), 'Golden domes of Kyiv above the river'),
  sea: picture(plain(0, 0, 300, 92, '#91d6db') + dot(62, 44, 22, gold) + plain(0, 92, 300, 88, blue)
    + repeat(10, i => path(`M${10 + (i % 5) * 60} ${118 + Math.floor(i / 5) * 32}q11 7 24 0`, 'none', 3, paper))
    + path('M138 116H234L214 138H156Z', red) + path('M184 108V26L138 108ZM194 108V46L228 108Z', paper), 'A sailing boat on open water'),
};

const byPen = (word: string) => {
  const { strokes, width } = layoutHandwriting(word);
  return at(-width / 2 + 16, 0, `<g transform="${HANDWRITING_SLANT}" fill="none" stroke="#12305c" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round">`
    + strokes.map(({ d, x }) => `<path transform="translate(${x} 0)" d="${d}"/>`).join('') + '</g>');
};
/** A badge in the school hand: the learner reads it here and writes one on paper. */
export const handwritten: DrawnScene = {
  width: 420, height: 230, alt: 'Nina’s badge in joined handwriting, with the first name above the surname',
  svg: at(20, 12, box(0, 0, 380, 206, paper, 12) + path('M1 34V13Q1 1 13 1H367Q379 1 379 13V34Z', red) + box(170, 11, 40, 11, '#38251e', 5, 0)
    + path('M30 110H350M30 182H350', 'none', 1.4, '#99bad9') + at(190, 50, byPen('Ніна')) + at(190, 122, byPen('Коваленко'))),
};
