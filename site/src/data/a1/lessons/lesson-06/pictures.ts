import { layoutHandwriting, HANDWRITING_SLANT } from '../../../../components/letterStrokes';
import type { DrawnScene } from '../../../../trail-post/lesson/lesson';

// Original drawings. The cover looks straight into the same bowl as the wider picture.
const draw = (alt: string, svg: string, height = 340): DrawnScene => ({
  width: 600, height, alt,
  svg: `<g stroke="var(--art-line)" stroke-width="3" stroke-linejoin="round" stroke-linecap="round">${svg.replace(/@(\w+)/g, 'var(--art-$1)')}</g>`,
});
const place = (x: number, y: number, body: string, scale = 1, angle = 0) =>
  `<g transform="translate(${x} ${y}) rotate(${angle}) scale(${scale})">${body}</g>`;
const repeat = (n: number, paint: (i: number) => string) => Array.from({ length: n }, (_, i) => paint(i)).join('');
const flower = `<g fill="@milk" stroke="none">${repeat(8, i => `<ellipse cy="-11" ry="9" rx="4" transform="rotate(${i * 45})"/>`)}<circle r="5" fill="@gold"/></g>`;
const linen = `<rect width="600" height="340" fill="@deep" stroke="none"/>
  ${repeat(2, n => place(0, n ? 314 : 26, repeat(13, i => place(48*i, 0, flower, .85))))}
  <path d="M0 52H600M0 288H600" stroke="@gold"/>`;
const soup = `<ellipse rx="104" ry="35" fill="@red"/>
  <path d="M-93 -9Q-86 -3 -72 -5T-46 -7L-46 -1Q-61 -4 -68 0T-91 2Z" fill="@roof" stroke="none" opacity=".58"/>
  <path d="M-83 -13q6 4 15 0t23 -3m-12 11 5 1" fill="none" stroke="@gold" stroke-width="1.5" opacity=".6"/>
  <path d="M-68 10l16 5m29 -32l27 2m25 31l20 -8m18 -17l12 5" stroke="@roof" stroke-width="8"/>
  <path d="M-42 2Q-22 -18 13 -9T42 0Q35 12 3 12T-21 1Q-19 -5 -4 -4" fill="none" stroke="@milk" stroke-width="7"/>
  <path d="M-3 -13L35 11M19 1L25 -10M24 4L38 -4M16 -1L0 3M9 -5L8 -14" stroke="@green" stroke-width="4"/>`;
const bowl = `<path fill="@green" d="M-110 0Q-94 75 -33 81H33Q94 75 110 0Z"/>
  <path d="M-83 43Q0 90 83 43" fill="none" stroke="@gold" stroke-width="8"/>
  <ellipse rx="116" ry="42" fill="@gold"/>${soup}
  <path d="M58 -6L135 -82Q148 -90 149 -76L71 -2" fill="@milk"/>`;
const camera = `<rect x="-47" y="-80" width="94" height="160" rx="16" fill="@indigo"/>
  <rect x="-38" y="-70" width="53" height="78" rx="18" fill="@sky"/>
  ${repeat(2, i => place(-19, -51+i*39, '<circle r="15" fill="@line"/><circle r="9" fill="@deep" stroke="@milk"/><circle r="3" cx="4" cy="-3" fill="white" stroke="none"/>'))}
  <circle cx="4" cy="-32" r="6" fill="@glow"/>${place(0, 40, flower)}`;
const button = `<circle r="62" fill="@gold"/><circle r="50" fill="@plaster"/>
  ${repeat(4, i => place(i%2 ? 15 : -15, i<2 ? -15 : 15, '<circle r="8" fill="@line"/>'))}
  <path d="M-15 -15L15 15M-15 15L15 -15" stroke="@milk" stroke-width="7"/>`;
const fruit = `<g fill="@leaf"><path d="M-60 2Q-97 -61 -74 -69Q-55 -70 -51 -22Q-42 -86 -21 -65L-27 4Z"/>
  <circle cy="-12" r="34" fill="@red"/><path d="M0 -43Q5 -76 39 -71Q32 -46 0 -43"/>
  <path d="M25 0Q66 -83 83 -50Q98 -28 58 8" fill="@gold"/><path d="M60 -33l17 8m-31 6l14 7" stroke="@roof"/></g>
  <path d="M-91 -7H91L70 60H-70Z" fill="@plaster"/>
  <path d="M-72 12H72M-65 35H65M-48 0L-37 53M0 0V53M48 0L37 53" stroke="@gold" stroke-width="8"/>`;
