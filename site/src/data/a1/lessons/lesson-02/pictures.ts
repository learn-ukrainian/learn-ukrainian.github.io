import { thing } from '../lesson-01/pictures';

/** The pictures of the scenes and of exercise 8, in the line and colours of lesson 1. */
const line = (width = 2.6) => `stroke="#472a23" stroke-width="${width}" stroke-linejoin="round" stroke-linecap="round"`;

/** A white cottage with a thatched roof; its left corner stands on (x, y). */
const cottage = (x: number, y: number, scale: number) =>
  `<g transform="translate(${x} ${y}) scale(${scale})"><path d="M4 0V-20H40V0Z" fill="#fff1cf" ${line()}/><path d="M4 -5H40V0H4Z" fill="#2265a2" ${line(1.6)}/>`
  + `<path d="M-2 -18Q6 -26 12 -38H32Q38 -26 46 -18Q22 -14 -2 -18Z" fill="#efab32" ${line()}/><rect x="9" y="-15" width="9" height="8" fill="#69c5df" ${line(1.6)}/><path d="M25 0V-14H34V0Z" fill="#9b4b28" ${line(1.6)}/></g>`;

const shape = (d: string, fill = 'none', width = 2) => `<path d="${d}" fill="${fill}" ${line(width)}/>`;
const box = (x: number, y: number, width: number, height: number, fill: string) => `<rect x="${x}" y="${y}" width="${width}" height="${height}" fill="${fill}"/>`;
const put = (x: number, y: number, scale: number, drawing: string) => `<g transform="translate(${x} ${y}) scale(${scale})">${drawing}</g>`;

/** The people of the lesson look the same in every picture. The feet stand on (0, 0), and the figure is 42 high. */
const person = (coat: string, hair: string, style: 'tail' | 'bob' | 'bun' | 'beard') =>
  (style === 'tail' ? shape('M5 -38Q15 -36 12 -22Q8 -26 6 -32Z', hair, 1.4) : '') + (style === 'bun' ? `<circle cx="3" cy="-43" r="4" fill="${hair}" ${line(1.4)}/>` : '')
  + shape('M-4 0V-6M4 0V-6', 'none', 3.4) + shape('M-9 -4L-7 -23Q0 -28 7 -23L9 -4Z', coat, 1.6)
  + (style === 'bob' ? shape('M-8 -25Q-10 -42 0 -42Q10 -42 8 -25Z', hair, 1.4) : '')
  + `<circle cx="0" cy="-32" r="6.500" fill="#f7be84" ${line(1.4)}/>`
  + shape(style === 'bob' ? 'M-7 -32Q-7 -41 0 -41Q7 -41 7 -32Q4 -37 0 -37Q-4 -37 -7 -32Z' : 'M-7 -32Q-8 -41 0 -41Q8 -41 7 -32Q3 -34 1 -38Q-3 -33 -7 -32Z', hair, 1.2)
  + (style === 'beard' ? shape('M-6 -31Q0 -27 6 -31Q6 -23 0 -23Q-6 -23 -6 -31Z', hair, 1) : '')
  + `<circle cx="-2.500" cy="-32" r="0.900" fill="#472a23"/><circle cx="2.500" cy="-32" r="0.900" fill="#472a23"/>`
  + `<path d="M-2 -28.500Q0 -27 2 -28.500" fill="none" stroke="${style === 'beard' ? '#fff1cf' : '#472a23'}" stroke-width="0.900" stroke-linecap="round"/>`;
const olena = person('#efab32', '#9d4c27', 'tail');
const nina = person('#2265a2', '#472a23', 'bob');
const mum = person('#c02341', '#6d3423', 'bun');
const dad = person('#176353', '#472a23', 'beard');

const boot = shape('M0 0V-16H8V-6Q17 -6 17 0Z', '#2265a2', 1.6) + shape('M-1 0H18', 'none', 3) + shape('M3 -4L6 -2M10 -4L13 -2', 'none', 2.4);
/** After the decorated egg of Novyi Dorohyn that the credits name: four red sails with pale stripes. */
const windmill = shape('M-9 0L-6 -22L0 -28L6 -22L9 0Z', '#d9a971', 1.6) + shape('M-8 -20L0 -30L8 -20Z', '#9b4b28', 1.6)
  + [40, 130, 220, 310].map((turn) => `<g transform="translate(0 -20) rotate(${turn})">${shape('M0 0L3 -6V-20H-3V-6Z', '#c02341', 1.2)}<path d="M-2 -8L2 -11M-2 -12L2 -15M-2 -16L2 -19" stroke="#fff1cf" stroke-width="1.200"/></g>`).join('')
  + '<circle cx="0" cy="-20" r="2.200" fill="#efab32"/>';
