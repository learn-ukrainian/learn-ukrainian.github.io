import { HANDWRITING_HEIGHT, HANDWRITING_SLANT, layoutHandwriting } from '../../../../components/letterStrokes';
import { scene } from '../../../../trail-post/art/scenes';
import type { Lesson, LessonPicture } from '../../../../trail-post/lesson/lesson';
import { back, cover, cue, head, print } from './pictures';

const anna = 'https://www.ukrainianlessons.com/';
const commons = 'https://commons.wikimedia.org/wiki/File:';
const gemini = 'https://ai.google.dev/gemini-api/docs/speech-generation';
const bare = (text: string) => text.replaceAll('́', '');
const ohoiko = (uk: string, en: string, page = 'ph-essential') => ({ uk, en, voice: 'anna', source: anna + page + '/' });
const shtooka = (uk: string, en: string, voice = 'halia') => ({ uk, en, voice, source: commons + 'Uk-' + bare(uk) + '.ogg' });
const google = (name: string) => (uk: string, en: string) => ({ uk, en, voice: `computer-${name}`, source: gemini });
const leda = google('Leda');
const zephyr = google('Zephyr');
const puck = google('Puck');

export const recordings = {
  brat: ohoiko('брат', 'brother'),
  sister: ohoiko('сестра́', 'sister'),
  father: ohoiko('ба́тько', 'father'),
  grandmother: ohoiko('бабу́ся', 'grandmother'),
  grandfather: ohoiko('діду́сь', 'grandfather'),
  syn: ohoiko('син', 'son'),
  simia: ohoiko("сім'я́", 'family'),
  wife: ohoiko('дружи́на', 'wife'),
  child: ohoiko('дити́на', 'child'),
  children: ohoiko('ді́ти', 'children'),
  mother: ohoiko('ма́ти', 'mother'),
  mama: ohoiko('ма́ма', 'mum', 'vocabulary-family'),
  tato: ohoiko('та́то', 'dad', 'vocabulary-family'),
  parents: ohoiko('батьки́', 'parents', 'ph-children'),
  andrii: shtooka('Андрі́й', 'Andrii', 'zhenia'),
  olena: shtooka('Оле́на', 'Olena', 'zhenia'),
  foto: { uk: 'фо́то', en: 'photo', voice: 'andriana', source: commons + 'LL-Q8798_(ukr)-Po_ukraińsku_(Andriana)-фото-.wav' },
  mii: ohoiko('мій', 'my'),
  moia: shtooka('моя́', 'my'),
  moie: shtooka('моє́', 'my'),
  moi: shtooka('мої́', 'my'),
  photo: leda('Це моє́ фо́то.', 'This is my photo.'),
  who: zephyr('А хто це?', 'And who’s this?'),
  brotherName: leda('Це мій брат Андрі́й.', 'This is my brother Andrii.'),
  'and-this': zephyr('А це?', 'And this?'),
  note: zephyr('Це моя́ сестра́ Оле́на.', 'This is my sister Olena.'),
  me: leda('Так, це я!', 'Yes, that’s me!'),
  brother: leda('Це мій брат.', 'This is my brother.'),
  her: puck('Це моя́ сестра́.', 'This is my sister.'),
  grands: leda('Це моя́ бабу́ся, а це мій діду́сь.', 'This is my grandmother and this is my grandfather.'),
  kids: leda('Це мої́ ді́ти.', 'These are my children.'),
  myMum: leda('Це моя́ ма́ма.', 'This is my mum.'),
  where: zephyr('Де фо́то?', 'Where’s the photo?'),
  here: leda('Воно́ тут.', 'It’s here.'),
  isMum: zephyr('Чи це ма́ма?', 'Is this Mum?'),
  tak: ohoiko('так', 'yes'),
  choice: zephyr('Ма́ма або́ та́то.', 'Mum or Dad.'),
  'tse-mii-znaiomyi': leda('Це мій знайо́мий.', 'This is a man I know.'),
  'tse-moia-znaioma': leda('Це моя́ знайо́ма.', 'This is a woman I know.'),
  'and-ukrainian': zephyr('А украї́нська?', 'And Ukrainian?'),
  trokhy: shtooka('тро́хи', 'a little'),
  too: puck('Я теж.', 'Me too.'),
  vybachte: ohoiko('Ви́бачте!', 'Excuse me!'),
  lost: ohoiko('Я не розумі́ю.', 'I don’t understand.', 'ph-language'),
  askFirst: zephyr('Мо́жна запита́ти?', 'May I ask a question?'),
  unknown: ohoiko('Я не зна́ю.', 'I don’t know.'),
  toAsk: zephyr('Тре́ба запита́ти.', 'I need to ask.'),
  toSay: zephyr('Тре́ба сказа́ти.', 'I need to say it.'),
  excuse: shtooka('ви́бачити', 'to excuse'),
  rozumity: ohoiko('розумі́ти', 'to understand'),
  permission: shtooka('мо́жна', 'it’s allowed'),
  ask: shtooka('запита́ти', 'to ask a question'),
  say: shtooka('сказа́ти', 'to say'),
  need: shtooka('тре́ба', 'it’s necessary'),
  znaty: ohoiko('зна́ти', 'to know'),
  myParents: leda('Це мої́ батьки́.', 'These are my parents.'),
  mySon: puck('Це мій син.', 'This is my son.'),
  myWifeChild: puck('Це моя́ дружи́на. Це моя́ дити́на.', 'This is my wife. This is my child.'),
  mySisterOlena: puck('Це моя́ сестра́ Оле́на.', 'This is my sister Olena.'),
};
type Key = keyof typeof recordings;
const keys = Object.keys(recordings) as Key[];
const uk = (key: Key) => recordings[key].uk;
const url = (key: Key) => `/audio/a1/lesson-18/${key}.mp3`;
const sound = (key: Key) => ({ text: uk(key), url: url(key) });
const byText = (items: Key[]) => Object.fromEntries(items.map(key => [uk(key), url(key)]));
const cards = (...items: Key[]) => items.map(key => ({ ...sound(key), en: recordings[key].en }));
const link = (key: Key) => `[${uk(key)}](${recordings[key].source})`;
const halia = keys.filter(key => recordings[key].voice === 'halia').map(link);