const cafe = `<rect x="-82" y="-34" width="164" height="106" fill="@wall"/>
  <path d="M-64 70V5H-23V70M-8 5H66V52H-8Z" fill="@deep"/>
  <path d="M7 25h30q0 27 -30 0M38 27q14 -6 4 5h-6" fill="@milk" stroke="@milk"/>
  ${repeat(7, i => place(-91+26*i, -66, `<path d="M0 0H26V44Q13 63 0 44Z" fill="${i%2 ? '@milk' : '@red'}"/>`))}`;

function portrait(woman: boolean) {
  return `${woman ? '<ellipse rx="68" ry="84" cy="-12" fill="@brown"/><circle cx="47" cy="-69" r="29" fill="@brown"/>' : ''}
    <path d="M-94 125Q-97 48 0 47Q97 48 94 125" fill="${woman ? '@milk' : '@indigo'}"/>
    <path fill="#f3b078" d="M-20 27V55Q0 91 20 55V27"/>
    <ellipse rx="51" ry="64" cy="-11" fill="#f3b078"/>
    <path d="M-51 -6Q-73 -80 -5 -84Q56 -88 54 -15Q33 -23 20 -56Q1 -29 -44 -33Z" fill="${woman ? '@brown' : '@line'}"/>
    <path d="M-33 -21Q-25 -26 -15 -22M13 -22Q24 -26 30 -21M-2 -10L-7 7H2" fill="none"/>
    <circle cx="-24" cy="-10" r="3"/><circle cx="21" cy="-10" r="3"/>
    <path d="M-14 20Q0 33 15 18" fill="none" stroke="@roof" stroke-width="4"/>
    ${woman ? '<path d="M-48 60Q-44 105 0 102Q44 105 48 60" fill="none" stroke="@red" stroke-width="12"/><g fill="@gold"><circle cx="-53" cy="13" r="7"/><circle cx="53" cy="13" r="7"/></g>' :
      '<path d="M-47 10Q-28 41 0 31Q32 37 47 7Q41 58 0 58Q-41 56 -47 10" fill="@line"/>'}`;
}

/** Mariia as a child: an apron far too big for her, and her hair tied up in a scarf. */
const girl = `<path d="M-84 140Q-92 60 -28 50H28Q92 60 84 140" fill="@indigo"/>
  <path fill="#f3b078" d="M-13 28V50Q0 64 13 50V28"/>
  <path d="M-30 51Q-64 62 -70 90L-84 140H84L70 90Q64 62 30 51Q22 76 0 76T-30 51Z" fill="@milk"/>
  <path d="M-52 78L-58 120M52 78L58 120M-24 88V122M0 92V122M24 88V122" fill="none" stroke-width="2" opacity=".5"/>
  <ellipse rx="46" ry="50" cy="-10" fill="#f3b078"/>
  <path d="M-47 -14Q-20 -26 -4 -47Q14 -26 47 -14L42 -42H-42Z" fill="@brown"/>
  <path d="M-52 -18Q-58 -76 0 -80Q58 -76 52 -18Q30 -46 0 -48Q-30 -46 -52 -18Z" fill="@red"/>
  <path d="M-8 -74Q-34 -106 -42 -86Q-44 -72 -8 -74M8 -74Q34 -106 42 -86Q44 -72 8 -74" fill="@red"/><circle cy="-76" r="9" fill="@red"/>
  <g fill="@milk" stroke="none"><circle cx="-34" cy="-50" r="4"/><circle cx="-12" cy="-61" r="4"/><circle cx="12" cy="-61" r="4"/><circle cx="34" cy="-50" r="4"/></g>
  <circle cx="-17" cy="-6" r="3.5"/><circle cx="17" cy="-6" r="3.5"/><path d="M0 0L-4 9H3" fill="none"/>
  <path d="M-15 19Q0 34 15 19" fill="none" stroke="@roof" stroke-width="4"/>`;

export const closeUp = draw('A phone screen filled with a patch of bright red and a few darker red streaks.',
  linen + `<rect x="64" y="65" width="472" height="210" rx="28" fill="@line"/>
  <svg x="98" y="78" width="418" height="184" viewBox="-90 -16 42 18" overflow="hidden">${soup}</svg>
  <circle cx="81" cy="170" r="5" fill="@sky"/>`);

