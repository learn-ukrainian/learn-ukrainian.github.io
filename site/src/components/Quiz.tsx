import React, { useState, useMemo } from 'react';
import { drawingSize } from './drawingSize';
import styles from './Activities.module.css';
import { parseMarkdown, ukrainianLang, useShuffledChoices } from './utils';
import ActivityHelp from './ActivityHelp';
import ClipPlayer, { ClipCredit, getSharedClipCredit } from './ClipPlayer';
import YouTubeVideo from './YouTubeVideo';
import { Choice, FeedbackSound, Spoken, withRecordings } from './Spoken';
import type { ItemSound } from './SayWord';
import { LOCAL_AUDIO_RE, isPlayableAudioUrl, isSafeExternalUrl } from '../lib/audio/clip-playback';
import {
  chromeFacingBilingual,
  useActivityIsUkrainian,
  useChromeLocale,
} from '../lib/i18n/useChromeLocale';

export interface ChoiceImage {
  kind: 'image';
  src: string;
  alt: string;
  /** Left out for a drawing made for the page itself. */
  credit?: string;
  credit_url?: string;
}

type AudioCredit = { text: string; url: string };
type AudioPlayback = { audioStart?: number; audioEnd?: number; credit?: AudioCredit };

type ChoiceMedia = ChoiceImage
  | ({ kind: 'audio'; src: string } & AudioPlayback)
  | { kind: 'beat'; count: number; position: number };

interface QuizQuestionProps {
  /**
   * @schemaDescription Question value consumed by this component.
   * @ukrainianText true
   */
  question: string;
  /**
   * @schemaDescription Answer options shown to the learner.
   * @ukrainianText true
   */
  options: string[];
  /**
   * @schemaDescription Zero-based index of the correct option.
   * @ukrainianText false
   */
  correctIndex: number;
  /**
   * @schemaDescription Feedback explanation shown after the learner answers.
   * @ukrainianText true
   */
  explanation?: string;
  /**
   * Per-option feedback aligned by index to `options` (before shuffling).
   * Absent on every existing module, which keeps today's single-explanation
   * rendering (V7 content has no per-option `why`).
   * @schemaDescription Feedback for each option, aligned by original index.
   * @ukrainianText true
   */
  optionWhy?: string[];
  /**
   * @schemaDescription UI language flag for Ukrainian labels and feedback.
   * @ukrainianText false
   */
  isUkrainian?: boolean;
  host?: QuizQuestionItem['host'];
  optionMedia?: (ChoiceMedia | null)[];
  hideAudioCredit?: boolean;
  image?: QuizQuestionItem['image'];
  sounds?: ItemSound[];
}

function isAudioHost(host: NonNullable<QuizQuestionItem['host']>) {
  return host.kind === 'audio' ||
    (host.kind === 'video' && isPlayableAudioUrl(host.url) && LOCAL_AUDIO_RE.test(host.url));
}