const relations: [Key, Parameters<typeof head>[0], string][] = [
  ['brat', 'Andrii', 'Olena and Andrii have the same parents. He’s her brother.'],
  ['sister', 'Olena', 'Olena is the sister of both Andrii and Marko.'],
  ['father', 'Bohdan', 'Bohdan is the father of all three people in front.'],
  ['grandmother', 'Hanna', 'Hanna is the grandmother of the three in front.'],
  ['grandfather', 'Ostap', 'Ostap is their grandfather. He’s beside Hanna.'],
  ['syn', 'Marko', 'Marko is a son of Mariia and Bohdan. So is Andrii.'],
];
const forms = ['mii', 'moia', 'moie', 'moi'] as const;
type Form = typeof forms[number];
const fits = { mii: 'a masculine noun', moia: 'a feminine noun', moie: 'a neuter noun', moi: 'a plural noun' };
function possessive(noun: Key, form: Form, reason: string, gap: boolean, reply: Key) {
  const phrase = `${uk(form)} ${uk(noun)}`;
  return {
    question: gap ? `${noun === 'foto' ? 'One photo. ' : ''}Це ___ ${uk(noun)}.` : `Which form of “my” goes with ${uk(noun)}${noun === 'foto' ? ' (one photo)' : ''}?`,
    options: forms.map(key => ({ text: uk(key), correct: key === form })),
    optionWhy: forms.map(key => key === form ? `${reason} Це ${phrase}.` :
      noun === 'foto' && key === 'moi' ? 'That would mean several photos. This caption is for one.' : `${uk(key)} goes with ${fits[key]}.`),
    sounds: [sound(reply)],
  };
}
const captions = [
  possessive('foto', 'moie', 'The word for photo is neuter.', false, 'photo'),
  possessive('sister', 'moia', 'The word for sister is feminine.', false, 'her'),
  possessive('parents', 'moi', 'The word for parents is plural.', false, 'myParents'),
  possessive('brat', 'mii', 'The word for brother is masculine.', false, 'brother'),
];
const gaps = [
  possessive('syn', 'mii', 'The word for son is masculine.', true, 'mySon'),
  possessive('mama', 'moia', 'The word for mum is feminine.', true, 'myMum'),
  possessive('foto', 'moie', 'The word for photo is neuter.', true, 'photo'),
  possessive('children', 'moi', 'The word for children is plural, even with everyone in one photo.', true, 'kids'),
];

