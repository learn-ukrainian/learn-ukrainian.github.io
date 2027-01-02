/** Private first reading lesson. Only lesson.ts is selected by the public route. */
import './a1-01.css';
import { letterGuides } from '@site/src/components/letterGuides';
import { letterImage } from '@site/src/components/letterStrokes';
import type { Lesson, LessonExercise, LessonWord } from '@site/src/trail-post/lesson/lesson';
import { prints } from '@site/src/data/a1/lessons/lesson-08/pictures';
import { say } from '@site/src/data/a1/lessons/lesson-01/lesson';
import { sign, thing } from '@site/src/data/a1/lessons/lesson-01/pictures';
import { reader } from '@site/src/data/a1/lessons/lesson-01/scenes';

const letters = ['А', 'О', 'І', 'К', 'С', 'Т'];
const rows = [['а', 'о', 'і'], ['к', 'с', 'т']];
// Only the private entry point imports these assets. Keep playable local URLs even for short clips.
const files = import.meta.glob<string>('./a1-01/*.{mp3,webp}', { eager: true, import: 'default', query: '?url&no-inline' });
function asset(name: string) {
  const url = files['./a1-01/' + name];
  if (!url) throw new Error(`Missing lesson 1 trial file: ${name}`);
  return url;
}
const clip = (name: string, text: string, en = '') => ({ text, en, url: asset(name + '.mp3') });
const scene = (name: string, alt: string) => ({
  day: { src: asset(name + '-day.webp'), alt },
  night: { src: asset(name + '-night.webp'), alt },
});
const words = {
  kit: say('kit'), tak: say('tak'), tato: say('tato'), sik: say('sik'), taksi: say('taksi'), sto: say('sto'),
  hi: say('pryvit'), thanks: { text: 'Дя́кую!', en: 'Thank you!', url: '/audio/a1/lesson-02/diakuiu.mp3' },
  kasa: clip('kasa', 'ка́са', 'ticket office'),
  caption: clip('cat-dad', 'Кіт і та́то.', 'The cat and Dad.'),
  kaAk: clip('ka-ak', 'ка, ак'), saAs: clip('sa-as', 'са, ас'), taAt: clip('ta-at', 'та, ат'),
  taTo: clip('ta-to', 'та, то'), saSi: clip('sa-si', 'са, сі'), taTi: clip('ta-ti', 'та, ті'), kiIk: clip('ki-ik', 'кі, ік'),
  greet: clip('hello-friend', 'Приві́т!'), answer: clip('hello-you', 'Приві́т!'),
  offer: clip('offer', 'Сік?'), accept: clip('accept', 'Так, дя́кую!'),
};
const { kit, tak, tato, sik, taksi, sto, hi, thanks, kasa, caption, greet, answer, offer, accept } = words;
const plain = (word: LessonWord) => word.text.replaceAll('\u0301', '');
const hear = ({ url }: LessonWord, label: string) => ({ kind: 'audio', url, label });
type Question = NonNullable<Extract<LessonExercise, { kind: 'quiz' }>['questions']>[number];
type Answer = [text: string, reason: string];

function ask(question: string, right: Answer, others: Answer[], media: Partial<Question>): Question {
  const choices = [right, ...others];
  return {
    question, options: choices.map(([text], index) => ({ text, correct: index === 0 })),
    optionWhy: choices.map(([, why]) => why), ...media,
  };
}

function note(word: LessonWord, alt: string, why: string, others: Answer[]) {
  return ask('What does the handwriting say?', [word.text, why], others, {
    image: { src: letterImage(plain(word)), alt }, sounds: [word],
  });
}

// Keep even the example joins and the explanations of mistakes inside the six letters.
const guides = letterGuides(...letters).map(guide => {
  if (guide.capital === 'А') return {
    ...guide, next: 'к', joinText: 'Follow the tail of а up to the start of к.',
    mistakeText: 'Close the oval before you come down the right side.',
  };
  if (guide.capital === 'Т') return { ...guide, mistakeText: 'Count both arches. The second one leads into the next letter.' };
  return guide;
});

