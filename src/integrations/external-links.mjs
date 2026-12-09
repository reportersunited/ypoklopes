// After the build, make every link to another website open in a new tab.
// Links to ypoklopes.gr itself and in-page links stay in the same tab.
import { readdir, readFile, writeFile } from 'node:fs/promises';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const OWN = /^https?:\/\/(www\.)?ypoklopes\.gr(\/|$)/i;

export function rewrite(html) {
  return html.replace(/<a\b[^>]*>/gi, (tag) => {
    const href = tag.match(/\shref=("([^"]*)"|'([^']*)')/i);
    const url = href ? (href[2] ?? href[3]) : '';
    if (!/^https?:\/\//i.test(url) || OWN.test(url) || /\starget=/i.test(tag)) return tag;
    let out = tag.replace(/>$/, ' target="_blank">');
    const rel = out.match(/\srel=("([^"]*)"|'([^']*)')/i);
    if (rel) {
      const words = new Set((rel[2] ?? rel[3]).split(/\s+/).filter(Boolean));
      words.add('noopener');
      out = out.replace(rel[0], ` rel="${[...words].join(' ')}"`);
    } else {
      out = out.replace(/>$/, ' rel="noopener">');
    }
    return out;
  });
}

async function* htmlFiles(dir) {
  for (const e of await readdir(dir, { withFileTypes: true })) {
    const p = join(dir, e.name);
    if (e.isDirectory()) yield* htmlFiles(p);
    else if (e.name.endsWith('.html')) yield p;
  }
}

export default function externalLinks() {
  return {
    name: 'external-links',
    hooks: {
      'astro:build:done': async ({ dir, logger }) => {
        let n = 0;
        for await (const file of htmlFiles(fileURLToPath(dir))) {
          const html = await readFile(file, 'utf8');
          const out = rewrite(html);
          if (out !== html) { await writeFile(file, out); n++; }
        }
        logger.info(`external links open in a new tab (${n} pages)`);
      },
    },
  };
}
