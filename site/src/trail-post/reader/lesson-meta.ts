import { getCollection } from 'astro:content';

const normalizeDocId = (id: string) => id.replace(/\.mdx?$/, '').replace(/\/index$/, '');

let lessonOrderMapPromise: Promise<Map<string, number>> | null = null;

async function getLessonOrderMap(): Promise<Map<string, number>> {
  if (!lessonOrderMapPromise) {
    lessonOrderMapPromise = getCollection('docs').then((entries) => {
      const map = new Map<string, number>();
      for (const entry of entries) {
        const id = normalizeDocId(entry.id);
        const order = entry.data.sidebar?.order;
        if (typeof order === 'number' && Number.isInteger(order) && order >= 1) {
          map.set(id, order);
        }
      }
      return map;
    });
  }
  return lessonOrderMapPromise;
}

/**
 * Read a lesson's 1-based position from its own content collection frontmatter
 * (`sidebar.order`), indexed once per Astro build.
 */
export async function getLessonOrderForRoute(routeId: string): Promise<number | undefined> {
  const map = await getLessonOrderMap();
  return map.get(routeId);
}
