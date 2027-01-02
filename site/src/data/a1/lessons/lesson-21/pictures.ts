import type { DrawnScene, LessonPicture } from '../../../../trail-post/lesson/lesson';

// Portraits and both prints copied unchanged from lesson 18 (35deb851c20).
// The unit 3 album. Keep the two rows in reading order, including in crops.
// Large print from left to right. Back row Hanna, Ostap, Mariia, Bohdan. Front row Andrii, Olena, Marko.
export const front = ['Hanna', 'Ostap', 'Mariia', 'Bohdan', 'Andrii', 'Olena', 'Marko'] as const;
// Small print from left to right. Andrii, Sofiia (in front), Iryna.
export const small = ['Andrii', 'Sofiia', 'Iryna'] as const;
type Person = typeof front[number] | typeof small[number] | 'Nina';

const ink = '#392224';
const paper = '#fff2ce';
const red = '#b93322';
const gold = '#ffbc42';
const blue = '#285a99';
const pine = '#146052';
const path = (d: string, fill = 'none', w = 3) =>
  `<path d="${d}" fill="${fill}" stroke="${ink}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round"/>`;
const dot = (x: number, y: number, r: number, colour: string) => `<circle cx="${x}" cy="${y}" r="${r}" fill="${colour}"/>`;
const at = (x: number, y: number, body: string, scale = 1) => `<g transform="translate(${x} ${y}) scale(${scale})">${body}</g>`;
const card = (x: number, y: number, w: number, h: number, fill: string, stroke = ink, weight = 3) =>
  `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="7" fill="${fill}" stroke="${stroke}" stroke-width="${weight}"/>`;
const flower = (x: number, y: number) => at(x, y, [-6, 6].map(i => dot(i, 0, 5, paper) + dot(0, i, 5, paper)).join('') + dot(0, 0, 4, gold));
const image = (svg: string, w: number, h: number) =>
  'data:image/svg+xml,' + encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">${svg}</svg>`);

// Each drawing is centred at eye level. Use the same portraits for a speaking tab or a new group.
export const people = {
  Hanna: () => draw('Hanna', pine, '#ece4ca', 'scarf'), Ostap: () => draw('Ostap', blue, '#e1d8c2', 'beard'),
  Mariia: () => draw('Mariia', '#92355c', '#9d4c26', 'curls'), Bohdan: () => draw('Bohdan', '#374467', '#30222a', 'part'),
  Andrii: () => draw('Andrii', pine, '#392524', 'crop'), Olena: () => draw('Olena', red, '#7a4a21', 'long'),
  Marko: () => draw('Marko', gold, '#e7aa4b', 'crop'), Iryna: () => draw('Iryna', '#634893', '#ecbd6c', 'long'),
  Sofiia: () => draw('Sofiia', red, '#bf783b', 'tails'), Nina: () => draw('Nina', blue, '#5b2b22', 'bob'),
};
const portrait = (who: Person) => people[who]();
function draw(who: Person, coat: string, hair: string, cut: string) {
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
  return back + path('M-64 91Q-63 42 -14 37L0 42L14 37Q64 41 64 91Z', coat) + trim
    + path('M-32 -6C-51 -17 -46 15 -32 14C-24 55 25 55 32 14C46 15 51 -17 32 -6Q34 -42 0 -42Q-35 -42 -32 -6Z', skin)
    + path(fringe, hair)
    + [-1, 1].map(s => dot(s*14, 1, 5, iris) + dot(s*14, 1, 2.8, ink) + dot(s*14+1, 0, 1.3, '#fff')
      + path(`M${s*8} -8q${s*6} -4 ${s*13} 0`, 'none', 2.5) + dot(s*23, 12, 5, '#ed9468')).join('')
    + path('M0 4l-3 7h5', 'none', 2)
    + (cut === 'beard' ? path('M-33 9Q-15 24 0 14Q16 24 33 9Q38 57 1 77Q-35 55 -33 9Z', hair) + path('M-14 41L-6 55M13 39L7 58', 'none', 1.8) : '')
    + path('M-10 21Q0 29 10 21', 'none', 2.6)
    + (who === 'Bohdan' ? path('M-16 20Q-11 12 0 15Q12 11 16 20L0 18Z', hair, 1) : '')
    + (who === 'Mariia' ? [-1, 1].map(s => `<circle cx="${15*s}" cy="2" r="11" fill="none" stroke="${ink}" stroke-width="3"/>`).join('') + path('M-4 0H4') : '')
    + (cut === 'tails' ? flower(33, -29) : '');
}

