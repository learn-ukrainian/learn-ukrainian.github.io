import type { APIRoute } from 'astro';
import sharp from 'sharp';
import { loadStories, pictureOf } from './stories';

// The list thumbnails crop the illustration. Keep the whole picture for the reader.
export function getStaticPaths() {
  return loadStories()
    .filter((story) => story.picture && (story.pictureWidth ?? 0) > 360)
    .map((story) => ({ params: { story: story.href.slice(1, -1) }, props: { story } }));
}

export const GET: APIRoute = async ({ props }) => {
  const cover = await sharp(pictureOf(props.story))
    .resize({ width: 360, withoutEnlargement: true })
    .webp({ quality: 90 })
    .toBuffer();
  return new Response(new Uint8Array(cover), { headers: { 'Content-Type': 'image/webp' } });
};
