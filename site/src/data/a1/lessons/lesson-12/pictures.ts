/**
 * The drawings of lesson 12, original work for Learn Ukrainian. Backgrounds take their colours from `--art-*`
 * in trail-post/lesson/art.css, so one drawing serves day and night. Paper keeps its own colour, as in lesson 8.
 */
import { HANDWRITING_SLANT, layoutHandwriting } from '../../../../components/letterStrokes';
import type { DrawnScene, LessonPicture } from '../../../../trail-post/lesson/lesson';

const ink = '#38251e';
const paper = '#fff4d9';
const red = '#b63824';
const teal = '#176353';
const gold = '#f1b238';
const blue = '#236c94';
const skin = '#f7be84';
const art = (name: string) => `var(--art-${name})`;
const at = (x: number, y: number, body: string, scale = 1, angle = 0) =>
  `<g transform="translate(${x} ${y}) rotate(${angle}) scale(${scale})">${body}</g>`;
const line = (d: string, fill = 'none', stroke = ink, width = 3) =>
  `<path d="${d}" fill="${fill}" stroke="${stroke}" stroke-width="${width}" stroke-linecap="round" stroke-linejoin="round"/>`;
const dot = (x: number, y: number, r: number, fill = ink) => `<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}"/>`;
const box = (x: number, y: number, w: number, h: number, fill: string, r = 0, edge = '') =>
  `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${fill}"${edge && ` stroke="${edge}" stroke-width="2.5"`}/>`;
const repeat = (n: number, draw: (i: number) => string) => Array.from({ length: n }, (_, i) => draw(i)).join('');
const picture = (body: string, alt: string, width = 300, height = 180): LessonPicture => ({
  alt, src: 'data:image/svg+xml,' + encodeURIComponent(
    `<svg xmlns="http://www.w3.org/2000/svg" width="${width * 2}" height="${height * 2}" viewBox="0 0 ${width} ${height}">${body}</svg>`,
  ),
});

/** Joined handwriting in the forms of the Ukrainian school. The dash is drawn, because it is not a letter. */
function hand(text: string): { body: string; width: number } {
  let x = 0;
  const parts = text.split(' — ').map((part, index) => {
    const { strokes, width } = layoutHandwriting(part);
    const dash = index ? line(`M${x + 12} 45h22`, 'none', '#12305c', 2.8) : '';
    if (index) x += 52;
    const body = dash + at(x, 0, `<g transform="${HANDWRITING_SLANT}" fill="none" stroke="#12305c" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round">`
      + strokes.map(({ d, x: left }) => `<path transform="translate(${left} 0)" d="${d}"${d.endsWith('h.1') ? ' stroke-width="5.5"' : ''}/>`).join('') + '</g>');
    x += width;
    return body;
  });
  return { body: parts.join(''), width: x };
}

/* ---------- The three people, each the same in every picture ---------- */
const face = line('M-26 -5 Q-26 -35 0 -35 Q26 -35 26 -6 V6 Q24 32 0 32 Q-26 30 -26 -5Z', skin) + dot(-10, 0, 3) + dot(10, 0, 3);
const smile = (color = ink) => line('M-7 13 Q0 20 7 13', 'none', color, 2);
const shoulders = (color: string) => line('M-42 82 Q-40 28 0 26 Q40 28 42 82Z', color);
/** Olena: brown hair in a bun and a red blouse with an embroidered front. */
const olena = dot(14, -34, 15, '#6d3423') + shoulders(red)
  + line('M-9 31 L0 41 L9 31 M0 41 V80', 'none', paper, 5) + repeat(3, (i) => `<path d="M0 ${49 + i * 12}l5 5l-5 5l-5 -5z" fill="${gold}"/>`)
  + face + smile() + line('M-27 3 Q-36 -37 0 -37 Q33 -39 27 3 Q17 -5 11 -22 Q-4 -9 -21 -9Z', '#6d3423');
/** Nina: short black hair, round glasses and a blue jumper. */
const nina = line('M-32 16 Q-43 -42 0 -42 Q43 -42 32 16 L20 22 H-20Z', '#2b2430') + shoulders(blue)
  + line('M-13 30 Q0 42 13 30', 'none', paper, 5) + face + smile()
  + line('M-27 -3 Q-31 -38 0 -38 Q31 -38 27 -3 Q20 -20 0 -20 Q-20 -20 -27 -3Z', '#2b2430')
  + `<g fill="none" stroke="${ink}" stroke-width="2.4"><circle cx="-11" cy="0" r="8.500"/><circle cx="11" cy="0" r="8.500"/><path d="M-2.500 0h5"/></g>`;
