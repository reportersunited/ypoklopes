"""Convert the WordPress export into Markdown hearing files with frontmatter.

Usage: python3 -I scripts/import_wordpress.py <wp.xml> <out_dir> <report.json>

The hearing date is the post date in the export (corrected in WordPress); the date written
in the text is only checked against it. "Επόμενη δικάσιμος: …" becomes the `next` field.
Illustration credits (Εικονογράφηση: Spoovio, 🎨 @spoovio) and the closing "Διάβασε την έρευνά μας"
paragraph are removed.
"""
import sys, re, json, html, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from next_hearing import extract as extract_next, yaml as next_yaml
import xml.etree.ElementTree as ET
from markdownify import markdownify as md

NS = {
    'wp': 'http://wordpress.org/export/1.2/',
    'content': 'http://purl.org/rss/1.0/modules/content/',
    'excerpt': 'http://wordpress.org/export/1.2/excerpt/',
}
src, out_dir, report_path = sys.argv[1:4]
root = ET.parse(src).getroot().find('channel')

# Publication dates in the export that are clearly wrong (see report).
DATE_FIXES = {}  # all hearing dates are now read from the summaries themselves

def yaml_str(s):
    return json.dumps(s or '', ensure_ascii=False)

report = []
for it in root.findall('item'):
    if it.findtext('wp:post_type', namespaces=NS) != 'post':
        continue
    if it.findtext('wp:status', namespaces=NS) == 'trash':
        continue
    title = html.unescape(it.findtext('title') or '').strip()
    m = re.match(r'Δικάσιμος\s*#(\d+)\s*:\s*(.*)', title)
    num, headline = (m.group(1), m.group(2).strip()) if m else ('0', title)
    slug = it.findtext('wp:post_name', namespaces=NS) or ''
    issues = []
    if not slug:
        slug = f'dikasimos-{num}'
        issues.append('Κενό slug στην εξαγωγή· ορίστηκε αυτόματα.')
    date = (it.findtext('wp:post_date', namespaces=NS) or '')[:10]
    if num in DATE_FIXES:
        date, note = DATE_FIXES[num]
        issues.append(note)
    meta = {x.findtext('wp:meta_key', namespaces=NS): x.findtext('wp:meta_value', namespaces=NS) or ''
            for x in it.findall('wp:postmeta', namespaces=NS)}
    excerpt = (it.findtext('excerpt:encoded', namespaces=NS) or '').strip()
    body = it.findtext('content:encoded', namespaces=NS) or ''

    # Byline lives in the first h4: "Ρεπορτάζ: ...<br>Εικονογράφηση: ..."
    authors, illustrator = [], ''
    bm = re.search(r'<h4[^>]*>(.*?)</h4>', body, re.S)
    if bm and 'Ρεπορτάζ' in bm.group(1):
        txt = re.sub(r'<[^>]+>', '\n', bm.group(1))
        for line in txt.splitlines():
            line = html.unescape(line).strip()
            if line.startswith('Ρεπορτάζ'):
                authors = [a.strip() for a in re.split(r',| και ', line.split(':', 1)[1]) if a.strip()]
            elif line.startswith('Εικονογράφηση'):
                pass  # illustration credits are not shown on the site
        body = body.replace(bm.group(0), '', 1)

    # Embeds become a link on its own line; the site shows it as an embed.
    def embed(mo):
        url = re.search(r'https?://[^\s"<\\]+', mo.group(0))
        return f'<p><a href="{url.group(0)}">{url.group(0)}</a></p>' if url else ''
    body = re.sub(r'<!-- wp:embed.*?<!-- /wp:embed -->', embed, body, flags=re.S)
    body = re.sub(r'<!--.*?-->', '', body, flags=re.S)

    docs = sorted(set(re.findall(r'https://www\.documentcloud\.org/documents/[^"\s]+', body)))
    images = re.findall(r'<img[^>]+src="([^"]+)"', body)
    # Drop the generic closing "read our investigation / support us" paragraph; the site footer carries it.
    body = re.sub(r'<p>\s*Διάβασε την <a[^>]*>έρευνά</a>.*?</p>', '', body, flags=re.S)

    text = md(body, heading_style='ATX', bullets='-', escape_asterisks=False, escape_underscores=False)
    text = re.sub(r'\n{3,}', '\n\n', text).replace(' ', ' ').strip()
    # Dateline "**10 Απριλίου 2025. Μονομελές Πρωτοδικείο Αθηνών. ... Δικάσιμος 2.**" -> frontmatter
    location = ''
    lm = re.match(r'\*\*\s*(\d{1,2} \S+ \d{4})\.\s*(.*?)\s*Δικάσιμος \d+\.?\s*\*\*\s*', text)
    if lm:
        location = lm.group(2).strip().rstrip('.')
        text = text[lm.end():]
    text = re.sub(r'^\*\*\s*\*\*', '', text, flags=re.M)
    # Remove illustration credits and the closing "read our investigation" paragraph
    paras = re.split(r'\n\s*\n', text)
    paras = [p for p in paras if not re.match(r'^\s*(🎨\s*@?spoovio|\**Εικονογράφηση\**\s*:)', p, re.I)
             and not re.match(r'^\s*Διάβασε την .*έρευν', p)]
    text = '\n\n'.join(paras)
    text, nxt = extract_next(text)
    # Hearing date as stated in the text (more reliable than the WP publish date)
    GR = {'Ιανουαρίου': 1, 'Φεβρουαρίου': 2, 'Μαρτίου': 3, 'Απριλίου': 4, 'Μαΐου': 5, 'Ιουνίου': 6,
          'Ιουλίου': 7, 'Αυγούστου': 8, 'Σεπτεμβρίου': 9, 'Οκτωβρίου': 10, 'Νοεμβρίου': 11, 'Δεκεμβρίου': 12}
    head = (lm.group(1) + ' ' if lm else '') + text[:400]
    dm = re.search(r'(\d{1,2})\.(\d{1,2})\.(20\d\d)', head)
    gm = re.search(r'(\d{1,2}) (' + '|'.join(GR) + r') (20\d\d)', head)
    hearing_date = ''
    if gm and (not dm or gm.start() < dm.start()):
        hearing_date = f'{gm.group(3)}-{GR[gm.group(2)]:02d}-{int(gm.group(1)):02d}'
    elif dm:
        hearing_date = f'{dm.group(3)}-{int(dm.group(2)):02d}-{int(dm.group(1)):02d}'
    if hearing_date and hearing_date != date:
        issues.append(f'Η ημερομηνία στο κείμενο ({hearing_date}) διαφέρει από την ημερομηνία της ανάρτησης ({date}). Κρατήθηκε της ανάρτησης.')

    fm = [
        '---',
        f'number: {int(num)}',
        f'title: {yaml_str(headline)}',
        f'date: {date}',
        'round: "Αʹ βαθμός"',
        f'location: {yaml_str(location)}',
        f'authors: {json.dumps(authors, ensure_ascii=False)}',
        f'excerpt: {yaml_str(excerpt)}',
        f'seoTitle: {yaml_str(meta.get("_yoast_wpseo_title", ""))}',
        f'seoDescription: {yaml_str(meta.get("_yoast_wpseo_metadesc", ""))}',
        f'documents: {json.dumps(docs, ensure_ascii=False)}',
        f'wpSlug: {yaml_str(it.findtext("wp:post_name", namespaces=NS) or "")}',
        *next_yaml(nxt),
        'newPeople: []',
        '---', '',
    ]
    fname = f'{int(num):02d}-{slug}.md'
    with open(f'{out_dir}/{fname}', 'w', encoding='utf-8') as f:
        f.write('\n'.join(fm) + text.strip() + '\n')
    report.append({'number': int(num), 'file': fname, 'date': date, 'title': headline,
                   'authors': authors, 'issues': issues, 'images': images, 'documents': docs,
                   'chars': len(text), 'excerpt': excerpt})

report.sort(key=lambda r: r['number'])
json.dump(report, open(report_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(report), 'hearings written')
