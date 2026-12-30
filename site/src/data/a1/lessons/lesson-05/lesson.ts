import { letterGuides } from '../../../../components/letterGuides';
import { letterImage } from '../../../../components/letterStrokes';
import { scene } from '../../../../trail-post/art/scenes';
import type { Lesson, LessonPicture } from '../../../../trail-post/lesson/lesson';
import { cover, map, pictures, spread } from './pictures';

const anna = 'https://www.ukrainianlessons.com/';
const by = (voice: string, base: string) => (uk: string, en: string, page = '') =>
  ({ uk, en, voice, source: base + page });
const ohoiko = by('anna', anna);
const essential = (uk: string, en: string) => ohoiko(uk, en, 'ph-essential/');
const google = 'https://ai.google.dev/gemini-api/docs/speech-generation';
const leda = by('computer-Leda', google);
const gacrux = by('computer-Gacrux', google);
const achernar = by('computer-Achernar', google);

// Each key names a file. Anna Ohoiko’s recordings from earlier lessons keep their address.
const lines = {
  'dobryi-den': essential('До́брий день!', 'Hello!'),
  'yak-vas-zvaty': essential('Як вас зва́ти?', 'What is your name?'),
  'mene-zvaty': essential('Мене́ зва́ти …', 'My name is …'),
  'duzhe-pryiemno': essential('Ду́же приє́мно!', 'Nice to meet you!'),
  diakuiu: essential('Дя́кую!', 'Thank you!'),
  thanks: essential('Ду́же дя́кую!', 'Thank you very much!'),
  welcome: essential('Будь ла́ска.', 'Please. You’re welcome.'),
  'do-pobachennia': essential('До поба́чення!', 'Goodbye!'),
  povtoryty: ohoiko('повтори́ти', 'to repeat', 'ph-language/'),
  shkola: ohoiko('шко́ла', 'school', 'ph-places/'),
  zhinka: ohoiko('жі́нка', 'woman', 'ph-legal/'),
  cholovik: essential('чолові́к', 'man'),
  yizha: ohoiko('ї́жа', 'food', 'ph-needs/'),
  selo: ohoiko('село́', 'village', 'ph-places/'),
  khlib: ohoiko('хліб', 'bread', 'ph-food/'),
  druh: ohoiko('друг', 'male friend', 'ph-education/'),
  podruha: ohoiko('по́друга', 'female friend', 'ph-education/'),
  druzi: ohoiko('дру́зі', 'friends', 'ph-education/'),
  // At the magazine table: nine lines cut from one take.
  'magazine-editor-ask-name': gacrux('До́брий день! Як вас зва́ти?', 'Hello! What’s your name?'),
  'magazine-mariia-repeat': achernar('До́брий день! Повторі́ть, будь ла́ска.', 'Hello! Could you say that again, please?'),
  'magazine-editor-repeat': gacrux('Як вас зва́ти?', 'What’s your name?'),
  'magazine-mariia-name': achernar('Мене́ зва́ти Марі́я.', 'I’m Mariia.'),
  'magazine-editor-home': gacrux('Де ви живете́?', 'Where do you live?'),
  'magazine-mariia-kyiv': achernar('Я живу́ в Ки́єві.', 'I live in Kyiv.'),
  'magazine-editor-magazine': gacrux('Дя́кую! Ось журна́л.', 'Thank you! Here’s your magazine.'),
  'magazine-mariia-leave': achernar('Ду́же дя́кую! До поба́чення!', 'Thank you very much! Goodbye!'),
  'magazine-editor-goodbye': gacrux('До поба́чення!', 'Goodbye!'),
  // A quieter moment: five lines cut from another take.
  'iryna-editor-hello': gacrux('До́брий день!', 'Hello!'),
  'iryna-mariia-hello': achernar('До́брий день!', 'Hello!'),
  'iryna-editor-iryna': gacrux('Мене́ зва́ти Іри́на. Як вас зва́ти?', 'I’m Iryna. What’s your name?'),
  'iryna-mariia-name': achernar('Мене́ зва́ти Марі́я.', 'I’m Mariia.'),
  'iryna-editor-pleased': gacrux('Ду́же приє́мно!', 'Nice to meet you!'),
  // Phrases and words on their own.
  'mariia-repeat': achernar('Повторі́ть, будь ла́ска.', 'Could you say that again, please?'),
  'editor-copy': gacrux('Ось, будь ла́ска.', 'Here you are.'),
  povtorit: leda('Повторі́ть', 'say that again'),
  kyiv: leda('Ки́їв', 'Kyiv'),
  kyievi: leda('Ки́єві', 'Kyiv, after “in”'),
  'ya-zhyvu-v': leda('Я живу́ в …', 'I live in …'),
  'ya-zhyvu': leda('Я живу́', 'I live'),
  'v-kyievi': leda('в Ки́єві', 'in Kyiv'),
  'zhyvu-v-kyievi': leda('живу́ в Ки́єві', 'live in Kyiv'),
  'zhyvu-leda': leda('живу́', 'I live'),
  zhyty: leda('жи́ти', 'to live'),
  duzhe: leda('ду́же', 'very'),
  diakuvaty: leda('дя́кувати', 'to thank'),
  'vowel-i': leda('і', 'and'),
  'vowel-u': leda('у', 'in'),
  zhurnal: leda('журна́л', 'magazine'),
  ukraina: leda('Украї́на', 'Ukraine'),
  andrii: leda('Андрі́й', 'Andrii'),
  mariia: leda('Марі́я', 'Mariia'),
  'andrii-i-mariia': leda('Андрі́й і Марі́я — дру́зі.', 'Andrii and Mariia are friends.'),
};
type Key = keyof typeof lines;
const first = new Set<Key>(['dobryi-den', 'yak-vas-zvaty', 'mene-zvaty', 'duzhe-pryiemno', 'shkola']);
const second = new Set<Key>(['selo', 'diakuiu']);
const fourth = new Set<Key>(['druh', 'podruha', 'druzi', 'khlib', 'do-pobachennia']);
const url = (key: Key) => {
  const number = first.has(key) ? '01' : second.has(key) ? '02' : fourth.has(key) ? '04' : '05';
  return `/audio/a1/lesson-${number}/${key}.mp3`;
};
const sound = (key: Key) => ({ url: url(key), text: lines[key].uk });
const card = (key: Key) => ({ ...sound(key), en: lines[key].en });
const list = (...keys: Key[]) => keys.map(card);
const byText = (keys: Key[]) => Object.fromEntries(keys.map(key => [lines[key].uk, url(key)]));

