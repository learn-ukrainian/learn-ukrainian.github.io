import type { Unit } from './a1/course';
import { loadStories, thumbHref, type Kind } from './entrance/stories';

interface Page {
  href: string;
  number: number;
  title: string;
  picture?: string;
}

export interface Neighbours {
  previous?: Page;
  current: Page;
  next?: Page;
}

function neighbours(pages: Page[], href: string): Neighbours {
  const index = pages.findIndex((page) => page.href === href);
  if (index < 0) throw new Error(`Page missing from its entrance: ${href}`);
  return { previous: pages[index - 1], current: pages[index], next: pages[index + 1] };
}

/** Only the new course entrance gives an open lesson an address. Never fill gaps by number. */
export function lessonNeighbours(units: Unit[], href: string) {
  const lessons = units.flatMap((unit) => unit.lessons);
  const open = lessons.flatMap(({ href, number, title }) => (href ? [{ href, number, title }] : []));
  return neighbours(open, href);
}

// Read the entrance once per static build, not both catalogues again for every story.
let stories: ReturnType<typeof loadStories> | undefined;

export function storyNeighbours(kind: Kind, href: string) {
  if (!stories || import.meta.env.DEV) stories = loadStories();
  const pages = stories
    .filter((story) => story.kind === kind)
    .map((story, i) => ({
      href: story.href,
      title: story.title,
      number: i + 1,
      picture: story.picture ? thumbHref(story) : undefined,
    }));
  return neighbours(pages, href);
}
