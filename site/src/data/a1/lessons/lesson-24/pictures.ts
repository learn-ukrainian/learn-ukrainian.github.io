import type { DrawnScene, LessonPicture } from '../../../../trail-post/lesson/lesson';

// The people come unchanged from lesson 22 (ec933eaf76fe). `parts` only cuts the portraits into layers.
type Person = 'Hanna' | 'Ostap' | 'Mariia' | 'Bohdan' | 'Andrii' | 'Olena' | 'Marko' | 'Iryna' | 'Sofiia' | 'Nina';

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

// Coat, hair colour and cut of each person, as in the album.
export const looks: Record<Person, [coat: string, hair: string, cut: string]> = {
  Hanna: [pine, '#ece4ca', 'scarf'],
  Ostap: [blue, '#e1d8c2', 'beard'],
  Mariia: ['#92355c', '#9d4c26', 'curls'],
  Bohdan: ['#374467', '#30222a', 'part'],
  Andrii: [pine, '#392524', 'crop'],
  Olena: [red, '#7a4a21', 'long'],
  Marko: [gold, '#e7aa4b', 'crop'],
  Iryna: ['#634893', '#ecbd6c', 'long'],
  Sofiia: [red, '#bf783b', 'tails'],
  Nina: [blue, '#5b2b22', 'bob'],
};
const portrait = (who: Person) => draw(who, ...looks[who]);
type Layer = 'back' | 'coat' | 'trim' | 'skin' | 'fringe' | 'eyes' | 'nose' | 'beard' | 'mouth' | 'extras';
const draw = (who: Person, coat: string, hair: string, cut: string) => Object.values(parts(who, coat, hair, cut)).join('');
/** The layers of a portrait from the back to the front. Together they are the album portrait. */
export function parts(who: Person, coat: string, hair: string, cut: string): Record<Layer, string> {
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
  return {
    back, coat: path('M-64 91Q-63 42 -14 37L0 42L14 37Q64 41 64 91Z', coat), trim,
    skin: path('M-32 -6C-51 -17 -46 15 -32 14C-24 55 25 55 32 14C46 15 51 -17 32 -6Q34 -42 0 -42Q-35 -42 -32 -6Z', skin),
    fringe: path(fringe, hair),
    eyes: [-1, 1].map(s => dot(s*14, 1, 5, iris) + dot(s*14, 1, 2.8, ink) + dot(s*14+1, 0, 1.3, '#fff')
      + path(`M${s*8} -8q${s*6} -4 ${s*13} 0`, 'none', 2.5) + dot(s*23, 12, 5, '#ed9468')).join(''),
    nose: path('M0 4l-3 7h5', 'none', 2),
    beard: (cut === 'beard' ? path('M-33 9Q-15 24 0 14Q16 24 33 9Q38 57 1 77Q-35 55 -33 9Z', hair) + path('M-14 41L-6 55M13 39L7 58', 'none', 1.8) : ''),
    mouth: path('M-10 21Q0 29 10 21', 'none', 2.6),
    extras: (who === 'Bohdan' ? path('M-16 20Q-11 12 0 15Q12 11 16 20L0 18Z', hair, 1) : '')
    + (who === 'Mariia' ? [-1, 1].map(s => `<circle cx="${15*s}" cy="2" r="11" fill="none" stroke="${ink}" stroke-width="3"/>`).join('') + path('M-4 0H4') : '')
    + (cut === 'tails' ? flower(33, -29) : ''),
  };
}

const picture = (body: string, w: number, h: number) => ({ src: image(body, w, h) });
const only = (who: Person) => parts(who, ...looks[who]);
export const head = (who: Person) => image(dot(60, 60, 59, '#acd6c6') + at(60, 56, portrait(who), .94), 120, 120);

/** A whole person. `tall` is the height above the ground at y = 0. */
function standing(body: string, coat: string, tall: number, size = .62) {
  const hem = -tall * .38;
  const seam = -tall + 136 * size; // where the portrait ends
  return [-1, 1].map(s => path(`M${s * 24 * size} ${hem}V-7h${s * 15}`, 'none', 21 * size + 5)).join('')
    + path(`M${-64 * size} ${seam - 2}L${-68 * size} ${hem}H${68 * size}L${64 * size} ${seam - 2}Z`, coat) + at(0, -tall + 45 * size, body, size)
    + `<rect x="${-61 * size}" y="${seam - 4}" width="${122 * size}" height="8" fill="${coat}"/>`
    + [-1, 1].map(s => path(`M${s * 42 * size} ${seam - 12 * size}V${hem - (hem - seam) * .25}`, 'none', 2)).join('');
}

