import { useEffect, useState } from 'react';

/** A short title for navigating each part, independent of the words a learner can read. */
export function Progress({ parts, lesson, night, toggle }: {
  parts: Record<string, string>; lesson: number; night: boolean; toggle: () => void;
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
    return () => window.removeEventListener('scroll', update);
  }, [parts]);
  return <nav aria-label="Lesson sections">
    <a href={'#' + links[0][0]}>Lesson {lesson}</a>{' '}
    <span>Part {part + 1} of {links.length}</span>
    <select aria-label="Jump to" value="" onChange={event => { location.hash = event.target.value; }}>
      <option value="" disabled>Jump to…</option>
      {links.map(([id, title], i) => <option key={id} value={id}>{i + 1}. {title}</option>)}
    </select>
    <button type="button" onClick={toggle}>{night ? '☀ Day' : '☾ Night'}</button>
    <progress aria-label="Lesson progress" max={links.length} value={part + 1} />
  </nav>;
}
