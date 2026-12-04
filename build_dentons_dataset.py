"""Build the Dentons US IP&T people dataset.

Name columns come from the vCard N field when available (authoritative);
otherwise the listing display name is split first-token / middles / last-token.
Suffixes and credentials are always kept out of the name columns.
"""
import json, re, csv, os, collections

BASE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(BASE, 'scrape', 'dentons')
roster = json.load(open(os.path.join(D, 'roster_harvested.json')))['people']
vcards = json.load(open(os.path.join(D, 'vcards.json')))

SUFFIX_MAP = {
    'jr': 'Jr.', 'jr.': 'Jr.', 'sr': 'Sr.', 'sr.': 'Sr.',
    'ii': 'II', 'iii': 'III', 'iv': 'IV',
    'ph.d': 'Ph.D.', 'phd': 'Ph.D.', 'ph.d.': 'Ph.D.',
    'p.c': 'P.C.', 'p.c.': 'P.C.', 'pc': 'P.C.',
}
SUFFIX_RE = re.compile(
    r'(?:,\s*|\s+)(Ph\.?\s?D\.?|P\.C\.|PC|Jr\.?|JR\.?|Sr\.?|II|III|IV)\s*$', re.I)


def norm_suffix(raw):
    """Canonicalise one or more credentials in a single field.

    vCard N 5th fields arrive compounded ("JR. PC"), so split on commas and
    whitespace, canonicalise each token, then rejoin in the usual "Jr., P.C."
    style instead of passing the raw string through.
    """
    raw = (raw or '').strip()
    if not raw:
        return ''
    out = []
    for tok in re.split(r'[,\s]+', raw):
        tok = tok.strip().rstrip(',').strip()
        if not tok:
            continue
        key = tok.lower().replace(' ', '')
        out.append(SUFFIX_MAP.get(key, tok))
    return ', '.join(out)


def peel_suffixes(text):
    """Repeatedly strip trailing credential tokens. Returns (rest, [suffixes])."""
    rest, found = text.strip(), []
    while True:
        m = SUFFIX_RE.search(rest)
        if not m:
            break
        found.insert(0, norm_suffix(m.group(1)))
        rest = rest[:m.start()].strip().rstrip(',').strip()
    return rest, ', '.join(found)


def split_display(display):
    """first / middle / last from a listing display name."""
    rest, suffix = peel_suffixes(display)
    parts = rest.split()
    if len(parts) == 1:
        return parts[0], '', '', suffix
    if len(parts) == 2:
        return parts[0], '', parts[1], suffix
    return parts[0], ' '.join(parts[1:-1]), parts[-1], suffix


rows = []
for slug, info in sorted(roster.items()):
    v = vcards.get(slug)
    if v:
        first = v['given'].strip()
        last, embedded = peel_suffixes(v['family'])
        middle = (v.get('middle') or '').strip()
        suffix = ', '.join(x for x in [norm_suffix(v.get('suffix', '')), embedded] if x)
        email, title, office, src = v['email'], v['title'], v['city'], 'vcard'
    else:
        first, middle, last, suffix = split_display(info['name'])
        email, title, office, src = '', info['title'], info['office'], 'pending'

    rows.append({
        'slug': slug,
        'first_name': first,
        'middle_name': middle,
        'last_name': last,
        'suffix': suffix,
        'email': email,
        'title': title,
        'office': office,
        'profile_url': f'https://www.dentons.com/en/{slug}',
        'email_source': src,
    })

with open(os.path.join(BASE, 'dentons_ip_people.csv'), 'w',
          newline='\n', encoding='utf-8') as f:
    w = csv.writer(f, lineterminator='\n')
    w.writerow(['First Name', 'Middle', 'Last Name', 'Suffix', 'Email',
                'Title', 'Office', 'Profile URL'])
    for r in rows:
        w.writerow([r['first_name'], r['middle_name'], r['last_name'], r['suffix'],
                    r['email'], r['title'], r['office'], r['profile_url']])

json.dump(rows, open(os.path.join(BASE, 'dentons_ip_people.json'), 'w'),
          indent=2, ensure_ascii=False)

ver = [r for r in rows if r['email']]
print(f"rows={len(rows)} verified={len(ver)} pending={len(rows)-len(ver)}")
print("suffixes:", dict(collections.Counter(r['suffix'] for r in rows if r['suffix'])))
