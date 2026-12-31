import { useLayoutEffect, useRef, useState } from 'react';
import { book, type Place } from './place';
import { cues, eveningOf, evenings, lines, pages, title } from './source';
import { Text } from './Reading';
import { Recordings, usePlayer } from './Speech';
import { Page } from './Pages';

const key = 'a1.next.01.v1';
function load(): Place {
  const fresh: Place = {
    page: 1,
    offset: 0,
    night: window.matchMedia?.('(prefers-color-scheme: dark)').matches ?? false,
    large: false,
    answers: {},
  };
  try {
    const p = JSON.parse(localStorage.getItem(key) ?? 'null');
    if (
      p &&
      pages.includes(p.page) &&
      p.page < 1060 &&
      (p.reference === undefined || [1060, 1118].includes(p.reference)) &&
      p.answers &&
      typeof p.answers === 'object' &&
      Object.values(p.answers).every((x) => Number.isSafeInteger(x) && Number(x) >= 0) &&
      Number.isFinite(p.offset)
    )
      return p;
  } catch {
    /* Storage can be disabled for local documents. */
  }
  return fresh;
}

function Reader() {
  const [place] = useState(load);
  const [, refresh] = useState(0);
  const [noStorage, warn] = useState(false);
  const { stop, message, files } = usePlayer();
  const pending = Object.values(cues).some((group) =>
    group.some((clip) => !clip.id.startsWith('video-') && !files[clip.id]),
  );
  const panel = useRef<HTMLElement>(null);
  const target = useRef<number>(undefined);
  const current = place.reference ?? place.page;
  const index = pages.indexOf(current);
  const evening = eveningOf(current);
  const chapters = pages.filter((page) => eveningOf(page) === evening);
  const next = pages[index + 1];
  function save() {
    try {
      localStorage.setItem(key, JSON.stringify(place));
    } catch {
      warn(true);
    }
  }
  function update() {
    save();
    refresh((i) => i + 1);
  }
  function remember() {
    if (!panel.current) return;
    if (place.reference) place.referenceOffset = panel.current.scrollTop;
    else place.offset = panel.current.scrollTop;
    save();
  }
  function go(page: number, line?: number) {
    stop();
    remember();
    if (page >= 1060) {
      place.reference = page;
      place.referenceOffset = 0;
    } else {
      if (!place.reference || page !== place.page) place.offset = 0;
      place.reference = undefined;
      place.page = page;
    }
    target.current = line;
    update();
  }
  useLayoutEffect(() => {
    const node = panel.current!;
    node.focus({ preventScroll: true });
    node.scrollTop = (place.reference ? place.referenceOffset : place.offset) ?? 0;
    if (target.current) document.getElementById('line-' + target.current)?.scrollIntoView();
    target.current = undefined;
    window.addEventListener('pagehide', remember);
    return () => window.removeEventListener('pagehide', remember);
  }, [current]);
  const position = chapters.indexOf(current) + 1;
  return (
    <book.Provider value={{ place, save, go }}>
      <div
        data-theme={place.night ? 'dark' : 'light'}
        className={'reader' + (place.night ? ' night' : '') + (place.large ? ' large' : '')}
      >
        <header>
          <div className="bar">
            <select
              aria-label="Choose a section"
              value={current}
              onChange={(event) => go(Number(event.target.value))}
            >
              {evenings.map((start, e) => (
                <optgroup key={start} label={e === 4 ? title(1060) : 'Evening ' + (e + 1)}>
                  {pages
                    .filter((page) => eveningOf(page) === e)
                    .map((page, i) => (
                      <option value={page} key={page}>
                        {e === 4 ? '' : e + 1 + ' · ' + (i + 1) + '  '}
                        {title(page)}
                      </option>
                    ))}
                </optgroup>
              ))}
            </select>
            <button className="lookup" onClick={() => go(place.reference ? place.page : 1060)}>
              {place.reference ? '← Return' : title(1060)}
            </button>
            <button
              aria-pressed={place.large}
              aria-label="Large text"
              onClick={() => {
                place.large = !place.large;
                update();
              }}
            >
              Aa
            </button>
            <button
              aria-pressed={place.night}
              aria-label="Night mode"
              onClick={() => {
                place.night = !place.night;
                update();
              }}
            >
              {place.night ? '☀' : '☾'}
            </button>
          </div>
          <div className="notice" role="status">
            {message ||
              (pending && current === 1 && (
                <>
                  <span className="dashed" aria-hidden="true">
                    ▶
                  </span>{' '}
                  Dashed play buttons mark recordings still being made.
                </>
              ))}
          </div>
          <div className="progress">
            <div style={{ width: (position / chapters.length) * 100 + '%' }} />
          </div>
        </header>
        <main key={current} ref={panel} tabIndex={-1} aria-labelledby="heading" onScroll={remember}>
          <article>
            {noStorage && <small role="status">This browser cannot save your place.</small>}
            <div className="folio">
              {place.reference ? 'Reference' : 'Evening ' + (evening + 1) + ' of 4'}{' '}
              <span>
                {position} / {chapters.length}
              </span>
            </div>
            <h1 id="heading">
              <Text n={current} />
            </h1>
            <Page from={current + 1} until={next ?? lines.length} />
            <footer>
              {index > 0 && current !== 1060 && (
                <button onClick={() => go(pages[index - 1])}>← Back</button>
              )}
              {next && next !== 1060 ? (
                <button className="forward" onClick={() => go(next)}>
                  {evenings.includes(next) ? 'Start evening ' + (evening + 2) : 'Continue'} →
                </button>
              ) : (
                <button className="forward" onClick={() => go(place.reference ? place.page : 1)}>
                  {place.reference ? 'Return to lesson' : 'Back to the beginning'}
                </button>
              )}
            </footer>
          </article>
        </main>
      </div>
    </book.Provider>
  );
}

export function Lesson({ files }: { files: Record<string, string> }) {
  return (
    <Recordings files={files}>
      <Reader />
    </Recordings>
  );
}
