import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  buildMediaFragmentUrl,
  deriveProgrammeName,
  formatClipTimestamp,
  getPageClipPlayer,
  isPlayableAudioUrl,
  isSafeExternalUrl,
  validateClipBounds,
  type ClipBounds,
} from '../lib/audio/clip-playback';
import { useBakedActivityIsUkrainian } from '../lib/i18n/useChromeLocale';
import directStyles from './Direct.module.css';

export interface ClipPlayerProps {
  /**
   * @schemaDescription Playable audio URL (local /audio/... path or HTTPS episode URL).
   * @ukrainianText false
   */
  audioUrl: string;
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
   * @schemaDescription Ukrainian word or line displayed beside the player.
   * @ukrainianText true
   */
  text?: string;
  /**
   * @schemaDescription Optional read-only reference excerpt (for example, the base clip text shown under a slow-version label).
   * @ukrainianText true
   */
  referenceText?: string;
  /**
   * @schemaDescription Optional label introducing referenceText (for example, Reference text from 16-A).
   * @ukrainianText false
   */
  referenceLabel?: string;
  /**
   * @schemaDescription Optional short clip identifier shown on review cards (for example, 15-A).
   * @ukrainianText false
   */
  clipId?: string;
  /**
   * @schemaDescription Optional lesson number shown on review cards.
   * @ukrainianText false
   */
  lesson?: number;
  /**
   * @schemaDescription Source programme name credited for the clip (for example, Ukrainian Lessons Podcast).
   * @ukrainianText false
   */
  sourceProgramme?: string;
  /**
   * @schemaDescription Source episode label credited for the clip (for example, ULP 1-36).
   * @ukrainianText false
   */
  sourceEpisode?: string;
  /**
   * @schemaDescription Source episode link for attribution and playback fallback.
   * @ukrainianText false
   */
  sourceUrl?: string;
  /**
   * @schemaDescription Optional accessible label describing the clip when text is omitted.
   * @ukrainianText false
   */
  label?: string;
  /**
   * @schemaDescription Display mode: inline for single words/phrases, card for standalone or preview clips.
   * @ukrainianText false
   */
  variant?: 'inline' | 'card';
  /**
   * @schemaDescription Show formatted clip start and end timestamps beside the credit.
   * @ukrainianText false
   */
  showRange?: boolean;
  /**
   * @schemaDescription UI language flag for Ukrainian labels and feedback.
   * @ukrainianText false
   */
  isUkrainian?: boolean;
}

export type PreviewClipRecord = {
  clip: string;
  lesson: number;
  programme?: string;
  episode: string;
  url: string;
  line: string;
  start: number;
  end: number;
};

const COPY = {
  en: {
    play: (detail: string) => `Play clip: ${detail}`,
    stop: (detail: string) => `Stop clip: ${detail}`,
    playing: (detail: string) => `Playing clip: ${detail}`,
    error: 'Audio could not play here.',
    openEpisode: 'Open episode',
    lessonLabel: (n: number) => `Lesson ${n}`,
    clipCount: (n: number) => (n === 1 ? '1 clip' : `${n} clips`),
    jumpNav: 'Jump to lesson',
  },
  uk: {
    play: (detail: string) => `Послухати фрагмент: ${detail}`,
    stop: (detail: string) => `Зупинити фрагмент: ${detail}`,
    playing: (detail: string) => `Відтворюється фрагмент: ${detail}`,
    error: 'Аудіо не вдалося відтворити тут.',
    openEpisode: 'Відкрити епізод',
    lessonLabel: (n: number) => `Урок ${n}`,
    clipCount: (n: number) => `${n} фрагм.`,
    jumpNav: 'Перейти до уроку',
  },
};

