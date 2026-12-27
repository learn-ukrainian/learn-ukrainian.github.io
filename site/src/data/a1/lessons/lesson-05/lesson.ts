import { letterGuides } from '../../../../components/letterGuides';
import { letterImage } from '../../../../components/letterStrokes';
import { scene } from '../../../../trail-post/art/scenes';
import type { Lesson, LessonPicture } from '../../../../trail-post/lesson/lesson';
import { cover, map, pictures, spread } from './pictures';

const anna = 'https://www.ukrainianlessons.com/';
const commons = 'https://commons.wikimedia.org/wiki/File:';
const by = (voice: string, base: string) => (uk: string, en: string, page = '') =>
  ({ uk, en, voice, source: base + page });
const ohoiko = by('anna', anna);
const essential = (uk: string, en: string) => ohoiko(uk, en, 'ph-essential/');
const halia = by('halia', commons + 'Uk-');
const zhenia = by('zhenia', commons + 'Uk-');
const google = 'https://ai.google.dev/gemini-api/docs/speech-generation';
const leda = by('computer-Leda', google);
const zephyr = by('computer-Zephyr', google);

// Each key names a file. Recordings already on the alphabet page keep their original URL.
export const recordings = {
  'dobryi-den': essential('До́брий день!', 'Hello!'),
  'yak-vas-zvaty': essential('Як вас зва́ти?', 'What is your name?'),
  'mene-zvaty': essential('Мене́ зва́ти …', 'My name is …'),
  diakuiu: essential('Дя́кую!', 'Thank you!'),
  thanks: essential('Ду́же дя́кую!', 'Thank you very much!'),
  welcome: essential('Будь ла́ска.', 'Please. You’re welcome.'),
  goodbye: essential('До поба́чення!', 'Goodbye!'),
  zhyvu: ohoiko('живу́', 'I live', 'episode4/'),
  povtoryty: ohoiko('повтори́ти', 'to repeat', 'ph-language/'),
  ukraina: ohoiko('Украї́на', 'Ukraine', 'express-support-to-ukrainians/'),
  duzhe: essential('ду́же', 'very'),
  shkola: ohoiko('шко́ла', 'school', 'ph-education/'),
  'vowel-u': halia('у', 'in', 'у.ogg'),
  zhinka: halia('жі́нка', 'woman', 'жінка.ogg'),
  cholovik: essential('чолові́к', 'man'),
  yizha: ohoiko('ї́жа', 'food', 'ph-needs/'),
  zhurnal: halia('журна́л', 'magazine', 'журнал.ogg'),
  selo: ohoiko('село́', 'village', 'ph-places/'),
  khlib: ohoiko('хліб', 'bread', 'ph-food/'),
  druh: ohoiko('друг', 'male friend', 'ph-education/'),
  podruha: ohoiko('по́друга', 'female friend', 'ph-education/'),
  druzi: ohoiko('дру́зі', 'friends', 'ph-education/'),
  andrii: zhenia('Андрі́й', 'Andrii', 'Андрій.ogg'),
  mariia: zhenia('Марі́я', 'Mariia', 'Марія.ogg'),
  kyiv: by('tohaomg', commons)('Ки́їв', 'Kyiv', 'LL-Q8798_(ukr)-Tohaomg-Київ.wav'),
  // The editor (Zephyr) and Mariia (Leda) keep their voices from the first line to the last.
  'editor-dobryi-den': zephyr('До́брий день!', 'Hello!'),
  'editor-yak-vas-zvaty': zephyr('Як вас зва́ти?', 'What’s your name?'),
  'editor-diakuiu': zephyr('Дя́кую!', 'Thank you!'),
  'editor-welcome': zephyr('Будь ла́ска.', 'You’re welcome.'),
  'editor-goodbye': zephyr('До поба́чення!', 'Goodbye!'),
  'mariia-repeat': leda('Повторі́ть, будь ла́ска.', 'Could you say that again, please?'),
  'mene-zvaty-mariia': leda('Мене́ зва́ти Марі́я.', 'My name is Mariia.'),
  'mariia-city': leda('Я живу́ в Ки́єві.', 'I live in Kyiv.'),
  'mariia-thanks': leda('Ду́же дя́кую!', 'Thank you very much!'),
  'druzi-line': leda('Андрі́й і Марі́я — дру́зі.', 'Andrii and Mariia are friends.'),
};
type Key = keyof typeof recordings;
const printed = {
  kyievi: 'Ки́єві',
};
type Example = Key | keyof typeof printed;
const hasAudio = (key: Example): key is Key => key in recordings;
const text = (key: Example) => hasAudio(key) ? recordings[key].uk : printed[key];
const first = new Set<Key>(['dobryi-den', 'yak-vas-zvaty', 'mene-zvaty', 'zhurnal', 'andrii', 'kyiv', 'vowel-u']);
const url = (key: Key) => `/audio/a1/lesson-${first.has(key) ? '01' : '05'}/${key}.mp3`;
const sound = (key: Key) => ({ url: url(key), text: recordings[key].uk });
const card = (key: Key) => ({ ...sound(key), en: recordings[key].en });
const list = (...keys: Key[]) => keys.map(card);
const byText = (keys: Key[]) => Object.fromEntries(keys.map(key => [recordings[key].uk, url(key)]));

