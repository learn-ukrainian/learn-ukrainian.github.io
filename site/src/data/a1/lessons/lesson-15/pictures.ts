import type { DrawnScene } from '../../../../trail-post/lesson/lesson';

// Shared silhouettes keep the objects recognisable on the table and on individual cards.
const repeat = (count: number, draw: (i: number) => string) => Array.from({ length: count }, (_, i) => draw(i)).join('');
const at = (x: number, y: number, angle: number, shape: string, scale = 1) =>
  `<g transform="translate(${x} ${y}) rotate(${angle}) scale(${scale})">${shape}</g>`;
const outline = 'stroke="#492e27" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"';
const flower = `<g fill="#fff1cf" stroke="none">${repeat(8, i => at(0, 0, i * 45, '<path d="M0 -21 Q-10 -12 0 -3 Q10 -12 0 -21"/>'))}
  <circle r="5" fill="#efab32"/></g>`;
const notebook = `<rect x="-45" y="-55" width="91" height="117" rx="5" fill="#fff1cf"/>
  <rect x="-45" y="-59" width="91" height="116" rx="4" fill="#29766b"/>
  ${repeat(10, i => at(-45, -49 + i * 11, 0, '<path d="M0 0 q-14 -7 -10 3 q2 4 14 2" fill="none"/>'))}
  <path d="M-25 -37 H30 V-4 H-25Z" fill="#fff1cf"/><path d="M-16 -23 H21 M-16 -15 H12" stroke-width="1.5"/>
  ${at(3, 27, 0, flower, .85)}`;
const pen = `<rect x="-9" y="-67" width="18" height="119" rx="6" fill="#bd4021"/>
  <path d="M-8 51 L0 72 L8 51Z M-9 -18 H9 V-11 H-9Z" fill="#efab32"/>
  <path d="M-3 -57 V-31 M-3 0 V40" stroke="#ffe0a2" stroke-width="3"/>
  <path d="M5 -57 Q18 -62 15 -47 L14 -23" fill="none"/><circle cy="72" r="1.5"/>`;
const pencil = `<rect x="-9" y="-68" width="18" height="117" rx="2" fill="#efab32"/>
  <path d="M-9 -68 Q0 -78 9 -68 V-54 H-9Z" fill="#e58764"/>
  <path d="M-9 -56 H9 V-47 H-9Z" fill="#85ccca"/><path d="M-3 -46 V47 M4 -46 V47" stroke-width="1.5"/>
  <path d="M-9 49 Q-5 43 0 49 Q5 43 9 49 L0 74Z" fill="#ffdfa1"/><path d="M-3 66 H3 L0 74Z"/>`;
const binding = (colour: string, face: string) => `<path d="M-49 -48 Q-55 -41 -52 49 Q-52 62 -39 62 H51 V-48Z" fill="${colour}"/>
  <path d="M-42 45 H50 V58 H-42 Q-56 52 -42 45Z" fill="#fff1cf"/><path d="M-37 52 H46" stroke-width="1"/>
  <path d="M-52 50 Q-51 44 -42 44 H51 V-63 H-40 Q-52 -63 -52 -51Z" fill="${colour}"/>
  <path d="M-37 -62 V43" opacity=".55"/>${face}`;
const book = binding('#2265a2', `<path d="M-26 -51 H40 V32 H-26Z" fill="none" stroke="#efab32"/>
  ${at(7, -11, 0, flower, 1.25)}<path d="M21 51 V75 L29 68 L37 75 V51" fill="#bd4021"/>`);
const dictionary = binding('#963e26', `<text x="-28" y="-13" font-size="24" font-weight="bold" fill="#fff1cf" stroke="none">А–Я</text>
  <path d="M-25 2 H23 M-25 9 H10" stroke="#efab32"/>
  ${['А','Б','В','Г'].map((l,i) => at(47, -52 + 24*i, 0, `<rect width="22" height="23" rx="3" fill="#ffda86"/><text x="5" y="17" font-size="16" stroke="none">${l}</text>`)).join('')}`);
const textbook = binding('#efab32', `<rect x="-27" y="-48" width="66" height="77" rx="3" fill="#fff1cf"/>
  <text x="-21" y="-27" font-size="16" font-weight="bold" stroke="none">1 + 2 =</text>
  ${repeat(3, i => at(-16, -12 + 15*i, 0, '<circle r="4" fill="none"/><path d="M12 0 H42" stroke-width="2"/>'))}
  <path d="M-21 17 l5 5 9 -12" stroke="#176353" fill="none"/>`);
