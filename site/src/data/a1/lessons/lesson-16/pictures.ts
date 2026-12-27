import type { DrawnScene, LessonPicture } from '../../../../trail-post/lesson/lesson';

// The two readers share the long table. The palette follows the Trail Post day and night prints.
export const cover: DrawnScene = {
  width: 600, height: 384,
  alt: 'Nina raises her hand. Across the table Mariia has stopped with a finger on a line of the open textbook.',
  svg: `
  <path fill="var(--art-wall)" d="M25 343V96Q25 23 98 23H502Q575 23 575 96V343Z"/>
  <g stroke="var(--art-ink)" stroke-width="4" stroke-linecap="round" stroke-linejoin="round">
    <path fill="var(--art-sky)" d="M193 246V121a112 98 0 0 1 224 0v125Z"/>
    <circle cx="353" cy="104" r="32" fill="var(--art-glow)" stroke="none"/>
    <path fill="var(--art-hill)" d="M193 176q62-70 118-24t106-22v116H193Z"/>
    <path fill="none" d="M305 24v210M193 129h224"/>
    <path fill="#67372b" d="M76 217q-47-10-28-63l24-56q12-43 64-37t57 54l-14 68-46 44Z"/>
    <path fill="#ecac77" d="M117 195v-40q-24-24-7-51 26 5 41-21l31 23 1 20 12 16-14 5q-5 32-32 26l1 28Z"/>
    <path fill="none" d="M158 110q5-4 12 0m-9 12v4m9 29 7 1m-56-20q-14-18-17 1t17 11"/>
    <circle cx="115" cy="154" r="7" fill="#efab32"/>
    <path fill="var(--art-indigo)" d="M48 291q5-86 67-109l27 30 14-22 60 41 13 60Z"/>
    <path fill="#ecac77" d="M218 218l12-48q-7-11-8-27l-5-21q2-9 12 3l6 11 2-48q3-13 9-3l1 29 6-37q7-8 9 2l-4 36 8-29q9-8 9 2l-6 34 8-16q10-6 8 4l-10 42-16 21-4 48Z"/>
    <path fill="var(--art-indigo)" d="M107 247l83 17 26-61 47 10-17 84-108 4"/>
    <path fill="#fff1cf" d="M216 203l47 10-4 17-49-11Z"/>
    <path fill="#bd4021" stroke="none" d="M217 212l8-5 5 8-8 5zm20 4 8-5 5 8-8 5z"/>
    <circle cx="526" cy="94" r="35" fill="#472a23"/>
    <path fill="#472a23" d="M406 116q6-60 61-52 57 4 61 84l10 81-103-27Z"/>
    <path fill="#c47f54" d="M445 186l1-17q-27 4-31-23l-11-5 11-16 3-23q37 1 54 28 20-14 17 7-2 12-15 13l4 42-22 33Z"/>
    <path fill="none" d="M423 111l12-2m-5 13v3m-10 26q6 4 14-2"/>
    <circle cx="430" cy="124" r="15" fill="none"/><path d="M445 124l30 6"/>
    <path fill="var(--art-green)" d="M357 291q23-98 87-111l13 27 22-29q80 15 83 117Z"/>
    <path fill="#efab32" d="M430 184l14-4 13 27 22-29 12 5-37 47Z"/>
    <path fill="var(--art-plaster)" d="M36 279h528l26 74H10Z"/>
    <path fill="#fff1cf" d="M264 320l30-54q49-12 94 13 45-25 98-13l30 54q-58-8-124 13-65-21-128-13Z"/>
    <path fill="none" d="M388 279l4 54m-85-50 58 6m-65 9 54 6m58-14 59-7m-55 21 66-9"/>
    <path fill="#c47f54" d="M528 265l-44-13-41 16q-10 11 6 10l21-5-6 9q20 16 42 3l25 5Z"/>
    <path fill="var(--art-green)" d="M500 216l53 44-12 34-39-5 3-37-25-14"/>
    <path fill="#fff1cf" d="M84 310l108-9 16 34-113 6Z"/>
    <path d="M92 310l12 29m11-20 66-6m-62 16 66-6" fill="none"/>
  </g>`,
};

const paper = '#fff1cf';
const ink = '#402920';
const red = '#ad3927';
const blue = '#1b598c';
const green = '#15544a';
const lines = (x: number, y: number, n: number, width: number) => Array.from({ length: n },
  (_, i) => `<path d="M${x} ${y + 13 * i}h${width}"/>`).join('');
const label = (x: number, y: number, value: string) =>
  `<text fill="${ink}" stroke="none" x="${x}" y="${y}" text-anchor="middle" font-family="sans-serif" font-weight="bold" font-size="32">${value}</text>`;
