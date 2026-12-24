/** The words that both designs of the A1 entrance share. Facts come from plans/a1-course/outline.md. */

/** What the first lesson holds. */
export const FIRST = 'You meet the alphabet, hear your first words and learn to say hello.';

/**
 * Things a learner can do after the course: the lesson that teaches each, and its example sentence in English.
 * The stamp sheet shows the first four.
 */
export const ABLE: { can: string; lesson: number; en: string }[] = [
  { can: 'Get to know someone', lesson: 10, en: 'What is your name?' },
  { can: 'Order in a café and pay', lesson: 35, en: 'The bill, please.' },
  { can: 'Buy a train ticket', lesson: 84, en: 'Two tickets to Lviv, please.' },
  {
    can: 'Tell a friend what you did yesterday',
    lesson: 66,
    en: 'We watched a film and went for a walk.',
  },
  { can: 'Find your way in a city', lesson: 76, en: 'Go straight on, and then left.' },
  { can: 'Say what hurts and ask for help', lesson: 101, en: 'I have a headache.' },
];

/** How a lesson goes, in its order. */
export const STEPS: { name: string; text: string }[] = [
  {
    name: 'A situation',
    text: 'Most lessons begin with something from real life: two people meet, someone orders a coffee, someone buys a ticket.',
  },
  {
    name: 'The sound',
    text: 'You hear the words and phrases from Ukrainian speakers, and you can play them again as often as you like.',
  },
  {
    name: 'Handwriting',
    text: 'While you learn the letters, you see how they are written, stroke by stroke, and write them on paper yourself.',
  },
  {
    name: 'Exercises',
    text: 'You practise what you have just learned. Each answer tells you at once whether it is right.',
  },
  {
    name: 'Your own words',
    text: 'At the end you use the new language to say something about yourself.',
  },
];
export const FREE = 'The course is free, and you don’t need an account.';
export const TIME = 'A lesson takes about 40 to 60 minutes.';
export const LANGUAGE =
  'The explanations are in English at first. As you learn, more and more of the page is in Ukrainian, and the last lessons are almost entirely in Ukrainian.';
