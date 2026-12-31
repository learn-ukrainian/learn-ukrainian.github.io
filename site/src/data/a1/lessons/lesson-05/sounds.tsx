import type { Clip, Exchange, Speaker } from '../../../../trail-post/lesson/Speech';
import { Figurehead, type Role } from './ClubArt';

export const paths: Record<string, string> = {};
export const readings = {};

function clip(id: string, uk: string, en: string, file = '05/' + id): Clip {
  paths[id] = '/audio/a1/lesson-' + file + '.mp3';
  const line: Clip = { id, uk, en };
  // Use the current city and the current sense of the polite expression.
  if (uk.includes('в Ки́єві')) {
    line.readings = { в: { id: 'in-kyiv', uk: 'в', en: 'in' } };
  }
  if (uk.endsWith('Будь ла́ска!')) {
    const phrase = uk === 'Будь ла́ска!' ? { id, uk, en } : { id: 'welcome', uk: 'Будь ла́ска!', en: 'You’re welcome!' };
    line.readings = { ...line.readings, будь: phrase, ласка: phrase };
  }
  return line;
}

const clips = {
  oleh: clip("oleh", "Оле́г", "Oleh", "01/oleh"),
  roman: clip("roman", "Рома́н", "Roman"),
  andrii: clip("andrii", "Андрі́й", "Andrii", "01/andrii"),
  marta: clip("marta", "Ма́рта", "Marta", "01/marta"),
  olena: clip("olena", "Оле́на", "Olena", "01/olena"),
  cashier: clip("cashier", "Каси́рка", "female cashier"),
  good: clip("good", "до́брий", "good", "04/dobryi"),
  day: clip("day", "день", "day", "01/den"),
  how: clip("how", "як", "how", "04/yak"),
  you: clip("you", "вас", "you", "01/vas"),
  call: clip("call", "зва́ти", "to call", "08/zvaty"),
  me: clip("me", "мене́", "me", "08/mene"),
  i: clip("i", "Я", "I", "01/ya"),
  this: clip("this", "Це", "this is", "02/tse"),
  and: clip("and", "А", "and", "08/a"),
  friend: clip("friend", "друг", "friend", "05/druh"),
  also: clip("also", "і", "and", "04/i"),
  friends: clip("friends", "дру́зі", "friends", "05/druzi"),
  hi: clip("hi", "Приві́т!", "Hi!", "01/pryvit"),
  things: clip("things", "спра́ви", "things", "04/spravy"),
  fine: clip("fine", "До́бре!", "Good!", "04/dobre"),
  where: clip("where", "Де", "where", "01/de"),
  bread: clip("bread", "хліб", "bread", "05/khlib"),
  here: clip("here", "тут", "here", "01/tut"),
  juice: clip("juice", "сік", "juice", "01/sik"),
  there: clip("there", "там", "there", "02/tam"),
  yes: clip("yes", "Так", "yes", "01/tak"),
  or: clip("or", "чи", "or"),
  shop: clip("shop", "магази́н", "shop", "04/mahazyn-leda"),
  village: clip("village", "село́", "village", "05/selo"),
  food: clip("food", "ї́жа", "food", "05/yizha"),
  magazine: clip("magazine", "журна́л", "magazine", "01/zhurnal"),
  very: clip("very", "ду́же", "very", "05/duzhe"),
  odesi: clip("odesi", "Оде́сі", "Odesa, after “in”"),
  odesa: clip("odesa", "Оде́са", "Odesa"),
  dad: clip("dad", "Та́то", "Dad", "01/tato"),
  who: clip("who", "Хто", "who", "01/khto"),
  yu: clip("yu", "Ю", "й + у"),
  ye: clip("ye", "Є", "й + е"),
  yi: clip("yi", "Ї", "й + і"),
  e: clip("e", "е", "vowel", "05/e"),
  vowelI: clip("vowel-i", "і", "vowel", "05/vowel-i"),
  u: clip("u", "у", "vowel", "01/anna-u"),
  please: clip("please", "будь ла́ска", "please", "02/bud-laska"),
  hello: clip("hello", "До́брий день!", "Hello!", "01/dobryi-den"),
  ask: clip("ask", "Як вас зва́ти?", "What’s your name?", "01/yak-vas-zvaty"),
  name: clip("name", "Мене́ зва́ти …", "My name is …", "01/mene-zvaty"),
  isFriend: clip("is-friend", "Оле́г — друг.", "Oleh is a friend."),
  inKyiv: clip("in-kyiv", "в Ки́єві", "in Kyiv", "06/v-kyievi"),
  iLive: clip("i-live", "я живу́", "I live"),
  thanksCity: clip("thanks-city", "Ду́же дя́кую! Я живу́ в Ки́єві.", "Thank you very much! I live in Kyiv."),
  cityChoice: clip("city-choice", "Ки́їв чи Оде́са?", "Kyiv or Odesa?"),
  isKyiv: clip("is-kyiv", "Це Ки́їв.", "This is Kyiv."),
  isOdesa: clip("is-odesa", "Це Оде́са.", "This is Odesa."),
  isShop: clip("is-shop", "Це магази́н.", "This is a shop.", "04/tse-mahazyn"),
  isBread: clip("is-bread", "Це хліб.", "This is bread.", "04/tse-khlib"),
  isJuice: clip("is-juice", "Це сік.", "This is juice."),
  isMagazine: clip("is-magazine", "Це журна́л.", "This is a magazine."),
  isVillage: clip("is-village", "Це село́.", "This is a village."),
  isWoman: clip("is-woman", "Це жі́нка.", "This is a woman."),
  isFood: clip("is-food", "Це ї́жа.", "This is food."),
  schoolThere: clip("school-there", "Шко́ла там.", "The school is there."),
  shopHere: clip("shop-here", "Магази́н тут.", "The shop is here."),
  shopThere: clip("shop-there", "Магази́н там.", "The shop is there."),
  whereShop: clip("where-shop", "Де магази́н?", "Where is the shop?"),
  whoOleh: clip("who-oleh", "Хто Оле́г?", "Who is Oleh?"),
  friendsTitle: clip("friends-title", "Рома́н і Оле́г", "Roman and Oleh"),
  foodTitle: clip("food-title", "Ї́жа й журна́л", "Food and a magazine"),
  repeat: clip("repeat", "Повторі́ть!", "Say that again!", "06/povtorit"),
  request: clip("request", "Повторі́ть, будь ла́ска!", "Please say that again.", "09/repeat"),
  toRepeat: clip("to-repeat", "повтори́ти", "to repeat", "05/povtoryty"),
  yulia: clip("yulia", "Ю́ля.", "Yulia"),
  thanks: clip("thanks", "Дя́кую!", "Thank you!", "05/diakuiu"),
  menu: clip("menu", "меню́.", "menu", "01/menyu"),
  welcome: clip("welcome", "Будь ла́ска!", "You’re welcome!", "04/you-are-welcome"),
  drill: clip("drill", "Повто́рюйте.", "Repeat.", "01/povtoriuite"),
  yuPractice: clip("yu-practice", "меню́. Дя́кую! Будь ла́ска!", "Menu. Thank you! You’re welcome!"),
  man: clip("man", "чолові́к", "man", "05/cholovik"),
  isMan: clip("is-man", "Це чолові́к.", "This is a man."),
  read: clip("read", "Чита́йте.", "Read.", "01/chytaite"),
  goodbye: clip("goodbye", "До поба́чення!", "Goodbye!", "05/goodbye"),
  twoMen: clip("two-men", "Це Рома́н. А це Оле́г.", "This is Roman. And this is Oleh."),
  friendship: clip("friendship", "Оле́г — друг. Рома́н і Оле́г — дру́зі.", "Oleh is a friend. Roman and Oleh are friends."),
  chPractice: clip("ch-practice", "чолові́к. До поба́чення!", "Man. Goodbye!"),
  meetYeva: clip("meet-yeva", "Є́ва. Це Є́ва.", "Yeva. This is Yeva."),
  nice: clip("nice", "приє́мно.", "pleasant, nice", "01/pryiemno"),
  blue: clip("blue", "си́нє.", "blue"),
  yeva: clip("yeva", "Є́ва.", "Yeva"),
  yePractice: clip("ye-practice", "Є́ва. Приє́мно.", "Yeva. Nice."),
  ukraine: clip("ukraine", "Украї́на.", "Ukraine", "05/ukraina"),
  isUkraine: clip("is-ukraine", "Це Украї́на.", "This is Ukraine.", "08/tse-ukraina"),
  showKyiv: clip("show-kyiv", "Ки́їв. Це Ки́їв.", "Kyiv. This is Kyiv."),
  ukraineParts: clip("ukraine-parts", "У-кра-ї́-на. Украї́на.", "Ukraine"),
  kyivParts: clip("kyiv-parts", "Ки́-їв. Ки́їв.", "Kyiv"),
  showFood: clip("show-food", "Ї́жа. Це ї́жа.", "Food. This is food."),
  breadFood: clip("bread-food", "Хліб — це ї́жа.", "Bread is food."),
  foodCountry: clip("food-country", "ї́жа — Украї́на", "Food. Ukraine."),
  countryFood: clip("country-food", "Украї́на — ї́жа", "Ukraine. Food."),
  kyiv: clip("kyiv", "Ки́їв.", "Kyiv", "01/kyiv"),
  thanksMenu: clip("thanks-menu", "Дя́кую! Меню́.", "Thank you! Menu."),
  niceBlue: clip("nice-blue", "Приє́мно. Си́нє.", "Nice. Blue."),
  countryCapital: clip("country-capital", "Украї́на. Ки́їв.", "Ukraine. Kyiv."),
  showSchool: clip("show-school", "шко́ла. Це шко́ла.", "School. This is a school."),
  showShop: clip("show-shop", "магази́н. Це магази́н.", "Shop. This is a shop."),
  showVillage: clip("show-village", "село́. Це село́.", "Village. This is a village."),
  school: clip("school", "шко́ла", "school", "05/shkola"),
  whereSchool: clip("where-school", "Де шко́ла?", "Where is the school?"),
  schoolHere: clip("school-here", "Шко́ла тут.", "The school is here."),
  write: clip("write", "Пиші́ть.", "Write.", "01/pyshit"),
  shPractice: clip("sh-practice", "шко́ла. Пиші́ть.", "School. Write."),
  listen: clip("listen", "Слу́хайте.", "Listen.", "01/slukhaite"),
  woman: clip("woman", "жі́нка", "woman", "06/zhinka"),
  twoPeople: clip("two-people", "Це жі́нка, а це чолові́к.", "This is a woman, and this is a man."),
  couple: clip("couple", "Жі́нка і чолові́к.", "A woman and a man."),
  embersLayer: clip("embers-layer", "жар — шар", "Glowing embers. A layer."),
  layerEmbers: clip("layer-embers", "шар — жар", "A layer. Glowing embers."),
  womanSchool: clip("woman-school", "жі́нка — шко́ла", "Woman. School."),
  schoolWoman: clip("school-woman", "шко́ла — жі́нка", "School. Woman."),
  contrast: clip("contrast", "жі́нка. Шко́ла.", "Woman. School.", "05/woman-school"),
  layer: clip("layer", "шар", "a layer"),
  embers: clip("embers", "жар", "glowing embers"),
  foodCaption: clip("food-caption", "ї́жа — Це ї́жа.", "Food. This is food.", "05/show-food"),
  magazineCaption: clip("magazine-caption", "журна́л — Це журна́л.", "Magazine. This is a magazine."),
  captionsOne: clip("captions-one", "Це журна́л. Це село́. Це жі́нка.", "This is a magazine. This is a village. This is a woman."),
  captionsTwo: clip("captions-two", "Це ї́жа. Це чолові́к. Це шко́ла.", "This is food. This is a man. This is a school."),
  goodPair: clip("good-pair", "До́бре! Ду́же до́бре!", "Good! Very good!"),
  thanksPair: clip("thanks-pair", "Дя́кую! Ду́же дя́кую!", "Thank you! Thank you very much!"),
  pleased: clip("pleased", "Ду́же приє́мно!", "Very nice to meet you!", "01/duzhe-pryiemno"),
  veryGood: clip("very-good", "Ду́же до́бре!", "Very good!"),
  manyThanks: clip("many-thanks", "Ду́же дя́кую!", "Thank you very much!", "05/thanks"),
  live: clip("live", "жи́ти", "to live", "06/zhyty"),
  living: clip("living", "живу́", "I live", "05/zhyvu"),
  liveKyiv: clip("live-kyiv", "Я живу́ в Ки́єві.", "I live in Kyiv.", "05/mariia-city"),
  livingKyiv: clip("living-kyiv", "живу́ в Ки́єві", "live in Kyiv"),
  inOdesa: clip("in-odesa", "В Оде́сі.", "in Odesa"),
  liveOdesa: clip("live-odesa", "Я живу́ в Оде́сі.", "I live in Odesa."),
  kyievi: clip("kyievi", "Ки́єві", "Kyiv, after “in”", "06/kyievi"),
  repeatPair: clip("repeat-pair", "повтори́ти — Повторі́ть!", "To repeat. Say that again!"),
  livePair: clip("live-pair", "жи́ти — живу́", "To live. I live."),
  peopleSchool: clip("people-school", "жі́нка. Чолові́к. Шко́ла.", "Woman. Man. School."),
  foodMagazine: clip("food-magazine", "Ї́жа. Журна́л.", "Food. Magazine."),
  isSchool: clip("is-school", "Це шко́ла.", "This is a school."),
  dictation: clip("dictation", "Це жі́нка. А це чолові́к.", "This is a woman. And this is a man.", "05/two-people"),
};

