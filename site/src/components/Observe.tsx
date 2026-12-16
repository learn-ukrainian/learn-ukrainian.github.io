import React, { useState } from 'react';
import { useBakedActivityIsUkrainian } from '../lib/i18n/useChromeLocale';
import styles from './Activities.module.css';
import ActivityHelp from './ActivityHelp';
import ClipPlayer from './ClipPlayer';
import { parseMarkdown } from './utils';

type AudioCredit = { text: string; url: string };

/** One practice task: an optional in-place clip from the locked evidence pack. */
export interface PracticeItem {
  audio?: { src: string; credit?: AudioCredit; audioStart?: number; audioEnd?: number };
  /** @schemaDescription Engine-bound closing reading. One Check reveals all models and sound cues after the spoken attempt. */
  closingRead?: boolean;
  /** @schemaDescription Plan-owned flag. Only guided rows show the clip credit before Check. */
  guided?: boolean;
  /** @schemaDescription Engine-set flag for a comparison clip: its player and credit appear only after Check, with the model. */
  afterCheck?: boolean;
}

interface ObserveProps {
  /**
   * @schemaDescription Instruction shown to the learner above the activity.
   * @ukrainianText true
   */
  instruction?: string;
  /**
   * @schemaDescription Examples value consumed by this component.
   * @ukrainianText true
   */
  examples: string[];
  /**
   * @schemaDescription Prompt shown to guide the learner response.
   * @ukrainianText true
   */
  prompt?: string;
  /**
   * @schemaDescription Nested MDX content rendered inside the component.
   * @ukrainianText false
   */
  children?: React.ReactNode;
}

export function ObserveActivity({
  examples,
  prompt = 'What pattern do you notice?',
  instruction,
}: ObserveProps) {
  return (
    <div className={styles.observeContainer}>
      {instruction && (
        <p className={styles.instruction}>
          <strong>{instruction}</strong>
        </p>
      )}
      <div className={styles.observeExamples}>
        {examples.map((example, idx) => (
          <div key={idx} className={styles.observeExample}>
            <span className={styles.exampleNumber}>{idx + 1}.</span>
            <span>{parseMarkdown(example)}</span>
          </div>
        ))}
      </div>

      <div className={styles.observePrompt}>
        <span className={styles.observeIcon}>🔎</span>
        <span>{prompt}</span>
      </div>
    </div>
  );
}

interface PracticeProps {
  examples: string[];
  practice: PracticeItem[];
  prompt?: string;
  instruction?: string;
  isUkrainian: boolean;
}

/** Numbered tasks whose model (the example) stays hidden until the learner asks to check. */
export function PracticeActivity({ examples, practice, prompt, instruction, isUkrainian }: PracticeProps) {
  const [checked, setChecked] = useState<Set<number>>(new Set());
  const checkLabel = isUkrainian ? 'Перевірити' : 'Check';
  const closingRead = practice.length === examples.length && practice.length > 0 &&
    practice.every(row => row.closingRead === true && row.afterCheck === true);

  return (
    <div className={styles.observeContainer}>
      {instruction && (
        <p className={styles.instruction}>
          <strong>{instruction}</strong>
        </p>
      )}
      <ol className={styles.practiceItems}>
        {examples.map((example, idx) => {
          const item = practice[idx];
          const audio = item?.audio;
          const guided = item?.guided === true;
          const afterCheck = item?.afterCheck === true;
          // One spoken attempt covers the whole closing list. Ordinary tasks stay independent.
          const checkIndex = closingRead ? 0 : idx;
          const shown = checked.has(checkIndex);
          if (closingRead && !shown && idx !== 0) return null;
          const label = isUkrainian ? `Запис ${idx + 1}` : `Clip ${idx + 1}`;
          const credit = audio?.credit && (
            <small><a href={audio.credit.url}>{audio.credit.text}</a></small>
          );
          const player = (withCredit: boolean) => audio && (
            <div className={styles.mediaChoice} data-activity="practice-clip">
              {closingRead ? (
                <ClipPlayer audioUrl={audio.src} audioStart={audio.audioStart} audioEnd={audio.audioEnd}
                  label={label} sourceEpisode={audio.credit?.text} sourceUrl={audio.credit?.url}
                  isUkrainian={isUkrainian} />
              ) : (
                <>
                  <audio controls preload="none" src={audio.src} aria-label={label} />
                  {withCredit && credit}
                </>
              )}
            </div>
          );
          return (
            <li key={idx} className={styles.practiceItem} data-activity="practice-item">
              {(!closingRead || shown) && <span className={styles.exampleNumber}>{idx + 1}.</span>}
              {!afterCheck && player(guided)}
              {shown ? (
                <>
                  <span className={styles.practiceModel} data-activity="practice-model">{parseMarkdown(example)}</span>
                  {afterCheck ? player(true) : !guided && credit}
                </>
              ) : (
                <button
                  type="button"
                  className={styles.revealButton}
                  onClick={() => setChecked(prev => new Set(prev).add(checkIndex))}
                >
                  {checkLabel}
                </button>
              )}
            </li>
          );
        })}
      </ol>
      {prompt && (!closingRead || checked.has(0)) && (
        <div className={styles.observePrompt}>
          <span className={styles.observeIcon}>🔎</span>
          <span>{prompt}</span>
        </div>
      )}
    </div>
  );
}

