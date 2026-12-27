import type { DrawnScene } from '../../../../trail-post/lesson/lesson';

// Original cut-paper drawings. Reuse the same portraits and loaf in the magazine and its cropped details.
const at = (x: number, y: number, body: string, scale = 1) =>
  `<g transform="translate(${x} ${y}) scale(${scale})">${body}</g>`;
const repeat = (n: number, dx: number, body: string) =>
  Array.from({ length: n }, (_, i) => at(i * dx, 0, body)).join('');
const drawing = (svg: string, alt: string): DrawnScene => ({
  width: 600, height: 400, alt,
  svg: `<g stroke="var(--art-ink)" stroke-width="3" stroke-linejoin="round" stroke-linecap="round">${svg}</g>`,
});
const paper = '<path fill="var(--art-stone)" d="M0 0H600V400H0Z"/>';
const loaf = `<path fill="#cd6b2e" d="M5 46Q-4 30 18 14Q49-8 95 5Q126 14 130 40Q122 52 66 53Q22 54 5 46Z"/>
  <path fill="none" stroke="#ffe199" stroke-width="7" d="M45 10Q32 17 30 31M75 9Q61 15 57 29M101 15Q90 19 88 30"/>
  <path stroke="#813e28" d="M15 42Q64 48 118 40" fill="none"/>`;
const food = `<ellipse cx="93" cy="106" rx="93" ry="25" fill="#287772"/>
  <ellipse cx="93" cy="104" rx="81" ry="17" fill="#f7e5b2"/>${at(13, 51, loaf)}
  <path fill="#c64226" d="M141 68C99 53 111 121 142 115C174 122 185 54 141 68Z"/>
  <path fill="#628b48" d="M141 73Q139 49 117 45Q121 63 141 62L150 48"/>`;
function portrait(person: 'mariia' | 'andrii' | 'editor') {
  const long = person === 'mariia';
  const glasses = person === 'editor';
  const hair = glasses ? '#d9c9b0' : long ? '#612e27' : '#392c2a';
  const coat = glasses ? '#25716d' : long ? '#af392d' : '#294f74';
  return `<path fill="${hair}" d="M27 81Q9 15 55 6Q112-3 109 71L${long ? '121 130H12' : '90 91H38'}Z"/>
    <path fill="${coat}" d="M2 181L10 132Q13 112 56 105H77Q118 110 124 144L130 181Z"/>
    <path fill="#efb17f" d="M51 88V109L66 130L82 107V88Z"/>
    <path fill="#f4be90" d="M32 44Q31 94 63 100Q97 101 100 46Q82 46 67 22Q57 39 32 44Z"/>
    <path fill="none" d="M45 53Q50 49 55 52M78 52Q84 48 89 53M67 59L64 71L69 72M57 81Q67 89 78 79"/>
    <g fill="#382620"><circle cx="51" cy="60" r="2"/><circle cx="82" cy="60" r="2"/></g>
    ${glasses ? '<g fill="none"><circle cx="51" cy="62" r="12"/><circle cx="82" cy="62" r="12"/><path d="M63 61H70"/></g>' : ''}
    ${long ? '<path fill="#ecaa3b" d="M40 107L92 131L69 143L32 119ZM93 107L50 135L63 150L101 120Z"/><circle fill="#f9de8d" cx="34" cy="82" r="5"/>' :
      '<path fill="#ffe2a6" d="M48 101L66 127L45 137L34 111ZM83 101L66 127L87 137L98 113Z"/><path d="M66 128V180"/>'}
    <path fill="none" d="M28 148L26 177M103 145L106 177"/>`;
}
const mariia = portrait('mariia'), andrii = portrait('andrii');
const friends = at(0, 0, andrii) + at(126, 0, mariia);
const panes = repeat(5, 48, '<path fill="#246766" d="M0 0H36V42H0Z"/><path stroke="#a8d7ce" d="M3 11H33M18 3V39"/>');
const tram = `<path fill="none" d="M87 47L143 17L111 0H162L130 0"/>
  <rect x="2" y="46" width="270" height="111" rx="19" fill="#c84926"/>
  <path fill="#ffdd99" d="M3 60H270V117H3Z"/>${at(22, 68, panes)}
  <path stroke="#ffca63" d="M4 128H269"/><circle cx="51" cy="157" r="12"/><circle cx="212" cy="157" r="12"/>`;
const pencil = '<path fill="#f5ba40" d="M0 0H122L145 6L122 12H0Z"/><path fill="#392923" d="M132 3L145 6L132 9Z"/><path d="M12 1V11"/>';
export const cover = drawing(`${paper}
  <path fill="var(--art-sky)" d="M47 13H554V217H47Z"/>
  <circle fill="var(--art-glow)" cx="458" cy="68" r="38"/>
  <path class="art-night" stroke="none" fill="var(--art-sky)" d="M424 49Q458-3 514 59L493 85Q440 103 424 49Z"/>
  <path fill="var(--art-hill)" d="M47 106Q104 56 217 98Q293 29 428 110Q525 89 554 108V216H47Z"/>
  <path d="M48 38H553M118 15V202M501 15V207"/>${at(176, 38, tram)}
  <path fill="var(--art-window)" d="M46 15L5 49V241L46 211ZM554 15L596 49V241L554 211Z"/>
  <path fill="var(--art-wall)" d="M37 207H563V222H37Z"/>
  ${at(12, 118, andrii, 1.16)}${at(138, 82, mariia, 1.36)}${at(397, 111, portrait('editor'), 1.26)}
  <path fill="var(--art-bark)" d="M0 303L600 290V400H0Z"/>
  <path fill="#fff1cd" d="M184 327L404 306L474 372L257 397Z"/>
  <path stroke="#a0a686" d="M226 337L387 321M247 353L408 337M269 369L429 353"/>
  ${at(11, 307, loaf, 1.28)}
  <g transform="translate(504 248) rotate(151)">${pencil}</g>
  <path fill="#f4be90" d="M521 297Q485 316 452 298L437 282Q435 267 450 269L458 273L475 267L508 277Z"/>
  <path fill="#25716d" d="M496 261L530 243L553 306L508 315Z"/>`,
'At the school table Mariia and Andrii face an editor with a pencil. A tram passes the open window. A loaf rests beside the sign-up sheet.');

