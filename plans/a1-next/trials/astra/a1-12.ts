/** A private review. Keep the two opening calls out of print until both listening attempts. */
import './typography.css';
import './a1-12.css';
import { letterImage } from '@site/src/components/letterStrokes';
import { say } from '@site/src/data/a1/lessons/lesson-01/lesson';
import { doors } from '@site/src/data/a1/lessons/lesson-09/pictures';
import type { Lesson, LessonExercise, LessonWord } from '@site/src/trail-post/lesson/lesson';
import ticketOffice from '../a1-01/kasa.mp3?url&no-inline';

const files = import.meta.glob<string>('./a1-12/*.{mp3,svg}', { eager: true, import: 'default', query: '?url&no-inline' });
function asset(name: string) {
  const url = files['./a1-12/' + name];
  if (!url) throw new Error(`Missing lesson 12 trial file: ${name}`);
  return url;
}
const scene = (name: 'station' | 'home', dayAlt: string, nightAlt: string) => ({
  day: { src: asset(name + '-day.svg'), alt: dayAlt },
  night: { src: asset(name + '-night.svg'), alt: nightAlt },
});
const clip = (name: string, text: string, en = '') => ({ text, en, url: asset(name + '.mp3') });
const plain = (word: LessonWord) => word.text.replaceAll('\u0301', '');
const calls = {
  home: [
    ['Приві́т! Ти вдо́ма?', 'Hi! Are you at home?'],
    ['Приві́т! Так, я вдо́ма.', 'Hi! Yes, I’m home.'],
    ['А де ма́ма?', 'And where’s Mum?'],
    ['Ма́ма тут. Вона́ чита́є.', 'Mum’s here. She’s reading.'],
    ['А ти що ро́биш?', 'And what are you doing?'],
    ['Я відпочива́ю.', 'I’m resting.'],
  ],
  work: [
    ['До́брий день! Ви за́раз працю́єте?', 'Hello! Are you working right now?'],
    ['До́брий день! Повторі́ть, будь ла́ска.', 'Hello! Could you say that again, please?'],
    ['Ви за́раз працю́єте?', 'Are you working right now?'],
    ['Ні, я за́раз обі́даю.', 'No, I’m having lunch right now.'],
    ['Ви́бачте. До поба́чення!', 'Sorry. Goodbye!'],
    ['До поба́чення!', 'Goodbye!'],
  ],
};
function call(name: keyof typeof calls) {
  const turns = calls[name].map(([text, en], i) => clip(`${name}-${i + 1}`, text, en));
  const conversation = clip('conversation-' + name, turns.map(line => line.text).join(' '));
  const table = turns.map(({ en }, i) => [i % 2 ? 'B' : 'A', `{${name}${i + 1}}`, en]);
  const sounds = Object.fromEntries(turns.map((line, i) => [name + (i + 1), line]));
  return { turns, sounds, script: { table, conversation } };
}

const home = call('home');
const work = call('work');
const words = {
  kasa: { text: 'ка́са', en: 'ticket office', url: ticketOffice },
  kava: say('kava-anna'), taxi: say('taksi'), metro: { text: 'метро́', en: 'metro', url: '/audio/a1/lesson-01/metro.mp3' }, hotel: say('hotel'), school: say('shkola'),
  repeat: { text: 'Повторі́ть, будь ла́ска.', en: 'Please say that again.', url: '/audio/a1/lesson-09/repeat.mp3' },
  friend: clip('read-friend', 'Ти чита́єш?'), polite: clip('read-polite', 'Ви чита́єте?'),
  busy: clip('work-friend', 'Ти за́раз працю́єш?'),
  working: clip('working', 'Я працю́ю.'), free: clip('not-working', 'Я не працю́ю.'),
  weRead: clip('we-read', 'Ми чита́ємо.'), theyRead: clip('they-read', 'Вони́ чита́ють.'),
  weEat: clip('we-eat', 'Ми обі́даємо.'), theyEat: clip('they-eat', 'Вони́ обі́дають.'),
};
const { kasa, kava, taxi, metro, hotel, school, friend, polite, busy, working, free, weRead, theyRead, weEat, theyEat } = words;
type Question = NonNullable<Extract<LessonExercise, { kind: 'quiz' }>['questions']>[number];
type Answer = [text: string, why: string];

