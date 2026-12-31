import { Handwriting, WritingLines, HandNote } from '../../data/a1/next/lesson-01/hand';
import { Fragment, type ReactNode, useEffect } from 'react';
import { lines, cues } from './source';
import { Line, Picture, Text } from './Reading';
import { Directory, Spelling } from './Letters';
import { exercises, Question } from './Practice';
import {
  Pause,
  Lift,
  Guided,
  Opening,
  Reveal,
  PictureAnswer,
  Recall,
  Dictation,
} from './Conversation';
import { useBook, useStep } from './place';
import { usePlayer } from './Speech';

// The first reading is unaided. Only the full recording unlocks the parts.
function Saturday() {
  const { active } = usePlayer();
  const [unlocked, unlock] = useStep(837);
  useEffect(() => {
    if (!unlocked && active === cues[837][0].id) unlock(1);
  }, [active, unlocked, unlock]);
  return plain(808, 813, !unlocked);
}

function plain(first: number, last: number, silent = false) {
  return Array.from({ length: last - first + 1 }, (_, i) => (
    <Line key={first + i} n={first + i} silent={silent} />
  ));
}
const stripDirection = (n: number) => lines[n].replace(/\[[^\]]+\]/, '').trim();
const answers: Record<number, number> = {
  74: 76,
  168: 169,
  204: 205,
  237: 237,
  242: 244,
  268: 268,
  273: 276,
  301: 301,
  307: 310,
  328: 331,
  348: 349,
  686: 686,
  689: 690,
  723: 723,
  726: 728,
  744: 744,
  749: 750,
  764: 764,
  768: 770,
};

function Credits() {
  const sources = new Map(
    Object.values(cues)
      .flat()
      .filter((c) => c.voice !== 'Computer voice' && !c.id.startsWith('video-'))
      .map((c) => [c.id, c]),
  );
  return (
    <>
      <Line n={1160} />
      <details>
        <summary>Sources and credits</summary>
        <p>
          <a href="https://www.ukrainianlessons.com/" target="_blank" rel="noreferrer">
            © Ukrainian Lessons · Anna Ohoiko
          </a>
        </p>
        <p>
          Shtooka Project via Wikimedia Commons ·{' '}
          <a
            href="https://creativecommons.org/licenses/by/3.0/us/"
            target="_blank"
            rel="noreferrer"
          >
            CC BY 3.0 US
          </a>
          . Recordings trimmed and levelled.
        </p>
        <ul>
          {Array.from(sources, ([id, clip]) => {
            const anna = clip.voice === 'Anna Ohoiko';
            const url = clip.source.startsWith('https:')
              ? clip.source
              : anna
                ? 'https://www.ukrainianlessons.com/'
                : 'https://commons.wikimedia.org/wiki/File:Uk-мак.ogg';
            return (
              <li key={id}>
                <a target="_blank" rel="noreferrer" href={url} lang="uk">
                  {clip.spoken}
                </a>{' '}
                · {clip.voice}
                {anna || clip.voice === 'Svitlana Churak' ? '' : ' and Nicolas Vion'}
              </li>
            );
          })}
        </ul>
      </details>
    </>
  );
}

function Sign({ n }: { n: number }) {
  return (
    <Reveal n={n} line={n} play={n + 2} hint={<Line n={n + 1} silent />}>
      <Line n={n + 2} text={stripDirection(n + 2)} />
    </Reveal>
  );
}

function Summary({ n }: { n: number }) {
  const { go } = useBook();
  const [page, line] = [
    [104, 153],
    [372, 374],
    [800, 802],
    [692, 718],
    [915, 944],
  ][n - 1038];
  return (
    <button className="entry" onClick={() => go(page, line)}>
      <Text n={n} silent />
    </button>
  );
}

