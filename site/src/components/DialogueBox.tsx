import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  getPageClipPlayer,
  isPlayableAudioUrl,
  validateClipBounds,
  type ClipBounds,
} from '../lib/audio/clip-playback';
import { useBakedActivityIsUkrainian } from '../lib/i18n/useChromeLocale';
import {
  ClipCredit,
  getSharedClipCredit,
  PlaybackIcon,
  resolveFallbackEpisodeHref,
} from './ClipPlayer';
import directStyles from './Direct.module.css';
import { WholeConversation, type ItemSound } from './SayWord';
import { ukrainianLang } from './utils';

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
   * @schemaDescription Optional English support for this exchange.
   * @ukrainianText false
   */
  translationEn?: string;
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
  /**
   * @schemaDescription Optional clip start time in seconds (requires audioEnd).
   * @ukrainianText false
   */
  audioStart?: number;
  /**
   * @schemaDescription Optional clip end time in seconds (requires audioStart).
   * @ukrainianText false
   */
  audioEnd?: number;
  /**
   * @schemaDescription Optional source programme name credited for a podcast clip.
   * @ukrainianText false
   */
  audioProgramme?: string;
  /**
   * @schemaDescription Optional source episode label credited for a podcast clip.
   * @ukrainianText false
   */
  audioEpisode?: string;
  /**
   * @schemaDescription Optional source episode link for attribution and playback fallback.
   * @ukrainianText false
   */
  audioSourceUrl?: string;
}

