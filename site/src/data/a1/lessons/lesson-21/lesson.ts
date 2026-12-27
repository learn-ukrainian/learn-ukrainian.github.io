import { HANDWRITING_HEIGHT, HANDWRITING_SLANT, layoutHandwriting } from '../../../../components/letterStrokes';
import type { ItemSound } from '../../../../components/SayWord';
import { scene } from '../../../../trail-post/art/scenes';
import type { Lesson } from '../../../../trail-post/lesson/lesson';
import { recordings as first } from '../lesson-01/lesson';
import { cover, head, mystery, placed, print, trays, visitor } from './pictures';

const anna = 'https://www.ukrainianlessons.com/';
const commons = 'https://commons.wikimedia.org/wiki/File:';
const gemini = 'https://ai.google.dev/gemini-api/docs/speech-generation';
const bare = (text: string) => text.replaceAll('\u0301', '');
const ohoiko = (uk: string, en: string, page = 'ph-essential') => ({ uk, en, voice: 'anna', source: anna + page + '/' });
const count = (uk: string, en: string) => ohoiko(uk, en, 'ph-numbers');
const shtooka = (uk: string, en: string, file = bare(uk)) => ({ uk, en, voice: 'halia', source: `${commons}Uk-${file}.ogg` });
const lingua = (uk: string, en: string, voice: string) =>
  ({ uk, en, voice, source: `${commons}LL-Q8798_(ukr)-${voice}-${bare(uk).replaceAll(' ', '_')}.wav` });
const cape = (uk: string, en: string) => lingua(uk, en, 'UnconcernedCape');
// One voice for each person. Leda also reads what stands on a slip, and Puck the learner's own answer to Nina.
const olena = (uk: string, en: string) => ({ uk, en, voice: 'computer-Leda', source: gemini });
const nina = (uk: string, en: string) => ({ uk, en, voice: 'computer-Zephyr', source: gemini });
const andrii = (uk: string, en: string) => ({ uk, en, voice: 'computer-Puck', source: gemini });

