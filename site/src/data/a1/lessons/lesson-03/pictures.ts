/** The pictures of exercise 11: one, two or three cats or whales, in the line and colours of lesson 1. кіт and кит are both counted with оди́н and два. */
const line = (width = 2.6) => `stroke="#472a23" stroke-width="${width}" stroke-linejoin="round" stroke-linecap="round"`;

/** Each one fills a square of 100. */
const things = {
  cat: `<path d="M70 86Q92 84 88 62Q86 52 79 56" fill="none" ${line(9)}/><path d="M70 86Q92 84 88 62Q86 52 79 56" fill="none" stroke="#dc842c" stroke-width="5" stroke-linecap="round"/>`
    + `<path d="M32 52Q22 90 30 92H70Q78 90 68 52Z" fill="#dc842c" ${line()}/><path d="M42 91Q40 66 50 64Q60 66 58 91Z" fill="#fff1cf"/><path d="M42 91V78M58 91V78" fill="none" ${line(2)}/>`
    + `<path d="M24 40L25 11L41 21Q50 18 59 21L75 11L76 40Q74 61 50 61T24 40Z" fill="#dc842c" ${line()}/><path d="M30 26V18L36 23ZM70 26V18L64 23Z" fill="#fff1cf"/>`
    + `<path d="M45 22V30M50 21V31M55 22V30" ${line(2)}/><circle cx="39" cy="39" r="3.600" fill="#472a23"/><circle cx="61" cy="39" r="3.600" fill="#472a23"/>`
    + `<path d="M46 46H54L50 50Z" fill="#c02341" ${line(1.4)}/><path d="M50 50V53M50 53Q46 57 42 54M50 53Q54 57 58 54M32 47L17 44M32 51L18 53M68 47L83 44M68 51L82 53" fill="none" ${line(1.6)}/>`,
  whale: `<path d="M36 32Q36 19 27 19Q20 20 21 27M36 32Q36 19 45 19Q52 20 51 27" fill="none" stroke="#2265a2" stroke-width="4" stroke-linecap="round"/><path d="M7 60Q7 36 36 36Q62 37 72 56Q79 58 80 45Q67 42 66 28Q78 27 84 36Q87 26 97 26Q99 41 89 46Q93 82 54 83H28Q7 82 7 60Z" fill="#6ca4b9" ${line()}/><path d="M7 63Q24 71 50 66Q58 74 52 83H28Q8 82 7 63Z" fill="#fff1cf" ${line(2)}/><path d="M17 69V79M27 70V82M37 70V82" ${line(1.6)}/><path d="M50 62Q64 62 68 74Q56 77 48 68Z" fill="#2265a2" ${line(2)}/><circle cx="23" cy="56" r="3" fill="#472a23"/><path d="M4 90Q12 84 20 90T36 90T52 90T68 90T84 90T97 89" fill="none" stroke="#2265a2" stroke-width="3.600" stroke-linecap="round"/>`,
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
