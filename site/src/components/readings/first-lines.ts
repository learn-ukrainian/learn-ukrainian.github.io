import data from '../../data/readings/first-lines.json';

/** One real line of the course. The fields are described at the top of first-lines.json. */
export interface FirstLine {
  id: string;
  lesson: number;
  text: string;
  stressed: string;
  homographs: string[];
  cut: 'start' | 'end' | null;
  author: string;
  work: string;
  translator: string | null;
  year: string | null;
  scene: string;
  sense: { word: string; here: string } | null;
  recording: { src: string; reader: string } | null;
}

export const lines = data.lines as FirstLine[];

/** The line of a lesson. Most lessons have none. */
export const lineOf = (lesson: number) => lines.find((line) => line.lesson === lesson);

/** The lines that a learner can already reach through a lesson. The shelf page exists only when there are some. */
export const publicLines = (lessons: readonly number[] = data.publicLessons) =>
  lines.filter(({ lesson }) => lessons.includes(lesson));

/** The line without stress marks, except on a word that another stress would turn into another word. */
export const plainText = ({ stressed, homographs }: Pick<FirstLine, 'stressed' | 'homographs'>) =>
  stressed.replace(/[\p{L}\u0301'’]+/gu, (word) => {
    const bare = word.replaceAll('\u0301', '');
    return homographs.includes(bare.toLowerCase()) ? word : bare;
  });

/** A line cut out of a longer sentence says so. */
export const withCut = (text: string, cut: FirstLine['cut']) =>
  cut === 'start' ? `[…] ${text}` : cut === 'end' ? `${text} […]` : text;

/** Splits an English note at its «Ukrainian words», so that the page can mark their language. */
export const noteParts = (note: string) =>
  note
    .split(/(«[^»]+»)/)
    .filter(Boolean)
    .map((text) => ({ text, uk: text.startsWith('«') }));