function print(body: string) {
  return `<rect width="320" height="192" rx="18" fill="${paper}"/>
    <g fill="none" stroke="${ink}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round">${body}</g>`;
}
function picture(body: string, alt: string, caption: string): LessonPicture {
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="400" height="240" viewBox="0 0 320 192">${print(body)}</svg>`;
  return { src: 'data:image/svg+xml,' + encodeURIComponent(svg), alt, caption };
}

// One print keeps pairs side by side and the numbered cues in reading order on narrow screens.
function sheet(cells: { body: string; caption: string }[], labelled = true): DrawnScene {
  const height = labelled ? 244 : 208;
  return {
    width: 656, height: Math.ceil(cells.length / 2) * height - 12,
    alt: cells.map(cell => cell.caption).join('. '),
    svg: cells.map(({body, caption}, index) =>
      `<g transform="translate(${(index % 2) * 336} ${Math.floor(index / 2) * height})">${print(body)}
      ${labelled ? label(160, 226, caption) : ''}</g>`).join(''),
  };
}

const pencil = `<g transform="translate(48 109) rotate(-23)">
  <path fill="#efab32" d="M0 0h182l42 14-42 14H0Z"/><path fill="#fad6a0" d="M182 0l42 14-42 14 8-14Z"/>
  <path fill="${ink}" d="M207 9l17 5-17 5Z"/><path fill="${red}" d="M0 0h26v28H0Z"/><path d="M26 14h164"/></g>`;
const pen = `<g transform="translate(44 96) rotate(-17)">
  <path fill="${blue}" d="M0 0h183l44 16-44 16H0Z"/><path fill="#ded9ca" d="M178 0l49 16-49 16Z"/>
  <path fill="#efab32" d="M0-3h85v38H0Z"/><path d="M10 1v-13h56v4"/></g>`;
const book = (colour: string, title: string) => `<rect x="94" y="12" width="130" height="133" rx="7" fill="${colour}"/>
  <path d="M107 12v123m-10 4h124v9H97q-9-5 0-9Z" fill="#fff"/>${title}`;
const exercise = `<rect x="120" y="34" width="90" height="78" fill="${paper}"/>${label(145, 70, '1.')}<path d="M166 61h30m-60 23h21m18 0h21"/> `;
const deskItem = (letter: string, body: string, alt: string) => ({ body: body + label(160, 183, letter), caption: `${letter}. ${alt}` });
export const desk = sheet([
  deskItem('A', pencil, 'A pencil with a sharp point and an eraser'),
  deskItem('B', book(green, `<path fill="#efab32" d="M224 24h18v27h-18m0 9h18v27h-18m0 9h18v27h-18"/>
    <rect x="120" y="45" width="90" height="50" fill="${paper}"/>${label(165, 80, 'А–Я')}`), 'A dictionary with alphabet tabs'),
  deskItem('C', pen, 'A blue ballpoint pen with a clip'),
  deskItem('D', `<rect x="98" y="12" width="124" height="134" fill="white"/><path stroke="${red}" d="M137 14v130"/>
    <g stroke="${blue}" stroke-width="2">${lines(116, 35, 8, 92)}</g>${Array.from({ length: 6 }, (_, i) => `<path d="M88 ${27 + i * 20}h20"/>`).join('')}`, 'A spiral notebook with ruled pages'),
  deskItem('E', book(blue, exercise), 'A textbook with a numbered exercise'),
  deskItem('F', book(red, `<circle cx="165" cy="70" r="38" fill="#efab32"/><path d="M140 69l17 4 8-24 8 24 17-4-25 24Z" fill="${paper}"/>`), 'A book of stories with a star on the cover'),
], false);

const finger = `<path fill="#edac71" d="M117 191l-20-41q0-12 11-7l13 11-1-57q5-13 14 0l3 32q26-9 46 12l-4 50"/>`;
const line = (slow: boolean) => `<rect x="26" y="23" width="268" height="132" rx="6" fill="#fff"/>
  ${slow ? label(97, 82, 'Це') + label(211, 82, 'ручка.') : label(160, 82, 'Це ручка.')}
  ${slow ? `<path d="M132 53v29m12-29v29" stroke="${red}" stroke-width="6"/>` : ''}
  ${lines(55, 118, 2, 200)}${finger}`;
export const follow = picture(line(false), 'A finger follows the first line.', 'Reading a line aloud');
const earArt = `<path fill="#edac71" d="M114 87c-31-94 133-99 94 2-7 19-30 20-31 50-2 49-64 35-54-7Z"/>
  <path d="M135 82c-17-48 59-58 55-13-2 22-28 15-27 45m-26-26q28 10 5 35"/>
  <path stroke="${green}" stroke-width="8" d="M53 62l28 12m-39 19h34m-25 34 32-14"/>`;
export const ear = picture(earArt, 'Sound reaching an ear.', 'Listening');
const pageArt = `<path fill="#fff" d="M39 10h242v172H39Z"/>${label(148, 57, 'Вправа')}${label(239, 57, '1')}
  <circle cx="239" cy="46" r="23" stroke="${red}"/>${lines(69, 92, 5, 176)}`;
export const page = picture(pageArt, 'The number 1 circled beside the heading Вправа.', 'Exercise 1 in Mariia’s textbook');
const hiddenArt = `${pen}<path fill="${green}" d="M26 18h268v148H26Z"/><path stroke="#efab32" d="M40 31h240v122H40Z"/>
  <text x="160" y="123" font-size="86" text-anchor="middle" stroke="none" fill="${paper}">?</text>`;
export const hidden = picture(hiddenArt, 'An object hidden under a green card.', 'Under the card');
export const reveal = picture(pen, 'A blue ballpoint pen with a clip.', 'With the card lifted');

export const pencilCue = picture(pencil, 'A sharp pencil with an eraser.', 'The pencil on the table');
export const readingSpeeds = sheet([
  { body: line(false), caption: 'Reading aloud' },
  { body: line(true), caption: 'With a pause' },
]);
export const prompts = sheet([
  { body: pageArt, caption: '1. The exercise' },
  { body: line(true), caption: '2. A pause' },
  { body: hiddenArt, caption: '3. Under the card' },
  { body: pencil, caption: '4. The pencil' },
]);
export const roles = sheet([
  { body: line(false), caption: 'Reading aloud' },
  { body: earArt, caption: 'Listening' },
]);