const shared = { try: first.try, sim: first.sim };
export const recordings = {
  ...shared,
  nul: count('нуль', 'zero'),
  odyn: count('оди́н', 'one'),
  dva: count('два', 'two'),
  chotyry: count('чоти́ри', 'four'),
  piat: count("п'ять", 'five'),
  shist: count('шість', 'six'),
  visim: count('ві́сім', 'eight'),
  deviat: count("де́в'ять", 'nine'),
  desiat: count('де́сять', 'ten'),
  odynadtsiat: count('одина́дцять', 'eleven'),
  dvanadtsiat: count('двана́дцять', 'twelve'),
  trynadtsiat: count('трина́дцять', 'thirteen'),
  chotyrnadtsiat: count('чотирна́дцять', 'fourteen'),
  piatnadtsiat: count("п'ятна́дцять", 'fifteen'),
  shistnadtsiat: count('шістна́дцять', 'sixteen'),
  simnadtsiat: count('сімна́дцять', 'seventeen'),
  visimnadtsiat: count('вісімна́дцять', 'eighteen'),
  deviatnadtsiat: count("дев'ятна́дцять", 'nineteen'),
  dvadtsiat: count('два́дцять', 'twenty'),
  trydtsiat: count('три́дцять', 'thirty'),
  sorok: count('со́рок', 'forty'),
  piatdesiat: count("п'ятдеся́т", 'fifty'),
  k21: lingua('два́дцять оди́н', 'twenty-one', 'Bicolino34'),
  k22: lingua('два́дцять два', 'twenty-two', 'Bicolino34'),
  k23: cape('два́дцять три', 'twenty-three'),
  k24: cape('два́дцять чоти́ри', 'twenty-four'),
  k25: lingua("два́дцять п'ять", 'twenty-five', 'Bicolino34'),
  k26: cape('два́дцять шість', 'twenty-six'),
  k27: cape('два́дцять сім', 'twenty-seven'),
  k28: cape('два́дцять ві́сім', 'twenty-eight'),
  k29: cape("два́дцять де́в'ять", 'twenty-nine'),
  k31: cape('три́дцять оди́н', 'thirty-one'),
  k42: cape('со́рок два', 'forty-two'),
  k46: cape('со́рок шість', 'forty-six'),

  rik: ohoiko('рік', 'year'),
  year1: count('оди́н рік', 'one year'),
  years234: count('два, три, чоти́ри ро́ки', 'two, three, four years'),
  years56: count("п'ять, шість ро́ків", 'five, six years'),
  'ask-you': shtooka('Скі́льки тобі́ ро́ків?', 'How old are you? (to a friend)', 'скільки_тобі_років'),
  'ask-polite': count('Скі́льки вам ро́ків?', 'How old are you? (polite or plural)'),
  me20: shtooka('Мені́ два́дцять ро́ків.', 'I’m twenty.', 'мені_двадцять_років'),
  'ask-younger': nina('Це твій моло́дший брат?', 'Is this your younger brother?'),
  marko: olena('Так, це Марко́.', 'Yes, this is Marko.'),
  'ask-him': nina('Скі́льки йому́ ро́ків?', 'How old is he?'),
  him11short: olena('Йому́ одина́дцять.', 'He’s eleven.'),
  'and-you': nina('А тобі́?', 'And you?'),
  me18: olena('Мені́ вісімна́дцять ро́ків.', 'I’m eighteen.'),
  'and-me25': andrii("А мені́ два́дцять п'ять ро́ків.", 'And I’m twenty-five.'),
  him11: olena('Йому́ одина́дцять ро́ків.', 'He’s eleven.'),
  'nina-ask-you': nina('Скі́льки тобі́ ро́ків?', 'How old are you?'),
  me21: andrii('Мені́ два́дцять оди́н рік.', 'I’m twenty-one.'),
  me22: andrii('Мені́ два́дцять два ро́ки.', 'I’m twenty-two.'),
  me25: andrii("Мені́ два́дцять п'ять ро́ків.", 'I’m twenty-five.'),
  only1: olena('ті́льки оди́н рік', 'only one year'),
  her3: olena('Їй три ро́ки.', 'She’s three.'),
  'ask-her': nina('Скі́льки їй ро́ків?', 'How old is she?'),
  her48: olena('Їй со́рок ві́сім ро́ків.', 'She’s forty-eight.'),
  him50: olena("Йому́ п'ятдеся́т ро́ків.", 'He’s fifty.'),
  wrong12: nina('Йому́ двана́дцять ро́ків?', 'Is he twelve?'),
  not12: andrii('Ні, йому́ одина́дцять ро́ків.', 'No, he’s eleven.'),

  meni: lingua('мені́', 'to me', 'Bicolino34'),
  yomu: cape('йому́', 'to him'),
  vy: ohoiko('ви', 'you (polite or plural)'),
  mii: ohoiko('мій', 'my'),
  starshyi: shtooka('ста́рший', 'older'),
  molodshyi: shtooka('моло́дший', 'younger'),
  onuk: shtooka('ону́к', 'grandson'),
  onuchka: shtooka('ону́чка', 'granddaughter'),
  'ya-maiu': ohoiko('Я ма́ю', 'I have'),
  foto: { uk: 'фо́то', en: 'photo', voice: 'andriana', source: commons + 'LL-Q8798_(ukr)-Po_ukraińsku_(Andriana)-фото-.wav' },
  skilky: ohoiko('Скі́льки?', 'How many?'),
  tilky: shtooka('ті́льки', 'only'),
  bahato: shtooka('бага́то', 'many'),
  malo: shtooka('ма́ло', 'few'),
  'whose-photo': nina('Чиє́ це фо́то?', 'Whose photo is this?'),
  'dont-know': olena('Я не зна́ю.', 'I don’t know.'),
  car: nina('У те́бе є маши́на?', 'Do you have a car?'),
  'no-car': andrii('Ні, нема́є.', 'No, I don’t.'),
  'and-with-you': andrii('А в те́бе?', 'And do you?'),
  'have-photo': nina('Я ма́ю фо́то.', 'I have a photo.'),
  whose: ohoiko('Чия́? Чиє́? Чиї́?', 'Whose?'),
  unknown: ohoiko('Я не зна́ю.', 'I don’t know.'),
  divchyna: shtooka('ді́вчина', 'young woman'),
  khlopets: shtooka('хло́пець', 'young man'),
  nemaie: shtooka('нема́є', 'there is no, there isn’t'),
  mashyna: shtooka('маши́на', 'car'),
  ranok: ohoiko('ра́нок', 'morning'),
  vechir: ohoiko('ве́чір', 'evening'),
  znaty: ohoiko('зна́ти', 'to know'),
  buty: ohoiko('бу́ти', 'to be'),
  maty: ohoiko('ма́ти', 'to have'),
};
type Key = keyof typeof recordings;
const keys = Object.keys(recordings) as Key[];
const uk = (key: Key) => recordings[key].uk;
const sound = (key: Key): ItemSound => ({ text: uk(key), url: `/audio/a1/${key in shared ? 'lesson-01' : 'lesson-21'}/${key}.mp3` });
const cards = (...items: Key[]) => items.map(key => ({ ...sound(key), en: recordings[key].en }));

