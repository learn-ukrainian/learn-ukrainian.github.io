/**
 * The words of the front page in both languages. Names of places on the site come from their own
 * sections and from the interface strings; only what the front page alone says is written here.
 */
import { CHROME_STRINGS as chrome, type ChromeKey } from '../../lib/i18n/chrome';
import { FIRST, FREE } from '../a1/words';
import { sections } from '../entrance/sections';
import { TRAIL_POST_STRINGS as labels } from '../strings';

export interface Words {
  en: string;
  uk: string;
}
const pair = ({ en, uk }: Words): Words => ({ en, uk });
const chromePair = (key: ChromeKey): Words => ({ en: chrome.en[key], uk: chrome.uk[key] });

export const WORDS = {
  title: pair(labels.courseTitleSuffix),
  lead: {
    en: 'A free course from the very first letter, and the people and history of Ukraine.',
    uk: labels.courseFooter.uk,
  },
  begin: { en: 'Begin here', uk: 'Почніть звідси' },
  back: pair(labels.continueFromStopped),
  first: { en: FIRST, uk: 'Абетка, наголос і перші привітання.' },
  free: { en: FREE, uk: 'Курс безкоштовний. Реєстрація не потрібна.' },
  lesson: pair(labels.lesson),
  listen: { en: 'Listen', uk: 'Послухати' },

  course: { en: 'Course for beginners', uk: chrome.uk['home.track.beginner'] },
  newest: { en: 'Newest lesson', uk: 'Найновіший урок' },
  map: pair(labels.map),

  lives: { en: chrome.en['level.bio.name'], uk: sections.life.name },
  livesLine: { en: 'The people who made the history of Ukraine.', uk: sections.life.line },
  history: { en: 'History of Ukraine', uk: sections.event.name },
  historyLine: {
    en: 'Events, places and people from stone tools to the present day.',
    uk: sections.event.line,
  },
  /** Only an English reader needs this. */
  inUkrainian: { en: 'These stories are written in Ukrainian.', uk: '' },

  atlas: pair(labels.atlas),
  atlasLine: {
    en: 'Look up a word: what it means, how it changes, how it is used and, where we know it, where it comes from.',
    uk: chrome.uk['home.cardAtlasDesc'],
  },
  practice: pair(labels.navPractice),
  practiceLine: {
    en: 'Flashcards and short drills that bring words and grammar back at growing intervals.',
    uk: 'Інтервальне повторення слів та граматичні тренування.',
  },

  news: chromePair('nav.whatsNew'),
  courses: { en: 'More courses', uk: labels.courses.uk },
  previous: chromePair('home.track.a1Previous'),
  soul: { en: 'Language is the soul of a nation', uk: 'Мова — душа народу' },
  credits: { en: 'Drawings, pictures and the voice', uk: 'Ілюстрації та голос' },
  drawn: {
    en: 'The drawings were made for this site after these museum objects:',
    uk: 'Малюнки створено для цього сайту за музейними предметами:',
  },
  voice: { en: 'Anna Ohoiko says the first word:', uk: 'Перше слово вимовляє Анна Огойко:' },
} satisfies Record<string, Words>;

/** The links of the header, in the order that every page is to have. */
export const NAV: (Words & { href: string })[] = [
  { href: '/a1/', ...chromePair('nav.a1') },
  { href: '/bio/', ...WORDS.lives },
  { href: '/hist/', ...chromePair('level.hist.name') },
  { href: '/practice/', ...WORDS.practice },
  { href: '/lexicon/', ...WORDS.atlas },
  { href: '/search/', ...pair(labels.search) },
];
