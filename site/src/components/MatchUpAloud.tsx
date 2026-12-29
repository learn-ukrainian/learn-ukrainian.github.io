import { useMemo, useState } from 'react';
import KitMatchUp from '../../../packages/activity-kit/src/components/MatchUp';
import ActivityHelp from './ActivityHelp';
import { Spoken, useRecordings, withRecordings } from './Spoken';
import type { MatchUpProps } from './MatchUp';
import { recordingOf } from './phrases';
import { playSound, WordRow, type ItemSound } from './SayWord';

export interface MatchUpAloudProps extends Pick<MatchUpProps, 'pairs' | 'instruction'> {
  /**
   * @schemaDescription Recordings by left item; a left tile plays when it is tapped.
   * @ukrainianText false
   */
  sounds: Record<string, string>;
  /**
   * @schemaDescription Recordings of whole answers by right item; one plays when its pair is right.
   * @ukrainianText false
   */
  whole?: Record<string, string>;
}

/**
 * The site's matching exercise for a beginner: a left tile plays its recording, a right pair the recording of its
 * whole answer where the lesson has one, and labels stay English.
 * `MatchUp` itself has to keep the same settings as its original in the activity kit.
 */
function MatchUpAloud({ sounds, whole, pairs, instruction }: MatchUpAloudProps) {
  const recordings = useRecordings();
  const [done, setDone] = useState(false);
  // The kit prints `why` as it comes, so it can hold buttons although its type says text. The board starts again when it
  // gets other pairs, so these must stay the same ones.
  const shown = useMemo(() => recordings ? pairs.map(({ why, ...pair }) => (
    { ...pair, why: why && <Spoken text={why} /> as unknown as string }
  )) : pairs, [recordings, pairs]);
  // A matched tile cannot be tapped any more, so a finished board gives all its recordings once again.
  const again = recordings && done ? pairs.flatMap(({ left, right }) => {
    const url = whole?.[right];
    return [
      sounds[left] ? { url: sounds[left], text: left } : recordingOf(left, recordings),
      url ? recordings.find((sound) => sound.url === url) : recordingOf(right, recordings),
    ].filter((sound) => sound?.url) as ItemSound[];
  }).filter((sound, index, all) => all.findIndex(({ url }) => url === sound.url) === index) : [];
  const board = (
    <KitMatchUp pairs={shown} instruction={recordings && typeof instruction === 'string' ? <Spoken text={instruction} choices={pairs.flatMap(({ left, right }) => [left, right])} /> : instruction} {...(recordings && { onComplete: () => setDone(true) })} onMatch={(pair) => playSound(whole?.[pairs[pair].right])} isUkrainian={false} localizedChrome={{ help: <ActivityHelp activityType="match-up" isUkrainian={false} /> }} />
  );
  return (
    <div
      onClickCapture={(event) => {
        const tile = (event.target as HTMLElement).closest<HTMLElement>('[data-activity="match-left-tile"]');
        if (tile) playSound(sounds[pairs[Number(tile.dataset.originalIndex)].left]);
      }}
    >
      {/* Alone it keeps the ids that the published pages have. */}
      {recordings ? <>{board}<WordRow sounds={again} /></> : board}
    </div>
  );
}

export default withRecordings(MatchUpAloud);
