import { scene } from '../../../../trail-post/art/scenes';
import type { Lesson } from '../../../../trail-post/lesson/lesson';

/**
 * Lesson 29, “What are we eating?” (Unit 4).
 * Uses only words from lessons 1 to 29, with no recordings.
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
  aboutMeal: [
    ask('What is Dad drinking?', [
      ['coffee without sugar', true, '**П’є ка́ву без цу́кру** means he is drinking coffee without sugar.'],
      ['hot tea', false, 'Mum is drinking hot tea (**гаря́чий чай**), not Dad.'],
      ['milk', false, 'Marko is drinking milk (**молоко́**), not Dad.'],
    ]),
    ask('What is Mum eating right now?', [
      ['chicken and salad', true, 'She loves fish, **але́ за́раз вона́ їсть ку́рку й сала́т** — right now she is eating chicken and salad.'],
      ['fish and bread', false, 'The text says Mum loves fish (**лю́бить ри́бу**), not that she is eating it right now.'],
      ['borshch and bread', false, 'Dad is eating **борщ і хліб**, not Mum.'],
    ]),
    ask('What is Marko eating?', [
      ['porridge', true, '**Марко́ їсть ка́шу** means Marko is eating porridge.'],
      ['potatoes and dumplings', false, 'Olena (**Я**) is eating **карто́плю й варе́ники**.'],
      ['soup', false, 'The children are eating **суп**; Marko is eating **ка́шу**.'],
    ]),
    ask('Who is eating rice?', [
      ['Grandmother', true, '**Бабу́ся їсть рис** means Grandmother is eating rice.'],
      ['Olena', false, 'Olena is eating **карто́плю й варе́ники**.'],
      ['Dad', false, 'Dad is eating **борщ і хліб**.'],
    ]),
  ],
  accusativeChoice: [
    choice('Я їм ___ .', 'ри́бу', [
      ['ри́бу', '**Ри́ба** is a singular **вона́** word in **-а**, so after **їм** it becomes **ри́бу**.'],
      ['ри́ба', '**Ри́ба** is the dictionary form; as the thing eaten it changes to **ри́бу**.'],
      ['ка́ша', '**Ка́ша** is in its dictionary form too; after **їм** it would change to **ка́шу**.'],
    ]),
    choice('Та́то п’є ___ без цу́кру.', 'ка́ву', [
      ['ка́ву', '**Ка́ва** ends in **-а**, so after **п’є** it becomes **ка́ву**.'],
      ['ка́ва', '**Ка́ва** is the base form; as the object of **п’є** it changes to **ка́ву**.'],
      ['вода́', '**Вода́** is in its base form and would change to **воду́** after **п’є**.'],
    ]),
    choice('Я люблю́ ___ .', 'карто́плю', [
      ['карто́плю', '**Карто́пля** is a singular **вона́** word in **-я**, so it changes to **карто́плю**.'],
      ['карто́пля', '**Карто́пля** is the base form; after **люблю́** it changes to **карто́плю**.'],
      ['гре́чка', '**Гре́чка** is in its base form and would change to **гре́чку** after **люблю́**.'],
    ]),
    choice('Марко́ їсть ___ .', 'ка́шу', [
      ['ка́шу', '**Ка́ша** ends in **-а**, so as the object of **їсть** it becomes **ка́шу**.'],
      ['ка́ша', '**Ка́ша** is the base form; after **їсть** it changes to **ка́шу**.'],
      ['пі́ца', '**Пі́ца** is in its base form and would change to **пі́цу** after **їсть**.'],
    ]),
    choice('Ми їмо́ ___ .', 'борщ', [
      ['борщ', '**Борщ** is a **він** word for a thing, so it stays unchanged: **борщ**.'],
      ['ри́ба', '**Ри́ба** is a singular **вона́** word and would have to change to **ри́бу** after **їмо́**.'],
      ['ку́рка', '**Ку́рка** is a singular **вона́** word and would have to change to **ку́рку** after **їмо́**.'],
    ]),
    choice('Я п’ю ___ .', 'воду́', [
      ['воду́', '**Вода́** ends in **-а**, so after **п’ю** it becomes **воду́**.'],
      ['вода́', '**Вода́** is the base form; after **п’ю** it changes to **воду́**.'],
      ['ка́ва', '**Ка́ва** is in its base form and would change to **ка́ву** after **п’ю**.'],
    ]),
  ],
  verbsChoice: [
    choice('Я ___ борщ.', 'їм', [
      ['їм', 'With **я**, the verb **ї́сти** has the form **їм**.'],
      ['їсть', '**Їсть** is for **він** or **вона́**, not **я**.'],
      ['їмо́', '**Їмо́** goes with **ми** (“we”), not **я**.'],
    ]),
    choice('Що ти ___ ?', 'їси́', [
      ['їси́', 'With **ти**, **ї́сти** takes the form **їси́**.'],
      ['їсть', '**Їсть** goes with **він** or **вона́**, not **ти**.'],
      ['їсте́', '**Їсте́** goes with **ви**, not **ти**.'],
    ]),
    choice('Ма́ма ___ чай.', 'п’є', [
      ['п’є', 'With **вона́** (**ма́ма**), **пи́ти** takes the form **п’є**.'],
      ['п’ю', '**П’ю** goes with **я**, not **ма́ма**.'],
      ['п’ють', '**П’ють** goes with **вони́**, not one person.'],
    ]),
    choice('Ми ___ варе́ники.', 'їмо́', [
      ['їмо́', 'With **ми**, **ї́сти** takes the form **їмо́**.'],
      ['їдя́ть', '**Їдя́ть** goes with **вони́**, not **ми**.'],
      ['їсте́', '**Їсте́** goes with **ви**, not **ми**.'],
    ]),
    choice('Ви ___ ри́бу?', 'їсте́', [
      ['їсте́', 'With **ви**, **ї́сти** takes the form **їсте́**.'],
      ['їси́', '**Їси́** goes with **ти**, not **ви**.'],
      ['їмо́', '**Їмо́** goes with **ми**, not **ви**.'],
    ]),
    choice('Ді́ти ___ сік.', 'п’ють', [
      ['п’ють', '**Ді́ти** takes the **вони́** form **п’ють**.'],
      ['п’є', '**П’є** is singular (**він** or **вона́**), not **ді́ти**.'],
      ['п’ємо́', '**П’ємо́** goes with **ми**, not **ді́ти**.'],
    ]),
  ],
  sortEndings: {
    groups: {
      'Changes to -у or -ю': [
        { text: 'ка́ва', why: 'Singular **вона́** word in **-а**: **ка́ва → ка́ву**.' },
        { text: 'ри́ба', why: 'Singular **вона́** word in **-а**: **ри́ба → ри́бу**.' },
        { text: 'ка́ша', why: 'Singular **вона́** word in **-а**: **ка́ша → ка́шу**.' },
        { text: 'карто́пля', why: 'Singular **вона́** word in **-я**: **карто́пля → карто́плю**.' },
        { text: 'ку́рка', why: 'Singular **вона́** word in **-а**: **ку́рка → ку́рку**.' },
      ],
      'Stays the same': [
        { text: 'чай', why: '**Він** word for a thing: **чай** stays **чай**.' },
        { text: 'борщ', why: '**Він** word for a thing: **борщ** stays **борщ**.' },
        { text: 'суп', why: '**Він** word for a thing: **суп** stays **суп**.' },
        { text: 'молоко́', why: '**Воно́** word for a thing: **молоко́** stays **молоко́**.' },
        { text: 'варе́ники', why: 'Plural word for things: **варе́ники** stays **варе́ники**.' },
      ],
    },
  },
  matchFood: {
    pairs: [
      { left: 'ри́ба', right: 'fish', why: '**Ри́ба** means “fish”.' },
      { left: 'ка́ша', right: 'porridge', why: '**Ка́ша** means “porridge” or cooked grain.' },
      { left: 'карто́пля', right: 'potatoes', why: '**Карто́пля** is singular in Ukrainian and means “potatoes”.' },
      { left: 'сала́т', right: 'salad', why: '**Сала́т** means “salad”.' },
      { left: 'варе́ники', right: 'filled dumplings', why: '**Варе́ники** are traditional Ukrainian filled dumplings.' },
      { left: 'ку́рка', right: 'chicken', why: '**Ку́рка** means “chicken”.' },
    ],
    sounds: {},
  },
  orderMeal: {
    items: [
      '— Ні, ми не їмо́ ри́бу.',
      '— А ку́рку?',
      '— Ви їсте́ ри́бу?',
      '— Так, ку́рку їмо́.',
    ],
    correct_order: [2, 0, 1, 3],
    explanation: 'The first question asks about fish, the reply says no, the follow-up asks about chicken, and the last line says yes.',
  },
};

export const lesson: Lesson = {
  number: 29,
  title: 'Trial: What are we eating?',
  subtitle: 'Food, drink, and the accusative of things',
  description: 'Present-tense forms of eating and drinking, everyday foods, and the accusative ending of things.',
  sounds: {},
  cover: {
    scene: scene('borshch'),
    lead: '**Я їм ри́бу, а Марко́ їсть ка́шу.** I’m eating fish, and Marko is eating porridge.',
    text: [
      'In lessons 27 and 28 you ordered **ка́ву** and **воду́** as ready phrases. Here you meet the verbs **ї́сти** and **пи́ти** and see why some food words change their ending while others stay the same.',
    ],
  },
  parts: [
    {
      id: 'situation',
      title: 'Що ти їси́? — At the table',
      blocks: [
        { p: 'Olena and her younger brother Marko are at home having a meal with their parents. Olena asks what everyone is eating and drinking.' },
        { p: '**— Марку́, що ти їси́?**' },
        { p: '**— Я їм ка́шу. А ти?**' },
        { p: '**— Я їм ри́бу й сала́т.**' },
        { p: '**— А що п’є та́то?**' },
        { p: '**— Та́то п’є ка́ву без цу́кру, а ма́ма п’є чай.**' },
      ],
    },
    {
      id: 'accusative',
      title: 'Ка́ву, ри́бу, чай — The accusative of things',
      blocks: [
        { p: 'When a thing is the direct object of a verb — what someone eats, drinks, loves or orders — it stands in the accusative case. For things, only one group changes its ending.' },
        { p: 'A singular **вона́** word ending in **-а** changes to **-у**: **ка́ва → ка́ву**, **ри́ба → ри́бу**, **ка́ша → ка́шу**, **вода́ → воду́**, **ку́рка → ку́рку**, **гре́чка → гре́чку**, **пі́ца → пі́цу**.' },
        { p: 'A singular **вона́** word ending in **-я** changes to **-ю**: **карто́пля → карто́плю**. In Ukrainian, **карто́пля** is singular even when English says “potatoes”: **Я люблю́ карто́плю**.' },
        { p: 'Other things keep their dictionary form: **він** words (**чай**, **борщ**, **суп**, **рис**, **сала́т**, **хліб**, **сік**), **воно́** words (**молоко́**, **моро́зиво**, **са́ло**) and plurals (**варе́ники**, **макаро́ни**).' },
        { heading: 'Ї́сти і пи́ти — To eat and to drink' },
        { p: '**Ї́сти** is irregular: **я їм**, **ти їси́**, **він / вона́ їсть**, **ми їмо́**, **ви їсте́**, **вони́ їдя́ть**. One Ukrainian form covers both English presents, so **Я їм ри́бу** means both “I eat fish” and “I am eating fish”.' },
        { p: '**Пи́ти** keeps an apostrophe in every person: **я п’ю**, **ти п’єш**, **він / вона́ п’є**, **ми п’ємо́**, **ви п’єте́**, **вони́ п’ють**. With negation, **не** stands right before the verb: **Я не їм са́ло. Я не п’ю ка́ву.**' },
      ],
    },
    {
      id: 'main-text',
      title: 'На́ша сім’я́ вдо́ма — Main text',
      blocks: [
        {
          p: '**За́раз на́ша сім’я́ вдо́ма ра́зом. Та́то їсть борщ і хліб, а п’є ка́ву без цу́кру. Ма́ма лю́бить ри́бу, але́ за́раз вона́ їсть ку́рку й сала́т і п’є гаря́чий чай. Марко́ їсть ка́шу й п’є молоко́. Я їм карто́плю й варе́ники. Я п’ю воду́. Бабу́ся їсть рис, а ді́ти їдя́ть суп і п’ють сік. Борщ і варе́ники ду́же смачні́!**',
        },
      ],
    },
    {
      id: 'practice',
      title: 'Впра́ви — Exercises',
      blocks: [
        { scene: scene('twin-pots') },
        { exercise: { kind: 'quiz', name: 'About the meal', instruction: 'Choose the right answer based on the text.', questions: exercises.aboutMeal } },
        { exercise: { kind: 'fill-in', name: 'Accusative endings', instruction: 'Choose the form that fits after the verb.', items: exercises.accusativeChoice } },
        { exercise: { kind: 'fill-in', name: 'Eat and drink', instruction: 'Choose the verb form that matches the subject.', items: exercises.verbsChoice } },
        { exercise: { kind: 'sort', name: 'Changes or stays the same?', instruction: 'Sort each food or drink by how it behaves after ї́сти or пи́ти.', ...exercises.sortEndings } },
        { exercise: { kind: 'match', name: 'Food words', instruction: 'Match each Ukrainian word with its English meaning.', ...exercises.matchFood } },
        { exercise: { kind: 'order', name: 'Fish or chicken?', instruction: 'Put the four lines in order.', ...exercises.orderMeal } },
      ],
    },
    {
      id: 'words',
      title: 'Слова́ — Words in this lesson',
      blocks: [
        { heading: 'Words to use' },
        { p: '**ї́сти** — to eat · **пи́ти** — to drink · **ри́ба** — fish · **ка́ша** — porridge, cooked grain · **суп** — soup' },
        { p: '**рис** — rice · **карто́пля** — potatoes · **сала́т** — salad · **варе́ник** (**варе́ники**) — filled dumpling · **ку́рка** — chicken' },
        { heading: 'Words to recognise' },
        { p: '**макаро́ни** — pasta · **пі́ца** — pizza · **гриб** — mushroom · **гре́чка** — buckwheat · **са́ло** — salted pork fat' },
      ],
    },
  ],
  credits: {
    title: 'Pictures',
    text: [
      `The bowl of borshch follows [a bowl from Pistyn](${honchar}2276), and the joined pots with borshch and dumplings follow [twin pots by Vasyl Shostopalets](${honchar}519) from Sokal (1872). Both objects are in the Ivan Honchar Museum in Kyiv. Our drawings are free to share ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)).`,
    ],
  },
};