const units: Key[] = ['nul', 'odyn', 'dva', 'try', 'chotyry', 'piat', 'shist', 'sim', 'visim', 'deviat'];
const teens: Key[] = ['odynadtsiat', 'dvanadtsiat', 'trynadtsiat', 'chotyrnadtsiat', 'piatnadtsiat', 'shistnadtsiat',
  'simnadtsiat', 'visimnadtsiat', 'deviatnadtsiat'];
const tens: Partial<Record<number, Key>> = { 10: 'desiat', 20: 'dvadtsiat', 30: 'trydtsiat', 40: 'sorok', 50: 'piatdesiat' };
/** A number from 0 to 50 in words, with its stress marks. */
export function inWords(n: number): string {
  if (n < 10) return uk(units[n]);
  if (n > 10 && n < 20) return uk(teens[n - 11]);
  const ten = uk(tens[n - n % 10]!);
  return n % 10 ? `${ten} ${uk(units[n % 10])}` : ten;
}
const keyOf = (n: number): Key => (n > 10 && n < 20 ? teens[n - 11] : n < 10 ? units[n] : tens[n]) ?? `k${n}` as Key;
const numbered = (n: number) => ({ ...sound(keyOf(n)), en: `${n}, ${recordings[keyOf(n)].en}` });
/** The form of “year” follows the last word of the number. One word ends 11 to 14, so they go with the rest. */
export function yearForm(n: number): 'рік' | 'ро́ки' | 'ро́ків' {
  const last = n > 10 && n < 20 ? 0 : n % 10;
  return last === 1 ? 'рік' : last >= 2 && last <= 4 ? 'ро́ки' : 'ро́ків';
}

function hear(right: number, ...others: number[]) {
  const options = [right, ...others].sort((a, b) => a - b);
  return {
    options: options.map(n => ({ text: String(n), correct: n === right })),
    optionWhy: options.map(n => `${n} is ${inWords(n)}.`),
    sounds: [sound(keyOf(right))],
  };
}
const byEar = [hear(20, 12, 2), hear(11, 12, 1), hear(13, 30, 3), hear(12, 20, 2), hear(30, 13, 3), hear(12, 11, 1)]
  .map((item, i) => ({
    question: 'Which number do you hear?',
    host: { kind: 'audio' as const, label: `recording ${i + 1}`, url: item.sounds[0].url }, ...item,
  }));

function sameUnit(right: number) {
  const options = [20, 30, 40].map(ten => ten + right % 10);
  return {
    question: 'Which number is on the back of the print?',
    host: { kind: 'audio' as const, label: 'the number', url: sound(keyOf(right)).url },
    options: options.map(n => ({ text: inWords(n), correct: n === right })),
    optionWhy: options.map(n => n === right ? `Yes, that’s ${n}.` : `That’s ${n}. The unit is the same, but the ten is different.`),
    sounds: [sound(keyOf(right))],
  };
}

const slips = [21, 11, 24, 14, 31, 42, 13, 22, 12];
function why(n: number) {
  if (n < 20) return `${n} is the single word ${inWords(n)}. Every number from 11 to 19 takes ${yearForm(n)}.`;
  return `The last word of ${inWords(n)} is ${uk(units[n % 10])}, so it takes ${yearForm(n)}.`;
}
const forms = ['рік', 'ро́ки', 'ро́ків'] as const;
const piles = Object.fromEntries(forms.map(form => [form,
  slips.filter(n => yearForm(n) === form).map(n => ({ text: String(n), why: why(n) }))]));

