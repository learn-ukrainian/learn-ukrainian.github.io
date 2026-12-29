import type { DrawnScene } from '../../../../trail-post/lesson/lesson';

const ink = 'var(--art-ink)';
const cream = 'var(--art-milk)';
const red = 'var(--art-red)';
const green = 'var(--art-green)';
const glass = 'var(--art-window)';
const gold = 'var(--art-gold)';
const outline = `stroke="${ink}" stroke-width="4" stroke-linejoin="round" stroke-linecap="round"`;
const repeat = (count: number, draw: (n: number) => string) => Array.from({ length: count }, (_, n) => draw(n)).join('');
const group = (x: number, y: number, body: string, scale = 1) =>
  `<g transform="translate(${x} ${y}) scale(${scale})">${body}</g>`;
const box = (x: number, y: number, width: number, height: number, fill: string, radius = 3) =>
  `<rect x="${x}" y="${y}" width="${width}" height="${height}" rx="${radius}" fill="${fill}" ${outline}/>`;
const label = (x: number, y: number, text: string, size = 23, color = ink) =>
  `<text x="${x}" y="${y}" fill="${color}" font-family="system-ui,sans-serif" font-weight="800" text-anchor="middle" font-size="${size}">${text}</text>`;
const path = (d: string, fill = 'none') => `<path d="${d}" fill="${fill}" ${outline}/>`;
const bowl = path('M0 0H82Q77 32 41 32T0 0Z', cream)
  + '<ellipse cx="41" cy="0" rx="41" ry="9" fill="#ad3422"/><ellipse cx="44" cy="-2" rx="10" ry="4" fill="#fff1cf"/>'
  + path('M14 13l8 6 9 -6 10 6 10 -6 9 6 8 -6');
const windowPane = box(0, 0, 65, 75, glass) + path('M32 0V75M0 29H65');
const shops = box(0, 0, 396, 169, 'var(--art-wall)') + box(0, -10, 396, 15, 'var(--art-roof)')
  + box(9, 14, 176, 40, cream) + label(97, 43, 'МАГАЗИН', 26)
  + box(210, 14, 176, 40, green) + label(298, 43, 'КАФЕ', 28, cream)
  + group(15, 76, windowPane) + box(100, 72, 66, 97, green) + box(112, 82, 42, 48, glass)
  + box(224, 72, 64, 97, red) + box(235, 82, 42, 48, glass)
  + box(300, 75, 88, 75, glass) + group(303, 108, bowl)
  + repeat(12, n => group(33 * n, 56, path('M0 0H33V9Q16 32 0 9Z', n % 2 ? cream : red)));

// The same two shopfronts at street scale and in yesterday’s phone picture.
export const street: DrawnScene = {
  width: 600, height: 400,
  alt: 'From the metro steps, a shop marked МАГАЗИН and a café marked КАФЕ. A phone photo shows the same striped awning and bowl in the café window.',
  svg: box(-4, -4, 608, 410, 'var(--art-sky)')
    + '<circle class="art-day" cx="105" cy="67" r="44" fill="var(--art-glow)"/>'
    + '<path class="art-night" d="M105 21a45 45 0 1 0 44 66 53 53 0 0 1-44-66" fill="var(--art-glow)"/>'
    + repeat(6, n => label(184 + n * 68, 34 + n % 3 * 16, '✦', 25, 'var(--art-star)'))
    + path('M-3 166Q23 50 86 172Q131 35 214 157L610 130V300H-3Z', 'var(--art-hill)')
    + box(-5, 245, 610, 162, 'var(--art-ground)') + group(183, 77, shops)
    + repeat(6, n => box(15 + n * 105, 272, 64, 6, cream))
    + path('M-5 320H236L353 405H-5Z', 'var(--art-deep)')
    + repeat(5, n => path(`M0 ${330 + n * 17}h${218 + n * 22}`))
    + path('M41 338V163H55V338Z', cream) + box(5, 102, 90, 72, green, 14) + label(50, 158, 'М', 58, cream)
    + path('M213 316V277L372 398V408L226 300V316Z', gold)
    + '<g transform="rotate(-6 478 340)">' + box(350, 248, 238, 150, ink, 17)
    + box(361, 257, 204, 132, 'var(--art-sky)', 8) + group(365, 289, shops, .49)
    + '<circle cx="576" cy="322" r="7" fill="#fff1cf"/></g>',
};

