import { SITE_ORIGIN } from '../../trail-post/bio/markdown';
import { loadNews } from '../../trail-post/news';
import { CHROME_STRINGS } from '../../lib/i18n/chrome';

export const prerender = true;
const page = SITE_ORIGIN + '/whats-new/';
const feed = page + 'atom.xml';

// Only validated slugs and track ids occur in attributes. Escape all text nodes.
const xml = (value: string) =>
  value.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');

export function renderAtom(news: ReturnType<typeof loadNews>) {
  const updated = Math.max(...news.map((item) => Date.parse(item.updated ?? item.published)));
  return `<?xml version="1.0" encoding="utf-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <id>${feed}</id>
  <link rel="self" href="${feed}" type="application/atom+xml"/>
  <link rel="alternate" href="${page}" type="text/html"/>
  <title>${xml(CHROME_STRINGS.uk['nav.whatsNew'])} / ${xml(CHROME_STRINGS.en['nav.whatsNew'])}</title>
  <author><name>Learn Ukrainian</name></author>
  <updated>${new Date(updated).toISOString()}</updated>
${news
  .map(
    (item) => `  <entry>
    <id>${page}#${item.id}</id>
    <title>${xml(item.uk_title)} / ${xml(item.en_title)}</title>
    <link rel="alternate" href="${SITE_ORIGIN}${item.href}" hreflang="${item.kind === 'a1' ? 'en' : 'uk'}"/>
    <published>${item.published}</published>
    <updated>${item.updated ?? item.published}</updated>
    <summary type="xhtml"><div xmlns="http://www.w3.org/1999/xhtml">
      <p xml:lang="uk">${xml(item.uk)}</p>
      <p xml:lang="en">${xml(item.en)}</p>
    </div></summary>
  </entry>`,
  )
  .join('\n')}
</feed>
`;
}

export const GET = () =>
  new Response(renderAtom(loadNews()), {
    headers: { 'Content-Type': 'application/atom+xml; charset=utf-8' },
  });
