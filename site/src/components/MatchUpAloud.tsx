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
}

/**
 * The site's matching exercise for a beginner: a left tile plays its recording, and labels stay English.
 * `MatchUp` itself has to keep the same settings as its original in the activity kit.
 */
export default function MatchUpAloud({ sounds, pairs, instruction }: MatchUpAloudProps) {
  return (
    <div
      onClickCapture={(event) => {
        const tile = (event.target as HTMLElement).closest<HTMLElement>('[data-activity="match-left-tile"]');
        if (tile) playSound(sounds[pairs[Number(tile.dataset.originalIndex)].left]);
      }}
    >
      <KitMatchUp pairs={pairs} instruction={instruction} isUkrainian={false} localizedChrome={{ help: <ActivityHelp activityType="match-up" isUkrainian={false} /> }} />
    </div>
  );
}
