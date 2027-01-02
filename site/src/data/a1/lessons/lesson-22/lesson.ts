import { HANDWRITING_HEIGHT, HANDWRITING_SLANT, layoutHandwriting } from '../../../../components/letterStrokes';
import type { ItemSound } from '../../../../components/SayWord';
import { scene } from '../../../../trail-post/art/scenes';
import type { Lesson, LessonPicture } from '../../../../trail-post/lesson/lesson';
import { ageCards, close, cover, doorway, fair, five, hair, handCaption, lock, older, pair, photo, restored, twoChildren } from './pictures';

const anna = 'https://www.ukrainianlessons.com/';
const commons = 'https://commons.wikimedia.org/wiki/File:';
const gemini = 'https://ai.google.dev/gemini-api/docs/speech-generation';
const bare = (text: string) => text.replaceAll('\u0301', '');
const ohoiko = (uk: string, en: string, page = 'ph-essential') => ({ uk, en, voice: 'anna', source: anna + page + '/' });
const count = (uk: string, en: string) => ohoiko(uk, en, 'ph-numbers');
const body = (uk: string, en: string) => ohoiko(uk, en, 'ph-health');
const shtooka = (uk: string, en: string) => ({ uk, en, voice: 'halia', source: `${commons}Uk-${bare(uk)}.ogg` });
// Leda is Olena, the storyteller and the exercises. Zephyr is Nina.
const line = (uk: string, en: string, voice = 'computer-Leda') => ({ uk, en, voice, source: gemini });
const nina = (uk: string, en: string) => line(uk, en, 'computer-Zephyr');

export const recordings = {
  'ask-dad': nina('Де твій та́то?', 'Where’s your dad?'),
  'clue-dad': line('Він висо́кий. Його́ воло́сся чо́рне.', 'He’s tall. His hair is black.'),
  'is-dad': nina('Це твій та́то?', 'Is this your dad?'),
  'its-andrii': line('Ні, це мій брат Андрі́й. Його́ воло́сся коро́тке. О́чі сві́тлі.', 'No, this is my brother Andrii. His hair is short. His eyes are light.'),
  'and-dad': nina('А це та́то?', 'And is this Dad?'),
  yes: line('Так!', 'Yes!'),
  'he-tall': line('Він висо́кий.', 'He’s tall.'),
  'she-tall': line('Вона́ висо́ка.', 'She’s tall.'),
  'not-tall': line('Він не висо́кий.', 'He isn’t tall.'),
  'his-black': line('Його́ воло́сся чо́рне.', 'His hair is black.'),
  'his-short': line('Його́ воло́сся коро́тке.', 'His hair is short.'),
  'her-long': line('Її́ воло́сся до́вге.', 'Her hair is long.'),
  'his-beard-long': line('Його́ борода́ до́вга.', 'His beard is long.'),
  'beard-long': line('Борода́ до́вга.', 'The beard is long.'),
  'his-beard-black': line('Його́ борода́ чо́рна.', 'His beard is black.'),
  'eyes-light': line('О́чі сві́тлі.', 'The eyes are light.'),
  'eyes-dark': line('О́чі те́мні.', 'The eyes are dark.'),
  'hair-long': line('Воло́сся до́вге.', 'The hair is long.'),
  'hair-short': line('Воло́сся коро́тке.', 'The hair is short.'),
  'hair-dark': line('Воло́сся те́мне.', 'The hair is dark.'),
  'hair-fair': line('Воло́сся сві́тле.', 'The hair is fair.'),
  'also-fair': line('Воно́ та́кож сві́тле.', 'It’s also fair.'),
  relative: line('Це мій ро́дич.', 'This is my relative.'),
  gate: line('Вхід висо́кий.', 'The entrance is high.'),
  'low-gate': line('Вхід низьки́й.', 'The entrance is low.'),
  little: line('Він мале́нький.', 'He’s little.'),
  'he-handsome': line('Він краси́вий.', 'He’s handsome.'),
  'she-beautiful': line('Вона́ краси́ва.', 'She’s beautiful.'),

  volossia: body('воло́сся', 'hair'),
  ochi: body('о́чі', 'eyes'),
  oblychchia: body('обли́ччя', 'face'),
  oko: shtooka('о́ко', 'eye'),
  boroda: shtooka('борода́', 'beard'),
  tato: ohoiko('та́то', 'dad', 'vocabulary-family'),
  vysokyi: shtooka('висо́кий', 'tall, high'),
  dovhyi: shtooka('до́вгий', 'long'),
  korotkyi: shtooka('коро́ткий', 'short (not long)'),
  chornyi: ohoiko('чо́рний', 'black'),
  temnyi: shtooka('те́мний', 'dark'),
  svitlyi: shtooka('сві́тлий', 'light, fair'),
  vono: ohoiko('воно́', 'it'),
  yoho: ohoiko('його́', 'his'),
  takozh: shtooka('та́кож', 'also'),
  malenkyi: shtooka('мале́нький', 'little'),
  rodych: shtooka('ро́дич', 'relative'),
  cousin: ohoiko('двою́рідний брат', 'male cousin'),
  khlopchyk: ohoiko('хло́пчик', 'little boy', 'ph-children'),
  divchynka: ohoiko('ді́вчинка', 'little girl', 'ph-children'),

  odynadtsiat: count('одина́дцять', 'eleven'),
  dvanadtsiat: count('двана́дцять', 'twelve'),
  trynadtsiat: count('трина́дцять', 'thirteen'),
  chotyrnadtsiat: count('чотирна́дцять', 'fourteen'),
  piatnadtsiat: count("п'ятна́дцять", 'fifteen'),
  shistnadtsiat: count('шістна́дцять', 'sixteen'),
  simnadtsiat: count('сімна́дцять', 'seventeen'),
  visimnadtsiat: count('вісімна́дцять', 'eighteen'),
  deviatnadtsiat: count("дев'ятна́дцять", 'nineteen'),
  trydtsiat: count('три́дцять', 'thirty'),
};
/** This word has no good recording of its own. The reason is in voices.tsv. */
const low = 'низьки́й';
type Key = keyof typeof recordings;
const keys = Object.keys(recordings) as Key[];
const uk = (key: Key) => recordings[key].uk;
const sound = (key: Key): ItemSound => ({ text: uk(key), url: `/audio/a1/lesson-22/${key}.mp3` });
const cards = (...items: Key[]) => items.map(key => ({ ...sound(key), en: recordings[key].en }));
const urls = (...items: Key[]) => Object.fromEntries(items.map(key => [uk(key), sound(key).url]));

