import { HANDWRITING_SLANT, layoutHandwriting } from '../../../../components/letterStrokes';
import type { DrawnScene, LessonPicture } from '../../../../trail-post/lesson/lesson';
import { europe, kyiv, lviv, west } from './shapes';

// A scene takes its colours from the page, by day and by night. A picture stands alone and keeps the day colours.
const day = {
  ink: '#472a23', milk: '#fff1cf', sky: '#85ccca', stone: '#f9e3ae', red: '#bd4021', gold: '#efab32', green: '#176353',
  indigo: '#2265a2', leaf: '#387a62', plaster: '#dc842c', wall: '#f7dda4', roof: '#9b4b28', window: '#29766b', ground: '#f9e3ae',
};
type Colour = keyof typeof day;
const c = (name: Colour) => `var(--art-${name})`;
const ink = c('ink');
const outline = `stroke="${ink}" stroke-linejoin="round" stroke-linecap="round"`;
const path = (d: string, fill = 'none', width = 4) => `<path d="${d}" fill="${fill}" ${outline} stroke-width="${width}"/>`;
const box = (x: number, y: number, w: number, h: number, fill: string, r = 4, width = 4) =>
  `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${fill}" ${outline} stroke-width="${width}"/>`;
const dot = (x: number, y: number, r: number, fill = ink, width = 0) =>
  `<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}" ${width ? `${outline} stroke-width="${width}"` : ''}/>`;
const at = (x: number, y: number, body: string, scale = 1, turn = 0) =>
  `<g transform="translate(${x} ${y}) rotate(${turn}) scale(${scale})">${body}</g>`;
const label = (x: number, y: number, text: string, size = 24, fill = ink, more = '') =>
  `<text x="${x}" y="${y}" fill="${fill}" font-family="system-ui,sans-serif" font-weight="800" text-anchor="middle" font-size="${size}" lang="uk" ${more}>${text}</text>`;
/** A name on the map has a pale edge, so that borders under it do not disturb the letters. */
const name = (x: number, y: number, text: string, size = 24) =>
  label(x, y, text, size, '#472a23', 'stroke="#fff1cf" stroke-width="5" stroke-linejoin="round" paint-order="stroke"');

function picture(body: string, alt: string, width = 300, height = 180): LessonPicture {
  const drawn = body.replace(/var\(--art-(\w+)\)/g, (_, colour: Colour) => day[colour]);
  return {
    alt, src: 'data:image/svg+xml,' + encodeURIComponent(
      `<svg xmlns="http://www.w3.org/2000/svg" width="${width * 2}" height="${height * 2}" viewBox="0 0 ${width} ${height}">${drawn}</svg>`),
  };
}

// The two pins differ in shape, so nobody needs to see their colours. Both stand on the point 0, 0.
const flag = path('M0 0V-58', 'none', 5) + path('M2 -58H40L30 -45L40 -32H2Z', c('red')) + dot(0, 0, 4);
const round = path('M0 0V-32', 'none', 5) + dot(0, -40, 13, c('indigo'), 4) + dot(0, 0, 4);
const pin = (kind: 'flag' | 'round', x: number, y: number, scale = 1) => at(x, y, kind === 'flag' ? flag : round, scale);

type Country = 'canada' | 'america' | 'ukraine' | 'poland' | 'germany' | 'france' | 'england';
const colours: Record<Country, Colour> = {
  canada: 'leaf', america: 'indigo', ukraine: 'gold', poland: 'plaster', germany: 'roof', france: 'indigo', england: 'red',
};
const outlines: Record<Country, string> = { ...west, ...europe };
/** One country, scaled to fill a frame; with the way from the map to the frame, for its cities. */
function alone(country: Country, x: number, y: number, width: number, height: number) {
  const numbers = outlines[country].match(/-?\d+/g)!.map(Number);
  const [xs, ys] = [0, 1].map((side) => numbers.filter((_, i) => i % 2 === side));
  const [left, top] = [Math.min(...xs), Math.min(...ys)];
  const [wide, high] = [Math.max(...xs) - left, Math.max(...ys) - top];
  const scale = Math.min(width / wide, height / high);
  const go = (px: number, py: number) => [
    Math.round(x + (width - wide * scale) / 2 + (px - left) * scale), Math.round(y + (height - high * scale) / 2 + (py - top) * scale),
  ] as const;
  const [ox, oy] = go(0, 0);
  return { go, body: at(ox, oy, path(outlines[country], c(colours[country]), 2.5 / scale), Number(scale.toFixed(3))) };
}

