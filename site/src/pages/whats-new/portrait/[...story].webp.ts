import type { APIContext } from 'astro';
import sharp from 'sharp';
import { loadPublished, readPicture } from '../../../trail-post/bio/catalog';

export function getStaticPaths() {
  return loadPublished().map(({ person, slug, opening }) => ({
    params: { story: 'bio-' + person },
    props: { slug, image: opening.file + '@2x.webp' },
  }));
}

export const GET = async ({ props }: Pick<APIContext, 'props'>) => {
  const source = sharp(readPicture(props.slug, props.image));
  const { width, height } = await source.metadata();
  // Match the news frame's 4:5 cover crop and 50% 24% object position.
  const cropWidth = Math.min(width, Math.round((height * 4) / 5));
  const cropHeight = Math.min(height, Math.round((width * 5) / 4));
  const portrait = await source
    .extract({
      left: Math.round((width - cropWidth) / 2),
      top: Math.round((height - cropHeight) * 0.24),
      width: cropWidth,
      height: cropHeight,
    })
    .resize(240, 300, { fit: 'fill', withoutEnlargement: true })
    .webp({ quality: 74 })
    .toBuffer();
  return new Response(new Uint8Array(portrait), { headers: { 'Content-Type': 'image/webp' } });
};
