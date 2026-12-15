#!/usr/bin/env python3
"""Turn the WCA results export (TSV) into the compact data files the page loads.

Usage:  python3 build.py <folder with the extracted export> <output folder> [export_date]
Needs only the Python standard library.
"""
import csv, json, gzip, base64, sys, os

SRC = sys.argv[1]
OUT = sys.argv[2]
FALLBACK_DATE = sys.argv[3] if len(sys.argv) > 3 else ''
os.makedirs(OUT, exist_ok=True)

EVENTS = [('222','2x2x2 Cube','time'),('333','3x3x3 Cube','time'),('444','4x4x4 Cube','time'),('555','5x5x5 Cube','time'),
('666','6x6x6 Cube','time'),('777','7x7x7 Cube','time'),('333bf','3x3x3 Blindfolded','time'),('333fm','3x3x3 Fewest Moves','number'),
('333oh','3x3x3 One-Handed','time'),('clock','Clock','time'),('minx','Megaminx','time'),('pyram','Pyraminx','time'),
('skewb','Skewb','time'),('sq1','Square-1','time'),('444bf','4x4x4 Blindfolded','time'),('555bf','5x5x5 Blindfolded','time'),
('333mbf','3x3x3 Multi-Blind','multi'),('fto','Face Turning Octahedron','time')]
ev_ids = {e[0] for e in EVENTS}

def find(suffix):
    """Find a file in the extracted export by its ending, e.g. 'persons.tsv'."""
    for root, _, files in os.walk(SRC):
        for f in files:
            if f.lower().endswith(suffix.lower()):
                return os.path.join(root, f)
    raise SystemExit('Missing file in export: *' + suffix)

def rd(path):
    with open(path, encoding='utf-8', newline='') as f:
        r = csv.reader(f, delimiter='\t', quoting=csv.QUOTE_NONE)
        h = next(r)
        for row in r:
            if row:
                yield dict(zip(h, row))

# export date and format version
export_date, fmt_version = FALLBACK_DATE, ''
try:
    md = json.load(open(find('metadata.json')))
    export_date = md.get('export_date', export_date)
    fmt_version = str(md.get('export_format_version', ''))
except SystemExit:
    pass
if fmt_version and not fmt_version.lstrip('v').startswith('2.'):
    raise SystemExit('Unexpected export format version %s: review build.py before continuing' % fmt_version)

conts = {r['id']: r['name'] for r in rd(find('continents.tsv'))}
countries = list(rd(find('countries.tsv')))
cidx = {c['id']: i for i, c in enumerate(countries)}

persons = {}
for r in rd(find('persons.tsv')):
    if r['sub_id'] == '1':          # sub_id 1 = the cuber's current name/country
        persons[r['wca_id']] = (r['name'], r['country_id'])

lists, used = {}, set()
for typ, suffix in (('s', 'ranks_single.tsv'), ('a', 'ranks_average.tsv')):
    for r in rd(find(suffix)):
        e = r['event_id']
        if e in ev_ids:
            lists.setdefault((e, typ), []).append((int(r['best']), r['person_id'], int(r['world_rank'])))
            used.add(r['person_id'])

# Ranked cubers that persons.tsv does not list (the 15 Dec 2026 export had a few): keep them in the
# lists under their WCA ID, so every rank still matches the WCA's. Too many means a broken file.
missing = sorted(p for p in used if p not in persons)
if missing:
    print('Warning: %d ranked cubers are not in persons.tsv, listing them by WCA ID: %s' % (len(missing), ', '.join(missing[:30])))
    if len(missing) > 1000:
        raise SystemExit('%d ranked cubers are missing from persons.tsv: the export looks inconsistent' % len(missing))
    countries.append({'id': '__unknown', 'name': 'Unknown', 'iso2': 'XX', 'continent_id': '_Unknown'})
    cidx['__unknown'] = len(countries) - 1
    for p in missing:
        persons[p] = (p, '__unknown')

pids = sorted(p for p in used if p in persons)
pix = {p: i for i, p in enumerate(pids)}
if len(pids) < 100000:
    raise SystemExit('Only %d ranked persons found: the export looks incomplete' % len(pids))

def blob(b):
    return base64.b64encode(gzip.compress(bytes(b), 9)).decode()

def varint(n, out):
    while n >= 128:
        out.append((n & 127) | 128)
        n >>= 7
    out.append(n)

pj = json.dumps({'n': [persons[p][0] for p in pids], 'i': pids,
                 'c': [cidx[persons[p][1]] for p in pids]}, ensure_ascii=False, separators=(',', ':'))
with open(os.path.join(OUT, 'persons.json'), 'w') as f:
    json.dump({'b': blob(pj.encode())}, f)

meta = {'exported': export_date,
        'events': [{'id': a, 'name': b, 'fmt': c} for a, b, c in EVENTS],
        'countries': [{'iso': c['iso2'], 'name': c['name'], 'cont': c['continent_id']} for c in countries],
        'continents': [{'id': k, 'name': v} for k, v in conts.items() if k != '_Multiple Continents']}

bad, dropped, examples, bad_by_list = 0, 0, [], {}
for (e, t), rows in lists.items():
    dropped += sum(1 for x in rows if x[1] not in pix)   # ranked in the export but missing from persons.tsv
    rows = [x for x in rows if x[1] in pix]
    rows.sort(key=lambda x: (x[0], pix[x[1]]))
    pos = 0                          # self-check: recomputed world ranks must equal the export's
    for i, x in enumerate(rows):
        if i == 0 or x[0] != rows[i-1][0]:
            pos = i + 1
        if pos != x[2]:
            bad += 1
            bad_by_list[(e, t)] = bad_by_list.get((e, t), 0) + 1
            if len(examples) < 6:
                examples.append((e, t, x[1], x[0], x[2], pos))
    b = bytearray()
    varint(len(rows), b)
    for x in rows: varint(pix[x[1]], b)
    prev = 0
    for x in rows:
        varint(x[0] - prev, b)
        prev = x[0]
    with open(os.path.join(OUT, 'r_%s_%s.json' % (e, t)), 'w') as f:
        json.dump({'b': blob(b)}, f)
if bad:
    print('Ranked rows whose person is missing from persons.tsv: %d' % dropped)
    print('Lists with differences: %d of %d' % (len(bad_by_list), len(lists)))
    print('Examples (event, type, person, best, export rank, recomputed rank):')
    for ex in examples:
        print('  ', ex)
    raise SystemExit('%d world ranks differ from the export: refusing to publish' % bad)
with open(os.path.join(OUT, 'meta.json'), 'w') as f:
    json.dump(meta, f, ensure_ascii=False, separators=(',', ':'))
print('OK: %d ranked cubers, %d lists, export %s' % (len(pids), len(lists), export_date))
