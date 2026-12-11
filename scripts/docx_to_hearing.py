"""Convert a filled-in "Πρότυπο δικασίμου" Word file into a hearing Markdown file for the site.

Usage: python3 scripts/docx_to_hearing.py hearing.docx [out_dir]
Writes  out_dir/<file>.md  and  out_dir/images/*  (upload both to src/content/hearings/),
and prints warnings to check before publishing.
"""
import json, os, re, sys, unicodedata
from datetime import date
import docx
from docx.oxml.ns import qn
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from next_hearing import extract as extract_next, yaml as next_yaml

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'src')

GROUPS = {'εδρα': 'bench', 'δικαστ': 'bench', 'προεδρ': 'bench', 'μαρτυρ': 'witnesses', 'εισαγγελ': 'prosecution', 'θυματ': 'victims-lawyers',
          'υπερασπισ': 'defence-lawyers', 'κατηγορουμεν': 'defendants'}
MONTHS = ['ιανουαρ', 'φεβρουαρ', 'μαρτ', 'απριλ', 'μαι', 'ιουν', 'ιουλ', 'αυγουστ', 'σεπτεμβρ', 'οκτωβρ', 'νοεμβρ', 'δεκεμβρ']
LATIN = dict(zip('αβγδεζηθικλμνξοπρσςτυφχψω', ['a', 'v', 'g', 'd', 'e', 'z', 'i', 'th', 'i', 'k', 'l', 'm', 'n', 'x', 'o', 'p', 'r', 's', 's', 't', 'y', 'f', 'ch', 'ps', 'o']))
STOP = {'o', 'i', 'to', 'ta', 'oi', 'tou', 'tis', 'ton', 'tin', 'ti', 'kai', 'gia', 'sto', 'sti', 'stin', 'ston', 'apo', 'me', 'se', 'na', 'deigma', 'paradeigma'}


def plain(s):
    return ''.join(c for c in unicodedata.normalize('NFD', s) if unicodedata.category(c) != 'Mn').lower()


def slugify(text, words=5):
    s = plain(text)
    s = s.replace('ου', 'ou').replace('αυ', 'av').replace('ευ', 'ev')
    s = re.sub(r'(^|\s)μπ', r'\1b', s); s = re.sub(r'(^|\s)ντ', r'\1d', s); s = re.sub(r'(^|\s)γκ', r'\1g', s)
    s = ''.join(LATIN.get(c, c) for c in s)
    parts = [w for w in re.split(r'[^a-z0-9]+', s) if w and w not in STOP]
    return '-'.join(parts[:words])


def parse_date(s):
    s = plain(s.strip())
    m = re.search(r'(\d{1,2})[./-](\d{1,2})[./-](\d{4})', s)
    if m:
        return date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
    m = re.search(r'(\d{1,2})\s+([α-ω]+)\s+(\d{4})', s)
    if m:
        for i, stem in enumerate(MONTHS):
            if m.group(2).startswith(stem):
                return date(int(m.group(3)), i + 1, int(m.group(1)))
    return None


# ---------- Word → Markdown ----------
class Ctx:
    def __init__(self, doc, img_dir, base):
        self.doc, self.img_dir, self.base, self.n_img, self.warn = doc, img_dir, base, 0, []

    def rel_target(self, rid):
        rel = self.doc.part.rels.get(rid)
        return rel.target_ref if rel is not None else None

    def save_image(self, rid):
        part = self.doc.part.related_parts[rid]
        ext = {'image/jpeg': 'jpg', 'image/png': 'png', 'image/gif': 'gif', 'image/webp': 'webp'}.get(part.content_type, 'png')
        self.n_img += 1
        name = f'{self.base}-{self.n_img}.{ext}'
        os.makedirs(self.img_dir, exist_ok=True)
        open(os.path.join(self.img_dir, name), 'wb').write(part.blob)
        return name


def run_fmt(r):
    rpr = r.find(qn('w:rPr'))
    def on(tag):
        if rpr is None: return False
        el = rpr.find(qn(tag))
        return el is not None and el.get(qn('w:val')) not in ('0', 'false')
    return on('w:b'), on('w:i')


