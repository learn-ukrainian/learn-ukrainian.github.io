import { HANDWRITING_HEIGHT, HANDWRITING_SLANT, layoutHandwriting } from '../../../../components/letterStrokes';
import { scene } from '../../../../trail-post/art/scenes';
import type { Lesson, LessonBlock, LessonExercise } from '../../../../trail-post/lesson/lesson';
import { cover, family, print, spread, view } from './pictures';

const anna = 'https://www.ukrainianlessons.com/';
const commons = 'https://commons.wikimedia.org/wiki/File:';
const gemini = 'https://ai.google.dev/gemini-api/docs/speech-generation';
const word = (uk: string, en: string, page = 'ph-essential') => ({ uk, en, voice: 'anna', source: anna + page + '/' });
const job = (uk: string, en: string) => word(uk, en, 'ph-work');
const school = (uk: string, en: string) => word(uk, en, 'ph-education');
const shtooka = (uk: string, en: string) => ({
  uk, en, voice: 'halia', source: commons + 'Uk-' + uk.replaceAll('́', '') + '.ogg',
});
const google = (name: string) => (uk: string, en: string) => ({ uk, en, voice: `computer-${name}`, source: gemini });
const leda = google('Leda');
const zephyr = google('Zephyr');
const puck = google('Puck');

