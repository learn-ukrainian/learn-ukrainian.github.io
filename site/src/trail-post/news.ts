import { z } from 'astro/zod';
import notices from '../data/whats-new.json';
import { isPublicTrack } from '../lib/public-tracks';
import { loadPublished } from './bio/catalog';
import { publication, text } from './publication';

// A public page outside the tracks that an announcement may link to.
const PAGES = ['/sophia-names/'];

// Only track entrances and these pages can be linked literally. Resolve individual lives through
// the published catalog so drafts and retired slugs cannot slip into the feed.
const notice = publication.safeExtend({
  id: z.string().regex(/^(?!bio-)[a-z][a-z0-9]*(?:-[a-z0-9]+)*$/),
  kind: z.enum(['collection', 'section', 'correction']),
  uk_title: text,
  href: z
    .string()
    .regex(/^\/[a-z0-9-]+\/$/)
    .optional(),
  person: z.int().positive().optional(),
});

type Life = ReturnType<typeof loadPublished>[number];
type News = z.infer<typeof publication> & {
  id: string;
  kind: 'biography' | z.infer<typeof notice>['kind'];
  href: string;
  uk_title: string;
  era: Life['era'];
  opening?: Life['opening'];
};

export function loadNews(stories = loadPublished(), extras: unknown = notices): News[] {
  const people = new Map(stories.map((story) => [story.person, '/bio/' + story.slug + '/']));
  const news: News[] = stories.map((story) => ({
    ...story.whats_new,
    id: 'bio-' + story.person,
    kind: 'biography',
    href: people.get(story.person)!,
    uk_title: story.title,
    opening: story.opening,
    // Keep the Stus announcement quiet without changing the reader's period colour.
    era: story.person === 165 ? 'quiet' : story.era,
  }));

  for (const { person, href, ...item } of z.array(notice).parse(extras)) {
    if (person !== undefined) {
      const target = people.get(person);
      if (item.kind !== 'correction' || href || !target) {
        throw new Error(item.id + ': expected a correction to one published person');
      }
      news.push({ ...item, href: target, era: 'quiet' });
    } else {
      if (
        !href ||
        !(PAGES.includes(href) || isPublicTrack(href.slice(1, -1))) ||
        (href === '/bio/' && item.kind === 'section')
      ) {
        throw new Error(item.id + ': expected a public track entrance or page');
      }
      news.push({ ...item, href, era: item.kind === 'correction' ? 'quiet' : 'pine' });
    }
  }

  const ids = new Set<string>();
  for (const { id } of news) {
    if (ids.has(id)) throw new Error('Duplicate announcement: ' + id);
    ids.add(id);
  }
  const lives = news.filter((item) => item.kind === 'biography');
  if (lives.length !== people.size || [...people.keys()].some((n) => !ids.has('bio-' + n))) {
    throw new Error('Expected exactly one announcement per published biography');
  }
  return news.sort(
    (a, b) =>
      Date.parse(b.published) - Date.parse(a.published) ||
      Number(b.kind === 'collection') - Number(a.kind === 'collection') ||
      a.id.localeCompare(b.id, 'en'),
  );
}
