"""Collect every text on the site into one Excel file for editing.

Each row carries a hidden machine key (column G) so the edited file can be
applied back to the source exactly. A manifest.json copy is kept beside it.
"""
import glob, json, os, re, sys
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill, Border, Side
from openpyxl.worksheet.datavalidation import DataValidation

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from apply_texts import astro_pattern
ROOT = os.environ.get('SITE_SRC', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'src'))
OUT = sys.argv[1] if len(sys.argv) > 1 else 'ypoklopes-texts.xlsx'

GREEK = re.compile(r'[Ͱ-Ͽἀ-῿]')
WORD = re.compile(r'[A-Za-zͰ-Ͽἀ-῿]{2,}')
ROUND_KEYS = {'Αʹ βαθμός', 'Βʹ βαθμός'}
HUMAN_ATTRS = {'aria-label': 'Label read by screen readers (not visible)',
               'title': 'Page title (browser tab and search results)',
               'alt': 'Image description',
               'placeholder': 'Hint shown inside the form field',
               'description': 'Page description for search engines and link previews',
               'content': 'Page description for search engines and link previews'}

# Reading order of the template files and how to describe them
ASTRO = [
    ('layouts/Base.astro', 'Every page: header and menu'),
    ('pages/index.astro', 'Homepage'),
    ('components/ScenePhone.astro', 'Homepage: phone screens'),
    ('components/Docket.astro', 'Homepage: hearings timeline'),
    ('pages/paratiritirio/index.astro', 'Hearings list (Δικάσιμοι)'),
    ('pages/paratiritirio/[slug].astro', 'Hearing page (same on every hearing)'),
    ('pages/prosopa.astro', 'People (Πρόσωπα)'),
    ('pages/podcast.astro', 'Podcast'),
    ('pages/eggrafa.astro', 'Documents (Έγγραφα)'),
    ('pages/slapp.astro', 'SLAPP'),
    ('pages/schetika.astro', 'About (Σχετικά)'),
    ('pages/404.astro', 'Page not found (404)'),
    ('components/Footer.astro', 'Every page: footer'),
    ('lib/data.ts', 'People page: group headings'),
]


def mask(s, pat):
    return pat.sub(lambda m: re.sub(r'[^\n]', ' ', m.group(0)), s)


def code_like(t):
    if any(x in t for x in ('&&', '=>', 'return', 'const ', ' ? ', '===')):
        return True
    depth = 0
    for ch in t:
        depth += ch == '{'
        depth -= ch == '}'
        if depth < 0:
            return True
    if depth:
        return True
    return not WORD.search(re.sub(r'\$?\{[^{}]*\}', ' ', t))


