// sitemap.xml for search engines: every page of the site, hearings included.
import type { APIRoute } from 'astro';
import { hearings, hearingUrl } from '../lib/data';

export const GET: APIRoute = async ({ site }) => {
  const pages = ['/', '/paratiritirio/', '/prosopa/', '/thimata/', '/podcast/', '/eggrafa/', '/slapp/', '/schetika/'];
  const all = await hearings();
  const urls = [
    ...pages.map((p) => ({ loc: p, lastmod: '' })),
    ...all.map((h) => ({ loc: hearingUrl(h), lastmod: h.data.date.toISOString().slice(0, 10) })),
  ];
  const body = `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
${urls.map((u) => `  <url><loc>${new URL(u.loc, site)}</loc>${u.lastmod ? `<lastmod>${u.lastmod}</lastmod>` : ''}</url>`).join('\n')}
</urlset>
`;
  return new Response(body, { headers: { 'Content-Type': 'application/xml; charset=utf-8' } });
};