// Cousin Denys comes from lesson 20, the young man with the folder from lesson 23.
const straight = path('M-9 24H9', 'none', 2.6);
const smile = path('M-10 21Q0 29 10 21', 'none', 2.6);
const denys = (draw('Andrii', '#913640', '#562c22', 'part') + path('M-48 69H48V78H-48Z', gold, 1)).replace(smile, straight);
const jacket = '#8a6b3c';
const maksym = (mouth = smile) => draw('Andrii', jacket, '#b5652f', 'part').replace(smile, mouth);
const round = (body: string) => image(dot(60, 60, 59, '#acd6c6') + at(60, 56, body, .94), 120, 120);
export const maksymHead = round(maksym());

// ---------- The evening with the book ----------

const wallpaper = '#f3e3bd';
const wood = '#c98f5a';
const cover1 = '#285a99';
/** Somebody who is reading aloud has an open mouth. */
const aloud = path('M-9 19Q0 23 9 19Q8 31 0 31Q-8 31 -9 19Z', '#8a2f2a', 2.4);
const reads = (who: Person) => Object.values({ ...only(who), mouth: aloud }).join('');
const hand = (x: number, y: number, r = 9) => `<circle cx="${x}" cy="${y}" r="${r}" fill="#ffcb97" stroke="${ink}" stroke-width="3"/>`;
const arm = (d: string, colour: string, x: number, y: number) => [[ink, 21], [colour, 15]].map(([stroke, w]) =>
  `<path d="${d}" fill="none" stroke="${stroke}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round"/>`).join('') + hand(x, y);
const lines = (x: number, y: number, w: number, n: number, gap = 9) => Array.from({ length: n }, (_, i) =>
  `<path d="M${x} ${y + i * gap}h${i === n - 1 ? w * .6 : w}" stroke="${ink}" stroke-width="2" stroke-linecap="round"/>`).join('');
/** An open book flat on the table, its pages towards the readers. The middle of its fold is at 0,0. */
const openBook = path('M-104 -20L-96 -28Q-44 -40 0 -24Q44 -40 96 -28L104 -20V34Q48 24 0 40Q-48 24 -104 34Z', cover1)
  + path('M0 -24Q-44 -40 -94 -28V24Q-46 14 0 30Q46 14 94 24V-28Q44 -40 0 -24Z', paper) + path('M0 -24V30', 'none', 2.5) + lines(-82, -18, 66, 4, 10) + lines(16, -18, 66, 4, 10);
/** The same book held upright: the others see its blue cover. */
const heldBook = path('M-66 -40Q-30 -50 0 -38Q30 -50 66 -40V34Q30 24 0 36Q-30 24 -66 34Z', cover1) + path('M0 -38V36', 'none', 2.5) + flower(-33, -5) + flower(33, -5);
const newspaper = path('M-62 -30H62V30H-62Z', '#f7f4ea') + `<rect x="-52" y="-22" width="104" height="10" fill="${ink}"/>` + `<rect x="-52" y="-5" width="44" height="26" fill="#9fb7bd"/>` + lines(2, -2, 50, 3, 10);
const radio = path('M26 -34L58 -78', 'none', 4) + card(-62, -34, 124, 68, '#8c4634') + dot(-28, 0, 23, paper) + [-10, 0, 10].map(y => `<path d="M-46 ${y}h36" stroke="${ink}" stroke-width="2.5"/>`).join('')
  + `<rect x="8" y="-20" width="42" height="14" fill="${gold}" stroke="${ink}" stroke-width="2"/>` + dot(18, 14, 7, ink) + dot(40, 14, 7, ink);
const note = (x: number, y: number, scale = 1) => at(x, y, path('M0 0V-34L20 -40V-6', 'none', 4) + `<ellipse cx="-7" cy="1" rx="9" ry="7" fill="${ink}"/><ellipse cx="13" cy="-5" rx="9" ry="7" fill="${ink}"/>`, scale);
/** The yellow bubble stands beside the person who speaks. Its point shows the mouth; a question has a question mark. */
const bubble = (x: number, y: number, asks: boolean, left = true, scale = 1) => at(x, y, path(left ? 'M-30 18L-52 44L-8 25Z' : 'M30 18L52 44L8 25Z', '#ffe14d')
  + `<ellipse rx="42" ry="28" fill="#ffe14d" stroke="${ink}" stroke-width="3"/><path d="${left ? 'M-28 15L-12 22' : 'M28 15L12 22'}" stroke="#ffe14d" stroke-width="7"/>`
  + (asks ? `<text y="15" text-anchor="middle" font-family="Georgia, serif" font-size="42" font-weight="700" fill="${ink}">?</text>` : [-17, 0, 17].map(d => dot(d, 0, 5, ink)).join('')), scale);
