import { TrueFalseQuestion } from '../../../../packages/activity-kit/src/components/TrueFalse';
import styles from '../../components/Activities.module.css';
import { Spoken, withRecordings } from '../../components/Spoken';
import type { TrueFalseQuestionProps } from '../../components/TrueFalse';

/**
 * The kit's true-or-false question for a beginner, in a lesson that gives every recorded word its button.
 * The kit prints a statement only as text, so the statement stands here and the kit gets none (lesson.css hides its empty
 * line). It prints the feedback as it comes, so that can hold buttons although its type says text.
 */
function TrueFalseAloud({ statement, explanation, optionWhy, ...props }: TrueFalseQuestionProps) {
  const spoken = (text?: string) => (text && <Spoken text={text} />) as string | undefined;
  return (
    <>
      <p className={styles.questionText}><Spoken marks text={statement} /></p>
      <TrueFalseQuestion
        {...props}
        statement=""
        explanation={spoken(explanation)}
        optionWhy={optionWhy?.map(spoken) as [string, string] | undefined}
      />
    </>
  );
}

export default withRecordings(TrueFalseAloud);
