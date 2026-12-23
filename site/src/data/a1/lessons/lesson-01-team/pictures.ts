/** Flat drawings made for this lesson. Each one is a picture address an exercise can use. */
const picture = (width: number, height: number, body: string) =>
  `data:image/svg+xml,${encodeURIComponent(
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${width} ${height}" width="${width * 2}" height="${height * 2}">${body}</svg>`,
  )}`;

const legs = (color: string) => `<path d="M-6 0V-24M6 0V-24" stroke="${color}" stroke-width="6" stroke-linecap="round"/>`;
const face = '<circle cy="-71" r="11" fill="#f3c9a5"/><circle cx="-4" cy="-72" r="1.3"/><circle cx="4" cy="-72" r="1.3"/><path d="M-4 -67Q0 -63 4 -67" fill="none" stroke="#7a3b22" stroke-width="1.5"/>';
const arm = (up: boolean, side: number, color: string) =>
  `<path d="M${side * 11} -54${up ? `L${side * 24} -78` : `L${side * 17} -32`}" stroke="${color}" stroke-width="7" stroke-linecap="round"/>`;

const woman = (dress: string, hair: string, wave = false) =>
  `<path d="M-14 -73A14 14 0 0 1 14 -73V-50H-14Z" fill="${hair}"/>${legs('#5b4636')}${arm(false, -1, dress)}${arm(wave, 1, dress)}<path d="M-10 -59H10L19 -18H-19Z" fill="${dress}"/>${face}<path d="M-11 -73Q-3 -86 11 -74Q4 -80 -11 -73Z" fill="${hair}"/>`;
const mum = woman('#c62828', '#5a3422');
const dad = `${legs('#2b3f5c')}${arm(false, -1, '#1f6fb5')}${arm(false, 1, '#1f6fb5')}<rect x="-13" y="-60" width="26" height="39" rx="5" fill="#1f6fb5"/>${face}<path d="M-11 -72Q-12 -86 0 -85T11 -72Q6 -79 -11 -72Z" fill="#3a2a20"/><path d="M-6 -68Q0 -72 6 -68Q0 -66 -6 -68Z" fill="#3a2a20"/>`;
const poppy = '<path d="M0 0Q-5 -28 0 -52M-1 -18Q-18 -20 -20 -34Q-6 -32 -1 -18" fill="#3f8f4a" stroke="#2f7a3c" stroke-width="3"/><path d="M0 -52C-28 -48 -30 -80 -9 -80C-4 -88 6 -88 10 -80C30 -80 28 -48 0 -52Z" fill="#e0322b"/><circle cy="-65" r="7" fill="#26201f"/>';
const figures = { mum, dad, poppy };
export type Figure = keyof typeof figures;

const at = (x: number, y: number, scale: number, body: string) => `<g transform="translate(${x} ${y}) scale(${scale})">${body}</g>`;
const label = (x: number, y: number, text: string) =>
  `<text x="${x}" y="${y}" text-anchor="middle" font-family="sans-serif" font-size="12" font-weight="700" fill="#263238">${text}</text>`;
const you = '<circle cy="-71" r="12" fill="#546e7a"/><path d="M-19 0V-44Q-17 -58 0 -58T19 -44V0Z" fill="#546e7a"/>';

/** “Here” is beside you at the front. “There” is far away, by the house. */
export const scene = ({ here, there }: { here?: Figure; there?: Figure }) =>
  picture(320, 150, [
    '<rect width="320" height="150" rx="10" fill="#dff1fb"/><path d="M0 74Q120 56 320 68V140Q320 150 310 150H10Q0 150 0 140Z" fill="#a9d18e"/>',
    '<path d="M60 150Q190 118 262 74H274Q222 124 150 150Z" fill="#f0dfb6"/>',
    '<path d="M274 72V46L292 32L310 46V72Z" fill="#fff8e6" stroke="#8d6e63" stroke-width="2"/><path d="M270 47L292 29L314 47Z" fill="#b5562f"/><rect x="287" y="54" width="10" height="18" fill="#8d6e63"/>',
    there ? at(246, 80, there === 'poppy' ? 0.6 : 0.52, figures[there]) : '',
    at(42, 136, 1.05, you),
    label(42, 147, 'you'),
    here ? at(104, 140, 1.12, figures[here]) : '',
  ].join(''));

/** One person or thing, close up. */
export const closeUp = (figure: Figure) =>
  picture(90, 100, `<rect width="90" height="100" rx="10" fill="#fff3d6"/>${at(45, 96, 0.98, figures[figure])}`);

const tree = (x: number, scale: number) =>
  at(x, 104, scale, '<rect x="-4" y="-30" width="8" height="30" fill="#795548"/><circle cy="-48" r="26" fill="#5fa463"/>');
export const park = picture(320, 150, [
  '<rect width="320" height="150" rx="10" fill="#dff1fb"/><path d="M0 98Q160 84 320 98V140Q320 150 310 150H10Q0 150 0 140Z" fill="#a9d18e"/>',
  tree(34, 1.1), tree(290, 0.95), tree(246, 0.6),
  at(122, 142, 1.15, woman('#00796b', '#d8a24a', true)),
  `<g transform="translate(206 142) scale(-1.15 1.15)">${woman('#6a1b9a', '#33241c', true)}</g>`,
].join(''));