const letters = [
  ['Ю', 'diakuiu', '9JdIBYCTWGw'], ['Є', 'kyievi', 'O0bwRyyBQSc'], ['Ї', 'ukraina', 'UcjdjQXhAY8'],
  ['Ч', 'cholovik', 'UsJkbdsY2RA'], ['Ш', 'shkola', '1D-6MIw3OXY'], ['Ж', 'zhinka', 'dIrGVcqPwqM'],
] as const;
const alphabet = letters.map(([upper, key, video], index) => ({
  upper, lower: upper.toLowerCase(), video, handwriting: letterImage(upper + ' ' + upper.toLowerCase()),
  key_word: lines[key].uk, note: lines[key].en,
  sound: url(key),
  sound_type: index < 3 ? 'vowel' : 'consonant',
}));
const hand = (answer: string, key: Key, alt: string, why: string, ...others: [string, string][]) => ({
  emoji: letterImage(answer), alt, answer, sound: sound(key),
  distractors: others.map(([letter]) => letter), optionWhy: [why, ...others.map(([, reason]) => reason)],
});
const labels = ['yizha', 'shkola', 'zhurnal', 'zhinka'] as const;
const gallery = labels.map((key, index) => ({ ...pictures[key], caption: 'Picture ' + (index + 1) }));
const matches: Key[] = ['shkola', 'selo', 'khlib', 'yizha', 'cholovik', 'zhinka'];

// Every line of a scene keeps the speaker’s own recording from the take, also where the words come back.
const table: [string, Key][] = [
  ['Editor', 'magazine-editor-ask-name'], ['Mariia', 'magazine-mariia-repeat'],
  ['Editor', 'magazine-editor-repeat'], ['Mariia', 'magazine-mariia-name'],
  ['Editor', 'magazine-editor-home'], ['Mariia', 'magazine-mariia-kyiv'],
  ['Editor', 'magazine-editor-magazine'], ['Mariia', 'magazine-mariia-leave'],
  ['Editor', 'magazine-editor-goodbye'],
];
const turns = (start: number, end?: number) => table.slice(start, end).map(([speaker, key]) => [speaker, `{${key}}`, lines[key].en]);
// The second scene. The page gives the editor’s greeting, so only one card says «До́брий день!».
const cards: Key[] = ['iryna-mariia-name', 'iryna-editor-pleased', 'iryna-mariia-hello', 'iryna-editor-iryna'];
const order = [2, 3, 0, 1];