const words: Record<number, Key> = {
  11: 'odynadtsiat', 12: 'dvanadtsiat', 13: 'trynadtsiat', 14: 'chotyrnadtsiat', 15: 'piatnadtsiat', 16: 'shistnadtsiat',
  17: 'simnadtsiat', 18: 'visimnadtsiat', 19: 'deviatnadtsiat', 30: 'trydtsiat',
};
/** The number is heard, not printed. Every wrong figure has its word in the feedback. */
function hear(right: number, number: number, ...others: number[]) {
  const options = [right, ...others].sort((a, b) => a - b);
  return {
    question: 'Which photo does Olena ask for?',
    host: { kind: 'audio', label: `Recording ${number}`, url: sound(words[right]).url },
    options: options.map(n => ({ text: String(n), correct: n === right })),
    optionWhy: options.map(n => `${n} is ${uk(words[n])}.`),
    sounds: [sound(words[right])],
  };
}
/** One right line for the person in the ring. The recordings play only after the choice. */
function caption(image: LessonPicture | { src: string; alt: string }, who: string, options: [Key, string][]) {
  return {
    question: `Which line fits ${who} in the ring?`, image: { src: image.src, alt: image.alt },
    options: options.map(([key], i) => ({ text: uk(key), correct: !i })), optionWhy: options.map(([, why]) => why), sounds: [sound(options[0][0])],
  };
}
function ending(question: string, options: [string, string][], ...replies: Key[]) {
  return {
    question, options: options.map(([text], i) => ({ text, correct: !i })), optionWhy: options.map(([, why]) => why), sounds: replies.map(sound),
  };
}
function byHand(text: string, key: Key, heads: Parameters<typeof handCaption>[1], right: number, why: string[]) {
  const { src, alt } = handCaption(text, heads);
  return {
    question: 'Which head fits the caption?', image: { src, alt },
    options: ['A', 'B', 'C'].map((letter, i) => ({ text: letter, correct: i === right })), optionWhy: why, sounds: [sound(key)],
  };
}
const people = ['Olena’s father', 'Olena’s brother', 'Olena’s grandfather'];
function who(description: Key[], right: number, why: string[]) {
  return {
    question: description.map(uk).join(' '),
    options: people.map((text, i) => ({ text, correct: i === right })), optionWhy: why, sounds: description.map(sound),
  };
}
const drawn = (scene: { svg: string; width: number; height: number; alt: string }) => ({
  alt: scene.alt,
  src: 'data:image/svg+xml,' + encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" width="${scene.width}" height="${scene.height}" viewBox="0 0 ${scene.width} ${scene.height}">${scene.svg}</svg>`),
});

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
const links = (voice: string) => new Intl.ListFormat('en-GB').format(keys.filter(key => recordings[key].voice === voice).map(key => `[${uk(key)}](${recordings[key].source})`));

