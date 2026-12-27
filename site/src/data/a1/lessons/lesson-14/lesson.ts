import type { FillInQuestionProps } from '../../../../components/FillIn';
import type { ItemSound } from '../../../../components/SayWord';
import { scene } from '../../../../trail-post/art/scenes';
import type { Lesson } from '../../../../trail-post/lesson/lesson';
import { recordings as first } from '../lesson-01/lesson';
import { caption, cover, driverCard, entrance, photo, portrait } from './pictures';

const anna = 'https://www.ukrainianlessons.com/';
const commons = 'https://commons.wikimedia.org/wiki/File:';
const gemini = 'https://ai.google.dev/gemini-api/docs/speech-generation';
const bare = (text: string) => text.replaceAll('́', '');
const ohoiko = (uk: string, en: string, page = 'ph-work') => ({ uk, en, voice: 'anna', source: anna + page + '/' });
const number = (uk: string, en: string) => ohoiko(uk, en, 'ph-numbers');
const shtooka = (uk: string, en: string, voice = 'halia') => ({ uk, en, voice, source: commons + 'Uk-' + bare(uk) + '.ogg' });
const line = (name: string, uk: string, en: string) => ({ uk, en, voice: `computer-${name}`, source: gemini });
const again = {
  sim: first.sim, andrii: first.andrii, tak: first.tak, ni: first.ni, ya: first.ya, vona: first.vona,
  shkola: first.shkola,
};

