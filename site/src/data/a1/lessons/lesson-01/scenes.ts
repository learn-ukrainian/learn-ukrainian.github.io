/**
 * The scenes of lesson 1. The street on the cover is drawn here: it stands in the page as SVG and takes its
 * colours from `--art-*` in trail-post/lesson/art.css, so one drawing serves day and night. The other three are
 * prints from trail-post/art/scenes, each with a day and a night file, unchanged from the artist.
 *
 * Source notes. All drawings are original work for Learn Ukrainian. The prints: GPT-6.3 Astra in OpenAI Codex,
 * “Trail Post A1 group prints”, revision 1, 14 December 2026. Museum records gave the object, place and technique;
 * no museum photograph was copied or traced. The page's credits name the objects.
 */
import birdsDay from '../../../../trail-post/art/scenes/bird-whistles-day.svg?url';
import birdsNight from '../../../../trail-post/art/scenes/bird-whistles-night.svg?url';
import shelfDay from '../../../../trail-post/art/scenes/ram-and-schoolbooks-day.svg?url';
import shelfNight from '../../../../trail-post/art/scenes/ram-and-schoolbooks-night.svg?url';
import readerDay from '../../../../trail-post/art/scenes/reader-and-cat-day.svg?url';
import readerNight from '../../../../trail-post/art/scenes/reader-and-cat-night.svg?url';
import type { DrawnScene, PrintScene } from '../../../../trail-post/lesson/lesson';

const c = (name: string) => `var(--art-${name})`;
const at = (x: number, y: number, body: string, scale = 1, flip = false) =>
  `<g transform="translate(${x} ${y}) scale(${flip ? -scale : scale} ${scale})">${body}</g>`;
const each = (count: number, draw: (index: number) => string) => Array.from({ length: count }, (_, index) => draw(index)).join('');
const ink = (width = 2) => `stroke="${c('ink')}" stroke-width="${width * 1.3}" stroke-linejoin="round" stroke-linecap="round"`;

/** The sun of the prints; at night their crescent. */
const sun = (x: number, y: number, r: number) =>
  `<g fill="${c('glow')}"><g class="art-day"><circle cx="${x}" cy="${y}" r="${r}"/>${each(16, (i) => `<path transform="rotate(${i * 22.5} ${x} ${y})" d="M${x - 3.5} ${y - r - 8}L${x - 1} ${y - r - 19}L${x + 3.5} ${y - r - 8}Z"/>`)}</g>`
  + `<path class="art-night" d="M${x + r * 0.3} ${y - r}A${r} ${r} 0 1 0 ${x + r} ${y + r * 0.35}A${r * 0.86} ${r * 0.86} 0 0 1 ${x + r * 0.3} ${y - r}Z"/></g>`;
const cloud = (x: number, y: number, scale: number) =>
  at(x, y, `<path d="M0 0Q18 -4 34 -14Q46 -30 64 -20Q82 -40 104 -22Q116 -10 146 -8L176 0Z" fill="${c('cloud')}"/>`, scale);
const stars = (places: [number, number, number][]) =>
  `<g class="art-night" fill="${c('star')}">${places.map(([x, y, r]) => `<path d="M${x} ${y - r}Q${x + 1} ${y - 1} ${x + r} ${y}Q${x + 1} ${y + 1} ${x} ${y + r}Q${x - 1} ${y + 1} ${x - r} ${y}Q${x - 1} ${y - 1} ${x} ${y - r}Z"/>`).join('')}</g>`;
/** A cherry branch in blossom that reaches into the corner, as on the print of the two birds. */
const leaf = (x: number, y: number, turn: number, scale: number, fill = 'hill') =>
  `<g transform="translate(${x} ${y}) rotate(${turn}) scale(${scale})"><path d="M0 0Q10 -28 51 -23Q32 6 0 0Z" fill="${c(fill)}"/><path d="M3 -1Q22 -9 42 -20" fill="none" stroke="${c(fill === 'hill' ? 'sky' : 'far')}" stroke-width="2"/></g>`;