export const recordings = {
  tvii: word('твій', 'your (informal, one person)'),
  yoho: word('його́', 'his'),
  yii: word('її́', 'her'),
  yikhnii: word('ї́хній', 'their'),
  nash: word('наш', 'our'),
  vash: word('ваш', 'your (polite or plural)'),
  donka: shtooka('до́нька', 'daughter'),
  dochka: word('дочка́', 'daughter'),
  diadko: word('дя́дько', 'uncle'),
  titka: word('ті́тка', 'aunt'),
  onuk: shtooka('ону́к', 'grandson'),
  onuchka: shtooka('ону́чка', 'granddaughter'),
  cousin: word('двою́рідний брат', 'male cousin'),
  relatives: leda('ро́дич, ро́дичка', 'relative (male, female)'),
  whose: word('Чия́? Чиє́? Чиї́?', 'Whose?'),
  whoseKids: word('Чиї́ це ді́ти?', 'Whose children are these?'),
  parents: leda('Це мої́ батьки́.', 'These are my parents.'),
  batko: word('ба́тько', 'father'),
  babusia: word('бабу́ся', 'grandmother'),
  didus: word('діду́сь', 'grandfather'),
  sestra: word('сестра́', 'sister'),
  brat: word('брат', 'brother'),
  syn: word('син', 'son'),
  druzhyna: word('дружи́на', 'wife'),
  dytyna: word('дити́на', 'child'),
  dity: word('ді́ти', 'children'),
  foto: { uk: 'фо́то', en: 'photo', voice: 'andriana', source: commons + 'LL-Q8798_(ukr)-Po_ukraińsku_(Andriana)-фото-.wav' },

  brother: zephyr('Це твій брат Андрі́й?', 'Is this your brother Andrii?'),
  wife: leda('Так. Це його́ дружи́на.', 'Yes. This is his wife.'),
  question: zephyr('А хто це?', 'And who’s this?'),
  child: leda('Це ї́хня до́нька Софі́я.', 'This is their daughter Sofiia.'),
  yourPhoto: zephyr('А це твоє́ фо́то?', 'And is this your photo?'),
  herPhoto: leda('Ні, це її́ фо́то.', 'No, it’s her photo.'),
  name: zephyr('Його́ зва́ти Андрі́й.', 'His name is Andrii.'),
  hisSon: leda('його́ син', 'his son'),
  herSon: leda('її́ син', 'her son'),
  herDaughter: leda('її́ до́нька', 'her daughter'),
  theirSon: leda('ї́хній син', 'their son'),
  theirDaughter: leda('ї́хня до́нька', 'their daughter'),
  theirPhoto: leda('ї́хнє фо́то', 'their photo'),
  theirKids: leda('ї́хні ді́ти', 'their children'),
  yourDaughter: leda('Це твоя́ до́нька?', 'Is this your daughter?'),
  yourKids: leda('твої́ ді́ти', 'your children'),
  ourUncle: leda('Це наш дя́дько Петро́.', 'This is our uncle Petro.'),
  ourAunt: leda('А це на́ша ті́тка О́льга.', 'And this is our aunt Olha.'),
  ourPhoto: leda('на́ше фо́то', 'our photo'),
  ourKids: puck('Це на́ші ді́ти.', 'These are our children.'),
  politeKids: zephyr('Це ва́ші ді́ти?', 'Are these your children?'),
  politeDaughter: leda('ва́ша до́нька', 'your daughter'),
  politePhoto: leda('ва́ше фо́то', 'your photo'),
  ty: word('ти', 'you (informal, one person)'),
  vy: word('ви', 'you (polite or plural)'),
  photo: zephyr('Де фо́то?', 'Where’s the photo?'),
  here: leda('Воно́ тут.', 'It’s here.'),
  read: zephyr('Мо́жна чита́ти?', 'May I read?'),
  listen: zephyr('Мо́жна слу́хати?', 'May I listen?'),
  zoshyt: school('зо́шит', 'notebook'),
  ruchka: school('ру́чка', 'pen'),
  olivets: school('оліве́ць', 'pencil'),

  robota: job('робо́та', 'work'),
  profesiia: shtooka('профе́сія', 'profession'),
  koleha: shtooka('коле́га', 'colleague'),
  programmerCard: leda('Він програмі́ст.', 'He’s a programmer.'),
  studentCard: puck('Вона́ студе́нтка.', 'She’s a student.'),
  'vchytel-pair': job('вчи́тель, вчи́телька', 'teacher'),
  'student-pair': job('студе́нт, студе́нтка', 'student'),
  'inzhener-pair': job('інжене́р, інжене́рка', 'engineer'),
  'prohramist-pair': job('програмі́ст, програмі́стка', 'programmer'),
  'zhurnalist-pair': job('журналі́ст, журналі́стка', 'journalist'),
  uchytelka: shtooka('учи́телька', 'teacher'),
  vchytel: job('вчи́тель', 'teacher'),
  student: job('студе́нт', 'student'),
  inzhener: job('інжене́р', 'engineer'),
  zhurnalist: job('журналі́ст', 'journalist'),
  hisAndHer: leda('Це його́ син, а це її́ до́нька.', 'This is his son, and this is her daughter.'),
  theirChildren: leda('Це ї́хні ді́ти.', 'These are their children.'),
  yourNotebook: leda('Твій зо́шит?', 'Is this your notebook? (to one friend)'),
  politeNotebook: leda('Ваш зо́шит?', 'Is this your notebook? (polite or to several people)'),
  uncleAunt: leda('Це наш дя́дько Петро́, а це на́ша ті́тка О́льга.', 'This is our uncle Petro, and this is our aunt Olha.'),
  yesOurKids: puck('Так, це на́ші ді́ти.', 'Yes, these are our children.'),
  whoseSon: leda('Чий син?', 'Whose son?'),
  captionOne: leda('Ї́хня до́нька Софі́я', 'Their daughter Sofiia'),
  captionTwo: leda('Ї́хній син і ї́хня до́нька', 'Their son and their daughter'),
};

type Key = keyof typeof recordings;
const keys = Object.keys(recordings) as Key[];
const sound = (key: Key) => ({ url: `/audio/a1/lesson-19/${key}.mp3`, text: recordings[key].uk });
const cards = (...items: Key[]) => items.map(key => ({ ...sound(key), en: recordings[key].en }));
const urls = (items: Key[]) => Object.fromEntries(items.map(key => [recordings[key].uk, sound(key).url]));
const turns: Key[] = ['brother', 'wife', 'question', 'child', 'yourPhoto', 'herPhoto'];
const exchanges = turns.map((key, index) => ({
  speaker: index % 2 ? 'Olena' : 'Nina', text: recordings[key].uk,
  translationEn: recordings[key].en, audioUrl: sound(key).url,
}));

function match(rows: [Key, string, string][]) {
  return {
    pairs: rows.map(([key, right, why]) => ({ left: recordings[key].uk, right, why })),
    sounds: urls(rows.map(([key]) => key)),
  };
}

