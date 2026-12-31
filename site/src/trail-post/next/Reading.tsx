import { Fragment, type ReactNode } from 'react';
import { lines, cues, reading, title } from './source';
import { Play } from './Speech';

import { HandSample } from '../../data/a1/next/lesson-01/hand';
import { layout } from '../../data/a1/next/lesson-01/hand/strokes';
import { pictures } from '../../data/a1/next/lesson-01/art';

export function Picture({
  n,
  which,
  hidden = false,
}: {
  n: number;
  which?: keyof typeof pictures;
  hidden?: boolean;
}) {
  const scene = which ? pictures[which] : Object.values(pictures).find((p) => p.lines.includes(n));
  if (!scene) throw Error('Missing picture for line ' + n);
  return (
    <span className={'art' + (hidden ? ' covered' : '')} data-ui="" aria-hidden={hidden}>
      {scene.image}
    </span>
  );
}

export function Hand({ text, punctuation }: { text: string; punctuation?: string }) {
  const words = text.split(' ');
  return (
    <span lang="uk">
      {words.map((word, i) => (
        <Fragment key={i}>
          {i > 0 ? ' ' : null}
          <span className="keep">
            <span className="hand" style={{ width: layout(word).width / 30 + 'em' }}>
              <HandSample text={word} />
            </span>
            {i === words.length - 1 && punctuation}
          </span>
        </Fragment>
      ))}
    </span>
  );
}

const cyrillic = /[а-яіїєґ]/i;
function prose(text: string, silent: boolean): ReactNode {
  return text.split(/([а-яіїєґ́]+(?:[ ,·'-]+[а-яіїєґ́]+)*[?!]?)/i).map((part, i) => {
    if (!cyrillic.test(part)) return part;
    const clip = !silent && reading(part);
    return (
      <span key={i} lang="uk">
        {clip ? (
          <Play inline clip={clip}>
            {part}
          </Play>
        ) : (
          <b>{part}</b>
        )}
      </span>
    );
  });
}

function format(text: string, silent = false) {
  return text.split(/(\*\*[^*]+\*\*|\*[^*]+\*)/).map((part, i, chunks) => {
    const punct = chunks[i + 1]?.match(/^[.,!?;:]/)?.[0];
    if (part.startsWith('**'))
      return (
        <span key={i} className={punct ? 'keep' : undefined}>
          <strong>{prose(part.slice(2, -2), silent)}</strong>
          {punct}
        </span>
      );
    if (part.startsWith('*')) {
      const inner = part.slice(1, -1);
      if (cyrillic.test(inner)) return <Hand key={i} text={inner} punctuation={punct} />;
      return (
        <Fragment key={i}>
          <em>{inner}</em>
          {punct}
        </Fragment>
      );
    }
    if (i > 0 && /^[.,!?;:]/.test(part)) part = part.slice(1);
    return <Fragment key={i}>{prose(part, silent)}</Fragment>;
  });
}

// A cue is bound by line and occurrence, not by the spelling of a possible answer.
// Scene titles and hidden prompts never include a transcript in their accessible names.
export function Text({
  n,
  text = title(n),
  onHeard,
  silent = false,
}: {
  n: number;
  text?: string;
  onHeard?: () => void;
  silent?: boolean;
}) {
  if (n === 222)
    return (
      <span data-line={n}>
        —{' '}
        <Play clip={cues[173][0]} inline>
          <span lang="uk">{text.slice(2).replaceAll('**', '')}</span>
        </Play>
      </span>
    );
  if ([17, 19, 469].includes(n)) return <span data-line={n}>{format(text, silent)}</span>;
  const parts: ReactNode[] = [];
  let index = 0;
  let end = 0;
  const tokens =
    /\[Picture: [^\]]+\]|\*\*[^*]+\*\* ▶(?! \*\*)|▶(?: \*\*[^*]+\*\*| \*[^*]+\*| \(plays [^)]+\))?/g;
  if (n === 397) text = title(n).replace(/(\*\*[^*]+\*\*)/g, '▶ $1');
  else if ((n >= 90 && n <= 98) || (n >= 391 && n <= 399) || (!silent && n >= 808 && n <= 813))
    text = text.replaceAll('**', '').replace(/^(He: |She: |— )(.*)$/, '$1▶ **$2**');
  for (const match of text.matchAll(tokens)) {
    const token = match[0];
    const pos = match.index!;
    parts.push(<Fragment key={'p' + pos}>{format(text.slice(end, pos), silent)}</Fragment>);
    end = pos + token.length;
    if (token.startsWith('[')) {
      parts.push(<Picture key={pos} n={n} />);
      continue;
    }
    if (n === 649 && index === 0)
      parts.push(
        <span key="compare" className="pairs">
          <Picture n={618} />
          <Picture n={619} />
        </span>,
      );
    const clip = cues[n]?.[index++];
    if (!clip) throw Error('Missing cue at ' + n);
    const label = token.includes('(plays') ? '' : token.replace('▶', '').trim().replaceAll('*', '');
    const punctuation = text.slice(end).match(/^[.,!?;:]+/)?.[0] ?? '';
    end += punctuation.length;
    parts.push(
      <span key={pos} className={punctuation ? 'keep' : undefined}>
        <Play
          clip={clip}
          onHeard={onHeard}
          sequence={n === 367 && index === 1 ? cues[n] : undefined}
          label={
            !label
              ? 'Listen to item ' + (text.match(/^\d+/)?.[0] ?? (n === 557 ? 2 : index))
              : undefined
          }
        >
          {label && <span lang={cyrillic.test(label) ? 'uk' : 'en'}>{label}</span>}
        </Play>
        {punctuation}
      </span>,
    );
  }
  return (
    <span data-line={n}>
      {parts}
      {format(text.slice(end), silent)}
    </span>
  );
}

export function Line({
  n,
  text,
  silent,
  onHeard,
}: {
  n: number;
  text?: string;
  silent?: boolean;
  onHeard?: () => void;
}) {
  const s = text ?? title(n);
  if (!s || s === '---') return null;
  if (lines[n].startsWith('#'))
    return (
      <h2>
        <Text n={n} />
      </h2>
    );
  const callout = /^\*\*(Try|Now|And now|Time for|Another rest|A proper rest)/.test(s);
  const style =
    s.startsWith('▶') || /^\*\*[^*]+\*\* ▶/.test(s) || /^(He:|She:|Anna:|You:|— )/.test(s)
      ? 'sample'
      : callout
        ? 'prompt'
        : '';
  return (
    <p id={'line-' + n} className={style}>
      <Text n={n} text={s} onHeard={onHeard} silent={silent} />
    </p>
  );
}
