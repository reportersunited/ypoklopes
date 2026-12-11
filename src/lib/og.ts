// Social media thumbnails (1200×630 JPG), made at build time: the glitchy background,
// then the hearing's date, label and big number (or a page name), the logo and the site name.
import satori from 'satori';
import sharp from 'sharp';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const font = (f: string) => readFileSync(require.resolve(`@fontsource/commissioner/files/${f}`));
const FONTS = [
  // The font comes in two halves (Latin with digits, Greek); the card uses both, Latin first.
  { name: 'CL', data: font('commissioner-latin-600-normal.woff'), weight: 600 as const },
  { name: 'CG', data: font('commissioner-greek-600-normal.woff'), weight: 600 as const },
  { name: 'CL', data: font('commissioner-latin-400-normal.woff'), weight: 400 as const },
  { name: 'CG', data: font('commissioner-greek-400-normal.woff'), weight: 400 as const },
];
// Paths from the project folder (the build always runs there).
const here = (p: string) => join(process.cwd(), 'src', p);
const BG = { red: readFileSync(here('og/bg-red.jpg')), blue: readFileSync(here('og/bg-blue.jpg')) };
const logoSvg = (() => {
  const src = readFileSync(here('components/Logo.astro'), 'utf8');
  const svg = JSON.parse(src.match(/const svg = (".*?");\n/s)![1]) as string;
  return 'data:image/svg+xml;base64,' + Buffer.from(svg.replace(/currentColor/g, '#fff').replace('<svg ', '<svg fill="#fff" ')).toString('base64');
})();
const TONE = { red: '#c9382b', blue: '#22369a' };

/** Greek capitals without accents, as the site's small labels show them. */
// (The Greek numeral sign, U+0374 or U+02B9, is not in the font, so an apostrophe stands in for it.)
export const caps = (s: string) =>
  s.replace(/[\u0374\u02B9]/g, "'").normalize('NFD').replace(/[\u0300-\u036f]/g, '').toUpperCase().normalize('NFC');

const el = (type: string, style: Record<string, unknown>, children?: unknown) => ({ type, props: { style, children } });

export async function ogImage(o: { big: string; line1: string; line2?: string; tone: 'red' | 'blue' }) {
  const bigSize = o.big.length <= 2 ? 430 : Math.min(190, Math.floor(1000 / (0.58 * o.big.length)));
  const tree = el('div', { width: 1200, height: 630, display: 'flex', position: 'relative', fontFamily: 'CL, CG', color: '#fff' }, [
    el('div', { position: 'absolute', left: 64, top: 58, display: 'flex', flexDirection: 'column' }, [
      el('div', { fontSize: 17, fontWeight: 600, letterSpacing: 1.7 }, caps(o.line1)),
      ...(o.line2 ? [el('div', { fontSize: 17, fontWeight: 600, letterSpacing: 1.7, color: '#ff6b5e', marginTop: 8 }, caps(o.line2))] : []),
      el('div', { width: 56, height: 6, marginTop: 16, background: TONE[o.tone] }),
    ]),
    { type: 'img', props: { src: logoSvg, width: 110, height: 48.5, style: { position: 'absolute', right: 64, top: 52 } } },
    el('div', { position: 'absolute', left: o.big.length <= 2 ? 46 : 60, bottom: o.big.length <= 2 ? -40 : 175, fontSize: bigSize, fontWeight: 600, letterSpacing: -0.06 * bigSize, lineHeight: 1 }, o.big),
    el('div', { position: 'absolute', right: 64, bottom: 58, display: 'flex', flexDirection: 'column', alignItems: 'flex-end', textAlign: 'right' }, [
      el('div', { fontSize: 30, fontWeight: 600, lineHeight: 1.15 }, 'Η δίκη'),
      el('div', { fontSize: 30, fontWeight: 600, lineHeight: 1.15 }, 'των υποκλοπών'),
      el('div', { fontSize: 17, fontWeight: 400, color: '#c9c6bf', marginTop: 10 }, 'ypoklopes.gr'),
    ]),
  ]);
  const svg = await satori(tree as any, { width: 1200, height: 630, fonts: FONTS });
  return sharp(BG[o.tone]).composite([{ input: Buffer.from(svg) }]).jpeg({ quality: 84, progressive: true, mozjpeg: true }).toBuffer();
}