export const recordings = {
  ...again,
  nul: number('нуль', 'zero'), chotyry: number('чоти́ри', 'four'), piat: number("п'ять", 'five'),
  shist: number('шість', 'six'), visim: number('ві́сім', 'eight'), deviat: number("де́в'ять", 'nine'),
  desiat: number('де́сять', 'ten'),
  'yak-spravy': ohoiko('Як спра́ви?', 'How are you?', 'episode1'),
  mariia: shtooka('Марі́я', 'Mariia', 'zhenia'),
  nina: shtooka('Ні́на', 'Nina', 'zhenia'),
  vy: ohoiko('ви', 'you (polite or plural)', 'ph-essential'),
  'a-khto-tse': line('Zephyr', 'А хто це?', 'And who’s that?'),
  'my-colleague': line('Puck', 'Це моя́ коле́га.', 'This is my colleague.'),
  'his-card': line('Leda', 'Це мій коле́га.', 'This is my colleague.'),
  name: line('Puck', 'Її́ зва́ти Марі́я.', 'Her name is Mariia.'),
  school: line('Puck', 'Це моя́ шко́ла.', 'This is my school.'),
  friend: line('Zephyr', 'Це мій друг.', 'This is my friend.'),
  mii: ohoiko('мій', 'my', 'ph-essential'),
  moia: shtooka('моя́', 'my'),
  druh: ohoiko('друг', 'friend', 'ph-education'),
  'vchytel-pair': ohoiko('вчи́тель · вчи́телька', 'teacher'),
  'likar-pair': ohoiko('лі́кар · лі́карка', 'doctor'),
  'student-pair': ohoiko('студе́нт · студе́нтка', 'university student'),
  'inzhener-pair': ohoiko('інжене́р · інжене́рка', 'engineer'),
  'prohramist-pair': ohoiko('програмі́ст · програмі́стка', 'programmer'),
  'vodii-pair': ohoiko('воді́й · водійка', 'driver'),
  'zhurnalist-pair': ohoiko('журналі́ст · журналі́стка', 'journalist'),
  vchytel: ohoiko('вчи́тель', 'teacher'), vchytelka: ohoiko('вчи́телька', 'teacher'),
  uchytelka: shtooka('учи́телька', 'teacher'),
  likar: ohoiko('лі́кар', 'doctor'), likarka: ohoiko('лі́карка', 'doctor'),
  student: ohoiko('студе́нт', 'university student'), studentka: ohoiko('студе́нтка', 'university student'),
  zhurnalist: ohoiko('журналі́ст', 'journalist'), zhurnalistka: ohoiko('журналі́стка', 'journalist'),
  vodii: ohoiko('воді́й', 'driver'),
  robota: ohoiko('робо́та', 'work, job'),
  koleha: shtooka('коле́га', 'colleague'),
  universytet: ohoiko('університе́т', 'university', 'ph-education'),
  profesiia: shtooka('профе́сія', 'profession'),
  doctor: line('Leda', 'Я лі́кар.', 'I’m a doctor.'),
  physician: line('Leda', 'Я лі́карка.', 'I’m a doctor.'),
  undergrad: line('Puck', 'Я студе́нт.', 'I’m a university student.'),
  'student-card': line('Zephyr', 'Я студе́нтка.', 'I’m a university student.'),
  driver: line('Puck', 'Я воді́й.', 'I’m a driver.'),
  'andrii-ukrainian': line('Puck', 'Я украї́нець.', 'I’m Ukrainian.'),
  'are-you-teacher': line('Zephyr', 'Ви вчи́тель?', 'Are you a teacher?'),
  'yes-teacher': line('Puck', 'Так, я вчи́тель.', 'Yes, I’m a teacher.'),
  'she-teacher': line('Puck', 'Вона́ вчи́телька.', 'She’s a teacher.'),
  'mariia-teacher': line('Leda', 'Я вчи́телька.', 'I’m a teacher.'),
  'andrii-teacher': line('Puck', 'Я вчи́тель.', 'I’m a teacher.'),
  'and-you': line('Leda', 'А ви?', 'And you?'),
  'no-smoking-1': line('Leda', 'Не кури́ти!', 'No smoking!'),
  'no-smoking-2': line('Leda', 'Не пали́ти!', 'No smoking!'),
  'are-you-student': line('Zephyr', 'Ви студе́нтка?', 'Are you a university student?'),
  'no-driver': line('Puck', 'Ні, я воді́й.', 'No, I’m a driver.'),
  'no-teacher': line('Leda', 'Ні, я вчи́телька.', 'No, I’m a teacher.'),
  'duzhe-pryiemno-leda': line('Leda', 'Ду́же приє́мно!', 'Nice to meet you!'),
  'duzhe-pryiemno-zephyr': line('Zephyr', 'Ду́же приє́мно!', 'Nice to meet you!'),
  'skilky-puck': line('Puck', 'Скі́льки?', 'How many?'),
  'vchytelka-zephyr': line('Zephyr', 'Я вчи́телька.', 'I’m a teacher.'),
  'doctor-puck': line('Puck', 'Я лі́кар.', 'I’m a doctor.'),
  ne: shtooka('не', 'not'),
  ukrainets: { uk: 'украї́нець', en: 'Ukrainian (a man)', voice: 'tohaomg', source: commons + 'LL-Q8798_(ukr)-Tohaomg-українець.wav' },
  vyvchaiu: ohoiko('Я вивча́ю украї́нську мо́ву.', 'I’m learning Ukrainian.', 'ph-language'),
  vyvchaty: shtooka('вивча́ти', 'to learn'),
  natsionalnist: shtooka('націона́льність', 'nationality (ethnic background)'),
  inozemets: shtooka('інозе́мець', 'foreigner (a man)'),
};
type Key = keyof typeof recordings;
const url = (key: Key) => `/audio/a1/lesson-${key in again ? '01' : '14'}/${key}.mp3`;
const sound = (key: Key): ItemSound => ({ text: recordings[key].uk, url: url(key) });
const card = (key: Key) => ({ ...sound(key), en: recordings[key].en });
const cards = (...keys: Key[]) => keys.map(card);
const badge = (job: Parameters<typeof portrait>[0], key: Key) => ({ ...card(key), image: portrait(job) });
const urls = (keys: Key[]) => Object.fromEntries(keys.map(key => [recordings[key].uk, url(key)]));
const keys = Object.keys(recordings) as Key[];