export const lesson: Lesson = {
  number: 1,
  title: 'Six letters',
  subtitle: letters.join('  '),
  description: 'Read your first Ukrainian words, write a label by hand and answer a friend.',
  everyWordAloud: true,
  linesFirst: true,
  sounds: words,
  cover: {
    scene: reader,
    lead: '{kit}  A cat.',
    text: [
      'Welcome to your first Ukrainian lesson! Of the 33 letters in the Ukrainian alphabet, you need just three to read the word for “cat”.',
      'Listen to the middle of {kit}. The vowel sounds close to the *ee* in *keep*.',
    ],
  },
  parts: [
    {
      id: 'letters',
      title: 'Лі́тери · Letters',
      blocks: [
        { letters: ['К', 'І', 'Т'] },
        { p: 'Here’s the same word in capitals, **КІТ**, and in small letters, **кіт**. Only the small **і** has a dot. The **к** sounds much like the *k* in *keep* and **т** like the *t* in *cat*.' },
        { p: 'Listen to {kiIk}. In the first half, you go from the consonant straight into the vowel. In the second, you start with the vowel. Try both ways. Now say **кі** and finish with **т**. You have {kit}.' },
        { heading: 'Two more vowels' },
        { letters: ['А', 'О'] },
        { p: 'The small letters are **а** and **о**. Listen to the word for “dad”, {tato}. The same **т** comes twice, first with **а**, then with **о**. The second vowel stays clear even though the first is stronger. Try holding the final **о** steady. Can you hear the same sound from start to finish?' },
        { p: 'Join the sounds in {taTo} without a pause. Now try a different ending.' },
        { table: [['**та**', '**то**', '{tato}', 'dad'], ['**та**', '**к**', '{tak}', 'yes']] },
        { p: 'The first two letters of both words are the same. In {tak} the **к** closes the word. There’s no little vowel after it.' },
        { heading: 'One more consonant' },
        { letters: ['С', 'с'] },
        { p: 'Ukrainian **С** sounds like the *s* in *sun*. You can hear it at the start of the word for juice. Listen for **і** again.' },
        { words: [{ ...sik, mark: 'і', image: thing('juice') }, { ...kit, mark: 'і', image: thing('cat') }] },
        { p: 'The **к** has moved. It starts the word for cat and ends the word for juice.' },
        { exercise: {
          kind: 'quiz', name: 'Послу́хайте · Listen', instruction: 'Which letter do you hear in the place shown?',
          questions: [
            ask('First sound', ['с', 'The word starts with the hiss of с.'], [['к', 'The к comes at the end.'], ['т', 'Listen for the start of сік.']], { host: hear(sik, 'word 1'), sounds: [sik] }),
            ask('Last sound', ['т', 'You heard the end of кіт.'], [['к', 'That came first.'], ['і', 'The vowel comes just before the end.']], { host: hear(kit, 'word 2'), sounds: [kit] }),
            ask('Middle sound', ['а', 'It’s the same vowel you hear first in та́то.'], [['і', 'That’s the vowel in кіт.'], ['о', 'That’s the last vowel in та́то.']], { host: hear(tak, 'word 3'), sounds: [tak] }),
            ask('Last sound', ['о', 'Listen for the round vowel at the end of та́то.'], [['а', 'You heard that vowel first.'], ['т', 'There’s still a vowel after the second т.']], { host: hear(tato, 'word 4'), sounds: [tato] }),
          ],
        } },
      ],
    },
    {
      id: 'reading',
      title: 'Слова́ · Words',
      blocks: [
        { p: 'Read each pair aloud before you listen. When you change the order, which sound do you hear first?' },
        { row: [words.kaAk, words.saAs, words.taAt] },
        { p: 'Now keep the first letter and change the vowel. Listen for a change in the consonant too. Both **с** and **т** sound softer before **і**.' },
        { row: [words.saSi, words.taTi] },
        { p: 'Try the softer sound first this time. Say **ті**, then **та**. Now say **сі**, then **са**. Play the pairs again to check.' },
        { heading: 'Two signs at the station' },
        { pictures: [{ src: sign('taxi', 'ТАКСІ'), alt: 'A yellow car under the sign ТАКСІ' }] },
        { p: 'Look at the first three letters on the sign. You already know how to read **ТАК**. Add **СІ**. What do you hear?' },
        { p: '{taksi} means “taxi”. Listen to the end of {taksi} and the beginning of {sik}. You hear the same pair of sounds.' },
        { p: 'If you’re taking the train, look for the ticket window. Can you read this sign in two parts?' },
        { scene: scene('kasa', 'A passenger takes a ticket at a window with the sign КАСА.') },
        { p: 'Start with **КА** and finish with **СА**.' },
        { p: 'Check the sound of {kasa}. At a station this means “ticket office”. Look away. Which sign would you follow to buy a ticket? Which one would take you to a car?' },
        { exercise: {
          kind: 'anagram', name: 'Put the signs back together', instruction: 'Listen and choose the letters in order. The signs use capitals. Here the letters are small.',
          items: [
            { scrambled: 'а с к а', answer: kasa.text, explanation: kasa.en, sound: kasa },
            { scrambled: 'і к с а т', answer: taksi.text, explanation: taksi.en, sound: taksi },
          ],
        } },
        { heading: 'Склад · Syllable' },
        { p: 'A syllable has one vowel sound. That gives кіт one syllable. In та́то you can hear two, one for **а** and one for **о**.' },
        { exercise: {
          kind: 'syllables', name: 'One or two?', instruction: 'Say each word. How many syllables do you hear?', maxCount: 2,
          items: [sik, taksi, tato, tak, kasa, kit].map(word => ({
            word: word.text, translation: word.en, sound: word, correct: [taksi, tato, kasa].includes(word) ? 2 : 1,
          })),
        } },
        { heading: 'На́голос · Stress' },
        { p: 'Say {tato} and {taksi} together. The stronger syllable comes first in one word and last in the other. The little stroke above a vowel shows you where the stress falls.' },
        { table: [['{tato}', 'first vowel', '**а́**'], ['{taksi}', 'last vowel', '**і́**']] },
        { p: 'The taxi sign leaves the stroke off. You’ll see it in lessons and dictionaries, and rarely in a message. With just one vowel there’s no choice to make, so we write **кіт**.' },
        { exercise: { kind: 'stress', name: 'Where does the stress fall?', instruction: 'Listen and choose the stronger vowel.', sounds: [taksi, kasa, tato] } },
      ],
    },
    {
      id: 'hand',
      title: 'Напиші́ть · Write',
      blocks: [
        { p: 'Try all six small letters in ordinary print and in italics. Which one changes the most?' },
        { table: [['**а о і к с т**', '*а о і к с т*'], ['**та́то**', '*та́то*'], ['**так**', '*так*']] },
        { p: 'An italic **т** can look like an English *m*. The same two arches turn up in handwriting. In the word for dad, look for them twice.' },
        { byHand: ['т', 'та', 'то'].map(letter => ({ letter, image: letterImage(letter) })) },
        { p: 'You can write on paper or on the lines below. Notice how much three of these letters have in common. The oval of **о** opens on the right in **с**. In **а** it closes again and gets a downstroke.' },
        { p: 'Watch how the pen moves from one letter to the next. The red ring marks the join.' },
        { guide: { letters: guides, words: ['так', 'кіт', 'сік'] } },
        { exercise: {
          kind: 'handwriting', guided: true, name: 'From a letter to a word',
          instruction: 'Trace each pair. Write the last word on the empty line, then compare. Check the height of the letters and the dot over і.',
          lines: ['О о', 'С с', 'А а', 'І і', 'К к', 'Т т', 'тато', 'так', 'кіт', 'сік'], copy: 'сік', sounds: [tato, tak, kit, sik],
        } },
        { exercise: {
          kind: 'quiz', name: 'Прочита́йте · Read', instruction: 'Match each handwritten word to the print.',
          questions: [
            note(sik, 'Three joined letters. The first is a curve open on the right.', 'The open curve is с. Look for the dot next to it.', [
              ['кіт', 'That would have two arches at the end.'], ['так', 'The middle letter here has a dot.'],
            ]),
            note(tak, 'Three joined letters with two arches at the start.', 'The arches are т. The oval with a downstroke is а.', [
              ['сік', 'That would have a dot in the middle.'], ['кіт', 'The arches of т are at the beginning here.'],
            ]),
            note(kit, 'Three joined letters with a dot in the middle and two arches at the end.', 'The word ends in т.', [
              ['сік', 'Look at the last letter. The к has no arches.'], ['та́то', 'You’d need four letters and a final oval.'],
            ]),
            note(taksi, 'A longer word with the dot over its last letter.', 'You can read the start as так. The last two letters are сі.', [
              ['так', 'That’s just the beginning. Keep going past к.'], ['та́то', 'The last letter has a dot.'],
            ]),
          ],
        } },
        { heading: 'Ще раз · Once more' },
        { p: 'If two words looked alike, write them side by side. Find the first place your pen takes a different path. Read each word again from there, then from the start.' },
        { heading: 'A family photo' },
        { p: 'Between two words, **і** can be a whole word of its own. It means “and”. Here Dad is the man in green with a beard. Can you find both faces named in the caption?' },
        { pictures: [{ ...prints.family, caption: '{caption}' }] },
        { p: 'The cat is on the far right. Dad is second from the left. Say the caption aloud. Now cover it and write it under a sketch of the two faces. Check the spaces on either side of the little word.' },
      ],
    },
    {
      id: 'keyboard',
      title: 'Впра́ва · Keyboard practice',
      blocks: [
        { p: 'A Ukrainian **і** and an English *i* look alike. A computer can tell them apart. The keys below are Ukrainian. Try **к**, then **і**, then **т** to type **кіт**.' },
        { exercise: {
          kind: 'type', name: 'Labels', rows, instruction: 'Type each word. Leave off the stress mark.',
          items: [
            { prompt: 'cat', image: { src: thing('cat'), alt: 'A ginger cat' }, answers: ['кіт'], sound: kit },
            { prompt: 'juice', image: { src: thing('juice'), alt: 'A glass of juice' }, answers: ['сік'], sound: sik },
            { prompt: 'Copy the handwritten word.', image: { src: letterImage('тато'), alt: 'Four letters. Two arches, an oval with a downstroke, two arches and a plain oval.' }, answers: ['тато'], sound: tato },
          ],
        } },
        { p: 'For the next few words, listen with your pen in hand. Write what you hear first. Then type it and check the two spellings side by side.' },
        { exercise: {
          kind: 'type', name: 'Послу́хайте · Dictation', rows, instruction: 'Use your own keyboard if you have Ukrainian set up.',
          items: [tak, sik, tato, kasa, taksi].map((word, i) => ({ prompt: `Word ${i + 1}`, sound: word, answers: [plain(word)] })),
        } },
      ],
    },
    {
      id: 'friends',
      title: 'Послу́хайте · Listen',
      blocks: [
        { scene: scene('juice', 'A woman holds out a glass of orange juice to a friend across a table.') },
        { p: 'You know how to read the word for juice. Listen for it as two friends meet. What happens to the woman’s voice when she holds out the glass?' },
        { p: 'For now, learn the greeting and the thanks by ear. Play each line and say it back. Then play the whole conversation.' },
        { table: [
          ['A', '{greet}', 'Hi!'], ['B', '{answer}', 'Hi!'],
          ['A', '{offer}', 'Juice?'], ['B', '{accept}', 'Yes, thank you!'],
        ], conversation: clip('conversation-juice-talk', 'Приві́т! Приві́т! Сік? Так, дя́кую!') },
        { p: 'With the glass held out and the voice going up, one word is enough to offer you a drink. Compare {sik} and {offer}. Can you make the offer yourself?' },
        { p: 'You can say {hi} to a friend and answer with the same word. To thank someone, say {thanks}. Listen for the strong first syllable.' },
        { exercise: {
          kind: 'quiz', name: 'Your turn', instruction: 'Listen to your friend. Say your reply before you play the two choices. Then choose the reply that fits.',
          questions: [
            { ...reply('Greet your friend back.', answer, accept, 'You can echo the greeting.', 'That accepts a drink. Your friend has only said hello.'), host: hear(greet, 'your friend') },
            { ...reply('Accept the drink and thank your friend.', accept, answer, 'You said yes and added a thank you.', 'You’ve already said hello.'), host: hear(offer, 'your friend') },
          ],
        } },
        { p: 'Now it’s your glass of juice. Say hello, then offer it to your friend. Check against the two lines marked A. If the offer sounded flat, try again with your voice going up.' },
      ],
    },
    {
      id: 'read',
      title: 'Прочита́йте · Read',
      blocks: [
        { heading: 'Словни́к · Word list' },
        { list: [kit, sik, tato, tak, taksi, kasa], columns: 2 },
        { p: 'Choose two things from the list to draw. Hide the list, label your drawings from memory and check. If a letter has gone astray, write the word once more without looking.' },
        { p: 'Which word would you use to greet a friend? And to thank them? Say each one before listening again.' },
        { words: [hi, thanks] },
        { heading: 'A new word' },
        { p: 'Here’s a word you haven’t heard yet. Can you join the first two sounds without putting a vowel between them?' },
        { letters: ['с', 'т', 'о'] },
        { exercise: {
          kind: 'quiz', name: 'Read it aloud', instruction: 'Read first, then play both recordings.',
          questions: [reply('Which reading did you get?', sto, sik, 'That’s 100! You read the word сто. Let the hiss of с run straight into т. There’s just one vowel at the end.', 'That was сік, “juice”. Both start with с. Try again and listen for т followed by о.')],
        } },
      ],
    },
  ],
  credits: {
    title: 'Voices and pictures',
    text: [
      'Anna Ohoiko of [Ukrainian Lessons](https://www.ukrainianlessons.com/) recorded the individual words for [animals](https://www.ukrainianlessons.com/animals-in-ukrainian-with-audio/), [family](https://www.ukrainianlessons.com/vocabulary-family/), [food](https://www.ukrainianlessons.com/ph-food/), [places](https://www.ukrainianlessons.com/ph-places/), [numbers](https://www.ukrainianlessons.com/ph-numbers/) and [everyday expressions](https://www.ukrainianlessons.com/ph-essential/).',
      'Halia Raptova recorded [the word for ticket office](https://commons.wikimedia.org/wiki/File:Uk-каса.ogg), uploaded by Nicolas Vion. [CC BY 3.0 US](https://creativecommons.org/licenses/by/3.0/us/). We adjusted the volume, trimmed silence and converted it to MP3.',
      'The sound pairs, family caption and conversation use synthetic voices from Gemini. Leda reads the examples and plays A. Puck plays B. The ticket window and the friends at the table were illustrated with Gemini.',
      'The pattern on the reader’s sleeve comes from [a shirt from Berezna](https://honchar.org.ua/collections/detail/3275) in the Ivan Honchar Museum in Kyiv. [Licence for the course drawings](https://creativecommons.org/licenses/by-sa/4.0/).',
    ],
  },
};

function reply(question: string, right: LessonWord, other: LessonWord, why: string, whyNot: string) {
  return ask(question, ['Clip 1', why], [['Clip 2', whyNot]], {
    option_media: [right, other].map(({ url }) => ({ kind: 'audio', src: url })), sounds: [right],
  });
}
