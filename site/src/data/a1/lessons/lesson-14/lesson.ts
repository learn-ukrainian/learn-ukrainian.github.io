import { letterImage } from '../../../../components/letterStrokes';
import type { FillInQuestionProps } from '../../../../components/FillIn';
import type { ItemSound } from '../../../../components/SayWord';
import { scene } from '../../../../trail-post/art/scenes';
import type { Lesson } from '../../../../trail-post/lesson/lesson';
import { recordings as first } from '../lesson-01/lesson';
import { cover, driverCard, entrance, photo, portraits } from './pictures';

const anna = 'https://www.ukrainianlessons.com/';
const commons = 'https://commons.wikimedia.org/wiki/File:';
const holos = 'https://huggingface.co/datasets/Morkon/holos-voices-uk-cc0';
const bare = (text: string) => text.replaceAll('́', '');
const ohoiko = (uk: string, en: string, page = 'ph-work') => ({ uk, en, voice: 'anna', source: anna + page + '/' });
const number = (uk: string, en: string) => ohoiko(uk, en, 'ph-numbers');
const shtooka = (uk: string, en: string, voice = 'halia') => ({ uk, en, voice, source: commons + 'Uk-' + bare(uk) + '.ogg' });
const line = (uk: string, en: string) => ({ uk, en, voice: 'female-mezzo-senior-warm', source: holos });
const again = {
  sim: first.sim, andrii: first.andrii, tak: first.tak, ni: first.ni, ya: first.ya, vona: first.vona,
  shkola: first.shkola, 'duzhe-pryiemno': first['duzhe-pryiemno'],
};

export const recordings = {
  ...again,
  nul: number('нуль', 'zero'), chotyry: number('чоти́ри', 'four'), piat: number("п'ять", 'five'),
  shist: number('шість', 'six'), visim: number('ві́сім', 'eight'), deviat: number("де́в'ять", 'nine'),
  desiat: number('де́сять', 'ten'), skilky: ohoiko('Скі́льки?', 'How many?', 'ph-essential'),
  'yak-spravy': ohoiko('Як спра́ви?', 'How are you?', 'episode1'),
  mariia: shtooka('Марі́я', 'Mariia', 'zhenia'),
  nina: shtooka('Ні́на', 'Nina', 'zhenia'),
  vy: ohoiko('ви', 'you (polite or plural)', 'ph-essential'),
  'a-khto-tse': line('А хто це?', 'And who’s that?'),
  'my-colleague': line('Це моя́ коле́га.', 'This is my colleague.'),
  'his-card': line('Це мій коле́га.', 'This is my colleague.'),
  name: line('Її́ зва́ти Марі́я.', 'Her name is Mariia.'),
  school: line('Це моя́ шко́ла.', 'This is my school.'),
  friend: line('Це мій друг.', 'This is my friend.'),
  mii: ohoiko('мій', 'my', 'ph-essential'),
  moia: shtooka('моя́', 'my'),
  druh: ohoiko('друг', 'friend', 'ph-education'),
  'vchytel-pair': ohoiko('вчи́тель · вчи́телька', 'teacher'),
  'likar-pair': ohoiko('лі́кар · лі́карка', 'doctor'),
  'student-pair': ohoiko('студе́нт · студе́нтка', 'student'),
  'inzhener-pair': ohoiko('інжене́р · інжене́рка', 'engineer'),
  'prohramist-pair': ohoiko('програмі́ст · програмі́стка', 'programmer'),
  'vodii-pair': ohoiko('воді́й · водійка', 'driver'),
  'zhurnalist-pair': ohoiko('журналі́ст · журналі́стка', 'journalist'),
  vchytel: ohoiko('вчи́тель', 'teacher'), vchytelka: ohoiko('вчи́телька', 'teacher'),
  uchytelka: shtooka('учи́телька', 'teacher'),
  likar: ohoiko('лі́кар', 'doctor'), likarka: ohoiko('лі́карка', 'doctor'),
  student: ohoiko('студе́нт', 'student'), studentka: ohoiko('студе́нтка', 'student'),
  zhurnalist: ohoiko('журналі́ст', 'journalist'), zhurnalistka: ohoiko('журналі́стка', 'journalist'),
  vodii: ohoiko('воді́й', 'driver'),
  robota: ohoiko('робо́та', 'work'),
  koleha: shtooka('коле́га', 'colleague'),
  universytet: ohoiko('університе́т', 'university', 'ph-education'),
  profesiia: shtooka('профе́сія', 'profession'),
  doctor: line('Я лі́кар.', 'I’m a doctor.'),
  physician: line('Я лі́карка.', 'I’m a doctor.'),
  undergrad: line('Я студе́нт.', 'I’m a student.'),
  'student-card': line('Я студе́нтка.', 'I’m a student.'),
  driver: line('Я воді́й.', 'I’m a driver.'),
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
const cards = (...keys: Key[]) => keys.map(key => ({ ...sound(key), en: recordings[key].en }));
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
  ['student-pair', 'studying at university', 'These two people are taking a course.'],
  ['inzhener-pair', 'designing a bridge', 'An engineer works out how the bridge will carry the traffic.'],
  ['vchytel-pair', 'teaching a class', 'Andrii and Mariia both teach.'],
  ['prohramist-pair', 'writing a computer program', 'A programmer writes the code.'],
  ['likar-pair', 'treating a patient', 'Both titles belong to a doctor.'],
]);

