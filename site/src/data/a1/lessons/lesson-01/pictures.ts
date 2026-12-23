/** Flat drawings made for this lesson. Each one is a picture address an exercise can use. */
const picture = (width: number, height: number, body: string) =>
  `data:image/svg+xml,${encodeURIComponent(
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${width} ${height}" width="${width * 2}" height="${height * 2}">${body}</svg>`,
  )}`;
const at = (x: number, y: number, scale: number, body: string) => `<g transform="translate(${x} ${y}) scale(${scale})">${body}</g>`;
const letters = (x: number, y: number, size: number, text: string, fill: string) =>
  `<text x="${x}" y="${y}" text-anchor="middle" font-family="Arial, sans-serif" font-size="${size}" font-weight="700" letter-spacing="1.5" fill="${fill}">${text}</text>`;

/** Street signs: a board over a door, one look for each place. */
const looks = {
  taxi: ['#f6c945', '#1c1c1c'], metro: ['#1565c0', '#ffffff'], theatre: ['#7b1f3a', '#ffe9b0'],
  restaurant: ['#23412f', '#fff3d6'], cafe: ['#6d4428', '#fff3d6'],
} as const;
export type Sign = keyof typeof looks;
const door = '<rect x="78" y="58" width="44" height="52" fill="#6d4c41"/><rect x="83" y="63" width="34" height="26" fill="#bfe3f5"/><circle cx="116" cy="94" r="2" fill="#f6c945"/>';
const fronts: Record<Sign, string> = {
  taxi: '<path d="M36 100V84Q36 78 46 78L60 64H122L140 78Q166 80 166 88V100Z" fill="#f6c945"/><path d="M66 78L74 69H93V78ZM98 78V69H117L128 78Z" fill="#dff1fb"/><circle cx="64" cy="101" r="9" fill="#333"/><circle cx="138" cy="101" r="9" fill="#333"/>',
  metro: '<path d="M56 110V66Q56 56 66 56H134Q144 56 144 66V110Z" fill="#cfd8dc"/><path d="M64 110V72H136V110Z" fill="#37474f"/><path d="M70 110L88 78H112L130 110Z" fill="#90a4ae"/><path d="M76 103H124M80 96H120M84 89H116M88 82H112" stroke="#37474f" stroke-width="2"/>',
  theatre: '<path d="M44 110V60H156V110Z" fill="#f3e3c3"/><path d="M52 110V60M70 110V60M130 110V60M148 110V60" stroke="#c9b48a" stroke-width="7"/><path d="M80 110V72Q100 56 120 72V110Z" fill="#7b1f3a"/><path d="M100 64V110" stroke="#f6c945" stroke-width="2"/>',
  restaurant: `<rect x="40" y="52" width="120" height="58" fill="#e8d6bd"/>${door}<rect x="46" y="66" width="25" height="26" fill="#bfe3f5"/><rect x="129" y="66" width="25" height="26" fill="#bfe3f5"/>`,
  cafe: '<rect x="40" y="52" width="120" height="58" fill="#f3e3c3"/><path d="M78 72H116V88Q116 102 97 102T78 88Z" fill="#fff" stroke="#6d4428" stroke-width="3"/><path d="M116 76Q128 76 126 85T113 92" fill="none" stroke="#6d4428" stroke-width="3"/><path d="M88 66Q84 60 89 55M100 66Q96 60 101 55" fill="none" stroke="#a1887f" stroke-width="2.5" stroke-linecap="round"/>',
};
/** `plain` leaves out the building, so the picture does not answer a question about the word. */
export const sign = (kind: Sign, text: string, plain = false) => {
  const [board, ink] = looks[kind];
  return picture(200, 120, [
    '<rect width="200" height="120" rx="10" fill="#dff1fb"/><path d="M0 108H200V110Q200 120 190 120H10Q0 120 0 110Z" fill="#b0bec5"/>',
    plain ? '<path d="M52 110V46M148 110V46" stroke="#78909c" stroke-width="6"/>' : fronts[kind],
    `<rect x="22" y="12" width="156" height="36" rx="5" fill="${board}" stroke="#00000033" stroke-width="2"/>`,
    letters(100, 38, text.length > 7 ? 20 : 24, text, ink),
  ].join(''));
};

const things = {
  juice: '<path d="M30 22H70L65 88H35Z" fill="#ffffffaa" stroke="#90a4ae" stroke-width="2.5"/><path d="M32 38H68L64 85H36Z" fill="#fb8c00"/><path d="M54 60L66 8L76 5" fill="none" stroke="#e53935" stroke-width="4" stroke-linecap="round"/><circle cx="33" cy="26" r="13" fill="#ffb74d" stroke="#fb8c00" stroke-width="3"/><path d="M33 15V37M22 26H44M25 18L41 34M41 18L25 34" stroke="#fff3e0" stroke-width="1.5"/>',
  cheese: '<path d="M10 62L70 26Q90 34 90 52V56L10 66Z" fill="#ffe082"/><path d="M10 64L90 54V80H10Z" fill="#ffc93c"/><circle cx="30" cy="72" r="5" fill="#e8a317"/><circle cx="54" cy="66" r="4" fill="#e8a317"/><circle cx="72" cy="72" r="6" fill="#e8a317"/><ellipse cx="62" cy="44" rx="7" ry="4" fill="#f2b632"/>',
  soup: '<path d="M10 50H90Q88 84 50 84T10 50Z" fill="#1e88e5"/><ellipse cx="50" cy="50" rx="40" ry="10" fill="#e3f2fd"/><ellipse cx="50" cy="51" rx="34" ry="7" fill="#ef8354"/><circle cx="40" cy="51" r="3" fill="#66bb6a"/><circle cx="56" cy="49" r="3" fill="#ffca28"/><circle cx="63" cy="53" r="2.5" fill="#66bb6a"/><path d="M36 34Q31 26 37 18M50 34Q45 26 51 18M64 34Q59 26 65 18" fill="none" stroke="#90a4ae" stroke-width="3" stroke-linecap="round"/>',
  cat: '<path d="M72 74Q94 70 88 46" fill="none" stroke="#f0963c" stroke-width="8" stroke-linecap="round"/><ellipse cx="50" cy="70" rx="26" ry="21" fill="#f0963c"/><path d="M27 20L35 34H65L73 20L75 44Q74 58 50 58T25 44Z" fill="#f0963c"/><path d="M31 27L35 36H41ZM69 27L65 36H59Z" fill="#f8c9a0"/><ellipse cx="50" cy="74" rx="13" ry="14" fill="#fde3c8"/><circle cx="40" cy="42" r="3.2"/><circle cx="60" cy="42" r="3.2"/><path d="M47 48H53L50 51ZM50 51V53M50 53Q46 56 43 53M50 53Q54 56 57 53" fill="#7a3b22" stroke="#7a3b22" stroke-width="1.4"/><path d="M34 48L20 45M34 51L21 53M66 48L80 45M66 51L79 53" stroke="#7a3b22" stroke-width="1.2"/>',
  whale: '<path d="M0 74Q12 68 25 74T50 74T75 74T100 74V92Q100 100 92 100H8Q0 100 0 92Z" fill="#64b5f6"/><path d="M8 62Q8 34 42 34Q68 34 76 54Q80 60 84 48Q74 42 74 32Q84 32 88 40Q92 32 100 34Q100 46 90 50Q88 80 56 80H34Q8 80 8 62Z" fill="#37699b"/><path d="M9 66Q30 76 58 70Q56 80 36 80Q12 80 9 66Z" fill="#dcebf7"/><circle cx="24" cy="56" r="2.8" fill="#fff"/><circle cx="24" cy="56" r="1.5"/><path d="M42 32V22M42 22Q36 14 30 20M42 22Q48 14 54 20" fill="none" stroke="#64b5f6" stroke-width="3.5" stroke-linecap="round"/>',
};
export type Thing = keyof typeof things;
export const thing = (name: Thing) => picture(100, 100, `<rect width="100" height="100" rx="10" fill="${name === 'whale' ? '#dff1fb' : '#fff3d6'}"/>${things[name]}`);

const legs = (color: string) => `<path d="M-6 0V-24M6 0V-24" stroke="${color}" stroke-width="6" stroke-linecap="round"/>`;
const face = '<circle cy="-71" r="11" fill="#f3c9a5"/><circle cx="-4" cy="-72" r="1.3"/><circle cx="4" cy="-72" r="1.3"/><path d="M-4 -67Q0 -63 4 -67" fill="none" stroke="#7a3b22" stroke-width="1.5"/>';
const arm = (up: boolean, side: number, color: string) =>
  `<path d="M${side * 11} -54${up ? `L${side * 24} -78` : `L${side * 17} -32`}" stroke="${color}" stroke-width="7" stroke-linecap="round"/>`;
const woman = (dress: string, hair: string, wave = false) =>
  `<path d="M-14 -73A14 14 0 0 1 14 -73V-50H-14Z" fill="${hair}"/>${legs('#5b4636')}${arm(false, -1, dress)}${arm(wave, 1, dress)}<path d="M-10 -59H10L19 -18H-19Z" fill="${dress}"/>${face}<path d="M-11 -73Q-3 -86 11 -74Q4 -80 -11 -73Z" fill="${hair}"/>`;
const tree = (x: number, scale: number) =>
  at(x, 104, scale, '<rect x="-4" y="-30" width="8" height="30" fill="#795548"/><circle cy="-48" r="26" fill="#5fa463"/>');
export const park = picture(320, 150, [
  '<rect width="320" height="150" rx="10" fill="#dff1fb"/><path d="M0 98Q160 84 320 98V140Q320 150 310 150H10Q0 150 0 140Z" fill="#a9d18e"/>',
  tree(34, 1.1), tree(290, 0.95), tree(246, 0.6),
  at(122, 142, 1.15, woman('#00796b', '#d8a24a', true)),
  `<g transform="translate(206 142) scale(-1.15 1.15)">${woman('#6a1b9a', '#33241c', true)}</g>`,
].join(''));
