import { useEffect, useState } from 'react';
import PronunciationPlayer from './PronunciationPlayer';
import { CHROME_STRINGS } from '../lib/i18n/chrome';
import type { ChromeLocale } from '../lib/i18n/chrome';
import type { PracticeRating } from '../lib/lexicon/srs';

export interface PracticeFlashcardData {
  front: string;
  /**
   * @schemaDescription Source lemma used for pronunciation playback.
   * @ukrainianText true
   */
  pronunciationLemma?: string;
  pronunciationSide?: 'front' | 'back';
  back: string;
  subtitle?: string;
  tag?: string;
  tagColor?: string;
  /** P0-4: heritage as a text chip on the back — color stays a secondary channel. */
  heritageLabel?: string;
}

export interface PracticeFlashcardProps {
  card: PracticeFlashcardData;
  ratingLabels: Record<PracticeRating, { uk: string; en: string }>;
  intervalPreviews: Record<PracticeRating, string>;
  onRate(rating: PracticeRating): void;
  /** Pure chrome locale for rating-button labels (#5503). */
  chromeLocale: ChromeLocale;
  /** Audio fallback behavior when pronunciation clip or manifest is unavailable (#8378). */
  audioFallback?: 'speech' | 'hide' | 'disable';
}

type ManualFlashcardProps = Pick<PracticeFlashcardProps, 'card' | 'chromeLocale' | 'audioFallback'> & {
  ratingLabels?: never;
  intervalPreviews?: never;
  onRate?: never;
  onAdvance(): void;
};

const RATING_ORDER: PracticeRating[] = ['again', 'hard', 'good', 'easy'];