/** Backgrounds run past the edge, because the frame beside a question is a little wider. */
const garden = box(-15, 0, 196, 100, '#95d5cb') + shape('M-20 73Q83 61 186 73V104H-20Z', '#8fb04c');
/** A parcel with a flat painting inside, tied with a ribbon. */
const parcel = (ribbon: string) => `<rect x="0" y="0" width="40" height="30" fill="#d9a971" ${line(2)}/>`
  + ['#472a23', ribbon].map((colour, index) => `<path d="M20 0V30M0 15H40" fill="none" stroke="${colour}" stroke-width="${index ? 3 : 5}"/>`).join('')
  + shape('M20 15Q8 2 7 11Q8 17 20 15Q32 2 33 11Q32 17 20 15Z', ribbon, 1.6);
const flower = (x: number) => shape(`M${x} -8V-18M${x} -10Q${x - 8} -10 ${x - 8} -17M${x} -10Q${x + 8} -10 ${x + 8} -17`, 'none', 1.4)
  + [0, 72, 144, 216, 288].map((turn) => `<circle cx="${x}" cy="-23" r="2.600" fill="#dc3f45" transform="rotate(${turn} ${x} -19)"/>`).join('') + `<circle cx="${x}" cy="-19" r="2.200" fill="#efab32"/>`;
const chest = shape('M4 0V-6H12V0M60 0V-6H68V0', '#472a23') + shape('M2 -5V-32H70V-5Z', '#176353') + shape('M-2 -32L6 -40H66L74 -32V-28H-2Z', '#9b4b28')
  + flower(19) + flower(53) + shape('M32 -32H40V-24L36 -20L32 -24Z', '#efab32', 1.4);
const sleepingCat = shape('M2 0Q-4 -18 16 -19Q34 -20 36 -4Q36 0 32 0Z', '#172e2c', 1.6) + '<path d="M18 -3Q30 -3 33 -10" fill="none" stroke="#6c9a94" stroke-width="1.400" stroke-linecap="round"/>'
  + shape('M-9 -2Q-13 -10 -8 -17L-4 -13H3L7 -17Q12 -10 8 -2Q0 3 -9 -2Z', '#172e2c', 1.6) + '<path d="M0 -12Q1 -7 5 -4Q0 1 -6 -4Q-1 -7 0 -12Z" fill="#fff1cf"/>'
  + '<path d="M-7 -8Q-5 -6 -3 -8M3 -8Q5 -6 7 -8" fill="none" stroke="#efab32" stroke-width="1.200"/>';

