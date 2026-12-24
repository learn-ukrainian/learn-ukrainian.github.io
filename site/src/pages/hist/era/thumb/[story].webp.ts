import type { APIRoute } from 'astro';
import sharp from 'sharp';
import { loadStories, pictureOf } from '../../../../trail-post/entrance/stories';

// Small pictures for lists. The full picture and its credit stand on the page of the story.
export function getStaticPaths() {
  return loadStories()
    .filter((story) => story.picture)
    .map((story) => ({ params: { story: story.kind + '-' + story.slug }, props: { story } }));
}

export const GET: APIRoute = async ({ props }) => {
  // Lessons show wide pictures. Cut from the top, they keep the heads of standing figures.
  const [width, height, position] =
    props.story.kind === 'life' ? [168, 210, sharp.strategy.attention] : [240, 160, 'top'];
  const small = await sharp(pictureOf(props.story))
    .resize(width, height, { fit: 'cover', position })
    .webp({ quality: 74 })
    .toBuffer();
  return new Response(new Uint8Array(small), { headers: { 'Content-Type': 'image/webp' } });
};
