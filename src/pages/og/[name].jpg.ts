// /og/<hearing id>.jpg for every hearing, and /og/<page>.jpg for the main pages.
import type { APIRoute, GetStaticPaths } from 'astro';
import { hearings, dateLong } from '../../lib/data';
import { ogImage } from '../../lib/og';

export const PAGES: Record<string, string> = {
  paratiritirio: 'Παρατηρητήριο',
  prosopa: 'Πρόσωπα',
  podcast: 'Πόντκαστ',
  eggrafa: 'Έγγραφα',
  slapp: 'SLAPP',
  schetika: 'Σχετικά',
  thimata: 'Θύματα',
};

export const getStaticPaths: GetStaticPaths = async () => {
  const hs = await hearings();
  return [
    ...hs.map((h) => ({
      params: { name: h.id },
      props: { big: String(h.data.number).padStart(2, '0'), line1: dateLong(h.data.date), line2: `Δικάσιμος #${h.data.number} · ${h.data.round}`, tone: h.data.number % 2 ? 'red' : 'blue' },
    })),
    ...Object.entries(PAGES).map(([name, big], i) => ({ params: { name }, props: { big, line1: 'ypoklopes.gr', tone: i % 2 ? 'blue' : 'red' } })),
  ];
};

export const GET: APIRoute = async ({ props }) =>
  new Response(await ogImage(props as any), { headers: { 'Content-Type': 'image/jpeg' } });