def astro_rows(rel, where):
    path = os.path.join(ROOT, rel)
    src = open(path, encoding='utf-8').read()
    work = mask(src, re.compile(r'<style[^>]*>.*?</style>', re.S))
    fm = re.match(r'---\n(.*?)\n---\n', src, re.S)
    fm_end = fm.end() if fm else 0
    is_ts = rel.endswith('.ts')
    found = []  # (pos, kind, attr, text)
    ends = {}

    # quoted strings (frontmatter, scripts, {expressions}, attribute values)
    for m in re.finditer(r"'((?:[^'\\\n]|\\.)*)'|\"((?:[^\"\\\n]|\\.)*)\"|`((?:[^`\\]|\\.)*)`", work):
        s = next(g for g in m.groups() if g is not None)
        before = work[max(0, m.start() - 40):m.start()]
        nav = re.search(r"\['/[^']*/',\s*$", before)
        a = re.search(r'([\w-]+)=$', before)
        human_attr = a and a.group(1) in HUMAN_ATTRS and a.group(1) != 'content' and WORD.search(s)
        if not (GREEK.search(s) or nav or human_attr):
            continue
        is_name = re.search(r'\bname:\s*$', before)
        if s in ROUND_KEYS and not is_name:
            continue  # used to sort hearings by round, not shown
        if a and not is_ts and m.start() >= fm_end:
            name = a.group(1)
            if name not in HUMAN_ATTRS:
                continue  # e.g. value="Ελληνικά" is sent to Brevo, not shown
            found.append((m.start(), 'attr', name, s, m.group(0)[0]))
        elif a and m.start() < fm_end:
            continue
        else:
            if is_ts and not re.search(r":\s*$", before):
                continue  # only the GROUPS labels in data.ts
            sub = 'nav' if nav else 'scene' if is_name else 'contact' if re.search(r"\?\?\s*$", before) else ''
            found.append((m.start(), 'literal', sub, s, m.group(0)[0]))

    if not is_ts:
        tpl = mask(work, re.compile(r'<script[^>]*>.*?</script>', re.S))
        tpl = ' ' * fm_end + tpl[fm_end:]
        tpl = mask(tpl, re.compile(r'<!--.*?-->', re.S))
        for m in re.finditer(r'>([^<>]+)<', tpl):
            t = m.group(1)
            core = t.strip()
            if not core or not WORD.search(core) or code_like(core):
                continue
            found.append((m.start(1) + t.index(core), 'text', '', core, ''))
            ends[m.start(1) + t.index(core)] = m.start(1) + t.index(core) + len(core)

    rows, seen = [], {}
    positions = {}
    found.sort()
    prev_end = None
    for pos, kind, attr, s, q in found:
        line = src[:pos].count('\n') + 1
        if kind == 'literal' and src[max(0, pos - 30):pos].rstrip().endswith('description='):
            kind, attr = 'attr', 'description'
        key = (kind, attr if kind == 'attr' else '', s)
        positions.setdefault(key, []).append(pos)
        if key in seen:
            continue
        if kind == 'text':
            what = 'Visible text'
        elif kind == 'attr':
            what = HUMAN_ATTRS[attr]
        elif attr == 'nav':
            what = 'Menu link'
        elif attr == 'scene':
            what = 'Section name in the side dots (shown on hover)'
        elif attr == 'contact':
            what = 'Phone contacts screen: default label under each name'
        elif rel.endswith('ScenePhone.astro'):
            what = 'Text on the 3D phone screen'
        elif rel.endswith('Footer.astro') and line > 120:
            what = 'Newsletter form error message'
        elif is_ts:
            what = 'Group heading'
        else:
            what = 'Visible text (set in code)'
        note = []
        if re.search(r'\{[^{}]*\}', s):
            note.append('Keep the {…} parts as they are: they are filled in automatically.')
        if kind == 'text' and prev_end is not None:
            between = src[prev_end:pos]
            if '<' in between and re.fullmatch(r'(\s|</?(span|a|em|strong|b|i|mark)\b[^>]*>)*', between):
                note.append('Continues the row above (same sentence, different styling).')
        if kind == 'literal' and s.startswith(' '):
            note.append('Starts with a space on purpose.')
        if kind == 'text':
            prev_end = ends[pos]
        k = {'src': 'astro', 'file': rel, 'kind': kind, 'attr': attr if kind == 'attr' else '', 'quote': q, 'text': s}
        seen[key] = k
        rows.append((where, what, s, ' '.join(note), k))
    for key, k in seen.items():
        hits = list(astro_pattern(k).finditer(src))
        k['total'] = len(hits)
        k['occ'] = [i for i, m in enumerate(hits) if any(m.start() <= p <= m.end() for p in positions[key])]
        if not k['occ']:
            raise SystemExit(f'cannot locate {k}')
    return rows


def jrow(where, field, value, keypath, file, note=''):
    return (where, field, value if value is not None else '', note,
            {'src': 'json', 'file': file, 'path': keypath, 'text': value if value is not None else ''})


