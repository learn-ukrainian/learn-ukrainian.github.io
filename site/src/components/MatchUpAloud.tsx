import KitMatchUp from '../../../packages/activity-kit/src/components/MatchUp';
import ActivityHelp from './ActivityHelp';
import type { MatchUpProps } from './MatchUp';
import { playSound } from './SayWord';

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
export default function MatchUpAloud({ sounds, whole, pairs, instruction }: MatchUpAloudProps) {
  return (
    <div
      onClickCapture={(event) => {
        const tile = (event.target as HTMLElement).closest<HTMLElement>('[data-activity="match-left-tile"]');
        if (tile) playSound(sounds[pairs[Number(tile.dataset.originalIndex)].left]);
      }}
    >
      <KitMatchUp pairs={pairs} instruction={instruction} onMatch={(pair) => playSound(whole?.[pairs[pair].right])} isUkrainian={false} localizedChrome={{ help: <ActivityHelp activityType="match-up" isUkrainian={false} /> }} />
    </div>
  );
}
