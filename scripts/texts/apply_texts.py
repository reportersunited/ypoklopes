"""Apply the "New text" column of the edited Excel back to the site source.

Usage: python3 apply_texts.py edited.xlsx [--dry]
Prints a report of applied rows and rows that need a human look.
"""
import json, os, re, sys
from openpyxl import load_workbook

ROOT = os.environ.get('SITE_SRC', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'src'))
SHEETS = ['Pages and buttons', 'Settings', 'People', 'Hearings', 'Hearing texts', 'Podcast', 'Archive', 'SLAPP']


def read_changes(path):
    wb = load_workbook(path)
    out = []
    for name in SHEETS:
        if name not in wb.sheetnames:
            continue
        ws = wb[name]
        head = [c.value for c in ws[1]]
        ci = {h: i for i, h in enumerate(head)}
        for row in ws.iter_rows(min_row=2, values_only=True):
            new = row[ci['New text']]
            if new is None or str(new).strip() == '':
                continue
            new = str(new).replace('\r\n', '\n').strip()
            if new == '-':
                new = ''
            key = json.loads(row[ci['Key']])
            cur = row[ci['Current text']] or ''
            if new == cur:
                continue
            out.append((row[ci['ID']], key, new, row[ci['Notes']] or ''))
    return out


def esc(s):
    return re.escape(s)


def astro_pattern(k):
    t = k['text']
    if k['kind'] == 'text':
        return re.compile(r'(>\s*)' + esc(t) + r'(\s*<)')
    if k['kind'] == 'attr':
        q = k.get('quote') or '"'
        return re.compile(r'(\b' + esc(k['attr']) + '=' + esc(q) + ')' + esc(t) + '(' + esc(q) + ')')
    q = k['quote']
    return re.compile('()' + esc(q) + esc(t) + esc(q) + '()')


def apply_astro(src, k, new):
    """Replace only the occurrences this row was exported from."""
    pat = astro_pattern(k)
    hits = list(pat.finditer(src))
    if len(hits) != k.get('total', len(hits)):
        return src, 0
    if k['kind'] == 'text':
        val = new
    elif k['kind'] == 'attr':
        q = k.get('quote') or '"'
        val = new.replace(q, '’' if q == "'" else '”')
    else:
        q = k['quote']
        val = q + new.replace('\\', '\\\\').replace(q, '\\' + q) + q
    out, last, n = [], 0, 0
    for i, m in enumerate(hits):
        if i not in k.get('occ', range(len(hits))):
            continue
        out.append(src[last:m.start()])
        out.append(m.group(1) + val + m.group(2))
        last = m.end()
        n += 1
    out.append(src[last:])
    return ''.join(out), n


def set_json(obj, path, value):
    for p in path[:-1]:
        obj = obj[p]
    obj[path[-1]] = value


def get_json(obj, path):
    for p in path:
        obj = obj[p]
    return obj


def main(xlsx, dry=False):
    changes = read_changes(xlsx)
    files, applied, problems = {}, [], []

    def load(rel):
        if rel not in files:
            files[rel] = open(os.path.join(ROOT, rel), encoding='utf-8').read()
        return files[rel]

    # Hearing bodies: change blocks by index, from a fresh split per file
    body_edits = {}
    for rid, k, new, note in changes:
        if k['src'] == 'body':
            body_edits.setdefault(k['file'], []).append((rid, k, new))

    for rid, k, new, note in changes:
        try:
            if k['src'] == 'astro':
                src = load(k['file'])
                if '{' in k['text'] and re.findall(r'\{[^{}]*\}', k['text']) != re.findall(r'\{[^{}]*\}', new):
                    problems.append((rid, 'The {…} parts were changed or removed; not applied.'))
                    continue
                res, n = apply_astro(src, k, new)
                if n == 0:
                    problems.append((rid, 'Original text no longer found in ' + k['file']))
                    continue
                files[k['file']] = res
                applied.append(rid)
            elif k['src'] == 'json':
                rel = k['file']
                data = json.loads(load(rel))
                if (get_json(data, k['path']) or '') != (k['text'] or ''):
                    problems.append((rid, 'This text was changed on the site since the export.'))
                    continue
                set_json(data, k['path'], new)
                files[rel] = json.dumps(data, ensure_ascii=False, indent=2) + '\n'
                applied.append(rid)
            elif k['src'] == 'fm':
                src = load(k['file'])
                fld = k['field']
                val = json.dumps([a.strip() for a in new.split(',') if a.strip()], ensure_ascii=False) if fld == 'authors' \
                    else json.dumps(new, ensure_ascii=False)
                res, n = re.subn(rf'^{fld}: .*$', lambda m: f'{fld}: {val}', src, count=1, flags=re.M)
                if n == 0:
                    problems.append((rid, f'Field {fld} not found'))
                    continue
                files[k['file']] = res
                applied.append(rid)
        except Exception as e:  # report, never stop half-way
            problems.append((rid, f'Error: {e}'))

    for rel, edits in body_edits.items():
        src = load(rel)
        m = re.match(r'(---\n.*?\n---\n)(.*)', src, re.S)
        head, text = m.group(1), m.group(2)
        blocks = re.split(r'\n\s*\n', text.strip())
        for rid, k, new in edits:
            i = k['block']
            if i >= len(blocks) or blocks[i] != k['text']:
                problems.append((rid, 'Paragraph moved or changed since the export.'))
                continue
            blocks[i] = new
            applied.append(rid)
        blocks = [b for b in blocks if b.strip()]
        files[rel] = head + '\n\n'.join(blocks) + '\n'

    if not dry:
        for rel, content in files.items():
            open(os.path.join(ROOT, rel), 'w', encoding='utf-8').write(content)
    print(f'Applied {len(applied)} of {len(changes)} changed rows; {len(problems)} need a look.')
    for rid, why in problems:
        print(f'  {rid}: {why}')
    return applied, problems


if __name__ == '__main__':
    main(sys.argv[1], dry='--dry' in sys.argv)