// The editor opens both scenes, so her voice comes first.
const whole = (keys: Key[]) => by('computer-Gacrux and computer-Achernar', google)(keys.map(key => lines[key].uk).join(' '), 'Play the conversation');
const scenes = {
  'conversation-lesson-05-magazine': whole(table.map(([, key]) => key)),
  'conversation-lesson-05-iryna': whole(['iryna-editor-hello', ...order.map(index => cards[index])]),
};
export const recordings = { ...lines, ...scenes };
const conversation = (key: keyof typeof scenes) => ({
  url: `/audio/a1/lesson-05/${key}.mp3`, text: scenes[key].uk,
});
const handwriting = ['дякую', 'їжа', 'школа'];

type Option = [Key, string];
/** `line` is the whole line that the learner hears when the answer is only a part of it, or a line of a scene. */
function choose(question: string, [answer, reason]: Option, other: Option, last: Option, image?: LessonPicture, line?: Key) {
  const options: Option[] = [[answer, reason], other, last];
  return {
    question, image, sounds: line ? [sound(line)] : [sound(answer)],
    options: options.map(([key]) => ({ text: lines[key].uk, correct: key === answer })),
    optionWhy: options.map(([, why]) => why),
  };
}
function interpret(key: 'mariia-repeat' | 'magazine-editor-repeat' | 'magazine-editor-magazine', label: string, right: [string, string], ...others: [string, string][]) {
  const options = [right, ...others];
  const read = key === 'mariia-repeat';
  return {
    // The learner reads the request, so its sound comes only after the answer.
    question: read ? `${lines[key].uk} ${label}` : label,
    host: read ? undefined : { kind: 'audio' as const, url: url(key), label },
    sounds: [sound(key)],
    options: options.map(([text], index) => ({ text, correct: index === 0 })),
    optionWhy: options.map(([, why]) => why),
  };
}
const request: Option = ['mariia-repeat', 'Повторі́ть asks the speaker to say it again. Будь ла́ска adds “please”.'];
const welcome: Option = ['welcome', 'This is the reply to someone else’s thanks.'];

const gap = (key: 'kyiv' | 'kyievi', sentence: string, line: Key, label: string, answer: string) => ({
  sentence, answer: lines[key].uk, mode: 'form-choice' as const,
  options: [lines.kyiv.uk, lines.kyievi.uk], optionWhy: [label, answer], sound: sound(line),
});