const chair = (x: number, y: number) => at(x, y, path('M-46 130V-52Q0 -72 46 -52V130', 'none', 13) + [-46, 46].map(s => `<path d="M${s} 126V-50" stroke="${wood}" stroke-width="7"/>`).join('')
  + card(-46, -44, 92, 20, wood) + card(-46, -4, 92, 20, wood) + card(-46, 36, 92, 20, wood));
const print = (body: string, w = 600, h = 376) => card(1, 1, w - 2, h - 2, paper) + `<svg x="11" y="11" width="${w - 22}" height="${h - 22}" viewBox="0 0 578 354" preserveAspectRatio="xMidYMid slice">${body}</svg>`;
const room = (behind: string, onTable: string) => `<rect width="578" height="354" fill="${wallpaper}"/>` + Array.from({ length: 10 }, (_, i) => `<path d="M${28 + i * 58} 0V280" stroke="#ead6a6" stroke-width="10"/>`).join('')
  + behind + `<rect x="-4" y="266" width="586" height="92" fill="${wood}" stroke="${ink}" stroke-width="3"/>` + onTable;
const shelf = card(430, 78, 136, 12, wood) + at(498, 43, radio, .98);

const dadReads = room(shelf + at(118, 190, reads('Bohdan'), 1.24) + at(290, 206, portrait('Olena'), .98) + at(394, 216, portrait('Marko'), .86) + at(496, 226, portrait('Sofiia'), .76),
  at(118, 270, heldBook, 1.12) + hand(48, 280, 11) + hand(188, 280, 11) + at(394, 316, newspaper, .92));
const readers = (last: string) => room(at(120, 196, reads('Olena'), 1.14) + at(246, 208, reads('Marko'), .98) + at(362, 222, reads('Sofiia'), .84) + last,
  at(246, 308, openBook, 1.3) + arm('M150 262Q178 282 196 302', looks.Olena[0], 200, 306) + arm('M356 268Q340 286 318 300', looks.Sofiia[0], 314, 303));

/** Bohdan reads and three people listen. A newspaper lies in front of Marko, and that misleads Nina. */
export const reading: DrawnScene = {
  width: 600, height: 376, svg: print(dadReads),
  alt: 'The first photo. Bohdan holds up a blue book and his mouth is open. Olena, Marko and little Sofiia sit beside him with their mouths closed. A newspaper lies on the table in front of Marko, and a radio stands on a shelf.',
};
/** Three readers and one empty chair. */
export const sharing: DrawnScene = {
  width: 600, height: 376, svg: print(readers(chair(494, 196))),
  alt: 'The second photo. Olena, Marko and Sofiia sit close together over the open blue book. Their mouths are open, and two fingers follow the lines. The chair on the right is empty.',
};
/** The same table. Nina has sat down in the empty chair. */
export const joinedIn: DrawnScene = {
  width: 600, height: 376, svg: print(readers(chair(494, 196) + at(484, 202, reads('Nina'), 1.06)) .replace('</svg>', '</svg>')),
  alt: 'The last photo. Olena, Marko and Sofiia are still reading the blue book. Nina is sitting in the chair on the right and reading with them.',
};
export const cover: DrawnScene = {
  width: 600, height: 400,
  svg: card(4, 4, 592, 392, wood) + Array.from({ length: 6 }, (_, i) => `<path d="M8 ${62 + i * 58}Q300 ${50 + i * 58} 592 ${64 + i * 58}" stroke="#b67c49" stroke-width="3" fill="none"/>`).join('')
    + `<g transform="translate(18 20) rotate(-4 160 100)">${at(0, 0, print(dadReads), .62)}</g><g transform="translate(212 146) rotate(3 180 110)">${at(0, 0, print(readers(chair(494, 196))), .62)}</g>`
    + bubble(484, 78, true, true, 1.5),
  alt: 'Two photos on a table. In one a man reads to three listeners. In the other the three listeners have the book. A yellow speech bubble with a question mark lies beside them.',
};