const blossom = (x: number, y: number, scale: number) =>
  at(x, y, `${each(7, (i) => `<path transform="rotate(${i * 51.4})" d="M0 0C-13 -8 -10 -23 -2 -20L0 -17L2 -20C10 -23 13 -8 0 0Z" fill="${c('milk')}"/>`)}<circle r="5" fill="${c('gold')}" ${ink(1)}/><circle r="1.800" fill="${c('ink')}"/>`, scale);
const branch = `<path d="M-6 74Q34 40 78 34T158 2" fill="none" stroke="${c('brown')}" stroke-width="8" stroke-linecap="round"/>`
  + leaf(16, 56, 52, 0.8, 'deep') + leaf(52, 40, 74, 0.86) + leaf(70, 34, -52, 0.8, 'deep') + leaf(96, 30, 44, 0.9, 'deep') + leaf(122, 20, 12, 1) + leaf(24, 50, -66, 0.9) + leaf(140, 10, 62, 0.74)
  + blossom(34, 46, 1.05) + blossom(88, 30, 0.86) + blossom(132, 14, 0.72) + blossom(8, 74, 0.64);

/** The border of the prints: lozenges and dots between two gold lines. */
const border = (width: number, y: number) =>
  `<path d="M0 ${y}H${width}V${y + 40}H0Z" fill="${c('line')}"/><path d="M0 ${y + 2}H${width}M0 ${y + 32}H${width}" stroke="${c('gold')}" stroke-width="2.4"/>`
  + each(Math.ceil(width / 40), (i) => at(20 + i * 40, y + 17, `<path d="M0 -10L14 0L0 10L-14 0Z" fill="${c('red')}"/><path d="M0 -7.500L10.500 0L0 7.500L-10.500 0Z" fill="${c('gold')}"/><path d="M0 -4.500L6 0L0 4.500L-6 0Z" fill="${c('line')}"/><circle r="1.900" fill="${c('milk')}"/><circle cx="20" r="2.400" fill="${c('milk')}"/>`));

/** A pear-shaped dome of a Kyiv church, standing on y = 0. */
const dome = (w: number) =>
  `<rect x="${-w * 0.62}" y="${-w * 0.7}" width="${w * 1.24}" height="${w * 0.9}" fill="${c('milk')}" ${ink(1.4)}/><path d="M0 ${-w * 0.68}V${-w * 0.1}" ${ink(1.6)}/>`
  + `<path d="M${-w * 0.7} ${-w * 0.7}C${-w * 1.25} ${-w * 1.5} ${-w * 0.35} ${-w * 1.75} ${-w * 0.2} ${-w * 2.2}H${w * 0.2}C${w * 0.35} ${-w * 1.75} ${w * 1.25} ${-w * 1.5} ${w * 0.7} ${-w * 0.7}Z" fill="${c('gold')}" ${ink(1.4)}/>`
  + `<path d="M${-w * 0.2} ${-w * 2.2}Q${-w * 0.42} ${-w * 2.6} 0 ${-w * 2.85}Q${w * 0.42} ${-w * 2.6} ${w * 0.2} ${-w * 2.2}Z" fill="${c('gold')}" ${ink(1.2)}/><path d="M0 ${-w * 2.85}V${-w * 3.55}M${-w * 0.2} ${-w * 3.25}H${w * 0.2}" ${ink(1.5)}/>`;
const church = `<path d="M-72 62V8H72V62Z" fill="${c('milk')}" ${ink(1.6)}/><path d="M-26 62V-14H26V62Z" fill="${c('milk')}" ${ink(1.6)}/>`
  + `<g fill="${c('window')}" ${ink(1.2)}><path d="M-6 14V-1Q0 -9 6 -1V14ZM-54 42V25Q-48 17 -42 25V42ZM42 42V25Q48 17 54 25V42Z"/></g>`
  + at(-56, 8, dome(12)) + at(56, 8, dome(12)) + at(-29, 4, dome(13)) + at(29, 4, dome(13)) + at(0, -14, dome(19));