export const head = (who: Person) => image(dot(60, 60, 59, '#acd6c6') + at(60, 56, portrait(who), .94), 120, 120);
function album(second: boolean, targets: readonly Person[] = []) {
  const people = second ? small : front;
  const places = second ? [[122, 161, 1.52], [297, 227, 1.06], [465, 161, 1.52]]
    : [[91, 83, 1], [230, 83, 1], [369, 83, 1], [508, 83, 1], [133, 238, 1.23], [300, 240, 1.2], [459, 259, .98]];
  return card(4, 4, 592, 368, paper) + card(17, 17, 566, 342, '#a9dbd1')
    + dot(302, 81, 49, '#ffe19c') + path('M19 150Q141 82 310 160Q460 95 581 160V356H19Z', '#67935d', 0)
    + people.map((p, i) => {
      const [x, y, scale] = places[i];
      return at(x, y, portrait(p), scale);
    }).join('')
    + people.map((p, i) => {
      const [x, y, scale] = places[i];
      return targets.includes(p) ? at(x, y,
        [ink, '#fff84d'].map((stroke, j) => `<circle r="58" fill="none" stroke="${stroke}" stroke-width="${j ? 6 : 12}"/>`).join(''), scale) : '';
    }).join('');
}
export const print = (second = false): DrawnScene => ({
  width: 600, height: 376, svg: album(second),
  alt: second ? 'Andrii in green, Iryna in purple and little Sofiia with a flower in her hair between them.'
    : 'Back row from left, Hanna in a headscarf, Ostap with a long beard, Mariia in glasses and Bohdan in a tie. In front, Andrii in green, Olena in red and Marko in a striped top.',
});

/** The ages of the course family, from the source pack of unit 3. */
export const ages = { Marko: 11, Olena: 18, Andrii: 25, Mariia: 48, Bohdan: 50 } as const;

// The full and the empty square of the tray in lesson 13.
const square = (full: boolean) => full
  ? '<rect width="48" height="52" rx="9" fill="#176353" stroke="#472a23" stroke-width="2.6"/>'
    + '<circle cx="24" cy="17" r="9" fill="#fff4d9"/><path d="M8 44Q9 28 24 28Q39 28 40 44Z" fill="#fff4d9"/>'
  : '<rect width="48" height="52" rx="9" fill="#e1d2b5" stroke="#472a23"/>';
const words = ['no', 'one', 'two', 'three'];
/** Full trays of ten, then a tray for the rest. The text says what is drawn; the caption gives the number. */
export function trays(count: number, caption: string): LessonPicture {
  const full = Math.floor(count / 10);
  const rest = count % 10;
  const all = [...Array<number>(full).fill(10), ...(rest ? [rest] : [])];
  const width = 298 * 2;
  const height = all.length > 2 ? 286 : 142;
  return {
    caption,
    alt: `${words[full]} full tray${full > 1 ? 's' : ''} of ten${rest ? ` and ${words[rest]} square${rest > 1 ? 's' : ''} in the next tray` : ''}.`
      .replace(/^./, letter => letter.toUpperCase()),
    src: image(all.map((filled, i) => at(2 + i % 2 * 298, 2 + Math.floor(i / 2) * 144,
      card(0, 0, 290, 134, paper) + Array.from({ length: 10 }, (_, n) =>
        at(11 + n % 5 * 55, 12 + Math.floor(n / 5) * 59, square(n < filled))).join(''))).join(''), width, height),
  };
}

