/** Which Ukrainian name stands behind a name in Latin letters. A name that is not here gets no guess. */

/**
 * English names that are the same name as a Ukrainian one, not only similar in sound. Every Ukrainian name is in ВЕСУМ
 * and, except Патриція, in «Словники України». The pairs follow the English–Ukrainian dictionary of Балла, which gives
 * the biblical or historical name too (James: Іаков, Charles: Карл). Where it gives only the English sound (Andrew:
 * Ендрю), the pair follows the origin in the etymological dictionary (ЕСУМ) and, for Paul and Julia,
 * the English Wiktionary.
 */
const ENGLISH: Record<string, string> = {
  Яків: 'James Jacob', Іван: 'John', Роберт: 'Robert', Михайло: 'Michael', Вільгельм: 'William', Давид: 'David',
  Йосип: 'Joseph', Хома: 'Thomas', Карл: 'Charles', Христофор: 'Christopher', Данило: 'Daniel', Матвій: 'Matthew',
  Антон: 'Anthony', Марко: 'Mark', Павло: 'Paul', Степан: 'Steven Stephen', Андрій: 'Andrew', Петро: 'Peter',
  Георгій: 'George', Григорій: 'Gregory', Олександр: 'Alexander', Василь: 'Basil', Симон: 'Simon', Лука: 'Luke',
  Микола: 'Nicholas', Пилип: 'Philip', Ілля: 'Elijah', Веніамін: 'Benjamin', Самійло: 'Samuel', Тимофій: 'Timothy',
  Федір: 'Theodore', Кирило: 'Cyril', Юліан: 'Julian',
  Марія: 'Mary', Патриція: 'Patricia', Єлизавета: 'Elizabeth', Варвара: 'Barbara', Сусанна: 'Susan Susanna',
  Маргарита: 'Margaret', Сара: 'Sarah', Анна: 'Ann Anne', Катерина: 'Catherine Katherine', Олександра: 'Alexandra',
  Олена: 'Helen', Марта: 'Martha', Софія: 'Sophia', Єва: 'Eve Eva', Юлія: 'Julia',
};

/** Short forms, by the same dictionary: «Betty (зменш. від Elisabeth)». */
const SHORT: Record<string, string> = {
  Karen: 'Katherine', Nancy: 'Ann', Betty: 'Elizabeth', Lisa: 'Elizabeth', Sandra: 'Alexandra',
};

/** Ukrainian names that a visitor may write in Latin letters, beside those above. All are in ВЕСУМ as first names. */
const UKRAINIAN = (
  'Адам Анастасія Аркадій Артем Богдан Богдана Борис Вадим Валентин Валентина Валерій Віктор Вікторія Віра ' +
  'Віталій Володимир Всеволод Ганна Галина Гліб Гнат Дарина Денис Дмитро Євген Євдокія Захар Зенон Зоряна ' +
  'Іванна Ігнат Ігор Ірина Йоан Катря Лариса Лев Леонід Леся Лідія Любов Людмила Максим Марина Марфа Мирослав ' +
  'Надія Назар Настя Наталія Нестор Оксана Олег Олексій Ольга Опанас Орися Остап Панас Параска Прокіп Роман ' +
  'Ростислав Руслан Святослав Семен Сергій Світлана Соломія Станіслав Стефан Тарас Тетяна Тиміш Уляна Фома ' +
  'Христина Юрій Ярослав'
).split(' ');

const LATIN: Record<string, string> = {
  а: 'a', б: 'b', в: 'v', г: 'h', ґ: 'g', д: 'd', е: 'e', є: 'ie', ж: 'zh', з: 'z', и: 'y', і: 'i', ї: 'i', й: 'i', к: 'k',
  л: 'l', м: 'm', н: 'n', о: 'o', п: 'p', р: 'r', с: 's', т: 't', у: 'u', ф: 'f', х: 'kh', ц: 'ts', ч: 'ch', ш: 'sh',
  щ: 'shch', ю: 'iu', я: 'ia', ь: '', '’': '',
};
const FIRST: Record<string, string> = { є: 'ye', ї: 'yi', й: 'y', ю: 'yu', я: 'ya' };

/** The official Ukrainian romanisation of 2010, as in passports: Євген is Yevhen, Згурський is Zghurskyi. */
export function romanise(name: string): string {
  return name.toLowerCase().replace(/зг/g, 'zgh').split(/(-)/).map((part) => {
    const word = [...part].map((letter, at) => (at === 0 && FIRST[letter]) || (LATIN[letter] ?? letter)).join('');
    return word.charAt(0).toUpperCase() + word.slice(1);
  }).join('');
}

/** One key for the usual spellings of one name: Serhii and Serhiy, Olha and Olga, Maksym and Maxim. J stays: Joan is not Йоан. */
const key = (latin: string) => latin.toLowerCase().replace(/[^a-z]/g, '').replace(/y/g, 'i').replace(/kh|g/g, 'h')
  .replace(/c(?!h)/g, 'k').replace(/ks/g, 'x').replace(/(.)\1+/g, '$1');

const english = new Map(Object.entries(ENGLISH).flatMap(([name, all]) => all.split(' ').map((one) => [one, name] as const)));
export const names = [...new Set([...Object.keys(ENGLISH), ...UKRAINIAN])];
const spelled = new Map(names.map((name) => [key(romanise(name)), name]));

export interface Pair {
  typed: string;
  name: string;
  /** `short`: a short form of the English name `of`. `spelled`: a Ukrainian name in Latin letters. */
  kind: 'same' | 'short' | 'spelled';
  of?: string;
}

/** Takes a name that `tidy` has cleaned. */
export function fromLatin(typed: string): Pair | null {
  const of = Object.hasOwn(SHORT, typed) ? SHORT[typed] : undefined;
  if (of) return { typed, name: english.get(of)!, kind: 'short', of };
  if (english.has(typed)) return { typed, name: english.get(typed)!, kind: 'same' };
  // A letter outside a–z would be lost in the key, and another name could come out.
  const name = /^[a-z’-]+$/i.test(typed) ? spelled.get(key(typed)) : undefined;
  return name ? { typed, name, kind: 'spelled' } : null;
}