function note(n: number, ...replies: Key[]) {
  const form = yearForm(n);
  return {
    question: `Мені́ ${inWords(n)} ___.`,
    options: forms.map(text => ({ text, correct: text === form })),
    optionWhy: forms.map(text => text === form ? why(n)
      : text === 'рік' ? 'You need рік only when the last word is one.'
        : text === 'ро́ки' ? 'You need ро́ки when the last word is two, three or four.'
          : 'You need ро́ків when the last word is five to nine, for the exact tens and for 11 to 19.'),
    sounds: replies.map(sound),
  };
}

const dictate = (items: Key[]) => items.map((key, i) => ({ prompt: `Word ${i + 1}`, answers: [bare(uk(key))], sound: sound(key) }));
const turns: Key[] = ['nina-ask-you', 'me18', 'ask-him', 'him11', 'ask-her', 'her48'];

function joined(text: string) {
  const { width, strokes } = layoutHandwriting(text);
  return {
    width, height: HANDWRITING_HEIGHT, alt: `Joined handwriting for ${text}`,
    svg: `<rect width="${width}" height="${HANDWRITING_HEIGHT}" fill="#fffae8"/>
      <path d="M0 36H${width}M0 60H${width}" stroke="#99bbd2"/>
      <g transform="${HANDWRITING_SLANT}" stroke="#193757" stroke-width="2.6" stroke-linecap="round" fill="none">
      ${strokes.map(({ d, x }) => `<path transform="translate(${x} 0)" d="${d}"/>`).join('')}</g>`,
  };
}
const link = (key: Key) => `[${/[.?]$/.test(uk(key)) ? `«${uk(key)}»` : uk(key)}](${recordings[key].source})`;
const by = (voice: string) => new Intl.ListFormat('en').format(keys.filter(key => recordings[key].voice === voice).map(link));

