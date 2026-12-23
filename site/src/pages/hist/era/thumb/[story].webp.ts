import type { APIRoute } from 'astro';
import sharp from 'sharp';
import { loadStories, pictureOf } from '../../../../trail-post/entrance/stories';

// Small pictures for lists. The full picture and its credit stand on the page of the story.
export function getStaticPaths() {
  return loadStories()
    .filter((story) => story.picture)
    .map((story) => ({ params: { story: story.slug }, props: { story } }));
}

export const GET: APIRoute = async ({ props }) => {
  const small = await sharp(pictureOf(props.story))
    .resize(168, 210, { fit: 'cover', position: sharp.strategy.attention })
    .webp({ quality: 74 })
    .toBuffer();
  return new Response(new Uint8Array(small), { headers: { 'Content-Type': 'image/webp' } });
};