const groups: Record<Form, Key[]> = {
  mii: ['tato', 'brat', 'grandfather'], moia: ['mama', 'sister', 'child'], moie: ['foto'], moi: ['parents', 'children'],
};
const sorted = forms.flatMap(form => groups[form]);
const dictation: Key[] = ['simia', 'wife', 'child', 'children'];
function introduce(question: string, image: LessonPicture, right: Key, wrong: Key, reason: string, contrast: string) {
  return {
    question, image,
    options: [{ text: uk(right), correct: true }, { text: uk(wrong), correct: false }],
    optionWhy: [reason, contrast], sounds: [sound(right)],
  };
}
const viewpoints = [
  introduce('Olena points to Andrii. Which word does she need?', cue('Olena', ['Andrii']), 'brat', 'sister',
    'Andrii is her brother.', 'Olena is the sister. She’s speaking.'),
  introduce('Andrii points to Olena. Which word does he need?', cue('Andrii', ['Olena']), 'sister', 'brat',
    'Olena is his sister.', 'Andrii is the brother. He’s speaking.'),
  introduce('Andrii points to Sofiia. Which word does he need?', cue('Andrii', ['Sofiia'], true), 'child', 'children',
    'He’s introducing one child, Sofiia.', 'Children would mean more than one. Only Sofiia has a ring.'),
  introduce('Mariia points to everyone in front. Which word does she need?', cue('Mariia', ['Andrii', 'Olena', 'Marko']), 'children', 'child',
    'She’s introducing her three children together.', 'One child would have just one ring.'),
];
const spelling = [
  { scrambled: 'т а с р е с', answer: uk('sister'), hint: 'sister', explanation: 'The two с letters go on either side of е.', sound: sound('sister') },
  { scrambled: 'о т б к ь а', answer: uk('father'), hint: 'father', explanation: 'The soft sign belongs just after т.', sound: sound('father') },
  { scrambled: 'я б у а с б', answer: uk('grandmother'), hint: 'grandmother', explanation: 'The two б letters come before different vowels, first а and then у.', sound: sound('grandmother') },
];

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