const objects = { pen, dictionary, notebook, book, pencil, textbook };
export type ObjectName = keyof typeof objects;

export function picture(name: ObjectName) {
  const shape = at(120, 86, name === 'pen' || name === 'pencil' ? 42 : -9, objects[name]);
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 176" fill="#492e27">
    <rect width="240" height="176" fill="#fff1cf"/><ellipse cx="123" cy="148" rx="72" ry="12" fill="#edce9a"/>
    <g ${outline}>${shape}</g></svg>`;
  return 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svg);
}

const photograph = `<rect width="122" height="98" fill="#fff9e4"/>
  <path d="M8 8 H114 V80 H8Z" fill="#85ccca"/><circle cx="87" cy="30" r="14" fill="#efab32"/>
  <path d="M8 61 L36 26 L71 66 L94 47 L114 68 V80 H8Z" fill="#387a62"/>
  <path d="M25 40 L36 26 L50 42 L36 37Z" fill="#fff1cf" stroke="none"/>`;
const handout = `<path d="M0 0 H236 V239 Q193 202 153 240 H0Z" fill="var(--art-milk)"/>
  <path d="M0 120 H236" stroke="#cead73" stroke-dasharray="6 4"/>
  <path d="M22 23 H130" stroke="#bd4021" stroke-width="9"/>
  ${repeat(9, i => at(22, 42+i*19, 0, `<path d="M0 0 H${[180,162,94][i%3]}" stroke="#967451" stroke-width="4"/>`))}
  <path d="M153 240 Q182 230 181 191 Q219 197 236 239 Q199 219 153 240Z" fill="#f3c67d"/>`;
const hand = `<path fill="#d58c59" d="M80 168 L28 122 Q7 117 -4 96 L-17 55 Q-21 39 -5 43 L0 50 L-6 28
  Q-9 16 5 18 L14 34 L5 11 Q4 -3 17 2 L45 48 L35 19 Q35 5 46 12 Q61 30 68 55 L76 86 L136 127Z"/>
  <path d="M0 50 L10 73 M14 34 L25 59 M45 48 L50 60 M29 84 Q31 72 49 73" fill="none"/>
  <path d="M22 130 L83 78 L185 150 L122 204Z" fill="var(--art-deep)"/>
  <path d="M39 142 L99 90 M56 154 L116 102" stroke="#efab32" stroke-width="5"/>`;

export function desk(open: boolean): DrawnScene {
  return {
    width: 640, height: 420,
    alt: open
      ? 'The lifted sheet reveals a blue book and a photo on the table beside the green spiral notebook. The red pen is on the chair.'
      : 'A hand begins to lift a folded sheet on the table. Just a blue corner shows. A chair stands to the right.',
    svg: `<g ${outline}>
      <rect x="-3" y="-3" width="646" height="426" fill="var(--art-sky)"/>
      ${repeat(10,i => at(0, 12+i*45, 0, '<path d="M0 0 H640" stroke="var(--art-deep)" opacity=".25"/>'))}
      ${at(540, 189, 7, `<rect x="-96" y="-113" width="182" height="226" rx="37" fill="var(--art-bark)"/>
        <rect x="-86" y="-107" width="154" height="205" rx="33" fill="var(--art-hill)"/>
        <path d="M79 -117 Q108 0 79 116" stroke="#63342b" stroke-width="19" fill="none"/>
        <rect x="-76" y="-97" width="134" height="185" rx="25" fill="none" stroke="#ffe0a2" stroke-dasharray="4 7"/>
        ${at(-3, -9, 29, pen, 1.12)}`)}
      <rect x="-25" y="16" width="484" height="390" rx="34" fill="var(--art-bark)"/>
      <rect x="-25" y="2" width="484" height="389" rx="34" fill="var(--art-wall)"/>
      ${repeat(6,i => at(0, 40+i*61, 0, '<path d="M0 0 Q98 -9 192 0 T449 0" fill="none" stroke="#b26230" opacity=".35"/>'))}
      ${at(96, 142, -12, notebook, 1.38)}
      ${at(110, 301, 65, pencil, 1.18)}
      ${at(298, 121, 8, book, 1.45)}
      ${at(224, 199, -7, photograph, 1.12)}
      ${open ? at(-169, -148, -8, handout) : at(198, 50, -3, handout, 1.12)}
      ${open ? at(26, 92, 116, hand) : at(389, 280, 1, hand)}
    </g>`,
  };
}
