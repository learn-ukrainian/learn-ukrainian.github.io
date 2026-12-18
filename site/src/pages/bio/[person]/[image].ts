import type { APIRoute } from 'astro';
import { imagesFor, loadPublished, readPicture } from '../../../trail-post/bio/catalog';

// Only enumerated files in published records enter the static output. No Vite image imports.
export function getStaticPaths() {
  return loadPublished().flatMap((story) =>
    imagesFor(story).map((image) => ({
      params: { person: story.slug, image },
      props: { person: story.slug, image },
    })),
  );
}

export const GET: APIRoute = ({ props }) =>
  new Response(new Uint8Array(readPicture(props.person, props.image)), {
    headers: { 'Content-Type': 'image/webp' },
  });