const house = `<path fill="#fff0c8" d="M8 40H93V97H8Z"/><path fill="#b14b32" d="M0 43L46 6L103 43Z"/>
  <path fill="#25726e" d="M17 53H41V78H17ZM58 53H79V97H58Z"/><path stroke="#f8dfa7" d="M29 54V76M19 65H39"/>`;
const tree = '<path fill="#3e754b" d="M18 0Q-16 60 17 55Q50 60 18 0Z"/><path d="M18 34V76"/>';
const village = `<path fill="var(--art-sky)" d="M0 0H260V175H0Z"/>
  <path fill="var(--art-hill)" d="M0 80Q72 12 150 61Q207 19 260 40V175H0Z"/>
  ${at(20, 33, house, .62)}${at(93, 18, tree)}${at(160, 12, house, .73)}
  <path fill="var(--art-far)" d="M0 127Q128 69 260 103V175H0Z"/>
  ${at(99, 56, house)}${at(209, 58, tree, 1.25)}${at(11, 76, tree)}`;
const school = `<path fill="#efae54" d="M5 78H246V178H5Z"/><path fill="#9d4227" d="M0 79L26 55H222L251 79Z"/>
  ${at(18, 92, panes, .62)}${at(18, 132, panes, .62)}${at(173, 92, repeat(2, 48, '<path fill="#246766" d="M0 0H36V42H0Z"/>'), .62)}
  <path fill="#f7e5b2" d="M83 178V64L125 27L167 64V178Z"/><path fill="#295d63" d="M100 178V120H150V178Z"/>
  <circle cx="125" cy="80" r="21" fill="white"/><path d="M125 65V80L138 85M125 121V178M68 178H182"/>
  <path fill="#286eab" d="M125 26V-8H174V18H125"/><path fill="#f9cf45" stroke="none" d="M127 5H172V16H127Z"/>`;
const pin = `<path fill="#e1dfad" d="M0 0H260V176H0Z"/>
  <path fill="#88a462" stroke="none" d="M0 0H74L9 79H0ZM193 99L260 58V176H229Z"/>
  <path stroke="#fff5dd" stroke-width="9" fill="none" d="M1 112L97 73L191 131L260 106M30 0L135 175M0 48L85 153L233 0M223 174L82 36L2 144"/>
  <path stroke="#3286ac" stroke-width="21" fill="none" d="M125 8C210 49 133 105 196 168"/>
  <path fill="#bd4021" d="M109 118Q62 67 76 41C91 13 130 16 141 46Q151 71 109 118Z"/>
  <circle cx="109" cy="55" r="14" fill="#fff1cf"/>`;
export const map = drawing(paper + at(20, 43, pin) + at(316, 43, village) + at(355, 251, loaf, 1.46) + at(65, 305, pencil, 1.5),
  'A red pin marks a spot just west of the river on a street map. A village picture and the loaf lie beside it.');
const magazine = `<path fill="#fff3cd" d="M1 5Q104-9 169 19Q233-9 338 5V217Q263 205 169 232Q78 205 1 217Z"/>
  <path d="M169 19V231"/>${at(18, 40, friends, .52)}${at(186, 31, food, .7)}
  <path stroke="#b17444" stroke-width="6" d="M19 155H142M19 173H129M19 191H108M195 155H312M195 173H282M195 191H302"/>`;
export const spread = drawing(paper + at(31, 16, magazine, 1.58),
  'An open magazine with two portraits on the left and a loaf and an apple on the right.');

// Each crop is a printed illustration on its own paper, so it remains legible in either theme.
function crop(body: string, alt: string) {
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 240" width="400" height="240" stroke="#472a23" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"><rect width="400" height="240" fill="#fbe8b9" stroke="none"/>${body}</svg>`;
  return { src: 'data:image/svg+xml,' + encodeURIComponent(svg), alt };
}
export const pictures = {
  yizha: crop(at(63, 12, food, 1.5), 'A loaf and a red apple on a plate'),
  shkola: crop(at(51, 19, school, 1.2), 'A building with a clock above the entrance and a Ukrainian flag'),
  zhurnal: crop(at(42, 9, magazine, .94), 'Two open pages of pictures and columns of print'),
  zhinka: crop(at(121, 10, mariia, 1.2), 'Mariia in a red coat with a gold scarf'),
  cholovik: crop(at(121, 10, andrii, 1.2), 'Andrii in a blue jacket'),
  friends: crop(at(46, 10, friends, 1.2), 'Andrii beside Mariia'),
  tram: crop(at(36, 22, tram, 1.2), 'A red tram passing the window'),
  pin: crop(at(44, 13, pin, 1.2), 'A red pin beside a river'),
  selo: crop(at(44, 13, village.replace('var(--art-sky)', '#85ccca').replace('var(--art-hill)', '#387a62').replace('var(--art-far)', '#809344'), 1.2), 'Houses among trees in the hills'),
};
