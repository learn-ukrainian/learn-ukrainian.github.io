import type { DrawnScene, LessonPicture } from '../../../../trail-post/lesson/lesson';

// The two prints and the portraits are those of lesson 18 (7f9054916bce) and the cousins those of lesson 19 (PR 14859).
// The unit 3 album. Keep the two rows in reading order, including in crops.
// Large print from left to right. Back row Hanna, Ostap, Mariia, Bohdan. Front row Andrii, Olena, Marko.
const front = ['Hanna', 'Ostap', 'Mariia', 'Bohdan', 'Andrii', 'Olena', 'Marko'] as const;
// Small print from left to right. Andrii, Sofiia (in front), Iryna.
const small = ['Andrii', 'Sofiia', 'Iryna'] as const;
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
const people = {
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
// The other page of the album. All four faces sit on the same vertical axes
// so a finger can move straight down from a parent to a child.
const petro = draw('Bohdan', blue, '#724636', 'crop')
  + path('M-29 -22L-36 0L-35 -19Z M28 -22L35 0L34 -19Z', '#d2c1aa', 1);
const olha = draw('Mariia', pine, '#512a29', 'bob') + path('M-31 -26Q-3 -55 32 -25', 'none', 6)
  + flower(28, -29);
const boy = draw('Andrii', '#913640', '#562c22', 'part')
  + path('M-48 69H48V78H-48Z', gold, 1);
const girl = draw('Olena', '#39778a', '#b76a2a', 'long')
  + path('M-33 -23Q0 -53 34 -22', 'none', 5) + dot(-29, -22, 6, gold);

const cousins = card(4, 4, 592, 468, paper) + card(16, 16, 568, 444, 'var(--art-sky)')
  + dot(300, 112, 62, 'var(--art-glow)')
  + path('M18 248Q131 139 298 215Q434 164 582 243V456H18Z', 'var(--art-hill)', 0)
  + at(168, 105, petro, 1.48) + at(432, 117, olha, 1.35)
  + at(168, 325, boy, 1.39) + at(432, 341, girl, 1.23);

export const family: DrawnScene = {
  width: 600, height: 476, svg: cousins,
  alt: 'Petro and Olha in the back row. Their teenage son is below Petro on the left and their daughter below Olha on the right.',
};

const drawn = (alt: string, height: number, svg: string): DrawnScene => ({ width: 600, height, alt, svg });
export const facing = drawn('Petro and Olha at the top. Below them, their son under Petro and their daughter under Olha.', 476, cousins);
export const print = (...targets: Person[]) => drawn(targets.length
  ? `The big family print. A ring marks ${targets.map(p => p === 'Marko' ? 'Marko, the boy in the striped top on the right' : 'Andrii, in green on the left').join(' and ')}.`
  : 'The big family print. In front, Andrii in green is on the left, Olena in red is in the middle and Marko in a striped top is on the right.', 376, album(false, targets));

/** A whole person. `tall` is the height above the floor at y = 0. The head keeps its size, so a child looks like one. */
function standing(who: 'Andrii' | 'Olena', tall: number, size: number) {
  const coat = who === 'Andrii' ? pine : red;
  const neck = -tall + 92 * size;
  const hip = neck * .56;
  return [-1, 1].map(s => path(`M${s * 11 * size * 2} ${hip}V-7h${s * 17}`, 'none', 21 * size + 5)).join('')
    + (who === 'Olena' ? path(`M${-61 * size} ${neck - 4}L${-70 * size} ${hip + 14}H${70 * size}L${61 * size} ${neck - 4}Z`, coat)
      : path(`M${-61 * size} ${neck - 4}V${hip + 6}H${61 * size}V${neck - 4}Z`, coat))
    + at(0, -tall + 45 * size, portrait(who), size);
}
/** The same doorway in both prints, so its height shows how much the two have grown. */
const doorway = (andrii: string, olena: string) => image(card(3, 3, 394, 314, paper) + card(14, 14, 372, 292, '#a9dbd1')
  + path('M14 262H386V306H14Z', '#d9a066', 0) + card(108, 32, 184, 232, '#8a4b2f') + card(122, 46, 156, 218, '#6d3823')
  + dot(262, 160, 6, gold) + [92, 128, 164, 200, 236].map(y => path(`M300 ${y}h14`)).join('')
  + at(152, 278, andrii) + at(243, 278, olena), 400, 320);
export const children: LessonPicture = {
  src: doorway(standing('Andrii', 128, .62), standing('Olena', 104, .56)),
  alt: 'A little boy in green and a little girl in red. They reach about halfway up the door.',
};
export const grown: LessonPicture = {
  src: doorway(standing('Andrii', 226, .66), standing('Olena', 206, .62)),
  alt: 'A young man in green and a young woman in red. They reach nearly to the top of the same door.',
};

const say = (x: number, y: number, size: number, text: string, weight = 600) =>
  `<text x="${x}" y="${y}" font-family="Arial, 'Noto Sans', sans-serif" font-size="${size}" font-weight="${weight}" fill="${ink}">${text}</text>`;
const tick = (x: number, y: number) => dot(x, y, 15, pine) + `<path d="M${x - 7} ${y}l5 6l10 -12" fill="none" stroke="#fff" stroke-width="4"/>`;
const cross = (x: number, y: number) => `<rect x="${x - 14}" y="${y - 14}" width="28" height="28" fill="${red}"/>`
  + `<path d="M${x - 6} ${y - 6}l12 12m0 -12l-12 12" stroke="#fff" stroke-width="4"/>`;
/** A card with a word for every mark, so nobody has to guess what is missing. */
export function roleCard(name: string, facts: Record<string, boolean>): LessonPicture {
  const rows = Object.entries(facts);
  const height = 78 + rows.length * 42;
  return {
    alt: `${name}. ${rows.map(([what, yes]) => `${what[0].toUpperCase() + what.slice(1)}, ${yes ? 'yes' : 'no'}.`).join(' ')}`,
    src: image(card(3, 3, 294, height - 6, paper) + `<rect x="3" y="3" width="294" height="44" rx="7" fill="${gold}" stroke="${ink}" stroke-width="3"/>`
      + say(20, 33, 22, name, 700) + rows.map(([what, yes], i) => (yes ? tick : cross)(38, 78 + i * 42)
        + say(68, 85 + i * 42, 21, what) + say(232, 85 + i * 42, 21, yes ? 'yes' : 'no', 400)).join(''), 300, height),
  };
}
/** The back of a card shows who the person has. These people are not in Olena's family. */
export const backOf = (label: string, who: ('brother' | 'sister')[]): LessonPicture => ({
  alt: `${label} from behind. ${who.length === 1 ? 'One portrait' : 'Two portraits'}, labelled ${who.join(' and ')}.`,
  src: image(card(3, 3, 294, 174, paper) + say(20, 32, 19, label, 700) + who.map((relation, i) => {
    const x = who.length === 1 ? 150 : 86 + i * 128;
    const face = relation === 'sister' ? stranger.sister : who.length === 1 ? stranger.one : stranger.two;
    return at(x, 88, face, .62) + say(x - 34, 166, 18, relation);
  }).join(''), 300, 180),
});
const stranger = {
  one: draw('Hanna', '#9a5a22', '#c9803a', 'crop'), two: draw('Hanna', '#7a4b8c', '#1f1a1c', 'crop'), sister: draw('Hanna', '#2f7d8a', '#1f1a1c', 'bob'),
};

const loose = (x: number, y: number, turn: number) => `<g transform="translate(${x} ${y}) rotate(${turn})">`
  + card(-34, -24, 68, 48, paper) + card(-27, -17, 54, 34, '#a9dbd1', ink, 1.5) + dot(-9, -2, 7, red) + dot(10, 0, 7, pine) + '</g>';
/** The album page with its four empty places, and the loose prints beside it. */
export const pile = (count: 1 | 9): LessonPicture => ({
  alt: `Four empty places on the album page and ${count === 1 ? 'one loose print' : 'nine loose prints'} beside it.`,
  src: image(card(3, 3, 236, 194, '#803b29') + card(14, 14, 214, 172, paper)
    + [0, 1, 2, 3].map(i => `<rect x="${28 + (i % 2) * 98}" y="${28 + (i >> 1) * 76}" width="88" height="66" fill="none" stroke="${ink}" stroke-width="2.5" stroke-dasharray="7 6"/>`).join('')
    + (count === 1 ? loose(312, 106, -8)
      : Array.from({ length: 9 }, (_, i) => loose(278 + (i % 3) * 34, 46 + Math.floor(i / 3) * 54, [-12, 6, 14, 9, -7, 11, -5, 13, -10][i])).join('')), 400, 200),
});

const metro = (x: number, y: number, s: number) => at(x, y, `<rect x="-62" y="-30" width="124" height="60" rx="6" fill="${blue}" stroke="${ink}" stroke-width="3"/>`
  + `<text x="0" y="12" text-anchor="middle" font-family="Arial, 'Noto Sans', sans-serif" font-size="32" font-weight="700" fill="#fff">МЕТРО</text>`, s);
/** A driver's card with the end of the number taped over. */
export const driverCard: LessonPicture = {
  alt: 'A card with a car, the word ВОДІЙ and a number whose last four digits are taped over.',
  src: image(card(3, 3, 394, 194, paper) + `<path d="M34 128L46 92Q52 78 70 78H124Q138 78 148 92L164 112Q184 114 184 130V148H26V132Z" fill="${gold}" stroke="${ink}" stroke-width="3.5"/>`
    + path('M62 110L68 92H98V110ZM106 92H126L142 110H106Z', '#d5efec') + [62, 146].map(x => dot(x, 148, 16, ink) + dot(x, 148, 6, paper)).join('')
    + say(206, 74, 34, 'ВОДІЙ', 700) + say(206, 112, 22, 'НОМЕР') + say(206, 152, 24, '••• •••')
    + `<g transform="rotate(-2 334 145)"><rect x="290" y="128" width="94" height="32" fill="${red}" stroke="${ink}" stroke-width="2"/></g>`, 400, 200),
};
export const sign: LessonPicture = {
  alt: 'A blue sign with the word МЕТРО over steps that go down.',
  src: image(`<rect width="400" height="200" fill="#223c58"/>` + dot(336, 42, 20, '#ffe19c') + metro(200, 58, 1.35)
    + [0, 1, 2, 3].map(i => `<rect x="${92 + i * 22}" y="${118 + i * 20}" width="${216 - i * 44}" height="20" fill="${['#e7d7b4', '#cbb98f', '#a9966c', '#83734f'][i]}" stroke="${ink}" stroke-width="2.5"/>`).join(''), 400, 200),
};

export const cover = drawn('Nina in blue and Olena in red by the open door with the album between them. In the print, Andrii is at one end of the front row and Marko at the other. Outside is a metro sign.', 400,
  card(6, 6, 588, 388, 'var(--art-wall)') + card(196, 22, 208, 366, 'var(--art-sky)') + dot(362, 60, 18, 'var(--art-glow)')
  + path('M199 214Q290 176 401 210V386H199Z', 'var(--art-hill)') + metro(300, 106, 1)
  + path('M300 136V212', 'none', 7)
  + at(116, 150, portrait('Nina'), 1.62) + at(484, 150, portrait('Olena'), 1.62)
  + path('M118 226H482L500 392H100Z', '#803b29') + at(168, 230, album(false, []), .44)
  + [[112, 312], [470, 312]].map(([x, y]) => `<rect x="${x}" y="${y}" width="40" height="24" rx="12" fill="#ffcb97" stroke="${ink}" stroke-width="3"/>`).join(''));
