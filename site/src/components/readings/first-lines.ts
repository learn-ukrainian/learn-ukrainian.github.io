/** The real Ukrainian lines of the A1+ course. The data lives only in first-lines.json. */
import data from '../../data/readings/first-lines.json';

export type FirstLineRecord = {
  id: string;
  lesson: number;
  /** The sentence of the source goes on before ("start") or after ("end") the line. */
  cut: 'start' | 'end' | null;
  text: string;
  stressed: string;
  /** Words, in small letters, whose stress decides the meaning. Their mark always shows. */
  homographs: string[];
  author: string;
  work: string;
  translator: string | null;
  year: string | null;
  scene: string;
  sense: { word: string; here: string } | null;
  /** Address of a real recording. Without one there is no play button. */
  recording: string | null;
};

const STRESS = '\u0301';

export const firstLines: FirstLineRecord[] = [...(data.lines as FirstLineRecord[])].sort(
  (a, b) => a.lesson - b.lesson,
);

export function firstLine(id: string): FirstLineRecord {
  const line = firstLines.find((item) => item.id === id);
  if (!line) throw new Error(`No line "${id}" in site/src/data/readings/first-lines.json`);
  return line;
}

/** The line as first shown: no stress marks, except on homographs. */
export function plainText({ stressed, homographs }: Pick<FirstLineRecord, 'stressed' | 'homographs'>): string {
  return stressed.replace(/[\p{L}\u0301'’-]+/gu, (word) => {
    const plain = word.replaceAll(STRESS, '');
    return homographs.includes(plain.toLowerCase()) ? word : plain;
  });
}

/**
 * The shelf page stays unpublished until the lines are approved: it exists in the development
 * server, and in a build only with LU_FIRST_LINES=1. To publish it, list and link it, and drop this gate.
 */
export function shelfPaths(dev: boolean, flag: string | undefined) {
  return dev || flag === '1' ? [{ params: { shelf: 'first-lines' } }] : [];
}