const land = (shape: string, fill: string) => path(shape, fill, 1.6);
const window = (id: string, x: number, y: number, w: number, h: number, body: string) =>
  `<clipPath id="${id}"><rect x="${x}" y="${y}" width="${w}" height="${h}" rx="6"/></clipPath><g clip-path="url(#${id})">${body}</g>`
  + `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="6" fill="none" ${outline} stroke-width="4"/>`;
const sea = (w: number, h: number) => `<rect width="${w}" height="${h}" fill="${c('sky')}"/>`;
const america = sea(600, 400) + at(0, 0, land(west.rest, c('stone')) + land(west.america, c('stone')) + land(west.canada, c('leaf')), .96);
const middle = sea(600, 400) + at(-238, 6, land(europe.rest, c('stone')) + [europe.england, europe.france, europe.germany, europe.poland]
  .map((shape) => land(shape, c('stone'))).join('') + land(europe.ukraine, c('gold')), .96);
const [kx, ky] = [kyiv[0] * .96 - 238, kyiv[1] * .96 + 6];

export const twoPins: DrawnScene = {
  width: 600, height: 290,
  alt: 'Two maps side by side. On the left a flag pin stands in Canada. On the right a flag pin stands in Ukraine, and two round pins stand together in Kyiv.',
  svg: window('l11-west', 4, 4, 262, 282, at(-8, 6, america)) + window('l11-ukraine', 276, 4, 320, 282, at(276, 4, middle))
    + pin('flag', 98, 150) + name(150, 176, 'Канада') + pin('flag', 276 + kx + 58, 4 + ky + 30)
    + pin('round', 276 + kx - 6, 4 + ky, .9) + pin('round', 276 + kx + 17, 4 + ky + 5, .9)
    + name(276 + kx - 8, 4 + ky + 32, 'Київ', 22) + name(276 + kx + 2, 4 + ky + 62, 'Україна'),
};

/** A visitor’s card: Canada and Ukraine with the visitor’s two pins. The arrow shows which pin the question means. */
export function visitor(from: 'canada' | 'ukraine', home: 'canada' | 'ukraine', asked: 'flag' | 'round', alt: string) {
  const places = { canada: alone('canada', 14, 34, 122, 132), ukraine: alone('ukraine', 160, 56, 128, 100) };
  const [cx, cy] = places.ukraine.go(...kyiv);
  const spots = {
    flag: from === 'canada' ? [48, 112] : [236, 128], round: home === 'canada' ? [98, 138] : [cx, cy],
  };
  const [x, y] = spots[asked];
  const arrow = asked === 'flag' ? at(x + 19, y - 74, path('M-9 -14H9V-2H17L0 12L-17 -2H-9Z', c('milk'), 3)) : at(x, y - 68, path('M-9 -14H9V-2H17L0 12L-17 -2H-9Z', c('milk'), 3));
  return picture(sea(300, 180) + places.canada.body + places.ukraine.body
    + pin('flag', spots.flag[0], spots.flag[1]) + pin('round', spots.round[0], spots.round[1]) + arrow, alt);
}

/** The four map cards on the desk, each with its name. */
const card = (country: Country, x: number, y: number, text: string) =>
  window(`l11-${country}`, x, y, 286, 188, at(x, y, sea(286, 188)) + alone(country, x + 20, y + 12, 246, 128).body)
  + name(x + 143, y + 174, text, 30);
export const mapCards: DrawnScene = {
  width: 600, height: 400,
  alt: 'Four cards, each with the outline of one country. They are Canada, Poland, England and France with Corsica.',
  svg: `<rect width="600" height="400" rx="6" fill="${c('stone')}"/>` + card('canada', 8, 8, 'Канада') + card('poland', 306, 8, 'Польща')
    + card('england', 8, 204, 'Англія') + card('france', 306, 204, 'Франція'),
};