function ask(question: string, right: Answer, others: Answer[], media: Partial<Question>): Question {
  const choices = [right, ...others];
  return {
    question, options: choices.map(([text], i) => ({ text, correct: i === 0 })),
    optionWhy: choices.map(([, why]) => why), ...media,
  };
}
const hear = (word: LessonWord, label: string) => ({ host: { kind: 'audio' as const, label, url: word.url } });
const first = hear(home.script.conversation, 'the first call');
const second = hear(work.script.conversation, 'the second call');

function sign(question: string, left: LessonWord, right: LessonWord, answer: 'A' | 'B', why: string, retry: string) {
  return ask(question, [answer, why], [[answer === 'A' ? 'B' : 'A', retry]], {
    image: doors(plain(left).toUpperCase(), plain(right).toUpperCase()),
    sounds: [answer === 'A' ? left : right],
  });
}

function recording(question: string, right: LessonWord, other: LessonWord, why: string, retry: string, cue?: LessonWord) {
  return ask(question, ['Clip 1', why], [['Clip 2', retry]], {
    option_media: [right, other].map(({ url }) => ({ kind: 'audio', src: url })),
    ...(cue && hear(cue, 'the caller')),
  });
}

const keys = ['абвгґде', 'єжзиіїй', 'клмнопр', 'стуфхцч', 'шщьюя'].map(row => [...row]);