// The two one-letter words are heard only in context.
export const c = {
  ...clips,
  conjunction: { ...clips.foodTitle, uk: 'й', en: 'and' },
  preposition: { ...clips.inOdesa, uk: 'в', en: 'in' },
};

// A tap on either half of a fixed expression plays the whole expression.
const label = (word: Clip, uk: string): Clip => ({ ...word, uk });
export const vocabulary = [
  ...Object.values(c).filter(word => !word.uk.includes(' ')),
  label(c.please, 'будь'), label(c.please, 'ла́ска'),
  label(c.goodbye, 'До'), label(c.goodbye, 'поба́чення'), c.also,
];

function speaker(role: Role, name: Clip): Speaker {
  return { label: name, portrait: <Figurehead role={role} /> };
}
export const marta = speaker('Marta', c.marta);
export const roman = speaker('Roman', c.roman);
export const andrii = speaker('Andrii', c.andrii);
export const oleh = speaker('Oleh', c.oleh);
export const olena = speaker('Olena', c.olena);
export const yeva = speaker('Yeva', label(c.yeva, 'Є́ва'));
export const cashier = speaker('Cashier', c.cashier);
const woman = speaker('Woman', { ...c.woman, en: 'Woman' });
export const learner: Speaker = { label: { ...c.i, en: 'You' }, portrait: <span className="mic" aria-hidden="true">🎙️</span> };
const narrator: Speaker = { label: { id: '', uk: '🔊', en: 'Narrator' }, portrait: <Figurehead role="Narrator" /> };
export const reading = (line: Clip): Exchange => ({ speaker: narrator, line });
export const commands = { listen: c.listen, read: c.read, repeat: c.drill, write: c.write };

