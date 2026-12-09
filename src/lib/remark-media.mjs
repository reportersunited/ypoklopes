// Media inside hearing texts.
//
// 1. Embeds: a paragraph that is only a YouTube, X/Twitter or Instagram link becomes an embed,
//    shown directly in the page.
// 2. Images: a paragraph that is only an image becomes a figure; the image title becomes its caption:
//    ![Περιγραφή για όσους δεν βλέπουν](./images/foto.jpg "Λεζάντα κάτω από την εικόνα")

const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

function detect(url) {
  let m;
  if ((m = url.match(/^https?:\/\/(?:www\.|m\.)?(?:youtube\.com\/(?:watch\?(?:.*&)?v=|shorts\/|embed\/)|youtu\.be\/)([\w-]{11})/)))
    return { kind: 'youtube', name: 'YouTube', id: m[1], noun: 'το βίντεο', label: 'Βίντεο' };
  if ((m = url.match(/^https?:\/\/(?:www\.|mobile\.)?(?:twitter|x)\.com\/(\w+)\/status(?:es)?\/(\d+)/)))
    return { kind: 'x', name: 'X', id: m[2], user: m[1], noun: 'την ανάρτηση', label: 'Ανάρτηση' };
  if ((m = url.match(/^https?:\/\/(?:www\.)?instagram\.com\/(?:[\w.]+\/)?(p|reel|tv)\/([\w-]+)/)))
    return { kind: 'instagram', name: 'Instagram', id: m[2], type: m[1], noun: 'την ανάρτηση', label: 'Ανάρτηση' };
  return null;
}

function embedHtml(url, e, label) {
  const open = e.kind === 'youtube' ? `https://www.youtube.com/watch?v=${e.id}`
    : e.kind === 'x' ? `https://x.com/${e.user}/status/${e.id}`
    : `https://www.instagram.com/${e.type}/${e.id}/`;
  const title = label && !/^https?:/.test(label) ? label : `${e.label} στο ${e.name}`;
  if (e.kind === 'youtube')
    return `<figure class="embed embed-youtube"><div class="embed-frame"><iframe src="https://www.youtube-nocookie.com/embed/${esc(e.id)}?rel=0" title="${esc(title)}" loading="lazy" allow="encrypted-media; picture-in-picture; fullscreen" allowfullscreen referrerpolicy="strict-origin-when-cross-origin"></iframe></div></figure>`;
  // X and Instagram: their own embed code. Until their script runs (or if it is blocked), readers see a link.
  if (e.kind === 'x')
    return `<figure class="embed embed-x"><blockquote class="twitter-tweet" data-dnt="true" lang="el"><a href="${esc(open)}">${esc(title)}</a></blockquote></figure>`;
  return `<figure class="embed embed-instagram"><blockquote class="instagram-media" data-instgrm-permalink="${esc(open)}" data-instgrm-version="14"><a href="${esc(open)}">${esc(title)}</a></blockquote></figure>`;
}

const textOf = (n) => (n.type === 'text' ? n.value : (n.children || []).map(textOf).join(''));

export default function remarkMedia() {
  return (tree) => {
    const kids = tree.children || [];
    kids.forEach((node, i) => {
      if (node.type !== 'paragraph') return;
      const parts = node.children.filter((c) => !(c.type === 'text' && !c.value.trim()));
      if (parts.length !== 1) return;
      const only = parts[0];
      if (only.type === 'link') {
        const e = detect(only.url);
        if (e) kids[i] = { type: 'html', value: embedHtml(only.url, e, textOf(only).trim()) };
      } else if (only.type === 'image') {
        node.data = { ...(node.data || {}), hName: 'figure', hProperties: { className: ['fig'] } };
        if (only.title) {
          node.children = [only, { type: 'paragraph', data: { hName: 'figcaption' }, children: [{ type: 'text', value: only.title }] }];
          only.title = null;
        } else node.children = [only];
      }
    });
  };
}
