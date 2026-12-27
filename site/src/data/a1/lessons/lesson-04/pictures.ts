/** The signs and small pictures of lesson 4, in the line and colours of lesson 1. Original drawings for Learn Ukrainian. */
const ink = '#472a23';
const line = (width = 2.6) => `stroke="${ink}" stroke-width="${width}" stroke-linejoin="round" stroke-linecap="round"`;
const picture = (width: number, height: number, body: string, scale = 2) =>
  `data:image/svg+xml,${encodeURIComponent(
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${width} ${height}" width="${width * scale}" height="${height * scale}">${body}</svg>`,
  )}`;

/* ---------- Things: each fills a square of 100 ---------- */
const things = {
  bread: `<path d="M8 62Q6 38 30 34Q50 28 72 34Q95 38 92 62Q92 80 78 80H22Q8 80 8 62Z" fill="#dc842c" ${line()}/><path d="M11 66Q12 76 24 76H76Q88 76 89 66Q88 72 76 72H24Q12 72 11 66Z" fill="#9b4b28"/>`
    + `<g fill="#fce098" ${line(1.8)}><path d="M24 40Q34 46 32 60Q22 54 24 40Z"/><path d="M44 36Q54 43 52 58Q41 51 44 36Z"/><path d="M64 37Q74 44 72 59Q61 52 64 37Z"/></g>`,
  tooth: `<path d="M50 24Q38 12 24 18Q10 26 16 48Q22 60 24 76Q26 92 34 90Q40 88 41 74Q43 62 50 62T59 74Q60 88 66 90Q74 92 76 76Q78 60 84 48Q90 26 76 18Q62 12 50 24Z" fill="#fffaf0" ${line()}/>`
    + `<path d="M50 24Q56 29 63 29" fill="none" ${line(2)}/><path d="M23 40Q20 28 30 25" fill="none" stroke="#69c5df" stroke-width="4" stroke-linecap="round"/>`,
  roll: `<path d="M12 58Q12 26 50 24Q88 26 88 58Q88 76 68 78H32Q12 76 12 58Z" fill="#dc842c" ${line()}/><path d="M14 62Q18 73 34 73H66Q82 73 86 62Q86 76 68 76H32Q14 76 14 62Z" fill="#9b4b28"/>`
    + `<path d="M24 44Q30 33 44 31" fill="none" stroke="#fce098" stroke-width="4.500" stroke-linecap="round"/><path d="M34 60Q48 38 70 38M30 66Q50 54 76 52" fill="none" ${line(2)}/><g fill="#fff1cf" ${line(1)}><ellipse cx="54" cy="34" rx="3" ry="1.800"/><ellipse cx="60" cy="46" rx="3" ry="1.800" transform="rotate(-20 60 46)"/><ellipse cx="46" cy="52" rx="3" ry="1.800" transform="rotate(20 46 52)"/><ellipse cx="72" cy="45" rx="3" ry="1.800" transform="rotate(30 72 45)"/></g>`,
  forest: `<path d="M2 92Q50 80 98 92V100H2Z" fill="#8fb04c"/><path d="M23 92V78M77 92V78" ${line(6)}/><path d="M50 95V78" ${line(7)}/>`
    + `<g fill="#29766b" ${line()}><path d="M23 18L38 46H31L43 78H4L15 46H8Z"/><path d="M77 18L92 46H85L96 78H57L69 46H62Z"/></g><path d="M50 6L67 38H60L73 60H66L78 84H22L34 60H27L40 38H33Z" fill="#176353" ${line()}/>`
    + `<path d="M50 20V74M50 44L41 53M50 44L59 53M50 62L37 73M50 62L63 73" fill="none" stroke="#8fb04c" stroke-width="2.600" stroke-linecap="round"/>`,
  elk: `<path d="M36 36Q24 38 14 28Q8 20 9 8Q15 10 17 18Q20 8 25 9Q24 17 27 21Q31 13 35 16Q33 24 39 29ZM64 36Q76 38 86 28Q92 20 91 8Q85 10 83 18Q80 8 75 9Q76 17 73 21Q69 13 65 16Q67 24 61 29Z" fill="#f0c98a" ${line()}/>`
    + `<path d="M35 41Q22 38 17 46Q25 53 36 49ZM65 41Q78 38 83 46Q75 53 64 49Z" fill="#9b4b28" ${line(2.2)}/><path d="M50 30Q66 30 66 46Q65 58 63 68Q66 90 50 90T37 68Q35 58 34 46Q34 30 50 30Z" fill="#9b4b28" ${line()}/>`
    + `<path d="M38 70Q37 88 50 88T62 70Q50 62 38 70Z" fill="#dc842c" ${line(1.8)}/><path d="M43 77V80M57 77V80" ${line(3)}/><path d="M42 48V51M58 48V51" ${line(4)}/><path d="M45 84Q50 87 55 84" fill="none" ${line(1.8)}/>`,
  horse: `<path d="M30 100Q32 74 44 58L34 66Q26 76 16 72Q8 68 12 58Q18 46 28 36Q32 24 44 20L46 8L56 20Q84 30 88 100Z" fill="#dc842c" ${line()}/><path d="M44 20L46 8L56 20Q50 22 47 28Q43 24 44 20Z" fill="#f0c98a" ${line(2)}/>`
    + `<path d="M56 20Q54 28 60 32Q58 40 66 44Q64 54 72 58Q70 68 78 74Q76 86 82 100H92Q94 58 82 38Q72 22 56 20Z" fill="#63342b" ${line()}/><path d="M56 20Q46 20 42 30Q50 31 57 25Z" fill="#63342b" ${line(1.8)}/>`
    + `<path d="M12 58Q18 56 24 60Q30 64 30 70Q22 76 14 71Q9 66 12 58Z" fill="#f0c98a" ${line(1.8)}/><path d="M16 63V65" ${line(3.4)}/><path d="M18 71Q23 71 26 68" fill="none" ${line(1.8)}/><path d="M36 38V42" ${line(4.4)}/>`,
  gentleman: `<path d="M8 100Q10 76 34 73H66Q90 76 92 100Z" fill="#2265a2" ${line()}/><path d="M38 73L50 100L62 73Z" fill="#fffaf0" ${line(2)}/><path d="M50 80L40 74V86ZM50 80L60 74V86Z" fill="#ad2136" ${line(1.8)}/>`
    + `<path d="M31 36H69V54Q68 74 50 75T31 54Z" fill="#f7dda4" ${line()}/><path d="M32 8Q50 3 68 8L67 32H33Z" fill="#472a23" ${line()}/><path d="M33 24H67V31H33Z" fill="#ad2136"/><path d="M18 33Q50 25 82 33Q84 39 76 39H24Q16 39 18 33Z" fill="#472a23" ${line()}/>`
    + `<path d="M42 46V49M58 46V49" ${line(4)}/><path d="M50 58Q42 53 36 61Q30 64 27 58Q31 70 41 67Q47 66 50 62Q53 66 59 67Q69 70 73 58Q70 64 64 61Q58 53 50 58Z" fill="#63342b" ${line(1.6)}/>`,
  pigeon: `<path d="M44 78V92M56 78V92M36 93H47M50 93H61" fill="none" stroke="#bd4021" stroke-width="4" stroke-linecap="round"/><path d="M30 14Q46 12 47 30Q49 42 64 46L94 60Q88 68 76 66Q66 82 48 80Q26 76 26 52Q26 42 24 32Q22 18 30 14Z" fill="#85a9bb" ${line()}/>`
    + `<path d="M24 34Q36 42 47 32Q49 42 58 45Q46 56 26 50Q26 42 24 34Z" fill="#29766b" ${line(1.8)}/><path d="M44 54Q58 46 80 58Q72 72 54 70Q42 66 44 54Z" fill="#b9d3dc" ${line(2)}/><path d="M58 53Q63 60 60 69M68 54Q71 61 68 66" fill="none" ${line(3)}/><path d="M24 24L12 29L24 31Z" fill="#efab32" ${line(2)}/><circle cx="33" cy="24" r="3" fill="#472a23"/>`,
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
