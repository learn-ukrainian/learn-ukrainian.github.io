import { scene } from '../../../../trail-post/art/scenes';
import type { Lesson } from '../../../../trail-post/lesson/lesson';

/**
 * Lesson 26, “Review: a family photo” (Unit 3 review).
 * Uses only words and grammar from lessons 1 to 25, with no recordings.
 */
const honchar = 'https://honchar.org.ua/collections/detail/';

export const recordings = {};

type Option = [text: string, correct: boolean, why: string];
const ask = (question: string, options: Option[]) => ({
  question,
  options: options.map(([text, correct]) => ({ text, correct })),
  optionWhy: options.map(([, , why]) => why),
});

const choice = (sentence: string, answer: string, options: [string, string][]) => ({
  sentence,
  answer,
  options: options.map(([text]) => text),
  optionWhy: options.map(([, why]) => why),
  mode: 'form-choice' as const,
});

export const exercises = {
  aboutFamily: [
    ask('How old is Olena’s father Bohdan?', [
      ['50', true, '**Йому́ п’ятдеся́т ро́ків** means he is 50 years old.'],
      ['25', false, '**Два́дцять п’ять** is 25; the text gives **п’ятдеся́т**, 50.'],
      ['40', false, '**Со́рок** is 40; Bohdan’s age in the text is **п’ятдеся́т**, 50.'],
    ]),
    ask('What is Olena’s mother Mariia like?', [
      ['cheerful and clever', true, 'The text describes her as **весе́ла й розу́мна**.'],
      ['tall and calm', false, '**Висо́кий і спокі́йний** describes Bohdan, not Mariia.'],
      ['serious and young', false, 'The text calls Mariia **весе́ла й розу́мна**, cheerful and clever.'],
    ]),
    ask('Who has light hair in the photo?', [
      ['Marko', true, '**У ньо́го сві́тле воло́сся** follows the sentence about Marko.'],
      ['Bohdan', false, 'The text mentions Bohdan’s height and calm character, not light hair.'],
      ['Grandfather', false, 'Grandfather is reading; light hair belongs to Marko.'],
    ]),
    ask('What are the children doing right now?', [
      ['drawing', true, '**Ді́ти малю́ють** means the children are drawing.'],
      ['reading', false, '**Чита́є** describes Grandfather (**діду́сь чита́є**), not the children.'],
      ['going for a walk', false, 'The verb for going for a walk is **гуля́ють**; here the children **малю́ють**, are drawing.'],
    ]),
  ],
  frames: [
    choice('Це ___ сестра́ Оле́на.', 'моя́', [
      ['моя́', '**Сестра́** is a **вона́** noun, so “my” takes the form **моя́**.'],
      ['мій', '**Мій** goes with **він** nouns such as **брат**, not **сестра́**.'],
      ['моє́', '**Моє́** goes with **воно́** nouns such as **фо́то**, not **сестра́**.'],
    ]),
    choice('Це мій брат, а це ___ дружи́на.', 'його́', [
      ['його́', '**Його́** means “his” and stays the same before every noun.'],
      ['її́', '**Її́** means “her”, while the sentence refers to a brother’s wife.'],
      ['мій', '**Мій** means “my” and goes with **він** nouns, not **дружи́на**.'],
    ]),
    choice('Це А́нна. ___ двана́дцять ро́ків.', 'Їй', [
      ['Їй', 'Age for a woman or girl uses **їй**: **Їй двана́дцять ро́ків**.'],
      ['Вона́', 'Ukrainian uses **їй**, not **вона́**, in the age frame.'],
      ['Йому́', '**Йому́** is for a man or boy, not Anna.'],
    ]),
    choice('У ньо́го ___ воло́сся.', 'сві́тле', [
      ['сві́тле', '**Воло́сся** is a **воно́** noun, so the adjective ends in **-е**: **сві́тле**.'],
      ['сві́тлі', '**Сві́тлі** is plural, as in **сві́тлі о́чі**, whereas **воло́сся** is singular neuter.'],
      ['сві́тлий', '**Сві́тлий** is the **він** form; **воло́сся** takes **-е**.'],
    ]),
    choice('Діду́сь чита́є, а ді́ти ___ .', 'слу́хають', [
      ['слу́хають', '**Ді́ти** takes the **вони́** ending **-ють**: **слу́хають**.'],
      ['слу́хає', '**Слу́хає** is for one person (**він** or **вона́**), not **ді́ти**.'],
      ['слу́хаємо', '**Слу́хаємо** goes with **ми** (“we”), not **ді́ти**.'],
    ]),
  ],
  questionsAndAnswers: {
    pairs: [
      { left: 'Хто це?', right: 'Це мій дя́дько Петро́.', why: '**Хто це?** asks who someone is.' },
      { left: 'Скі́льки йому́ ро́ків?', right: 'Йому́ два́дцять п’ять ро́ків.', why: '**Скі́льки йому́ ро́ків?** asks a man’s age.' },
      { left: 'Яки́й він?', right: 'Він висо́кий і спокі́йний.', why: '**Яки́й він?** asks what a man looks like or is like.' },
      { left: 'Що ро́блять ді́ти?', right: 'Вони́ малю́ють.', why: '**Що ро́блять ді́ти?** asks what the children are doing.' },
      { left: 'У тебе́ є брат?', right: 'Так, у мене́ є два брати́.', why: '**У тебе́ є …?** asks whether you have someone or something.' },
    ],
    sounds: {},
  },
  sortWords: {
    groups: {
      Family: [
        { text: 'батьки́', why: '**Батьки́** means “parents”.' },
        { text: 'дружи́на', why: '**Дружи́на** means “wife”.' },
        { text: 'дя́дько', why: '**Дя́дько** means “uncle”.' },
        { text: 'до́нька', why: '**До́нька** means “daughter”.' },
      ],
      Looks: [
        { text: 'висо́кий', why: '**Висо́кий** means “tall”.' },
        { text: 'воло́сся', why: '**Воло́сся** means “hair”.' },
        { text: 'сві́тлий', why: '**Сві́тлий** means “light” or “fair”.' },
        { text: 'коро́ткий', why: '**Коро́ткий** means “short” (for hair or length).' },
      ],
      Character: [
        { text: 'весе́лий', why: '**Весе́лий** means “cheerful”.' },
        { text: 'розу́мний', why: '**Розу́мний** means “clever”.' },
        { text: 'спокі́йний', why: '**Спокі́йний** means “calm”.' },
        { text: 'серйо́зний', why: '**Серйо́зний** means “serious”.' },
      ],
    },
  },
  orderTalk: {
    items: [
      '— Яки́й ваш син?',
      '— Па́ні О́льго, у вас є ді́ти?',
      '— Він висо́кий і ду́же серйо́зний.',
      '— Так, є: син і до́нька. Ось вони́.',
    ],
    correct_order: [1, 3, 0, 2],
    explanation: 'The conversation opens by addressing Olha and asking if she has children, then she points to them, then the speaker asks what her son is like, and she describes him.',
  },
  callingPeople: [
    ask('You call your sister Olena to show her a photo. Which greeting fits?', [
      ['Оле́но, приві́т!', true, 'When speaking directly to Olena, **Оле́на** takes the calling form **Оле́но**.'],
      ['Оле́на, приві́т!', false, '**Оле́на** is for talking about her; calling her uses **Оле́но**.'],
      ['Це Оле́на, приві́т!', false, '**Це Оле́на** introduces her to someone else rather than calling her directly.'],
    ]),
    ask('You are looking for your father at home. What do you call out?', [
      ['Та́ту, ти де?', true, '**Та́то** becomes **та́ту** when you speak directly to him.'],
      ['Та́то, ти де?', false, '**Та́то** names him in a statement (**Це мій та́то**); calling him uses **та́ту**.'],
      ['Це мій та́то.', false, 'That introduces him to someone else instead of calling out to him.'],
    ]),
    ask('You greet an older neighbour named Ostap politely.', [
      ['До́брий день, па́не Оста́пе!', true, 'Both **пан** and **Оста́п** take the calling form: **па́не Оста́пе**.'],
      ['До́брий день, пан Оста́п!', false, 'In polite address both words change: **па́не Оста́пе**.'],
      ['До́брий день, па́ні Оста́пе!', false, '**Па́ні** is for a woman; for a man, the polite title is **па́не**.'],
    ]),
    ask('Someone asks **У тебе́ є сестра́?** You do not have a sister. Which reply fits?', [
      ['Ні, нема́є.', true, '**Ні, нема́є** is the natural short negative reply.'],
      ['Так, є.', false, '**Так, є** means “Yes, I do.”'],
      ['Ні, вона́ весе́ла.', false, 'That describes a sister rather than saying you do not have one.'],
    ]),
  ],
};

