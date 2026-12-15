import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { useBakedActivityIsUkrainian } from '../lib/i18n/useChromeLocale';
import directStyles from './Direct.module.css';

interface DialogueExchange {
  /**
   * @schemaDescription Speaker value consumed by this component.
   * @ukrainianText true
   */
  speaker: string;
  /**
   * @schemaDescription Text passage shown to the learner.
   * @ukrainianText true
   */
  text: string;
  /**
   * @schemaDescription Emoji value consumed by this component.
   * @ukrainianText false
   */
  emoji?: string;
  /**
   * @schemaDescription Optional playable recording URL for this line, resolved from a locked evidence-pack record.
   * @ukrainianText false
   */
  audioUrl?: string;
}

interface DialogueBoxProps {
  /**
   * @schemaDescription Exchanges value consumed by this component.
   * @ukrainianText true
   */
  exchanges?: DialogueExchange[];
  /**
   * @schemaDescription Legacy Ukrainian line consumed by generated MDX.
   * @ukrainianText true
   */
  uk?: string;
  /**
   * @schemaDescription English support for a legacy line or structured dialogue, where the immersion band permits it.
   * @ukrainianText false
   */
  en?: string;
  /**
   * @schemaDescription Display title shown above the component.
   * @ukrainianText true
   */
  title?: string;
  /**
   * @schemaDescription UI language flag for Ukrainian labels and feedback.
   * @ukrainianText false
   */
  isUkrainian?: boolean;
}

const LOCAL_AUDIO_RE = /^\/(?:[A-Za-z0-9_.-]+\/)*[A-Za-z0-9_.-]+\.(?:mp3|ogg|oga|opus|wav|m4a)$/i;
const UNSAFE_URL_CHARS_RE = /[\s\\\x00-\x1f\x7f]/;

let activeDialogueStop: (() => void) | null = null;

function isPlayableAudioUrl(url: string | undefined): url is string {
  if (typeof url !== 'string' || !url || UNSAFE_URL_CHARS_RE.test(url)) return false;
  if (LOCAL_AUDIO_RE.test(url)) {
    return !url.split('/').some((segment) => segment === '.' || segment === '..');
  }
  try {
    const parsed = new URL(url);
    return parsed.protocol === 'https:' && Boolean(parsed.hostname) && !parsed.username && !parsed.password;
  } catch {
    return false;
  }
}

const COPY = {
  en: {
    playDialogue: 'Play dialogue',
    stopDialogue: 'Stop dialogue',
    playLine: (n: number, detail: string) => `Play line ${n}: ${detail}`,
    stopLine: (n: number, detail: string) => `Stop line ${n}: ${detail}`,
    playingLine: (n: number, detail: string) => `Playing line ${n}: ${detail}`,
    error: 'Audio unavailable. Try again.',
  },
  uk: {
    playDialogue: 'Послухати діалог',
    stopDialogue: 'Зупинити діалог',
    playLine: (n: number, detail: string) => `Послухати репліку ${n}: ${detail}`,
    stopLine: (n: number, detail: string) => `Зупинити репліку ${n}: ${detail}`,
    playingLine: (n: number, detail: string) => `Відтворюється репліка ${n}: ${detail}`,
    error: 'Аудіо недоступне. Спробуйте ще раз.',
  },
};

function formatLineDetail(ex: DialogueExchange): string {
  const speaker = ex.speaker.trim();
  const text = ex.text.trim();
  return speaker ? `${speaker} — ${text}` : text;
}

function PlaybackIcon({ playing }: { playing: boolean }) {
  if (playing) {
    return (
      <svg
        width="12"
        height="12"
        viewBox="0 0 12 12"
        fill="currentColor"
        aria-hidden="true"
        focusable="false"
      >
        <rect x="2" y="2" width="8" height="8" rx="1" />
      </svg>
    );
  }
  return (
    <svg
      width="12"
      height="12"
      viewBox="0 0 12 12"
      fill="currentColor"
      aria-hidden="true"
      focusable="false"
    >
      <polygon points="3,1.5 10.5,6 3,10.5" />
    </svg>
  );
}

