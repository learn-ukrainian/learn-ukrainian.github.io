import { useState } from 'react';
import { TrueFalseQuestion } from '../../../../packages/activity-kit/src/components/TrueFalse';
import styles from '../../components/Activities.module.css';
import { Spoken, withRecordings } from '../../components/Spoken';
import type { TrueFalseQuestionProps } from '../../components/TrueFalse';
import { parseMarkdown } from '../../components/utils';

interface TrueFalseAloudProps extends TrueFalseQuestionProps {
  /** Before the answer the statement is plain print, because another statement of the exercise has no recording. */
  wait?: boolean;
}

/**
 * The kit's true-or-false question for a beginner, in a lesson that gives every recorded word its button.
 * The kit prints a statement only as text, so the statement stands here and the kit gets none (lesson.css hides its empty
 * line). It prints the feedback as it comes, so that can hold buttons although its type says text.
 */
function TrueFalseAloud({ statement, explanation, optionWhy, wait = false, ...props }: TrueFalseAloudProps) {
  const [answered, setAnswered] = useState(false);
  const spoken = (text?: string) => (text && <Spoken text={text} />) as string | undefined;
  return (
    <>
      <p className={styles.questionText}>{wait && !answered ? parseMarkdown(statement) : <Spoken marks text={statement} />}</p>
      {/* The kit does not say when the learner has answered; the first press of one of its two buttons is the answer. */}
      <div onClick={(event) => { if ((event.target as HTMLElement).closest('[data-activity="tf-buttons"] button')) setAnswered(true); }}>
        <TrueFalseQuestion
          {...props}
          statement=""
          explanation={spoken(explanation)}
          optionWhy={optionWhy?.map(spoken) as [string, string] | undefined}
        />
      </div>
    </>
  );
}

export default withRecordings(TrueFalseAloud);