/** A flowering chestnut, the tree of Kyiv: round crown, white candles, trunk down to y = 0. */
const chestnut = (candles: [number, number][]) =>
  `<path d="M-5 0Q-2 -24 -4 -46H5Q3 -24 7 0Z" fill="${c('bark')}" ${ink(1.6)}/>`
  + `<path d="M-40 -52Q-52 -74 -34 -88Q-32 -112 -8 -112Q14 -124 28 -104Q50 -98 44 -74Q52 -50 26 -46Q4 -34 -14 -44Q-32 -38 -40 -52Z" fill="${c('leaf')}" ${ink(1.8)}/>`
  + candles.map(([x, y]) => `<path d="M${x} ${y - 13}L${x + 5} ${y}H${x - 5}Z" fill="${c('milk')}"/><circle cx="${x}" cy="${y - 5}" r="1.4" fill="${c('red')}"/>`).join('');
const candles: [number, number][] = [[-26, -78], [-8, -94], [14, -96], [30, -78], [4, -72], [-16, -58], [22, -56]];

const board = (x: number, y: number, width: number, word: string, fill: string, size: number) =>
  `<rect x="${x}" y="${y}" width="${width}" height="32" rx="3" fill="${fill}" ${ink(2.2)}/><rect x="${x + 4}" y="${y + 4}" width="${width - 8}" height="24" rx="1.5" fill="none" stroke="${c('gold')}" stroke-width="1.2"/>`
  + `<text x="${x + width / 2}" y="${y + 16 + size * 0.36}" text-anchor="middle" font-family="Arial, 'Noto Sans', sans-serif" font-size="${size}" font-weight="700" letter-spacing="1.6" fill="#fff3d6">${word}</text>`;
const awning = (x: number, y: number, stripes: number, fill: string) =>
  each(stripes, (i) => `<path d="M${x + i * 17} ${y}h17v14q-8.5 11 -17 0z" fill="${i % 2 ? c('milk') : fill}" ${ink(1.4)}/>`);
const window = (x: number, y: number) =>
  `<path d="M${x} ${y + 42}V${y + 10}Q${x + 14} ${y - 6} ${x + 28} ${y + 10}V${y + 42}Z" fill="${c('window')}" ${ink(1.8)}/><path d="M${x + 14} ${y + 2}V${y + 42}M${x} ${y + 20}H${x + 28}" stroke="${c('milk')}" stroke-width="2"/><path d="M${x - 4} ${y + 44}H${x + 32}" stroke="${c('red')}" stroke-width="4"/>`;
const flowers = (x: number, y: number, count: number) =>
  `<g>${each(count, (i) => `<path d="M${x + i * 9} ${y}v-7" stroke="${c('green')}" stroke-width="2"/><path d="M${x + i * 9 - 3.5} ${y - 12}l3.5 3l3.5 -3v6q-3.5 4 -7 0z" fill="${i % 2 ? c('gold') : c('red')}"/>`)}</g>`
  + `<rect x="${x - 6}" y="${y - 1}" width="${count * 9 + 3}" height="8" fill="${c('bark')}" ${ink(1.2)}/>`;