export const lesson: Lesson = {
  number: 18,
  title: 'This is my family',
  subtitle: 'A note on the back of a photo',
  description: 'Introduce a family in two photos. Decide who wrote the first caption and choose the form of “my” for the next one.',
  sounds: Object.fromEntries(keys.map(key => [key, sound(key)])),
  cover: {
    scene: cover,
    lead: 'Nina Kovalenko sets two name badges on the desk. Her friend Olena has brought an old photo. On the back someone has written “my sister Olena”.',
    text: [
      'Nina knows Olena has two brothers. Which one wrote the note?',
      'By the end you’ll be able to introduce the people in the photo, first as Olena and then as the person who wrote those words. You’ll need a pen and a sheet of paper.',
    ],
  },
  parts: [
    { id: 'album', title: 'Seven faces', blocks: [
      { scene: scene('family-photo') },
      { p: 'The framed picture stays on the shelf. It’s the loose print that Nina wants. {where} “Where’s the photo?” Olena lifts the corner of the album. {here} “It’s here.” The word **воно́** stands for {foto}, “photo”.' },
      { scene: print() },
      { p: 'That’s Olena in red. Her brothers are on either side of her. Andrii wears green and Marko has a blue stripe. Behind them, from left to right, are their grandmother Hanna, their grandfather Ostap, their mum Mariia and their dad Bohdan.' },
      { p: 'What would Olena call the man in green? What would he call her? Each face below has a word you can play. The last card is how Mariia introduces Marko.' },
      { words: relations.map(([key, person]) => ({ ...cards(key)[0], image: head(person) })) },
      { p: 'The same man can have two captions. To Olena, Andrii is a brother. To Mariia, he’s a son. Which word fits each relationship?' },
      { exercise: {
        kind: 'match', name: 'Six words in the album',
        instruction: 'Match each Ukrainian word to its English meaning. Say the word again as you point to someone it fits.',
        pairs: relations.map(([key, , why]) => ({ left: uk(key), right: recordings[key].en, why })),
        sounds: byText(relations.map(([key]) => key)),
      } },
      { heading: 'Two faces together' },
      { p: 'Nina rests a finger on the woman in glasses. {isMum} “Is this Mum?” Olena answers {tak}, “yes”. Nina wants to label the portraits one at a time. {choice} “Mum or Dad.” Which would you label first?' },
      { words: [{ ...cards('mama')[0], image: head('Mariia') }, { ...cards('tato')[0], image: head('Bohdan') }] },
      { p: 'Under both faces together Olena writes {parents}, “parents”. In {father} the first syllable carries the stress. In {parents} it’s the last. For everyone in the print she needs just one word, {simia}, “family”.' },
    ] },
    { id: 'main-text', title: 'Who wrote the note?', blocks: [
      { scene: scene('bird-whistles') },
      { p: 'Nina points first to the man in green and then to the two people behind Olena on the right. After that she turns the photo over. Her thumb covers the signature.' },
      { table: [
        ['Olena', '{photo} **Це моя́ сім\'я́.**', 'This is my photo. This is my family.'],
        ['Nina', '{who}', 'And who’s this?'],
        ['Olena', '{brotherName}', 'This is my brother Andrii.'],
        ['Nina', '{and-this}', 'And this?'],
        ['Olena', '{myParents}', 'These are my parents.'],
        ['Nina reads', '{note}', 'This is my sister Olena.'],
        ['Olena', '{me}', 'Yes, that’s me!'],
      ] },
      { scene: back(false) },
      { p: 'Nina has just read someone else’s words aloud. Could either brother have written them?' },
      { p: 'It’s your turn as Olena. With the conversation covered, how would you answer Nina’s question {who} and give the man’s name?' },
      { pictures: [{ src: head('Andrii'), alt: 'The man in green on his own.', caption: 'Andrii in green' }] },
      { p: 'Olena’s second turn gives you the line to check against.' },
    ] },
    { id: 'signature', title: 'The signature', blocks: [
      { p: 'Nina can’t work out who wrote the note. {lost} “I don’t understand.” Which brother is it? {unknown} “I don’t know.” Then she moves her thumb.' },
      { scene: back(true) },
      { p: 'There’s the name, {andrii}. Andrii wrote the note about {olena}. Now the two of them can introduce each other. The small portrait on the left shows who’s talking. The ring shows who’s being introduced.' },
      { pictures: [
        { ...cue('Olena', ['Andrii']), caption: 'Olena speaks. Andrii is circled.' },
        { ...cue('Andrii', ['Olena']), caption: 'Andrii speaks. Olena is circled.' },
      ] },
      { p: 'As Olena you say {brother} “This is my brother.” As Andrii you say {her} “This is my sister.”' },
      { p: 'What if Olena points to the print itself? What if she points to both parents? A slip of paper over the second column gives you a chance to supply each caption first.' },
      { head: ['Noun', 'Caption'], table: [
        ['{brat}', '{brother}'], ['{sister}', '{her}'],
        ['{foto}', '{photo}'], ['{parents}', '{myParents}'],
      ] },
      { heading: 'Four forms of “my”' },
      { p: 'The noun after “my” decides the form. It makes no difference who speaks. Both Olena and Andrii can point to Marko and say **мій брат**.' },
      { p: 'You met three genders in lesson 15. For one person or thing, {mii} goes with a masculine noun, {moia} with a feminine noun and {moie} with a neuter noun. Here **фо́то** means one photo. The word is neuter. For a plural noun you need {moi}. The opening word **Це** stays the same for “This is” and “These are”.' },
      { p: 'How many families do you see? Just one. **Моя́ сім\'я́** means “my family”. The word for family is feminine and singular, even with seven people in the picture. **Мої́ батьки́** means “my parents”. The noun itself is plural.' },
      { p: 'One ending can be deceptive. Olena can introduce Bohdan as **мій та́то** (“my dad”) or **мій ба́тько** (“my father”). Both nouns are masculine, though both end in the same letter as **фо́то**.' },
      { heading: 'A caption by ear' },
      { p: 'Here are the four nouns again, in the order of the questions. What would you put before each one?' },
      { row: [sound('foto'), sound('sister'), sound('parents'), sound('brat')] },
      { exercise: { kind: 'quiz', name: 'Choosing a form of “my”', instruction: 'Play each noun above and say it with the form of “my” that fits. Then choose that form below.', questions: captions } },
    ] },
    { id: 'captions', title: 'A second print', blocks: [
      { p: 'Olena has four short captions for the album. The portrait tells you whose words to read. The rings show who’s being introduced.' },
      { pictures: [{ ...cue('Olena', ['Hanna', 'Ostap']), caption: 'Olena points to Hanna and Ostap.' }] },
      { p: '{grands} “This is my grandmother and this is my grandfather.” Here **а** takes us from one person to the next.' },
      { pictures: [{ ...cue('Bohdan', ['Andrii']), caption: 'Bohdan points to Andrii.' }] },
      { p: '{mySon} “This is my son.” The word you heard on Marko’s card fits Andrii too.' },
      { scene: print(true) },
      { p: 'A smaller print slips out. Andrii is in green again. He’s with his wife Iryna and their little girl, Sofiia.' },
      { pictures: [{ ...cue('Andrii', ['Iryna', 'Sofiia'], true), caption: 'Andrii introduces Iryna first, then Sofiia.' }] },
      { p: '{myWifeChild} “This is my wife. This is my child.”' },
      { words: [{ ...cards('wife')[0], image: head('Iryna') }, { ...cards('child')[0], image: head('Sofiia') }] },
      { pictures: [{ ...cue('Mariia', ['Andrii', 'Olena', 'Marko']), caption: 'Back at the first print, Mariia points to all three in front.' }] },
      { p: '{kids} “These are my children.” Even when they’re grown up, they’re still her children.' },
      { p: 'One child is {child}. Two or more are {children}. The word changes quite a bit, so it helps to learn the two together. **Дити́на** is feminine whether the child is a boy or a girl. Which form of “my” would you use for one child? And for three?' },
      { exercise: {
        kind: 'sort', name: 'Four piles of captions',
        instruction: 'Sort each noun under the form of “my” that fits it. Here фо́то means one photo. For each pile, say a whole caption starting with Це.',
        groups: Object.fromEntries(forms.map(form => [uk(form), groups[form].map(key => ({
          text: uk(key), why: key === 'foto' ? 'Here фо́то means one photo. The noun is neuter, so the pair is моє́ фо́то.' : `${uk(key)} is ${fits[form]}, so the pair is ${uk(form)} ${uk(key)}.`,
        }))])),
        sounds: byText(sorted),
      } },
      { heading: 'One small mark' },
      { p: 'As Nina copies the label for the whole family, she nearly misses a mark in **сім\'я́**. The apostrophe stands between **м** and **я**. There’s a key for it below.' },
      { exercise: {
        kind: 'type', name: 'Four words for the album',
        instruction: 'Scroll until you can’t see the words above. Play each word and type what you hear, without stress marks. Use the apostrophe key for “family”.',
        items: dictation.map(key => ({ prompt: recordings[key].en, answers: [bare(uk(key))], sound: sound(key) })),
        rows: [[...'уені'], [...'ардж'], [..."ясм'"], [...'итбк']],
      } },
    ] },
    { id: 'hand', title: 'Two captions by hand', blocks: [
      { p: 'Can you read the two captions in italics here, *мій брат* and *мої батьки*? In the joined writing from lesson 8, the short curve above **й** and the two dots above **ї** help you tell the words apart.' },
      { scene: joined('мій брат') },
      { scene: joined('мої батьки') },
      { p: 'Your sheet of paper can be the back of the photo. With both models covered, can you write each caption once from memory? When you uncover them, check the marks above the letters, the gap between the words and the soft sign after **т** in **батьки́**.' },
      { exercise: { kind: 'quiz', name: 'Fresh copies', instruction: 'Complete each caption by choosing the missing word. The photo caption is for one print. Then read the whole line aloud.', questions: gaps } },
    ] },
    { id: 'voices', title: 'Whose words?', blocks: [
      { p: 'Nina has two captions for the same face. One says “my brother” and the other says “my son”. Before she sticks either under Andrii’s portrait, she needs to know who wrote it.' },
      { exercise: {
        kind: 'quiz', name: 'Who’s speaking?', questions: viewpoints,
        instruction: 'Start with the speaker on the left. Choose the word for the person or people in the rings. Then introduce them in a sentence.',
      } },
      { heading: 'Your four lines' },
      { p: 'It’s your album now. As Olena, can you introduce the photo, your brother in green and your parents? Then turn the print over in your mind. As Andrii, what would you write about Olena?' },
      { scene: print() },
      { p: 'On your own, you can slide a sheet of paper down the screen to uncover one reply at a time. With a partner, one of you can point and the other can speak. After the third line, swap roles.' },
      { p: 'Olena, the print itself. {photo}' },
      { p: 'Olena, the man in green. {brotherName}' },
      { p: 'Olena, the couple on the right. {myParents}' },
      { p: 'Andrii, the woman in red. {mySisterOlena}' },
      { p: 'Two checks for each line. Did your word for “my” fit the noun? Could the person you were playing really say it? If you have a photo of your own you’d like to use, which of those lines would you keep?' },
      { heading: 'Back at the evening class' },
      { p: 'Two cards from lesson 10 have fallen out of the album. They’re for people you know. With the English covered, which card would fit a man at the desk? Which would fit a woman?' },
      { list: cards('tse-moia-znaioma', 'tse-mii-znaiomyi') },
      { p: 'Two new classmates are talking about the languages they know. One asks {and-ukrainian} “And Ukrainian?” The answer is {trokhy}, “a little”. How would you say you know a little too? {too} “Me too.”' },
      { p: 'Nina’s help card from lesson 16 is still in her pocket. When she can’t follow the teacher’s instructions, she starts with {vybachte} “Excuse me!” Then {lost} “I don’t understand.” Finally {askFirst} “May I ask a question?”' },
      { p: 'Nina has two jobs left. She needs to ask who wrote a caption, then say the name aloud. Which line goes with which job?' },
      { row: [sound('toSay'), sound('toAsk')] },
      { p: 'The question comes with **тре́ба запита́ти**, “need to ask a question”. For the name she needs **тре́ба сказа́ти**, “need to say”.' },
    ] },
    { id: 'words', title: 'Words for the album', blocks: [
      { heading: 'To use' },
      { list: cards('simia', 'parents', 'brat', 'sister', 'syn', 'father', 'grandmother', 'grandfather', 'wife', 'child', 'children') },
      { heading: 'To recognise' },
      { p: 'One label under Mariia’s portrait reads {mother}, “mother”. Olena calls her {mama}, “mum”. The album cover says **роди́на**, “family, including close relatives”. Both **роди́на** and **сім\'я́** can describe the people in the big print.' },
      { heading: 'The four forms of “my”' },
      { head: ['Form', 'Meaning', 'Noun'], table: forms.map(key => [`{${key}}`, 'my', fits[key]]) },
      { heading: 'From earlier lessons' },
      { list: cards('tato', 'mama', 'foto') },
      { list: cards('excuse', 'rozumity', 'permission', 'ask', 'say', 'need', 'znaty') },
      { exercise: { kind: 'anagram', name: 'Three labels to restore', instruction: 'Rebuild each word from the letters. The recording gives you the word to spell.', items: spelling } },
      { p: 'Nina puts the big photo back in the album. The small one stays on the table. Which two people could Andrii introduce to her next?' },
      { scene: print(true) },
    ] },
  ],
  credits: {
    title: 'Voices and pictures',
    text: [
      `Anna Ohoiko of [Ukrainian Lessons](${anna}) reads the [family words](${anna}vocabulary-family/), [parents](${anna}ph-children/), the line about [understanding](${anna}ph-language/) and the [essential words and phrases](${anna}ph-essential/), including the words for spelling.`,
      `Halia Raptova reads ${new Intl.ListFormat('en').format(halia)}. Zhenia Muzyka reads ${link('andrii')} and ${link('olena')}. Nicolas Vion recorded them for the Shtooka Project ([CC BY 3.0 US](https://creativecommons.org/licenses/by/3.0/us/)).`,
      `Po ukraińsku (Andriana) reads ${link('foto')} for Lingua Libre ([CC0](https://creativecommons.org/publicdomain/zero/1.0/)). The recordings from Wikimedia Commons and Ukrainian Lessons were trimmed and their volume adjusted.`,
      `Some of the sentences are read by three computer-made voices from [Google Gemini](${gemini}), called Leda, Zephyr and Puck.`,
      'Learn Ukrainian drew the album and the portraits. Two of our drawings are based on objects in the Ivan Honchar Museum in Kyiv. The framed picture draws on [The Family of Pavlo Petrenko](https://honchar.org.ua/collections/detail/1180) by Panas Yarmolenko, 1941. The birds follow a [toy whistle](https://honchar.org.ua/collections/detail/1121) by Yurii Iliuk, Kosiv, 1995. Our drawings are [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).',
    ],
  },
};