const drawings = {
  /** Olena's cat, black and white as on the cover. */
  cat: `<path d="M70 86Q92 84 88 62Q86 52 79 56" fill="none" ${line(9)}/><path d="M70 86Q92 84 88 62Q86 52 79 56" fill="none" stroke="#172e2c" stroke-width="5.500" stroke-linecap="round"/>`
    + `<path d="M32 52Q22 90 30 92H70Q78 90 68 52Z" fill="#172e2c" ${line()}/><path d="M39 91Q37 64 50 60Q63 64 61 91Z" fill="#fff1cf"/><path d="M42 91V80M58 91V80M50 91V84" fill="none" ${line(1.8)}/>`
    + `<path d="M24 40L25 11L41 21Q50 18 59 21L75 11L76 40Q74 61 50 61T24 40Z" fill="#172e2c" ${line()}/><path d="M30 27V18L37 23ZM70 27V18L63 23Z" fill="#dc3f45"/>`
    + `<path d="M50 24Q53 36 62 43Q68 50 60 56Q50 61 40 56Q32 50 38 43Q47 36 50 24Z" fill="#fff1cf"/><circle cx="37" cy="36" r="5" fill="#efab32"/><circle cx="63" cy="36" r="5" fill="#efab32"/><path d="M37 33V39M63 33V39" ${line(2.4)}/>`
    + `<path d="M46 45H54L50 49Z" fill="#dc3f45" ${line(1.4)}/><path d="M50 49V52M50 52Q46 56 42 53M50 52Q54 56 58 53M21 46L10 44M22 51L11 53M79 46L90 44M78 51L89 49" fill="none" ${line(1.6)}/>`,
  juice: `<image href="${thing('juice')}" width="100" height="100"/>`,
  poppy: `<path d="M50 52Q54 74 48 96" fill="none" ${line(6.4)}/><path d="M50 52Q54 74 48 96" fill="none" stroke="#176353" stroke-width="3.400" stroke-linecap="round"/>`
    + `<path d="M51 84Q62 66 82 66Q78 74 70 76Q72 84 51 90Z" fill="#176353" ${line(2)}/><path d="M50 82Q38 68 22 72Q26 79 32 80Q32 88 49 89Z" fill="#176353" ${line(2)}/>`
    + `<path d="M50 44Q22 40 22 20Q30 6 42 9Q50 2 60 8Q74 5 79 20Q78 40 50 44Z" fill="#ad2136" ${line()}/><path d="M50 40Q12 20 9 38Q4 50 16 58Q26 70 50 62Z" fill="#c02341" ${line()}/>`
    + `<path d="M50 40Q88 20 91 38Q96 50 84 58Q74 70 50 62Z" fill="#c02341" ${line()}/><path d="M50 36Q74 40 77 54Q76 68 64 67Q56 74 48 68Q34 74 25 62Q22 44 50 36Z" fill="#dc3f45" ${line()}/>`
    + `<path d="M50 40Q38 26 34 28Q36 38 50 40Q62 26 66 28Q64 38 50 40Q40 52 38 56Q48 56 50 40Q58 52 62 56Q52 56 50 40Z" fill="#472a23" ${line(2)}/><circle cx="50" cy="40" r="7" fill="#8fb04c" ${line(2)}/><path d="M50 34V46M45 37L55 43M55 37L45 43" ${line(1.2)}/>`,
  village: `<circle cx="104" cy="20" r="9" fill="#dc842c"/><path d="M-34 50Q0 28 44 46Q86 28 134 46V101H-34Z" fill="#29766b" ${line()}/><path d="M-34 76Q46 58 134 74V101H-34Z" fill="#8fb04c" ${line()}/>`
    + `${cottage(12, 57, 0.6)}${cottage(66, 60, 0.75)}<path d="M42 100Q54 90 46 82T56 66" fill="none" ${line(9)}/><path d="M42 100Q54 90 46 82T56 66" fill="none" stroke="#f9e3ae" stroke-width="5.500" stroke-linecap="round"/>${cottage(-18, 95, 1)}`
    + `<path d="M90 95V80" ${line(3)}/><path d="M90 84Q78 80 82 70Q86 58 94 62Q104 64 102 74Q102 84 90 84Z" fill="#176353" ${line(2)}/>`,
};

const painting = (inside: string, ribbon: string) => box(0, 0, 166, 100, '#f9e3ae') + `<rect x="20" y="8" width="126" height="84" fill="#9b4b28" ${line()}/><svg x="27" y="15" width="112" height="70">${inside}</svg><rect x="27" y="15" width="112" height="70" fill="none" ${line(1.6)}/>`
  + (ribbon && put(3, 68, 0.72, parcel(ribbon)));
const floor = box(0, 0, 166, 100, '#f9e3ae') + shape('M-4 78H170V104H-4Z', '#d9a971');
const sleeve = (d: string) => shape(d, 'none', 9) + `<path d="${d}" fill="none" stroke="#176353" stroke-width="6" stroke-linecap="round"/>`;
const sight = (d: string, colour: string) => `<path d="${d}" fill="none" stroke="${colour}" stroke-width="1.800" stroke-dasharray="4 3"/>`;