export const lesson: Lesson = {
  number: 22,
  title: 'What does he look like?',
  subtitle: 'Two tall men and one paper strip',
  description: 'Pick somebody out of a group from two clues. Describe height, hair and eyes, and give the adjective the right ending.',
  sounds: Object.fromEntries(keys.map(key => [key, sound(key)])),
  cover: {
    scene: cover,
    lead: 'Two tall men in matching grey raincoats are looking over a wall. One is Olena’s father and the other is her older brother. Nina needs to tell them apart.',
    text: [
      'She has borrowed some photos from Olena, and a paper strip has slipped off one of them. It says “dad”. Before Nina gives the photos back, she wants the strip under the right man.',
      'By the end of the lesson you’ll be able to pick someone out of a group using two clues, one about height and one about hair. You’ll also be able to give both clues yourself. Have a pen and paper ready.',
    ],
  },
  parts: [
    { id: 'cards', title: 'The people who aren’t there', blocks: [
      { p: 'Olena took these photos herself on a wet walk round Lutsk Castle, in the north-west of Ukraine. That’s why she isn’t in any of them. Her younger brother Marko and their cousins Anna and Denys stayed at home in the dry.' },
      { p: 'She has made a card for each of the four, with a name and an age.' },
      { scene: ageCards },
      { exercise: {
        kind: 'match', name: 'Four ages', instruction: 'Use the cards above to match each age to a name. Say each number aloud.',
        pairs: [
          { left: uk('visimnadtsiat'), right: 'Olena', why: 'Olena’s card says 18.' },
          { left: uk('odynadtsiat'), right: 'Marko', why: 'Marko’s card says 11.' },
          { left: uk('piatnadtsiat'), right: 'Denys', why: 'Denys’s card says 15.' },
          { left: uk('dvanadtsiat'), right: 'Anna', why: 'Anna’s card says 12.' },
        ],
        sounds: urls('odynadtsiat', 'dvanadtsiat', 'piatnadtsiat', 'visimnadtsiat'),
      } },
    ] },
    { id: 'main-text', title: 'Which one is Dad?', blocks: [
      { scene: photo(false) },
      { p: 'Mariia, Ostap and Iryna have spotted the camera. The two men at the back haven’t. They bought matching raincoats in the same sale, so you can’t tell them apart by their clothes. The loose strip says {tato} (“dad”).' },
      { table: [['Nina', '{ask-dad}', 'Where’s your dad?'], ['Olena', '{clue-dad}', 'He’s tall. His hair is black.']] },
      { p: 'Which man would you choose? Both are tall, so look at their hair. The rain makes it hard for Nina to see the difference. She points to the man on the left.' },
      { table: [
        ['Nina', '{is-dad}', 'Is this your dad?'],
        ['Olena', '{its-andrii}', 'No, this is my brother Andrii. His hair is short. His eyes are light.'],
        ['Nina', '{and-dad}', 'And is this Dad?'], ['Olena', '{yes}', 'Yes!'],
      ] },
      { p: 'How does Olena know about the eyes? She’s already looking at the next photo.' },
      { scene: photo(true) },
      { p: 'Now the men have turned round. Andrii is on the left. Bohdan, Olena’s father, is on the right. Cover Olena’s lines and give Nina both clues about Bohdan.' },
    ] },
    { id: 'endings', title: 'One clue for two men', blocks: [
      { p: '{he-tall} “He’s tall.” You can say that about either man. {his-short} “His hair is short.” That’s true of both as well. {his-black} “His hair is black.” Now only Bohdan is left, because Andrii’s hair is dark brown.' },
      { p: 'Andrii’s wife Iryna is on the right of the photo, and she’s nearly as tall as the men. {she-tall} “She’s tall.” Her hair comes down past her shoulders. {her-long} “Her hair is long.”' },
      { p: 'Did you hear the ending of the word for “tall” change when we described Iryna? Words like “tall” and “black” are adjectives. In Ukrainian, the ending of an adjective depends on the noun or pronoun it describes. In the table, the line stands for the part of the word that stays the same.' },
      { head: ['Describing', 'Ending', 'Example'], table: [
        ['masculine', '**__ий**', '{he-tall}'], ['feminine', '**__а**', '{she-tall}'], ['neuter', '**__е**', '{his-black}'],
      ] },
      { p: 'Why is the ending neuter when we’re talking about Bohdan? The adjective describes his hair. The noun {volossia} (“hair”) is singular and neuter. Whether you say **його́** (“his”) or **її́** (“her”), the adjective still ends in **е**.' },
      { p: 'Only Ostap, Olena’s grandfather, has a beard in this photo. {his-beard-long} “His beard is long.” What gender is the noun {boroda} (“beard”)? The **а** at the end of **до́вга** tells you it’s feminine.' },
      { exercise: {
        kind: 'quiz', name: 'The person in the ring', instruction: 'Look at the ring in each picture and choose the only line that fits. Then say it aloud.',
        questions: [
          caption(pair('right'), 'the man', [
            ['his-black', 'That’s Olena’s father. His hair is black.'], ['his-beard-long', 'Olena’s father has a moustache but no beard.'], ['she-tall', 'This line is about a woman. The ring is round a man.'],
          ]),
          caption(pair('left'), 'the man', [
            ['eyes-light', 'That’s Olena’s brother. His eyes are light.'], ['his-black', 'This man’s hair is dark brown. The black hair is his father’s.'], ['hair-long', 'His hair is cropped short.'],
          ]),
          caption(drawn(photo(true, true)), 'the woman', [
            ['she-tall', 'That’s Iryna. She’s nearly as tall as the two men.'], ['he-tall', 'This line is about a man. The ring is round a woman.'], ['hair-short', 'Her hair comes down past her shoulders.'],
          ]),
        ],
      } },
      { heading: 'A tall man at a low entrance' },
      { p: 'Look at the two entrances. The word **вхід** (“entrance”) is masculine, so the adjectives take the same endings as they do for a man. Andrii can walk through the first entrance with his umbrella up. At the second he has to duck.' },
      { pictures: [{ ...doorway(false), caption: '{gate} “The entrance is high.”' }, { ...doorway(true), caption: '{low-gate} “The entrance is low.”' }] },
      { p: 'Use {vysokyi} for both a tall man and a high entrance. The opposite of “high” is **низьки́й** (“low”). Keep it for things. Using it to describe a person’s height can sound insulting. For a man, you can say {not-tall} “He isn’t tall.”' },
    ] },
    { id: 'details', title: 'Up close', blocks: [
      { scene: scene('magnifying-glass') },
      { p: 'Take a closer look at Ostap’s face. Compare the picture of one eye with the picture of both eyes.' },
      { words: (['volossia', 'oblychchia', 'oko', 'ochi', 'boroda'] as const).map((key, i) => ({
        ...cards(key)[0], image: close((['hair', 'face', 'eye', 'eyes', 'beard'] as const)[i]) })) },
      { p: 'The plural {ochi} (“eyes”) is irregular. The **к** in {oko} changes to **ч**. Listen for the ending **і** on the adjective in both examples. {eyes-light} “The eyes are light.” {eyes-dark} “The eyes are dark.” Learn each pair of words together.' },
      { p: 'Here are five details from other photos in the album. Each belongs to a different person.' },
      { scene: five },
      { exercise: {
        kind: 'match', name: 'Five details', instruction: 'Match each word to the number of the picture that shows it clearly.',
        pairs: [
          { left: uk('oko'), right: 'Picture 4', why: 'Picture 4 shows one eye.' }, { left: uk('boroda'), right: 'Picture 3', why: 'In picture 3 only the beard is clear.' },
          { left: uk('volossia'), right: 'Picture 2', why: 'In picture 2 the hair is clear and the face is pale.' }, { left: uk('oblychchia'), right: 'Picture 5', why: 'In picture 5 the whole face is clear.' },
          { left: uk('ochi'), right: 'Picture 1', why: 'Picture 1 shows both eyes.' },
        ],
        sounds: urls('oko', 'boroda', 'volossia', 'oblychchia', 'ochi'),
      } },
      { heading: 'Dark, fair, long, short' },
      { p: 'A hairdresser would show you samples like these. The first three differ in shade.' },
      { words: [
        { ...cards('chornyi')[0], image: lock('black') }, { ...cards('temnyi')[0], image: lock('dark') }, { ...cards('svitlyi')[0], image: lock('fair') },
      ] },
      { p: 'These two are the same shade, but they differ in length.' },
      { words: [
        { ...cards('dovhyi')[0], image: lock('dark') }, { ...cards('korotkyi')[0], image: lock('dark', false) },
      ] },
      { p: 'Black hair is dark too, but **те́мне** usually suggests brown hair. For hair, **сві́тле** means “fair”. For eyes, **сві́тлі** means “light”. Light eyes can be blue, grey or green.' },
      { p: 'When these adjectives describe {volossia}, they all end in **е**.' },
      { list: cards('hair-dark', 'hair-fair', 'hair-long', 'hair-short') },
      { exercise: {
        kind: 'quiz', name: 'The right ending', instruction: 'Decide what the adjective describes and complete the line. Then read the whole line aloud.',
        questions: [
          ending('Він ___.', [['висо́кий', '“He” is masculine, so you need __ий.'], ['висо́ка', 'This form is feminine.']], 'he-tall'),
          ending('Вона́ ___.', [['висо́ка', '“She” is feminine, so you need __а.'], ['висо́кий', 'This form is masculine.']], 'she-tall'),
          ending('Його́ воло́сся ___.', [['чо́рне', 'The word for hair is neuter, so you need __е.'], ['чо́рний', 'He’s a man, but the word describes his hair.'], ['чо́рна', 'This form would fit a feminine noun, such as the word for beard.']], 'his-black'),
          ending('Його́ борода́ ___.', [['до́вга', 'The word for beard is feminine, so you need __а.'], ['до́вгий', 'He’s a man, but the word describes his beard.'], ['до́вге', 'This form would fit a neuter noun, such as the word for hair.']], 'his-beard-long'),
        ],
      } },
    ] },
    { id: 'hand', title: 'Two captions by hand', blocks: [
      { p: 'Read the two captions in italics, *волосся довге* and *борода довга*. Then listen. {hair-long} {beard-long} The **д** has a tail like *g*, and the **г** looks a little like a backwards *s*. Look at how the letters join in the handwritten captions below.' },
      { scene: joined('волосся довге') },
      { scene: joined('борода довга') },
      { p: 'Copy each caption by hand. Cover both examples and write them again from memory. Check the last letter of each adjective. It should be **е** for hair and **а** for a beard.' },
      { exercise: {
        kind: 'quiz', name: 'Three heads from behind', instruction: 'Read the handwritten caption and choose the head it describes.',
        questions: [
          byHand('волосся довге', 'hair-long', [['crop', hair.dark], ['crop', hair.fair], ['long', hair.dark]], 2, ['A has short hair.', 'B has short hair.', 'Only C has long hair.']),
          byHand('волосся світле', 'hair-fair', [['long', hair.dark], ['crop', hair.fair], ['crop', hair.dark]], 1, ['A has dark hair.', 'Only B has fair hair.', 'C has dark hair.']),
          byHand('волосся коротке', 'hair-short', [['crop', hair.fair], ['long', hair.dark], ['long', hair.fair]], 0, ['Only A has short hair.', 'B has long hair.', 'C has long hair.']),
          byHand('волосся темне', 'hair-dark', [['long', hair.fair], ['crop', hair.fair], ['long', hair.dark]], 2, ['A has fair hair.', 'B has fair hair.', 'Only C has dark hair.']),
        ],
      } },
    ] },
    { id: 'older', title: 'A black beard', blocks: [
      { p: 'Nina turns the photo over. An older one is stuck to the back.' },
      { scene: older },
      { p: 'Who’s the {khlopchyk} (“little boy”) in green? It’s Andrii, about twenty years ago. {little} “He’s little.” The man beside him is Ostap, long before his beard turned grey. {his-beard-black} “His beard is black.”' },
      { p: 'Andrii has a daughter of his own now. Sofiia is three. Here she is beside Marko, her father’s younger brother.' },
      { words: [{ ...cards('khlopchyk')[0], image: twoChildren.boy }, { ...cards('divchynka')[0], image: twoChildren.girl }] },
      { p: 'Denys is a {rodych} (“relative”) of both Marko and Sofiia. Olena could introduce him by saying {relative} “This is my relative.” She can be more specific about how he’s related to her. He’s her {cousin} (“male cousin”).' },
      { p: 'Who in the family has fair hair? You know about Iryna. And Marko’s hair? {also-fair} “It’s also fair.” Here {vono} (“it”) stands for the hair, so the adjective ends in **е** again.' },
      { scene: fair },
      { heading: 'The family on the cover' },
      { scene: scene('family-photo') },
      { p: 'The family on the cover of Olena’s album isn’t hers. In 1941 Panas Yarmolenko painted Pavlo Petrenko with his wife Yakylyna and their two children in the village of Mala Karatul, south-east of Kyiv. Our drawing of them has new faces. The father is behind a table, so nobody can judge his height. Which other clue about Bohdan fits him? {his-black}' },
      { heading: 'Six numbers' },
      { p: 'Every photo has a number on the back. Olena would like copies of six of them, and she reads the numbers out to Nina.' },
      { exercise: {
        kind: 'quiz', name: 'The number on the back', instruction: 'Listen and choose the number you hear.',
        questions: [hear(13, 1, 12, 30), hear(17, 2, 11, 16), hear(30, 3, 12, 13), hear(14, 4, 13, 15), hear(19, 5, 12, 14), hear(16, 6, 17, 19)],
      } },
    ] },
    { id: 'return', title: 'The strip goes back', blocks: [
      { p: 'Nina wants to be sure this time. Olena covers the names and gives her one description after another.' },
      { exercise: {
        kind: 'quiz', name: 'Who is it?', instruction: 'Choose the man who fits each description. When you’ve finished, describe one of the three men aloud from memory.',
        questions: [
          who(['his-beard-long'], 2, ['Bohdan has a moustache but no beard.', 'Andrii has no beard.', 'Ostap is the one with the long beard.']),
          who(['he-tall', 'his-short', 'eyes-light'], 1, ['Bohdan is tall and his hair is short too, but his eyes are dark.', 'Andrii is tall, with short hair and light eyes.', 'Ostap’s eyes are dark, and he isn’t as tall as the other two.']),
          who(['clue-dad'], 0, ['Bohdan is tall and his hair is black.', 'Andrii is tall too, but his hair is dark brown.', 'Ostap’s hair is grey.']),
        ],
      } },
      { scene: restored },
      { p: 'The strip is back where it belongs. Now it’s your turn to give the clues.' },
      { heading: 'Two clues are enough' },
      { p: 'With a partner, choose someone in the photo without saying who it is. Give one clue about height and one about hair. Ask your partner to point to the person you mean. If the clues fit more than one person, give another clue. Then swap roles.' },
      { p: 'On your own, cover the next line. Describe Iryna aloud in two short sentences, one about her height and one about her hair. Then uncover the line and compare your answer.' },
      { p: '{she-tall} {her-long}' },
      { p: 'For more practice, describe someone you know. Are they tall? Is their hair long or short, dark or fair?' },
      { heading: 'A face in your purse' },
      { p: 'Nina pays for the copies with a 200-hryvnia note. On the front is the {oblychchia} (“face”) of the poet Lesia Ukrainka. On the back is the entrance tower of [Lutsk Castle](https://bank.gov.ua/ua/uah/obig-banknote/200_2019), where Olena took her photos.' },
      { p: 'The historian Mykhailo Hrushevsky is on the [50-hryvnia note](https://bank.gov.ua/ua/uah/obig-banknote/50_2019). Which of the lines about Ostap would suit him too? {his-beard-long}' },
      { p: 'The adjective **краси́вий** (“beautiful”) can describe a man or a woman. Who you find beautiful is a matter of taste. In English we often say “handsome” for a man. Think of a favourite actor. You might say {he-handsome} “He’s handsome.” For an actress, you might say {she-beautiful} “She’s beautiful.” Notice how the ending changes, just as it did in **висо́ка**.' },
    ] },
    { id: 'words', title: 'Words for a description', blocks: [
      { heading: 'To use' },
      { list: cards('volossia', 'oko', 'ochi', 'vysokyi', 'dovhyi', 'korotkyi', 'chornyi', 'temnyi', 'svitlyi') },
      { p: '**Низьки́й** (“low”) is the opposite of “high”, and {korotkyi} is the opposite of “long”. To say that a man isn’t tall, use {not-tall} “He isn’t tall.”' },
      { heading: 'To recognise' },
      { list: cards('oblychchia', 'boroda') },
      { p: '**Краси́вий** (“beautiful”) can describe men, women and things. Change the ending to match the noun.' },
      { heading: 'From earlier lessons' },
      { list: cards('tato', 'yoho', 'vono', 'malenkyi', 'takozh', 'rodych', 'cousin', 'khlopchyk', 'divchynka') },
      { exercise: {
        kind: 'sort', name: 'Height, length or shade?', instruction: 'Put each adjective in the group it belongs to. The two entrances may help with height.',
        groups: {
          Height: [{ text: uk('vysokyi'), why: 'This word is for a tall man or a high entrance.' }, { text: low, why: 'The second entrance was low.' }],
          Length: [{ text: uk('dovhyi'), why: 'This word means “long”, like Iryna’s hair.' }, { text: uk('korotkyi'), why: 'This word means “short” in length, like Andrii’s hair.' }],
          Shade: [{ text: uk('temnyi'), why: 'This word means “dark”.' }, { text: uk('svitlyi'), why: 'This word means “light” or “fair”.' }, { text: uk('chornyi'), why: 'This word means “black”.' }],
        },
        sounds: urls('vysokyi', 'dovhyi', 'korotkyi', 'temnyi', 'svitlyi', 'chornyi'),
      } },
      { p: 'One person in the photo hasn’t had much attention yet. Mariia is at the edge, smiling in the rain. You can see what she looks like. But what is she like? Nina asks that in lesson 23.' },
    ] },
  ],
  credits: {
    title: 'Voices and pictures',
    text: [
      `Anna Ohoiko of [Ukrainian Lessons](${anna}) reads the [numbers](${anna}ph-numbers/), the words for [hair, face and eyes](${anna}ph-health/), the [words about children](${anna}ph-children/), [dad](${anna}vocabulary-family/) and the [essential words](${anna}ph-essential/).`,
      `Halia Raptova reads ${links('halia')}. Nicolas Vion recorded her for the Shtooka Project ([CC BY 3.0 US](https://creativecommons.org/licenses/by/3.0/us/)). The recordings from Wikimedia Commons and Ukrainian Lessons were trimmed and their volume adjusted.`,
      `Some of the sentences are read by two computer-made voices from [Google Gemini](${gemini}), called Leda and Zephyr.`,
      `The album cover is based on [a painting](https://honchar.org.ua/collections/detail/1180) by Panas Yarmolenko in the Ivan Honchar Museum in Kyiv. The flower under the lens comes from [a towel](https://museum.mincult.gov.ua/collections/rushnyk-tkanyy-krolevetskyy-136419) woven by Valentyna Hetsevych in Krolevets.`,
      'Learn Ukrainian drew the pictures and the handwriting. The wall and the two entrances are imagined and don’t copy Lutsk Castle. Our drawings are [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).',
    ],
  },
};
