import re, csv, sys

RAW = "gt_raw.txt"
CRED = {"phd","ph.d.","ph.d","j.d.","jd","m.b.a.","mba","jr","jr.","sr","sr.","iii","iv","ii","esq","esq.","cpa","m.d.","md","ll.m.","llm","ms","msc","b.s.","b.a.","m.s.","pe","rph"}
PARTICLES = {"de","di","van","von","der","del","della","la","le","da","dos","du","ter","ten","den","st.","st","al","bin","el","ben","y"}
COMPOUND_FIRST = {"mary beth","mary ann","mary ellen","mary jane","mary kay","anne marie","ann marie","jo ann","jo anne","jae sung","sang eun","young jo","ji woo","ji hoon","sun hee","hyun woo","seung min","dae hyun"}
# Known multiword given/surnames in the directory, checked against its listed name/email.
NAME_OVERRIDES = {
    "Syed Nayef Andrabi": ("Syed Nayef", "Andrabi"),
    "Jae Sung Shrader": ("Jae Sung", "Shrader"),
    "Sang Eun \"Jennice\" Lee": ("Sang Eun", "Lee"),
    "Young Jo Lim": ("Young Jo", "Lim"),
    "Claudio Biscaretti di Ruffìa": ("Claudio", "Biscaretti di Ruffìa"),
    "Andrea Pisani Tedesco": ("Andrea", "Pisani Tedesco"),
    "Jamie Nordhaus Shipp": ("Jamie", "Nordhaus Shipp"),
}

def clean(raw):
    s = raw.strip()
    s = s.replace("“",'"').replace("”",'"').replace("‘","'").replace("’","'")
    s = re.sub(r'\s*\([^)]*\)', '', s)          # (A.J.) (Drew) (Sandy)
    s = re.sub(r'"[^"]*"', ' ', s)               # "Andy" “Bobby”
    s = re.sub(r"'[^']{1,20}'", ' ', s) if False else s
    s = re.sub(r'^\s*(dr|mr|ms|mrs)\.?\s+', '', s, flags=re.I)
    # strip credential suffixes iteratively
    for _ in range(4):
        t = s.strip().rstrip(',').strip()
        parts = [p.strip() for p in t.split(',')]
        if len(parts) > 1 and parts[-1].lower().rstrip('.') in {c.rstrip('.') for c in CRED}:
            s = ", ".join(parts[:-1]); continue
        toks = t.split()
        if len(toks) > 1 and toks[-1].lower().rstrip('.') in {c.rstrip('.') for c in CRED}:
            s = " ".join(toks[:-1]); continue
        break
    s = s.replace(',', ' ')
    s = re.sub(r'\s+', ' ', s).strip()
    return s

def split_name(raw):
    s = clean(raw)
    toks = s.split()
    if not toks: return ("", "")
    if len(toks) == 1: return (toks[0], "")
    # drop mid initials
    mid = toks[1:-1]
    kept = []
    for m in mid:
        if re.fullmatch(r'[A-Z]\.?', m):      # initial only
            continue
        kept.append(m)
    first_candidates = [toks[0]] + kept
    surname_toks = [toks[-1]]
    if len(first_candidates) >= 2 and first_candidates[-1].lower().strip('.') in PARTICLES:
        surname_toks = [first_candidates.pop()] + surname_toks
    pre = first_candidates
    if len(pre) > 1 and " ".join(pre).lower() not in COMPOUND_FIRST:
        pre = pre[:1]
    first = " ".join(pre)
    last = " ".join(surname_toks)
    first = re.sub(r'[,\s]+$', '', first).strip()
    last = re.sub(r'[,\s]+$', '', last).strip()
    return (first, last)

rows = []
for line in open(RAW, encoding="utf-8"):
    line = line.rstrip("\n")
    if not line.strip(): continue
    parts = line.split("|")
    name, email = parts[0].strip(), parts[1].strip()
    if not email: continue
    f, l = NAME_OVERRIDES.get(name, split_name(name))
    rows.append((f, l, email, name))

# dedupe on email
seen = {}
out = []
for f, l, e, raw in rows:
    k = e.lower()
    if k in seen: continue
    seen[k] = True
    out.append((f, l, e, raw))
out.sort(key=lambda r: (r[1].lower(), r[0].lower()))

with open("gt_ip_people.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["first_name", "last_name", "email"])
    for f, l, e, raw in out:
        w.writerow([f, l, e])

# report: names that are not simple
with open("gt_name_report.txt", "w", encoding="utf-8") as fh:
    for f, l, e, raw in out:
        if clean(raw) != f"{f} {l}":
            fh.write(f"{raw}  ->  {f} | {l} | {e}\n")
print("rows", len(out))
print("unique emails", len(set(r[2].lower() for r in out)))
