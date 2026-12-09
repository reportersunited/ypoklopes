"""Pull the "Επόμενη δικάσιμος: …" line out of a hearing's text into structured fields.

extract(body) -> (body without that paragraph, {"date": "2026-02-16", "time": "9:00", "place": "...", "note": "..."} or None)
Used by the WordPress import, the Word converter and the one-off migration.
"""
import re

LINE = re.compile(r'^\s*(?:❗️?\s*)?Επόμενη δικάσιμος\s*(?:\(([^)]*)\))?\s*:\s*(.+?)\s*$', re.S)


def parse(rest, note=''):
    m = re.search(r'(\d{1,2})\.(\d{1,2})\.(\d{4})', rest)
    if not m:
        return None
    iso = f'{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1)):02d}'
    after = rest[m.end():]
    t = re.search(r'(?:ώρα|Ώρα)\s*:?\s*(\d{1,2}[:.]\d{2})', after)
    time = t.group(1).replace('.', ':') if t else ''
    place = after[t.end():] if t else after
    place = re.sub(r'^[\s.,;:·-]+', '', place).strip().rstrip('.').strip()
    # "Ευελπίδων. Κτίριο 9" -> "Ευελπίδων, κτίριο 9"
    place = re.sub(r'\.\s+([Κκ])τίριο', lambda x: ', κτίριο', place)
    place = re.sub(r',\s*Κτίριο', ', κτίριο', place)
    out = {'date': iso}
    if time: out['time'] = time
    if place: out['place'] = place
    if note: out['note'] = note.strip()
    return out


def extract(body):
    blocks = re.split(r'\n\s*\n', body.strip())
    for i, b in enumerate(blocks):
        m = LINE.match(b)
        if m:
            data = parse(m.group(2), m.group(1) or '')
            if data:
                rest = blocks[:i] + blocks[i + 1:]
                return '\n\n'.join(rest), data
    return body.strip(), None


def yaml(data):
    import json
    if not data:
        return []
    lines = ['next:', f'  date: {data["date"]}']
    for k in ('time', 'place', 'note'):
        if data.get(k):
            lines.append(f'  {k}: {json.dumps(data[k], ensure_ascii=False)}')
    return lines
