/** The author’s tile order and answer key. The extra rows follow the contact list. */
export const letterRows = [
  ['ДҐВГ', 'ВГҐД'], ['ЇІЙИ', 'ИІЇЙ'], ['ЩЧЬШ', 'ЧШЩЬ'],
  ['ЖЕЗЄ', 'ЕЄЖЗ'], ['ХУФТ', 'ТУФХ'], ['ЯЩЮЬ', 'ЩЬЮЯ'], ['ПЛНОМ', 'ЛМНОП'], ['ФҐЩА', 'АҐФЩ'],
] as const;

/** Vowel positions distinguish identical letters in different syllables. */
export function stressChoices(spelling: string) {
  const target = spelling.indexOf('\u0301') - 1;
  const letters = [...spelling.toLowerCase().replace(/[!́]/gu, '')];
  return letters.map((letter, index) => ({
    letter, vowel: /[аеиіоуяюєї]/u.test(letter), stressed: target === index,
  }));
}
