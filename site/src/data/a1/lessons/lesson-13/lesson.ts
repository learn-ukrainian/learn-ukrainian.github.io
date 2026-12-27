import type { FillInQuestionProps } from '../../../../components/FillIn';
import type { ItemSound } from '../../../../components/SayWord';
import { scene } from '../../../../trail-post/art/scenes';
import type { Lesson } from '../../../../trail-post/lesson/lesson';
import { recordings as first } from '../lesson-01/lesson';
import { contact, cover, tray } from './pictures';

const anna = 'https://www.ukrainianlessons.com/';
const commons = 'https://commons.wikimedia.org/wiki/File:';
const gemini = 'https://ai.google.dev/gemini-api/docs/speech-generation';
const bare = (text: string) => text.replaceAll('\u0301', '');
const ohoiko = (uk: string, en: string, page = 'ph-essential') => ({ uk, en, voice: 'anna', source: anna + page + '/' });
const number = (uk: string, en: string) => ohoiko(uk, en, 'ph-numbers');
const shtooka = (uk: string, en: string, voice = 'halia') => ({ uk, en, voice, source: commons + 'Uk-' + bare(uk) + '.ogg' });
const line = (name: string, uk: string, en: string) => ({ uk, en, voice: `computer-${name}`, source: gemini });

const shared = {
  ya: first.ya, tak: first.tak, ni: first.ni, try: first.try, sim: first.sim,
  'mene-zvaty': first['mene-zvaty'], 'duzhe-pryiemno': first['duzhe-pryiemno'],
};
export const recordings = {
  ...shared,
  nul: number('нуль', 'zero'),
  odyn: number('оди́н', 'one'),
  dva: number('два', 'two'),
  chotyry: number('чоти́ри', 'four'),
  piat: number("п'ять", 'five'),
  shist: number('шість', 'six'),
  visim: number('ві́сім', 'eight'),
  deviat: number("де́в'ять", 'nine'),
  desiat: number('де́сять', 'ten'),
  skilky: ohoiko('Скі́льки?', 'How many?'),
  'dobryi-vechir': ohoiko('До́брий ве́чір!', 'Good evening!'),
  'do-pobachennia': ohoiko('До поба́чення!', 'Goodbye!'),
  'yak-spravy': ohoiko('Як спра́ви?', 'How are you?', 'episode1'),
  diakuiu: ohoiko('Дя́кую!', 'Thank you!'),
  which: ohoiko('Яки́й? Яка́? Яке́? Які́?', 'what, which'),
  mii: ohoiko('мій', 'my'),
  telefon: ohoiko('телефо́н', 'phone', 'ph-needs'),
  ne: ohoiko('не', 'not', 'ph-places'),
  nina: shtooka('Ні́на', 'Nina', 'zhenia'),
  nomer: shtooka('но́мер', 'number (as in a phone number)'),
  mobilnyi: shtooka('мобі́льний', 'mobile'),
  normalno: shtooka('норма́льно', 'fine'),
  trokhy: shtooka('тро́хи', 'a little'),
  foto: { uk: 'фо́то', en: 'photo', voice: 'andriana', source: commons + 'LL-Q8798_(ukr)-Po_ukraińsku_(Andriana)-фото-.wav' },
  'and-ukrainian': line('Leda', 'А украї́нська?', 'And Ukrainian?'),
  'phone-question': line('Puck', 'А но́мер телефо́ну?', 'And the phone number?'),
  give: line('Zephyr', 'Сім, нуль, два, ві́сім.', 'Seven, zero, two, eight.'),
  back: line('Puck', 'Сім, нуль, шість, ві́сім?', 'Seven, zero, six, eight?'),
  correct: line('Zephyr', 'Ні, не шість, а два.', 'No, not six but two.'),
  'tak-diakuiu': line('Zephyr', 'Так, дя́кую!', 'Yes, thank you!'),
  'my-name-nina': line('Zephyr', 'Мене́ зва́ти Ні́на.', 'My name is Nina.'),
  'ya-nina': line('Zephyr', 'Я Ні́на.', 'I’m Nina.'),
  'which-number': line('Leda', 'Яки́й но́мер телефо́ну?', 'What’s the phone number?'),
  'give-7021': line('Zephyr', 'Сім, нуль, два, оди́н.', 'Seven, zero, two, one.'),
  'back-7031': line('Leda', 'Сім, нуль, три, оди́н?', 'Seven, zero, three, one?'),
  'correct-3': line('Zephyr', 'Ні, не три, а два.', 'No, not three but two.'),
  'back-7021': line('Leda', 'Сім, нуль, два, оди́н?', 'Seven, zero, two, one?'),
  'my-number': line('Zephyr', 'Мій но́мер — сім, нуль, два, оди́н.', 'My number is seven, zero, two, one.'),
  'thanks-goodbye': line('Zephyr', 'Так, дя́кую! До поба́чення!', 'Yes, thank you! Goodbye!'),
  'duzhe-pryiemno-leda': line('Leda', 'Ду́же приє́мно!', 'Nice to meet you!'),
  'trokhy-zephyr': line('Zephyr', 'Тро́хи.', 'A little.'),
  'yak-spravy-leda': line('Leda', 'Як спра́ви?', 'How are you?'),
  'normalno-zephyr': line('Zephyr', 'Норма́льно.', 'Fine.'),
};
type Key = keyof typeof recordings;
const sound = (key: Key): ItemSound => ({
  text: recordings[key].uk, url: `/audio/a1/${key in shared ? 'lesson-01' : 'lesson-13'}/${key}.mp3`,
});
const cards = (...keys: Key[]) => keys.map(key => ({ ...sound(key), en: recordings[key].en }));
const byText = (keys: Key[]) => Object.fromEntries(keys.map(key => [recordings[key].uk, sound(key).url]));
const numbers: Key[] = ['nul', 'odyn', 'dva', 'try', 'chotyry', 'piat', 'shist', 'sim', 'visim', 'deviat', 'desiat'];
const word = (n: number) => recordings[numbers[n]].uk;
const dots = numbers.slice(1, 4);
const turns: Key[] = ['back', 'phone-question', 'correct', 'give'];