interface ObserveBlockProps {
  /**
   * @schemaDescription Instruction shown to the learner above the activity.
   * @ukrainianText true
   */
  instruction?: string;
  /**
   * @schemaDescription Examples value consumed by this component. With practice, each example is the model answer of its task and stays hidden until the learner checks it.
   * @ukrainianText true
   */
  examples?: string[];
  /**
   * @schemaDescription Prompt shown to guide the learner response.
   * @ukrainianText true
   */
  prompt?: string;
  /**
   * @schemaDescription Optional engine-supplied practice tasks, one per example in order. Each may carry a locked pack audio clip. Its credit appears after Check unless the plan marks the row as guided. An afterCheck clip appears, with its credit, only after Check.
   * @ukrainianText false
   */
  practice?: PracticeItem[];
  /**
   * @schemaDescription Nested MDX content rendered inside the component.
   * @ukrainianText false
   */
  children?: React.ReactNode;
  /**
   * @schemaDescription UI language flag for Ukrainian labels and feedback.
   * @ukrainianText false
   */
  isUkrainian?: boolean;
}

export default function Observe({
  examples,
  prompt,
  instruction,
  practice,
  children,
  isUkrainian: bakedIsUkrainian,
}: ObserveBlockProps) {
  const isUkrainian = useBakedActivityIsUkrainian(bakedIsUkrainian);
  const isPractice = Boolean(examples && practice);
  const headerLabel = isPractice
    ? (isUkrainian ? 'Практика' : 'Practice')
    : (isUkrainian ? 'Спостережіть' : 'Observe First');

  return (
    <div className={styles.activityContainer}>
      <div className={styles.activityHeader}>
        <span className={styles.activityIcon}>{isPractice ? '✍️' : '🔎'}</span>
        <span>{headerLabel}</span>
        <ActivityHelp activityType={isPractice ? 'practice' : 'observe'} isUkrainian={isUkrainian} />
      </div>
      <div className={styles.activityContent}>
        {examples && practice ? (
          <PracticeActivity
            examples={examples}
            practice={practice}
            instruction={instruction}
            prompt={prompt}
            isUkrainian={isUkrainian}
          />
        ) : examples ? (
          <ObserveActivity
            examples={examples}
            instruction={instruction}
            prompt={prompt || (isUkrainian ? 'Який шаблон ви помітили?' : 'What pattern do you notice?')}
          />
        ) : (
          <>
            {instruction && (
              <p className={styles.instruction}>
                <strong>{instruction}</strong>
              </p>
            )}
            {children}
          </>
        )}
      </div>
    </div>
  );
}
