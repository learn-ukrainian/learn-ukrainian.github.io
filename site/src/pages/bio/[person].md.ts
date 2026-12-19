import type { APIRoute } from 'astro';
import { loadPublished } from '../../trail-post/bio/catalog';
import { renderBiographyMarkdown, type PublishedStory } from '../../trail-post/bio/markdown';

export const prerender = true;

export function getStaticPaths() {
  return loadPublished().map((story) => ({
    params: { person: story.slug },
    props: { story },
  }));
}

export const GET: APIRoute = ({ props }) =>
  new Response(renderBiographyMarkdown((props as { story: PublishedStory }).story), {
    headers: {
      'Content-Type': 'text/markdown; charset=utf-8',
    },
  });