function conversation(name: string, turns: [Speaker, string, string][], starts: number[] = []) {
  const take = clip('conversation-lesson-05-' + name, turns.map(t => t[1]).join(' '), '');
  const lines: Exchange[] = turns.map(([speaker, uk, en], i) => ({
    speaker, line: clip(name + '-' + (i + 1), uk, en), start: starts[i],
  }));
  return { take, lines };
}

export const tram = conversation('tram', [
  [marta, "До́брий день! Як вас зва́ти?", "Hello! What’s your name?"],
  [roman, "Мене́ зва́ти Рома́н.", "My name is Roman."],
  [marta, "Повторі́ть, будь ла́ска!", "Please say that again."],
  [roman, "Рома́н.", "Roman."],
  [marta, "Дя́кую!", "Thank you!"],
]);
export const again = conversation('again', [
  [andrii, "До́брий день! Мене́ зва́ти Андрі́й.", "Hello! My name is Andrii."],
  [learner, "До́брий день! Повторі́ть, будь ла́ска!", "Hello! Please say that again."],
  [andrii, "Андрі́й.", "Andrii."],
  [learner, "Дя́кую!", "Thank you!"],
]);
export const card = conversation('card', [
  [marta, "Дя́кую!", "Thank you!"],
  [roman, "Будь ла́ска!", "You’re welcome!"],
]);
export const store = conversation('store', [
  [roman, "Приві́т!", "Hi!"],
  [oleh, "Приві́т! Як спра́ви?", "Hi! How are you?"],
  [roman, "До́бре! Де хліб?", "Good! Where’s the bread?"],
  [oleh, "Хліб тут.", "The bread is here."],
  [roman, "А де сік?", "And where’s the juice?"],
  [oleh, "Сік там.", "The juice is there."],
  [roman, "Дя́кую!", "Thank you!"],
]);
export const checkout = conversation('checkout', [
  [roman, "Дя́кую! До поба́чення!", "Thank you! Goodbye!"],
  [cashier, "До поба́чення!", "Goodbye!"],
]);
export const order = conversation('order', [
  [andrii, "До́брий день! Як вас зва́ти?", "Hello! What’s your name?"],
  [olena, "Мене́ зва́ти Оле́на.", "My name is Olena."],
  [andrii, "Повторі́ть, будь ла́ска!", "Please say that again."],
  [olena, "Оле́на.", "Olena."],
  [andrii, "Дя́кую!", "Thank you!"],
]);
export const point = conversation('point', [
  [marta, "Це Украї́на?", "Is this Ukraine?"],
  [yeva, "Так, це Украї́на.", "Yes, this is Ukraine."],
  [marta, "А де Ки́їв?", "And where’s Kyiv?"],
  [yeva, "Ки́їв тут.", "Kyiv is here."],
  [marta, "Дя́кую!", "Thank you!"],
]);
export const yourMap = conversation('your-map', [
  [marta, "Це Украї́на?", "Is this Ukraine?"],
  [learner, "Так, це Украї́на.", "Yes, this is Ukraine."],
  [marta, "А де Ки́їв?", "And where’s Kyiv?"],
  [learner, "Ки́їв тут.", "Kyiv is here."],
]);
export const panorama = conversation('panorama', [
  [marta, "Де шко́ла?", "Where is the school?"],
  [roman, "Шко́ла тут.", "The school is here."],
  [marta, "А де магази́н?", "And where’s the shop?"],
  [roman, "Магази́н там.", "The shop is there."],
]);
export const welcome = conversation('welcome', [
  [marta, "До́брий день! Мене́ зва́ти Ма́рта. А як вас зва́ти?", "Hello! My name is Marta. And what’s your name?"],
  [olena, "До́брий день! Я Оле́на.", "Hello! I’m Olena."],
  [marta, "Ду́же приє́мно!", "Very nice to meet you!"],
  [olena, "Ду́же приє́мно!", "Very nice to meet you!"],
]);
export const well = conversation('well', [
  [oleh, "Як спра́ви?", "How are you?"],
  [learner, "Ду́же до́бре!", "Very good!"],
]);
export const bag = conversation('bag', [
  [woman, "Будь ла́ска!", "Here you are!"],
  [learner, "Ду́же дя́кую!", "Thank you very much!"],
]);
export const join = conversation('join', [
  [olena, "До́брий день! Я Оле́на.", "Hello! I’m Olena."],
  [learner, "Ду́же приє́мно!", "Very nice to meet you!"],
]);
export const pins = conversation('pins', [
  [roman, "Мене́ зва́ти Рома́н. Я живу́ в Ки́єві.", "My name is Roman. I live in Kyiv."],
  [olena, "А я Оле́на. Я живу́ в Оде́сі.", "And I’m Olena. I live in Odesa."],
]);
export const cities = conversation('cities', [
  [roman, "Це Ки́їв. Я живу́ в Ки́єві.", "This is Kyiv. I live in Kyiv."],
  [olena, "Це Оде́са. Я живу́ в Оде́сі.", "This is Odesa. I live in Odesa."],
]);
export const meeting = conversation('meeting', [
  [marta, "До́брий день! Мене́ зва́ти Ма́рта.", "Hello! My name is Marta."],
  [learner, "До́брий день! Повторі́ть, будь ла́ска!", "Hello! Please say that again."],
  [marta, "Ма́рта.", "Marta."],
  [learner, "Дя́кую!", "Thank you!"],
  [marta, "А як вас зва́ти?", "And what’s your name?"],
  [learner, "Я Андрі́й. Ду́же приє́мно!", "I’m Andrii. Very nice to meet you!"],
  [marta, "Ду́же приє́мно! Ки́їв чи Оде́са?", "Very nice to meet you! Kyiv or Odesa?"],
  [learner, "Я живу́ в Ки́єві.", "I live in Kyiv."],
  [marta, "Дя́кую!", "Thank you!"],
  [learner, "Будь ла́ска!", "You’re welcome!"],
]);
export const farewell = conversation('farewell', [
  [marta, "До поба́чення!", "Goodbye!"],
  [learner, "До поба́чення!", "Goodbye!"],
]);