const ukraineBig = alone('ukraine', 14, 24, 572, 300);
const [bx, by] = ukraineBig.go(...kyiv);
const [wx, wy] = ukraineBig.go(...lviv);
export const cities: DrawnScene = {
  width: 600, height: 350,
  alt: 'The map of Ukraine. Kyiv has its name and two round pins. In the west a flag pin stands on a city without a name.',
  svg: `<rect width="600" height="350" rx="6" fill="${c('stone')}"/>` + ukraineBig.body
    + dot(wx, wy, 8, c('milk'), 4) + pin('flag', wx, wy, 1.15) + label(wx + 24, wy + 32, '?', 34)
    + dot(bx, by, 8, c('milk'), 4) + pin('round', bx - 8, by, 1.1) + pin('round', bx + 20, by + 4, 1.1) + name(bx + 4, by + 40, 'Київ', 32),
};

// The way in: two shopfronts, then the doors of the course.
const sign = (x: number, y: number, w: number, text: string, fill: string, colour = '#fff1cf', size = 25) =>
  box(x, y, w, 42, fill) + label(x + w / 2, y + 30, text, size, colour);
const front = (x: number, fill: string, text: string, plate: string, inside: string) =>
  box(x, 46, 250, 176, c('wall')) + box(x - 6, 30, 262, 22, c('roof')) + box(x + 18, 70, 96, 82, inside)
  + path(`M${x + 66} 70V152`) + box(x + 134, 66, 98, 156, fill) + box(x + 146, 78, 74, 60, inside)
  + path(`M${x + 146} 160L${x + 183} 138L${x + 220} 160`, 'none', 3) + sign(x + 105, 158, 156, text, plate, '#fff1cf', 20) + dot(x + 144, 212, 5, c('gold'), 2);
const door = (x: number, y: number, body: string) => box(x, y, 118, 128, c('green')) + box(x + 12, y + 12, 94, 58, c('milk')) + at(x + 59, y + 41, body)
  + dot(x + 102, y + 88, 6, c('gold'), 2);
const wayIn = path('M-34 0H18M4 -16L22 0L4 16', 'none', 7) + path('M34 -20V20', 'none', 7);
const wayOut = path('M-34 -20V20M-22 0H30M14 -16L32 0L14 16', 'none', 7);
const person = (skirt: boolean) => dot(0, -18, 7) + path(skirt ? 'M0 -8L-11 12H11ZM-4 12V22M4 12V22' : 'M-8 -7H8V8H-8ZM-4 8V22M4 8V22', ink, 3);
export const street: DrawnScene = {
  width: 600, height: 440,
  alt: 'At the top, the café door says ЗАЧИНЕНО and the course door says ВІДЧИНЕНО. A clock shows nine. Below are three doors marked ВХІД, ВИХІД and ТУАЛЕТ.',
  svg: `<rect width="600" height="440" rx="6" fill="${c('sky')}"/>` + `<rect y="222" width="600" height="218" fill="${c('ground')}"/>`
    + front(22, c('red'), 'ЗАЧИНЕНО', c('red'), '#472a23') + front(326, c('green'), 'ВІДЧИНЕНО', c('green'), c('gold'))
    + dot(300, 34, 25, c('milk'), 4) + path('M300 34V18M300 34H286', 'none', 4)
    + sign(40, 246, 140, 'ВХІД', c('indigo')) + door(51, 298, wayIn) + sign(230, 246, 140, 'ВИХІД', c('indigo')) + door(241, 298, wayOut)
    + sign(420, 246, 140, 'ТУАЛЕТ', c('indigo')) + door(431, 298, at(-20, 0, person(true)) + at(20, 0, person(false))),
};

