#!/usr/bin/env python3
"""V&E IP roster v2 - 106 people (union of 15 IP leaves + AI + cyber + governance + IP keyword)."""
import csv, json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RAW, OUT = ROOT/"raw", ROOT/"deliverable"
OUT.mkdir(exist_ok=True)

def key(n):
    n = n.replace('(Bussiere)', '').replace('’', "'").strip()
    toks = [t for t in re.split(r'\s+', n) if t and t not in ('jr.','jr','sr.','iii','ii')]
    return (toks[0][0].lower(), toks[-1].lower())

def split_name(n):
    n = n.replace('(Bussiere) ', '').replace('(Fry) ', '')
    n = re.sub(r'[,.]?\s*Jr\.?\s*$', '', n).strip()
    n = re.sub(r'^James\s+Leader$', 'James Leader', n)
    toks = n.split()
    if len(toks) == 1:
        return toks[0], ''
    last = toks[-1]
    if last in ('Jr', 'Jr.', 'Jr,', 'III', 'II'):
        last = toks[-2]
    return toks[0], last

def classify(practice, srcs, kw):
    p = (practice or '').lower()
    # Trademark practice
    if 'trademark' in p:
        return 'Trademark'
    # Core patent / IP prosecution-counseling practice labels
    if any(w in p for w in ['intellectual property','technology transactions','patent','copyright','licensing','trade secret']):
        return 'Patent'
    # IP-adjacent specialty: found only via AI/cyber/trade-secret keyword sweeps
    if any(s in ('AI','Cyber','TS-kw') for s in srcs):
        return 'IP Related'
    # Found via IP keyword search but practice is a support/commercial group
    if 'IP-kw' in srcs and p not in ('',):
        return 'IP Related'
    # governance members whose practice is environmental/corporate etc -> IP Related (cross-listed)
    if 'Gov' in srcs:
        return 'IP Related'
    # pure IP-core roster members from non-IP practice labels (cross-listed litigators)
    return 'Patent'

people = {}   # key -> record

def add(name, title, practice, offices, email, src):
    k = key(name)
    if k in people:
        r = people[k]
        r['sources'].add(src)
        if not r['email'] and email: r['email'] = email
        if not r['title'] and title: r['title'] = title
        if not r['practice'] and practice: r['practice'] = practice
        if not r['offices'] and offices: r['offices'] = offices
        return
    people[k] = dict(name=name, title=title, practice=practice,
                     offices=offices, email=email, sources={src})

# 1) IP-core roster (36)
for r in csv.reader(open(RAW/'roster.psv'), delimiter='|'):
    if len(r) < 7 or r[0] == 'name': continue
    add(r[0], r[1], r[2], r[3], r[4], 'IP-core')

# 2) governance cards (41 + 4 letters)
for r in csv.reader(open(RAW/'governance_cards.psv'), delimiter='|'):
    if len(r) < 6 or r[0] == 'name': continue
    add(r[0], r[1], r[2], r[3], r[4], 'Gov')

# 3) IP-keyword 40
for r in csv.reader(open(RAW/'ip_keyword_40.psv'), delimiter='|'):
    if len(r) < 6 or r[0] == 'name': continue
    add(r[0], r[1], r[2], r[3], r[4], 'IP-kw')

# 4) extra cards found via trade-secret / cyber / governance sweeps
for r in csv.reader(open(RAW/'extra_cards.psv'), delimiter='|'):
    if len(r) < 6 or r[0] == 'name': continue
    add(r[0], r[1], r[2], r[3], r[4], r[5])