const ring = (x: number, y: number, rx: number, ry: number) => [ink, '#fff84d'].map((stroke, j) => `<ellipse cx="${x}" cy="${y}" rx="${rx}" ry="${ry}" fill="none" stroke="${stroke}" stroke-width="${j ? 6 : 12}"/>`).join('');
type Frame = 'Dad' | 'Olena' | 'three' | 'children';
const framed: Record<Frame, { body: string; alt: string }> = {
  Dad: { alt: 'In the photo Bohdan is reading a book.', body: at(146, 106, reads('Bohdan'), 1.18) + at(146, 190, openBook, 1.05) },
  Olena: { alt: 'In the photo Olena is reading a book alone.', body: at(146, 106, reads('Olena'), 1.18) + at(146, 190, openBook, 1.05) },
  three: { alt: 'In the photo Olena, Marko and Sofiia are reading one book together.', body: at(228, 124, reads('Sofiia'), .72) + at(146, 116, reads('Marko'), .82) + at(60, 106, reads('Olena'), .96) + at(146, 194, openBook, 1.05) },
  children: { alt: 'In the photo Bohdan is reading a book. A ring marks Marko and Sofiia, who are sitting beside him with their mouths closed.', body: at(62, 108, reads('Bohdan'), .94) + at(62, 186, heldBook, .84) + at(166, 128, portrait('Marko'), .7) + at(240, 136, portrait('Sofiia'), .62) + ring(203, 130, 82, 66) },
};
/** A photo on the left and the person who looks at it on the right. The bubble shows which of them speaks. */
export function speaks(frame: Frame, speaker: 'Olena' | 'Nina', asks = false): LessonPicture {
  const inside = speaker === 'Olena' && frame !== 'children';
  const { alt, body } = framed[frame];
  const mouth = frame === 'three' ? [118, 44] : [212, 48];
  return {
    alt: `${alt} ${inside ? 'The speech bubble is Olena’s, inside the photo.' : `${speaker} stands outside the photo, and the speech bubble is hers.${asks ? ' It holds a question mark.' : ''}`}`,
    ...picture(`<rect width="480" height="250" fill="#d9e8e2"/>` + card(6, 6, 310, 238, paper) + `<svg x="15" y="15" width="292" height="220" viewBox="0 0 292 220"><rect width="292" height="220" fill="${wallpaper}"/><rect y="176" width="292" height="44" fill="${wood}"/>${body}</svg>`
      + (inside ? bubble(mouth[0] + 20, mouth[1], asks, true, .82) : at(408, 172, speaker === 'Nina' ? portrait('Nina') : portrait('Olena'), .98) + bubble(402, 60, asks, false, .95)), 480, 250),
  };
}

// ---------- Four more photos ----------

const small = (alt: string, body: string, w = 280, h = 210): LessonPicture => ({ alt, ...picture(body, w, h) });
const board = card(-78, -26, 156, 60, paper) + Array.from({ length: 24 }, (_, i) => (i + Math.floor(i / 8)) % 2 ? '' : `<rect x="${-72 + i % 8 * 18}" y="${-20 + Math.floor(i / 8) * 16}" width="18" height="16" fill="#8c4634"/>`).join('')
  + ([[-54, -4, paper], [-18, 12, ink], [36, -6, paper], [56, 12, ink]] as const).map(([x, y, fill]) => path(`M${x - 8} ${y + 6}H${x + 8}L${x + 4} ${y - 12}H${x - 4}Z`, fill, 2.5) + `<circle cx="${x}" cy="${y - 17}" r="6" fill="${fill}" stroke="${ink}" stroke-width="2.5"/>`).join('');
export const album = {
  question: small('Mariia looks round the kitchen door with a teapot in her hand. The speech bubble beside her has a question mark.', `<rect width="280" height="210" fill="${wallpaper}"/>` + card(22, -6, 150, 222, '#7fa07a') + card(92, -6, 80, 222, wood)
    + at(104, 118, portrait('Mariia'), 1.02) + at(176, 176, path('M-30 -14Q0 -28 30 -14Q34 26 0 28Q-34 26 -30 -14Z', red) + path('M-30 -4Q-52 -12 -48 -22M30 -8q24 0 6 24', 'none', 6) + dot(0, -24, 6, gold) + hand(38, 6, 9)) + bubble(214, 60, true, true, .95)),
  thinking: small('Denys sits at a chessboard with his chin on his hand. His mouth is closed.', `<rect width="280" height="210" fill="#cfe0da"/><rect y="156" width="280" height="54" fill="${wood}" stroke="${ink}" stroke-width="3"/>`
    + at(140, 84, denys, 1.06) + at(140, 168, board, 1.12) + arm('M208 160Q206 138 176 130', '#913640', 172, 126)),
  drawing: small('Marko holds a pencil over a sheet of paper. He has drawn a cat.', `<rect width="280" height="210" fill="#cfe0da"/><rect y="150" width="280" height="60" fill="${wood}" stroke="${ink}" stroke-width="3"/>` + at(140, 84, portrait('Marko'), 1.04)
    + `<g transform="translate(140 172) rotate(-3)">${card(-62, -30, 124, 62, '#fffdf4')}${path('M-26 -8L-24 -24L-14 -14Q-8 -16 -2 -14L8 -24L10 -8Q12 12 -8 14Q-28 12 -26 -8Z', 'none', 2.5)}${dot(-15, -3, 2.4, ink)}${dot(-1, -3, 2.4, ink)}${path('M-8 14Q30 6 34 24', 'none', 2.5)}</g>`
    + arm('M212 156Q214 166 196 172', gold, 194, 174) + path('M196 174L176 192', 'none', 7) + `<path d="M195 175L179 190" stroke="${red}" stroke-width="4"/>`),
  walking: small('Olena, Bohdan and Mariia walk past the trees in a park. The speech bubble is Olena’s.', `<rect width="280" height="210" fill="#cfe5ea"/>` + [26, 250].map(x => path(`M${x} 170V96`, 'none', 12) + dot(x, 70, 40, pine)).join('') + `<rect y="164" width="280" height="46" fill="#9fb06f"/><path d="M-4 204Q140 176 284 198V214H-4Z" fill="#e0cb98"/>`
    + at(212, 202, standing(portrait('Mariia'), looks.Mariia[0], 126, .5)) + at(148, 203, standing(portrait('Bohdan'), looks.Bohdan[0], 148, .5)) + at(80, 202, standing(portrait('Olena'), looks.Olena[0], 134, .5)) + bubble(132, 30, false, true, .7)),
};

