/** The pictures of exercise 11: one, two or three cats, glasses of juice or cups of coffee, in the line and colours of lesson 1. */
const line = (width = 2.6) => `stroke="#472a23" stroke-width="${width}" stroke-linejoin="round" stroke-linecap="round"`;

/** Each one fills a square of 100. */
const things = {
  cat: `<path d="M70 86Q92 84 88 62Q86 52 79 56" fill="none" ${line(9)}/><path d="M70 86Q92 84 88 62Q86 52 79 56" fill="none" stroke="#dc842c" stroke-width="5" stroke-linecap="round"/>`
    + `<path d="M32 52Q22 90 30 92H70Q78 90 68 52Z" fill="#dc842c" ${line()}/><path d="M42 91Q40 66 50 64Q60 66 58 91Z" fill="#fff1cf"/><path d="M42 91V78M58 91V78" fill="none" ${line(2)}/>`
    + `<path d="M24 40L25 11L41 21Q50 18 59 21L75 11L76 40Q74 61 50 61T24 40Z" fill="#dc842c" ${line()}/><path d="M30 26V18L36 23ZM70 26V18L64 23Z" fill="#fff1cf"/>`
    + `<path d="M45 22V30M50 21V31M55 22V30" ${line(2)}/><circle cx="39" cy="39" r="3.600" fill="#472a23"/><circle cx="61" cy="39" r="3.600" fill="#472a23"/>`
    + `<path d="M46 46H54L50 50Z" fill="#c02341" ${line(1.4)}/><path d="M50 50V53M50 53Q46 57 42 54M50 53Q54 57 58 54M32 47L17 44M32 51L18 53M68 47L83 44M68 51L82 53" fill="none" ${line(1.6)}/>`,
  juice: `<path d="M29 24H71L65 90H35Z" fill="#fff1cf" ${line()}/><path d="M32 40H68L64 87H36Z" fill="#dc842c"/><path d="M32 40H68L67 48H33Z" fill="#efab32"/><path d="M53 66L64 12L77 8" fill="none" ${line(6.4)}/>`
    + `<path d="M53 66L64 12L77 8" fill="none" stroke="#c02341" stroke-width="3.400" stroke-linecap="round" stroke-linejoin="round"/>`,
  coffee: `<path d="M72 48Q92 46 89 60T68 73" fill="none" ${line(9)}/><path d="M72 48Q92 46 89 60T68 73" fill="none" stroke="#2265a2" stroke-width="4.600" stroke-linecap="round"/>`
    + `<ellipse cx="47" cy="86" rx="38" ry="6.500" fill="#fff1cf" ${line()}/><path d="M18 42H76V60Q74 84 47 84T18 60Z" fill="#2265a2" ${line()}/><ellipse cx="47" cy="42" rx="29" ry="7.500" fill="#63342b" ${line()}/>`
    + `<path d="M25 62Q47 72 69 62" fill="none" stroke="#efab32" stroke-width="3" stroke-linecap="round"/><path d="M38 27Q31 20 38 11M54 27Q47 20 54 11" fill="none" ${line(2.4)}/>`,
};
export type Thing = keyof typeof things;

/** Where each thing stands and how large it is, for one, two and three of them. */
const places = [
  [[10, 10, 0.8]],
  [[3, 27, 0.46], [51, 27, 0.46]],
  [[27, 4, 0.46], [3, 50, 0.46], [51, 50, 0.46]],
] as const;

export const picture = (name: Thing, count: 1 | 2 | 3) =>
  `data:image/svg+xml,${encodeURIComponent(
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="200" height="200"><rect width="100" height="100" fill="#fce098"/>${
      places[count - 1].map(([x, y, scale]) => `<g transform="translate(${x} ${y}) scale(${scale})">${things[name]}</g>`).join('')}</svg>`,
  )}`;