export const single = {
  andriiBye: { speaker: andrii, line: clip('andrii-bye', "До поба́чення!", "Goodbye!") },
  coverWoman: { speaker: learner, line: clip('cover-woman', "Це жі́нка.", "This is a woman.") },
  coverMan: { speaker: learner, line: clip('cover-man', "Це чолові́к.", "This is a man.") },
  coverSchool: { speaker: learner, line: clip('cover-school', "Це шко́ла.", "This is a school.") },
  andriiCity: { speaker: andrii, line: clip('andrii-city', "До́брий день! Я Андрі́й. Я живу́ в Оде́сі.", "Hello! I’m Andrii. I live in Odesa.") },
  martaCity: { speaker: marta, line: clip('marta-city', "Мене́ зва́ти Ма́рта. Я живу́ в Ки́єві.", "My name is Marta. I live in Kyiv.") },
  olehCity: { speaker: oleh, line: clip('oleh-city', "Я Оле́г. Я живу́ в Ки́єві.", "I’m Oleh. I live in Kyiv.") },
  yourPin: { speaker: learner, line: clip('your-pin', "Дя́кую! Я живу́ в Ки́єві.", "Thank you! I live in Kyiv.") },
  albumCity: { speaker: roman, line: clip('album-city', "Це Украї́на. Це Ки́їв. Я живу́ в Ки́єві.", "This is Ukraine. This is Kyiv. I live in Kyiv.") },
  albumFriend: { speaker: roman, line: clip('album-friend', "Це я, а це Оле́г. Оле́г — друг.", "This is me and this is Oleh. Oleh is a friend.") },
  albumSchool: { speaker: roman, line: clip('album-school', "Тут шко́ла, а там магази́н.", "Here’s the school, and the shop is over there.") },
  albumMagazine: { speaker: roman, line: clip('album-magazine', "Це журна́л.", "This is a magazine.") },
  albumBread: { speaker: roman, line: clip('album-bread', "Хліб — це ї́жа.", "Bread is food.") },
  notebookLive: { speaker: learner, line: clip('notebook-live', "жи́ти — Я живу́ в Ки́єві.", "To live. I live in Kyiv.") },
  notebookRepeat: { speaker: learner, line: clip('notebook-repeat', "повтори́ти — Повторі́ть, будь ла́ска!", "To repeat. Please say that again.") },
  lastKyiv: { speaker: learner, line: clip('last-kyiv', "До́брий день! Я Ма́рта. Я живу́ в Ки́єві.", "Hello! I’m Marta. I live in Kyiv.") },
  lastOdesa: { speaker: learner, line: clip('last-odesa', "До́брий день! Мене́ зва́ти Андрі́й. Я живу́ в Оде́сі.", "Hello! My name is Andrii. I live in Odesa.") },
};