export default function DialogueBox({
  exchanges,
  uk,
  en,
  title,
  isUkrainian: bakedIsUkrainian,
}: DialogueBoxProps) {
  const isUkrainian = useBakedActivityIsUkrainian(bakedIsUkrainian, true);
  const copy = isUkrainian ? COPY.uk : COPY.en;

  const usesLegacyLine = (!exchanges || exchanges.length === 0) && Boolean(uk);
  const normalizedExchanges = useMemo(
    () =>
      exchanges && exchanges.length > 0
        ? exchanges
        : uk
          ? [legacyLineToExchange(uk)]
          : [],
    [exchanges, uk],
  );

  const playableUrls = useMemo(
    () => normalizedExchanges.map((ex) => (isPlayableAudioUrl(ex.audioUrl) ? ex.audioUrl : null)),
    [normalizedExchanges],
  );
  const hasAnyAudio = playableUrls.some((url) => url !== null);

  const audioRef = useRef<HTMLAudioElement>(null);
  const playSeqRef = useRef(0);
  const playingIndexRef = useRef<number | null>(null);
  const playingAllRef = useRef(false);

  const [playingIndex, setPlayingIndex] = useState<number | null>(null);
  const [isPlayingAll, setIsPlayingAll] = useState(false);
  const [statusMessage, setStatusMessage] = useState('');
  const [hasError, setHasError] = useState(false);

  const stopPlayback = useCallback(() => {
    playSeqRef.current += 1;
    playingAllRef.current = false;
    playingIndexRef.current = null;
    const audio = audioRef.current;
    if (audio) {
      audio.pause();
      try {
        audio.currentTime = 0;
      } catch {
        // Ignore currentTime reset errors on unloaded media elements.
      }
    }
    setPlayingIndex(null);
    setIsPlayingAll(false);
    setStatusMessage('');
    if (activeDialogueStop === stopPlayback) {
      activeDialogueStop = null;
    }
  }, []);

  useEffect(() => stopPlayback, [stopPlayback]);

  const startLine = useCallback(
    (index: number, playAll: boolean) => {
      const url = playableUrls[index];
      const exchange = normalizedExchanges[index];
      const audio = audioRef.current;
      if (!url || !exchange || !audio) return;

      if (activeDialogueStop && activeDialogueStop !== stopPlayback) {
        activeDialogueStop();
      }
      activeDialogueStop = stopPlayback;

      const seq = ++playSeqRef.current;
      playingAllRef.current = playAll;
      playingIndexRef.current = index;
      setPlayingIndex(index);
      setIsPlayingAll(playAll);
      setHasError(false);
      setStatusMessage(copy.playingLine(index + 1, formatLineDetail(exchange)));

      audio.pause();
      if (audio.getAttribute('src') !== url) {
        audio.src = url;
      }
      try {
        audio.currentTime = 0;
      } catch {
        // Ignore currentTime reset errors before metadata loads.
      }

      const result = audio.play();
      if (result && typeof result.catch === 'function') {
        result.catch(() => {
          if (playSeqRef.current !== seq) return;
          stopPlayback();
          setHasError(true);
          setStatusMessage(copy.error);
        });
      }
    },
    [copy, normalizedExchanges, playableUrls, stopPlayback],
  );

  const handleLineClick = useCallback(
    (index: number) => {
      if (playingIndexRef.current === index) {
        stopPlayback();
      } else {
        startLine(index, false);
      }
    },
    [startLine, stopPlayback],
  );

  const handlePlayAllClick = useCallback(() => {
    if (playingAllRef.current) {
      stopPlayback();
      return;
    }
    const firstPlayable = playableUrls.findIndex((url) => url !== null);
    if (firstPlayable >= 0) {
      startLine(firstPlayable, true);
    }
  }, [playableUrls, startLine, stopPlayback]);

  const handleEnded = useCallback(() => {
    const seq = playSeqRef.current;
    const current = playingIndexRef.current;
    if (playingAllRef.current && current !== null) {
      const nextIndex = playableUrls.findIndex((url, idx) => idx > current && url !== null);
      if (nextIndex >= 0 && playSeqRef.current === seq) {
        startLine(nextIndex, true);
        return;
      }
    }
    stopPlayback();
  }, [playableUrls, startLine, stopPlayback]);

  const handleError = useCallback(() => {
    if (playingIndexRef.current === null) return;
    stopPlayback();
    setHasError(true);
    setStatusMessage(copy.error);
  }, [copy.error, stopPlayback]);

  if (normalizedExchanges.length === 0) return null;

  const headerLabel =
    title || (isUkrainian ? 'Діалог' : 'Dialogue');

  return (
    <div className={directStyles.dialogueContainer}>
      {!usesLegacyLine && (
        hasAnyAudio ? (
          <div className={directStyles.dialogueHeader}>
            <h3 className={directStyles.dialogueTitle}>{headerLabel}</h3>
            <button
              type="button"
              className={`${directStyles.dialoguePlayAllBtn} ${
                isPlayingAll ? directStyles.dialoguePlayAllBtnActive : ''
              }`}
              onClick={handlePlayAllClick}
              aria-pressed={isPlayingAll}
              aria-label={isPlayingAll ? copy.stopDialogue : copy.playDialogue}
            >
              <PlaybackIcon playing={isPlayingAll} />
              <span>{isPlayingAll ? copy.stopDialogue : copy.playDialogue}</span>
            </button>
          </div>
        ) : (
          <h3 className={directStyles.dialogueTitle}>{headerLabel}</h3>
        )
      )}
      <div className={directStyles.dialogueExchanges}>
        {normalizedExchanges.map((ex, i) => {
          const isEven = i % 2 === 0;
          const lineUrl = playableUrls[i];
          const isLinePlaying = playingIndex === i;
          const detail = formatLineDetail(ex);
          return (
            <div
              key={i}
              className={`${directStyles.dialogueBubble} ${
                isEven
                  ? directStyles.dialogueBubbleLeft
                  : directStyles.dialogueBubbleRight
              }${lineUrl ? ` ${directStyles.dialogueBubbleWithAudio}` : ''}${
                isLinePlaying ? ` ${directStyles.dialogueBubblePlaying}` : ''
              }`}
            >
              {lineUrl ? (
                <div className={directStyles.dialogueBubbleRow}>
                  <button
                    type="button"
                    className={`${directStyles.dialogueLinePlayBtn} ${
                      isLinePlaying ? directStyles.dialogueLinePlayBtnActive : ''
                    }`}
                    onClick={() => handleLineClick(i)}
                    aria-pressed={isLinePlaying}
                    aria-label={
                      isLinePlaying
                        ? copy.stopLine(i + 1, detail)
                        : copy.playLine(i + 1, detail)
                    }
                  >
                    <PlaybackIcon playing={isLinePlaying} />
                  </button>
                  <div className={directStyles.dialogueBubbleBody}>
                    <div className={directStyles.dialogueSpeaker}>
                      {ex.emoji && <span>{ex.emoji} </span>}
                      {ex.speaker}
                    </div>
                    <div className={directStyles.dialogueText}>{ex.text}</div>
                  </div>
                </div>
              ) : (
                <>
                  <div className={directStyles.dialogueSpeaker}>
                    {ex.emoji && <span>{ex.emoji} </span>}
                    {ex.speaker}
                  </div>
                  <div className={directStyles.dialogueText}>{ex.text}</div>
                </>
              )}
              {usesLegacyLine && en && <div className={directStyles.dialogueTranslation}>{en}</div>}
            </div>
          );
        })}
      </div>
      {hasAnyAudio && (
        <>
          <div
            role="status"
            aria-live="polite"
            className={hasError ? directStyles.dialogueAudioError : directStyles.srOnly}
          >
            {statusMessage}
          </div>
          <audio
            ref={audioRef}
            preload="none"
            hidden
            onEnded={handleEnded}
            onError={handleError}
          />
        </>
      )}
      {!usesLegacyLine && en && (
        <div className={directStyles.dialogueTranslation} style={{ whiteSpace: 'pre-line' }}>
          {en}
        </div>
      )}
    </div>
  );
}

function legacyLineToExchange(line: string): DialogueExchange {
  const [speaker, ...rest] = line.split(':');
  const text = rest.join(':').trim();
  if (!text) {
    return { speaker: '', text: line };
  }
  return { speaker: speaker.trim(), text };
}
