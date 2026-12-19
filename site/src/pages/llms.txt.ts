import type { APIRoute } from 'astro';
import { loadPublished } from '../trail-post/bio/catalog';
import { renderLlmsTxt } from '../trail-post/bio/markdown';

export const prerender = true;

export const GET: APIRoute = () =>
  new Response(renderLlmsTxt(loadPublished()), {
    headers: {
      'Content-Type': 'text/plain; charset=utf-8',
    },
  });
