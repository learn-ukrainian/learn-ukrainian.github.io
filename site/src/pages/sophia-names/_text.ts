import { romanise, type Pair } from './_latin';

/** What the page says once a visitor asks for a name, in the language of the page. */
const uk = {
  pair: ({ typed, name, kind, of }: Pair) => `«${typed}»${kind === 'short' ? ` (від ${of})` : ''} українською: ${name}`,
  shown: (name: string) => name,
  wait: 'Шукаємо на порталі…',
  slow: 'Портал відповідає повільно.',
  down: 'Портал зараз не відповідає.',
  letters: 'Напишіть ім’я українськими літерами.',
  missing: (name: string) => `Ми не знайшли імені «${name}».`,
  position: (name: string, at: number, all: number) => `${name}: напис ${at} з ${all}`,
  drawing: 'Прорис: В’ячеслав Корнієнко',
  drawingAlt: (title: string) => `Прорис напису № ${title}`,
  photoAlt: (title: string) => `Стіна Софійського собору з написом № ${title}`,
};

const shown = (name: string) => `${name} (${romanise(name)})`;
const en: typeof uk = {
  pair: ({ typed, name, kind, of }) => ({
    same: `${typed} is ${shown(name)} in Ukrainian.`,
    short: `${typed} comes from ${of}, and ${of} is ${shown(name)} in Ukrainian.`,
    spelled: `${typed} is ${name} in Ukrainian letters.`,
  })[kind],
  shown,
  wait: 'Searching the portal…',
  slow: 'The portal is slow to answer.',
  down: 'The portal is not answering right now.',
  letters: 'We have no Ukrainian form of this name. Try another one.',
  missing: (name) => `We did not find the name ${shown(name)}.`,
  position: (name, at, all) => `${shown(name)}: inscription ${at} of ${all}`,
  drawing: 'Drawing: Viacheslav Korniienko',
  drawingAlt: (title) => `Drawing of inscription no. ${title}`,
  photoAlt: (title) => `Wall of Saint Sophia Cathedral with inscription no. ${title}`,
};

export type Lang = 'uk' | 'en';
export const TEXT: Record<Lang, typeof uk> = { uk, en };