export function PlaybackIcon({ playing }: { playing: boolean }) {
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

export function resolveFallbackEpisodeHref(
  sourceUrl: string | undefined,
  audioUrl: string | undefined,
  bounds: ClipBounds | null,
): string | null {
  const candidate = isSafeExternalUrl(sourceUrl)
    ? sourceUrl
    : isSafeExternalUrl(audioUrl)
      ? audioUrl
      : null;
  if (!candidate) return null;
  return bounds ? buildMediaFragmentUrl(candidate, bounds.start, bounds.end) : candidate;
}

interface ClipCreditSource {
  programme?: string;
  episode?: string;
  sourceUrl?: string;
}

export function getSharedClipCredit(credits: ClipCreditSource[]): ClipCreditSource | undefined {
  const [first] = credits;
  if (!first || !isSafeExternalUrl(first.sourceUrl)) return;
  const programme = first.programme?.trim() || '';
  const episode = first.episode?.trim() || '';
  if (!programme && !episode) return;

  if (credits.every((credit) =>
    (credit.programme?.trim() || '') === programme &&
    (credit.episode?.trim() || '') === episode &&
    credit.sourceUrl === first.sourceUrl
  )) return first;
}

export function ClipCredit({
  programme,
  episode,
  sourceUrl,
  bounds,
  showRange = false,
}: ClipCreditSource & {
  bounds: ClipBounds | null;
  showRange?: boolean;
}) {
  const resolvedProgramme = programme?.trim() || (episode ? deriveProgrammeName(episode) : '');
  const resolvedEpisode = episode?.trim() || '';
  const safeHref = isSafeExternalUrl(sourceUrl)
    ? bounds
      ? buildMediaFragmentUrl(sourceUrl, bounds.start, bounds.end)
      : sourceUrl
    : null;

  if (!resolvedProgramme && !resolvedEpisode && !safeHref && !(showRange && bounds)) {
    return null;
  }

  return (
    <div className={directStyles.clipCredit}>
      {resolvedProgramme && <span>{resolvedProgramme}</span>}
      {resolvedProgramme && (resolvedEpisode || safeHref) && (
        <span aria-hidden="true"> · </span>
      )}
      {safeHref ? (
        <a
          className={directStyles.clipCreditLink}
          href={safeHref}
          target="_blank"
          rel="noopener noreferrer"
        >
          {resolvedEpisode || safeHref}
        </a>
      ) : (
        resolvedEpisode && <span>{resolvedEpisode}</span>
      )}
      {showRange && bounds && (
        <span className={directStyles.clipTimeRange}>
          {' · '}
          {formatClipTimestamp(bounds.start)}–{formatClipTimestamp(bounds.end)}
        </span>
      )}
    </div>
  );
}

export default function ClipPlayer({
  audioUrl,
  audioStart,
  audioEnd,
  text,
  referenceText,
  referenceLabel,
  clipId,
  lesson,
  sourceProgramme,
  sourceEpisode,
  sourceUrl,
  label,
  variant = 'inline',
  showRange = false,
  hideCredit = false,
  isUkrainian: bakedIsUkrainian,
}: ClipPlayerProps & { hideCredit?: boolean }) {
  const isUkrainian = useBakedActivityIsUkrainian(bakedIsUkrainian, false);
  const copy = isUkrainian ? COPY.uk : COPY.en;

  const boundsCheck = useMemo(
    () => validateClipBounds(audioStart, audioEnd),
    [audioStart, audioEnd],
  );
  const playableUrl = isPlayableAudioUrl(audioUrl) ? audioUrl : null;
  const bounds = boundsCheck.ok ? boundsCheck.bounds : null;
  const isPlayable = Boolean(playableUrl && boundsCheck.ok);

  const [isPlaying, setIsPlaying] = useState(false);
  const [hasError, setHasError] = useState(false);
  const [statusMessage, setStatusMessage] = useState('');
  const tokenRef = useRef<number | null>(null);

  const detail =
    label?.trim() ||
    text?.trim() ||
    [clipId, sourceEpisode].filter(Boolean).join(' ') ||
    'audio';

  const fallbackHref = useMemo(
    () => resolveFallbackEpisodeHref(sourceUrl, audioUrl, bounds),
    [audioUrl, bounds, sourceUrl],
  );

  useEffect(() => {
    return () => {
      if (tokenRef.current !== null) {
        getPageClipPlayer().stop(tokenRef.current);
        tokenRef.current = null;
      }
    };
  }, []);

  const handleToggle = useCallback(() => {
    const player = getPageClipPlayer();
    if (isPlaying && tokenRef.current !== null) {
      player.stop(tokenRef.current);
      tokenRef.current = null;
      return;
    }
    if (!playableUrl || !boundsCheck.ok) {
      setHasError(true);
      setStatusMessage(copy.error);
      return;
    }

    setHasError(false);
    setStatusMessage(copy.playing(detail));

    const result = player.play(
      {
        url: playableUrl,
        start: bounds?.start,
        end: bounds?.end,
      },
      {
        onStateChange: (state) => {
          if (state === 'playing') {
            setIsPlaying(true);
            setHasError(false);
            setStatusMessage(copy.playing(detail));
          } else if (state === 'error') {
            tokenRef.current = null;
            setIsPlaying(false);
            setHasError(true);
            setStatusMessage(copy.error);
          } else {
            tokenRef.current = null;
            setIsPlaying(false);
            setStatusMessage((prev) => (prev === copy.error ? prev : ''));
          }
        },
      },
    );

    if (result.ok) {
      tokenRef.current = result.token;
    }
  }, [bounds, boundsCheck.ok, copy, detail, isPlaying, playableUrl]);

  const containerClass =
    variant === 'card'
      ? `${directStyles.clipCard}${isPlaying ? ` ${directStyles.clipCardPlaying}` : ''}`
      : `${directStyles.clipInline}${isPlaying ? ` ${directStyles.clipInlinePlaying}` : ''}`;

  return (
    <div className={containerClass} data-clip-id={clipId}>
      <div className={directStyles.clipRow}>
        {isPlayable && (
          <button
            type="button"
            className={`${directStyles.dialogueLinePlayBtn} ${
              isPlaying ? directStyles.dialogueLinePlayBtnActive : ''
            }`}
            onClick={handleToggle}
            aria-pressed={isPlaying}
            aria-label={isPlaying ? copy.stop(detail) : copy.play(detail)}
          >
            <PlaybackIcon playing={isPlaying} />
          </button>
        )}
        <div className={directStyles.clipBody}>
          {(lesson !== undefined || clipId) && (
            <div className={directStyles.clipMetaHeader}>
              {lesson !== undefined && (
                <span className={directStyles.clipLessonBadge}>
                  {copy.lessonLabel(lesson)}
                </span>
              )}
              {clipId && <span className={directStyles.clipIdTag}>{clipId}</span>}
            </div>
          )}
          {text && (
            <div
              className={directStyles.clipText}
              lang={/[\u0400-\u04FF]/.test(text) ? 'uk' : undefined}
            >
              {text}
            </div>
          )}
          {referenceText && (
            <div className={directStyles.clipReference}>
              {referenceLabel && (
                <span className={directStyles.clipReferenceLabel}>
                  {referenceLabel}
                  {': '}
                </span>
              )}
              <span
                className={directStyles.clipReferenceText}
                lang={/[\u0400-\u04FF]/.test(referenceText) ? 'uk' : undefined}
              >
                {referenceText}
              </span>
            </div>
          )}
          {!hideCredit && (
            <ClipCredit
              programme={sourceProgramme}
              episode={sourceEpisode}
              sourceUrl={sourceUrl ?? (isSafeExternalUrl(audioUrl) ? audioUrl : undefined)}
              bounds={bounds}
              showRange={showRange}
            />
          )}
          {hasError ? (
            <div
              role="status"
              aria-live="polite"
              className={directStyles.dialogueAudioError}
            >
              <span>{statusMessage}</span>
              {fallbackHref && (
                <>
                  {' '}
                  <a
                    className={directStyles.clipErrorLink}
                    href={fallbackHref}
                    target="_blank"
                    rel="noopener noreferrer"
                  >
                    {copy.openEpisode}
                  </a>
                </>
              )}
            </div>
          ) : (
            <div role="status" aria-live="polite" className={directStyles.srOnly}>
              {statusMessage}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export function ClipPreviewList({
  clips,
  isUkrainian = false,
}: {
  clips: PreviewClipRecord[];
  isUkrainian?: boolean;
}) {
  const copy = isUkrainian ? COPY.uk : COPY.en;

  const baseClipByKey = useMemo(() => {
    const map = new Map<string, PreviewClipRecord>();
    for (const clip of clips) {
      map.set(`${clip.lesson}:${clip.clip}`, clip);
    }
    return map;
  }, [clips]);

  const groupedByLesson = useMemo(() => {
    const map = new Map<number, PreviewClipRecord[]>();
    for (const clip of clips) {
      const list = map.get(clip.lesson);
      if (list) {
        list.push(clip);
      } else {
        map.set(clip.lesson, [clip]);
      }
    }
    return Array.from(map.entries()).sort(([a], [b]) => a - b);
  }, [clips]);

  return (
    <div className={directStyles.clipPreviewRoot}>
      <nav className={directStyles.clipJumpNav} aria-label={copy.jumpNav}>
        {groupedByLesson.map(([lessonNum, items]) => (
          <a
            key={lessonNum}
            className={directStyles.clipJumpLink}
            href={`#lesson-${lessonNum}`}
          >
            {copy.lessonLabel(lessonNum)} ({items.length})
          </a>
        ))}
      </nav>

      {groupedByLesson.map(([lessonNum, items]) => (
        <section
          key={lessonNum}
          id={`lesson-${lessonNum}`}
          className={directStyles.clipLessonSection}
          aria-labelledby={`lesson-${lessonNum}-heading`}
        >
          <div className={directStyles.clipLessonHeadingRow}>
            <h2 id={`lesson-${lessonNum}-heading`} className={directStyles.clipLessonHeading}>
              {copy.lessonLabel(lessonNum)}
            </h2>
            <span className={directStyles.clipLessonCount}>
              {copy.clipCount(items.length)}
            </span>
          </div>
          <ol className={directStyles.clipList}>
            {items.map((item) => {
              const slowSuffix = ' slow';
              const baseClipId = item.clip.endsWith(slowSuffix)
                ? item.clip.slice(0, -slowSuffix.length)
                : null;
              const baseClip = baseClipId
                ? baseClipByKey.get(`${item.lesson}:${baseClipId}`)
                : undefined;
              return (
                <li key={item.clip} className={directStyles.clipListItem}>
                  <ClipPlayer
                    audioUrl={item.url}
                    audioStart={item.start}
                    audioEnd={item.end}
                    text={item.line}
                    referenceText={baseClip?.line}
                    referenceLabel={
                      baseClip
                        ? `Reference text from ${baseClip.clip} (unconfirmed)`
                        : undefined
                    }
                    clipId={item.clip}
                    lesson={item.lesson}
                    sourceProgramme={item.programme ?? deriveProgrammeName(item.episode)}
                    sourceEpisode={item.episode}
                    sourceUrl={item.url}
                    variant="card"
                    showRange
                    isUkrainian={isUkrainian}
                  />
                </li>
              );
            })}
          </ol>
        </section>
      ))}
    </div>
  );
}