/** Andrii: dark hair, a beard and a green shirt with an open collar. */
const andrii = shoulders(teal) + line('M-14 30 L0 46 L14 30', 'none', paper, 5) + face
  + line('M-26 3 Q-37 -37 0 -37 Q32 -40 26 3 Q16 -5 11 -22 Q-4 -9 -21 -9Z', '#472a23')
  + line('M-24 6 Q0 24 24 6 Q23 36 0 36 Q-23 35 -24 6Z', '#472a23') + smile(paper);

/* ---------- Things on the wall ---------- */
const pin = (x: number, y: number, color: string) => line(`M${x} ${y}v14`, 'none', ink, 2.5) + `<circle cx="${x}" cy="${y}" r="7" fill="${color}" stroke="${ink}" stroke-width="2.5"/>`;
/** The pin for a home of today has another shape, so that nobody needs its colour. */
const homePin = (x: number, y: number) => line(`M${x} ${y + 14}L${x - 9} ${y - 3}A10 10 0 1 1 ${x + 9} ${y - 3}Z`, gold, ink, 2.5) + dot(x, y - 7, 3);
const strip = (x: number, y: number, w: number, angle = 0) => at(x, y, box(0, 0, w, 20, paper, 2, ink), 1, angle);
const pen = (x: number, y: number, angle: number, color = gold) => at(x, y, line('M0 0L4 -9H12V-46H-4V-9Z', color, ink, 2), 1, angle);
const kyiv = box(0, 0, 300, 180, '#95d5cb') + dot(246, 38, 22, gold) + line('M0 120 Q75 52 147 106 Q235 60 300 100 V180 H0Z', '#789747', 'none')
  + repeat(3, (i) => at(96 + 54 * i, i === 1 ? 62 : 82, box(-20, 0, 40, 70, paper, 0, ink) + line('M-19 0 Q-24 -12 0 -34 Q24 -12 19 0Z', gold) + line('M0 -34V-48M-6 -42H6') + box(-6, 14, 12, 24, teal, 6)))
  + box(0, 142, 300, 38, blue) + repeat(8, (i) => line(`M${8 + i * 37} ${154 + (i % 2) * 12}q9 5 20 0`, 'none', paper, 2.5));
const small = (body: string, x: number, y: number, angle: number) =>
  at(x, y, box(-5, -5, 100, 76, paper, 2, ink) + `<svg width="90" height="66" viewBox="0 0 300 180" preserveAspectRatio="xMidYMid slice">${body}</svg>`, 1, angle);
const portrait = (person: string, ground: string) => box(0, 0, 300, 180, ground) + at(150, 92, person, 1.55);

/** Two shapes of land with water between them, without borders or names: the wall map as it looks from the table. */
const land = line('M24 44 Q58 20 104 32 L150 26 Q168 52 134 72 L118 104 Q96 112 88 90 L52 82 Q22 72 24 44Z', '#c9b36a', ink, 2)
  + line('M262 56 Q292 26 340 34 Q392 20 448 40 Q478 58 456 88 L404 98 Q372 122 338 104 L296 108 Q258 92 262 56Z', '#c9b36a', ink, 2);
const wallMap = box(0, 0, 490, 146, '#a9d3cf', 6, ink) + land;

export const cover: DrawnScene = {
  width: 600, height: 400,
  alt: 'Two women sit at a table under a wall map, writing on blank strips of paper. Pins of two different shapes and three photos stand on the map.',
  svg: box(0, 0, 600, 400, art('wall')) + at(55, 24, wallMap)
    + line('M150 72 Q270 8 392 82', 'none', red, 2.5) + pin(150, 62, red) + homePin(392, 78)
    + small(portrait(nina, '#f3d9a0'), 62, 108, -5) + small(kyiv, 462, 92, 4) + small(portrait(olena, '#cfe3d2'), 278, 98, -2)
    + at(176, 236, nina, 1.36) + at(424, 236, olena, 1.36)
    + box(0, 318, 600, 82, art('bark')) + box(0, 312, 600, 12, art('gold'))
    + strip(92, 350, 128, -5) + strip(108, 377, 104, -3) + strip(356, 346, 128, 4) + strip(372, 373, 104, 3)
    + line('M132 322 Q172 344 206 340', 'none', skin, 13) + line('M470 324 Q446 338 414 340', 'none', skin, 13)
    + pen(212, 346, 28) + pen(408, 346, -28, teal),
};