export const lesson: Lesson = {
  number: 21,
  title: 'How old are you?',
  subtitle: 'Five ages and the numbers up to fifty',
  description: 'Match five ages to the family portraits. Read and write the numbers from 11 to 50 and practise asking and answering questions about age.',
  sounds: Object.fromEntries(keys.map(key => [key, sound(key)])),
  cover: {
    scene: cover,
    lead: 'Olena has made a slip for each of five people in the family photo. She’s written their ages in pencil. Nina has picked up two slips that came loose from the album.',
    text: [
      'One says 11 and the other says 12. Only one of them belongs to Olena’s younger brother. The other is from a different page.',
      'You’ll need a pencil, a sheet of paper and five small paper slips. All the ages belong to people in the pictures. You won’t need to give your own.',
    ],
  },
  parts: [
    { id: 'slips', title: 'Two brothers, two captions', blocks: [
      { scene: print() },
      { p: 'Olena sits in red between her brothers. In lesson 20 each brother got a caption. Which one is **мій ста́рший брат** (“my older brother”), and which is **мій моло́дший брат** (“my younger brother”)?' },
      { words: [{ ...cards('starshyi')[0], image: head('Andrii') }, { ...cards('molodshyi')[0], image: head('Marko') }] },
      { p: 'Their grandparents Hanna and Ostap need other words for the same faces. Marko is their {onuk} (“grandson”) and Olena is their {onuchka} (“granddaughter”).' },
      { p: 'When someone has a birthday, Olena can replace their slip and leave the photo untouched.' },
      { p: 'The words for 11 and 12 start like two numbers you know, {odyn} (“one”) and {dva} (“two”). Which one will you hear at the start of Marko’s age?' },
    ] },
    { id: 'main-text', title: 'Which slip is his?', blocks: [
      { p: 'Nina points to the boy in the striped top. Andrii has come to the table too.' },
      { table: [
        ['Nina', '{ask-younger}'], ['Olena', '{marko}'], ['Nina', '{ask-him}'], ['Olena', '{him11short}'],
        ['Nina', '{and-you}'], ['Olena', '{me18}'], ['Andrii', '{and-me25}'],
      ] },
      { p: 'Which slip would you put under Marko’s portrait?' },
    ] },
    { id: 'frame', title: 'Years to me, years to you', blocks: [
      { p: 'The number in Olena’s answer starts like the word for “one”. Marko is eleven, {odynadtsiat}. Slip 12 goes back in the box.' },
      { p: 'When Olena says “I’m eighteen”, her first word is {meni} (“to me”). In a question to a friend, **тобі́** means “to you”. In the question about Marko, {yomu} means “to him”.' },
      { list: [{ ...sound('ask-him'), en: 'How old is he? (Word for word, “How many to him years?”)' }, ...cards('him11short', 'me18', 'me25')] },
      { p: 'In conversation you can stop after the number, as Olena does when she gives Marko’s age. In the full answer about Marko, **ро́ків** (“years”) comes last. {him11}' },
      { p: 'Olena is old enough to vote. In Ukraine that right starts at eighteen, as article 70 of [the Constitution](https://uk.wikisource.org/wiki/Конституція_України) says.' },
      { heading: 'Your turn' },
      { p: 'You’re Olena. Nina asks {nina-ask-you} (“How old are you?”) Answer aloud before you look back at the conversation. Then answer once more as Andrii.' },
      { words: (['Olena', 'Andrii'] as const).map(who => ({ ...sound('nina-ask-you'), en: `Nina asks ${who}`, image: head(who) })) },
    ] },
    { id: 'teens', title: 'Ten and a few more', blocks: [
      { p: 'Can you still count aloud from {nul} to {desiat}, as you did with the phone numbers? If you get stuck, these four may help.' },
      { row: [sound('piat'), sound('shist'), sound('visim'), sound('deviat')] },
      { p: 'In lesson 13 ten squares filled Olena’s screen. After that you start a second tray.' },
      { pictures: [trays(11, 'Eleven is {odynadtsiat}'), trays(12, 'Twelve is {dvanadtsiat}')] },
      { p: 'Each number from 11 to 19 is one long word. The first part tells you how many squares are in the second tray. The blue part never changes, and the stress is always on its first vowel.' },
      { words: [11, 12, 13, 14, 15, 16, 17, 18, 19].map(n => ({ ...numbered(n), mark: 'на́дцять' })) },
      { p: '{odynadtsiat} has only one **н**. The last letter of **оди́н** drops out. In {chotyrnadtsiat} the last letter of **чоти́ри** drops out too. In {piatnadtsiat}, {shistnadtsiat} and {deviatnadtsiat} there’s no soft sign in the middle. All nine words end in a soft sign.' },
      { heading: 'Is it 12 or 20?' },
      { p: 'These two pairs are easy to mix up. The trays show how far apart they really are.' },
      { pictures: [trays(12, 'Three syllables {dvanadtsiat}'), trays(20, 'Two syllables {dvadtsiat}'),
        trays(13, 'Three syllables {trynadtsiat}'), trays(30, 'Two syllables {trydtsiat}')] },
      { p: 'The bigger number has the shorter word. Its stress falls on the first syllable.' },
      { exercise: { kind: 'quiz', name: 'Eleven to thirty by ear', instruction: 'Listen and choose the number you hear. Then say it back.', questions: byEar } },
      { heading: 'Nine words by ear' },
      { p: 'Scroll until the nine words are out of sight. You’ll hear them in a different order.' },
      { exercise: {
        kind: 'type', name: 'From 11 to 19', instruction: 'Listen and type each number as a word. Leave off the stress marks.',
        items: dictate(['piatnadtsiat', 'odynadtsiat', 'visimnadtsiat', 'dvanadtsiat', 'simnadtsiat', 'chotyrnadtsiat', 'deviatnadtsiat', 'shistnadtsiat', 'trynadtsiat']),
        rows: [["'", 'а', 'в', 'д', 'е'], ['и', 'і', 'м', 'н', 'о'], ['п', 'р', 'с', 'т', 'ц'], ['ч', 'ш', 'ь', 'я']],
      } },
    ] },
    { id: 'tens', title: 'Twenty, thirty, forty, fifty', blocks: [
      { p: 'You know two of the tens already. With two more you can count all the way to fifty.' },
      { words: [20, 30, 40, 50].map(numbered) },
      { p: '{sorok} looks nothing like **чоти́ри**, so it’s one to learn by heart. {piatdesiat} joins **п\'ять** and **де́сять**. Both soft signs have gone, and the stress has moved to the end.' },
      { p: 'Scroll until the four words are out of sight, then write them by ear.' },
      { exercise: {
        kind: 'type', name: 'Four tens', instruction: 'Listen and type the word. Leave off the stress marks.',
        items: dictate(['sorok', 'dvadtsiat', 'piatdesiat', 'trydtsiat']),
        rows: [["'", 'а', 'в', 'д', 'е'], ['и', 'к', 'о', 'п', 'р'], ['с', 'т', 'ц', 'ь', 'я']],
      } },
    ] },
    { id: 'prints', title: 'Fifty prints in a box', blocks: [
      { p: 'Olena writes a number in words on the back of each of her fifty prints. That way, nobody can mistake a 1 for a 7. For 21 to 29, 31 to 39 and 41 to 49 she needs two words. First comes the ten, then the unit (1 to 9). There’s a space between the words and no hyphen.' },
      { heading: 'The first envelope, 21 to 29' },
      { p: 'Join in as you hear each number. Only the second word changes. On your sheet, write any three of the numbers in words.' },
      { list: [21, 22, 23, 24, 25, 26, 27, 28, 29].map(n => ({ ...sound(keyOf(n)), en: String(n) })) },
      { heading: 'The second envelope, 31 to 39' },
      { p: 'This envelope is yours to number. Start with the ten.' },
      { row: [sound('trydtsiat')] },
      { p: 'The prints are out of order. As you hear each unit, put **три́дцять** before it and say the whole number aloud.' },
      { row: [7, 2, 9, 4, 1, 6, 3, 8, 5].map(n => sound(units[n])) },
      { p: 'At the top of a column, write **Три́дцять**. Underneath, write the nine units in words. Beside the column, write any three of the numbers in full. Here’s how 31 sounds.' },
      { row: [sound('k31')] },
      { heading: 'The third envelope, 41 to 49' },
      { p: 'For each print below, read the number aloud in Ukrainian. Start a second column with **Со́рок** and write the nine units in words underneath. Beside the column, write any three of these numbers in full.' },
      { table: [['47', '42', '49'], ['41', '44', '48'], ['46', '43', '45']] },
      { p: 'Two of them are recorded. Did you say them the same way?' },
      { row: (['k42', 'k46'] as Key[]).map(sound) },
      { p: 'Print 50 is on its own at the bottom of the box. It needs only one word, {piatdesiat}.' },
      { exercise: { kind: 'quiz', name: 'Which envelope?', instruction: 'Turn your sheet over. Listen and choose the whole number.', questions: [31, 28, 42, 27, 46, 29].map(sameUnit) } },
      { heading: 'Two numbers by hand' },
      { p: 'Can you read these two numbers in italics? They are *двадцять один* and *сорок вісім*. In italics **т** looks like an English *m*, and **д** has a tail like *g*. Here they are in joined writing, with the same space between the words.' },
      { scene: joined('двадцять один') },
      { scene: joined('сорок вісім') },
      { p: 'After copying both numbers, cover the examples and write them again from memory. Check the soft sign at the end of **два́дцять**. **Ві́сім** has none.' },
    ] },
    { id: 'years', title: 'One year, two years, five years', blocks: [
      { p: 'Three prints in the box show Andrii in three different summers. On the back of each he wrote his age that day. The number changes, and so does the word for “year”.' },
      { list: [
        { ...sound('year1'), en: 'one year' }, { ...sound('years234'), en: 'two, three, four years' }, { ...sound('years56'), en: 'five, six years' },
      ] },
      { p: 'The last word of the number tells you which form of “year” to use.' },
      { head: ['Last word', 'Year', 'Numbers up to 50'], table: [
        ['**оди́н**', '**рік**', '1, 21, 31, 41'],
        ['**два, три, чоти́ри**', '**ро́ки**', '2 to 4, 22 to 24, 32 to 34, 42 to 44'],
        ['anything else', '**ро́ків**', '5 to 20, 25 to 30, 35 to 40, 45 to 50'],
      ] },
      { p: 'How are 11 and 21 different? In **два́дцять оди́н** the last word is **оди́н**, so you say **рік**. But **одина́дцять** is one word, and so are 12, 13 and 14. All the numbers from 11 to 19 go with **ро́ків**.' },
      { exercise: {
        kind: 'sort', name: 'Nine slips, three piles', instruction: 'Say each number aloud, listen for its last word and put the slip in the right pile.',
        groups: piles, sounds: Object.fromEntries(slips.map(n => [String(n), sound(keyOf(n)).url])),
      } },
      { p: 'Coffee has stained the backs of Andrii’s three summer photos. The last word on each one is hard to read.' },
      { exercise: {
        kind: 'quiz', name: 'Three summers', instruction: 'Choose the missing word. Then read the whole line aloud as Andrii.',
        questions: [note(21, 'me21'), note(22, 'me22'), note(25, 'me25')],
      } },
      { p: 'One slip is for a baby. It says {only1} (“only one year”). The word {tilky} means “only”. Andrii’s little daughter Sofiia is three. Which word for “year” does her slip need?' },
      { p: 'Her slip says {her3} “She’s three.” Here **їй** means “to her”. The number is just one word, **три**.' },
    ] },
    { id: 'ages', title: 'Every slip in its place', blocks: [
      { heading: 'Someone you’ve just met' },
      { p: 'At the evening class, Mariia needs the new student’s age for a form. She addresses the visitor politely as {vy}, so in the question **тобі́** becomes **вам**.' },
      { words: [{ ...cards('ask-polite')[0], image: head('Mariia') }, { ...cards('me20')[0], image: visitor }] },
      { p: 'The visitor is twenty. Answer as the visitor at 21, then at 22 and again at 25. Each time, say the number aloud before you choose the form of “year”.' },
      { heading: 'He and she' },
      { p: 'Nina asks about three people in the photo – Olena, her brother Marko and her mother Mariia. For a girl or a woman, use **їй**, as on Sofiia’s slip. For a boy or a man, use **йому́**, as in the question about Marko.' },
      { exercise: {
        kind: 'talk', name: 'Three questions about ages',
        instruction: 'Play each of Nina’s questions and answer aloud as Olena in a full sentence. Then play Olena’s reply to check. Swap roles and ask all three questions as Nina.',
        exchanges: turns.map((key, i) => ({ speaker: i % 2 ? 'Olena' : 'Nina', text: uk(key), translationEn: recordings[key].en, audioUrl: sound(key).url })),
      } },
      { heading: 'Five slips, one mistake' },
      { p: 'On your five slips, write 11, 18, 25, 48 and 50, one age on each. Which four slips can you place under the portraits from memory? Which slip is left for Bohdan?' },
      { p: 'On your own, play the question for each portrait and answer in a full sentence. For Olena and Andrii, answer as the person in the picture. For the other three, give their ages as Olena. With a partner, take turns asking and answering the questions.' },
      { words: (['Marko', 'Olena', 'Andrii', 'Mariia', 'Bohdan'] as const).map((who, i) => ({
        ...sound((['ask-him', 'nina-ask-you', 'nina-ask-you', 'ask-her', 'ask-him'] as Key[])[i]), en: who, image: head(who) })) },
      { p: 'Then Nina finds slip 12 in the box and puts it under Marko. {wrong12} “Is he twelve?” What do you tell her?' },
      { p: 'You could say {not12} “No, he’s eleven.”' },
      { pictures: [placed] },
      { p: 'Did your slips land in the same places? Here are all five answers in full. Olena answers for herself, Marko and her parents.' },
      { list: cards('him11', 'me18', 'me25', 'her48', 'him50') },
    ] },
    { id: 'stranger', title: 'A print nobody knows', blocks: [
      { p: 'One print in the box has no number and no name. Nina holds it up.' },
      { scene: mystery },
      { p: '{whose-photo} “Whose photo is this?” Olena shakes her head. {dont-know} “I don’t know.”' },
      { p: 'There’s a {divchyna} (“young woman”) and a {khlopets} (“young man”). How old is she? And how old is he? Give each of them an age between 11 and 50 and say it in a full sentence. Nobody can check the number, but you can check the word after it.' },
      { p: 'Andrii would like the yellow {mashyna} (“car”). Nina asks him {car} “Do you have a car?” He says {no-car} “No, I don’t.” Then he asks back {and-with-you} “And do you?”' },
      { p: 'A second print shows only a clock, with no name on it either. If the sun is behind it, write {ranok} (“morning”) on the back. If you can see the moon, write {vechir} (“evening”).' },
      { scene: scene('morning-clock') },
      { p: 'Olena looks at the two piles on the table. The numbered pile is tall, so there are {bahato} (“many”) prints in it. The pile without numbers has two, and that’s {malo} (“few”). Nina is happy with just one. She says {have-photo} “I have a photo.”' },
    ] },
    { id: 'words', title: 'Words from this lesson', blocks: [
      { heading: 'From 11 to 19' }, { list: [11, 12, 13, 14, 15, 16, 17, 18, 19].map(numbered) },
      { heading: 'The tens' }, { list: [20, 30, 40, 50].map(numbered) },
      { heading: 'Age' },
      { list: cards('rik', 'year1', 'years234', 'years56', 'ask-you', 'ask-polite', 'meni', 'yomu', 'me20', 'her48') },
      { heading: 'From earlier lessons' },
      { list: cards('starshyi', 'molodshyi', 'mii', 'vy', 'foto', 'mashyna', 'onuk', 'onuchka', 'divchyna', 'khlopets', 'skilky', 'tilky', 'bahato', 'malo', 'nemaie', 'znaty', 'unknown', 'buty', 'car', 'maty', 'ya-maiu', 'ranok', 'vechir', 'whose') },
      { p: '“Whose?” has one more form, **чий**, for a masculine noun such as **брат**.' },
      { exercise: {
        kind: 'anagram', name: 'Mixed letters', instruction: 'Put the letters in order to spell the number.',
        items: [
          { scrambled: 'ц а д ь н в я д а т', answer: uk('dvanadtsiat'), hint: 'twelve', explanation: 'Twelve has the extra syllable, with н after the first а.', sound: sound('dvanadtsiat') },
          { scrambled: 'я д ь а в ц т д', answer: uk('dvadtsiat'), hint: 'twenty', explanation: 'Twenty has no н. Its last five letters are the same as in twelve.', sound: sound('dvadtsiat') },
          { scrambled: 'к о р с о', answer: uk('sorok'), hint: 'forty', explanation: 'Both vowels are о, and the word ends in к.', sound: sound('sorok') },
        ],
      } },
      { p: 'Four slips go back in the box. Nina leaves the fifth one, 50, under the man in the tie. Who is he, and how could you describe him to somebody who can’t see the photo? Lesson 22 gives you the Ukrainian words for that.' },
      { pictures: [{ src: head('Bohdan'), alt: 'Bohdan with dark hair, a moustache, a white collar and a red tie.', caption: 'Bohdan, Olena’s father' }] },
    ] },
  ],
  credits: {
    title: 'Voices and pictures',
    text: [
      `Anna Ohoiko of [Ukrainian Lessons](${anna}) reads the [numbers and years](${anna}ph-numbers/) and the [everyday words and phrases](${anna}ph-essential/).`,
      `For Lingua Libre, UnconcernedCape reads ${by('UnconcernedCape')} ([CC0](https://creativecommons.org/publicdomain/zero/1.0/)). Bicolino34 reads ${by('Bicolino34')} ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)). Po ukraińsku (Andriana) reads ${link('foto')} ([CC0](https://creativecommons.org/publicdomain/zero/1.0/)).`,
      `Halia Raptova reads ${by('halia')}. Nicolas Vion recorded her for the Shtooka Project ([CC BY 3.0 US](https://creativecommons.org/licenses/by/3.0/us/)). The recordings from Wikimedia Commons and Ukrainian Lessons were trimmed and their volume adjusted.`,
      `Some of the sentences are read by three computer-made voices from [Google Gemini](${gemini}), called Leda, Zephyr and Puck.`,
      'Learn Ukrainian drew the album, the portraits and the other pictures. The rooster beside the clock is based on [Rooster among Flowers](https://honchar.org.ua/collections/detail/2952) by Nadiia Bilokin from Petrykivka, 1980s, in the Ivan Honchar Museum in Kyiv. Our drawings are [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).',
    ],
  },
};
