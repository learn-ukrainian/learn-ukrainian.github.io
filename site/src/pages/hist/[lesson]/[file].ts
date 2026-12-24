import type { APIRoute } from 'astro';
import { filesFor, loadPublished, readLessonFile } from '../../../trail-post/history/catalog';

// Only files that a published lesson names enter the static output.
export function getStaticPaths() {
  return loadPublished().flatMap((lesson) =>
    filesFor(lesson).map((file) => ({
      params: { lesson: lesson.slug, file },
      props: { slug: lesson.slug, file },
    })),
  );
}

export const GET: APIRoute = ({ props }) =>
  new Response(new Uint8Array(readLessonFile(props.slug, props.file)), {
    headers: { 'Content-Type': props.file.endsWith('.woff2') ? 'font/woff2' : 'image/webp' },
  });