type Choice = [text: string, why: string];
// The components shuffle choices, preserving their feedback by the original index.
function ask(question: string, answer: Key, ...choices: Choice[]) {
  return {
    question, options: choices.map(([text], i) => ({ text, correct: i === 0 })),
    optionWhy: choices.map(([, why]) => why), sounds: [sound(answer)],
  };
}

const numbers = { 0: 'nul', 4: 'chotyry', 5: 'piat', 6: 'shist', 7: 'sim', 8: 'visim', 9: 'deviat', 10: 'desiat' } as const;
type Count = keyof typeof numbers;
const photos = ([6, 9, 4, 0, 7, 10, 5, 8] as Count[]).map((count, i, all) => {
  const options = [count, all[(i + 2) % all.length], all[(i + 5) % all.length]];
  const choices = options.map((n): Choice => {
    const { uk, en } = recordings[numbers[n]];
    const clue = count === 0 ? 'The room is empty.' : `There are ${Math.floor(count / 2)} at the back and ${Math.ceil(count / 2)} in front.`;
    return [uk, n === count ? `${clue} That’s ${en}.` : `${uk} means “${en}”. ${clue}`];
  });
  return { ...ask('Скі́льки?', numbers[count], ...choices), image: photo(count, i) };
});

function match(rows: [Key, string, string][]) {
  return {
    pairs: rows.map(([key, right, why]) => ({ left: recordings[key].uk, right, why })),
    sounds: urls(rows.map(([key]) => key)),
  };
}

const work = match([
  ['student-pair', 'studying at university', 'Both words describe someone studying at a university or college.'],
  ['inzhener-pair', 'designing a bridge', 'An engineer works out how the bridge will carry the traffic.'],
  ['vchytel-pair', 'teaching a class', 'Andrii and Mariia both teach.'],
  ['prohramist-pair', 'writing a computer program', 'A programmer writes the code.'],
  ['likar-pair', 'treating a patient', 'Doctors treat patients. The second title is for a woman.'],
]);

const masculine: Key[] = ['vchytel', 'likar', 'student', 'zhurnalist'];
const feminine: Key[] = ['uchytelka', 'studentka', 'zhurnalistka', 'likarka', 'vchytelka'];
const titles = {
  groups: {
    'Masculine form': [
      ...masculine.map(key => ({ text: recordings[key].uk, why: 'This is the first word in the pair. It has no extra к and а at the end.' })),
      { text: 'учи́тель', why: 'Changing the first letter of вчи́тель leaves the form masculine.' },
    ],
    'Feminine form': feminine.map(key => ({ text: recordings[key].uk, why: 'This is the second word in the pair. The last two letters are к and а.' })),
  },
  sounds: urls([...masculine, ...feminine]),
};

const captions = [
  ask('Andrii introduces Mariia as his colleague. Which line goes under her photo?', 'my-colleague',
    ['Це моя́ коле́га.', 'He uses моя́ for Mariia.'],
    ['Це мій коле́га.', 'He’s introducing a woman here. The word before коле́га changes.'],
    ['Це моя́ шко́ла.', 'That would introduce the school.']),
  ask('Mariia introduces Andrii as her colleague. Which line goes under his photo?', 'his-card',
    ['Це мій коле́га.', 'She uses мій for Andrii.'],
    ['Це мій друг.', 'This says “friend”. The caption needs their connection at work.'],
    ['Це моя́ коле́га.', 'The word before коле́га has to fit Andrii.']),
  ask('The office printed учи́тель for Andrii. Which badge says the same thing?', 'vchytel',
    ['вчи́тель', 'The first letter changes. Both words mean “teacher”.'],
    ['студе́нт', 'That’s a university student.'],
    ['лі́кар', 'That’s a doctor.']),
  ask('Which badge is another feminine form of вчи́телька?', 'uchytelka',
    ['учи́телька', 'Both teacher badges have the feminine form. One begins with у and the other with в.'],
    ['учи́тель', 'This has the right meaning but the masculine form.'],
    ['студе́нтка', 'This is feminine, but it means “university student”.']),
];