def site_rows():
    s = json.load(open(f'{ROOT}/data/site.json', encoding='utf-8'))
    f = 'data/site.json'
    r = [
        jrow('Whole site', 'Site name', s['title'], ['title'], f),
        jrow('Whole site', 'Default description for search engines', s['description'], ['description'], f),
        jrow('Next hearing badge', 'Date (year-month-day, e.g. 2027-01-15)', s['next']['date'], ['next', 'date'], f,
             'Leave empty to use the next hearing written in the latest hearing.'),
        jrow('Next hearing badge', 'Time', s['next']['time'], ['next', 'time'], f),
        jrow('Next hearing badge', 'Place', s['next']['place'], ['next', 'place'], f),
        jrow('Next hearing badge', 'Note', s['next']['note'], ['next', 'note'], f),
        jrow('Next hearing badge', 'Text when no date is known', s['nextHearingNote'], ['nextHearingNote'], f),
        jrow('Homepage: verdict scene', 'Verdict label', s['verdict']['label'], ['verdict', 'label'], f),
        jrow('Homepage: verdict scene', 'Verdict date', s['verdict']['date'], ['verdict', 'date'], f),
        jrow('Homepage: verdict scene', 'Verdict summary', s['verdict']['text'], ['verdict', 'text'], f),
        jrow('Homepage: appeal scene', 'Accordion title', s['status']['question'], ['status', 'question'], f),
        jrow('Homepage: appeal scene', 'Visible sentence', s['status']['lead'], ['status', 'lead'], f),
        *[jrow('Homepage: appeal scene', f'Accordion text, paragraph {i + 1}', t, ['status', 'more', i], f) for i, t in enumerate(s['status']['more'])],
        jrow('People page and About', 'Τα αδικήματα: lead', s['charges']['lead'], ['charges', 'lead'], f),
        *[jrow('People page and About', f'Τα αδικήματα: {i + 1}', t, ['charges', 'items', i], f) for i, t in enumerate(s['charges']['items'])],
        jrow('Links', 'Support page (Στήριξε)', s['support'], ['support'], f),
        jrow('Links', 'Investigation page', s['investigation'], ['investigation'], f),
    ]
    for i, so in enumerate(s['social']):
        r.append(jrow('Footer: social links', f"{so['name']} link", so['url'], ['social', i, 'url'], f,
                      'Empty links are hidden on the site.'))
    return r


def people_rows():
    f = 'data/people.json'
    labels = {'name': 'Name', 'role': 'Description', 'label': 'Label above the name',
              'short': 'Subtitle on the phone contacts screen', 'latin': 'Name in Latin letters',
              'bio': 'Profile (keep links as [words](address))'}
    r = []
    for i, p in enumerate(json.load(open(f'{ROOT}/{f}', encoding='utf-8'))):
        for fld in ('name', 'latin', 'label', 'short', 'role', 'bio'):
            if fld in p:
                note = ''
                if fld == 'name':
                    note = 'If you change the surname, say so: it links the person in hearing texts.'
                r.append(jrow(p['name'], labels[fld], p[fld], [i, fld], f, note))
    return r


def docs_rows():
    f = 'data/documents.json'
    r = []
    for i, d in enumerate(json.load(open(f'{ROOT}/{f}', encoding='utf-8'))):
        for fld, lab in (('title', 'Title'), ('type', 'Type'), ('date', 'Date'), ('description', 'Description')):
            r.append(jrow(d['title'], lab, d.get(fld, ''), [i, fld], f))
    return r


def slapp_rows():
    f = 'data/slapps.json'
    labs = [('type', 'Type (Εξώδικο, Αγωγή, Απόφαση…)'), ('title', 'Title'), ('date', 'Received (Παραλαβή)'),
            ('plaintiff', 'Plaintiff (Ενάγων)'), ('defendants', 'Defendants (Εναγόμενοι)'), ('description', 'Description')]
    r = []
    for i, d in enumerate(json.load(open(f'{ROOT}/{f}', encoding='utf-8'))):
        for fld, lab in labs:
            r.append(jrow(d['title'], lab, d.get(fld, ''), [i, fld], f))
        for j, x in enumerate(d.get('files', [])):
            r.append(jrow(d['title'], f'Document {j + 1}: label', x['label'], [i, 'files', j, 'label'], f))
            r.append(jrow(d['title'], f'Document {j + 1}: DocumentCloud link', x['documentcloud'], [i, 'files', j, 'documentcloud'], f))
        for j, l in enumerate(d.get('links', [])):
            r.append(jrow(d['title'], f'Related article {j + 1}: title', l['title'], [i, 'links', j, 'title'], f))
    return r