const owners = ['yoho', 'yii', 'yikhnii'] as const;
const clues = { yoho: 'one man', yii: 'one woman', yikhnii: 'more than one person' };
const heard = (['yii', 'yikhnii', 'yoho', 'yikhnii', 'yoho', 'yii'] as const).map((key, i) => ({
  question: 'What does the word mean?',
  host: { kind: 'audio', url: sound(key).url, label: `Recording ${i + 1}` },
  options: owners.map(k => ({ text: recordings[k].en, correct: key === k })),
  optionWhy: owners.map(k => `${recordings[k].uk} means “${recordings[k].en}”. It points to ${clues[k]}.`),
  sounds: [sound(key)],
}));

const their = ['theirSon', 'theirDaughter', 'theirPhoto', 'theirKids'] as const;
const forms = their.map(key => recordings[key].uk.split(' ')[0]);
const reasons = ['masculine', 'feminine', 'neuter', 'plural'];
const gaps = their.map((key, i) => ({
  question: (key === 'theirPhoto' ? 'One photo — ' : '') + '___ ' + recordings[key].uk.split(' ')[1],
  options: forms.map((text, j) => ({ text, correct: i === j })),
  sounds: [sound(key)],
  optionWhy: forms.map((form, j) => i === j
    ? `${recordings[key].uk} means “${recordings[key].en}”. The noun is ${reasons[i]}.`
    : key === 'theirPhoto' && j === 3
      ? 'That would mean “their photos”. One photo takes the neuter form.'
      : `${form} goes with a ${reasons[j]} noun. Here the noun is ${reasons[i]}.`),
}));

function notebook(question: string, key: 'tvii' | 'vash', why: string) {
  const options = ['tvii', 'vash'] as const;
  return {
    question,
    options: options.map(k => ({ text: recordings[k].uk, correct: k === key })),
    optionWhy: options.map(k => k === key ? why : k === 'tvii'
      ? 'твій is for one person you call ти.' : 'ваш is for someone you call ви or for several people.'),
    sounds: [sound(key === 'tvii' ? 'yourNotebook' : 'politeNotebook')],
  };
}

export const exercises = [
  {
    kind: 'match', name: 'Six labels from the album',
    instruction: 'Match each label to the relationship. Who could use that label in the album?',
    ...match([
      ['onuchka', 'granddaughter', 'For Olena’s parents, Sofiia is their son’s daughter.'],
      ['diadko', 'uncle', 'Olena calls Petro her uncle.'],
      ['cousin', 'male cousin', 'The boy is the son of Olena’s uncle. The two words belong together.'],
      ['donka', 'daughter', 'Andrii and Iryna use this word for Sofiia.'],
      ['onuk', 'grandson', 'Olena’s brother is a grandson to their grandparents.'],
      ['titka', 'aunt', 'Olha is Olena’s aunt.'],
    ]),
  },
  {
    kind: 'quiz', name: 'One parent or both?',
    instruction: 'Play each recording. Choose the English meaning of the word you hear.', questions: heard,
  },
  {
    kind: 'quiz', name: 'Four labels for one couple',
    instruction: 'Cover the examples. Both parents are in view. Complete each label with the form of “their” that fits the noun.',
    questions: gaps,
  },
  {
    kind: 'quiz', name: 'A notebook left behind',
    instruction: 'You hold up a notebook. Which word for “your” goes before зо́шит in your question?',
    questions: [
      notebook('You ask your friend Olena. You call her ти.', 'tvii', 'You use ти with this one friend, so it’s твій зо́шит.'),
      notebook('You ask an adult you’ve just met. You use ви.', 'vash', 'Polite ви goes with ваш зо́шит.'),
      notebook('You ask two friends together.', 'vash', 'There are two listeners, so it’s ваш зо́шит.'),
      notebook('You turn to one close classmate. You use ти.', 'tvii', 'Now you’re asking just one person you call ти. It’s твій зо́шит.'),
    ],
  },
  {
    kind: 'sort', name: 'Labels for a friend',
    instruction: 'You’re speaking to Olena. Group the words by the form of “your” that goes with each one.',
    groups: {
      твій: [{ text: 'зо́шит', why: 'A notebook takes the masculine form твій.' },
        { text: 'оліве́ць', why: 'The pencil is masculine, even with the soft sign at the end.' }],
      твоя́: [{ text: 'ру́чка', why: 'The pen is feminine, so it takes твоя́.' },
        { text: 'кни́жка', why: 'The book is feminine, so it takes твоя́.' }],
      твоє́: [{ text: 'фо́то', why: 'One photo is neuter. It takes твоє́.' }],
      твої́: [{ text: 'ді́ти', why: '“Children” is plural, so the form is твої́.' }],
    },
    sounds: urls(['zoshyt', 'olivets', 'ruchka', 'foto', 'dity']),
  },
  {
    kind: 'talk', name: 'Whose photo is it?',
    instruction: 'Cover Nina’s lines and ask her three questions. Then cover Olena’s lines and reply. Uncover each line to check it, then play the recording.',
    exchanges,
  },
  {
    kind: 'type', name: 'Four words from the album',
    instruction: 'Cover the word list above. Play each word and write it without a stress mark.',
    rows: ['йеншхї', 'іваоти'].map(row => [...row]),
    items: (['nash', 'vash', 'tvii', 'yikhnii'] as const).map((key, i) => ({
      prompt: `Word ${i + 1}`, sound: sound(key), answers: [recordings[key].uk.replaceAll('́', '')],
    })),
  },
  {
    kind: 'match', name: 'Four missing badges',
    instruction: 'Match each title to the person who needs the badge.',
    ...match([
      ['zhurnalist', 'interviews people for a newspaper', 'A journalist asks questions for a story.'],
      ['student', 'studies at university', 'A student takes classes.'],
      ['vchytel', 'teaches a school class', 'A teacher gives the lesson.'],
      ['inzhener', 'designs a bridge', 'An engineer works out how the bridge will carry traffic.'],
    ]),
  },
] satisfies LessonExercise[];

