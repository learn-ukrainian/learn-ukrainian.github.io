import { Children, Fragment, createContext, isValidElement, useContext, useEffect, useState, type ReactNode } from 'react';
import table from '../../../../plans/a1-course/lessons.tsv?raw';

const Parts = createContext<Record<string, string> | undefined>(undefined);

/** Use the same ordered set of anchors for printing, jumping and scrolling. */
export function Progress({ parts, lesson, night, toggle, children }: {
  parts: Record<string, string>; lesson: number; night: boolean; toggle: () => void; children?: ReactNode;
}) {
  const [part, setPart] = useState(0);
  const links = Object.entries(parts);
  useEffect(() => {
    const sections = Object.keys(parts).map(id => document.getElementById(id));
    const update = () => {
      const current = sections.findLastIndex(section => section && section.getBoundingClientRect().top <= 110);
      setPart(Math.max(current, 0));
    };
    update();
    window.addEventListener('scroll', update, { passive: true });
    window.addEventListener('resize', update);
    return () => {
      window.removeEventListener('scroll', update);
      window.removeEventListener('resize', update);
    };
  }, [parts]);
  return <Parts value={parts}>
    <nav aria-label="Lesson sections">
      <a href={'#' + links[0][0]}>Lesson {lesson}</a>{' '}
      <span>Part {part + 1} of {links.length}</span>
      <select aria-label="Jump to" value="" onChange={event => { location.hash = event.target.value; }}>
        <option value="" disabled>Jump to…</option>
        {links.map(([id, title], i) => <option key={id} value={id}>{i + 1}. {title}</option>)}
      </select>
      <button type="button" onClick={toggle}>{night ? '☀ Day' : '☾ Night'}</button>
      <progress aria-label="Lesson progress" max={links.length} value={part + 1} />
    </nav>
    {children}
  </Parts>;
}

// A sound button behaves like a picture in the line. Group its trailing
// punctuation with it so the browser cannot put the mark on the next line.
function punctuated(children: ReactNode): ReactNode {
  if (isValidElement<{ children: ReactNode }>(children) && children.type === Fragment) {
    return punctuated(children.props.children);
  }
  const parts: ReactNode[] = [];
  Children.forEach(children, (child, i) => {
    if (typeof child === 'string' && /^[,:]/.test(child) && parts.length) {
      const word = parts.pop();
      parts.push(<span className="keep" key={i}>{word}{child[0]}</span>, child.slice(1));
    } else {
      parts.push(<Fragment key={i}>{child}</Fragment>);
    }
  });
  return parts;
}

function numberOf(parts: Record<string, string> | undefined, id: string) {
  if (!parts) return '';
  const position = Object.keys(parts).indexOf(id);
  if (position === -1) throw new Error('Missing lesson menu entry for ' + id);
  return String(position + 1) + '. ';
}

export function Opening({ id, title, picture, children }: {
  id: string; title: ReactNode; picture: ReactNode; children: ReactNode;
}) {
  const parts = useContext(Parts);
  return <header id={id}>
    <div>
      <h1>{numberOf(parts, id)}{punctuated(title)}</h1>
      <small>Tap for sound and meaning.</small>
      {children}
    </div>
    {picture}
  </header>;
}

export function Part({ id, title, children }: { id: string; title: ReactNode; children: ReactNode }) {
  const parts = useContext(Parts);
  return <section id={id}>
    <h2>{numberOf(parts, id)}{punctuated(title)}</h2>
    {children}
  </section>;
}

export function Subheading({ children }: { children: ReactNode }) {
  return <h3>{punctuated(children)}</h3>;
}

// Use the same column names and apostrophes as the course entrance.
const [columns, ...rows] = table.trim().split(/\r?\n/).map(line => line.split('\t'));
const titles = new Map(rows.map(row => [
  Number(row[columns.indexOf('lesson')]), row[columns.indexOf('title')]?.replaceAll("'", '’'),
]));

/** Standalone lessons open from a file URL, so the onward link needs the public origin. */
export function LessonEnd({ message, nextLesson }: {
  message: string; nextLesson: number;
}) {
  const title = titles.get(nextLesson);
  if (!title) throw new Error('Missing title for lesson ' + nextLesson + ' in lessons.tsv');
  const page = 'https://learn-ukrainian.github.io/a1/lesson-' + String(nextLesson).padStart(2, '0') + '/';
  return <div className="finish">
    <p>{message}</p>
    <a href={page}>Lesson {nextLesson} — {title} →</a>
  </div>;
}