function choices(options: string[], answer: string, reasons: string[], key: Key) {
  return { options: options.map(text => ({ text, correct: text === answer })), optionWhy: reasons, sounds: [sound(key)] };
}

function hear([n, a, b]: number[], index: number) {
  const options = [n, a, b];
  return {
    question: 'Which number do you hear?',
    host: { kind: 'audio' as const, label: `number ${index + 1}`, url: sound(numbers[n]).url },
    ...choices(options.map(String), String(n), options.map(i => i === n
      ? `${word(n)} means ${recordings[numbers[n]].en}.`
      : `${i} is ${word(i)}.`), numbers[n]),
  };
}

function count(n: number, a: number, b: number, why: string) {
  const options = [n, a, b];
  return {
    question: 'Скі́льки?', image: tray(n),
    ...choices(options.map(word), word(n), options.map(i =>
      i === n ? why : `${word(i)} means ${recordings[numbers[i]].en}.`), numbers[n]),
  };
}

function gap(n: number, position: number, other: string, why: string, whyNot: string): FillInQuestionProps {
  const spelling = bare(word(n));
  const answer = spelling[position];
  return {
    mode: 'orthography', sentence: spelling.slice(0, position) + '___' + spelling.slice(position + 1),
    answer, options: [answer, other], sound: sound(numbers[n]), optionWhy: [why, whyNot],
  };
}

const places = ['First', 'Second', 'Third', 'Fourth'];
function compare(screen: string, read: string) {
  const mismatch = [...screen].findIndex((digit, i) => digit !== read[i]);
  const options = [...places, 'They match'];
  const why = mismatch < 0
    ? `Both end in ${screen}. All four digits agree.`
    : `The ${places[mismatch].toLowerCase()} digit is the first one that differs. The screen shows ${word(+screen[mismatch])} (${screen[mismatch]}), but the caller said ${word(+read[mismatch])} (${read[mismatch]}).`;
  return {
    question: `Screen **${screen}** · Caller **${read}**`,
    ...choices(options, places[mismatch] ?? 'They match', options.map((_, i) => {
      if (i === mismatch || (mismatch < 0 && i === 4)) return why;
      if (i === 4) return 'At least one digit is different.';
      return screen[i] === read[i] ? `Both have ${screen[i]} here.` : 'That digit changes too, but an earlier one has already changed.';
    }), mismatch < 0 ? 'tak' : numbers[+read[mismatch]]),
  };
}

const dictation = [8, 2, 0, 9, 4, 1, 10, 7, 3, 5, 6].map((n, i) => ({
  prompt: `Word ${i + 1}`, answers: [bare(word(n))], sound: sound(numbers[n]),
}));
const rebuild = (key: Key, scrambled: string, explanation: string) => ({
  scrambled, answer: recordings[key].uk, explanation, sound: sound(key),
});