export default function PracticeFlashcard({
  card,
  ratingLabels,
  intervalPreviews,
  onRate,
  onAdvance,
  chromeLocale,
  audioFallback = 'speech',
}: (PracticeFlashcardProps & { onAdvance?: never }) | ManualFlashcardProps) {
  const [flipped, setFlipped] = useState(false);
  const [rated, setRated] = useState(false);

  useEffect(() => {
    setFlipped(false);
    setRated(false);
  }, [card.front, card.back]);

  const tapLabel = CHROME_STRINGS[chromeLocale]['practice.tapToFlip'];
  const rateRecallLabel = CHROME_STRINGS[chromeLocale]['practice.rateRecall'];
  const flipHint = CHROME_STRINGS[chromeLocale]['practice.flipHint'];
  const rateAfterFlipHint = CHROME_STRINGS[chromeLocale]['practice.rateAfterFlipHint'];
  const keyShortcutWord = CHROME_STRINGS[chromeLocale]['practice.keyShortcutWord'];
  const intervalPrefix = CHROME_STRINGS[chromeLocale]['practice.intervalPrefix'];
  const pronunciationSide = card.pronunciationSide ?? 'front';

  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if (rated) return;
      if (event.altKey || event.ctrlKey || event.metaKey) return;
      // Never steal keys from text-entry controls (typing 'a' must not rate).
      const target = event.target as HTMLElement | null;
      if (target?.closest?.('input, textarea, select, [contenteditable="true"]')) return;
      const key = event.key.toLowerCase();
      // Space/Enter activate whatever control holds focus (button, link, the card
      // itself) — let that native activation happen instead of double-handling it here.
      const activatesControl = key === ' ' || key === 'enter';
      if (activatesControl && target?.closest?.('button, a, [role="button"], [role="link"]')) return;
      if (!flipped && (key === ' ' || key === 'enter')) {
        event.preventDefault();
        setFlipped(true);
        return;
      }
      if (!flipped || !onRate) return;
      const rating =
        key === 'a' || key === '1'
          ? 'again'
          : key === 'h' || key === '2'
            ? 'hard'
            : key === 'g' || key === '3'
              ? 'good'
              : key === 'e' || key === '4'
                ? 'easy'
                : null;
      if (!rating) return;
      event.preventDefault();
      setRated(true);
      onRate(rating);
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [flipped, rated, onRate]);

  const handleFlip = () => {
    if (rated) return;
    setFlipped((value) => !value);
  };

  const handleRate = (rating: PracticeRating) => {
    if (!flipped || rated || !onRate) return;
    setRated(true);
    onRate(rating);
  };

  return (
    <>
      <div
        className={`flashcard${flipped ? ' flipped' : ''}`}
        data-activity="flashcard"
        data-flipped={flipped ? 'true' : 'false'}
        data-rated={rated ? 'true' : 'false'}
        onClick={handleFlip}
        onKeyDown={(event) => {
          if (rated) return;
          if (event.key === 'Enter' || event.key === ' ') {
            event.preventDefault();
            handleFlip();
          }
        }}
        role="button"
        tabIndex={rated ? -1 : 0}
        aria-label={flipped ? `${card.back} — ${tapLabel}` : `${card.front} — ${tapLabel}`}
      >
        <div className="flashcard-inner">
          <div className="flashcard-front">
            <span className="flashcard-word" lang={card.pronunciationLemma && (pronunciationSide === 'front' ? 'uk' : 'en')}>{card.front}</span>
            {card.subtitle && !card.pronunciationLemma && <span className="flashcard-subtitle">{card.subtitle}</span>}
            {card.tag && (
              <span
                className="flashcard-tag"
                style={card.tagColor ? { background: card.tagColor, color: 'white' } : undefined}
              >
                {card.tag}
              </span>
            )}
            {!flipped && <span className="flashcard-flip-hint">{pronunciationSide === 'back' ? tapLabel : flipHint}</span>}
          </div>
          <div className="flashcard-back">
            <span className="flashcard-word" lang={card.pronunciationLemma && (pronunciationSide === 'back' ? 'uk' : 'en')}>{card.back}</span>
            {card.subtitle && !card.pronunciationLemma && <span className="flashcard-subtitle">{card.subtitle}</span>}
            {(card.tag || card.heritageLabel) && (
              <span className="flashcard-back-tags">
                {card.tag && (
                  <span
                    className="flashcard-tag"
                    style={card.tagColor ? { background: card.tagColor, color: 'white' } : undefined}
                  >
                    {card.tag}
                  </span>
                )}
                {card.heritageLabel && (
                  <span
                    className="flashcard-heritage-chip"
                    style={card.tagColor ? { borderColor: card.tagColor } : undefined}
                  >
                    {card.heritageLabel}
                  </span>
                )}
              </span>
            )}
          </div>
        </div>
      </div>
      {card.pronunciationLemma && (pronunciationSide === 'front' || flipped) && (
        <div className="flashcard-pronunciation" style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '0.5rem' }}>
          {card.subtitle && <span className="flashcard-subtitle">{card.subtitle}</span>}
          <PronunciationPlayer lemma={card.pronunciationLemma} locale={chromeLocale} fallback={audioFallback} />
        </div>
      )}
      {onAdvance ? (
        <button type="button" className="btn btn-accent" disabled={!flipped} onClick={onAdvance}>
          {CHROME_STRINGS[chromeLocale]['practice.next']}
        </button>
      ) : (
        <div
          className="lexicon-rating-bar rating-bar"
          role="group"
          aria-label={rateRecallLabel}
          data-revealed={flipped ? 'true' : 'false'}
          data-locked={rated ? 'true' : 'false'}
        >
          {!flipped && <p className="rating-bar-hint">{rateAfterFlipHint}</p>}
          {RATING_ORDER.map((rating, index) => (
            <button
              type="button"
              key={rating}
              className="rate-btn"
              data-rate={rating}
              aria-keyshortcuts={String(index + 1)}
              disabled={!flipped || rated}
              aria-disabled={!flipped || rated}
              onClick={() => handleRate(rating)}
            >
              <span className="rk" aria-label={`${keyShortcutWord} ${index + 1}`}>
                {index + 1}
              </span>
              <span className="rt" lang={chromeLocale}>
                {ratingLabels[rating][chromeLocale]}
              </span>
              {flipped ? (
                <span className="ri">
                  {intervalPrefix} {intervalPreviews[rating]}
                </span>
              ) : null}
            </button>
          ))}
        </div>
      )}
    </>
  );
}