/** Each scene fills 166 × 100. */
const scenes = {
  photograph: painting(box(0, 0, 112, 70, '#95d5cb') + put(36, 88, 1.85, mum) + put(76, 90, 1.95, dad), ''),
  /** The house without its front wall: the girls are in the hall, Mum is in the next room, Dad is far away at the gate. */
  house: garden + shape('M88 90Q128 88 146 78', 'none', 7) + '<path d="M88 90Q128 88 146 78" fill="none" stroke="#f9e3ae" stroke-width="4"/>'
    + shape('M116 74V60M124 72V59M132 71V58M154 71V58M162 73V59M112 65H134M152 64H168', 'none', 2.2) + put(143, 78, 0.55, dad)
    + shape('M6 92V38H92V92Z', '#fff1cf') + shape('M0 40L20 12H78L98 40Z', '#efab32') + shape('M49 40V92M6 92H92', 'none', 2.6)
    + `<rect x="56" y="48" width="12" height="14" fill="#69c5df" ${line(1.4)}/><rect x="22" y="46" width="11" height="9" fill="#95d5cb" ${line(1.4)}/>`
    + put(18, 91, 0.72, olena) + put(35, 91, 0.72, nina) + put(76, 91, 0.78, mum),
  /** Nina’s hand is on the jug. Nobody can see through the dark glass. */
  jug: floor + shape('M48 84Q40 60 54 46V30H50L58 24H84V46Q98 60 90 84Z', '#29524d', 2.6) + '<path d="M55 78Q49 62 59 50" fill="none" stroke="#6c9a94" stroke-width="3" stroke-linecap="round"/>'
    + shape('M86 40Q110 38 106 58Q104 70 93 70', 'none', 8) + '<path d="M86 40Q110 38 106 58Q104 70 93 70" fill="none" stroke="#29524d" stroke-width="4.500"/>'
    + shape('M170 40L120 46V64L170 72Z', '#2265a2') + shape('M122 47Q104 44 101 50Q99 54 104 55Q99 59 104 61Q101 65 107 65H122Z', '#f7be84')
    + `<path d="M14 50H38L35 84H17Z" fill="#fff9e7" fill-opacity="0.800" ${line()}/>` + shape('M19 56L20 74', 'none', 1.2),
  parcels: floor + put(12, 46, 1, parcel('#dc3f45')) + put(63, 46, 1, parcel('#efab32')) + put(114, 46, 1, parcel('#2265a2')),
  villagePainting: painting(box(0, 0, 112, 70, '#fce098') + put(24, 0, 0.7, drawings.village) + put(62, 34, 0.9, windmill), '#dc3f45'),
  poppyPainting: painting(box(0, 0, 112, 70, '#fce098') + put(21, 0, 0.7, drawings.poppy), '#efab32'),
  /** Olena’s line of sight goes through the window to the step. Nina’s ends at the door. */
  door: garden + box(-15, 0, 119, 100, '#f9e3ae') + shape('M-20 84H104V104H-20Z', '#d9a971') + shape('M104 88H140V104H104Z', '#b9b0a0') + put(110, 87, 1, boot) + put(134, 97, 1, boot)
    + shape('M101 -4H107V14H101ZM101 40H107V48H101Z', '#fff1cf') + `<rect x="102" y="14" width="4" height="26" fill="#c4ebf2" ${line(1.4)}/>` + shape('M101 48H107V88H101Z', '#9b4b28')
    + put(18, 84, 1.25, olena) + shape('M4 84V56M4 68H14V84', 'none', 2.6) + put(74, 84, 1.12, nina) + shape('M90 84V60M90 70H80V84', 'none', 2.6) + shape('M34 84V66M58 84V66M30 65H62', 'none', 3)
    + sight('M28 42L104 30L122 68', '#c02341') + sight('M84 49L99 56', '#2265a2'),
  dad: garden + box(0, 0, 44, 100, '#fff1cf') + shape('M44 -4V84', 'none', 2.6) + `<rect x="10" y="20" width="26" height="68" fill="#9b4b28" ${line()}/><circle cx="31" cy="56" r="2" fill="#efab32"/>` + shape('M-4 88H112V104H-4Z', '#b9b0a0')
    + put(76, 89, 1.8, dad) + sleeve('M88 52Q100 58 103 60') + put(101, 76, 1.1, boot) + sleeve('M64 54Q74 72 94 68') + shape('M92 62L104 66L102 72L90 68Z', '#efab32', 1.6)
    + [[118, 84], [126, 90], [110, 90]].map(([x, y]) => `<circle cx="${x}" cy="${y}" r="2" fill="#472a23"/>`).join(''),
  friends: floor + put(58, 90, 1.85, olena) + put(108, 90, 1.85, nina),
  emptyChest: floor + `<rect x="8" y="8" width="38" height="34" fill="#95d5cb" ${line()}/>` + shape('M27 8V42M8 25H46', 'none', 1.6) + put(40, 90, 1.25, chest),
  /** The bench outside, seen through the window. */
  bench: garden + shape('M52 88V46M116 88V46', 'none', 4.4) + shape('M46 50H122V56H46ZM46 66H122V72H46Z', '#d9a971') + put(74, 66, 1.15, sleepingCat)
    + `<path fill-rule="evenodd" d="M-4 -4H170V104H-4ZM10 10V90H156V10Z" fill="#fff1cf" ${line()}/>` + shape('M10 26H156', 'none', 3.2),
};

/** The drawing stands in the middle of a wide picture, which fills the frame beside a question. */
export const picture = (name: keyof typeof drawings) =>
  `data:image/svg+xml,${encodeURIComponent(
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="-33 0 166 100" width="332" height="200"><rect x="-33" width="166" height="100" fill="#fce098"/>${drawings[name]}</svg>`,
  )}`;

export const view = (name: keyof typeof scenes) =>
  `data:image/svg+xml,${encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 166 100" width="400" height="241">${scenes[name]}</svg>`)}`;

/** The house stands alone in the hall scene, large enough for Dad at the gate, and returns small in the evening. */
export const house = {
  width: 166, height: 100, svg: scenes.house, src: view('house'),
  alt: 'A house without its front wall. Two young women are in the hall and a woman in red is in the next room. A man with a beard is far away at the garden gate.',
};