// A range consumed by a control is never also printed as prose.
export function Page({ from, until }: { from: number; until: number }) {
  const parts: ReactNode[] = [];
  for (let n = from; n < until; n++) {
    if (!lines[n] || lines[n] === '---') continue;
    function put(content: ReactNode, end = n) {
      parts.push(<Fragment key={n}>{content}</Fragment>);
      n = end;
    }
    const question = exercises[n];
    if (question) {
      put(<Question n={n} />, question.wrong);
      continue;
    }
    if (answers[n]) {
      const audio = cues[n] ? n : cues[n + 1] ? n + 1 : undefined;
      const end = answers[n];
      put(
        <Reveal n={n} play={audio}>
          {cues[n] && <Line n={n} text={stripDirection(n)} />}
          {end > n && plain(n + 1, end)}
        </Reveal>,
        end,
      );
      continue;
    }
    if (n >= 31 && n <= 35) {
      put(<Opening n={n} />);
      continue;
    }
    if (n >= 1038 && n <= 1042) {
      put(<Summary n={n} />);
      continue;
    }
    if (n >= 1068 && n <= 1101 && !cues[n]) {
      put(
        <h3>
          <Text n={n} />
        </h3>,
      );
      continue;
    }
    if (lines[n].includes(' → *')) {
      const letter = lines[n].split('**')[1];
      put(
        <div className="model single-letter" data-line={n}>
          <Handwriting text={letter}>
            <Line n={n + 1} />
          </Handwriting>
        </div>,
        n + 1,
      );
      continue;
    }
    if ((n >= 935 && n <= 938) || (n >= 1011 && n <= 1014)) {
      const text = lines[n].slice(1, -1);
      put(
        <div className="model" data-line={n}>
          <Handwriting text={text} />
        </div>,
      );
      continue;
    }
    if ([921, 923, 925, 927, 929].includes(n)) {
      const sample = lines[n]
        .split('*')
        .filter((_, i) => i % 2 === 1)
        .findLast((word) => word.length > 1)!
        .split(', ')[0];
      put(
        <>
          <Line n={n} />
          <Handwriting text={sample} />
        </>,
      );
      continue;
    }
    switch (n) {
      case 327:
      case 355:
      case 413:
        put(
          <>
            <Picture n={n} />
            <Line n={n} />
          </>,
        );
        break;
      case 68:
        put(<Pause />, 70);
        break;
      case 88:
        put(
          <Reveal n={88}>
            {plain(90, 95)}
            {plain(97, 100)}
          </Reveal>,
          100,
        );
        break;
      case 133:
      case 236:
        put(<Line n={n} text={stripDirection(n)} />);
        break;
      case 155:
      case 158:
      case 161:
        put(<PictureAnswer n={n} />, n + 1);
        break;
      case 207:
        put(
          <>
            <Line n={n} text={stripDirection(n)} />
            <button onClick={() => document.getElementById('line-197')?.scrollIntoView()}>
              I got stuck
            </button>
          </>,
        );
        break;
      case 363:
        put(<Guided />, 370);
        break;
      case 376:
        put(<Lift>{plain(391, 405)}</Lift>, 405);
        break;
      case 444:
        put(<Spelling n={445} />, 446);
        break;
      case 559:
      case 563:
      case 893:
      case 919:
      case 933:
      case 983:
      case 1009:
      case 1044:
      case 1062:
      case 1122:
        break;

      case 663:
        put(<Recall />);
        break;
      case 696:
      case 697:
        put(
          <div className="pitch">
            <Picture n={n} />
            <Line n={n} text={stripDirection(n)} />
          </div>,
        );
        break;
      case 715:
        put(
          <>
            <Line n={n} text={lines[n].split(' →')[0]} />
            <Reveal n={n} label="I asked" play={n}>
              <Line n={n} text={lines[n].split('] ')[1]} />
              <Line n={716} />
            </Reveal>
          </>,
          716,
        );
        break;
      case 741:
        put(
          <>
            <Picture n={685} />
            <Line n={741} />
          </>,
        );
        break;
      case 808:
        put(<Saturday />, 813);
        break;
      case 845:
      case 849:
        put(<Sign n={n} />, n + 2);
        break;
      case 869:
        break;
      case 879:
        put(<WritingLines />);
        break;
      case 960:
        put(
          <div
            className="note"
            data-line={962}
            role="img"
            lang="uk"
            aria-label={lines[962].slice(1, -1) + ' ' + lines[963].slice(1, -1)}
          >
            <div aria-hidden="true">
              <HandNote message={lines[962].slice(1, -1)} signature={lines[963].slice(1, -1)} />
            </div>
          </div>,
          963,
        );
        break;
      case 952:
        put(<Dictation />, 954);
        break;
      case 1024:
        put(<Reveal n={n}>{plain(1026, 1030)}</Reveal>, 1030);
        break;
      case 1124:
        put(<Directory />, 1156);
        break;
      case 1160:
        put(<Credits />);
        break;
      default:
        put(<Line n={n} />);
    }
  }
  return parts;
}