export const lesson: Lesson = {
  number: 26,
  title: 'Trial: Review: a family photo',
  subtitle: 'Unit 3 review: people, age, looks and character',
  description: 'A Unit 3 review bringing together family words, age, appearance, character, present-tense actions and direct address.',
  sounds: {},
  cover: {
    scene: scene('family-photo'),
    lead: '**Ось моя́ сім’я́.** Here is my family.',
    text: [
      'Unit 3 covered family members, possessives, saying what someone has, age up to fifty, appearance, character, present-tense actions and calling people by name.',
      'This review puts all of those pieces together around one family photo, with no new words and no new grammar.',
    ],
  },
  parts: [
    {
      id: 'situation',
      title: 'Showing a family photo',
      blocks: [
        { p: 'Olena is sitting with her friend Taras and showing him a family photo. Taras points to two relatives he has not met yet.' },
        { p: '**— Оле́но, приві́т! Що ти ро́биш?**' },
        { p: '**— Приві́т, Тара́се! Ось на́ше фо́то.**' },
        { p: '**— Хто це?**' },
        { p: '**— Це мій дя́дько Петро́, а це його́ до́нька А́нна.**' },
        { p: '**— Скі́льки їй ро́ків?**' },
        { p: '**— Їй двана́дцять. Вона́ ду́же весе́ла.**' },
      ],
    },
    {
      id: 'frames',
      title: 'Four frames from Unit 3',
      blocks: [
        { p: 'No new words and no new grammar enter here. Everything in a family description rests on four familiar frames.' },
        { p: '1. **Naming and describing:** **Це мій та́то Богда́н. Він висо́кий.** Possessives (**мій, моя́, моє́, мої́**; **наш, на́ша, на́ше, на́ші**) and adjectives match the noun, while **його́** and **її́** stay unchanged.' },
        { p: '2. **Age:** **Йому́ п’ятдеся́т ро́ків. Їй ті́льки три ро́ки.** Age uses **мені́, тобі́, йому́, їй** or **вам**, and the last number chooses **рік**, **ро́ки** or **ро́ків**.' },
        { p: '3. **Having and looks:** **У мене́ є два брати́. У ньо́го сві́тле воло́сся і сві́тлі о́чі.** **Воло́сся** is neuter singular (**-е**), while **о́чі** is plural (**-і**).' },
        { p: '4. **Actions now and calling someone:** **Діду́сь чита́є, а ді́ти малю́ють. Оле́но, приві́т! Та́ту, ти де?** The verb ending tells who acts, and a name or family term changes when spoken directly to the person.' },
      ],
    },
    {
      id: 'main-text',
      title: 'A family photo',
      blocks: [
        {
          p: '**Ось моя́ сім’я́. Це мій та́то Богда́н. Йому́ п’ятдеся́т ро́ків. Він висо́кий і спокі́йний. Це моя́ ма́ма Марі́я, вона́ весе́ла й розу́мна. Марко́ — мій моло́дший брат. У ньо́го сві́тле воло́сся. За́раз діду́сь чита́є, а ді́ти малю́ють.**',
        },
      ],
    },
    {
      id: 'practice',
      title: 'Exercises',
      blocks: [
        { scene: scene('reader-and-cat') },
        { exercise: { kind: 'quiz', name: 'About Olena’s family', instruction: 'Choose the right answer based on the text.', questions: exercises.aboutFamily } },
        { exercise: { kind: 'fill-in', name: 'Choose the right form', instruction: 'Complete each sentence with the form that fits.', items: exercises.frames } },
        { exercise: { kind: 'match', name: 'Questions and answers', instruction: 'Match each question with its answer.', ...exercises.questionsAndAnswers } },
        { exercise: { kind: 'sort', name: 'Family, looks and character', instruction: 'Sort the twelve words into three groups.', ...exercises.sortWords } },
        { exercise: { kind: 'order', name: 'A conversation about children', instruction: 'Put the four lines in order.', ...exercises.orderTalk } },
        { exercise: { kind: 'quiz', name: 'Calling people and short replies', instruction: 'Choose the line that fits each situation.', questions: exercises.callingPeople } },
      ],
    },
  ],
  credits: {
    title: 'Pictures',
    text: [
      `The framed family portrait follows [the folk painting “The Family of Pavlo Petrenko”](${honchar}1180) by Panas Yarmolenko (1941), and the reader’s embroidered sleeve follows [a shirt from Berezna](${honchar}3275). Both objects are in the Ivan Honchar Museum in Kyiv. Our drawings are free to share ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)).`,
    ],
  },
};