export const lesson: Lesson = {
  number: 12,
  title: 'Two phone calls',
  subtitle: 'Review · Lessons 1–11',
  description: 'Follow two calls, find your way from the station and take a turn on the phone.',
  everyWordAloud: true,
  linesFirst: true,
  sounds: { ...words, ...home.sounds, ...work.sounds },
  cover: {
    scene: scene('station',
      'A woman phones from the platform beside a blue train. A bird perches on her bag above a little red horse.',
      'A woman phones beside a train with glowing windows. A bird sleeps on her bag above a little red horse.'),
    lead: 'The train’s just come in. Is it a good time to call?',
    text: [
      'Listen to two short calls. In each one, someone asks what’s happening at the other end. Which caller apologises for interrupting?',
      'Have a pen and paper handy. Put a small star next to anything you’d like to try again. You’ll come back to it before you finish.',
    ],
  },
  parts: [
    {
      id: 'listen', title: 'Послу́хайте · Listen',
      blocks: [
        { heading: 'The first call' },
        { p: 'The traveller rings her brother. Listen all the way through. Jot down who’s at home and what each person is doing. A sketch is fine.' },
        { exercise: {
          kind: 'quiz', name: 'At the other end', instruction: 'Each button plays the whole call. Check both people against your notes.',
          questions: [
            ask('Where is their mother?', ['With the brother.', 'He says Ма́ма тут. He’s at home and Mum is there with him.'], [
              ['At the station.', 'The woman at the station asks about Mum. Listen for тут in her brother’s answer.'],
              ['We don’t find out.', 'Listen just after the question with де. One short word tells you where.'],
            ], first),
            ask('Who is reading?', ['Their mother.', 'Listen to Вона́ чита́є. He’s still talking about Mum.'], [
              ['The brother.', 'He tells you about himself right at the end. Listen for я.'],
              ['The traveller.', 'The traveller asks the questions. Who does her brother mean by вона́?'],
            ], first),
            ask('What does her brother say about himself?', ['He’s resting.', 'Я відпочива́ю. Listen for я and the last sound of the verb.'], [
              ['He’s having lunch.', 'Listen to the long word at the end. Is it обі́даю?'],
              ['He’s reading.', 'He says чита́є before the woman asks about him. Listen past her last question.'],
            ], first),
          ],
        } },
        { heading: 'The second call' },
        { p: 'Now a man calls a colleague. Is this a good moment for a work question? Listen for what he does when he finds out.' },
        { exercise: {
          kind: 'quiz', name: 'A quick word', instruction: 'Play the second call. What does each person need?',
          questions: [
            ask('Why does the man ask the same question twice?', ['She asks to hear it again.', 'Повторі́ть, будь ла́ска. She gives him a chance to say it again.'], [
              ['She says yes.', 'She greets him straight away. Listen to the request that follows her greeting.'],
              ['He wants her to repeat something.', 'Who says Повторі́ть? Listen to the voice between the two questions.'],
            ], second),
            ask('What is the colleague doing?', ['Having lunch.', 'Listen after Ні. She says я за́раз обі́даю.'], [
              ['Working.', 'He asks if she’s working. Catch the first word of her answer.'],
              ['Reading.', 'That was someone in the first call. Listen for what comes after за́раз.'],
            ], second),
            ask('How does he leave it?', ['He apologises and ends the call.', 'Ви́бачте, then До поба́чення! She says goodbye too.'], [
              ['He asks her to repeat the answer.', 'The request to repeat comes much earlier. Listen to his last two words.'],
              ['He keeps asking about work.', 'The question comes twice, both times before her answer. Listen right to the end.'],
            ], second),
          ],
        } },
      ],
    },
    {
      id: 'read', title: 'Прочита́йте · Read',
      blocks: [
        { heading: 'Out of the station' },
        { p: 'The signs come in pairs. Read both aloud before you choose a door. Can you tell where the stress falls without the little stroke?' },
        { exercise: {
          kind: 'quiz', name: 'Which door?', instruction: 'Use the lettering. Both doors look the same.',
          questions: [
            sign('You need a ticket for the next train.', kava, kasa, 'B', 'КАСА is the ticket office. The third letter is С.', 'КАВА is coffee. Look closely at the third letter.'),
            sign('You want an underground train into town.', metro, taxi, 'A', 'МЕТРО ends in О. Say the last syllable a little more strongly.', 'ТАКСІ is a car. Which sign starts with М?'),
            sign('You’ve booked a room for tonight.', hotel, school, 'A', 'ГОТЕЛЬ ends in Ь. Give the middle vowel the stress.', 'ШКОЛА is a school. Look again for the soft sign at the end of the other word.'),
          ],
        } },
        { p: 'Imagine you’ve changed your mind. Where could you get a coffee? What about a car? Say both words before you check.' },
        { list: [kava, kasa, metro, taxi, hotel, school], columns: 2 },
        { heading: 'A note in your pocket' },
        { p: 'Your brother wrote down the meeting place. Read his note aloud. Now look for the matching sign in the first two pairs.' },
        { exercise: {
          kind: 'quiz', name: 'Where will you meet?', instruction: 'Choose a place for each handwritten note.',
          questions: [
            ask('First note', ['At the taxi stand.', 'The arches at the start are т. Follow the line right to the dot over і.'], [
              ['At the ticket office.', 'Both words have к and с. Where are the two arches?'],
              ['At the metro.', 'Look at the very last letter. A final о would be a little oval.'],
            ], { image: { src: letterImage('таксі'), alt: 'Five joined letters. Two arches at the start and a dot at the end.' } }),
            ask('Plans change. Where now?', ['At the metro.', 'The two arches of т are now in the middle. The last letter is о.'], [
              ['At the taxi stand.', 'Find the arches of т. Are they still at the start?'],
              ['At the ticket office.', 'Look for т in the middle and an oval at the end.'],
            ], { image: { src: letterImage('метро'), alt: 'Five joined letters with arches in the middle and a final oval.' } }),
          ],
        } },
        { p: 'The same pair in italics is *таксі* and *метро*. Can you find the **т** in both? Cover the notes. Draw just that letter and the one that follows it in each word. Check against the notes.' },
      ],
    },
    {
      id: 'write', title: 'Напиші́ть · Write',
      blocks: [
        { heading: 'Pass the message on' },
        { p: 'Cover the notes and the italic words above. Write the new meeting place on paper from memory. Mark the strong vowel for yourself. Now send the same word without the accent. Check the word on paper against the one you typed.' },
        { exercise: {
          kind: 'type', name: 'One word is enough', rows: keys, instruction: 'Type the new place first. For the other messages, write what you hear on paper, then type it.',
          items: [
            { prompt: 'The meeting place on the second note', answers: ['метро'] },
            ...[kasa, kava, taxi, hotel].map((word, i) => ({ prompt: `Message ${i + 1}`, answers: [plain(word)], sound: word })),
          ],
        } },
        { p: 'Try the joins you found hardest. If your two notes look alike, compare the height of the letters and the last stroke. Read your notes back to yourself.' },
        { exercise: {
          kind: 'handwriting', name: 'From one letter to the next', instruction: 'Trace both words once. Write the second on the empty line. Check where the pen goes after т.',
          lines: ['таксі', 'метро'], copy: 'метро', sounds: [taxi, metro],
        } },
        { heading: 'Whose lunch?' },
        { p: 'There’s a difference between a message about you and your friends and one about some other people. Play the first message. Are you hearing from someone at the table?' },
        { exercise: {
          kind: 'type', name: 'Two short messages', rows: keys, instruction: 'Write each message as you hear it. Use a space between the words.',
          items: [theyEat, weEat].map((word, i) => ({ prompt: `Message ${i + 1}`, sound: word, answers: [plain(word)] })),
        } },
        { p: 'Which message would you send from the lunch table? Write it from memory. Keep it to check against the messages in Once more.' },
      ],
    },
    {
      id: 'talk', title: 'Впра́ва · Your turn',
      blocks: [
        { heading: 'You answer' },
        { p: 'Your phone rings. Play the caller’s question and give a real answer out loud. No need to hurry. Then try the situation on each card. Say the whole reply before you play the choices.' },
        { exercise: {
          kind: 'quiz', name: 'Can you talk?', instruction: 'Use the first button for the caller. Choose the recording that says what you meant.',
          questions: [
            recording('You’re on a break. Say you’re not working.', free, working, 'Я не працю́ю. Listen for the short word in the middle.', 'You’ve just said you’re working. Listen between я and працю́ю.', work.turns[2]),
            recording('A friend phones later. You’re back at work now.', working, free, 'Я працю́ю. Two words are enough.', 'There’s a little не here. Does it fit now that you’re back at work?', busy),
          ],
        } },
        { p: 'What if the line breaks up? Ask your colleague to repeat the question. Then check your words and your tone against {repeat} Try the call again, this time asking for a repeat before you answer.' },
        { heading: 'You ring back' },
        { p: 'Now take the other end of the call. Ask a friend if they’re reading. Ask a colleague you’ve just met the same thing. Say both questions before listening.' },
        { exercise: {
          kind: 'quiz', name: 'Which question did you ask?', instruction: 'Choose the recording that fits each person. Listen to the end of the question as well as the first word.',
          questions: [
            recording('One colleague you’ve just met', polite, friend, 'Ви чита́єте? Both ви and the ending fit.', 'Ти чита́єш? Save this one for someone you know well.'),
            recording('Your sister', friend, polite, 'Ти чита́єш? Listen for ш at the end.', 'Ви чита́єте? That’s the polite form you used with your colleague.'),
          ],
        } },
        { p: 'Keep your sister on the line. Ask if she’s working right now. Then imagine it’s your new colleague again. Ask the same question politely. Check what changed.' },
        { table: [['Your sister', '{busy}'], ['Your colleague', '{work3}']] },
        { heading: 'Two people, one message' },
        { p: 'Now you’re reading together. Tell someone what you’re both doing. Then step out of the picture. What would you say about two other people reading? Try both aloud before you write.' },
        { exercise: {
          kind: 'type', name: 'Who’s reading?', rows: keys, instruction: 'Start each message with the word for “we” or “they”. Use two words in all.',
          items: [
            { prompt: 'We’re reading.', answers: [plain(weRead)] },
            { prompt: 'They’re reading.', answers: [plain(theyRead)] },
          ],
        } },
        { p: 'Say each message again, changing reading to having lunch. Keep the four endings in mind for the check in Once more.' },
      ],
    },
    {
      id: 'again', title: 'Ще раз · Once more',
      blocks: [
        { heading: 'Back to the first call' },
        { p: 'Check the people in the first call against your notes. Here they are at home a little later. What’s changed?' },
        { scene: scene('home',
          'The brother reads while Mum rests with her eyes closed. The cat on her lap reaches for his bookmark.',
          'The brother reads by moonlight while Mum rests with her eyes closed. The cat sleeps on her lap.') },
        { p: 'You’re the brother. Play just the A lines. Give your own answers for B using the picture. Can you change both replies?' },
        home.script,
        { p: 'Check the change. One way to answer about Mum is **Вона́ відпочива́є.** For yourself, try **Я чита́ю.** Listen to the last sound in each of your answers. Did you change it when you changed the person?' },
        { heading: 'Back to the second call' },
        { p: 'Take the man’s part. Greet your colleague and ask if she’s working. Play B’s first line. What do you need to do now? Go on to the end of the call, playing only B’s lines.' },
        work.script,
        { p: 'Did you keep the polite form when you repeated the question? Did you hear that she’s at lunch and give her a chance to go? Play the whole call to compare. Try it once more with your eyes off the page.' },
        { heading: 'Check your messages' },
        { p: 'At the table you can send {weEat} If you’re telling someone about other people, use {theyEat} Listen again. Does the ending agree with the first word in each message you wrote?' },
        { table: [['We’re reading.', '{weRead}'], ['They’re reading.', '{theyRead}']] },
        { p: 'Compare the endings across the two activities. If you mixed them up, cover the table and try again with the same people doing something else.' },
        { heading: 'One last call' },
        { p: 'Choose one of the things you marked with a star. If nothing needed a star, try the last challenge.' },
        { p: '**Reading.** Go back to the doors in Read. Find a ticket and a coffee again. Cover the signs and write both words. Check the ticket sign in the Words part of Lesson 1. Which letter changes for coffee?' },
        { p: '**Writing.** Compare the two notes in Read. If the arches give you trouble, go back to Lesson 1, Write. Trace the letter once. Write the two meeting places again without a guide.' },
        { p: '**Speaking.** Go back to the two questions in Your turn. Change from a friend to a new colleague. If only the first word changed, revisit the two ways of asking in Lesson 7. Check the last sound too.' },
        { p: '**Listening.** Choose the call that gave you more trouble. Play just the line you missed, then say it in your own voice. Cover the words and listen to the whole call again. Can you hear where your line starts and what happens next?' },
        { p: '**Last challenge.** Ring a friend. Say hello, ask what they’re doing and tell them what you’re doing. Now ring a new colleague. Ask the same question politely. Imagine you missed the reply. Get a second chance to hear it and say goodbye.' },
        { p: 'Keep your two questions on paper. Check the change of address, the ending of the verb and the question marks. One way to ask is **Що ти ро́биш?** and **Що ви ро́бите?** Try the harder call once more without the paper.' },
      ],
    },
  ],
  credits: {
    title: 'Voices and pictures',
    text: [
      'Anna Ohoiko of [Ukrainian Lessons](https://www.ukrainianlessons.com/) recorded the words for [places](https://www.ukrainianlessons.com/ph-places/), [coffee](https://www.ukrainianlessons.com/ph-food/) and the [request to repeat](https://www.ukrainianlessons.com/episode11/).',
      'Halia Raptova recorded [the word for ticket office](https://commons.wikimedia.org/wiki/File:Uk-каса.ogg), uploaded by Nicolas Vion. [CC BY 3.0 US](https://creativecommons.org/licenses/by/3.0/us/). We adjusted the volume, trimmed silence and converted it to MP3.',
      'The calls use synthetic voices from Gemini. Achernar and Achird play the sister and brother. Puck and Autonoe play the colleagues. Leda reads the short messages and questions.',
      'Day and night prints by Astra in Codex for Learn Ukrainian, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The ginger cat returns from our reader illustration. The bag adapts a horse from a [decorated egg from Kosmach](https://honchar.org.ua/collections/detail/1600) in the Ivan Honchar Museum. The chair throw and book borrow a stepped diamond from a [Hutsul kilim](https://museum.mincult.gov.ua/collections/kylym-34518) in the Volyn Regional Museum.',
    ],
  },
};