const rows = [
  ['His', 'його́', 'його́', 'його́', 'його́'],
  ['Her', 'її́', 'її́', 'її́', 'її́'],
  ['Their', ...forms],
  ['Your (informal, one person)', 'твій', 'твоя́', 'твоє́', 'твої́'],
  ['Our', 'наш', 'на́ша', 'на́ше', 'на́ші'],
  ['Your (polite or plural)', 'ваш', 'ва́ша', 'ва́ше', 'ва́ші'],
];
// Two columns leave space for the complete words even with the recording controls on a phone.
function labels(index: number, clips: Partial<Record<number, Key>>): LessonBlock {
  const [title, ...row] = rows[index];
  return { head: ['Noun', title], table: row.map((form, i) => [
    ['Son', 'Daughter', 'Photo', 'Children'][i],
    clips[i] ? `{${clips[i]}}` : `**${form} ${['син', 'до́нька', 'фо́то', 'ді́ти'][i]}**`,
  ]) };
}
const staff = (job: string, key: Key, tool: string) => ({
  src: `/a1/lesson-19/${job}.svg`, alt: `Two people with ${tool} between them`, caption: `{${key}} — ${recordings[key].en}`,
});
function handwriting(alt: string) {
  const { width, strokes } = layoutHandwriting(alt);
  return { width, height: HANDWRITING_HEIGHT, alt: `${alt} in joined handwriting`,
    svg: `<rect width="100%" height="100%" fill="#fff"/><path d="M0 60H${width}" stroke="#9bc3e6"/>`
      + `<g transform="${HANDWRITING_SLANT}" fill="none" stroke="#12305c" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round">`
      + strokes.map(({ d, x }) => `<path transform="translate(${x} 0)" d="${d}"/>`).join("") + "</g>",
  };
}
const linked = (voice: string) => new Intl.ListFormat('en').format(Object.values(recordings)
  .filter(r => r.voice === voice).map(r => `[${r.uk}](${r.source})`));

