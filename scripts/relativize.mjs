// Makes a copy of the built site in which every internal link points to a real
// file by a relative path (e.g. "/paratiritirio/" -> "../paratiritirio/index.html").
// Used only for the Claude preview, which serves files without folder indexes.
// The real deployment uses the normal build in dist/.
// Usage: node scripts/relativize.mjs <built dir> <out dir>
import { cpSync, rmSync, renameSync, readdirSync, readFileSync, writeFileSync, existsSync, statSync } from 'node:fs';
import { join, relative, dirname, posix } from 'node:path';

const [src, out] = process.argv.slice(2);
rmSync(out, { recursive: true, force: true });
cpSync(src, out, { recursive: true });

const walk = (d) => readdirSync(d).flatMap((f) => { const p = join(d, f); return statSync(p).isDirectory() ? walk(p) : [p]; });
// The preview host reserves names that start with "_": rename them and their references.
const renames = [];
for (const f of walk(out)) { const b = f.split('/').pop(); if (b.startsWith('_')) { const nb = 'u' + b; renameSync(f, join(dirname(f), nb)); renames.push([b, nb]); } }
if (renames.length) for (const f of walk(out)) if (/\.(html|css|js)$/.test(f)) {
  let s = readFileSync(f, 'utf8'); for (const [a, b] of renames) s = s.split('/' + a).join('/' + b); writeFileSync(f, s);
}
const files = walk(out);

function target(url) {
  const m = url.match(/^([^?#]*)(.*)$/);
  let path = m[1];
  if (path.endsWith('/')) path += 'index.html';
  else if (!posix.extname(path) && existsSync(join(out, path, 'index.html'))) path += '/index.html';
  return { path, rest: m[2] };
}
function rel(fromFile, url) {
  const { path, rest } = target(url);
  let r = relative(dirname(fromFile), join(out, path)).split('\\').join('/');
  if (!r.startsWith('.')) r = './' + r;
  return r + rest;
}

for (const f of files) {
  if (f.endsWith('.html')) {
    let s = readFileSync(f, 'utf8');
    s = s.replace(/(\s(?:href|src|action)=)(["'])(\/(?!\/)[^"']*)\2/g, (_, a, q, u) => `${a}${q}${rel(f, u)}${q}`);
    writeFileSync(f, s);
  } else if (f.endsWith('.css')) {
    let s = readFileSync(f, 'utf8');
    s = s.replace(/url\((["']?)(\/(?!\/)[^)"']+)\1\)/g, (_, q, u) => `url(${q}${rel(f, u)}${q})`);
    writeFileSync(f, s);
  }
}
console.log(`relativized ${files.length} files into ${out}`);