function gap(clip: Key, ...options: Key[]): FillInQuestionProps {
  const answer = options[0];
  return {
    mode: 'form-choice', sentence: 'Я ___.', answer: recordings[answer].uk, sound: sound(clip),
    options: options.map(key => recordings[key].uk),
    optionWhy: options.map(key => key === answer ? `The badge says ${recordings[key].uk}. ${recordings[clip].en}`
      : key === 'likarka' && answer === 'likar' ? 'This is the feminine form for a woman doctor. The badge has the masculine form.'
      : key === 'likar' && answer === 'likarka' ? 'This is the masculine form. Her badge has the feminine form with к and а at the end.'
      : `That would introduce you as a ${recordings[key].en}.`),
  };
}
const introductions = [
  gap('physician', 'likarka', 'likar', 'studentka'),
  gap('undergrad', 'student', 'vodii', 'vchytel'),
  gap('driver', 'vodii', 'likar', 'student'),
  gap('doctor-puck', 'likar', 'likarka', 'vodii'),
];
const visitors = match([
  ['zhurnalistka', 'the feminine title for a journalist', 'The last two letters are к and а.'],
  ['profesiia', 'the heading above the job title', 'It asks what the person does for a living.'],
  ['vodii-pair', 'two titles for the person at the wheel', 'Both words mean “driver”.'],
  ['zhurnalist', 'the masculine title for a journalist', 'This title ends in т.'],
]);
const loose = ([['т о р а б о', 'robota'], ['г о л к а е', 'koleha'], ['д й і о в', 'vodii']] as [string, Key][])
  .map(([scrambled, key]) => ({ scrambled, answer: recordings[key].uk, explanation: recordings[key].en, sound: sound(key) }));

const meeting = [
  ask('You have Mariia’s teaching badge. A visitor asks «Ви студе́нтка?» Which word completes your answer, «Ні, я ___»?', 'no-teacher',
    ['вчи́телька', 'Ні, я вчи́телька. You correct the visitor and give the title on your badge.'],
    ['студе́нтка', 'You’d be saying no and then repeating the visitor’s guess.'],
    ['лі́карка', 'The badge is for a teacher. This word means “doctor”.']),
  ask('Another visitor wants to know how you know the man by the door. He’s an old friend. You’ve never worked together. What do you say?', 'friend',
    ['Це мій друг.', 'You introduce a friend.'],
    ['Це мій коле́га.', 'This would introduce someone from work.'],
    ['Я студе́нт.', 'This tells the visitor about you.']),
  ask('You’re Andrii now. A visitor points to Mariia with the bag. How do you introduce her as a colleague?', 'my-colleague',
    ['Це моя́ коле́га.', 'The word for colleague stays the same. For Mariia, мій changes to моя́.'],
    ['Це мій коле́га.', 'Мій would fit a man.'],
    ['Її́ зва́ти Марі́я.', 'That’s her name. The visitor still doesn’t know how you know her.']),
];

const list = new Intl.ListFormat('en-GB');
const credit = (voice: string) => list.format(Object.values(recordings).filter(r => r.voice === voice)
  .map(r => `[${r.uk}](${encodeURI(r.source)})`));
const pages = { 'ph-essential': 'everyday phrases', 'ph-numbers': 'numbers', 'ph-places': 'places', 'ph-work': 'work',
  'ph-education': 'education', 'ph-language': 'language', episode1: 'greetings' };
const annaPages = list.format(Object.entries(pages).map(([page, label]) => {
  const source = anna + page + '/';
  const words = [...new Set(Object.values(recordings).filter(r => r.source === source).flatMap(r => r.uk.split(' · ')))];
  return `[${label}](${source}) (${words.join(', ')})`;
}));