export const lesson: Lesson = {
  number: 13,
  title: 'My phone number',
  subtitle: 'Counting to ten and checking a number',
  description: 'Hear and write the numbers from zero to ten. Catch a wrong digit before a photo goes to the wrong person.',
  cover: {
    scene: cover,
    lead: '{dobryi-vechir} Good evening!',
    text: [
      'The class has finished drawing a map. Olena takes a photo of it, and Nina would like a copy. There are two people called Nina in the evening class. Which one should get the photo?',
      'You’ll need a pencil and paper. All the phone numbers here are made up, and you’ll see only the last four digits.',
    ],
  },
  sounds: {
    ...Object.fromEntries((Object.keys(recordings) as Key[]).map(key => [key, sound(key)])),
    ten: { ...sound('desiat'), text: 'Де́сять.' },
  },
  parts: [
    {
      id: 'evening', title: 'The woman in blue',
      blocks: [
        { p: 'The woman in blue is Olena’s friend {nina} (Nina). They met before the course began.' },
        { table: [
          ['Nina', '{my-name-nina}', 'My name is Nina.'],
          ['Olena', '{duzhe-pryiemno-leda}', 'Nice to meet you!'],
        ] },
        { p: 'After {mene-zvaty} (“My name is …”), Nina adds her name. A shorter introduction starts with {ya} (“I”) — {ya-nina} “I’m Nina.”' },
        { p: 'Back in class this evening, Olena asks how Nina is.' },
        { table: [['Olena', '{yak-spravy-leda}', 'How are you?'], ['Nina', '{normalno-zephyr}', 'Fine.']] },
        { p: 'Later they talk about languages. Nina speaks English. How much Ukrainian does she speak?' },
        { table: [['Olena', '{and-ukrainian}', 'And Ukrainian?'], ['Nina', '{trokhy-zephyr}', 'A little.']] },
        { p: 'Nina holds up her phone. “My phone” is **мій телефо́н**. On Olena’s screen the {foto} (“photo”) helps her pick the right Nina. Below the name, {mobilnyi} means “mobile”.' },
        { pictures: [contact('••••')] },
        { p: 'On the classroom wall there’s a picture of three animals. How far can you count in Ukrainian from memory?' },
        { scene: scene('three-sheep') },
        { exercise: {
          kind: 'match', name: 'One, two, three',
          instruction: 'Count the three animals aloud. Tap each word to hear it, then match it to the dots.',
          pairs: dots.map((key, i) => ({
            left: recordings[key].uk, right: '●'.repeat(i + 1),
            why: `${recordings[key].uk} means ${recordings[key].en} (${i + 1} ${i ? 'dots' : 'dot'}).`,
          })),
          sounds: byText(dots),
        } },
      ],
    },
    {
      id: 'main-text', title: 'Before Olena sends the photo',
      blocks: [
        { p: 'The last four digits on Olena’s phone are still covered. Nina gives the number, and Olena reads it back. Where does Olena’s version first differ? You can follow each line with a finger. What would you say in Nina’s place?' },
        { table: [
          ['Olena', '{which-number}'],
          ['Nina', '{give-7021}'],
          ['Olena', '{back-7031}'],
        ] },
        { p: 'Here’s what Nina says.' },
        { table: [
          ['Nina', '{correct-3}'],
          ['Olena', '{back-7021}'],
          ['Nina', '{tak-diakuiu}'],
        ] },
        { p: 'Olena asked “What’s the phone number?” Nina said seven, zero, two, one. Olena read back seven, zero, three, one. One wrong digit could send the photo to someone else.' },
        { p: 'Nina’s {ni} means “no”. Then she puts {ne} (“not”) before the wrong digit and **а** (“but”) before the right one. “No, not three but two.” Olena changes the third digit and tries again. This time Nina says “Yes, thank you!”' },
      ],
    },
    {
      id: 'contacts', title: 'How many contacts?',
      blocks: [
        { p: 'Olena’s phone has room for ten favourite contacts. Each green square with a person in it is one contact. {skilky} means “How many?”' },
        { pictures: [tray(0)] },
        { p: 'The empty screen gives you {nul} (“zero”).' },
        { pictures: [tray(10)] },
        { p: 'When both rows are full, the answer is {desiat} (“ten”).' },
        { p: 'Olena counts as she fills the spaces. You can tap through each group twice, once to listen and once to count along.' },
        { words: cards(...numbers.slice(0, 4)) },
        { words: cards(...numbers.slice(4, 7)) },
        { words: cards(...numbers.slice(7)) },
        { exercise: {
          kind: 'quiz', name: 'Numbers by ear', instruction: 'Listen and choose the number you hear.',
          questions: [[6, 7, 8], [0, 1, 10], [3, 4, 2], [9, 10, 5], [1, 0, 2], [7, 8, 6],
            [4, 3, 5], [10, 9, 0], [2, 1, 3], [5, 9, 4], [8, 6, 7]].map(hear),
        } },
        { exercise: {
          kind: 'quiz', name: 'Favourite contacts', instruction: 'Count only the squares with a person. Say the answer and choose the word.',
          questions: [
            count(0, 10, 1, 'All the spaces are empty. There are zero contacts.'),
            count(4, 5, 6, 'The first row has four contacts and one space left.'),
            count(7, 3, 8, 'Five in the first row and two in the second make seven.'),
            count(10, 5, 9, 'Both rows are full. Five and five make ten.'),
            count(9, 1, 10, 'Just one of the ten spaces is empty. That leaves nine contacts.'),
          ],
        } },
      ],
    },
    {
      id: 'digits', title: 'A number one digit at a time',
      blocks: [
        { pictures: [contact('7021')] },
        { p: 'Olena has the right number now. In her question, **но́мер телефо́ну** means “phone number”. It’s useful to remember the two words together. On its own, “phone” is {telefon}. That’s the form in **мій телефо́н** (“my phone”).' },
        { p: 'The first of these four forms from lesson 12 goes with {nomer}.' },
        { list: cards('which') },
        { table: [
          ['How many?', '{skilky} — {ten}', 'Ten.'],
          ['My number', '{my-number}', '7021'],
        ] },
        { p: 'Ten can tell you how many contacts there are. In a phone number each place holds a single digit from zero to nine. When you read one digit at a time, say 1 followed by 0 as **оди́н, нуль**. Leaving out a zero changes the number.' },
        { heading: 'Two words with an apostrophe' },
        { words: cards('piat', 'deviat') },
        { p: "The apostrophe keeps **я** separate from the consonant before it. It goes just before **я** in both words. In **п'ять** it follows **п**. In **де́в'ять** it follows **в**. The little stroke above **е** marks stress and disappears in everyday writing. The apostrophe stays." },
        { exercise: {
          kind: 'fill-in', name: 'One missing character', instruction: 'Choose the letter or apostrophe that completes each word.',
          items: [
            gap(5, 1, 'ь', "In п'ять the apostrophe separates п and я.", "The soft sign comes at the end of this word."),
            gap(9, 3, 'і', "In де́в'ять the apostrophe goes between в and я.", "There’s no і in the word for nine."),
            gap(4, 3, 'і', 'Both vowels after т in чоти́ри are и.', 'Here the missing vowel is the same as the last letter.'),
            gap(8, 1, 'и', 'Both vowels in ві́сім are і.', 'The letter и has no dot. Here you need і, which has a dot.'),
          ],
        } },
      ],
    },
    {
      id: 'by-ear', title: 'From ear to paper',
      blocks: [
        { p: 'This time the numbers come in a different order. You can jot down each figure before spelling the word. At the end you should have every number from 0 to 10 once.' },
        { exercise: {
          kind: 'type', name: 'Eleven words', instruction: 'Listen and type the Ukrainian word. Leave off stress marks. Use the apostrophe key for five and nine.',
          items: dictation, rows: [["'", 'у', 'е', 'н', 'ш'], ['і', 'в', 'а', 'п', 'р'], ['о', 'л', 'д', 'я', 'ч'], ['с', 'м', 'и', 'т', 'ь']],
        } },
      ],
    },
    {
      id: 'read-back', title: 'Two calls',
      blocks: [
        { p: 'A caller gives you the last four digits. If two digits have traded places on screen, which one differs first from the left?' },
        { exercise: {
          kind: 'quiz', name: 'Is the screen right?', instruction: 'Read both numbers aloud in Ukrainian, one digit at a time. Choose the first place that differs, or “They match”. The caller has the right number.',
          questions: [compare('7031', '7021'), compare('7021', '7021'), compare('5804', '5804'), compare('5084', '5804')],
        } },
        { heading: 'A note beside the phone' },
        { p: 'Here are the two correct numbers in figures and words. In the second one the eight comes before the zero.' },
        { table: [['7021', '*сім, нуль, два, один*'], ['5804', "*п'ять, вісім, нуль, чотири*"]] },
        { p: 'Can you copy both numbers on paper in figures and in joined handwriting, as in lesson 8? Then, with the model covered, can you read the words back and check your figures one by one?' },
      ],
    },
    {
      id: 'words', title: 'Words from this lesson',
      blocks: [
        { heading: 'Zero to ten' }, { list: cards(...numbers), columns: 2 },
        { heading: 'On the phone' },
        { list: cards('nomer', 'skilky', 'mobilnyi', 'foto', 'mii', 'telefon', 'nina') },
        { list: cards('which', 'phone-question') },
        { heading: 'In conversation' },
        { list: cards('dobryi-vechir', 'mene-zvaty', 'duzhe-pryiemno', 'yak-spravy', 'normalno', 'and-ukrainian', 'trokhy', 'ya', 'ni', 'ne', 'tak', 'diakuiu', 'do-pobachennia') },
        { exercise: {
          kind: 'anagram', name: 'Three more spellings', instruction: 'Put the letters in order to spell the word you hear.',
          items: [
            rebuild('nul', 'ь у н л', 'Zero ends in a soft sign after л.'),
            rebuild('chotyry', 'и р ч и т о', 'Four starts with ч and ends in и.'),
            rebuild('desiat', 'ь с т д я е', 'Ten has я between с and т.'),
          ],
        } },
      ],
    },
    {
      id: 'caller', title: 'Your turn on the phone',
      blocks: [
        { p: 'Someone has already taken your name and asks {phone-question} (“And the phone number?”). This time the last four digits are different. The other person gets one digit wrong.' },
        { exercise: {
          kind: 'order', name: 'One wrong digit', instruction: 'Put the question, your answer, the mistaken read-back and your correction in order.',
          items: turns.map(key => recordings[key].uk), sounds: byText(turns), correct_order: [1, 3, 0, 2],
          explanation: 'The question asks for the number. You give 7028. The other person says six instead of two in third place, so you correct the six.',
        } },
        { heading: 'Can the photo go now?' },
        { p: 'Back in the evening class, you’re Nina. Your number ends in 7021. Give the digits, correct a mistake, then confirm the number when it’s right. Can you answer Olena aloud before you read Nina’s lines below?' },
        { table: [['Olena', '{which-number}'], ['Olena', '{back-7031}'], ['Olena', '{back-7021}']] },
        { p: 'After the last reply you can say {do-pobachennia} (“Goodbye!”).' },
        { heading: 'Nina’s lines' },
        { table: [['1', '{give-7021}'], ['2', '{correct-3}'], ['3', '{thanks-goodbye}']] },
        { p: 'A moment later, the map appears on Nina’s phone.' },
      ],
    },
  ],
  credits: {
    title: 'Voices and pictures',
    text: [
      `Anna Ohoiko of [Ukrainian Lessons](${anna}) reads the [numbers](${anna}ph-numbers/), [everyday words and phrases](${anna}ph-essential/), “[phone](${anna}ph-needs/)”, “[not](${anna}ph-places/)” and “[How are you?](${anna}episode1/)”`,
      `For the Shtooka Project, Halia Raptova reads [number](${recordings.nomer.source}), [mobile](${recordings.mobilnyi.source}), [fine](${recordings.normalno.source}) and [a little](${recordings.trokhy.source}). Zhenia Muzyka reads [Nina](${recordings.nina.source}). Nicolas Vion recorded them ([CC BY 3.0 US](https://creativecommons.org/licenses/by/3.0/us/)).`,
      `Po ukraińsku (Andriana) reads [photo](${recordings.foto.source}) for Lingua Libre ([CC0](https://creativecommons.org/publicdomain/zero/1.0/)). The recordings were trimmed for the lesson.`,
      `Some of the sentences are read by three computer-made voices from [Google Gemini](${gemini}), called Leda, Zephyr and Puck.`,
      'Learn Ukrainian drew the illustrations. The three sheep are based on the [toy whistle “Little Ram”](https://honchar.org.ua/collections/detail/1275) by Kupriian Nechyporuk from the Uman district, Cherkasy region, in the Ivan Honchar Museum. The illustrations are [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).',
    ],
  },
};