/** A picture as a file of its own. Its colours stay light on both themes for legibility. */
const standalone = (width: number, height: number, body: string) => 'data:image/svg+xml,' + encodeURIComponent(
  `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${width} ${height}">${body}</svg>`
    .replaceAll(ink, '#472a23').replaceAll(green, '#176353').replaceAll(glass, '#80bfb3').replaceAll(cream, '#fff1cf')
    .replaceAll(gold, '#efab32').replaceAll(red, '#ad3422').replaceAll('var(--art-bark)', '#9a6a45'));
export const bowlPhoto = {
  src: standalone(400, 240, box(-4, -4, 408, 248, 'var(--art-bark)', 0) + [58, 120, 182].map(y => path(`M-4 ${y}H404`)).join('')
    + '<g transform="rotate(-4 200 120)">' + box(66, 18, 268, 204, '#fffaf0', 4) + box(80, 32, 240, 150, glass, 2)
    + path('M200 32V182M80 82H320') + box(80, 156, 240, 26, green, 0) + group(135, 100, bowl, 1.6) + '</g>'),
  alt: 'A photograph lies on a wooden table. It shows a bowl of borshch by a café window.',
  caption: '**фо́то** photograph',
};

const door = (word: string, id: string) => box(0, 0, 206, 164, green, 7) + box(12, 12, 182, 140, glass)
  + label(103, 34, id, 23) + box(8, 41, 190, 51, cream) + label(103, 78, word, 34)
  + box(165, 111, 12, 31, gold, 6) + path('M15 140L49 106M41 140L75 106');
export function doors(left: string, right: string) {
  const svg = standalone(460, 190, group(10, 12, door(left, 'A')) + group(244, 12, door(right, 'B')));
  return { src: svg, alt: `Door A on the left reads ${left}. Door B on the right reads ${right}.` };
}

function corner(n: number, atLeft: boolean) {
  const x = atLeft ? 67 : 507;
  return group(0, (n - 1) * 92, box(2, 4, 596, 174, 'var(--art-ground)', 12)
    + path('M15 76H383V19H585V88H454V144H15Z', cream)
    + label(68, 59, `${n} · ВИХІД`, 21) + label(508, 125, `${n + 1} · ВХІД`, 21)
    + group(x, atLeft ? 110 : 52, `<circle r="20" fill="${red}" ${outline}/>${label(0, 8, 'Я', 24, cream)}`));
}
export const streetPlan: DrawnScene = {
  width: 600, height: 184,
  alt: 'Door 1 is marked ВИХІД. Door 2 is round the corner and marked ВХІД. Я stands by door 1.',
  svg: corner(1, true),
};
export const maps: DrawnScene = {
  width: 600, height: 366,
  alt: 'Top plan, Я stands by door 1 (ВИХІД). Door 2 (ВХІД) is round the corner. Bottom plan, Я has walked from door 3 (ВИХІД) to door 4 (ВХІД).',
  svg: corner(1, true) + corner(3, false),
};

const hanging = (word: string) => path('M28 66L139 7L250 66') + box(3, 54, 272, 77, cream, 7)
  + label(139, 103, word, 32) + `<circle cx="139" cy="10" r="6" fill="${red}"/>`;
export const beforeAfter: DrawnScene = {
  width: 600, height: 190,
  alt: 'Two sides of the same hanging sign. At 10:50 it reads ЗАЧИНЕНО. At 11:00 it reads ВІДЧИНЕНО.',
  svg: box(-3, -3, 606, 196, 'var(--art-wall)') + group(9, 9, hanging('ЗАЧИНЕНО'))
    + group(311, 9, hanging('ВІДЧИНЕНО')) + label(148, 174, '10:50') + label(450, 174, '11:00'),
};

export const board: DrawnScene = {
  width: 600, height: 156,
  alt: 'A wooden board with two paper notices, УВАГА! and НЕ КУРИТИ!',
  svg: box(3, 4, 594, 148, 'var(--art-bark)', 10)
    + repeat(3, n => path(`M5 ${40 + n * 37}h590`))
    + group(25, 20, box(0, 0, 217, 115, 'var(--art-glow)') + label(108, 72, 'УВАГА!', 35))
    + group(260, 20, box(0, 0, 315, 115, cream) + label(157, 72, 'НЕ КУРИТИ!', 35))
    + [133, 418].map(x => `<circle cx="${x}" cy="32" r="7" fill="${red}" ${outline}/>`).join(''),
};