export function QuizQuestion({
  question, options, correctIndex, explanation, optionWhy, isUkrainian, host, optionMedia, hideAudioCredit, image, sounds,
}: QuizQuestionProps) {
  // Fresh random order after hydration, tracking original indices
  const indexedOptions = useMemo(
    () => options.map((opt, i) => ({ opt, originalIndex: i })),
    [options],
  );
  const { choices: shuffledOptions } = useShuffledChoices(indexedOptions, (o) => o.opt);

  const [selected, setSelected] = useState<number | null>(null);
  const [showResult, setShowResult] = useState(false);

  const handleSelect = (shuffledIndex: number) => {
    if (showResult) return;
    setSelected(shuffledIndex);
    setShowResult(true);
  };

  // Find the shuffled index of the correct answer
  const correctShuffledIndex = shuffledOptions.findIndex(o => o.originalIndex === correctIndex);
  const clipPrefix = isUkrainian ? 'Запис' : 'Clip';
  const hasNumberedClips = indexedOptions.every(({ opt, originalIndex }) => (
    optionMedia?.[originalIndex]?.kind === 'audio' &&
    (opt === `Clip ${originalIndex + 1}` || (Boolean(isUkrainian) && opt === `Запис ${originalIndex + 1}`))
  ));
  const clipsToChoose = optionMedia?.some((media) => media?.kind === 'audio');
  const labels = shuffledOptions.map(({ opt }, index) => hasNumberedClips ? `${clipPrefix} ${index + 1}` : opt);
  const isCorrect = selected === correctShuffledIndex;
  const selectedOriginalIndex = selected !== null ? shuffledOptions[selected].originalIndex : null;
  const chosenWhy = selectedOriginalIndex !== null ? optionWhy?.[selectedOriginalIndex] : undefined;
  const correctWhy = optionWhy?.[correctIndex];

  const correctLabel = isUkrainian ? '✓ Правильно!' : '✓ Correct!';
  const incorrectLabel = isUkrainian ? '✗ Неправильно. Відповідь:' : '✗ Incorrect. The answer is:';
  const hostUrl = host?.url;
  const audioHost = host && isAudioHost(host);
  const videoHost = host?.kind === 'video' && isSafeExternalUrl(hostUrl);

  return (
    <div className={styles.quizQuestion} data-activity="quiz-question">
      <p className={styles.questionText}><Spoken marks text={question} choices={options} answered={showResult} wait={clipsToChoose} /></p>
      {image && <img {...drawingSize(image.src)} src={image.src} alt={image.alt} className={styles.questionImage} />}
      {host && hostUrl && (audioHost || videoHost) && (
        <div data-activity="listening-host">
          {audioHost
            ? <ClipPlayer audioUrl={hostUrl} audioStart={host.audioStart} audioEnd={host.audioEnd}
                label={host.label} sourceEpisode={host.credit?.text ?? host.label} sourceUrl={host.credit?.url}
                isUkrainian={isUkrainian} hideCredit={hideAudioCredit} />
            : <YouTubeVideo url={hostUrl} label={host.label} />}
        </div>
      )}
      <div className={styles.options} data-activity="quiz-options">
        {shuffledOptions.map((item, index) => {
          const media = optionMedia?.[item.originalIndex];
          const label = labels[index];
          const button = (
            <button
              className={`${styles.option} ${showResult
                ? index === correctShuffledIndex
                  ? styles.correct
                  : index === selected
                    ? styles.incorrect
                    : ''
                : ''
                } ${selected === index ? styles.selected : ''}`}
              onClick={() => handleSelect(index)}
              disabled={showResult}
              lang={ukrainianLang(label)}
            >
              {media?.kind === 'image' && (
                <img src={media.src} alt={media.alt === item.opt ? '' : media.alt} loading="lazy" className={styles.choiceImage} />
              )}
              {media?.kind === 'beat' && (
                <span aria-hidden="true">
                  {Array.from({ length: media.count }, (_, beat) => beat + 1 === media.position ? '●' : '○').join(' ')}
                  {' '}
                </span>
              )}
              {parseMarkdown(label)}
            </button>
          );
          const choice = <Choice key={index} text={label} among={options} answered={showResult} isUkrainian={isUkrainian}>{button}</Choice>;
          if (media?.kind === 'audio') {
            return (
              <div key={index} className={styles.mediaChoice}>
                <ClipPlayer audioUrl={media.src} audioStart={media.audioStart} audioEnd={media.audioEnd}
                  label={label} sourceEpisode={media.credit?.text} sourceUrl={media.credit?.url}
                  isUkrainian={isUkrainian} hideCredit={hideAudioCredit} />
                {choice}
              </div>
            );
          }
          if (media?.kind === 'image') {
            return (
              <div key={index} className={styles.mediaChoice}>
                {choice}
                {media.credit && <small><a href={media.credit_url}>{media.credit}</a></small>}
              </div>
            );
          }
          return choice;
        })}
      </div>
      {showResult && (
        <div
          className={`${styles.feedback} ${isCorrect ? styles.feedbackCorrect : styles.feedbackIncorrect}`}
          data-activity="quiz-feedback"
          data-correct={isCorrect ? 'true' : 'false'}
          {...(optionWhy ? { role: 'status' as const, 'aria-live': 'polite' as const } : {})}
        >
          {isCorrect ? correctLabel : (
            <>{incorrectLabel} <span lang={ukrainianLang(options[correctIndex])}><Spoken text={labels[correctShuffledIndex] ?? options[correctIndex]} /></span></>
          )}
          {optionWhy ? (
            <>
              {chosenWhy && (
                <p className={styles.explanation} data-activity="quiz-option-why"><Spoken text={chosenWhy} /></p>
              )}
              {!isCorrect && correctWhy && (
                <p className={styles.explanation} data-activity="quiz-correct-why"><Spoken text={correctWhy} /></p>
              )}
            </>
          ) : (
            explanation && <p className={styles.explanation}><Spoken text={explanation} /></p>
          )}
          <FeedbackSound sounds={sounds} above={[!isCorrect && labels[correctShuffledIndex], ...(optionWhy ? [chosenWhy, !isCorrect && correctWhy] : [explanation])]} />
        </div>
      )}
    </div>
  );
}

