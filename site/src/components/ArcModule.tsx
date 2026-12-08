import React from 'react';
import type { ReactNode } from 'react';
import layout from './LevelLanding.module.css';
import styles from './ArcLanding.module.css';
import ChromeText, { ChromeDual } from '../lib/i18n/ChromeText';
import { ArcLessonCount, ArcStateBadge } from './ArcLanding';
import { formatArcScopeCount, type ArcScopeKind } from '../lib/i18n/chrome';
import { lessonHref, type ArcPosition } from '../lib/arc';
import { a1PreviousEdition } from '../lib/a1-entry';

type ArcModuleProps = {
  level: string;
  position: ArcPosition;
};

export function ArcScopeCount({ kind, count }: { kind: ArcScopeKind; count: number }): ReactNode {
  const both = formatArcScopeCount(kind, count);
  return <ChromeDual en={both.en} uk={both.uk} />;
}

const CYRILLIC_CHAR = '\\p{Script=Cyrillic}[\\u0300\\u0301]*';
const CYRILLIC_WORD = `(?:${CYRILLIC_CHAR})+(?:['\\u2019\\u02BC-](?:${CYRILLIC_CHAR})+)*`;
const CYRILLIC_RUN_RE = new RegExp(`(${CYRILLIC_WORD}(?:[ \\t]+${CYRILLIC_WORD})*)`, 'gu');

function renderOverviewParagraph(paragraph: string): ReactNode {
  const parts = paragraph.split(CYRILLIC_RUN_RE);
  if (parts.length === 1) return paragraph;
  return parts.map((part, index) => {
    if (!part) return null;
    return index % 2 === 1 ? <span key={index} lang="uk">{part}</span> : part;
  });
}

export default function ArcModule({ level, position }: ArcModuleProps): ReactNode {
  const { scope } = position;
  const overview = position.overview_en?.trim() || null;
  return (
    <div className={layout.container} data-arc-module={position.slug}>
      <header className={styles.header}>
        <h1 className={styles.title}>
          {position.title_uk
            ? <>
                <span lang="uk">{position.title_uk}</span> · <span lang="en">{position.title_en}</span>
              </>
            : <span lang="en">{position.title_en}</span>}
        </h1>
        <p className={styles.summary}>{position.job}</p>
        <p className={styles.summary}>
          <ArcStateBadge state={position.state} />
          {position.is_checkpoint && <span className={styles.checkpoint}><ChromeText k="arc.checkpoint" /></span>}
        </p>
      </header>

      {overview && (
        <section className={styles.overview} data-arc-overview lang="en">
          {overview.split(/\n\s*\n/).map((paragraph, index) => (
            <p key={index}>{renderOverviewParagraph(paragraph.trim())}</p>
          ))}
        </section>
      )}

      {scope && (
        <ul className={styles.scope}>
          <li><ArcScopeCount kind="letters" count={scope.letters} /></li>
          <li><ArcScopeCount kind="grammarPoints" count={scope.grammar_points} /></li>
          <li><ArcScopeCount kind="coreLemmas" count={scope.core_lemmas} /></li>
        </ul>
      )}

      {position.lessons !== null && (
        <section>
          <h2>
            <ChromeText k="sidebar.lessons" /> · <ArcLessonCount count={position.lessons} />
          </h2>
          <ol className={styles.lessonList}>
            {position.lesson_numbers.map((n, index) => {
              const title = position.lesson_titles[index];
              return (
                <li key={n}>
                  {position.built_lessons.includes(n)
                    ? <a href={lessonHref(level, position.slug, n)} lang="uk">{title}</a>
                    : <span className={styles.lessonPlanned} lang="uk">{title}</span>}
                </li>
              );
            })}
          </ol>
        </section>
      )}

      {position.previous_edition_href && (
        <p>
          <a href={position.previous_edition_href}><ChromeText k={a1PreviousEdition.titleKey} /></a>
        </p>
      )}
    </div>
  );
}