interface DialogueBoxProps {
  /**
   * @schemaDescription One recording of the whole dialogue, or false to show only individual line buttons. If omitted, recorded lines can play in sequence.
   * @ukrainianText true
   */
  conversation?: ItemSound | false;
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

interface ResolvedLineAudio {
  url: string;
  bounds: ClipBounds | null;
}

const COPY = {
  en: {
    playDialogue: 'Play dialogue',
    stopDialogue: 'Stop dialogue',
    playLine: (n: number, detail: string) => `Play line ${n}: ${detail}`,
    stopLine: (n: number, detail: string) => `Stop line ${n}: ${detail}`,
    playingLine: (n: number, detail: string) => `Playing line ${n}: ${detail}`,
    error: 'Audio unavailable. Try again.',
    openEpisode: 'Open episode',
  },
  uk: {
    playDialogue: 'Послухати діалог',
    stopDialogue: 'Зупинити діалог',
    playLine: (n: number, detail: string) => `Послухати репліку ${n}: ${detail}`,
    stopLine: (n: number, detail: string) => `Зупинити репліку ${n}: ${detail}`,
    playingLine: (n: number, detail: string) => `Відтворюється репліка ${n}: ${detail}`,
    error: 'Аудіо недоступне. Спробуйте ще раз.',
    openEpisode: 'Відкрити епізод',
  },
};

function formatLineDetail(ex: DialogueExchange): string {
  const speaker = ex.speaker.trim();
  const text = ex.text.trim();
  return speaker ? `${speaker} — ${text}` : text;
}

export default function DialogueBox({
  conversation,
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

  const playableAudio = useMemo<Array<ResolvedLineAudio | null>>(
    () =>
      normalizedExchanges.map((ex) => {
        if (!isPlayableAudioUrl(ex.audioUrl)) return null;
        const boundsCheck = validateClipBounds(ex.audioStart, ex.audioEnd);
        if (!boundsCheck.ok) return null;
        return { url: ex.audioUrl, bounds: boundsCheck.bounds };
      }),
    [normalizedExchanges],
  );
  const hasAnyAudio = playableAudio.some((entry) => entry !== null);

  const playSeqRef = useRef(0);
  const activeTokenRef = useRef<number | null>(null);
  const playingIndexRef = useRef<number | null>(null);
  const playingAllRef = useRef(false);

  const [playingIndex, setPlayingIndex] = useState<number | null>(null);
  const [isPlayingAll, setIsPlayingAll] = useState(false);
  const [statusMessage, setStatusMessage] = useState('');
  const [hasError, setHasError] = useState(false);
  const [errorFallbackHref, setErrorFallbackHref] = useState<string | null>(null);

  const clearLocalState = useCallback(() => {
    playingAllRef.current = false;
    playingIndexRef.current = null;
    activeTokenRef.current = null;
    setPlayingIndex(null);
    setIsPlayingAll(false);
  }, []);

  const stopPlayback = useCallback(() => {
    playSeqRef.current += 1;
    const token = activeTokenRef.current;
    clearLocalState();
    setStatusMessage('');
    setHasError(false);
    setErrorFallbackHref(null);
    if (token !== null) {
      getPageClipPlayer().stop(token);
    }
  }, [clearLocalState]);

  useEffect(() => stopPlayback, [stopPlayback]);

  const startLine = useCallback(
    (index: number, playAll: boolean) => {
      const entry = playableAudio[index];
      const exchange = normalizedExchanges[index];
      if (!entry || !exchange) return;

      const seq = ++playSeqRef.current;
      playingAllRef.current = playAll;
      playingIndexRef.current = index;
      setPlayingIndex(index);
      setIsPlayingAll(playAll);
      setHasError(false);
      setErrorFallbackHref(null);
      setStatusMessage(copy.playingLine(index + 1, formatLineDetail(exchange)));

      const fallbackHref = resolveFallbackEpisodeHref(
        exchange.audioSourceUrl,
        exchange.audioUrl,
        entry.bounds,
      );

      const result = getPageClipPlayer().play(
        {
          url: entry.url,
          start: entry.bounds?.start,
          end: entry.bounds?.end,
        },
        {
          onStateChange: (state) => {
            if (playSeqRef.current !== seq) return;
            if (state === 'playing') {
              setPlayingIndex(index);
              setIsPlayingAll(playingAllRef.current);
              setHasError(false);
              setErrorFallbackHref(null);
              setStatusMessage(copy.playingLine(index + 1, formatLineDetail(exchange)));
            } else if (state === 'error') {
              clearLocalState();
              setHasError(true);
              setErrorFallbackHref(fallbackHref);
              setStatusMessage(copy.error);
            } else {
              // Stopped externally (e.g., another clip on the page started) or finished.
              clearLocalState();
              setStatusMessage('');
            }
          },
          onEnded: () => {
            if (playSeqRef.current !== seq) return;
            if (playAll) {
              const nextIndex = playableAudio.findIndex(
                (item, idx) => idx > index && item !== null,
              );
              if (nextIndex >= 0) {
                startLine(nextIndex, true);
                return;
              }
            }
            clearLocalState();
            setStatusMessage('');
          },
        },
      );

      if (result.ok && playSeqRef.current === seq) {
        activeTokenRef.current = result.token;
      }
    },
    [clearLocalState, copy, normalizedExchanges, playableAudio],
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
    const firstPlayable = playableAudio.findIndex((entry) => entry !== null);
    if (firstPlayable >= 0) {
      startLine(firstPlayable, true);
    }
  }, [playableAudio, startLine, stopPlayback]);

  if (normalizedExchanges.length === 0) return null;

  const headerLabel = title || (isUkrainian ? 'Діалог' : 'Dialogue');
  const speakers = Array.from(new Set(normalizedExchanges.map((ex) => ex.speaker.trim())));
  const leftSpeakers = new Set(speakers.filter((_, index) => index % 2 === 0));
  const sharedCredit = getSharedClipCredit(normalizedExchanges.flatMap((ex, index) =>
    playableAudio[index] ? [{
      programme: ex.audioProgramme,
      episode: ex.audioEpisode,
      sourceUrl: ex.audioSourceUrl,
    }] : [],
  ));

  return (
    <div className={directStyles.dialogueContainer}>
      {!usesLegacyLine &&
        (conversation !== false && (conversation || hasAnyAudio) ? (
          <div className={directStyles.dialogueHeader}>
            <h3 className={directStyles.dialogueTitle}>{headerLabel}</h3>
            {conversation ? <WholeConversation {...conversation} isUkrainian={isUkrainian} /> : <button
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
            </button>}
          </div>
        ) : (
          <h3 className={directStyles.dialogueTitle}>{headerLabel}</h3>
        ))}
      <div className={directStyles.dialogueExchanges}>
        {normalizedExchanges.map((ex, i) => {
          const isLeft = leftSpeakers.has(ex.speaker.trim());
          const lineAudio = playableAudio[i];
          const isLinePlaying = playingIndex === i;
          const detail = formatLineDetail(ex);
          const hasCredit = Boolean(
            ex.audioProgramme || ex.audioEpisode || ex.audioSourceUrl,
          );
          const translation = ex.translationEn && (
            <div className={directStyles.dialogueTranslation} lang="en">
              {ex.translationEn}
            </div>
          );
          return (
            <div
              key={i}
              className={`${directStyles.dialogueBubble} ${
                isLeft
                  ? directStyles.dialogueBubbleLeft
                  : directStyles.dialogueBubbleRight
              }${lineAudio ? ` ${directStyles.dialogueBubbleWithAudio}` : ''}${
                isLinePlaying ? ` ${directStyles.dialogueBubblePlaying}` : ''
              }`}
            >
              {lineAudio ? (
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
                    <div className={directStyles.dialogueText} lang={ukrainianLang(ex.text)}>{ex.text}</div>
                    {translation}
                    {!sharedCredit && hasCredit && (
                      <ClipCredit
                        programme={ex.audioProgramme}
                        episode={ex.audioEpisode}
                        sourceUrl={ex.audioSourceUrl ?? lineAudio.url}
                        bounds={lineAudio.bounds}
                      />
                    )}
                  </div>
                </div>
              ) : (
                <>
                  <div className={directStyles.dialogueSpeaker}>
                    {ex.emoji && <span>{ex.emoji} </span>}
                    {ex.speaker}
                  </div>
                  <div className={directStyles.dialogueText} lang={ukrainianLang(ex.text)}>{ex.text}</div>
                  {translation}
                </>
              )}
              {usesLegacyLine && en && (
                <div className={directStyles.dialogueTranslation}>{en}</div>
              )}
            </div>
          );
        })}
      </div>
      {hasAnyAudio && (
        <div
          role="status"
          aria-live="polite"
          className={hasError ? directStyles.dialogueAudioError : directStyles.srOnly}
        >
          <span>{statusMessage}</span>
          {hasError && errorFallbackHref && (
            <>
              {' '}
              <a
                className={directStyles.clipErrorLink}
                href={errorFallbackHref}
                target="_blank"
                rel="noopener noreferrer"
              >
                {copy.openEpisode}
              </a>
            </>
          )}
        </div>
      )}
      {!usesLegacyLine && en && (
        <div
          className={directStyles.dialogueTranslation}
          style={{ whiteSpace: 'pre-line' }}
        >
          {en}
        </div>
      )}
      {sharedCredit && <ClipCredit {...sharedCredit} bounds={null} />}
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
