/** The words of the A1 entrance. Facts come from plans/a1-course/outline.md. */

/** What the first lesson holds. */
export const FIRST = 'You meet the alphabet, hear your first words and learn to say hello.';

/** Things a learner can do after the course: the lesson that teaches each, and its example sentence in English. */
export const ABLE: { can: string; lesson: number; en: string }[] = [
  { can: 'Get to know someone', lesson: 10, en: 'What is your name?' },
  { can: 'Order in a café and pay', lesson: 35, en: 'The bill, please.' },
  { can: 'Buy a train ticket', lesson: 84, en: 'Two tickets to Lviv, please.' },
  {
    can: 'Tell a friend what you did yesterday',
    lesson: 66,
    en: 'We watched a film and went for a walk.',
  },
  { can: 'Find your way in a city', lesson: 76, en: 'Go straight ahead, then turn left.' },
  { can: 'Say what hurts and ask for help', lesson: 101, en: 'I have a headache.' },
];

/** How a lesson goes, in its order. */
export const STEPS: { name: string; text: string }[] = [
  {
    name: 'A situation',
    text: 'Most lessons begin with something from real life, such as ordering a coffee.',
  },
  {
    name: 'The sound',
    text: 'You hear the words and phrases from Ukrainian speakers, as often as you like.',
  },
  {
    name: 'Handwriting',
    text: 'While you learn the letters, you see every stroke and write them on paper yourself.',
  },
  {
    name: 'Exercises',
    text: 'You practise what you have just learned and see straight away what is right.',
  },
  {
    name: 'Your own words',
    text: 'At the end you use what you have learned to say something about yourself.',
  },
];
export const FREE = 'The course is free, and you don’t need an account.';
export const TIME = 'A lesson takes about 40 to 60 minutes.';
export const LANGUAGE =
  'The explanations start in English. As you learn, more and more of each lesson is in Ukrainian, and the last ones almost entirely.';