interface Look { coat: string; accent: string; hair: string; skirt?: boolean }
/** A person about 112 units tall, standing on y = 0, who waves with the hand on the right. */
const person = ({ coat, accent, hair, skirt }: Look) => {
  const skin = '#efc39b';
  const legs = `<path d="M-6 -4V-34M7 -4V-34" stroke="${skirt ? c('line') : c('indigo')}" stroke-width="8.5" stroke-linecap="round"/><path d="M-12 0q0 -5 6 -5h5v5zM2 0q0 -5 6 -5h6v5z" fill="${c('line')}"/>`;
  const body = skirt
    ? `<path d="M-13 -78Q0 -85 13 -78L22 -28Q0 -21 -22 -28Z" fill="${coat}" ${ink(1.6)}/><path d="M-20.5 -35Q0 -28 20.5 -35" fill="none" stroke="${accent}" stroke-width="3.4" stroke-dasharray="3.4 2.4"/>`
    : `<path d="M-14 -78Q0 -85 14 -78L16 -33Q0 -29 -16 -33Z" fill="${coat}" ${ink(1.6)}/>`;
  // Embroidery down the front, as on a Ukrainian shirt.
  const front = `<path d="M0 -79V-52" stroke="${c('milk')}" stroke-width="9"/><path d="M0 -77l3 4l-3 4l-3 -4zM0 -68l3 4l-3 4l-3 -4zM0 -59l3 4l-3 4l-3 -4z" fill="${c('red')}"/>`;
  const low = `<path d="M-13 -73Q-22 -60 -19 -45" fill="none" ${ink(10.5)}/><path d="M-13 -73Q-22 -60 -19 -45" fill="none" stroke="${coat}" stroke-width="7.6" stroke-linecap="round"/><circle cx="-18.6" cy="-41" r="4" fill="${skin}"/>`;
  const high = `<path d="M31 -99l-4 -8M33 -100v-9M35.500 -99l4 -7.500" stroke="${skin}" stroke-width="2.6" stroke-linecap="round"/><circle cx="33" cy="-97" r="4.6" fill="${skin}"/><path d="M12 -74Q27 -70 32 -91" fill="none" ${ink(10.5)}/><path d="M12 -74Q27 -70 32 -91" fill="none" stroke="${coat}" stroke-width="7.6" stroke-linecap="round"/>`;
  const back = skirt ? `<path d="M-13 -99Q-14 -114 0 -114Q14 -114 13 -99L15 -78Q9 -74 6 -80H-7Q-10 -74 -15 -78Z" fill="${hair}"/>` : '';
  const face = `<path d="M-4 -84V-90H4V-84Q0 -81 -4 -84Z" fill="${skin}"/><ellipse cy="-98" rx="10.6" ry="11.6" fill="${skin}"/><circle cx="-2" cy="-99" r="1.3" fill="#172e2c"/><circle cx="6" cy="-99" r="1.3" fill="#172e2c"/><path d="M-1 -93.500Q2.500 -90 6 -93.500" fill="none" stroke="#8d3a22" stroke-width="1.5" stroke-linecap="round"/><circle cx="-5" cy="-95.500" r="1.900" fill="#dd8d6c" opacity=".7"/>`;
  const top = skirt
    ? `<path d="M-11 -96Q-13 -112 1 -112Q13 -112 11 -98Q9 -106 1 -107Q-7 -105 -11 -96Z" fill="${hair}"/>`
    : `<path d="M-11 -97Q-13 -112 0 -112Q14 -113 11 -98Q8 -104 4 -104Q-6 -103 -7 -100Q-9 -100 -11 -97Z" fill="${hair}"/>`;
  return legs + back + low + body + front + high + face + top;
};
const olena = person({ coat: c('red'), accent: c('gold'), hair: '#7a4a21', skirt: true });
const andrii = person({ coat: c('green'), accent: c('gold'), hair: '#33241c' });

const metro = `<path d="M0 0V-74" ${ink(8)}/><path d="M0 0V-74" stroke="${c('stone')}" stroke-width="4.500"/><rect x="-11" y="-80" width="22" height="11" fill="${c('stone')}" ${ink(1.5)}/>`
  + `<path d="M-23 -82L-11 -118L0 -96L11 -118L23 -82H12L8.500 -96L0 -80L-8.500 -96L-12 -82Z" fill="${c('metro')}" ${ink(1.8)}/>`;

