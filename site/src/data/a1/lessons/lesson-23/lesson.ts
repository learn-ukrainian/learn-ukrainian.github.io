import { HANDWRITING_HEIGHT, HANDWRITING_SLANT, layoutHandwriting } from '../../../../components/letterStrokes';
import type { ItemSound } from '../../../../components/SayWord';
import { scene } from '../../../../trail-post/art/scenes';
import type { Lesson } from '../../../../trail-post/lesson/lesson';
import { book, cat, close, comment, cover, denysHead, doorway, head, marko, sharing, three, university, waiting, young } from './pictures';

const anna = 'https://www.ukrainianlessons.com/';
const commons = 'https://commons.wikimedia.org/wiki/File:';
const gemini = 'https://ai.google.dev/gemini-api/docs/speech-generation';
const bare = (text: string) => text.replaceAll('\u0301', '');
const ohoiko = (uk: string, en: string, page = 'ph-essential') => ({ uk, en, voice: 'anna', source: anna + page + '/' });
const shtooka = (uk: string, en: string) => ({ uk, en, voice: 'halia', source: `${commons}Uk-${bare(uk)}.ogg` });
const line = (voice: string) => (uk: string, en: string) => ({ uk, en, voice: `computer-${voice}`, source: gemini });
const olena = line('Leda');
const nina = line('Zephyr');
const dad = line('Puck');
const story = line('Leda');