def esc(text):
    return text.replace('\\', '\\\\').replace('*', '\\*').replace('_', '\\_').replace('<', '&lt;')


def wrap(text, b, i):
    if not text.strip() or not (b or i):
        return text
    lead = text[:len(text) - len(text.lstrip())]; trail = text[len(text.rstrip()):]
    core = text.strip()
    mark = '**' if b and not i else '*' if i and not b else '***'
    return f'{lead}{mark}{core}{mark}{trail}'


def para_parts(p, ctx):
    """Returns (markdown text, [image markdown]) for one paragraph."""
    segs, images = [], []  # segs: (text, bold, italic) or ('LINK', text, url)

    def runs(el, sink):
        for r in el.iter(qn('w:r')):
            b, i = run_fmt(r)
            for ch in r:
                if ch.tag == qn('w:t'):
                    sink.append((ch.text or '', b, i))
                elif ch.tag in (qn('w:tab'),):
                    sink.append((' ', b, i))
                elif ch.tag in (qn('w:br'), qn('w:cr')):
                    sink.append((' ', b, i))
                elif ch.tag == qn('w:drawing'):
                    blip = ch.find('.//' + qn('a:blip'))
                    pr = ch.find('.//' + qn('wp:docPr'))
                    if blip is not None:
                        name = ctx.save_image(blip.get(qn('r:embed')))
                        alt = (pr.get('descr') or pr.get('title') or '') if pr is not None else ''
                        images.append((name, alt))

    for el in p._p:
        if el.tag == qn('w:r'):
            runs(el, segs)
        elif el.tag == qn('w:hyperlink'):
            url = ctx.rel_target(el.get(qn('r:id'))) if el.get(qn('r:id')) else None
            inner = []; runs(el, inner)
            text = ''.join(x[0] for x in inner)
            if url:
                segs.append(('LINK', text, url))
            else:
                segs += inner
        elif el.tag in (qn('w:ins'), qn('w:smartTag'), qn('w:sdt')):
            inner = []; runs(el, inner); segs += inner

    # merge neighbouring runs with the same formatting, then write Markdown
    out, buf, fmt = [], '', None
    def flush():
        nonlocal buf
        if buf: out.append(wrap(esc(buf), *fmt))
        buf = ''
    for s in segs:
        if s[0] == 'LINK':
            flush()
            _, text, url = s
            url = re.sub(r'^https?://(www\.)?ypoklopes\.gr', '', url) or '/'
            text = text.strip()
            out.append(url if text == url or not text else f'[{esc(text)}]({url})')
            continue
        if (s[1], s[2]) != fmt:
            flush(); fmt = (s[1], s[2])
        buf += s[0]
    flush()
    text = re.sub(r'[  ]+', ' ', ''.join(out)).strip()
    return text, images


def is_list(p):
    ppr = p._p.pPr
    return ppr is not None and ppr.numPr is not None


def table_rows(tbl):
    return [[c.text.strip() for c in row.cells] for row in tbl.rows]


# ---------- known people ----------
def known_people():
    names = [p['name'] for p in json.load(open(os.path.join(SRC, 'data', 'people.json'), encoding='utf-8'))]
    for f in os.listdir(os.path.join(SRC, 'content', 'hearings')):
        if f.endswith('.md') and not f.startswith('_'):
            fm = open(os.path.join(SRC, 'content', 'hearings', f), encoding='utf-8').read().split('\n---', 1)[0]
            names += re.findall(r'-\s*name:\s*"([^"]+)"', fm)
    return names


def stem(name):
    last = name.split()[-1]
    m = re.search(r'(ος|ός|ης|ής|ας|άς|ές|ες)$', last)
    s = last[:-2] if m else last[:-1] if last.endswith('ς') else last
    return s if len(s) >= 4 else last