def podcast_rows():
    f = 'data/podcasts.json'
    r = []
    for i, e in enumerate(json.load(open(f'{ROOT}/{f}', encoding='utf-8'))):
        w = f"Episode {e['number']}"
        for fld, lab in (('title', 'Title'), ('description', 'Description'), ('credits', 'Credits')):
            r.append(jrow(w, lab, e.get(fld, ''), [i, fld], f))
    return r


def split_md(path):
    raw = open(path, encoding='utf-8').read()
    m = re.match(r'---\n(.*?)\n---\n', raw, re.S)
    return m.group(1), raw[m.end():]


def fm_get(fm, key):
    m = re.search(rf'^{key}: (.*)$', fm, re.M)
    if not m:
        return None
    return json.loads(m.group(1))


def hearing_rows():
    meta, body = [], []
    files = sorted(p for p in glob.glob(f'{ROOT}/content/hearings/*.md') if not os.path.basename(p).startswith('_'))
    def order(p):
        fm, _ = split_md(p)
        return (0 if fm_get(fm, 'round') == 'Βʹ βαθμός' else 1, -int(fm_get(fm, 'number')))
    for p in sorted(files, key=order):
        rel = os.path.relpath(p, ROOT)
        fm, text = split_md(p)
        num, title = fm_get(fm, 'number'), fm_get(fm, 'title')
        rnd = 'Β' if fm_get(fm, 'round') == 'Βʹ βαθμός' else 'Α'
        where = f'{rnd} #{num} · {title}'
        for fld, lab in (('title', 'Title'), ('excerpt', 'Lead (shown under the title)'),
                         ('location', 'Place'), ('authors', 'Reporters (comma-separated)'),
                         ('seoTitle', 'Title for search engines'), ('seoDescription', 'Description for search engines')):
            v = fm_get(fm, fld)
            if v is None:
                continue
            shown = ', '.join(v) if isinstance(v, list) else v
            meta.append((where, lab, shown, '', {'src': 'fm', 'file': rel, 'field': fld, 'text': shown}))
        blocks = [b for b in re.split(r'\n\s*\n', text.strip())]
        for i, b in enumerate(blocks):
            if re.fullmatch(r'!\[[^\]]*\]\([^)]*\)', b.strip()):
                continue  # image-only block
            note = []
            if '](' in b:
                note.append('Keep links as [words](address).')
            body.append((where, f'Paragraph {i + 1}', b, ' '.join(note),
                         {'src': 'body', 'file': rel, 'block': i, 'text': b}))
    return meta, body


# ---------- workbook ----------
FONT = 'Arial'
HEAD_FILL = PatternFill('solid', start_color='1F1F1F')
NEW_FILL = PatternFill('solid', start_color='FFF6CC')
ID_FONT = Font(name=FONT, size=9, color='808080')
thin = Side(style='thin', color='D9D9D9')
BORDER = Border(bottom=thin)

COLS = [('ID', 11), ('Where', 30), ('What it is', 30), ('Current text', 70), ('New text', 70), ('Notes', 34), ('Key', 10)]


def sheet(wb, name, prefix, rows, manifest):
    ws = wb.create_sheet(name)
    for c, (h, w) in enumerate(COLS, 1):
        cell = ws.cell(1, c, h)
        cell.font = Font(name=FONT, bold=True, color='FFFFFF', size=10)
        cell.fill = HEAD_FILL
        cell.alignment = Alignment(vertical='center')
        ws.column_dimensions[cell.column_letter].width = w
    ws.row_dimensions[1].height = 22
    for r, (where, what, text, note, key) in enumerate(rows, 2):
        rid = f'{prefix}-{r - 1:04d}'
        manifest[rid] = key
        vals = [rid, where, what, text, None, note, json.dumps(key, ensure_ascii=False)]
        for c, v in enumerate(vals, 1):
            cell = ws.cell(r, c, v)
            cell.font = ID_FONT if c in (1, 7) else Font(name=FONT, size=10, color='595959' if c in (2, 3, 6) else '000000')
            cell.alignment = Alignment(wrap_text=c in (2, 3, 4, 5, 6), vertical='top')
            cell.border = BORDER
            if c == 5:
                cell.fill = NEW_FILL
            if c in (4, 5):
                cell.number_format = '@'
    ws.column_dimensions['G'].hidden = True
    ws.freeze_panes = 'E2'
    ws.auto_filter.ref = f'A1:F{len(rows) + 1}'
    ws.sheet_view.zoomScale = 110
    return ws