# 5) AI-only names
AI = [("James Barratt","Partner","International Dispute Resolution & Arbitration","London","jbarratt@velaw.com"),
      ("Michael Brasher","Partner","Energy & Infrastructure Projects","Houston","mbrasher@velaw.com"),
      ("Alexa Chally","Senior Associate","Corporate","New York","achally@velaw.com"),
      ("Sean Dao","Associate","Corporate","Dallas","sdao@velaw.com"),
      ("Michael P. Gibson","Partner","Mergers & Acquisitions and Venture Capital","Austin","mgibson@velaw.com"),
      ("Ryan Hughes","Partner","Mergers & Acquisitions and Private Equity","Houston","rhughes@velaw.com"),
      ("Zach Horne","Senior Associate","Mergers & Acquisitions and Private Equity","Dallas","zhorne@velaw.com"),
      ("William Jones","Partner","Mergers & Acquisitions and Venture Capital","Austin","wjones@velaw.com"),
      ("Tigist Kassahun","Partner","Technology Transactions & Intellectual Property","New York","tkassahun@velaw.com"),
      ("Peter C. Marshall","Partner","Mergers & Acquisitions and Capital Markets","Dallas","pmarshall@velaw.com"),
      ("Stephen M. Medlock","Partner","Antitrust","Washington, DC","smedlock@velaw.com"),
      ("Sarah K. Morgan","Partner","Capital Markets and Mergers & Acquisitions","Denver; Houston","smorgan@velaw.com"),
      ("Matthew Newby","Partner","Mergers & Acquisitions and Venture Capital","Austin","mnewby@velaw.com"),
      ("Eamon Nolan","Partner","Project Development & Finance","New York; London","enolan@velaw.com"),
      ("Michael A. Nguyen","Associate","Corporate","New York","michaelnguyen@velaw.com"),
      ("Hilary L. Preston","Partner","","New York; Austin","hpreston@velaw.com"),
      ("Rajesh D. Patel","Counsel","Technology Transactions & Intellectual Property","Houston","rdpatel@velaw.com"),
      ("Ramsey Rashmawi","Associate","Complex Commercial Litigation","San Francisco; Washington, DC","rrashmawi@velaw.com"),
      ("Karim Sahely","Partner","Corporate","Austin; New York","ksahely@velaw.com"),
      ("Will Skinner","Partner","Energy Regulation","Austin","wskinner@velaw.com"),
      ("Jon Solorzano","Partner","Governance and Sustainability","Los Angeles; New York","jsolorzano@velaw.com"),
      ("Jeffrey R. Swigart","Counsel","Intellectual Property","Dallas","jswigart@velaw.com"),
      ("Chloe Schmergel","Senior Associate","Corporate","Houston","cschmergel@velaw.com"),
      ("Caitlin S. Turner","Partner","Finance","Washington, DC; New York","csturner@velaw.com"),
      ("Haley Titcomb","Senior Associate","Corporate","Austin","htitcomb@velaw.com")]
for n,t,p,o,e in AI: add(n,t,p,o,e,'AI')

# 6) cyber-only names
CY = [("Rebecca L. Baker","Partner","Labor & Employment","Houston","bbaker@velaw.com"),
      ("Sean Becker","Partner","Labor & Employment","Houston","sbecker@velaw.com"),
      ("Alexander O. Canizares","Partner","Government Contracts and Government Investigations & White Collar Criminal Defense","Washington, DC","acanizares@velaw.com"),
      ("Michael S. Dry","Partner","Government Investigations & White Collar Criminal Defense","Washington, DC","mdry@velaw.com"),
      ("Cate Gillham","Associate","Corporate","New York","cgillham@velaw.com"),
      ("Jason Halper","Partner","Commercial & Business Litigation","New York","jhalper@velaw.com"),
      ("Cameron James","Partner","Government Investigations & White Collar Criminal Defense","San Francisco; Los Angeles","cjames@velaw.com"),
      ("John P. Johnston","Counsel","Capital Markets and Mergers & Acquisitions","New York","johnjohnston@velaw.com"),
      ("Meghan Natenson","Counsel","Complex Commercial Litigation","San Francisco","mnatenson@velaw.com"),
      ("G. Zachary Terwilliger","Partner","Government Investigations & White Collar Criminal Defense","Washington, DC","zterwilliger@velaw.com")]
for n,t,p,o,e in CY: add(n,t,p,o,e,'Cyber')

# 7) portfolio/title cleanup
for k, r in people.items():
    r['first'], r['last'] = split_name(r['name'])
    r['classification'] = classify(r['practice'], r['sources'], '')
    r['email'] = r['email'].strip() if r['email'] else ''

records = sorted(people.values(), key=lambda x: (x['last'].lower(), x['first'].lower()))
print("TOTAL PEOPLE:", len(records))

# --- write CSV (4 cols) ---
with open(OUT/'velaw_ip_people.csv','w',newline='') as f:
    w = csv.writer(f)
    w.writerow(['first_name','last_name','email','classification'])
    for r in records:
        w.writerow([r['first'], r['last'], r['email'], r['classification']])

# --- write JSON (full detail) ---
with open(OUT/'velaw_ip_people.json','w') as f:
    json.dump([{k:v for k,v in r.items() if k!='sources'}|{'sources':sorted(r['sources'])} for r in records], f, indent=2)

# --- audit PSV ---
with open(RAW/'roster.psv','w') as f:
    f.write("name|title|practice_label|offices|email|classification|ip_practices\n")
    for r in records:
        f.write(f"{r['name']}|{r['title']}|{r['practice']}|{r['offices']}|{r['email']}|{r['classification']}|{','.join(sorted(r['sources']))}\n")

from collections import Counter
c = Counter(r['classification'] for r in records)
print("classification:", dict(c))
print("email coverage:", sum(1 for r in records if r['email']), "/", len(records))