const letters = [
  ['Ю', 'diakuiu', '9JdIBYCTWGw'], ['Є', 'kyievi', 'O0bwRyyBQSc'], ['Ї', 'ukraina', 'UcjdjQXhAY8'],
  ['Ч', 'cholovik', 'UsJkbdsY2RA'], ['Ш', 'shkola', '1D-6MIw3OXY'], ['Ж', 'zhinka', 'dIrGVcqPwqM'],
] as const;
const alphabet = letters.map(([upper, key, video], index) => ({
  upper, lower: upper.toLowerCase(), video, handwriting: letterImage(upper + ' ' + upper.toLowerCase()),
  key_word: text(key), note: key === 'kyievi' ? 'Kyiv, after “in”' : recordings[key].en,
  sound: hasAudio(key) ? url(key) : undefined,
  sound_type: index < 3 ? 'vowel' : 'consonant',
}));
const hand = (answer: string, key: Example, alt: string, why: string, ...others: [string, string][]) => ({
  emoji: letterImage(answer), alt, answer, sound: hasAudio(key) ? sound(key) : undefined,
  distractors: others.map(([letter]) => letter), optionWhy: [why, ...others.map(([, reason]) => reason)],
});
const labels = ['yizha', 'shkola', 'zhurnal', 'zhinka'] as const;
const gallery = labels.map((key, index) => ({ ...pictures[key], caption: 'Picture ' + (index + 1) }));
const matches: Key[] = ['shkola', 'selo', 'khlib', 'yizha', 'cholovik', 'zhinka'];
const cues: Key[] = ['mene-zvaty-mariia', 'editor-goodbye', 'editor-dobryi-den', 'editor-yak-vas-zvaty'];
const handwriting = ['дякую', 'їжа', 'школа'];

type Option = [Example, string];
/** `line` is the whole line that the learner hears when the answer is only a part of it, or a line of a scene. */
function choose(question: string, [answer, reason]: Option, other: Option, last: Option, image?: LessonPicture, line?: Key) {
  const options: Option[] = [[answer, reason], other, last];
  return {
    question, image, sounds: line ? [sound(line)] : hasAudio(answer) ? [sound(answer)] : undefined,
    options: options.map(([key]) => ({ text: text(key), correct: key === answer })),
    optionWhy: options.map(([, why]) => why),
  };
}
function interpret(key: 'mariia-repeat' | 'editor-yak-vas-zvaty' | 'editor-diakuiu', label: string, right: [string, string], ...others: [string, string][]) {
  const options = [right, ...others];
  const read = key === 'mariia-repeat';
  return {
    // The learner reads the request, so its sound comes only after the answer.
    question: read ? `${recordings[key].uk} ${label}` : label,
    host: read ? undefined : { kind: 'audio' as const, url: url(key), label },
    sounds: [sound(key)],
    options: options.map(([text], index) => ({ text, correct: index === 0 })),
    optionWhy: options.map(([, why]) => why),
  };
}
const request: Option = ['mariia-repeat', 'Повторі́ть asks the speaker to say it again. Будь ла́ска adds “please”.'];
const welcome: Option = ['welcome', 'This is the reply to someone else’s thanks.'];

const gap = (key: 'kyiv' | 'kyievi', sentence: string, line: Key, label: string, answer: string) => ({
  sentence, answer: text(key), mode: 'form-choice' as const,
  options: [recordings.kyiv.uk, printed.kyievi], optionWhy: [label, answer], sound: sound(line),
});