export const recordings = {
  'ask-mum': nina('Це твоя́ ма́ма?', 'Is this your mum?'),
  'is-mariia': olena('Так, це Марі́я.', 'Yes, this is Mariia.'),
  'ask-serious': nina('Яка́ вона́? Серйо́зна?', 'What is she like? Serious?'),
  'mum-like': olena('Вона́ весе́ла й ду́же до́бра.', 'She’s cheerful and very kind.'),
  'ask-dad': nina('А твій та́то?', 'And your dad?'),
  'dad-like': olena('Він ду́же спокі́йний.', 'He’s very calm.'),
  'ask-she': nina('А твоя́ ма́ма? Яка́ вона́?', 'And your mum? What is she like?'),
  'ask-he': nina('А твій та́то? Яки́й він?', 'And your dad? What is he like?'),
  'ask-denys': nina('А Дени́с? Яки́й він?', 'And Denys? What is he like?'),

  'she-kind': olena('Вона́ до́бра.', 'She’s kind.'),
  'very-kind': olena('Ду́же до́бра.', 'Very kind.'),
  'she-very-kind': olena('Вона́ ду́же до́бра.', 'She’s very kind.'),
  'he-calm': olena('Він спокі́йний.', 'He’s calm.'),
  'he-clever': olena('Він розу́мний.', 'He’s clever.'),
  'he-very-clever': olena('Він ду́же розу́мний.', 'He’s very clever.'),
  'he-cheerful': olena('Він весе́лий.', 'He’s cheerful.'),
  'she-cheerful': olena('Вона́ весе́ла.', 'She’s cheerful.'),
  'he-sad': olena('Він сумни́й.', 'He’s sad.'),
  'he-young': olena('Він молоди́й.', 'He’s young.'),
  'he-old': olena('Він стари́й.', 'He’s old.'),
  'he-serious': olena('Він серйо́зний.', 'He’s serious.'),
  'she-serious': story('Вона́ серйо́зна.', 'She’s serious.'),
  'good-person': olena('Він до́бра люди́на.', 'He’s a kind person.'),
  parents: olena('Мої́ батьки́ — до́брі лю́ди.', 'My parents are kind people.'),
  interesting: olena('Вона́ ціка́ва люди́на.', 'She’s an interesting person.'),
  'very-interesting': olena('Вона́ ду́же ціка́ва люди́на.', 'She’s a very interesting person.'),
  'he-handsome': nina('Він краси́вий.', 'He’s handsome.'),
  'my-mother': olena('Це моя́ ма́ти.', 'This is my mother.'),
  'she-forty': olena('Їй со́рок ро́ків.', 'She’s forty.'),
  'big-university': story('Вели́кий університе́т', 'a big university'),
  'nice-day': story('Га́рний день', 'a nice day'),
  'kind-person': story('до́бра люди́на', 'a kind person'),
  'lazy-cat': story('ліни́вий кіт', 'a lazy cat'),
  'active-cat': story('акти́вний кіт', 'an active cat'),
  'calm-character': story('спокі́йний хара́ктер', 'a calm character'),
  'from-canada': nina('Я Ні́на. Я з Кана́ди.', 'I’m Nina. I’m from Canada.'),
  welcome: dad('Ду́же приє́мно! Я ду́же ра́дий!', 'Pleased to meet you! I’m very glad!'),

  veselyi: shtooka('весе́лий', 'cheerful'),
  rozumnyi: shtooka('розу́мний', 'clever'),
  spokiinyi: ohoiko('спокі́йний', 'calm', 'ph-feelings'),
  serioznyi: shtooka('серйо́зний', 'serious'),
  tsikavyi: shtooka('ціка́вий', 'interesting'),
  liudy: shtooka('лю́ди', 'people'),
  molodyi: ohoiko('молоди́й', 'young'),
  staryi: ohoiko('стари́й', 'old'),
  kharakter: shtooka('хара́ктер', 'character'),
  dobryi: shtooka('до́брий', 'kind'),
  duzhe: ohoiko('ду́же', 'very'),
  radyi: ohoiko('ра́дий', 'glad', 'ph-feelings'),
  velykyi: ohoiko('вели́кий', 'big'),
  maty: ohoiko('ма́ти', 'mother'),
  sorok: ohoiko('со́рок', 'forty', 'ph-numbers'),
  volossia: ohoiko('воло́сся', 'hair', 'ph-health'),
  oblychchia: ohoiko('обли́ччя', 'face', 'ph-health'),
  oko: shtooka('о́ко', 'eye'),
  boroda: shtooka('борода́', 'beard'),
  vysokyi: shtooka('висо́кий', 'high'),
  dovhyi: shtooka('до́вгий', 'long'),
  korotkyi: shtooka('коро́ткий', 'short'),
  chornyi: ohoiko('чо́рний', 'black'),
  temnyi: shtooka('те́мний', 'dark'),
  svitlyi: shtooka('сві́тлий', 'light'),
};
/** This word has no good recording. The reason is in voices.tsv. */
const low = 'низьки́й';
type Key = keyof typeof recordings;
const keys = Object.keys(recordings) as Key[];
const uk = (key: Key) => recordings[key].uk;
// Anna Ohoiko's “very” is the file of lesson 5.
const sound = (key: Key): ItemSound => ({ text: uk(key), url: `/audio/a1/lesson-${key === 'duzhe' ? '05' : '23'}/${key}.mp3` });
const cards = (...items: Key[]) => items.map(key => ({ ...sound(key), en: recordings[key].en }));
const urls = (...items: Key[]) => Object.fromEntries(items.map(key => [uk(key), sound(key).url]));
const quoted = (key: Key) => `{${key}} “${recordings[key].en}”`;

