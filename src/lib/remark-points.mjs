// The summaries use emoji markers for their key points: 1️⃣ 2️⃣ … 🔟, 1️⃣1️⃣ 1️⃣2️⃣ …, ▪️ and 🗣️.
// This plugin removes the emoji and tags the paragraph, so the site can style
// the points consistently. Editors keep writing the emoji exactly as before.
const KEYCAP = /^\s*((?:\d\uFE0F?\u20E3[ \u00A0]?)+)\s*/; // "1️⃣ 1️⃣" (with a space) counts as 11 too
const TEN = /^\s*🔟\s*/;
const DOT = /^\s*▪️?\s*/;
const SPEAK = /^\s*🗣️?\s*/;

function tag(node, cls, n) {
  node.data = node.data || {};
  node.data.hProperties = { ...(node.data.hProperties || {}), className: [cls], ...(n ? { 'data-n': n } : {}) };
}

function walk(node) {
  if (node.type === 'paragraph' && node.children?.[0]?.type === 'text') {
    const t = node.children[0];
    let m;
    if ((m = t.value.match(KEYCAP))) { t.value = t.value.slice(m[0].length); tag(node, 'pt', m[1].replace(/\D/g, '').padStart(2, '0')); }
    else if ((m = t.value.match(TEN))) { t.value = t.value.slice(m[0].length); tag(node, 'pt', '10'); }
    else if ((m = t.value.match(SPEAK)) && m[0].trim()) { t.value = t.value.slice(m[0].length); tag(node, 'pt-quote'); }
    else if ((m = t.value.match(DOT)) && m[0].trim()) { t.value = t.value.slice(m[0].length); tag(node, 'pt-dot'); }
  }
  node.children?.forEach(walk);
}

export default function remarkPoints() {
  return (tree) => walk(tree);
}
