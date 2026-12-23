/** Small drawings made for this lesson, in the line and colours of the prints in trail-post/art/scenes. Each one is a picture address an exercise can use. */
const picture = (width: number, height: number, body: string) =>
  `data:image/svg+xml,${encodeURIComponent(
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${width} ${height}" width="${width * 2}" height="${height * 2}">${body}</svg>`,
  )}`;
const letters = (x: number, y: number, size: number, text: string, fill: string) =>
  `<text x="${x}" y="${y}" text-anchor="middle" font-family="Arial, sans-serif" font-size="${size}" font-weight="700" letter-spacing="1.5" fill="${fill}">${text}</text>`;

const line = (width = 2) => `stroke="#472a23" stroke-width="${width}" stroke-linejoin="round" stroke-linecap="round"`;

/** Street signs: a board over a door, one look for each place. */
const looks = {
  taxi: ['#efab32', '#472a23'], metro: ['#2265a2', '#fff1cf'], theatre: ['#ad2136', '#fff1cf'],
  restaurant: ['#176353', '#fff1cf'], cafe: ['#63342b', '#fff1cf'],
} as const;
export type Sign = keyof typeof looks;
const wall = (fill: string) => `<rect x="36" y="46" width="128" height="62" fill="${fill}" ${line()}/>`;
const door = `<rect x="80" y="60" width="40" height="48" fill="#9b4b28" ${line()}/><path d="M87 84V70Q100 60 113 70V84Z" fill="#29766b" ${line(1.4)}/><circle cx="113" cy="93" r="2" fill="#efab32"/>`;
const pane = (x: number) => `<rect x="${x}" y="64" width="26" height="27" fill="#29766b" ${line()}/><path d="M${x + 13} 65V90M${x + 1} 77H${x + 25}" stroke="#fff1cf" stroke-width="1.500"/><path d="M${x - 2} 93H${x + 28}" stroke="#bd4021" stroke-width="3.500"/>`;
const fronts: Record<Sign, string> = {
  taxi: `<path d="M34 102V86Q34 80 44 79L60 62H122L142 79Q166 81 166 90V102Z" fill="#efab32" ${line()}/><path d="M64 79L74 68H92V79ZM98 79V68H117L130 79Z" fill="#fff1cf" ${line(1.5)}/><circle cx="64" cy="102" r="9" fill="#472a23"/><circle cx="138" cy="102" r="9" fill="#472a23"/><circle cx="64" cy="102" r="3.500" fill="#fff1cf"/><circle cx="138" cy="102" r="3.500" fill="#fff1cf"/>`,
  metro: `<path d="M56 108V66Q56 56 66 56H134Q144 56 144 66V108Z" fill="#f9e3ae" ${line()}/><path d="M66 108V70H134V108Z" fill="#172e2c"/><path d="M72 108L88 78H112L128 108Z" fill="#6ca4b9"/><path d="M76 102H124M80 95H120M84 88H116M88 82H112" stroke="#172e2c" stroke-width="2"/>`,
  theatre: `<path d="M44 108V58H156V108Z" fill="#fff1cf" ${line()}/><path d="M54 107V59M70 107V59M130 107V59M146 107V59" stroke="#f0c98a" stroke-width="7"/><path d="M80 108V74Q100 56 120 74V108Z" fill="#ad2136" ${line()}/><path d="M100 66V107" stroke="#efab32" stroke-width="2"/>`,
  restaurant: wall('#f7dda4') + door + pane(45) + pane(129),
  cafe: wall('#dc842c') + `<rect x="60" y="56" width="80" height="46" fill="#29766b" ${line()}/><path d="M80 72H114V84Q114 97 97 97T80 84Z" fill="#fff1cf" ${line()}/><path d="M114 76Q125 75 123 83T112 89M91 68Q87 64 91 60M103 68Q99 64 103 60" fill="none" stroke="#fff1cf" stroke-width="2.600" stroke-linecap="round"/>`,
};
/** `plain` leaves out the building, so the picture does not answer a question about the word. */
export const sign = (kind: Sign, text: string, plain = false) => {
  const [board, ink] = looks[kind];
  return picture(200, 120, [
    '<rect width="200" height="120" fill="#85ccca"/><path d="M0 108H200V120H0Z" fill="#f9e3ae"/><path d="M0 108H200" stroke="#472a23" stroke-width="2"/>',
    plain ? `<path d="M52 107V46M148 107V46" ${line(8)}/><path d="M52 107V46M148 107V46" stroke="#9b4b28" stroke-width="4"/>` : fronts[kind],
    `<rect x="22" y="12" width="156" height="36" rx="5" fill="${board}" ${line(2.6)}/><rect x="25.5" y="15.5" width="149" height="29" rx="3" fill="none" stroke="#efab32"/>`,
    letters(100, 38, text.length > 7 ? 20 : 24, text, ink),
  ].join(''));
};

const things = {
  juice: `<path d="M29 24H71L65 90H35Z" fill="#fff1cf" ${line(2.6)}/><path d="M32 40H68L64 87H36Z" fill="#dc842c"/><path d="M32 40H68L67 48H33Z" fill="#efab32"/><path d="M53 66L64 12L77 8" fill="none" ${line(6.4)}/><path d="M53 66L64 12L77 8" fill="none" stroke="#c02341" stroke-width="3.400" stroke-linecap="round" stroke-linejoin="round"/><circle cx="31" cy="27" r="15" fill="#efab32" ${line(2.4)}/><circle cx="31" cy="27" r="11" fill="#fff1cf"/><path d="M31 18V36M22 27H40M24.500 20.500L37.500 33.500M37.500 20.500L24.500 33.500" stroke="#dc842c" stroke-width="3"/>`,
  cheese: `<path d="M9 60L68 24Q90 32 91 52L9 62Z" fill="#fce098" ${line(2.6)}/><path d="M9 61L91 52V80L9 84Z" fill="#efab32" ${line(2.6)}/><g fill="#dc842c" ${line(1.8)}><circle cx="28" cy="73" r="5.500"/><circle cx="53" cy="67" r="4"/><circle cx="73" cy="70" r="6.500"/><ellipse cx="62" cy="42" rx="7.500" ry="4.200"/></g>`,
  soup: `<path d="M9 50H91Q89 86 50 86T9 50Z" fill="#fff1cf" ${line(2.6)}/><path d="M14 65L22 72L30 64L38 73L46 65L54 73L62 64L70 73L78 64L86 65" fill="none" stroke="#176353" stroke-width="3.200" stroke-linejoin="round"/><ellipse cx="50" cy="50" rx="41" ry="11" fill="#f7dda4" ${line(2.6)}/><ellipse cx="50" cy="51" rx="34" ry="7.500" fill="#dc842c" ${line(1.6)}/><circle cx="38" cy="51" r="3" fill="#176353"/><circle cx="54" cy="49" r="3" fill="#fce098"/><circle cx="65" cy="52" r="2.600" fill="#176353"/><path d="M36 34Q30 26 37 17M50 32Q44 24 51 14M64 34Q58 26 65 17" fill="none" stroke="#9b4b28" stroke-width="3" stroke-linecap="round"/>`,
  cat: `<path d="M72 80Q95 74 87 48" fill="none" ${line(12)}/><path d="M72 80Q95 74 87 48" fill="none" stroke="#dc842c" stroke-width="7.500" stroke-linecap="round"/><path d="M28 91Q20 60 50 58Q80 60 72 91Z" fill="#efab32" ${line(2.6)}/><path d="M40 90Q38 68 50 67Q62 68 60 90Z" fill="#fff1cf"/><path d="M27 14L39 25H61L73 14L77 41Q74 62 50 62T23 41Z" fill="#efab32" ${line(2.6)}/><path d="M31 22L37 29L29 33ZM69 22L63 29L71 33Z" fill="#ff9e84"/><path d="M50 26V34M43 27L45 34M57 27L55 34M25 43L33 44M75 43L67 44" stroke="#9b4b28" stroke-width="3" stroke-linecap="round"/><path d="M50 47Q40 44 37 52Q40 60 50 60Q60 60 63 52Q60 44 50 47Z" fill="#fff1cf"/><ellipse cx="39" cy="42" rx="4.400" ry="4.800" fill="#fff1cf" ${line(1.4)}/><ellipse cx="61" cy="42" rx="4.400" ry="4.800" fill="#fff1cf" ${line(1.4)}/><circle cx="39.500" cy="42.500" r="2.300" fill="#176353"/><circle cx="60.500" cy="42.500" r="2.300" fill="#176353"/><path d="M47 48H53L50 51.500Z" fill="#9b4b28"/><path d="M50 51V53M50 53Q46 57 43 53M50 53Q54 57 57 53M34 51L19 48M34 54L20 57M66 51L81 48M66 54L80 57" fill="none" ${line(1.5)}/>`,
  whale: `<path d="M8 62Q8 32 42 32Q66 32 76 52Q80 57 83 48Q72 42 72 30Q83 30 87 39Q91 30 99 32Q99 45 90 50Q88 84 56 84H34Q8 84 8 62Z" fill="#2265a2" ${line(2.6)}/><path d="M10 65Q30 76 60 69Q58 82 36 82Q12 82 10 65Z" fill="#fff1cf"/><path d="M10 65Q30 76 60 69" fill="none" ${line(1.6)}/><circle cx="25" cy="54" r="4" fill="#fff1cf"/><circle cx="25.500" cy="54.500" r="2" fill="#172e2c"/><path d="M42 30V20M42 20Q36 10 28 18M42 20Q48 10 56 18" fill="none" stroke="#fff1cf" stroke-width="4" stroke-linecap="round"/><path d="M0 80Q12 73 25 80T50 80T75 80T100 80V100H0Z" fill="#69c5df"/><path d="M0 80Q12 73 25 80T50 80T75 80T100 80M8 90Q16 86 24 90M44 91Q52 87 60 91M76 90Q84 86 92 90" fill="none" stroke="#2265a2" stroke-width="2" stroke-linecap="round"/>`,
};
export type Thing = keyof typeof things;
export const thing = (name: Thing) => picture(100, 100, `<rect width="100" height="100" fill="${name === 'whale' ? '#85ccca' : '#fce098'}"/>${things[name]}`);
