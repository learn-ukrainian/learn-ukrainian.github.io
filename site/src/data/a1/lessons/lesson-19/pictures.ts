import type { DrawnScene } from '../../../../trail-post/lesson/lesson';

// The two prints and portraits from lesson 18, 6654b51ee9322169722c972efe2f64294e33140d.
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

type Parent = 'petro' | 'olha' | 'both';
type Child = 'son' | 'daughter' | 'both';
const choose = (which: Parent | Child) => which === 'both' ? [168, 432]
  : [which === 'petro' || which === 'son' ? 168 : 432];
const marker = (x: number) => at(x, 201, path('M0 -30L34 2H13V24H-13V2H-34Z', gold, 6));
const ring = (x: number) => at(x, x === 168 ? 325 : 341,
  [ink, paper].map((stroke, i) => `<circle r="97" fill="none" stroke="${stroke}" stroke-width="${i ? 7 : 14}"/>`).join(''));

export function view(parent: Parent, child: Child): DrawnScene {
  const who = { petro: 'Petro on the left', olha: 'Olha on the right', both: 'both parents, Petro on the left and Olha on the right' };
  const target = { son: 'the boy on the left', daughter: 'the girl on the right', both: 'both children, the boy on the left and the girl on the right' };
  return {
    width: 600, height: 476,
    alt: `Above, arrows point to ${who[parent]}. Below, circles mark ${target[child]}.`,
    svg: cousins + choose(parent).map(marker).join('') + choose(child).map(ring).join(''),
  };
}

const desk = card(3, 3, 794, 514, 'var(--art-deep)') + card(23, 24, 754, 401, '#803b29')
  + [35, 405].map(x => card(x, 35, 360, 373, 'var(--art-wall)')
    + card(x + 27, 316, 306, 66, paper, ink, 2)
    + path(`M${x+24} 342l28 -28m${278} 43l-28 28`, 'none', 7)).join('')
  + [77, 146, 215, 284, 353].map(y => path(`M380 ${y}q20 -14 40 0`, 'none', 9)
    + `<path d="M380 ${y}q20 -14 40 0" fill="none" stroke="${gold}" stroke-width="4"/>`).join('')
  + at(52, 86, album(true), .54) + at(424, 49, cousins, .54);

function slip(x: number, tilt: number, writing: string) {
  return `<g transform="translate(${x} 427) rotate(${tilt} 169 34)">`
    + card(0, 0, 338, 68, paper) + writing + '</g>';
}
const backs = path('M23 27q24 -19 40 0t45 0t47 0m18 0q20 -18 44 0t60 0M50 46q22 -16 46 0t57 0', 'none', 4);
export const cover: DrawnScene = {
  width: 800, height: 520, svg: desk + slip(43, 3, backs) + slip(419, -4, backs),
  alt: 'An open album. Andrii, Sofiia and Iryna are on the left. A couple with two older children are on the right. Two strips lie loose below the empty slots.',
};
const stamp = (x: number) => at(x, 34, dot(0, 0, 14, pine) + flower(0, 0), 2);
export const spread: DrawnScene = {
  width: 800, height: 520, svg: desk + slip(43, 2, stamp(169)) + slip(419, -3, stamp(129) + stamp(209)),
  alt: 'Two empty slots. The strip with one flower belongs under the photo with one child. The strip with two flowers belongs under the photo with two children.',
};