const note = (body: string, color: string) => box(0, 0, 250, 118, paper, 3, ink) + pin(125, 2, color) + body;
const latin = (x: number, y: number, size: number, text: string) =>
  `<text x="${x}" y="${y}" font-family="Georgia, 'Times New Roman', serif" font-style="italic" font-size="${size}" fill="#12305c">${text}</text>`;
const blank = (x: number, y: number) => box(x, y, 210, 26, paper, 2, ink) + box(x, y + 36, 210, 26, paper, 2, ink);
/** Olena’s greeting, drawn `width` wide. */
const hello = (width: number) => {
  const { body, width: own } = hand('Привіт');
  return `<g transform="scale(${width / own})">${body}</g>` + at(width - 5, 0, line(`M3 ${22 * width / own}L0 ${46 * width / own}M-1.500 ${56 * width / own}v.1`, 'none', '#12305c', 2.6));
};
export const notes: DrawnScene = {
  width: 600, height: 250,
  alt: 'Two handwritten notes on the wall, each beside a small portrait. Nina’s says “Hello!” in English. Olena’s says “Hi!” in Ukrainian. Under each note are two blank strips.',
  svg: box(0, 0, 600, 250, art('wall'))
    + at(34, 24, note(latin(112, 74, 40, 'Hello!') + at(58, 62, nina, 0.62), red), 1, -2)
    + at(318, 22, note(at(100, 34, hello(124)) + at(54, 62, olena, 0.62), blue), 1, 2)
    + blank(54, 170) + blank(338, 170),
};

export const andriiPhoto = picture(portrait(andrii, '#f3d9a0'), 'A man with dark hair, a beard and a green shirt');
export const kyivPhoto = picture(kyiv, 'Golden domes on a green hill above a wide river');

function lines(alt: string, ...texts: string[]): DrawnScene {
  const rows = texts.map(hand);
  const width = Math.max(...rows.map((row) => row.width)) + 40;
  const height = rows.length * 84 + 26;
  return {
    width, height, alt,
    svg: box(0, 0, width, height, '#fff', 8) + rows.map((row, i) => line(`M14 ${70 + i * 84}H${width - 14}`, 'none', '#9bc3e6', 1.4) + at(14, 10 + i * 84, row.body)).join(''),
  };
}
export const andriiByHand = lines('Andrii’s caption in joined handwriting, on two lines', 'Я українець.', 'Моя рідна мова — українська.');
export const ninaByHand = lines('Nina’s new line in joined handwriting', 'Я вивчаю українську мову.');

/** The four cards of exercise 5. Each has a number, a person and a clue. */
const card = (x: number, n: number, person: string, clue: string) => at(x, 14,
  box(0, 0, 138, 190, paper, 6, ink) + at(69, 62, person, 0.92) + box(3, 134, 132, 53, '#fff') + clue
  + `<circle cx="18" cy="18" r="13" fill="${gold}" stroke="${ink}" stroke-width="2.500"/><text x="18" y="24" text-anchor="middle" font-family="Arial, sans-serif" font-weight="700" font-size="17" fill="${ink}">${n}</text>`);
const book = line('M69 146 Q52 138 34 144 V178 Q52 172 69 180 Q86 172 104 178 V144 Q86 138 69 146Z M69 146V180', gold)
  + `<text x="51" y="167" text-anchor="middle" font-family="Georgia, serif" font-size="17" fill="${ink}">Ї</text><text x="87" y="167" text-anchor="middle" font-family="Georgia, serif" font-size="17" fill="${ink}">Є</text>`;
export const cards: DrawnScene = {
  width: 604, height: 218,
  alt: 'Four numbered cards. Card 1 shows Nina with her English note. Card 2 shows Olena with her Ukrainian note. Card 3 shows Olena with a blank strip of paper. Card 4 shows Nina with an open book of Ukrainian letters.',
  svg: box(0, 0, 604, 218, art('wall'))
    + card(12, 1, nina, latin(28, 172, 28, 'Hello!'))
    + card(159, 2, olena, at(18, 138, hello(96)))
    + card(306, 3, olena, strip(24, 151, 90))
    + card(453, 4, nina, book),
};
