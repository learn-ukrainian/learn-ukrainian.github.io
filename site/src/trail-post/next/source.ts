import manuscript from '../../data/a1/next/lesson-01/page/lesson.md?raw';
import recordings from '../../data/a1/next/lesson-01/sound/recordings.tsv?raw';

// Keep the author's line numbers for cues, controls and comparison reports.
export const lines = ['', ...manuscript.split(/\r?\n/)];
export const title = (n: number) => lines[n].replace(/^#+ /, '');
export const pages = lines.flatMap((s, i) =>
  s.startsWith('#') && i !== 27 && i !== 1064 ? [i] : [],
);
export const evenings = [1, 409, 657, 861, 1060];
export const eveningOf = (start: number) => evenings.findLastIndex((i) => start >= i);
export type Clip = {
  id: string;
  spoken: string;
  voice: string;
  source: string;
  start?: string;
  end?: string;
};
export const cues: Record<number, Clip[]> = {};
const words = new Map<string, Clip>();
function key(text: string) {
  return text.toLowerCase().replace(/[…!.]/g, '').trim();
}
for (const row of recordings.trim().split(/\r?\n/).slice(1)) {
  const [n, spoken, id, voice, source, start, end] = row.split('\t');
  const clip = { id, spoken, voice, source, start, end };
  (cues[Number(n)] ??= []).push(clip);
  // Only use context-free readings for incidental prose, never a scene or a character.
  if (
    (!id.startsWith('l1-') &&
      !id.startsWith('conversation-') &&
      !id.startsWith('video-') &&
      ![74, 167, 349].includes(+n)) ||
    [248, 258, 316, 618, 619, 726, 754, 776, 1115, 364, 366].includes(+n)
  )
    words.set(key(spoken), clip);
}
export const reading = (text: string) => words.get(key(text));
export function shuffled<T>(values: readonly T[]) {
  const result = [...values];
  for (let i = result.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [result[i], result[j]] = [result[j], result[i]];
  }
  return result;
}