export const lesson: Lesson = {
  number: 14,
  title: 'What do you do?',
  subtitle: 'Introducing a colleague',
  description: 'Give your job title in Ukrainian, introduce a colleague and answer a visitor’s question.',
  sounds: Object.fromEntries(keys.map(key => [key, sound(key)])),
  cover: {
    scene: cover,
    lead: 'A photo arrives on Nina’s phone. She knows one of the two people at the front of the room.',
    text: ['It’s Andrii. Who’s the woman beside him? At the next class Nina shows him the picture.'],
  },
  parts: [
    {
      id: 'photos', title: 'The class photos',
      blocks: [
        { p: 'The class is putting together an album. Nina has the photos on her phone and a folder of prints. The number on the folder tells her how many prints there are. The number on each envelope tells her how many people are in that photo.' },
        { p: 'Andrii holds up a print. {skilky-puck} “How many?” There are three people at the back and four in front. Nina finds the envelope marked 7. That’s {sim}, “seven”.' },
        { p: 'Even the empty classroom has an envelope. It’s marked 0.' },
        { exercise: { kind: 'quiz', name: 'Which envelope?', instruction: 'Count the people in each photo. Say the number aloud, then choose the word for it. Check your answer against the recording.', questions: photos } },
        { p: 'There are eight prints, including the empty room. That matches the 8 on the folder, {visim}. Nina has one more photo on her phone.' },
      ],
    },
    {
      id: 'main-text', title: 'The woman with the books',
      blocks: [
        { p: 'The names in the conversation are {nina} (Nina), {andrii} (Andrii) and {mariia} (Mariia). Earlier, Nina greeted Andrii at the door with {yak-spravy} “How are you?”' },
        { p: 'Nina points to Andrii in the photo. She knows his name but isn’t sure what he does. She uses {vy}, the polite “you”, with him.' },
        { table: [
          ['Nina', '{are-you-teacher}', 'Are you a teacher?'],
          ['Andrii', '{yes-teacher}', 'Yes, I’m a teacher.'],
          ['Nina', '{a-khto-tse}', 'And who’s that?'],
        ] },
        { p: 'Just then the woman from the picture walks in with a bag full of books. Andrii turns towards her.' },
        { table: [
          ['Andrii', '{my-colleague}', 'This is my colleague.'],
          ['', '{name}', 'Her name is Mariia.'],
          ['', '{she-teacher}', 'She’s a teacher.'],
          ['Nina', '{duzhe-pryiemno-zephyr}', 'Nice to meet you!'],
          ['Mariia', '{duzhe-pryiemno-leda}', 'Nice to meet you!'],
        ] },
        { p: 'Andrii and Mariia are both teachers. The word {vona} means “she”.' },
      ],
    },
    {
      id: 'badges', title: 'A badge for you',
      blocks: [
        { p: 'Out of the bag come the books and a set of badges for a conversation game. Mariia pins one on her jacket. It says {vchytelka}, “teacher”. Her first line is {mariia-teacher} “I’m a teacher.”' },
        { p: 'Andrii has {vchytel}, also “teacher”. His badge has a photo of his school. The word for “school” is {shkola}. {andrii-teacher} “I’m a teacher.” {school} “This is my school.”' },
        { p: 'Mariia offers you a badge. {and-you} “And you?” With her badge your answer would be {vchytelka-zephyr} Next come two doctors’ badges. The first line uses the masculine form. A man would use this one. The second uses the feminine form for a woman. A woman can use either title.' },
        { list: cards('doctor-puck', 'physician') },
        { p: 'The job title goes straight after {ya}, “I”. English puts “am a” between the two. Ukrainian needs just the two words here. In {are-you-teacher} the word order stays the same. Your voice rises at the end. In writing, the question mark shows it’s a question.' },
        { heading: 'Who’s coming to the open day?' },
        { p: 'The class has invited people to talk about their work. Some guests are still studying. Both **студе́нт** and **студе́нтка** mean someone studying at a university or college. There’s a different word for a schoolchild.' },
        { words: [badge('teachers', 'vchytel-pair'), badge('doctors', 'likar-pair'), badge('students', 'student-pair')] },
        { scene: entrance },
        { p: 'Here’s the entrance to their university. The word for “university” is {universytet}. On the noticeboard, {no-smoking-1} and {no-smoking-2} both mean “No smoking!” The word {ne} means “not”.' },
        { p: 'Two engineers bring a drawing of a bridge. Two programmers open a laptop to show the program that runs the traffic lights.' },
        { words: [badge('engineers', 'inzhener-pair'), badge('programmers', 'prohramist-pair')] },
        { exercise: { kind: 'match', name: 'At the open day', instruction: 'First borrow Mariia’s badge and answer “And you?” aloud. Choose a doctor’s badge and answer again with the title on it. Then tap each pair to hear both titles and match it to the activity at the open day.', ...work } },
      ],
    },
    {
      id: 'titles', title: 'What the badges tell you',
      blocks: [
        { p: 'Two journalists arrive to interview the guests. Their badges show these two titles.' },
        { words: [badge('journalists', 'zhurnalist-pair')] },
        { p: 'The first title in each pair is the masculine form. The second is the feminine form. These terms describe the words on the badges. Here are the two doctors’ badges again.' },
        { words: cards('likar', 'likarka') },
        { p: 'The difference between лі́кар and лі́кар**ка** is in the last two letters of the second word. The bold **к** and **а** are the two letters added in all these pairs. Other job titles can work differently. A woman who introduces herself as {doctor} has chosen the masculine title. That’s the one to use for her.' },
        { p: 'The office has printed a second set of teacher badges. The word **учи́тель** means the same as {vchytel}, and {uchytelka} means the same as {vchytelka}. The first sound changes too. Both versions work on a badge.' },
        { exercise: { kind: 'sort', name: 'Two trays of badges', instruction: 'Sort each word by its form. Go by the letters on the badge, whoever wears it.', ...titles } },
        { heading: 'A word they share' },
        { p: 'Andrii and Mariia write captions for each other’s photos. Both use {koleha}, “colleague”.' },
        { p: 'Under Mariia’s photo Andrii writes {my-colleague} “This is my colleague.”' },
        { p: 'Under Andrii’s photo Mariia writes {his-card} “This is my colleague.”' },
        { p: 'The last letter of **коле́га** is **а** both times. The word for “my” matches the person in the photo. For Mariia it’s {moia}. For Andrii it’s {mii}.' },
        { p: 'Nina points to a different photo. {friend} “This is my friend.” The word {druh} tells us he’s a friend. It says nothing about his work.' },
        { exercise: { kind: 'quiz', name: 'Under the photos', instruction: 'Choose a caption for each photo, then check the two teacher badges.', questions: captions } },
      ],
    },
    {
      id: 'writing', title: 'One line by hand',
      blocks: [
        { p: 'A visitor wants a handwritten caption for her photo. Her badge says {studentka}, “university student”. In print her line is {student-card} In italics it’s *Я студентка.* Here it is in joined writing.' },
        { scene: caption },
        { p: 'The capital **Я** stands alone. In the handwritten word the tails of **у** and **д** dip below the line. The letter **т** looks like an English *m*. People usually leave out the stress mark when writing by hand.' },
        { heading: 'The next four visitors' },
        { p: 'One guest has parked the minibus outside. On the card, {profesiia} means “profession”. Under that heading is {vodii}, “driver”. Below the photo of the minibus is {robota}, “work, job”.' },
        { scene: driverCard },
        { words: [badge('drivers', 'vodii-pair')] },
        { p: 'The second word is one you may see for a woman driver. For the visitor with the minibus the line is {driver} “I’m a driver.”' },
        { table: [['1', '{likarka}'], ['2', '{student}'], ['3', '{vodii}'], ['4', '{likar}']] },
        { exercise: { kind: 'fill-in', name: 'Four captions', instruction: 'On paper, write a caption in joined handwriting for one of the four badges. Start with Я and leave a space. Then complete all four lines in badge order. Choose the exact title on each badge. The play button gives you the whole line if you need it.', items: introductions } },
        { p: 'A finished caption has a capital at the start, a space before the title and a full stop. The last letters of the title match the badge.' },
      ],
    },
    {
      id: 'words', title: 'Words from the open day',
      blocks: [
        { heading: 'Words to use' },
        { list: cards('vchytel-pair', 'likar-pair', 'student-pair', 'inzhener-pair', 'prohramist-pair', 'vodii', 'robota', 'koleha', 'universytet') },
        { p: 'The other teacher badges read **учи́тель** and {uchytelka}.' },
        { heading: 'Words to recognise' },
        { list: cards('profesiia', 'zhurnalist-pair', 'vodii-pair') },
        { heading: 'Two lines from earlier lessons' },
        { p: 'The album already has a page about languages. Andrii wrote {andrii-ukrainian} “I’m Ukrainian.” Nina wrote {vyvchaiu} “I’m learning Ukrainian.” The word for “to learn” is {vyvchaty}.' },
        { p: 'Here are three words from earlier lessons. The second is a heading for ethnic background. The third describes a man from another country.' },
        { list: cards('ukrainets', 'natsionalnist', 'inozemets') },
        { exercise: { kind: 'match', name: 'The visitors’ desk', instruction: 'Tap each Ukrainian word or pair. Match it to an English description.', ...visitors } },
        { exercise: { kind: 'anagram', name: 'Loose letters', instruction: 'Listen to each word and tap the letters in order. Then say a line from the lesson with the second word and another with the third.', items: loose } },
      ],
    },
    {
      id: 'visitor', title: 'Your turn at the door',
      blocks: [
        { scene: scene('dulcimer-talk') },
        { p: 'The journalists are interviewing a musician. A visitor arrives late and stops beside you. There’s just time for a few words before the music starts.' },
        { p: 'The visitor’s first question is {are-you-student} “Are you a university student?” An answer can start with {tak}, “yes”, or {ni}, “no”. A driver might say {no-driver} “No, I’m a driver.”' },
        { exercise: { kind: 'quiz', name: 'Three questions at the door', instruction: 'Say each reply aloud before you choose. Afterwards, look away from the screen. Pick a job title and introduce yourself. Then introduce Andrii or Mariia as your colleague. If you have a partner, take turns being the visitor.', questions: meeting } },
        { p: 'The photo on Nina’s phone now has two captions. For Mariia, Andrii has written {my-colleague} For Andrii, Mariia has written {his-card} Only one word is different.' },
      ],
    },
  ],
  credits: {
    title: 'Voices and pictures',
    text: [
      `Anna Ohoiko of [Ukrainian Lessons](${anna}) reads the words and phrases from these pages about ${annaPages}. The job titles play in pairs and some also play separately. We trimmed the recordings and adjusted their volume.`,
      `For the Shtooka Project, Halia Raptova reads ${credit('halia')} and Zhenia Muzyka reads ${credit('zhenia')}. Nicolas Vion recorded them ([CC BY 3.0 US](https://creativecommons.org/licenses/by/3.0/us/)).`,
      `Tohaomg recorded ${credit('tohaomg')} for Lingua Libre ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)).`,
      `Some of the sentences are read by three computer-made voices from [Google Gemini](${gemini}), called Leda, Zephyr and Puck.`,
      'Learn Ukrainian drew the pictures and the handwriting. The instrument in the interview is based on a [nineteenth-century hammered dulcimer](https://honchar.org.ua/collections/detail/2165) from the Ivan Honchar Museum in Kyiv, used in Lypovyi Skytok in the Kyiv region. Our drawings are [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).',
    ],
  },
};