/** Nina’s badge from the last meeting. */
export const badge = picture(
  `<rect width="300" height="180" fill="${c('stone')}"/>` + path('M120 -4L146 30M180 -4L154 30', 'none', 8) + box(24, 28, 252, 138, c('milk'), 12)
  + box(134, 20, 32, 18, c('gold')) + box(24, 28, 252, 14, c('red'), 6) + label(150, 66, 'ПРІЗВИЩЕ', 15) + label(150, 100, 'Коваленко', 32)
  + path('M52 112H248', 'none', 2) + label(150, 148, 'Ніна', 28),
  'A badge with the printed word for surname. Under it stands Nina’s surname, Kovalenko, with her first name below.');

// Three shops in one street. Size and flowers make them differ, and only the shop with the flowers shows pins in its window.
const shop = path('M-70 0V-74H70V0Z', c('wall')) + path('M-78 -74H78V-98H-78Z', c('red')) + box(-58, -58, 66, 40, c('window')) + box(22, -62, 34, 62, c('green'));
const flower = (x: number, y: number, colour: Colour) => [0, 72, 144, 216, 288].map((turn) => at(x, y, dot(0, -6, 5, c(colour)), 1, turn)).join('') + dot(x, y, 4, c('plaster'));
const passer = dot(0, -40, 8, c('plaster'), 3) + path('M-10 0V-22Q0 -34 10 -22V0Z', c('indigo'), 3);
export const shops: DrawnScene = {
  width: 600, height: 270,
  alt: 'Three shops in a street. The first is very wide. The second is hardly taller than the person beside it. The third has flowers over the door and on both sides, and two pins in its window.',
  svg: `<rect width="600" height="270" rx="6" fill="${c('sky')}"/><path d="M0 196H600V270H0Z" fill="${c('leaf')}"/>`
    + at(136, 204, box(-116, -100, 232, 100, c('wall')) + box(-122, -128, 244, 34, c('red')) + [-98, -38, 22]
      .map((x) => box(x, -80, 46, 48, c('window'))).join('') + box(78, -74, 30, 74, c('green')))
    + at(318, 204, shop, .52) + at(378, 208, passer)
    + at(492, 204, shop + pin('flag', -40, -22, .5) + pin('round', -12, -22, .6), 1.08)
    + [420, 444, 468, 492, 516, 540, 564].map((x, i) => flower(x, 108 + (i % 2) * 7, i % 2 ? 'gold' : 'milk')).join('')
    + [404, 580].map((x, i) => path(`M${x} 206V184`, 'none', 3) + flower(x, 180, i % 2 ? 'red' : 'gold')).join('')
    + name(136, 246, 'великий', 28) + name(318, 246, 'маленький', 28) + name(492, 246, 'гарний', 28),
};

// The city in joined handwriting, with the school's own strokes.
const written = `<g transform="${HANDWRITING_SLANT}" fill="none" stroke="${c('indigo')}" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round">`
  + layoutHandwriting('Київ').strokes.map(({ d, x }) => `<path transform="translate(${x} 0)" d="${d}"/>`).join('') + '</g>';

// The cover: the badge turned over on the map, with one pin of each shape and a pen.
export const cover: DrawnScene = {
  width: 600, height: 400,
  alt: 'A name badge lies face down on a map. On its back is written the word Київ. A flag pin and a round pin stand beside it.',
  svg: sea(600, 400) + at(-270, -120, land(europe.rest, c('stone')) + land(europe.england, c('stone')) + land(europe.france, c('plaster'))
    + land(europe.germany, c('leaf')) + land(europe.poland, c('red')) + land(europe.ukraine, c('gold')), 1.62)
    + path('M186 -8C196 92 250 96 262 150M414 -8C404 92 330 96 318 150', 'none', 13)
    + `<path d="M186 -8C196 92 250 96 262 150M414 -8C404 92 330 96 318 150" fill="none" stroke="${c('red')}" stroke-width="7"/>`
    + at(290, 262, box(-150, -96, 300, 192, c('milk'), 14) + box(-18, -112, 36, 26, c('gold')) + path('M-112 50H112', 'none', 2)
      + at(-104, -66, written, 1.5), 1, -7)
    + pin('flag', 96, 226, 2.1) + pin('round', 512, 226, 2.1)
    + at(478, 322, path('M0 0L18 0V108L9 128L0 108Z', c('indigo')) + path('M0 24H18', 'none', 3), 1, 38),
};