export const counter = draw('An old photo. A little girl in an enormous white apron, her hair tied up in a red scarf, serves the red soup at the school. The swirl of cream and dill is in the middle of the bowl.',
  `<rect width="600" height="340" fill="@wall"/><path d="M25 16H575V228H25Z" fill="@sky"/>
  <circle cx="114" cy="95" r="42" fill="@glow"/>
  <path d="M25 180L108 131L187 180L305 108L415 163L489 128L575 179V228H25" fill="@hill"/>
  <path d="M197 16V228M409 16V228M25 80H575" stroke="@milk" stroke-width="10"/>
  ${place(294, 106, girl)}
  <rect y="231" width="600" height="110" fill="@deep"/>
  ${repeat(10, i => place(30+60*i, 310, flower, .75))}
  <path d="M207 204Q136 262 220 272L244 235M382 202Q461 259 375 272L349 235" fill="@milk"/>
  ${place(299, 227, bowl, 1.07)}
  <path d="M204 250q-15 34 39 35q15 -5 0 -14l-20 -9q-7 -32 -19 -12M392 250q15 34 -39 35q-15 -5 0 -14l20 -9q7 -32 19 -12" fill="#f3b078"/>
  ${place(506, 208, fruit, .7)}`);

export const lunch = draw('A photo of the table by the café window. The bowl of red soup is in the middle. A striped awning hangs outside, and the corner of a blue phone with two lenses shows at the bottom right.',
  `<rect width="600" height="340" fill="@wall"/><path d="M50 16H550V214H50Z" fill="@sky"/>
  <path d="M50 190L150 150L250 186L380 140L550 192V214H50Z" fill="@hill"/>
  ${repeat(10, i => place(50+50*i, 16, `<path d="M0 0H50V50Q25 78 0 50Z" fill="${i%2 ? '@milk' : '@red'}"/>`))}
  <path d="M300 16V214M50 214H550" stroke="@deep" stroke-width="10"/>
  <rect y="222" width="600" height="118" fill="@gold"/>
  <path d="M130 262L300 232L470 262L300 330Z" fill="@milk"/><path d="M156 262L300 238L444 262L300 317Z" fill="none" stroke="@red"/>
  ${place(300, 208, bowl, .98)}
  ${place(548, 322, camera, 1, -8)}`);

const slip = (body: string) => `<rect x="-90" y="-70" width="180" height="140" rx="4" fill="@milk"/>
  <rect x="-81" y="-61" width="162" height="114" fill="@sky" stroke="none"/>${body}`;
export const indexCards = draw('Five unlabelled prints of a phone, a basket of food, the bowl of soup, a café and a coat button.',
  `<rect width="600" height="340" fill="@deep"/>` +
  [place(0,-4,camera,.65), place(0,0,fruit,.75), place(-6,-3,bowl,.58), place(0,-6,cafe,.7), place(0,-4,button,.8)]
    .map((art, i) => place([102,300,498,195,400][i], i<3 ? 88 : 250, slip(art), 1, [-5,3,-4,-4,5][i])).join(''));

export const portraits = draw('1. A woman. 2. A man. 3. A basket of food. 4. A phone.',
  `<rect width="600" height="222" fill="@deep"/>` +
  [place(0,-12,portrait(true),.65), place(0,-12,portrait(false),.65), place(0,0,fruit,.68), place(0,0,camera,.8)]
    .map((art, i) => place(75+150*i, 86, `<rect x="-69" y="-78" width="138" height="157" rx="7" fill="@wall"/>${art}
      <text y="120" text-anchor="middle" fill="@milk" stroke="none" font-size="36">${i+1}</text>`)).join(''), 222);

export const detail = {
  alt: 'Two small, shiny lenses and a flash set into the rounded corner of a blue rectangle',
  src: 'data:image/svg+xml,' + encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" width="300" height="180" viewBox="-67 -91 150 90" stroke="#172e2c" stroke-width="2">
    <rect x="-67" y="-91" width="150" height="90" fill="#efab32"/>${camera.replaceAll('@indigo','#2265a2').replaceAll('@line','#172e2c').replaceAll('@deep','#15544a').replaceAll('@sky','#85ccca').replaceAll('@milk','#fff1cf').replaceAll('@glow','#ffeeb7')}</svg>`),
};

// A lift between the two runs, with no joining stroke through the apostrophe.
const ink = (word: string) => layoutHandwriting(word).strokes.map(({ d, x }) =>
  `<path transform="translate(${x} 0)" d="${d}"/>`).join('');
const left = layoutHandwriting('ім').width;
export const nameLabel = draw('The handwritten word for first name. The ink stops after м, with a small apostrophe above the space before я.',
  `<rect width="600" height="200" fill="@milk"/><path d="M0 84H600M0 156H600" stroke="@sky"/>
  <g transform="translate(88 -24) scale(3) ${HANDWRITING_SLANT}" fill="none" stroke-width="3">
    ${ink('ім')}<path stroke="@red" d="M${left-4} 21q3 5 -2 10"/>${place(left-21, 0, ink('я'))}
  </g>`, 200);