def convert(path, out_dir):
    d = docx.Document(path)
    body = d.element.body
    fields, people, blocks, nextf = {}, [], [], {}

    # split the document: tables (fields, new people) and the text after "Κείμενο"
    started = not any(p.style.name.startswith('Heading') and 'Κείμενο' in p.text for p in d.paragraphs)
    items = []
    for el in body:
        if el.tag == qn('w:tbl'):
            items.append(('table', docx.table.Table(el, d)))
        elif el.tag == qn('w:p'):
            items.append(('p', docx.text.paragraph.Paragraph(el, d)))
    for kind, obj in items:
        if kind == 'table':
            rows = table_rows(obj)
            head = [plain(c) for c in rows[0]] if rows else []
            if head and 'ονομα' in head[0]:
                for r in rows[1:]:
                    if r and r[0]:
                        people.append(r + [''] * (4 - len(r)))
            elif head and head[0].startswith('επομενη'):
                for r in rows[1:]:
                    if len(r) >= 2 and r[0] and r[1]:
                        nextf[plain(r[0])] = r[1].strip()
            else:
                for r in rows:
                    if len(r) >= 2 and r[0] and r[1]:
                        fields[plain(r[0])] = r[1]
        elif kind == 'p':
            if not started:
                if obj.style.name.startswith('Heading') and 'Κείμενο' in obj.text:
                    started = True
                continue
            blocks.append(obj)

    def field(*keys, exclude='google'):
        for k, v in fields.items():
            if any(k.startswith(x) for x in keys) and (exclude is None or exclude not in k):
                return v.strip()
        return ''

    warn = []
    number = int(re.sub(r'\D', '', field('αριθμ')) or 0)
    rv = plain(field('βαθμ'))
    rnd = 'Βʹ βαθμός' if 'εφετ' in rv or rv.startswith('β') or 'δευτερ' in rv else 'Αʹ βαθμός'
    dt = parse_date(field('ημερομην'))
    title = field('τιτλος')
    if not number: warn.append('Δεν βρέθηκε αριθμός δικασίμου.')
    if not dt: warn.append('Δεν βρέθηκε ημερομηνία (π.χ. 29.1.2027).')
    if not title: warn.append('Δεν βρέθηκε τίτλος.')
    slug = slugify(re.sub(r'\[.*?\]', '', title))
    base = f'{200 + number}-efeteio-{number}-{slug}' if rnd == 'Βʹ βαθμός' else f'{number:02d}-dikasimos-{number}-{slug}'
    ctx = Ctx(d, os.path.join(out_dir, 'images'), f'efeteio-{number}' if rnd == 'Βʹ βαθμός' else f'dikasimos-{number}')

    # body
    md, pending_imgs = [], []
    for p in blocks:
        text, imgs = para_parts(p, ctx)
        for name, alt in imgs:
            md.append({'img': name, 'alt': alt, 'cap': ''})
        if not text:
            continue
        cap = re.match(r'^λεζαντα\s*:\s*', plain(text))
        if cap and md and isinstance(md[-1], dict):
            md[-1]['cap'] = text.split(':', 1)[1].strip()
            continue
        if is_list(p) and not re.match(r'^\W', text):
            text = '▪️ ' + text
        md.append(text)
    lines = []
    for b in md:
        if isinstance(b, dict):
            alt = b['alt'] or b['cap'] or 'Εικόνα'
            cap = f' "{b["cap"].replace(chr(34), "”")}"' if b['cap'] else ''
            lines.append(f'![{esc(alt)}](./images/{b["img"]}{cap})')
            if not b['alt']:
                warn.append(f'Η εικόνα {b["img"]} δεν έχει περιγραφή (alt). Χρησιμοποιήθηκε η λεζάντα.')
        else:
            lines.append(b)

    # people
    known = known_people()
    new = []
    for name, grp, role, testified in people:
        name = name.strip()
        if name in known:
            warn.append(f'Ο/Η {name} υπάρχει ήδη στα Πρόσωπα· δεν προστέθηκε ξανά.')
            continue
        g = next((v for k, v in GROUPS.items() if k in plain(grp)), None)
        if not g:
            warn.append(f'Άγνωστη ομάδα «{grp}» για {name}· μπήκε «witnesses».'); g = 'witnesses'
        new.append({'name': name, 'group': g, 'role': role.strip(), 'testified': plain(testified).startswith('ν')})
    body_text = '\n'.join(lines)
    for np in new:
        if stem(np['name']) not in body_text:
            warn.append(f'Το επώνυμο του/της {np["name"]} δεν βρέθηκε στο κείμενο.')
    # names in the text that look like people and are not known
    known_all = known + [n['name'] for n in new]
    stems = {stem(n) for n in known_all}
    cand = set(re.findall(r'\b([Α-ΩΆ-Ώ][α-ωά-ώ]+ [Α-ΩΆ-Ώ][α-ωά-ώ]{3,})\b', body_text))
    for c in sorted(cand):
        if not any(s in c for s in stems) and not re.match(r'^(Στις|Στο|Στη|Η|Ο|Το|Για|Κατά|Όταν|Από|Με|Εφετ|Κλητ|Αρείου|Ανώτατ|Δικαστ|Εθνικ|Ελληνικ|Ευρωπα)', c):
            warn.append(f'Πιθανό νέο πρόσωπο στο κείμενο: «{c}». Αν είναι, πρόσθεσέ το στα νέα πρόσωπα.')

    # next hearing: its own table; an old-style "Επόμενη δικάσιμος: …" line in the text also works
    nxt = None
    nf = lambda key: next((v for k, v in nextf.items() if k.startswith(key)), '')
    if nf('ημερομην'):
        nd = parse_date(nf('ημερομην'))
        if nd:
            nxt = {'date': nd.isoformat()}
            for k, key in (('time', 'ωρα'), ('place', 'τοπος'), ('note', 'σημειωσ')):
                if nf(key): nxt[k] = nf(key)
        else:
            warn.append(f'Δεν διαβάστηκε η ημερομηνία της επόμενης δικασίμου «{nf("ημερομην")}».')
    joined, from_text = extract_next('\n\n'.join(lines))
    if from_text:
        lines = re.split(r'\n\n', joined)
        if not nxt:
            nxt = from_text
            warn.append('Η επόμενη δικάσιμος βρέθηκε στο κείμενο και μεταφέρθηκε στο δικό της πεδίο.')
        else:
            warn.append('Η επόμενη δικάσιμος υπήρχε και στο κείμενο· κρατήθηκε ο πίνακας και αφαιρέθηκε η γραμμή.')

    authors = [a.strip() for a in re.split(r',| και ', field('ρεπορταζ')) if a.strip()]
    docs = re.findall(r'https?://\S+', field('εγγραφ'))
    q = lambda s: json.dumps(s, ensure_ascii=False)
    fm = ['---', f'number: {number}', f'round: {q(rnd)}', f'date: {dt.isoformat() if dt else ""}', f'title: {q(title)}',
          f'excerpt: {q(field("περιληψ"))}', f'authors: {q(authors)}', f'location: {q(field("τοπος", "τοποθεσ"))}',
          f'seoTitle: {q(field("τιτλος για", exclude=None))}', f'seoDescription: {q(field("περιγραφη", exclude=None))}']
    if field('πρωτη ενημερ').lower().startswith('ναι'):
        fm.append('preliminary: true')
    fm.append('documents:' + (''.join(f'\n  - {q(u)}' for u in docs) if docs else ' []'))
    fm += next_yaml(nxt)
    if new:
        fm.append('newPeople:')
        for n in new:
            fm += [f'  - name: {q(n["name"])}', f'    group: {n["group"]}', f'    role: {q(n["role"])}']
            if n['testified']:
                fm.append('    testified: true')
    else:
        fm.append('newPeople: []')
    fm.append('---')
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, base + '.md')
    open(out, 'w', encoding='utf-8').write('\n'.join(fm) + '\n' + '\n\n'.join(lines) + '\n')
    return out, ctx.n_img, warn


if __name__ == '__main__':
    out, n, warn = convert(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else '.')
    print('Αρχείο:', out, '| εικόνες:', n)
    for w in warn:
        print(' ! ' + w)