const slip = (x: number, y: number, tilt: number, writing: string) =>
  `<g transform="translate(${x} ${y}) rotate(${tilt})">${card(-47, -31, 94, 62, paper)}`
  + `<text y="16" text-anchor="middle" font-family="Georgia, serif" font-size="46" font-weight="700" fill="${ink}">${writing}</text></g>`;

export const cover: DrawnScene = {
  width: 600, height: 400, alt: 'Nina in blue holds up two paper slips, 11 and 12, over the family photo.',
  svg: card(6, 6, 588, 388, 'var(--art-sky)') + dot(470, 92, 58, 'var(--art-glow)')
    + at(300, 118, portrait('Nina'), 1.8)
    + path('M6 262H594V387Q594 394 585 394H15Q6 394 6 385Z', 'var(--art-plaster)')
    + [-1, 1].map(side => `<g transform="translate(${300 + 182 * side} 222) scale(${side} 1)">`
      + path('M-31 66L25 66Q32 104 16 117Q-14 131 -74 112V34Q-50 56 -31 74Z', blue) + '</g>').join('')
    + `<g transform="translate(182 246) scale(.4)">${album(false)}</g>`
    + slip(118, 164, -8, '11') + slip(482, 164, 8, '12')
    + [-1, 1].map(side => `<g transform="translate(${300 + 182 * side} 222) scale(${side} 1)">`
      + path('M-26 74Q-34 30 -20 8Q-14 -6 -2 -5Q12 -4 13 10L20 74Z', '#ffcb97') + path('M-10 -4V-24Q-3 -32 4 -24V-4', '#ffcb97')
      + '</g>').join(''),
};

/** Somebody at the evening class, not in the family. */
export const visitor = image(dot(60, 60, 59, '#ffe19c') + at(60, 56, draw('Nina', '#3f6fa3', '#d2843a', 'long'), .94), 120, 120);

/** A print that nobody can place: two young people beside a car. */
export const mystery: DrawnScene = {
  width: 600, height: 376, alt: 'An unknown young woman with black hair and an unknown young man with ginger hair stand by a yellow car.',
  svg: card(4, 4, 592, 368, paper) + card(17, 17, 566, 342, '#a9dbd1')
    + path('M19 210Q150 150 300 196Q450 150 581 204V356H19Z', '#67935d', 0)
    + path('M19 306H581V356H19Z', '#c9b48c', 0)
    + path('M196 292V236Q198 218 218 214L262 160Q270 150 284 150H384Q398 150 406 162L436 212L532 224Q556 230 556 256V292Q556 302 546 302H206Q196 302 196 292Z', gold, 5)
    + path('M286 164H328V212H248Z M344 164H384Q392 164 396 172L418 212H344Z', '#dff1ee', 4)
    + path('M196 262H556', 'none', 3) + path('M540 240H556V256H540Z', '#fff84d') + path('M196 240H210V256H196Z', red)
    + [276, 476].map(x => dot(x, 302, 33, ink) + dot(x, 302, 16, '#d9d2c0')).join('')
    + at(118, 227, draw('Nina', '#2f6f5e', '#2b2530', 'long'), 1.42)
    + at(262, 220, draw('Andrii', '#7b4b36', '#c0692c', 'part'), 1.5),
};

/** The five slips back in place. The figures are for the check at the end. */
export const placed: LessonPicture = {
  alt: 'Marko 11, Olena 18, Andrii 25, Mariia 48, Bohdan 50.',
  src: image((['Marko', 'Olena', 'Andrii', 'Mariia', 'Bohdan'] as const).map((who, i) =>
    at(78 + i % 3 * 172 + (i > 2 ? 86 : 0), 72 + Math.floor(i / 3) * 196,
      dot(0, 4, 63, '#acd6c6') + at(0, 0, portrait(who), 1) + slip(0, 98, 0, String(ages[who])))).join(''), 500, 400),
};