export const street: DrawnScene = {
  width: 600,
  height: 400,
  alt: 'A street in Kyiv with a restaurant, a café and a metro sign. Two people wave to each other.',
  svg: [
    `<rect width="600" height="400" fill="${c('sky')}"/>`, stars([[250, 60, 7], [338, 52, 5], [390, 24, 6], [548, 60, 7], [222, 116, 5], [290, 26, 4], [520, 28, 4], [396, 132, 5]]), sun(446, 82, 36),
    cloud(212, 92, 0.72), cloud(470, 124, 0.86),
    `<path d="M190 252L232 214L262 230L300 206L352 226L396 198L450 236V340H190Z" fill="${c('far')}"/>`, at(310, 218, church, 0.98),
    `<path d="M170 284Q250 250 330 268Q400 252 470 280V340H170Z" fill="${c('hill')}"/><path d="M170 312Q262 276 340 300Q404 284 470 306V340H170Z" fill="${c('deep')}"/>`,
    at(232, 338, chestnut(candles), 0.92), at(404, 338, chestnut(candles), 0.7),
    // The restaurant
    `<rect x="-6" y="106" width="206" height="232" fill="${c('wall')}" ${ink(2.2)}/><path d="M-6 98H208V110H-6Z" fill="${c('roof')}" ${ink(2)}/>`, each(17, (i) => `<rect x="${i * 12.6}" y="112" width="6" height="6" fill="${c('roof')}"/>`),
    branch, window(20, 132), window(82, 132), window(144, 132), board(12, 192, 176, 'РЕСТОРАН', c('green'), 21), awning(6, 229, 11, c('red')),
    `<rect x="78" y="258" width="44" height="80" fill="${c('bark')}" ${ink(2)}/><path d="M85 300V274Q100 260 115 274V300Z" fill="${c('window')}" ${ink(1.5)}/><circle cx="116" cy="312" r="2.600" fill="${c('gold')}"/>`,
    `<rect x="16" y="262" width="48" height="50" fill="${c('window')}" ${ink(2)}/><rect x="136" y="262" width="48" height="50" fill="${c('window')}" ${ink(2)}/><path d="M40 262V312M160 262V312" stroke="${c('milk')}" stroke-width="2"/>`, flowers(20, 318, 5), flowers(140, 318, 5),
    // The café next door
    `<path d="M430 172L516 122L606 172V338H430Z" fill="${c('plaster')}" ${ink(2.2)}/><path d="M420 178L516 118L612 178" fill="none" ${ink(11)}/><path d="M420 178L516 118L612 178" fill="none" stroke="${c('roof')}" stroke-width="7"/>`,
    `<circle cx="516" cy="166" r="13" fill="${c('window')}" ${ink(1.8)}/><path d="M516 153V179M503 166H529" stroke="${c('milk')}" stroke-width="2"/>`, board(456, 192, 120, 'КАВА', c('brown'), 22), awning(439, 229, 10, c('green')),
    `<rect x="446" y="260" width="74" height="54" fill="${c('window')}" ${ink(2)}/><path d="M466 276H494V288Q494 303 480 303T466 288Z" fill="${c('milk')}" ${ink(1.6)}/><path d="M494 279q9 0 8 6t-10 6M474 271q-4 -4 0 -8M486 271q-4 -4 0 -8" fill="none" ${ink(1.8)}/>`, flowers(450, 320, 8),
    `<rect x="538" y="258" width="42" height="80" fill="${c('bark')}" ${ink(2)}/><rect x="545" y="266" width="28" height="36" fill="${c('window')}" ${ink(1.5)}/><circle cx="545" cy="314" r="2.600" fill="${c('gold')}"/>`,
    // The pavement, the metro sign and the two people
    `<path d="M0 336H600V362H0Z" fill="${c('ground')}"/><path d="M0 336H600" ${ink(2)}/><path d="M30 348h26M90 344h18M150 350h30M392 349h24M470 345h20M540 350h28" stroke="${c('line')}" stroke-width="1.600" opacity=".35"/>`,
    at(403, 340, metro, 1.02), at(252, 352, olena, 1.06), at(352, 353, andrii, 1.08, true),
    border(600, 360),
  ].join(''),
};

/** Two clay bird whistles, one calls and the other answers. After Yurii Iliuk, Kosiv, 1995 · Ivan Honchar Museum KN-7716. */
export const birds: PrintScene = {
  day: { src: birdsDay, alt: 'Two flowered clay bird whistles face each other on a cherry branch in the sun. One of them is calling.' },
  night: { src: birdsNight, alt: 'Two flowered clay bird whistles face each other on a cherry branch under a crescent moon. One of them has closed its eye.' },
};
/** A ram-shaped planter and schoolbooks. After a vessel from Pistyn, first half of the 20th century · KN-2441. */
export const shelf: PrintScene = {
  day: { src: shelfDay, alt: 'A flowered ceramic ram holds three red tulips beside a stack of books and two blue notebooks.' },
  night: { src: shelfNight, alt: 'Moonlight falls on two blue notebooks, a stack of books and a flowered ceramic ram with three red tulips.' },
};
/** A reader and a ginger cat. The sleeve follows a shirt from Berezna, early 20th century · KN-12496. */
export const reader: PrintScene = {
  day: { src: readerDay, alt: 'A woman in an embroidered shirt reads a green book. A ginger cat rests a paw on the cover and peers over it.' },
  night: { src: readerNight, alt: 'A woman in an embroidered shirt reads a blue book at night. The ginger cat has fallen asleep with a paw on the cover.' },
};