/** Maksym and the folder that he left on a tram. */
const folder = (x: number, y: number, tilt: number) => `<g transform="translate(${x} ${y}) rotate(${tilt})">${card(-32, -22, 64, 44, '#d8a24a')}${path('M-32 -10H32', 'none', 2.5)}${card(-9, -15, 18, 11, red)}</g>`;
export const folderStory = (back: boolean): LessonPicture => small(back ? 'Maksym has his yellow folder back and smiles.' : 'A tram drives off with a yellow folder in its window. Maksym stands at the stop, and the corners of his mouth turn down.',
  `<rect width="280" height="210" fill="#cfe5ea"/><rect y="164" width="280" height="46" fill="#b9b4a8"/>`
  + (back ? at(140, 122, maksym(), 1.12) + folder(140, 186, -4) + hand(106, 188) + hand(174, 184)
    : card(128, 38, 170, 118, red) + card(140, 52, 62, 50, '#acd6c6') + card(214, 52, 62, 50, '#acd6c6') + folder(172, 88, 0) + dot(170, 160, 13, ink) + dot(244, 160, 13, ink) + path('M190 38L214 12L238 38', 'none', 4)
      + at(66, 132, maksym(path('M-10 28Q0 19 10 28', 'none', 2.6)), .96)));

// ---------- Small pictures for the word cards ----------

const tile = (body: string, fill = '#fdf6e6') => image(`<rect x="1.5" y="1.5" width="137" height="137" rx="7" fill="${fill}" stroke="${ink}" stroke-width="3"/>${body}`, 140, 140);
export const icon = {
  newspaper: tile(at(70, 72, newspaper)),
  music: tile(at(62, 92, radio, .82) + note(110, 52) + note(34, 44, .8)),
  asks: tile(at(38, 92, portrait('Nina'), .52) + bubble(92, 48, true, true, .86)),
  answers: tile(at(102, 92, portrait('Olena'), .52) + bubble(48, 48, false, false, .86)),
  child: tile(at(70, 74, portrait('Sofiia'), .82), '#acd6c6'),
  children: tile(at(40, 76, portrait('Marko'), .58) + at(102, 82, portrait('Sofiia'), .52), '#acd6c6'),
};

/** The six forms with the part that changes in red. */
export const endings: DrawnScene = {
  width: 480, height: 214,
  alt: 'The six forms side by side: чита́ю, чита́єш, чита́є, then чита́ємо, чита́єте, чита́ють. The beginning stays the same, and the changing end of each word is red.',
  svg: `<rect x="1.5" y="1.5" width="477" height="211" rx="7" fill="#fffae8" stroke="${ink}" stroke-width="3"/><path d="M240 18V196" stroke="#d9c79a" stroke-width="2"/>`
    + ([['ю', 'ємо'], ['єш', 'єте'], ['є', 'ють']] as const).flatMap((row, y) => row.map((end, x) =>
      `<text x="${36 + x * 236}" y="${58 + y * 62}" font-family="Georgia, 'Noto Serif', serif" font-size="40" fill="${ink}">чита\u0301<tspan fill="#a3261a" font-weight="700">${end}</tspan></text>`)).join(''),
};