/** The first option is the right one. The whole line plays only after the choice. */
function ask(question: string, reply: Key, options: [text: string, why: string][], image?: { src: string; alt: string }) {
  return {
    question, options: options.map(([text], i) => ({ text, correct: !i })), optionWhy: options.map(([, why]) => why),
    sounds: [sound(reply)], ...(image && { image }),
  };
}
const seven: [Key | 'low', string, string][] = [
  ['dovhyi', 'long, like Ostap’s beard', 'Ostap’s beard is long.'],
  ['chornyi', 'black, like Bohdan’s hair', 'Bohdan’s hair is black.'],
  ['vysokyi', 'high, like the gateway', 'The gateway is far higher than Andrii.'],
  ['svitlyi', 'light, like Marko’s hair', 'Marko’s hair is light.'],
  ['korotkyi', 'short, like Andrii’s hair', 'Andrii’s hair is short.'],
  ['low', 'low, like the side door', 'The side door only comes up to Andrii’s shoulders.'],
  ['temnyi', 'dark, like Bohdan’s eyes', 'Bohdan’s eyes are dark.'],
];
const anagram = (key: Key, scrambled: string) => ({
  scrambled, answer: bare(uk(key)), hint: recordings[key].en, explanation: `${uk(key)} means “${recordings[key].en}”.`, sound: sound(key),
});
const talk: [string, Key][] = [
  ['Nina', 'ask-she'], ['Olena', 'mum-like'], ['Nina', 'ask-he'], ['Olena', 'dad-like'], ['Nina', 'ask-denys'], ['Olena', 'he-serious'],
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
const links = (voice: string) => new Intl.ListFormat('en-GB').format(keys.filter(key => recordings[key].voice === voice).map(key => `[${uk(key)}](${recordings[key].source})`));

export const lesson: Lesson = {
  number: 23,
  title: 'What is she like?',
  subtitle: 'Two photos and one umbrella',
  description: 'Ask what somebody is like. Set two people side by side and say which quality stands out.',
  sounds: Object.fromEntries(keys.map(key => [key, sound(key)])),
  cover: {
    scene: cover,
    lead: 'A woman waits in the rain and doesn’t smile. In the next photo she’s holding her umbrella over a stranger. So what is she like?',
    text: [
      'On Sunday Nina is going to tea with Olena’s parents. From the album she knows what they look like. Now she wants to know what they’re like.',
      'By the end you’ll be able to ask that question about anybody, answer it with a word or two and say what stands out most. You’ll need a pen and a sheet of paper.',
    ],
  },
  parts: [
    { id: 'captions', title: 'What a photo can tell you', blocks: [
      { p: 'The names are back under Olena’s family photos. Nina has written small captions too, for everything she could see. Four of them are about a person’s head and face.' },
      { words: (['volossia', 'oko', 'oblychchia', 'boroda'] as const).map((key, i) => ({
        ...cards(key)[0], image: close((['hair', 'eye', 'face', 'beard'] as const)[i]) })) },
      { p: 'Seven more captions have slipped back into the envelope. One describes the gateway and another the side door.' },
      { pictures: [{ ...doorway(false), caption: 'The gateway' }, { ...doorway(true), caption: 'The side door' }] },
      { exercise: {
        kind: 'match', name: 'Seven captions', instruction: 'Match each word from lesson 22 to what Nina saw.',
        pairs: seven.map(([key, right, why]) => ({ left: key === 'low' ? low : uk(key), right, why })),
        sounds: urls('dovhyi', 'chornyi', 'vysokyi', 'svitlyi', 'korotkyi', 'temnyi'),
      } },
      { p: `Every caption can be checked in a photo. An opinion is different. Andrii’s wife Iryna says ${quoted('he-handsome')} His brother Marko might not agree. And no camera can show straight away what a person is like. For that, Nina has to ask.` },
    ] },
    { id: 'main-text', title: 'Two photos, one umbrella', blocks: [
      { scene: waiting },
      { p: 'Here’s another photo from that wet walk in Lutsk. Olena’s mother is smiling in all the other photos Nina has seen. This woman isn’t, so Nina wants to be sure.' },
      { table: [
        ['Nina', '{ask-mum}', 'Is this your mum?'], ['Olena', '{is-mariia}', 'Yes, this is Mariia.'], ['Nina', '{ask-serious}', 'What is she like? Serious?'],
      ] },
      { p: 'Does she look serious to you? Olena doesn’t say yes or no. She just shows Nina the next photo.' },
      { scene: sharing },
      { p: 'The young man was a complete stranger. He had only a folder to keep the rain off, so Mariia walked over and held her umbrella above him. Now her own hair is getting wet, and she’s laughing about it.' },
      { table: [
        ['Olena', '{mum-like}', 'She’s cheerful and very kind.'], ['Nina', '{ask-dad}', 'And your dad?'], ['Olena', '{dad-like}', 'He’s very calm.'],
      ] },
      { p: 'Mariia looked serious in the first photo. Olena knows what her mother is like most days. Which of her two words did she emphasise?' },
      { scene: scene('birds-under-umbrella') },
      { p: 'It was “kind”. Olena keeps this print of two birds next to the photo, and now Nina knows why.' },
    ] },
    { id: 'pattern', title: 'Kind or very kind?', blocks: [
      { p: `After the second photo you could answer Nina’s question yourself. ${quoted('she-kind')} And if she asks what stands out most, Olena’s answer is ${quoted('very-kind')}` },
      { p: 'You already know the adjective {dobryi} from the greeting **До́брий день**. Here it describes Mariia and means “kind”.' },
      { p: 'The word {duzhe} means “very”. It never changes and comes just before the adjective it strengthens. In Olena’s reply, “very” goes with “kind” alone. {mum-like}' },
      { p: 'Bohdan is Olena’s father. Once, the whole family missed the last bus. He looked at the empty road, unpacked the sandwiches and asked who was hungry. Olena’s brother Andrii is the one they all ring when a computer stops working.' },
      { p: 'Here are two ways to describe each of them. Which sentence in each pair is stronger?' },
      { list: cards('she-kind', 'she-very-kind', 'he-calm', 'dad-like', 'he-clever', 'he-very-clever') },
      { p: `It’s always the second one, and “very” looks the same each time. The adjective has the ending you know from lesson 22. ${quoted('he-cheerful')} ${quoted('she-cheerful')}` },
      { p: 'In **весе́ла й ду́же до́бра** the short word **й** means “and”. It’s another form of **і**, and you’ll often meet it after a vowel.' },
      { exercise: {
        kind: 'quiz', name: 'Just the right strength', instruction: 'Cover the three pairs of sentences. Choose the sentence that matches the English exactly and say it aloud.',
        questions: [
          ask('Olena’s mother is very kind.', 'she-very-kind', [
            [uk('she-very-kind'), 'This line has “very” before “kind”.'], [uk('she-kind'), 'This says that she’s kind. The word for “very” is missing.'], ['Вона́ ду́же весе́ла.', 'This says that she’s very cheerful.'],
          ]),
          ask('Olena’s father is calm. She doesn’t want to add anything to that.', 'he-calm', [
            [uk('he-calm'), 'This is the plain line, without “very”.'], [uk('dad-like'), 'This says that he’s very calm. That’s more than she wants to say here.'], [uk('he-cheerful'), 'This says that he’s cheerful.'],
          ]),
          ask('Andrii is very clever.', 'he-very-clever', [
            [uk('he-very-clever'), 'This line has “very” before “clever”.'], [uk('he-clever'), 'This says that he’s clever. The word for “very” is missing.'], ['Він ду́же до́брий.', 'This says that he’s very kind.'],
          ]),
        ],
      } },
      { heading: 'A kind person' },
      { p: `Olena’s grandfather Ostap mends bicycles for half the street and won’t take any money. ${quoted('good-person')} Why does the adjective end in **а** when Ostap is a man? It agrees with **люди́на** (“person”). This noun is feminine even when you’re talking about a man. The noun {boroda} (“beard”) is feminine too.` },
      { p: `For more than one person, you say {liudy} (“people”). ${quoted('parents')} Here the adjective ends in **і** because it describes more than one person. The dash comes where we say “are” in English.` },
    ] },
    { id: 'moods', title: 'One person, two photos', blocks: [
      { p: 'Olena’s younger brother Marko took his new kite to the park. These two photos are ten minutes apart.' },
      { pictures: [{ ...marko('sad'), caption: quoted('he-sad') }, { ...marko('glad'), caption: quoted('he-cheerful') }] },
      { p: '“Cheerful” describes how Marko feels now and what Mariia is like most days. Ukrainian uses the same word for both, just as English does.' },
      { scene: young },
      { p: `This photo of Ostap with his first bicycle is more than fifty years old. ${quoted('he-young')} Today his beard is grey. ${quoted('he-old')} That’s fine as a caption in a family album. Calling someone old to their face sounds just as blunt as it does in English.` },
      { words: [{ ...cards('he-old')[0], image: head('Ostap') }] },
      { exercise: {
        kind: 'sort', name: 'Mood or age?', instruction: 'Put the four captions into two pairs of opposites. The photos of Marko and Ostap can help you.',
        groups: {
          Mood: [{ text: uk('he-cheerful'), why: 'This says “He’s cheerful”, like Marko with his kite in the sky.' }, { text: uk('he-sad'), why: 'This says “He’s sad”, like Marko with his kite in the tree.' }],
          Age: [{ text: uk('he-young'), why: 'This says “He’s young”, like Ostap with the black beard.' }, { text: uk('he-old'), why: 'This says “He’s old”, like Ostap with the grey beard.' }],
        },
        sounds: urls('he-cheerful', 'he-sad', 'he-young', 'he-old'),
      } },
      { heading: 'Two more people' },
      { p: `Cousin Denys is fifteen. He has a straight face in every photo, and he can think for ten minutes before he moves a single chess piece. ${quoted('he-serious')} That’s what Denys is usually like.` },
      { p: `Olena’s grandmother Hanna knows a story about every house in her street. ${quoted('interesting')} Where would you put “very” to give that more weight?` },
      { words: [{ ...cards('he-serious')[0], image: denysHead }, { ...cards('very-interesting')[0], image: head('Hanna') }] },
      { p: 'It goes before **ціка́ва**, because that’s the word it strengthens.' },
      { exercise: {
        kind: 'quiz', name: 'The missing quality', instruction: 'Cover the text above. Use the English clue to choose the missing word. Then say the whole sentence aloud.',
        questions: [
          ask('Andrii, clever. **Він ду́же ___.**', 'he-very-clever', [
            ['розу́мний', 'This means “clever” and has the masculine ending.'], ['спокі́йний', 'This means “calm”.'], ['весе́лий', 'This means “cheerful”.'],
          ]),
          ask('Mariia, kind. **Вона́ ду́же ___.**', 'she-very-kind', [
            ['до́бра', 'This means “kind” and has the feminine ending.'], ['до́брий', 'This means “kind” too, but the ending is masculine.'], ['весе́ла', 'This means “cheerful”.'],
          ]),
          ask('Bohdan, calm. **Він ду́же ___.**', 'dad-like', [
            ['спокі́йний', 'This means “calm” and has the masculine ending.'], ['серйо́зний', 'This means “serious”.'], ['сумни́й', 'This means “sad”.'],
          ]),
        ],
      } },
    ] },
    { id: 'back', title: 'On the back of a photo', blocks: [
      { p: 'The umbrella photo is going into a frame, and Olena has written two lines on the back. In italics they are *вона весела* and *вона дуже добра*. Here they are in joined writing.' },
      { scene: joined('вона весела') },
      { scene: joined('вона дуже добра') },
      { p: 'For practice, copy each line once, then cover the examples and your copy. Can you write both lines from memory? The endings can help you check your work. Three different words here end in **а**, and only **ду́же** ends in **е**.' },
      { p: 'You could write the two lines on the back of a photo of a woman you like. If you haven’t got a photo, you can write about an imaginary person on a sheet of paper.' },
      { exercise: {
        kind: 'quiz', name: 'Three comments by hand', instruction: 'Read the handwritten comment and choose its meaning.',
        questions: [
          ask('What does the first comment say?', 'she-cheerful', [
            ['she’s cheerful', 'You’ve just written this line yourself.'], ['she’s kind', 'The adjective here begins with в. “Kind” begins with д.'], ['she’s serious', 'The adjective here begins with в. “Serious” begins with с.'],
          ], comment('вона весела')),
          ask('What does the second comment say?', 'she-serious', [
            ['she’s serious', 'The adjective begins with с and has й in the middle.'], ['she’s cheerful', 'The adjective here begins with с. “Cheerful” begins with в.'], ['she’s very kind', 'The word for “very” isn’t there, and “kind” begins with д.'],
          ], comment('вона серйозна')),
          ask('What does the third comment say?', 'kind-person', [
            ['a kind person', 'The adjective ends in а, because the noun for “person” is feminine.'], ['an interesting person', '“Interesting” begins with ц. This adjective begins with д.'], ['kind people', 'This noun is for one person. The word for “people” ends in и.'],
          ], comment('добра людина')),
        ],
      } },
      { heading: 'A photo with labels' },
      { scene: university },
      { p: 'There’s an older print of Mariia too. On one of her birthdays she went back to the university where she’d studied. The label on the building says {big-university} (“a big university”). The one in the sky says {nice-day} (“a nice day”).' },
      { p: `On the back Olena has written ${quoted('my-mother')} The number on the birthday card is {sorok}. On the day of this photo Olena could say ${quoted('she-forty')}` },
    ] },
    { id: 'words', title: 'The same cat twice', blocks: [
      { scene: scene('reader-and-cat') },
      { p: 'This print hangs over Hanna’s bookshelf. Hanna took both photos of her grey cat on the same afternoon. She wrote a different comment under each one.' },
      { pictures: [{ ...cat(true), caption: '{lazy-cat} “a lazy cat”' }, { ...cat(false), caption: '{active-cat} “an active cat”' }] },
      { p: 'Can both captions be right? Each photo shows just one moment. A person’s {kharakter} (“character”) is what they’re like most of the time. Marko’s sadness was a mood. It passed when his kite came down. Bohdan’s patience at the bus stop was typical of him. He has {calm-character} (“a calm character”).' },
      { heading: 'To use' },
      { list: cards('veselyi', 'he-sad', 'rozumnyi', 'spokiinyi', 'serioznyi', 'tsikavyi', 'molodyi', 'staryi', 'good-person', 'liudy') },
      { heading: 'To recognise' },
      { list: cards('kharakter', 'lazy-cat', 'active-cat') },
      { heading: 'From earlier lessons' },
      { list: cards('duzhe', 'dobryi', 'radyi', 'velykyi', 'maty', 'sorok') },
      { exercise: {
        kind: 'match', name: 'Five notes from the album', instruction: 'Cover the word lists. Match each Ukrainian note to its English meaning.',
        pairs: [
          { left: uk('active-cat'), right: 'an active cat', why: 'This is the cat with the ball of wool.' },
          { left: uk('calm-character'), right: 'a calm character', why: 'This is Bohdan at the bus stop.' },
          { left: uk('good-person'), right: 'He’s a kind person.', why: 'This is Ostap, who won’t take any money.' },
          { left: uk('interesting'), right: 'She’s an interesting person.', why: 'This is Hanna, who has a story about every house.' },
          { left: uk('lazy-cat'), right: 'a lazy cat', why: 'This is the cat on the cushion.' },
        ],
        sounds: urls('active-cat', 'calm-character', 'good-person', 'interesting', 'lazy-cat'),
      } },
      { exercise: {
        kind: 'anagram', name: 'Four words in pieces', instruction: 'Cover the word lists. Listen to each word and put its letters in order. The clue is its meaning.',
        items: [anagram('liudy', 'и д л ю'), anagram('veselyi', 'л е в и с й е'), anagram('rozumnyi', 'м р и о н з й у'), anagram('spokiinyi', 'к с й п н о и і й')],
      } },
    ] },
    { id: 'return', title: 'Before Sunday', blocks: [
      { p: 'Cousin Denys is joining Olena’s parents for tea on Sunday. Nina has three descriptions from the family, but no names to go with them.' },
      { scene: three },
      { exercise: {
        kind: 'quiz', name: 'Who will Nina meet?', instruction: 'Read each description and choose the person it fits.',
        questions: [
          ask(uk('dad-like'), 'dad-like', [
            ['Bohdan', 'Olena said that her father is very calm.'], ['Denys', 'The family’s word for Denys is “serious”.'], ['Mariia', 'The first word means “he”, so it can’t be Mariia.'],
          ]),
          ask(uk('mum-like'), 'mum-like', [
            ['Mariia', 'She shared her umbrella with a stranger and laughed about her wet hair.'], ['Bohdan', 'The first word means “she”, so it can’t be Bohdan.'], ['Denys', 'The first word means “she”, so it can’t be Denys.'],
          ]),
          ask(uk('he-serious'), 'he-serious', [
            ['Denys', 'He’s the chess player with the straight face.'], ['Bohdan', 'Olena’s word for her father was “calm”.'], ['Mariia', 'The first word means “he”, so it can’t be Mariia.'],
          ]),
        ],
      } },
      { p: 'Now it’s your turn to introduce them. Nina asks about one person after another, and you’re Olena.' },
      { exercise: {
        kind: 'talk', name: 'What are they like?', instruction: 'Cover Olena’s lines. Play one question at a time, answer aloud and play Olena’s reply to check. Then swap roles. Cover Nina’s lines and ask each question aloud before you play Olena’s answer.',
        exchanges: talk.map(([speaker, key]) => ({ speaker, text: uk(key), translationEn: recordings[key].en, audioUrl: sound(key).url })),
      } },
      { heading: 'Somebody you find interesting' },
      { p: 'Who would you call **ціка́ва люди́на** (“an interesting person”)? It can be a friend, a neighbour or somebody from a book. The line about Hanna is a good model.' },
      { p: `${quoted('very-interesting')} For a man you’d change only the first word. You can give the reason in English. With a partner, one of you describes the person and the other asks why.` },
      { heading: 'Sunday, four o’clock' },
      { p: 'The door opens, and there’s Bohdan. How calm is he now?' },
      { table: [['Nina', '{from-canada}', 'I’m Nina. I’m from Canada.'], ['Bohdan', '{welcome}', 'Pleased to meet you! I’m very glad!']] },
      { p: 'Even a calm man can be very glad. The word {radyi} (“glad”) takes “very” just like the others. A woman says **ра́да**. Later he fetches a book, and Olena picks up her camera.' },
      { scene: book },
      { p: 'What’s he doing, and what are all the others doing? Nina finds out in lesson 24.' },
    ] },
  ],
  credits: {
    title: 'Voices and pictures',
    text: [
      `Anna Ohoiko of [Ukrainian Lessons](${anna}) reads ${links('anna')}.`,
      `Halia Raptova reads ${links('halia')}. Nicolas Vion recorded her for the Shtooka Project ([CC BY 3.0 US](https://creativecommons.org/licenses/by/3.0/us/)). The recordings from Wikimedia Commons and Ukrainian Lessons were trimmed and their volume adjusted.`,
      `Some of the sentences are read by three computer-made voices from [Google Gemini](${gemini}), called Leda, Zephyr and Puck.`,
      'The birds under the umbrella follow [a Petrykivka panel](https://museum.mincult.gov.ua/en/collections/panno-buket-kvitiv-petrykivskyy-rozpys) by Liubov Davydenko. The woman with the book wears [an embroidered shirt from Berezna](https://honchar.org.ua/collections/detail/3275) in the Ivan Honchar Museum in Kyiv.',
      'Learn Ukrainian drew the pictures and the handwriting. The wall, the entrances and the university are imagined. Our drawings are [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).',
    ],
  },
};