def build():
    manifest = {}
    wb = Workbook()
    how = wb.active
    how.title = 'How to use'
    astro = []
    for rel, where in ASTRO:
        astro += astro_rows(rel, where)
    meta, body = hearing_rows()
    tabs = [
        ('Pages and buttons', 'PG', astro, 'Headings, buttons, menus, footer, form messages, phone screens'),
        ('Settings', 'ST', site_rows(), 'Site name, verdict, next hearing, support and social links'),
        ('People', 'PE', people_rows(), 'Names and descriptions of the people of the case'),
        ('Hearings', 'HE', meta, 'Title, lead, place, reporters and search texts of each hearing'),
        ('Hearing texts', 'HT', body, 'The full text of each hearing, one paragraph per row'),
        ('Podcast', 'PO', podcast_rows(), 'Episode titles, descriptions and credits'),
        ('Archive', 'AR', docs_rows(), 'DocumentCloud documents'),
        ('SLAPP', 'SL', slapp_rows(), 'The SLAPP documents and their DocumentCloud links'),
    ]
    for name, prefix, rows, _ in tabs:
        sheet(wb, name, prefix, rows, manifest)

    # --- How to use ---
    how.column_dimensions['A'].width = 26
    how.column_dimensions['B'].width = 96
    lines = [
        ('ypoklopes.gr: all texts on the site', None),
        ('', None),
        ('How to edit', None),
        ('1', 'Find the text in the tabs below. Use the filter arrows on the header row, or Ctrl/Cmd + F.'),
        ('2', 'Write the replacement in the yellow "New text" column. Write the whole text, not only the changed words.'),
        ('3', 'Leave "New text" empty for anything that stays the same. Do not edit "Current text", the ID column, or add or delete rows.'),
        ('4', 'To empty a text completely, write a single dash: -'),
        ('5', 'Keep parts in curly brackets such as {span} exactly as they are: the site fills them in.'),
        ('6', 'In hearing texts keep links as [words](address) and bold as **words**. The emoji numbers 1️⃣ 2️⃣ mark the key points.'),
        ('7', 'Something missing or a new item to add (a person, a document)? Write it in the Notes column of a nearby row, or tell Claude.'),
        ('8', 'Send the file back. Claude applies only the filled "New text" cells and lists anything it could not apply.'),
        ('', None),
        ('Example', None),
        ('Current text', 'Το Reporters United είναι στην αίθουσα, σε κάθε δικάσιμο.'),
        ('New text', 'Το Reporters United είναι στην αίθουσα σε κάθε δικάσιμο του Εφετείου.'),
        ('', None),
        ('Tabs', None),
    ]
    for name, _, rows, desc in tabs:
        lines.append((name, f'{desc} ({len(rows)} rows)'))
    lines += [('', None), ('Extracted', 'From the site source on 9 December 2026. The hidden column G is used to put your changes back; please leave it.')]
    for r, (a, b) in enumerate(lines, 1):
        ca, cb = how.cell(r, 1, a), how.cell(r, 2, b)
        heading = b is None and a
        ca.font = Font(name=FONT, size=16 if r == 1 else 11, bold=bool(heading) or r == 1)
        cb.font = Font(name=FONT, size=10)
        ca.alignment = Alignment(vertical='top')
        cb.alignment = Alignment(wrap_text=True, vertical='top')
        if a == 'New text':
            cb.fill = NEW_FILL
    wb.save(OUT)
    json.dump(manifest, open(os.path.join(os.path.dirname(OUT), 'manifest.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    return {n: len(r) for n, _, r, _ in tabs}


if __name__ == '__main__':
    print(build())
