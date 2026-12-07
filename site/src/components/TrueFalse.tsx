/**
 * Site compatibility shim. The source implementation is versioned in
 * @learn-ukrainian/activity-kit; these declarations retain lesson-schema input.
 */
import KitTrueFalse, {
  TrueFalseQuestion as KitTrueFalseQuestion,
} from '../../../packages/activity-kit/src/components/TrueFalse';
import { isA1ActivityPage, useActivityIsUkrainian } from '../lib/i18n/useChromeLocale';
import ActivityHelp from './ActivityHelp';

export interface TrueFalseQuestionProps {
  /**
   * @schemaDescription Statement the learner marks true or false.
   * @ukrainianText true
   */
  statement: string;
  /**
   * @schemaDescription Is True value consumed by this component.
   * @ukrainianText false
   */
  isTrue: boolean;
  /**
   * @schemaDescription Feedback explanation shown after the learner answers.
   * @ukrainianText true
   */
  explanation?: string;
  /**
   * Feedback for the learner's pick: `[why_if_true, why_if_false]`. Absent
   * on every existing module, which keeps the single `explanation`.
   * @schemaDescription Feedback for each true/false pick.
   * @ukrainianText true
   */
  optionWhy?: [string, string];
  /**
   * @schemaDescription UI language flag for Ukrainian labels and feedback.
   * @ukrainianText false
   */
  isUkrainian?: boolean;
}

export interface TrueFalseItem {
  /**
   * @schemaDescription Statement the learner marks true or false.
   * @ukrainianText true
   */
  statement: string;
  /**
   * @schemaDescription Is True value consumed by this component.
   * @ukrainianText false
   */
  isTrue: boolean;
  /**
   * @schemaDescription Feedback explanation shown after the learner answers.
   * @ukrainianText true
   */
  explanation?: string;
  /**
   * Feedback for the learner's pick: `[why_if_true, why_if_false]`. Absent
   * on every existing module, which keeps the single `explanation`.
   * @schemaDescription Feedback for each true/false pick.
   * @ukrainianText true
   */
  optionWhy?: [string, string];
}

export interface TrueFalseProps {
  /**
   * @schemaDescription Array of activity items rendered by the component.
   * @ukrainianText true
   */
  items: TrueFalseItem[];
  /**
   * @schemaDescription Instruction shown to the learner above the activity.
   * @ukrainianText true
   */
  instruction?: string;
  /**
   * @schemaDescription UI language flag for Ukrainian labels and feedback.
   * @ukrainianText false
   */
  isUkrainian?: boolean;
  onComplete?: () => void;
}

export function TrueFalseQuestion(props: TrueFalseQuestionProps) {
  const isUkrainian = useActivityIsUkrainian(props.isUkrainian);
  return <KitTrueFalseQuestion {...props} isUkrainian={isUkrainian} />;
}

/** Follow site chrome locale toggle; ignore bake-time isUkrainian={false}. */
export default function TrueFalse(props: TrueFalseProps) {
  const isUkrainian = useActivityIsUkrainian(props.isUkrainian);
  const help = isA1ActivityPage()
    ? <ActivityHelp activityType="true-false" isUkrainian={isUkrainian} />
    : undefined;
  return <KitTrueFalse {...props} isUkrainian={isUkrainian} help={help} />;
}
