import { thing } from '../lesson-01/pictures';

/** The pictures of exercise 8, in the line and colours of lesson 1. Each drawing fills a square of 100. */
const line = (width = 2.6) => `stroke="#472a23" stroke-width="${width}" stroke-linejoin="round" stroke-linecap="round"`;

/** A white cottage with a thatched roof; its left corner stands on (x, y). */
const cottage = (x: number, y: number, scale: number) =>
  `<g transform="translate(${x} ${y}) scale(${scale})"><path d="M4 0V-20H40V0Z" fill="#fff1cf" ${line()}/><path d="M4 -5H40V0H4Z" fill="#2265a2" ${line(1.6)}/>`
  + `<path d="M-2 -18Q6 -26 12 -38H32Q38 -26 46 -18Q22 -14 -2 -18Z" fill="#efab32" ${line()}/><rect x="9" y="-15" width="9" height="8" fill="#69c5df" ${line(1.6)}/><path d="M25 0V-14H34V0Z" fill="#9b4b28" ${line(1.6)}/></g>`;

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

/** The drawing stands in the middle of a wide picture, which fills the frame beside a question. */
export const picture = (name: keyof typeof drawings) =>
  `data:image/svg+xml,${encodeURIComponent(
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="-33 0 166 100" width="332" height="200"><rect x="-33" width="166" height="100" fill="#fce098"/>${drawings[name]}</svg>`,
  )}`;