interface QuizQuestionItem {
  /**
   * @schemaDescription Recordings shown with the feedback; the first one plays at once.
   * @ukrainianText true
   */
  sounds?: ItemSound[];
  /**
   * @schemaDescription Optional picture shown under the question; alt describes it without giving the answer.
   * @ukrainianText false
   */
  image?: { src: string; alt: string };
  /** @schemaDescription Locked media host with optional audio bounds in seconds and a linked source credit. */
  host?: {
    kind: string;
    url?: string;
    label?: string;
    audioStart?: number;
    audioEnd?: number;
    credit?: AudioCredit;
  };
  /** @schemaDescription Record-derived media aligned to the options in their original order. */
  option_media?: (ChoiceMedia | null)[];
  /**
   * @schemaDescription Question value consumed by this component.
   * @ukrainianText true
   */
  question: string;
  /**
   * @schemaDescription Answer options shown to the learner.
   * @ukrainianText true
   */
  options: Array<{ text: string; correct: boolean }>;
  /**
   * @schemaDescription Feedback explanation shown after the learner answers.
   * @ukrainianText true
   */
  explanation?: string;
  /**
   * Per-option feedback aligned by index to `options`. Absent on V7 content.
   * @schemaDescription Feedback for each option, aligned by original index.
   * @ukrainianText true
   */
  optionWhy?: string[];
}

interface QuizProps {
  /**
   * @schemaDescription Array of questions rendered by the component.
   * @ukrainianText true
   */
  questions?: QuizQuestionItem[];
  /**
   * @schemaDescription Instruction shown to the learner above the activity.
   * @ukrainianText true
   */
  instruction?: string;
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
  /**
   * @schemaDescription Keeps labels, help and feedback in English whatever the site language is, for learners who cannot read Ukrainian yet.
   * @ukrainianText false
   */
  englishOnly?: boolean;
  /**
   * @schemaDescription Keeps labels, help and feedback in Ukrainian whatever the site language is, including during SSR.
   * @ukrainianText false
   */
  ukrainianOnly?: boolean;
}

function Quiz({ questions, instruction, children, isUkrainian: bakedIsUkrainian, englishOnly = false, ukrainianOnly = false }: QuizProps) {
  const liveIsUkrainian = useActivityIsUkrainian(bakedIsUkrainian);
  const liveLocale = useChromeLocale();
  const isUkrainian = ukrainianOnly ? true : englishOnly ? false : liveIsUkrainian;
  const locale = ukrainianOnly ? 'uk' : englishOnly ? 'en' : liveLocale;

  const headerLabel = isUkrainian ? 'Тест' : 'Quiz';
  const audioCredits = questions?.flatMap(({ host, option_media, options }) => [
    ...(host?.url && isAudioHost(host) ? [host.credit] : []),
    ...(option_media ?? []).slice(0, options.length).flatMap((media) =>
      media?.kind === 'audio' ? [media.credit] : [],
    ),
  ]) ?? [];
  const sharedCredit = getSharedClipCredit(audioCredits.map((credit) => ({
    episode: credit?.text,
    sourceUrl: credit?.url,
  })));

  return (
    <div className={styles.activityContainer} data-activity="quiz">
      <div className={styles.activityHeader}>
        <span className={styles.activityIcon}>📝</span>
        <span>{headerLabel}</span>
        <ActivityHelp activityType="quiz" isUkrainian={isUkrainian} />
      </div>
      {chromeFacingBilingual(instruction, locale) && (
        <p className={styles.instruction}><strong><Spoken text={chromeFacingBilingual(instruction, locale)!} choices={questions?.flatMap(({ options }) => options.map(({ text }) => text))} /></strong></p>
      )}
      <div className={styles.activityContent}>
        {questions ? questions.map((item, index) => {
          // Transform options format: {text, correct} -> string[] + correctIndex
          const optionTexts = item.options.map(o => o.text);
          const correctIndex = item.options.findIndex(o => o.correct);
          if (correctIndex < 0) {
            // Graceful degradation — fall back to index 0 so the lesson
            // still renders, but surface the data bug loudly in the
            // browser console so content authors notice it during dev.
            // Server-side validation (in the activity renderer) should
            // catch this before publish, so seeing this warn in prod is
            // a sign that the build pipeline missed a malformed question.
            console.warn(
              `[Quiz] Question "${item.question}" has no option with correct:true. ` +
              `Falling back to index 0. This is a content-data bug — please fix the source.`
            );
          }
          return (
            <QuizQuestion
              key={index}
              question={item.question}
              options={optionTexts}
              correctIndex={correctIndex >= 0 ? correctIndex : 0}
              explanation={item.explanation}
              optionWhy={item.optionWhy}
              host={item.host}
              optionMedia={item.option_media}
              image={item.image}
              sounds={item.sounds}
              isUkrainian={isUkrainian}
              hideAudioCredit={Boolean(sharedCredit)}
            />
          );
        }) : children}
        {sharedCredit && <ClipCredit {...sharedCredit} bounds={null} />}
      </div>
    </div>
  );
}

export default withRecordings(Quiz);