export const lesson: Lesson = {
  number: 5, title: 'Thank you!', subtitle: 'A name and a place',
  description: 'Ask someone to repeat a question, give your name and say you live in Kyiv. Read and write six more Ukrainian letters.',
  sounds: Object.fromEntries((Object.keys(recordings) as Key[]).map(key => [key, sound(key)])),
  cover: {
    scene: cover, lead: 'The tram goes by just as the editor asks Mariia a question.',
    text: [
      'Andrii still has the loaf he bought at the shop. Across the street, his friend Mariia spots a notice at the school. A local magazine wants pictures of the neighbourhood.',
      'They go in to put their names down. At the table by the open window, Mariia misses the last few words.',
    ],
  },
  parts: [
    {
      id: 'table', title: 'At the sign-up table',
      blocks: [
        { p: 'Mariia catches the greeting, {editor-dobryi-den} The rest gets lost in the noise.' },
        { p: 'The editor waits, pencil in hand. How can Mariia ask to hear the question again?' },
        { exercise: { kind: 'quiz', name: 'Three lines at the table', instruction: 'Read Mariia’s request. Choose what each of the three lines means.', questions: [
          interpret('mariia-repeat', 'What does Mariia ask for after the tram goes by?',
            ['The question again', '“Повторі́ть, будь ла́ска.” means “Could you say that again, please?”'],
            ['The editor’s name', 'A question about a name would begin with Як.'],
            ['A loaf of bread', 'There’s no хліб in her request.']),
          interpret('editor-yak-vas-zvaty', 'What does the editor want to know?',
            ['Mariia’s name', 'Як вас зва́ти? asks for a name.'],
            ['Where the school is', 'The editor is asking who to put on the list.'],
            ['Who came in with her', 'The editor is speaking to Mariia about her own name.']),
          interpret('editor-diakuiu', 'What does the editor say after getting Mariia’s details?',
            ['Thank you!', 'Дя́кую! is the editor’s way of thanking Mariia.'],
            ['Hello!', 'The greeting was До́брий день!'],
            ['Goodbye!', 'До поба́чення! comes when they part.']),
        ] } },
        { heading: 'When you miss a few words' },
        { table: [['{mariia-repeat}', 'Could you say that again, please?']] },
        { list: list('yak-vas-zvaty') },
        { p: 'In Mariia’s reply, **Повторі́ть** means “say that again”. With **будь ла́ска**, “please”, it’s a polite request you can make to a stranger.' },
        { p: 'Once she hears the question, Mariia starts with {mene-zvaty} and gives her name, {mariia}.' },
      ],
    },
    {
      id: 'letters', title: 'Six letters in the pictures',
      blocks: [
        { p: 'The editor wants to know where each contributor lives. On the wall is a map of {ukraina}, Ukraine. Mariia finds {kyiv}, Kyiv.' },
        { p: 'She points to the pin by the river. {mariia-city} “I live in Kyiv.” Look at the end of the city name in her answer.' },
        { letters: ['Ю', 'Є', 'Ї'] },
        { p: 'The editor’s {diakuiu} ends in **ю**. The city in Mariia’s answer has **є**, and the name of the country has **ї**.' },
        { table: [['**ю**', '{diakuiu}', 'Thank you!'], ['**є**', '**Ки́єві**', 'Kyiv, after “in”'], ['**ї**', '{ukraina}', 'Ukraine']] },
        { p: 'All three follow a vowel here. Like **я** at the end of {mariia}, each stands for two sounds. First comes **й**, then the vowel. For **ю** the vowel is **у**, for **є** it’s **е**, and for **ї** it’s **і**.' },
        { p: 'At the start of a word, all three also stand for two sounds. Directly after a consonant letter, **ю** and **є** work like **я**. They stand for just the vowel and show that the consonant is soft. **Ї** always stands for two sounds.' },
        { scene: scene('apples-and-jug') },
        { p: 'The editor opens a copy of the magazine, {zhurnal}, at the food page. Its heading is {yizha}, “food”.' },
        { scene: scene('ram-and-schoolbooks') },
        { letters: ['Ч', 'Ш', 'Ж'] },
        { p: 'The next three pictures show a man, the school and a woman. Each label begins with a different consonant.' },
        { words: (['cholovik', 'shkola', 'zhinka'] as const).map(key => ({ ...card(key), mark: recordings[key].uk[0], image: pictures[key].src })) },
        { p: 'The **ж** in {zhinka} also starts {zhurnal}. It comes in the middle of {yizha}. And the **ч** of {cholovik} is in a farewell you already know by ear, {goodbye}' },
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
          answer: recordings[key].uk, explanation: recordings[key].en, sound: sound(key),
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
        { scene: map },
        { p: 'The editor has a picture of a village, {selo}. Andrii rests his loaf of bread, {khlib}, beside it. There’s a pin on the map for Mariia’s picture. Its label is {kyiv}.' },
        { p: 'The editor points to the pin. Mariia gives her whole answer again. {mariia-city}' },
        { table: [['1. On the pin', '___'], ['2. Mariia’s answer', '**Я живу́ в** ___.']] },
        { exercise: { kind: 'fill-in', name: 'Two spaces for one city', instruction: 'Choose the missing word for line 1, then for line 2.', items: [
          gap('kyiv', '___', 'kyiv', 'Ки́їв is the name on the map.', 'Ки́єві follows в in Mariia’s sentence. The label has only the name of the city.'),
          gap('kyievi', 'Я живу́ в ___.', 'mariia-city', 'Ки́їв fits the label. The answer needs the form that follows в here.', 'After в in this answer, Ки́їв becomes Ки́єві.'),
        ] } },
        { heading: 'Where Mariia lives' },
        { table: [['{kyiv}', 'Kyiv'], ['{mariia-city}', 'I live in Kyiv.']] },
        { p: 'The label names the city. In the answer, **Я живу́** means “I live” and **в Ки́єві** means “in Kyiv”. **Ки́їв** becomes **Ки́єві**. The first two letters stay the same. **ї** changes to **є**, and **і** comes at the end. The stress stays on **и**.' },
        { p: 'Another place can have a different ending. For Kyiv, keep the whole answer together. {mariia-city}' },
        { exercise: { kind: 'match', name: 'Six labels', instruction: 'Tap each word to hear it, then tap its meaning.', pairs: matches.map(key => ({
          left: recordings[key].uk, right: recordings[key].en, why: recordings[key].uk + ' means “' + recordings[key].en + '”.',
        })), sounds: byText(matches) } },
        { exercise: { kind: 'stress', name: 'Word stress', instruction: 'Listen and choose the stressed vowel.', sounds: [sound('cholovik'), sound('shkola'), sound('yizha'), sound('selo')] } },
      ],
    },
    {
      id: 'main-text', title: 'A copy to take home',
      blocks: [
        { p: 'The editor wants a caption for a picture of the two friends. The word **і** joins their names.' },
        { p: '{druzi-line} Andrii and Mariia are friends.' },
        { p: 'The dash stands where English has “are”. Here’s how the conversation went.' },
        { table: [
          ['Editor', '{editor-dobryi-den} {editor-yak-vas-zvaty}', 'Hello! What’s your name?'],
          ['Mariia', '{mariia-repeat}', 'Could you say that again, please?'],
          ['Editor', '{editor-yak-vas-zvaty}', 'What’s your name?'],
          ['Mariia', '{mene-zvaty-mariia}', 'My name is Mariia.'],
        ] },
        { p: 'The editor writes down her name and points to the map.' },
        { table: [
          ['Mariia', '{mariia-city}', 'I live in Kyiv.'],
          ['Editor', '{editor-diakuiu}', 'Thank you!'],
        ] },
        { p: 'The editor takes a fresh copy of the magazine from the pile and hands it to Mariia.' },
        { table: [
          ['Mariia', '{mariia-thanks}', 'Thank you very much!'],
          ['Editor', '{editor-welcome} {editor-goodbye}', 'You’re welcome. Goodbye!'],
        ] },
        { p: 'The editor thanks Mariia for the details. Mariia adds {duzhe}, “very”, to thank the editor for the gift. **Будь ла́ска** appears twice. In the request it means “please”. After a thank you it means “you’re welcome”.' },
        { exercise: { kind: 'order', name: 'A quieter moment', instruction: 'This time there’s no tram, so the editor asks only once. Tap the lines in order. You’ll hear each line as you tap it.', items: cues.map(key => recordings[key].uk), correct_order: [2, 3, 0, 1],
          explanation: 'The greeting comes first, then the question, the name and the goodbye.', sounds: byText(cues) } },
        { exercise: { kind: 'quiz', name: 'Your turn at the table', instruction: 'Say each reply aloud, using your own name. Then choose the words Mariia used in the same situation.', questions: [
          choose('The tram goes by. How do you ask to hear the question again?', request,
            ['welcome', 'On its own, this doesn’t ask for the question again. Повторі́ть does that.'],
            ['yak-vas-zvaty', 'This is the editor’s question. It asks for your name.'], pictures.tram),
          choose('The editor asks your name. How does Mariia finish **Мене́ зва́ти …**?', ['mariia', 'Mariia gives her own name.'], ['andrii', 'Andrii is the friend with the loaf.'], ['kyiv', 'Kyiv is the city on the map.'], pictures.zhinka, 'mene-zvaty-mariia'),
          choose('The editor points to the map. How does Mariia finish **Я живу́ в …**?', ['kyievi', 'After в in this answer, Ки́їв becomes Ки́єві.'], ['kyiv', 'Ки́їв is the label on the map.'], ['ukraina', 'Украї́на is the country’s name on a map. Its ending would also change after в. Here Mariia names the city.'], pictures.pin, 'mariia-city'),
          choose('The magazine is yours to keep. How do you thank the editor warmly?', ['thanks', 'Ду́же adds “very much” to your thanks.'], welcome,
            ['mariia-repeat', 'This asks the speaker to say something again. It doesn’t thank anyone.'], pictures.zhurnal, 'mariia-thanks'),
        ] } },
      ],
    },
    {
      id: 'words', title: 'Words from this lesson',
      blocks: [
        { heading: 'At the table' },
        { list: list('dobryi-den', 'yak-vas-zvaty', 'mene-zvaty') },
        { table: [['{mariia-repeat}', 'Could you say that again, please?'], ['{mariia-city}', 'I live in Kyiv.']] },
        { list: list('diakuiu', 'thanks', 'welcome', 'goodbye') },
        { heading: 'In a dictionary' },
        { p: 'Mariia says {zhyvu}, “I live”. In a dictionary you’ll find it under **жи́ти**, “to live”.' },
        { table: [['**жи́ти**', 'to live'], ['{povtoryty}', 'to repeat'], ['**дя́кувати**', 'to thank']] },
        { heading: 'Short words' },
        { list: list('duzhe') },
        { table: [['**в**, {vowel-u}', 'in'], ['**і**, **й**', 'and']] },
        { p: 'Both **в** and **у** can mean “in”. Both **і** and **й** can mean “and”. The sounds on either side help you choose the form that’s easier to say. In **живу́ в Ки́єві**, **в** comes between a vowel and a consonant.' },
        { heading: 'People and places' },
        { list: list('druh', 'podruha', 'druzi', 'zhinka', 'cholovik', 'ukraina', 'kyiv', 'shkola', 'selo'), columns: 2 },
        { heading: 'On the page' },
        { list: list('yizha', 'khlib', 'zhurnal'), columns: 2 },
        { scene: spread },
        { p: 'There’s a surprise on the food page. The loaf in the picture looks just like Andrii’s. Over lunch the friends will choose a picture of their own.' },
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
      `Anna Ohoiko of [Ukrainian Lessons](${anna}) reads the [greetings, the name exchange, “man” and thanks](${anna}ph-essential/), [to repeat](${anna}ph-language/), [school and friends](${anna}ph-education/), [food](${anna}ph-needs/), [bread](${anna}ph-food/), [village](${anna}ph-places/), [“I live”](${anna}episode4/) and [Ukraine](${anna}express-support-to-ukrainians/). The [alphabet videos](${anna}ukrainian-alphabet/) are hers too.`,
      `For the Shtooka Project, Halia Raptova reads [у](${recordings['vowel-u'].source}), [woman](${recordings.zhinka.source}) and [magazine](${recordings.zhurnal.source}). Zhenia Muzyka reads [Mariia](${recordings.mariia.source}). Nicolas Vion recorded them. [CC BY 3.0 US](https://creativecommons.org/licenses/by/3.0/us/).`,
      `Some of the sentences are read by two computer-made voices from [Google Gemini](${google}), called Leda and Zephyr.`,
      `For Lingua Libre, Tohaomg reads [the map label](${recordings.kyiv.source}) ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)). The recording was trimmed and its volume adjusted.`,
      'Learn Ukrainian drew the illustrations and handwriting. The [ram from Pistyn](https://honchar.org.ua/collections/detail/2977) and the [jug from Malyi Rozhyn](https://honchar.org.ua/collections/detail/1128) are in the Ivan Honchar Museum in Kyiv. Our drawings are [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).',
    ],
  },
};
