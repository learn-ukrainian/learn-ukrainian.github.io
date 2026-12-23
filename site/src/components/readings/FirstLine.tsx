import React from 'react';
import { firstLine, plainText } from './first-lines';
import styles from './FirstLine.module.css';

export interface FirstLineProps {
  /**
   * @schemaDescription Id of a line in site/src/data/readings/first-lines.json.
   * @ukrainianText false
   */
  id: string;
}

/** Interface text in both site languages; CourseLayout shows one of them. */
export function Both({ en, uk }: { en: string; uk: string }) {
  return (
    <span className="lu-i18n">
      <span data-loc="en" lang="en">{en}</span>
      <span data-loc="uk" lang="uk">{uk}</span>
    </span>
  );
}

/**
 * One real line of a Ukrainian author, for the end of a lesson: <FirstLine id="liubliu-osin" />.
 * Who speaks and when shows at once; a word that means something else here has a note to open.
 * It needs no client script. The stress marks switch in CSS, and the note opens with <details>.
 */
export default function FirstLine({ id }: FirstLineProps) {
  const line = firstLine(id);
  const plain = plainText(line);
  const before = line.cut === 'start' && <span className={styles.cut}>[…] </span>;
  const after = line.cut === 'end' && <span className={styles.cut}> […]</span>;

  return (
    <figure className={styles.card} data-first-line={line.id}>
      <p className={styles.line} lang="uk">
        {before}
        <span className={styles.plain}>{plain}</span>
        {plain !== line.stressed && <span className={styles.stressed}>{line.stressed}</span>}
        {after}
      </p>
      <p className={styles.scene} lang="en">{line.scene}</p>
      {line.recording && <audio className={styles.audio} controls preload="none" src={line.recording} />}
      <div className={styles.tools}>
        {plain !== line.stressed && (
          <label className={styles.toggle}>
            <input type="checkbox" autoComplete="off" />
            <Both en="Stress marks" uk="Наголоси" />
          </label>
        )}
        {line.sense && (
          <details className={styles.note}>
            <summary>
              <span>
                <Both en="Note:" uk="Примітка:" /> <span lang="uk">«{line.sense.word}»</span>
              </span>
            </summary>
            <p lang="en">
              Here <span lang="uk">«{line.sense.word}»</span>: {line.sense.here}.
            </p>
          </details>
        )}
      </div>
      <figcaption className={styles.source}>
        <span lang="uk">
          {line.author} · «{line.work}»{line.year && ` · ${line.year}`}
        </span>
        {line.translator && (
          <span className={styles.translator}>
            <Both en="Translated by" uk="Переклад:" /> <span lang="uk">{line.translator}</span>
          </span>
        )}
      </figcaption>
    </figure>
  );
}