export const lesson: Lesson = {
  number: 5, title: 'Thank you!', subtitle: 'A name and a place',
  description: 'Ask someone to repeat a question, give your name and say you live in Kyiv. Read and write six more Ukrainian letters.',
  everyWordAloud: true, linesFirst: true,
  sounds: Object.fromEntries((Object.keys(lines) as Key[]).map(key => [key, sound(key)])),
  cover: {
    scene: cover, lead: 'The tram goes by just as the editor asks Mariia a question.',
    text: [
      'Andrii still has the loaf he bought at the shop. His friend Mariia has been to see Vira, and now she’s back. Across the street there’s a notice at the school. A magazine is collecting pictures from all over Ukraine, and the school is taking part.',
      'They go in to put their names down. At the table by the open window, Mariia misses the last few words.',
    ],
  },
  parts: [
    {
      id: 'table', title: 'At the sign-up table',
      blocks: [
        { p: 'Mariia catches the greeting, {iryna-editor-hello} The rest gets lost in the noise.' },
        { p: 'Mariia greets the editor in return. The editor waits, pencil in hand. How can Mariia ask to hear the question again?' },
        { exercise: { kind: 'quiz', name: 'Three lines at the table', instruction: 'Read Mariia’s request, then listen to the other two lines. Choose what each of the three lines means.', questions: [
          interpret('mariia-repeat', 'What does Mariia ask for after the tram goes by?',
            ['The question again', '“Повторі́ть, будь ла́ска.” means “Could you say that again, please?”'],
            ['The editor’s name', 'The editor asks for a name with Як вас зва́ти?'],
            ['A loaf of bread', 'There’s no хліб in her request.']),
          interpret('magazine-editor-repeat', 'What does the editor want to know?',
            ['Mariia’s name', 'Як вас зва́ти? asks for a name.'],
            ['Where the school is', 'The editor is asking who to put on the list.'],
            ['Who came in with her', 'The editor is speaking to Mariia about her own name.']),
          interpret('magazine-editor-magazine', 'The editor has all of Mariia’s details and picks up a magazine. What does she say first?',
            ['Thank you!', 'Дя́кую! thanks Mariia for the details. Then the editor gives her the magazine.'],
            ['Hello!', 'The greeting was До́брий день!'],
            ['Goodbye!', 'До поба́чення! comes when they part.']),
        ] } },
        { heading: 'When you miss a few words' },
        { table: [['Повторі́ть, будь ла́ска.', 'Could you say that again, please?']] },
        { list: list('yak-vas-zvaty') },
        { p: 'In Mariia’s reply, **Повторі́ть** means “say that again”. With **будь ла́ска**, “please”, it’s a polite request you can make to a stranger.' },
        { p: 'Once she hears the question, Mariia starts with Мене́ зва́ти … and gives her name, Марі́я.' },
      ],
    },
    {
      id: 'letters', title: 'Six letters in the pictures',
      blocks: [
        { p: 'The editor marks where each contributor lives. On the wall is a map of Украї́на, Ukraine, with pins for the people who have already signed up. Mariia looks for Ки́їв, Kyiv, in the north of the country.' },
        { p: 'There’s no pin for Mariia yet. She finds the city by the river and gets her answer ready. Я живу́ в Ки́єві. “I live in Kyiv.” Look at the end of the city name in her answer.' },
        { letters: ['Ю', 'Є', 'Ї'] },
        { p: 'Дя́кую! ends in **ю**. The city in Mariia’s answer has **є**, and the name of the country has **ї**.' },
        { table: [['**ю**', 'Дя́кую!', 'Thank you!'], ['**є**', '**Ки́єві**', 'Kyiv, after “in”'], ['**ї**', 'Украї́на', 'Ukraine']] },
        { p: 'All three follow a vowel here. Like **я** at the end of Марі́я, each stands for two sounds. First comes **й**, then the vowel. For **ю** the vowel is **у**, for **є** it’s **е**, and for **ї** it’s **і**.' },
        { p: 'At the start of a word, all three also stand for two sounds. Directly after a consonant letter, **ю** and **є** work like **я**. They stand for just the vowel and show that the consonant is soft. **Ї** always stands for two sounds.' },
        { scene: scene('apples-and-jug') },
        { p: 'The editor opens a copy of the magazine, журна́л, at the food page. Its heading is ї́жа, “food”.' },
        { scene: scene('ram-and-schoolbooks') },
        { letters: ['Ч', 'Ш', 'Ж'] },
        { p: 'The next three pictures show a man, the school and a woman. Each label begins with a different consonant.' },
        { words: (['cholovik', 'shkola', 'zhinka'] as const).map(key => ({ ...card(key), mark: lines[key].uk[0], image: pictures[key].src })) },
        { p: 'The **ж** in жі́нка also starts журна́л. It comes in the middle of ї́жа. And the **ч** of чолові́к is in a farewell you already know by ear, До поба́чення!' },
        { heading: 'In print and in italics' },
        { p: 'Here are the same letters in italics. The three strokes of *ш* stand side by side, and the two dots of *ї* stay above the letter even when it leans.' },
        { table: [['**Ю ю**', '*Ю ю*'], ['**Є є**', '*Є є*'], ['**Ї ї**', '*Ї ї*'], ['**Ч ч**', '*Ч ч*'], ['**Ш ш**', '*Ш ш*'], ['**Ж ж**', '*Ж ж*']], head: ['Print', 'Italics'] },
        { alphabet },
        { exercise: { kind: 'watch', name: 'Six letters with Anna', instruction: 'Repeat each example after Anna.', items: alphabet.map(({ video, upper, lower }) => ({
          video: 'https://www.youtube.com/watch?v=' + video, letter: upper + ' ' + lower,
        })) } },
        { exercise: { kind: 'find', name: 'One letter in each word', instruction: 'Tap the small letter that matches the capital. Read the whole word aloud.', rows: alphabet.map(({ upper, lower, key_word, sound: url }) => ({
          instruction: upper, text: [...key_word.replaceAll('́', '').replace('!', '')].join(' '),
          correctWords: [lower], sound: url ? { text: key_word, url } : undefined,
        })) } },
        { pictures: gallery },
        { exercise: { kind: 'anagram', name: 'Picture labels', instruction: 'Find the picture with the same number. Listen and put the letters in order.', items: labels.map((key, index) => ({
          hint: gallery[index].caption,
          scrambled: ['ж а ї', 'л о ш а к', 'р л у ж а н', 'к ж а і н'][index],
          answer: lines[key].uk, explanation: lines[key].en, sound: sound(key),
        })) } },
      ],
    },
    {
      id: 'pen', title: 'A label by hand',
      blocks: [
        { p: 'The editor writes the labels in joined handwriting. A short stroke often leads from one letter straight into the next.' },
        { exercise: { kind: 'picture-to-letter', name: 'Print and pen', title: 'Which letter is it?', instruction: 'Choose the matching letter in print.', items: [
          hand('ю', 'diakuiu', 'A stroke joined to an oval', 'A short bridge joins the stroke and the oval.', ['о', 'о has only the oval.'], ['і', 'і has a dot above a single stroke.']),
          hand('є', 'kyievi', 'An open curve with a short line inside', 'The little bar sits inside the curve of є.', ['с', 'с has no bar.'], ['о', 'о closes on the right.']),
          hand('ї', 'ukraina', 'One short stroke with two dots above it', 'The two dots belong to ї.', ['і', 'і has one dot.'], ['й', 'й has a curved mark above two strokes.']),
          hand('ч', 'cholovik', 'A shallow cup with a longer stroke on the right', 'The cup of ч stays above the writing line.', ['и', 'Both turns of и touch the line.'], ['ш', 'All three strokes of ш reach the writing line.']),
          hand('ш', 'shkola', 'Three downstrokes with turns along the line', 'All three strokes of ш reach the writing line.', ['и', 'и has two downstrokes.'], ['ч', 'Only the last stroke of ч reaches the writing line.']),
          hand('ж', 'zhinka', 'Curves on either side of a straight stroke', 'The curves of ж meet the middle stroke.', ['х', 'х has no middle stroke.'], ['є', 'є has just one open curve.']),
        ] } },
        { heading: 'Where the letters join' },
        { p: 'Capitals reach the top line. The small letters here reach the middle line, with room above it for both dots of **ї**. The red ring only marks the place where two letters join. You don’t write it.' },
        { guide: { letters: letterGuides(...letters.map(([upper]) => upper)), words: handwriting } },
        { exercise: { kind: 'handwriting', name: 'Three words', instruction: 'Trace the letters and words. Then write їжа on the empty line without tracing. Use Compare to check both dots.', guided: true,
          lines: [...alphabet.map(({ upper, lower }) => upper + ' ' + lower), ...handwriting], copy: 'їжа', sounds: [sound('diakuiu'), sound('yizha'), sound('shkola')] } },
      ],
    },
    {
      id: 'map', title: 'A pin on the map',
      blocks: [
        { p: 'Mariia’s name is on the list. Now the editor picks up a pin and asks where Mariia lives.' },
        { table: [['Де ви живете́?', 'Where do you live?'], ['Я живу́ в Ки́єві.', 'I live in Kyiv.']] },
        { p: '**Де ви живете́?** is a polite question to someone you’ve just met, like Як вас зва́ти? For now it’s one whole phrase.' },
        { scene: map },
        { p: 'The editor puts Mariia’s pin in the map, by the river. Its label is Ки́їв. The editor also has a picture of a village, село́. Andrii rests his loaf of bread, хліб, beside it.' },
        { table: [['1. On the pin', '___'], ['2. Mariia’s answer', '**Я живу́ в …**']] },
        { exercise: { kind: 'fill-in', name: 'Two spaces for one city', instruction: 'Choose the missing word for line 1, then for line 2.', items: [
          gap('kyiv', '___', 'kyiv', 'Ки́їв is the name on the pin.', 'Ки́єві follows в in Mariia’s sentence. The label has only the name of the city.'),
          gap('kyievi', 'Я живу́ в ___.', 'magazine-mariia-kyiv', 'Ки́їв fits the label. The answer needs the form that follows в here.', 'After в in this answer, Ки́їв becomes Ки́єві.'),
        ] } },
        { heading: 'Where Mariia lives' },
        { table: [['Ки́їв', 'Kyiv'], ['Я живу́ в Ки́єві.', 'I live in Kyiv.']] },
        { p: 'The label names the city. In the answer, **Я живу́** means “I live” and **в Ки́єві** means “in Kyiv”. **Ки́їв** becomes **Ки́єві**. The first two letters stay the same. **ї** changes to **є**, and **і** comes at the end. The stress stays on **и**.' },
        { p: 'Another place can have a different ending. For Kyiv, keep the whole answer together. Я живу́ в Ки́єві.' },
        { exercise: { kind: 'match', name: 'Six labels', instruction: 'Tap each word to hear it, then tap its meaning.', pairs: matches.map(key => ({
          left: lines[key].uk, right: lines[key].en, why: lines[key].uk + ' means “' + lines[key].en + '”.',
        })), sounds: byText(matches) } },
        { exercise: { kind: 'stress', name: 'Word stress', instruction: 'Listen and choose the stressed vowel.', sounds: [sound('cholovik'), sound('shkola'), sound('yizha'), sound('selo')] } },
      ],
    },
    {
      id: 'main-text', title: 'A copy to take home',
      blocks: [
        { p: 'The magazine is a gift for Mariia. Дя́кую! would be fine, but **ду́же**, “very”, makes her thanks warmer. Ду́же дя́кую! “Thank you very much!”' },
        { p: 'Here’s how it went at the table. A tram rattles past the open window just as the editor asks Mariia’s name.' },
        { table: turns(0, 4) },
        { p: 'The editor writes down Mariia’s name and picks up a pin.' },
        { table: turns(4, 6) },
        { p: 'The editor puts in the pin and hands Mariia a copy.' },
        { table: turns(6), conversation: conversation('conversation-lesson-05-magazine') },
        { p: 'The editor’s Дя́кую! is for the details. Mariia’s warmer thanks are for the gift.' },
        { p: 'On a quiet day the same meeting goes differently. The editor has time to introduce herself. This is how she begins.' },
        { table: [['Editor', '{iryna-editor-hello}', lines['iryna-editor-hello'].en]] },
        { exercise: { kind: 'order', name: 'A quieter moment', instruction: 'This time there’s no tram. The editor has greeted Mariia. Mariia speaks next, and the two take turns. Put the next four lines in order. You’ll hear each line as you tap it. Ду́же приє́мно! from lesson 1 means “Nice to meet you!”', items: cards.map(key => lines[key].uk), correct_order: order,
          explanation: 'The editor greets Mariia. Mariia greets her back. The editor gives her own name and asks Mariia’s. Mariia answers, and the editor says she’s pleased to meet her.',
          sounds: byText(cards), conversation: conversation('conversation-lesson-05-iryna') } },
        { exercise: { kind: 'quiz', name: 'Your turn at the table', instruction: 'Say each reply aloud, using your own name. Then choose the words Mariia used in the same situation.', questions: [
          choose('The tram goes by. How do you ask to hear the question again?', request,
            ['welcome', 'On its own, this doesn’t ask for the question again. Повторі́ть does that.'],
            ['yak-vas-zvaty', 'This is the editor’s question. It asks for your name.'], pictures.tram, 'magazine-mariia-repeat'),
          choose('The editor asks your name. How does Mariia finish **Мене́ зва́ти …**?', ['mariia', 'Mariia gives her own name.'], ['andrii', 'Andrii is the friend with the loaf.'], ['kyiv', 'Kyiv is the city on the map.'], pictures.zhinka, 'magazine-mariia-name'),
          choose('The editor asks Де ви живете́? How does Mariia finish **Я живу́ в …**?', ['kyievi', 'After в in this answer, Ки́їв becomes Ки́єві.'], ['kyiv', 'Ки́їв is the label on the pin.'], ['ukraina', 'Украї́на is the country’s name on a map. Its ending would also change after в. Here Mariia names the city.'], pictures.pin, 'magazine-mariia-kyiv'),
          choose('The magazine is yours to keep. How do you thank the editor warmly?', ['thanks', 'Ду́же adds “very much” to your thanks.'], welcome,
            ['mariia-repeat', 'This asks the speaker to say something again. It doesn’t thank anyone.'], pictures.zhurnal, 'magazine-mariia-leave'),
        ] } },
      ],
    },
    {
      id: 'words', title: 'Words from this lesson',
      blocks: [
        { heading: 'At the table' },
        { list: list('dobryi-den', 'yak-vas-zvaty', 'mene-zvaty') },
        { list: list('mariia-repeat', 'magazine-editor-home', 'magazine-mariia-kyiv', 'magazine-editor-magazine', 'editor-copy', 'duzhe-pryiemno') },
        { list: list('diakuiu', 'thanks', 'welcome', 'do-pobachennia') },
        { heading: 'In a dictionary' },
        { p: 'Mariia says живу́, “I live”. In a dictionary you’ll find it under **жи́ти**, “to live”.' },
        { list: list('zhyty', 'povtoryty', 'diakuvaty') },
        { heading: 'Short words' },
        { list: list('duzhe') },
        { table: [['**в**, {vowel-u}', 'in'], ['{vowel-i}, **й**', 'and']] },
        { p: 'Both **в** and **у** can mean “in”. Both **і** and **й** can mean “and”. The sounds on either side help you choose the form that’s easier to say. In **живу́ в Ки́єві**, **в** comes between a vowel and a consonant.' },
        { heading: 'People and places' },
        { p: 'The editor wants a caption for a picture of the two friends. The word {vowel-i} joins their names.' },
        { p: 'Андрі́й і Марі́я — дру́зі. Andrii and Mariia are friends.' },
        { p: 'The dash stands where English has “are”.' },
        { list: list('druh', 'podruha', 'druzi', 'zhinka', 'cholovik', 'ukraina', 'kyiv', 'shkola', 'selo'), columns: 2 },
        { heading: 'On the page' },
        { list: list('yizha', 'khlib', 'zhurnal'), columns: 2 },
        { scene: spread },
        { p: 'There’s a surprise on the food page. The loaf in the picture looks just like Andrii’s. Over lunch the friends will choose pictures of their own.' },
        { exercise: { kind: 'quiz', name: 'Another page', instruction: 'Choose a caption for each picture.', questions: [
          choose('Which label describes both people together?', ['druzi', 'Дру́зі names the two friends together.'], ['druh', 'Друг names one friend, Andrii.'], ['podruha', 'По́друга names one friend, Mariia.'], pictures.friends),
          choose('Which word names the whole magazine?', ['zhurnal', 'Журна́л is the magazine.'], ['yizha', 'Ї́жа is the subject of one page.'], ['khlib', 'Хліб names the loaf in the picture.'], pictures.zhurnal),
          choose('Which label names this building?', ['shkola', 'Шко́ла is the school where the friends signed up.'], ['selo', 'Село́ names a whole village.'], ['ukraina', 'Украї́на is a country.'], pictures.shkola),
          choose('Which label describes this group of houses in the countryside?', ['selo', 'Село́ means “village”.'], ['kyiv', 'Ки́їв is the city on the map.'], ['shkola', 'Шко́ла is one building.'], pictures.selo),
        ] } },
      ],
    },
  ],
  credits: {
    title: 'Voices and pictures',
    text: [
      `Anna Ohoiko of [Ukrainian Lessons](${anna}) reads the [greetings, the name exchange, “man” and thanks](${anna}ph-essential/), [to repeat](${anna}ph-language/), [friends](${anna}ph-education/), [woman](${anna}ph-legal/), [food](${anna}ph-needs/), [bread](${anna}ph-food/) and [school and village](${anna}ph-places/). © Ukrainian Lessons. The [alphabet videos](${anna}ukrainian-alphabet/) are hers too.`,
      `The editor speaks with Gacrux and Mariia with Achernar. Leda reads the other words and the examples. All three are computer-made voices from [Google Gemini](${google}).`,
      'Learn Ukrainian drew the illustrations and handwriting. The [ram from Pistyn](https://honchar.org.ua/collections/detail/2977) and the [jug from Malyi Rozhyn](https://honchar.org.ua/collections/detail/1128) are in the Ivan Honchar Museum in Kyiv. Our drawings are [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).',
    ],
  },
};