export const lesson: Lesson = {
  number: 19, title: 'His son, her daughter',
  subtitle: 'Two photos and two loose captions',
  description: 'Help Nina put the captions back in Olena’s family album. Say whose children these are and ask a friend or a couple about a photo.',
  cover: {
    scene: cover,
    lead: 'A little girl in one photo. Two teenagers in the other. Which caption goes where?',
    text: [
      'Nina has picked up the smaller print from Olena’s desk. She knows the man in it. The woman beside him is new to her.',
      'Two strips of paper have slipped out of the album. By the time you put them back, you’ll be able to introduce both families and return the loose photo to its owner.',
    ],
  },
  sounds: Object.fromEntries(keys.map(key => [key, sound(key)])),
  parts: [
    { id: 'album', title: 'Who’s in the album?', blocks: [
      { scene: scene('family-photo') },
      { p: 'The framed picture stays on the shelf. It’s the loose prints that Nina needs. How much of Olena’s family do you remember from lesson 18?' },
      { scene: print() },
      { p: 'The album is marked **сім’я́** (family). Olena points to two people. {parents} “These are my parents.”' },
      { p: 'In the back row, the woman in a scarf is Olena’s {babusia} (grandmother). Beside her is Olena’s {didus} (grandfather). Olena’s parents are on the right. Her {batko} (father) wears a tie.' },
      { p: 'In front, Olena sits between her brothers. Andrii, on the left, is her {brat} (brother). To him, Olena is a {sestra} (sister). How many of those labels can you still give with the text covered?' },
      { scene: print(true) },
      { p: 'Here’s Andrii again. On the right is Iryna, his {druzhyna} (wife). The little girl is their {dytyna} (child). What would you call her if you were writing the caption for her parents?' },
      { p: '{donka} means “daughter”. You may also hear {dochka} for the same girl, Sofiia. Both words fit. The stress falls on the first syllable of **до́нька** and the second syllable of **дочка́**.' },
      { scene: family },
      { p: 'On the facing page, Olena’s {diadko} (uncle) Petro is on the left. Her {titka} (aunt) Olha is on the right. Below them are their {syn} (son) and daughter. Together the two are {dity} (children).' },
      { p: 'To Olena, the boy is a {cousin} (male cousin). The whole phrase matters. Just **брат** would make him her brother.' },
      { p: 'Andrii’s grandparents call him their {onuk} (grandson). Now move down a generation. Andrii’s parents are grandparents too. To them, little Sofiia is their {onuchka} (granddaughter).' },
      { p: 'A family list might simply say {relatives}. The first word means a male relative and the second a female relative.' },
      { exercise: exercises[0] },
    ] },
    { id: 'main-text', title: 'Who gets the photo back?', blocks: [
      { p: 'Nina points first to Andrii. Olena points to Iryna. Then Nina puts her finger on the little girl. For the last question she holds up the print.' },
      { table: exchanges.map(({ speaker, translationEn }, i) => [speaker, `{${turns[i]}}`, translationEn]) },
      { p: 'Olena points to Iryna again. The print belongs to her. With the last two replies covered, can you answer for Olena? One reply names a child. The other tells Nina who gets the print.' },
    ] },
    { id: 'parents', title: 'His, her or their?', blocks: [
      { p: 'Whose is it? For “his” and “her”, that’s all you need to know. For “their”, the noun that follows matters too.' },
      { p: 'Back at the small print, Nina knows {name} That line gives a name. In **його́ дружи́на** (his wife), the same word points back to Andrii. In **її́ фо́то** (her photo) we’re talking about Iryna.' },
      { p: 'Now you can move two fingers across the other print. One goes under a parent, the other beside a child. The arrow and the circle show where to start.' },
      { scene: view('petro', 'son') },
      { p: 'From Petro to the boy you get {hisSon}. What happens if your second finger moves to the girl? She’s still Petro’s daughter.' },
      labels(0, { 0: 'hisSon' }),
      { scene: view('olha', 'daughter') },
      { p: 'From Olha to the girl you get {herDaughter}. With your first finger still on Olha, how would you introduce the boy?' },
      labels(1, { 0: 'herSon', 1: 'herDaughter' }),
      { p: 'Across the two pictures you can say {hisAndHer} “This is his son, and this is her daughter.” Here **а** takes us from one child to the other. They have the same parents.' },
      { p: 'Both {yoho} (his) and {yii} (her) stay the same before every noun. For both parents together you’ve already heard **ї́хня до́нька**. The word for “their” changes with the noun.' },
      { p: 'With a masculine noun like **син**, the word is {yikhnii}. Can you hear the ending in the last three labels? It’s **-я** for feminine **до́нька**, **-є** for neuter **фо́то** and **-і** for plural **ді́ти**.' },
      labels(2, { 0: 'theirSon', 1: 'theirDaughter', 2: 'theirPhoto', 3: 'theirKids' }),
      { exercise: exercises[1] },
      { scene: view('both', 'both') },
      { p: 'Now both parents have arrows. {theirChildren} “These are their children.” Can you keep both adults in mind as the noun changes?' },
      { exercise: exercises[2] },
    ] },
    { id: 'listeners', title: 'Who are you talking to?', blocks: [
      { p: 'Nina asked her friend {brother} Then she asked about the print, {yourPhoto} Both questions were for Olena alone. She’s someone Nina calls {ty}.' },
      { p: 'With a masculine noun, “your” is {tvii}. In the other three forms, **і** changes to **о** and the stress moves to the ending. Here are the four labels you could use with a friend whose children are in a photo.' },
      labels(3, { 3: 'yourKids' }),
      { p: 'With one friend, {yourDaughter} means “Is this your daughter?”' },
      { p: 'Olena speaks for herself and her brothers as she introduces the couple. {ourUncle} {ourAunt} “This is our uncle Petro. And this is our aunt Olha.”' },
      { p: 'Petro and Olha have come over to the table. Nina asks them both {politeKids} “Are these your children?” They nod and answer {ourKids} “These are our children.”' },
      { p: 'When you speak for your family, “our” is {nash} with a masculine noun. The noun still decides the ending.' },
      labels(4, { 2: 'ourPhoto' }),
      { p: 'Two or more listeners call for {vy}, even if you know them well. You also use it to be polite to one person, such as an adult you’ve just met. Either way, “your” is {vash} with a masculine noun.' },
      labels(5, { 1: 'politeDaughter', 2: 'politePhoto' }),
      { p: 'On the table there’s a {zoshyt} (notebook). Asking {yourNotebook} or {politeNotebook} means “Is this your notebook?” The notebook stays the same. Only the listener changes.' },
      { exercise: exercises[3] },
    ] },
    { id: 'desk', title: 'The writing on the desk', blocks: [
      { scene: scene('ram-and-schoolbooks') },
      { p: 'Nina has set down the loose print. {photo} “Where’s the photo?” Olena slides the notebook aside. {here} “It’s here.” One **фо́то** takes **воно́**.' },
      { p: 'The other labels are in italics. Can you read *зо́шит* (notebook), *оліве́ць* (pencil), *ру́чка* (pen) and *кни́жка* (book)? Another word for a book is **кни́га**.' },
      { head: ['Label', 'Meaning'], table: [
        ['{zoshyt}', 'notebook'], ['{olivets}', 'pencil'], ['{ruchka}', 'pen'],
        ['**кни́жка**', 'book'], ['{foto}', 'photo'], ['{dity}', 'children'],
      ] },
      { p: 'For one friend the masculine form is **твій**, the feminine **твоя́**, the neuter **твоє́** and the plural **твої́**. The pen and the book are both feminine. The pencil is masculine, like the notebook.' },
      { exercise: exercises[4] },
      { heading: 'Two captions by hand' },
      { p: 'Olena is writing for all three siblings. Her two captions read *наш дядько* (our uncle) and *наша тітка* (our aunt). Can you follow the joins from lesson 8? The loop of **д** drops below the line. In **тітка** the two handwritten **т** look quite different from the upright print.' },
      { scene: handwriting('наш дядько') },
      { scene: handwriting('наша тітка') },
      { p: 'On paper, copy each caption once in joined handwriting. With both models covered, write the two captions again from memory. Does the first word of the second caption have its final **а**?' },
    ] },
    { id: 'captions', title: 'The two loose strips', blocks: [
      { p: 'Nina has the print back. Which question will tell her who owns it? At the table she can ask {read} “May I read?” or {listen} “May I listen?” before taking a part.' },
      { exercise: exercises[5] },
      { p: 'The captions are face up now. One reads **Ї́хній син і ї́хня до́нька**. The other reads **Ї́хня до́нька Софі́я**. Which one goes on the left? Nina turns the strips over.' },
      { scene: spread },
      { p: 'Each strip has a flower for each child on the back. Two slips of paper can stand in for the strips. With the lines above covered, write the captions, lay one under each print and introduce both families aloud. Who owns the smaller print?' },
      { p: 'As Olena speaking for yourself and your brothers, how would you introduce Petro and Olha? Now you’re Nina. Can you ask the couple about their children and give their reply?' },
      { heading: 'On the backs' },
      { p: 'On the left, {captionOne} means “Their daughter Sofiia”. The photo goes back to Iryna. On the right, {captionTwo} means “Their son and their daughter”. Did the ending change when you moved from the boy to the girl?' },
      { p: 'Olena can join her two introductions. {uncleAunt} Nina asks {politeKids} The couple answer {yesOurKids} Which word changed when the speakers changed?' },
      { p: 'The captions are back in place. In lesson 20 Nina asks about Olena’s brothers.' },
    ] },
    { id: 'words', title: 'Words from the album', blocks: [
      { heading: 'Words to use' },
      { list: cards('yoho', 'yii', 'yikhnii', 'tvii', 'nash', 'vash', 'donka', 'dochka', 'diadko', 'titka') },
      { p: 'For each line the order is son, daughter, photo, children. Only **його́** and **її́** stay the same all the way across.' },
      ...rows.slice(2).map(([title, ...forms]) => ({ p: `${title} — **${forms.join(', ')}**.` })),
      { heading: 'Words to recognise' },
      { p: 'The four forms of “whose?” follow the same pattern. {whoseSon} means “Whose son?” The other forms are {whose} for daughter, photo and children. In {whoseKids} “Whose children are these?” the question takes the plural form because **ді́ти** is plural. You only need to recognise the question.' },
      { list: cards('relatives', 'onuk', 'onuchka', 'cousin') },
      { exercise: exercises[6] },
    ] },
    { id: 'work', title: 'Back at work', blocks: [
      { p: 'The back of the album has a pocket for work and study cards. On Andrii’s card Olena has written {programmerCard} “He’s a programmer.” On hers Andrii has written {studentCard} “She’s a student.”' },
      { p: 'The cards headed {robota} (work) and {profesiia} (profession) show the visitors from lesson 14. The two teachers work at the same school. Each can introduce the other as a {koleha} (colleague).' },
      { pictures: [
        staff('teachers', 'vchytel-pair', 'an open book'), staff('students', 'student-pair', 'a notebook and pencil'),
        staff('engineers', 'inzhener-pair', 'a bridge'), staff('programmers', 'prohramist-pair', 'a computer'),
        staff('journalists', 'zhurnalist-pair', 'a microphone'),
      ] },
      { p: 'Each pair gives the masculine form first and the feminine form second. The teacher titles can also begin with **у**. **Учи́тель** and {uchytelka} both mean “teacher”.' },
      { exercise: exercises[7] },
    ] },
  ],
  credits: {
    title: 'Voices and pictures',
    text: [
      `Anna Ohoiko of [Ukrainian Lessons](${anna}) reads words and phrases about [everyday life](${anna}ph-essential/), [places](${anna}ph-places/), [education](${anna}ph-education/) and [work](${anna}ph-work/). We trimmed the clips and adjusted the volume.`,
      `Halia Raptova reads ${linked('halia')} for the Shtooka Project, recorded by Nicolas Vion ([CC BY 3.0 US](https://creativecommons.org/licenses/by/3.0/us/)). Andriana (Po ukraińsku) recorded ${linked('andriana')} for Lingua Libre ([CC0](https://creativecommons.org/publicdomain/zero/1.0/)).`,
      `Where we found no human recording, you hear a computer-made voice from [Google Gemini](${gemini}). Leda reads Olena’s lines, the labels and the examples. Zephyr reads Nina’s lines. Puck reads Andrii’s and Petro’s lines.`,
      'Learn Ukrainian drew the album, work cards and handwriting. Two prints are based on objects in the Ivan Honchar Museum in Kyiv. The framed picture follows [The Family of Pavlo Petrenko](https://honchar.org.ua/collections/detail/1180) by Panas Yarmolenko, 1941, and the ram follows [a vessel from Pistyn](https://honchar.org.ua/collections/detail/2977). Our drawings are [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).',
    ],
  },
};
