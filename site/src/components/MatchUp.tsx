/**
 * Site compatibility shim. The source implementation is versioned in
 * @learn-ukrainian/activity-kit; these declarations retain lesson-schema input.
 */
import type { ReactNode } from 'react';
import KitMatchUp from '../../../packages/activity-kit/src/components/MatchUp';
import { isA1ActivityPage, useActivityIsUkrainian } from '../lib/i18n/useChromeLocale';
import ActivityHelp from './ActivityHelp';
import { playSound } from './SayWord';

export interface MatchPair {
  /**
   * @schemaDescription Left value consumed by this component.
   * @ukrainianText true
   */
  left: string;
  /**
   * @schemaDescription Right value consumed by this component.
   * @ukrainianText true
   */
  right: string;
  lemmaId?: string;
  /**
   * Feedback shown on a wrong attempt to match this pair's left item.
   * Absent on every existing module, which keeps today's rendering.
   * @schemaDescription Feedback explaining why this pair's left item matches its right item.
   * @ukrainianText true
   */
  why?: string;
}

export interface MatchUpProps {
  /**
   * @schemaDescription Recordings by left item; a left tile plays when it is tapped.
   * @ukrainianText false
   */
  sounds?: Record<string, string>;
  /**
   * @schemaDescription Keeps labels, help and feedback in English whatever the site language is, for learners who cannot read Ukrainian yet.
   * @ukrainianText false
   */
  englishOnly?: boolean;
  /**
   * @schemaDescription Pairs value consumed by this component.
   * @ukrainianText true
   */
  pairs: MatchPair[];
  /**
   * @schemaDescription Instruction shown to the learner above the activity.
   * @ukrainianText true
   */
  instruction?: ReactNode;
  /**
   * @schemaDescription UI language flag for Ukrainian labels and feedback.
   * @ukrainianText false
   */
  isUkrainian?: boolean;
  /**
   * @schemaDescription Optional practice-only pair-coding mode.
   * @ukrainianText false
   */
  matchedPairCoding?: 'semantic-four';
  /** Called once after every pair is connected correctly. */
  onComplete?: (correct: boolean) => void;
  onMatch?: (pairIndex: number, rating: 'again' | 'hard' | 'good') => void;
  /** Lets a host lock the board after it has recorded the result. */
  disabled?: boolean;
}

/** Follow site chrome locale toggle; ignore bake-time isUkrainian={false}. */
export default function MatchUp({ sounds, englishOnly = false, ...props }: MatchUpProps) {
  const isUkrainian = useActivityIsUkrainian(props.isUkrainian) && !englishOnly;
  const localizedChrome = englishOnly || isA1ActivityPage()
    ? { help: <ActivityHelp activityType="match-up" isUkrainian={isUkrainian} /> }
    : undefined;
  const board = <KitMatchUp {...props} isUkrainian={isUkrainian} localizedChrome={localizedChrome} />;
  if (!sounds) return board;
  return (
    <div
      onClickCapture={(event) => {
        const tile = (event.target as HTMLElement).closest<HTMLElement>('[data-activity="match-left-tile"]');
        if (tile) playSound(sounds[props.pairs[Number(tile.dataset.originalIndex)].left]);
      }}
    >
      {board}
    </div>
  );
}
