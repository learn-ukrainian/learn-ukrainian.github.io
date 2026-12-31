import type { ReactNode } from 'react';
import { Part } from './Progress';
import { Play, type Clip } from './Speech';

interface Entry {
  uk: string;
  en: string;
  line: string;
  picture: string;
  card?: string;
}

interface List {
  heading: string;
  line: string;
  groups: { title: string; items: Entry[] }[];
}

// Displayed words may play in context. Keep stress and question intonation distinct.
const key = (line: string) => line.toLowerCase().replace(/\.$/, '');

function Word({ item, clip, picture }: { item: Entry; clip?: Clip; picture: ReactNode }) {
  const content = <>
    {picture && <span className="thumbnail" aria-hidden="true">{picture}</span>}
    <span lang="uk">{item.uk}</span><small>{item.en}</small>
  </>;
  return <li>
    {clip ? <Play clip={clip} styleName="review-word">{content}</Play> : <span className="review-word">{content}</span>}
    {item.card && <a aria-label={'Word card for ' + item.uk} target="_blank" rel="noopener noreferrer"
      href={'https://learn-ukrainian.github.io/lexicon/' + encodeURIComponent(item.card) + '/'}>Card ↗</a>}
  </li>;
}

export function MyWords({ list, recordings, pictures = {} }: {
  list: List; recordings: Clip[]; pictures?: Record<string, ReactNode>;
}) {
  return <Part id="words" title={list.heading}>
    <p>{list.line}</p>
    {list.groups.filter(group => group.items.length).map(group => <div key={group.title}>
      <h3>{group.title}</h3>
      <ul className="cards">{group.items.map(item => {
        const clip = item.line === '' ? undefined : recordings.find(take => key(take.uk) === key(item.line));
        if (!clip && item.line !== '') throw new Error('Missing word list recording for ' + item.line);
        const picture = pictures[item.picture] ?? item.picture;
        return <Word key={item.uk} item={item} clip={clip} picture={picture} />;
      })}</ul>
    </div>)}
  </Part>;
}