const masculine: Key[] = ['vchytel', 'likar', 'student', 'zhurnalist'];
const feminine: Key[] = ['uchytelka', 'studentka', 'zhurnalistka', 'likarka', 'vchytelka'];
const titles = {
  groups: {
    'Masculine form': [
      ...masculine.map(key => ({ text: recordings[key].uk, why: `The masculine form here ends in **${recordings[key].uk.at(-1)}**.` })),
      { text: 'учи́тель', why: 'Changing the first letter of вчи́тель leaves the form masculine.' },
    ],
    'Feminine form': feminine.map(key => ({ text: recordings[key].uk, why: 'The last two letters are **к** and **а**.' })),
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
  ask('The office printed учи́тель for Andrii. Which word on his own badge says the same thing?', 'vchytel',
    ['вчи́тель', 'The first letter changes. Both words mean “teacher”.'],
    ['студе́нт', 'That’s a student.'],
    ['лі́кар', 'That’s a doctor.']),
  ask('Which badge keeps both the meaning and the feminine form of вчи́телька?', 'uchytelka',
    ['учи́телька', 'Both spellings keep the final к and а.'],
    ['учи́тель', 'This has the right meaning but the masculine form.'],
    ['студе́нтка', 'This is feminine, but it means “student”.']),
];

function gap(clip: Key, ...options: Key[]): FillInQuestionProps {
  const answer = options[0];
  return {
    mode: 'form-choice', sentence: 'Я ___.', answer: recordings[answer].uk, sound: sound(clip),
    options: options.map(key => recordings[key].uk),
    optionWhy: options.map(key => key === answer ? `The badge says ${recordings[key].uk}. ${recordings[clip].en}`
      : recordings[key].en === recordings[answer].en ? 'That means the same thing. The last letters differ from the badge.'
      : `That would introduce you as a ${recordings[key].en}.`),
  };
}
const introductions = [
  gap('physician', 'likarka', 'likar', 'studentka'),
  gap('undergrad', 'student', 'vodii', 'vchytel'),
  gap('driver', 'vodii', 'likar', 'student'),
  gap('doctor', 'likar', 'likarka', 'vodii'),
];
const visitors = match([
  ['zhurnalistka', 'the reporter’s feminine title', 'The last two letters are к and а.'],
  ['profesiia', 'the heading above the job title', 'It asks what the person does for a living.'],
  ['vodii-pair', 'two titles for the person at the wheel', 'Both words mean “driver”.'],
  ['zhurnalist', 'the reporter’s masculine title', 'This title ends in т.'],
]);
const loose = ([['т о р а б о', 'robota'], ['г о л к а е', 'koleha'], ['д й і о в', 'vodii']] as [string, Key][])
  .map(([scrambled, key]) => ({ scrambled, answer: recordings[key].uk, explanation: recordings[key].en, sound: sound(key) }));

const meeting = [
  ask('You have Mariia’s teaching badge. A visitor asks “Ви студе́нтка?” What word completes your answer, “Ні, я ___”?', 'vchytelka',
    ['вчи́телька', 'Ні, я вчи́телька. You correct the visitor and give the title on your badge.'],
    ['студе́нтка', 'You’d be saying no and then repeating the visitor’s guess.'],
    ['лі́карка', 'The badge is for a teacher. This word means “doctor”.']),
  ask('Another visitor wants to know how you know the man by the door. He’s a friend from school. You’ve never worked together.', 'friend',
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
        { p: 'The class is putting together an album. Nina has the photos on her phone and a folder of prints. The number on each envelope tells her how many people are in the photo.' },
        { p: 'Andrii holds up the first print. {skilky} How many? There are four people at the back and three in front. Nina finds the envelope marked 7. That’s {sim}.' },
        { p: 'Even the empty classroom has an envelope. It’s marked 0.' },
        { exercise: { kind: 'quiz', name: 'Which envelope?', instruction: 'Count the people in each photo. Say the number aloud, then choose the word for it. Check your answer against the recording.', questions: photos } },
        { p: 'The folder says 8, {visim}. There are eight prints, including the empty room. Nina has one more photo on her phone.' },
      ],
    },
    {
      id: 'main-text', title: 'The woman with the books',
      blocks: [
        { p: 'The three people in the room are {nina} (Nina), {andrii} (Andrii) and {mariia} (Mariia). Nina has just greeted Andrii at the door with {yak-spravy} “How are you?”' },
        { p: 'Nina points to Andrii in the photo. She uses {vy}, the polite “you”, with him.' },
        { table: [
          ['Nina', '**Ви вчи́тель?**', 'Are you a teacher?'],
          ['Andrii', '**Так, я вчи́тель.**', 'Yes, I’m a teacher.'],
          ['Nina', '{a-khto-tse}', 'And who’s that?'],
        ] },
        { p: 'Just then the woman from the picture walks in with a bag full of books. Andrii turns towards her.' },
        { table: [
          ['Andrii', '{my-colleague}', 'This is my colleague.'],
          ['', '{name}', 'Her name is Mariia.'],
          ['', '**Вона́ вчи́телька.**', 'She’s a teacher.'],
          ['Nina', '{duzhe-pryiemno}', 'Nice to meet you!'],
          ['Mariia', '{duzhe-pryiemno}', 'Nice to meet you!'],
        ] },
        { p: 'Andrii and Mariia both teach the class. The word {vona} means “she”.' },
      ],
    },
    {
      id: 'badges', title: 'A badge for you',
      blocks: [
        { p: 'Out of the bag come the books and a set of badges for a conversation game. Mariia pins one on her jacket. It says {vchytelka}, “teacher”. Her first line is **Я вчи́телька.** “I’m a teacher.”' },
        { p: 'Andrii has {vchytel}, also “teacher”. His badge has a photo of the building. The word for school is {shkola}. **Я вчи́тель.** “I’m a teacher.” {school} “This is my school.”' },
        { p: 'Mariia offers you a badge. **А ви?** “And you?” With her badge your answer would be **Я вчи́телька.** With either of the next two you’re a doctor.' },
        { table: [['{likar}', '{doctor}', 'I’m a doctor.'], ['{likarka}', '{physician}', 'I’m a doctor.']] },
        { p: 'The title goes straight after {ya}, “I”. English puts “am a” between the two. Ukrainian needs just the two words here. A rising question like **Ви вчи́тель?** keeps the same word order.' },
        { heading: 'Who’s coming to the open day?' },
        { p: 'The class has invited people to talk about their work. Some visitors are still at university. Each pair of badges goes with one activity.' },
        { pictures: [
          { ...portraits('teachers', 'Andrii and Mariia with an open book'), caption: 'teacher' },
          { ...portraits('doctors', 'Two doctors with a stethoscope'), caption: 'doctor' },
          { ...portraits('students', 'Two students with a notebook'), caption: 'student' },
        ] },
        { list: cards('vchytel-pair', 'likar-pair', 'student-pair') },
        { scene: entrance },
        { p: 'On the student’s card, {universytet} means “university”. The picture shows the entrance. On the noticeboard, **Не кури́ти!** and **Не пали́ти!** both mean “No smoking!” The word {ne} means “not”.' },
        { p: 'Two more guests bring examples of their work. One has a drawing of a bridge. The other opens a laptop to show the program that runs the traffic lights.' },
        { pictures: [
          { ...portraits('engineers', 'A pair of engineers with a bridge design'), caption: 'engineer' },
          { ...portraits('programmers', 'A pair of programmers with a laptop'), caption: 'programmer' },
        ] },
        { list: cards('inzhener-pair', 'prohramist-pair') },
        { exercise: { kind: 'match', name: 'At the open day', instruction: 'First borrow Mariia’s badge and answer “And you?” aloud. Swap it for a doctor’s badge and answer again. Then tap each pair to hear both titles and match it to the activity at the open day.', ...work } },
      ],
    },
    {
      id: 'titles', title: 'What the badges tell you',
      blocks: [
        { p: 'Two reporters arrive to interview the guests. The person with the microphone has the first badge, the person taking notes has the second.' },
        { pictures: [{ ...portraits('journalists', 'Two journalists sharing a microphone'), caption: 'journalist' }] },
        { list: cards('zhurnalist-pair') },
        { p: 'The first title in each pair is the masculine form. The second is the feminine form. These terms describe the words on the badges. Here’s the pair for “doctor” again.' },
        { words: [cards('likar')[0], { ...cards('likarka')[0], mark: 'ка' }] },
        { p: 'In these pairs the feminine form has two extra letters at the end, **к** and **а**. Other job titles can work differently. A woman who introduces herself as **Я лі́кар.** has chosen the masculine title. That’s the one to use for her.' },
        { p: 'The office has printed a second set of teacher badges. The word **учи́тель** means the same as {vchytel}, and {uchytelka} means the same as {vchytelka}. Either spelling works.' },
        { exercise: { kind: 'sort', name: 'Two trays of badges', instruction: 'Sort each word by its form. Go by the letters on the badge, even if a different form would also suit the person.', ...titles } },
        { heading: 'A word they share' },
        { p: 'Andrii writes a caption for Mariia’s photo. Mariia writes one for his. They each use {koleha}, “colleague”.' },
        { table: [
          ['For Mariia', '{my-colleague}', 'This is my colleague.'],
          ['For Andrii', '{his-card}', 'This is my colleague.'],
        ] },
        { p: 'The last letter of **коле́га** is **а** both times. The word for “my” changes. For Andrii it’s {mii}, for Mariia it’s {moia}.' },
        { p: 'Nina points to a different photo. {friend} “This is my friend.” The word {druh} tells us he’s a friend. It says nothing about his work.' },
        { exercise: { kind: 'quiz', name: 'Under the photos', instruction: 'Choose a caption for each photo, then check the two teacher badges.', questions: captions } },
      ],
    },
    {
      id: 'writing', title: 'One line by hand',
      blocks: [
        { p: 'One visitor wants a handwritten caption. Her badge says {studentka}, “student”. In print her line is {student-card}. In italics it’s *Я студентка.* Here it is in joined writing.' },
        { pictures: [{ src: letterImage('Я студентка.'), alt: 'Я студентка. in joined handwriting' }] },
        { p: 'The capital **Я** stands alone. All the letters of the title join up. The stress mark has gone, just as it would in a note to a friend.' },
        { heading: 'The next four visitors' },
        { p: 'One guest has parked the minibus outside. On the card, {profesiia} means “profession”. Under that heading is {vodii}, “driver”. Below the photo of the minibus is {robota}, “work”.' },
        { pictures: [driverCard, { ...portraits('drivers', 'Two drivers with a steering wheel'), caption: 'driver' }] },
        { list: cards('vodii-pair') },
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
        { heading: 'Two lines from last time' },
        { p: 'The album already has a page about languages. Andrii wrote **Я украї́нець.** “I’m Ukrainian.” Nina wrote {vyvchaiu} “I’m learning Ukrainian.” The word for “to learn” is {vyvchaty}.' },
        { p: 'The old cards have a heading for ethnic background. The last word below describes a man who is a citizen of another country.' },
        { list: cards('ukrainets', 'natsionalnist', 'inozemets') },
        { exercise: { kind: 'match', name: 'The visitors’ desk', instruction: 'Tap each word or pair on the left. Match it to a description on the right.', ...visitors } },
        { exercise: { kind: 'anagram', name: 'Loose letters', instruction: 'Listen to each word and tap the letters in order. Then say a line from the open day using that word.', items: loose } },
      ],
    },
    {
      id: 'visitor', title: 'Your turn at the door',
      blocks: [
        { scene: scene('dulcimer-talk') },
        { p: 'The reporters are interviewing a musician. A visitor arrives late and stops beside you. There’s just time for a few words before the music starts.' },
        { p: 'The visitor’s first question is **Ви студе́нтка?** “Are you a student?” An answer can start with {tak}, “yes”, or {ni}, “no”. After “no” there’s room to say what you do.' },
        { exercise: { kind: 'quiz', name: 'A visitor has three questions', instruction: 'Say each reply aloud before you choose. Afterwards, put the screen aside. Take a badge, introduce yourself and point out a colleague in the photo. With a partner, take turns being the visitor.', questions: meeting } },
        { p: 'In the photo on Nina’s phone, the two people at the front now have captions. Andrii has written **Це моя́ коле́га.** Under his photo Mariia has written **Це мій коле́га.** The two captions differ by just one word.' },
      ],
    },
  ],
  credits: {
    title: 'Voices and pictures',
    text: [
      `Anna Ohoiko of [Ukrainian Lessons](${anna}) reads the words and phrases from these pages about ${annaPages}. The job titles play in pairs and some also play separately. We trimmed the recordings and adjusted their volume.`,
      `For the Shtooka Project, Halia Raptova reads ${credit('halia')} and Zhenia Muzyka reads ${credit('zhenia')}. Nicolas Vion recorded them ([CC BY 3.0 US](https://creativecommons.org/licenses/by/3.0/us/)).`,
      `Tohaomg recorded ${credit('tohaomg')} for Lingua Libre ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)).`,
      `A computer-made voice reads these lines where we found no free recording by a person. ${list.format(keys.filter(k => recordings[k].source === holos).map(k => '“' + recordings[k].uk + '”'))}. HolosTTS (MIT) uses a voice from [holos-voices-uk-cc0](${holos}), made from Mozilla Common Voice Ukrainian (CC0).`,
      'Learn Ukrainian drew the pictures and the handwriting. The instrument in the interview is based on a [nineteenth-century hammered dulcimer](https://honchar.org.ua/collections/detail/2165) from the Ivan Honchar Museum in Kyiv, used in Lypovyi Skytok in the Kyiv region. Our drawings are [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).',
    ],
  },
};
