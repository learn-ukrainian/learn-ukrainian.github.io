/** The signs and small pictures of lesson 4, in the line and colours of lesson 1. Original drawings for Learn Ukrainian. */
const ink = '#472a23';
const line = (width = 2.6) => `stroke="${ink}" stroke-width="${width}" stroke-linejoin="round" stroke-linecap="round"`;
const picture = (width: number, height: number, body: string, scale = 2) =>
  `data:image/svg+xml,${encodeURIComponent(
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${width} ${height}" width="${width * scale}" height="${height * scale}">${body}</svg>`,
  )}`;

/* ---------- Things: each fills a square of 100 ---------- */
const spot = (places: [number, number, number, number][]) => places.map(([x, y, rx, turn]) =>
  `<ellipse cx="${x}" cy="${y}" rx="${rx}" ry="1.700" transform="rotate(${turn} ${x} ${y})" fill="#63342b"/>`).join('');
const grain = (places: [number, number, number][]) => places.map(([x, y, turn]) =>
  `<ellipse cx="${x}" cy="${y}" rx="4.600" ry="1.900" transform="rotate(${turn} ${x} ${y})" fill="#fffaf0" ${line(1.1)}/>`).join('');
const things = {
  bread: `<path d="M8 62Q6 38 30 34Q50 28 72 34Q95 38 92 62Q92 80 78 80H22Q8 80 8 62Z" fill="#dc842c" ${line()}/><path d="M11 66Q12 76 24 76H76Q88 76 89 66Q88 72 76 72H24Q12 72 11 66Z" fill="#9b4b28"/>`
    + `<g fill="#fce098" ${line(1.8)}><path d="M24 40Q34 46 32 60Q22 54 24 40Z"/><path d="M44 36Q54 43 52 58Q41 51 44 36Z"/><path d="M64 37Q74 44 72 59Q61 52 64 37Z"/></g>`,
  tooth: `<path d="M50 24Q38 12 24 18Q10 26 16 48Q22 60 24 76Q26 92 34 90Q40 88 41 74Q43 62 50 62T59 74Q60 88 66 90Q74 92 76 76Q78 60 84 48Q90 26 76 18Q62 12 50 24Z" fill="#fffaf0" ${line()}/>`
    + `<path d="M50 24Q56 29 63 29" fill="none" ${line(2)}/><path d="M23 40Q20 28 30 25" fill="none" stroke="#69c5df" stroke-width="4" stroke-linecap="round"/>`,
  mushroom: `<path d="M38 48Q42 66 34 84Q50 92 66 84Q58 66 62 48Z" fill="#fff1cf" ${line()}/><path d="M8 50Q8 14 50 12Q92 14 92 50Q72 58 50 57T8 50Z" fill="#9b4b28" ${line()}/><path d="M8 50Q30 44 50 44T92 50Q72 58 50 57T8 50Z" fill="#efab32" ${line(2)}/>`
    + `<path d="M22 34Q28 22 42 20" fill="none" stroke="#dc842c" stroke-width="4" stroke-linecap="round"/><path d="M20 92Q22 80 14 74M28 92Q29 82 32 78M70 92Q70 82 76 76M80 92Q80 84 88 80M8 92H92" fill="none" stroke="#176353" stroke-width="3.400" stroke-linecap="round"/>`,
  rice: `<path d="M16 50Q18 24 50 20Q82 24 84 50Z" fill="#fffaf0" ${line()}/>${grain([[34, 38, -30], [46, 30, 15], [58, 34, -40], [68, 42, 30], [50, 42, 5], [26, 47, 20], [40, 47, -15], [60, 47, 10], [76, 47, -25]])}`
    + `<path d="M8 50H92Q90 74 68 84V90H32V84Q10 74 8 50Z" fill="#2265a2" ${line()}/><path d="M15 61H85" stroke="#fff1cf" stroke-width="3"/><path d="M22 70L28 64L34 70L40 64L46 70L52 64L58 70L64 64L70 70L76 64" fill="none" stroke="#efab32" stroke-width="2.600" stroke-linejoin="round"/>`,
  lynx: `<g transform="translate(5 10) scale(.9)"><path d="M22 42L18 12L38 27ZM78 42L82 12L62 27Z" fill="#dc842c" ${line()}/><path d="M18 14L15 2M82 14L85 2" ${line(4)}/><path d="M24 34L22 20L33 28ZM76 34L78 20L67 28Z" fill="#fff1cf"/>`
    + `<path d="M50 24Q72 22 80 44L90 70L74 70Q66 86 50 86T26 70L10 70L20 44Q28 22 50 24Z" fill="#efab32" ${line()}/><path d="M20 58L10 70L26 70Q30 80 38 83Q26 72 20 58ZM80 58L90 70L74 70Q70 80 62 83Q74 72 80 58Z" fill="#fff1cf" ${line(1.6)}/>`
    + `${spot([[42, 33, 3, 70], [50, 31, 3.4, 90], [58, 33, 3, 110], [30, 44, 2.6, 50], [70, 44, 2.6, 130], [26, 54, 2.4, 20], [74, 54, 2.4, 160]])}<path d="M50 58Q62 60 60 70Q50 80 40 70Q38 60 50 58Z" fill="#fff1cf"/>`
    + `<path d="M30 50Q37 43 44 51Q37 56 30 50ZM70 50Q63 43 56 51Q63 56 70 50Z" fill="#8fb04c" ${line(2)}/><path d="M37 47V53M63 47V53" ${line(2.4)}/><path d="M45 60H55L50 66Z" fill="#bd4021" ${line(1.6)}/><path d="M50 66V70M50 70Q45 75 40 71M50 70Q55 75 60 71M36 66L22 63M36 70L23 71M64 66L78 63M64 70L77 71" fill="none" ${line(1.5)}/></g>`,
  roll: `<path d="M12 58Q12 26 50 24Q88 26 88 58Q88 76 68 78H32Q12 76 12 58Z" fill="#dc842c" ${line()}/><path d="M14 62Q18 73 34 73H66Q82 73 86 62Q86 76 68 76H32Q14 76 14 62Z" fill="#9b4b28"/>`
    + `<path d="M24 44Q30 33 44 31" fill="none" stroke="#fce098" stroke-width="4.500" stroke-linecap="round"/><path d="M34 60Q48 38 70 38M30 66Q50 54 76 52" fill="none" ${line(2)}/><g fill="#fff1cf" ${line(1)}><ellipse cx="54" cy="34" rx="3" ry="1.800"/><ellipse cx="60" cy="46" rx="3" ry="1.800" transform="rotate(-20 60 46)"/><ellipse cx="46" cy="52" rx="3" ry="1.800" transform="rotate(20 46 52)"/><ellipse cx="72" cy="45" rx="3" ry="1.800" transform="rotate(30 72 45)"/></g>`,
  bubble: `<circle cx="46" cy="48" r="35" fill="#b9e3e6" ${line()}/><path d="M20 58A28 28 0 0 0 58 73" fill="none" stroke="#dc3f45" stroke-width="3" stroke-linecap="round" opacity=".55"/><path d="M24 64A28 28 0 0 0 52 79" fill="none" stroke="#efab32" stroke-width="2.500" stroke-linecap="round"/>`
    + `<path d="M22 40Q26 24 42 21" fill="none" stroke="#fffaf0" stroke-width="6" stroke-linecap="round"/><circle cx="21" cy="49" r="2.800" fill="#fffaf0"/><circle cx="84" cy="20" r="9" fill="#b9e3e6" ${line(2)}/><path d="M79 19Q80 15 84 14" fill="none" stroke="#fffaf0" stroke-width="2.400" stroke-linecap="round"/><circle cx="87" cy="82" r="6" fill="#b9e3e6" ${line(2)}/>`,
};
export type Thing = keyof typeof things;
const square = (name: Thing) => `<rect width="100" height="100" fill="#fce098"/>${things[name]}`;
export const thing = (name: Thing) => picture(100, 100, square(name));
/** The same drawing in the middle of a wide picture, like the buildings beside it. */
export const wide = (name: Thing) => picture(200, 120, `<rect width="200" height="120" fill="#fce098"/><g transform="translate(46 6) scale(1.08)">${things[name]}</g>`);

/* ---------- Buildings with a sign ---------- */
const sky = '<rect width="200" height="120" fill="#85ccca"/><path d="M0 108H200V120H0Z" fill="#f9e3ae"/><path d="M0 108H200" stroke="#472a23" stroke-width="2"/>';
const wall = (fill: string) => `<rect x="30" y="40" width="140" height="68" fill="${fill}" ${line(2)}/>`;
const columns = (places: number[], fill: string) => places.map((x) =>
  `<path d="M${x - 5} 104V62H${x + 5}V104Z" fill="${fill}" ${line(1.6)}/><path d="M${x - 7.5} 62H${x + 7.5}V58H${x - 7.5}ZM${x - 7.5} 108H${x + 7.5}V104H${x - 7.5}Z" fill="${fill}" ${line(1.4)}/>`).join('');
/** A small loaf, a cheese and a jug for the shop window. */
const goods = `<g transform="translate(66 74) scale(.3)">${things.bread}</g><path d="M100 97L116 88V97Z" fill="#efab32" ${line(1.3)}/><path d="M124 80H132V84Q137 88 136 94Q135 97 128 97T120 94Q119 88 124 84Z" fill="#176353" ${line(1.4)}/>`;
const buildings = {
  bread: `${wall('#f7dda4')}<rect x="44" y="56" width="70" height="42" fill="#fffaf0" ${line(2)}/><path d="M45 78H113" ${line(1.6)}/><g transform="translate(47 53) scale(.3)">${things.bread}</g><g transform="translate(80 53) scale(.3)">${things.roll}</g><g transform="translate(47 73) scale(.3)">${things.roll}</g><g transform="translate(80 73) scale(.3)">${things.bread}</g>`
    + `<rect x="126" y="58" width="30" height="50" fill="#9b4b28" ${line(2)}/><rect x="131" y="64" width="20" height="20" fill="#69c5df" ${line(1.5)}/><circle cx="151" cy="90" r="2" fill="#efab32"/>`,
  shop: `${wall('#dc842c')}<rect x="60" y="64" width="80" height="36" fill="#b9e3e6" ${line(2)}/><path d="M61 97H139" ${line(1.8)}/>${goods}<rect x="38" y="66" width="16" height="42" fill="#29766b" ${line(1.8)}/><rect x="146" y="66" width="16" height="42" fill="#29766b" ${line(1.8)}/>`
    + `<path d="M34 50H166L172 64H28Z" fill="#fff1cf" ${line(2)}/><path d="M52 50L48 64H68L69 50ZM86 50V64H105L104 50ZM121 50L124 64H144L139 50Z" fill="#c02341" ${line(1.4)}/>`,
  bank: `${wall('#f0c98a')}${columns([44, 68, 132, 156], '#fffaf0')}<path d="M84 108V66H116V108Z" fill="#63342b" ${line(2)}/><circle cx="100" cy="86" r="11" fill="#efab32" ${line(1.8)}/><path d="M96 81.500Q98 79 101 79Q105 80 104 83Q103 85.500 98.500 87.500Q95 89.500 96.500 92Q99 94 104 91M93.500 84.500H106.500M93.500 88.500H106.500" fill="none" ${line(1.5)}/>`,
  museum: `${wall('#fff1cf')}${columns([44, 156], '#f9e3ae')}<path d="M62 108V74Q74 60 86 74V108ZM114 108V74Q126 60 138 74V108Z" fill="#2265a2" ${line(1.8)}/><path d="M92 108V102H108V108ZM95 102V78Q95 74 91 72H109Q105 74 105 78V102Z" fill="#f0c98a" ${line(1.4)}/><path d="M94 72Q88 66 92 60Q96 57 95 54H105Q104 57 108 60Q112 66 106 72Z" fill="#ad2136" ${line(1.6)}/><path d="M91 64H109" stroke="#efab32" stroke-width="2.400"/>`
    + `<path d="M69 104V84M79 104V84M121 104V84M131 104V84" stroke="#69c5df" stroke-width="3"/>`,
  hotel: `${wall('#ad2136')}${[42, 62, 126, 146].map((x) => [56, 82].map((y) => `<rect x="${x}" y="${y}" width="13" height="17" fill="#fce098" ${line(1.6)}/><path d="M${x} ${y}H${x + 13}L${x + 6.5} ${y + 7}Z" fill="#fffaf0" ${line(1)}/>`).join('')).join('')}<path d="M84 108V66Q100 52 116 66V108Z" fill="#176353" ${line(2)}/><path d="M100 60V107" ${line(1.5)}/><circle cx="96" cy="88" r="1.800" fill="#efab32"/><circle cx="104" cy="88" r="1.800" fill="#efab32"/>`
    + `<path d="M76 66Q100 48 124 66L120 72Q100 58 80 72Z" fill="#efab32" ${line(1.8)}/>`,
};
const boards = { bread: ['#63342b', 'ХЛІБ'], shop: ['#176353', 'МАГАЗИН'], bank: ['#2265a2', 'БАНК'], museum: ['#472a23', 'МУЗЕЙ'], hotel: ['#176353', 'ГОТЕЛЬ'] } as const;
export type Building = keyof typeof buildings;
/** A building under its sign. */
export const sign = (name: Building) => {
  const [board, text] = boards[name];
  return picture(200, 120, `${sky}${buildings[name]}<rect x="26" y="8" width="148" height="34" rx="5" fill="${board}" ${line(2.6)}/><rect x="29.500" y="11.500" width="141" height="27" rx="3" fill="none" stroke="#efab32"/>`
    + `<text x="100" y="34" text-anchor="middle" font-family="Arial, sans-serif" font-size="20" font-weight="700" letter-spacing="1.500" fill="#fff1cf">${text}</text>`);
};
/** The shop alone: nothing on it says what it is. */
export const shopWindow = picture(200, 120, `${sky}<path d="M24 44L40 24H160L176 44Z" fill="#9b4b28" ${line(2)}/>${buildings.shop}`);
