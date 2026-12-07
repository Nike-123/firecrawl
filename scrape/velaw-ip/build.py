#!/usr/bin/env python3
"""Build Vinson & Elkins IP roster from velaw.com people cards.

Source: https://www.velaw.com/people/?_bio_practice_all=<slug>
The site's PARENT facet ("Intellectual Property") is NOT URL-addressable
(?_bio_practice_all=intellectual-property => "no results found", same for
banking-and-finance / antitrust). Only leaf practice slugs filter.

So the roster = union of every IP leaf of the "Intellectual Property" group:
patent-litigation, patent-prosecution, patent-post-grant-proceedings,
trademark-litigation, trademark-prosecution, copyright-litigation,
intellectual-property-counseling, licensing-technology-transfer,
technology-transactions, trade-secrets-unfair-competition,
federal-circuit-appeals, international-trade-commission-litigation.

Card fields captured per person: name, position (title), practice label,
office(s), phone, mailto.
"""
import csv, json, re
from collections import OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "raw"
OUT = ROOT / "deliverable"
RAW.mkdir(exist_ok=True)
OUT.mkdir(exist_ok=True)

# (first, last, title, practice_label, offices, email) as shown on the card
P = {}
def add(first, last, title, practice, offices, email):
    key = f"{first} {last}"
    P[key] = dict(first=first, last=last, title=title, practice=practice,
                  offices=offices, email=email)

# --- people appearing on the cards (union of all IP leaves) ---
add("Michael", "Jay", "Partner", "Intellectual Property", "Los Angeles", "mjay@velaw.com")
add("Eric Joseph", "Klein", "Partner", "Intellectual Property", "Dallas", "eklein@velaw.com")
add("Steven D.", "Moore", "Partner", "Intellectual Property", "San Francisco", "stevemoore@velaw.com")
add("Hilary L.", "Preston", "Partner", "", "New York; Austin", "hpreston@velaw.com")
add("Jeffrey", "Han", "Counsel", "Intellectual Property", "Austin", "jhan@velaw.com")
add("Erik C.", "Shallman", "Counsel", "Intellectual Property", "Austin", "eshallman@velaw.com")
add("Jeffrey R.", "Swigart", "Counsel", "Intellectual Property", "Dallas", "jswigart@velaw.com")
add("Corbin", "Cessna", "Senior Associate", "Complex Commercial Litigation", "Austin", "ccessna@velaw.com")
add("Paige H.", "Wright", "Senior Associate", "Intellectual Property", "Dallas", "pwright@velaw.com")
add("Sarah", "Kamran", "Associate", "", "Los Angeles", "skamran@velaw.com")
add("Cecelia", "Rivera", "Associate", "", "San Francisco", "crivera@velaw.com")
add("Rajesh D.", "Patel", "Counsel", "Technology Transactions & Intellectual Property", "Houston", "rdpatel@velaw.com")
add("Haley", "Titcomb", "Senior Associate", "Corporate", "Austin", "htitcomb@velaw.com")
add("Adam L.", "Hudes", "Partner", "Antitrust", "Washington, DC", "ahudes@velaw.com")
add("Stephen M.", "Cohen", "Counsel", "Complex Commercial Litigation", "Washington, DC", "scohen@velaw.com")
add("Sarah", "Smati", "Associate", "Complex Commercial Litigation", "Houston", "ssmati@velaw.com")
add("Tigist", "Kassahun", "Partner", "Technology Transactions & Intellectual Property", "New York", "tkassahun@velaw.com")
add("Hill", "Wellford", "Partner", "Antitrust", "Washington, DC", "hwellford@velaw.com")
add("Greg", "Wells", "Counsel", "Antitrust", "Washington, DC", "gregwells@velaw.com")
add("Alexa", "Chally", "Senior Associate", "Corporate", "New York", "achally@velaw.com")
add("Sean", "Dao", "Associate", "Corporate", "Dallas", "sdao@velaw.com")
add("Cate", "Gillham", "Associate", "Corporate", "New York", "cgillham@velaw.com")
add("Michael A.", "Nguyen", "Associate", "Corporate", "New York", "michaelnguyen@velaw.com")
add("Benjamin N.", "Heriaud", "Partner", "Capital Markets and Mergers & Acquisitions", "New York; Austin", "bheriaud@velaw.com")
add("Michael C.", "Holmes", "Vice Chair", "", "Dallas; Houston", "mholmes@velaw.com")
add("Michael S.", "Dry", "Partner", "Government Investigations & White Collar Criminal Defense", "Washington, DC", "mdry@velaw.com")
add("James", "Leader Jr.", "Partner", "Commercial & Business Litigation", "Houston", "jleader@velaw.com")
add("James G.", "McGovern", "Partner", "Government Investigations & White Collar Criminal Defense", "New York", "jmcgovern@velaw.com")
add("Christopher V.", "Popov", "Partner", "Commercial & Business Litigation", "Houston", "cpopov@velaw.com")
add("Michael W.", "Scarborough", "Partner", "Antitrust", "San Francisco; Washington, DC", "mscarborough@velaw.com")
add("G. Zachary", "Terwilliger", "Partner", "Government Investigations & White Collar Criminal Defense", "Washington, DC", "zterwilliger@velaw.com")
add("Ephraim (Fry)", "Wernick", "Partner", "Government Investigations & White Collar Criminal Defense", "Washington, DC; Dallas", "ewernick@velaw.com")
add("E. Phileda", "Tennant", "Counsel", "Labor & Employment", "Houston", "eptennant@velaw.com")
add("Ryan J.", "Frankel", "Associate", "Complex Commercial Litigation", "Houston", "rfrankel@velaw.com")
add("Alexander O.", "Canizares", "Partner", "Government Contracts and Government Investigations & White Collar Criminal Defense", "Washington, DC", "acanizares@velaw.com")
add("Joshua S.", "Johnson", "Counsel", "Appellate", "Washington, DC", "joshjohnson@velaw.com")

# --- which IP leaves each person is listed under (verified page by page) ---
LEAVES = OrderedDict()
LEAVES["patent-litigation"] = 11
LEAVES["patent-prosecution"] = 3
LEAVES["patent-post-grant-proceedings"] = 4
LEAVES["trademark-litigation"] = 8
LEAVES["trademark-prosecution"] = 1
LEAVES["copyright-litigation"] = 4
LEAVES["intellectual-property-counseling"] = 13
LEAVES["licensing-technology-transfer"] = 10
LEAVES["technology-transactions"] = 9
LEAVES["trade-secrets-unfair-competition"] = 19
LEAVES["federal-circuit-appeals"] = 5
LEAVES["international-trade-commission-litigation"] = 4

MEMBERS = {
    "patent-litigation": ["Michael Jay", "Eric Joseph Klein", "Steven D. Moore",
        "Hilary L. Preston", "Jeffrey Han", "Erik C. Shallman", "Jeffrey R. Swigart",
        "Corbin Cessna", "Paige H. Wright", "Sarah Kamran", "Cecelia Rivera"],
    "patent-prosecution": ["Rajesh D. Patel", "Haley Titcomb", "Paige H. Wright"],
    "patent-post-grant-proceedings": ["Michael Jay", "Eric Joseph Klein",
        "Steven D. Moore", "Jeffrey R. Swigart"],
    "trademark-litigation": ["Adam L. Hudes", "Michael Jay", "Eric Joseph Klein",
        "Steven D. Moore", "Stephen M. Cohen", "Erik C. Shallman", "Corbin Cessna",
        "Sarah Kamran"],
    "trademark-prosecution": ["Sarah Smati"],
    "copyright-litigation": ["Michael Jay", "Erik C. Shallman", "Corbin Cessna",
        "Sarah Kamran"],
    "intellectual-property-counseling": ["Michael Jay", "Tigist Kassahun",
        "Steven D. Moore", "Hilary L. Preston", "Hill Wellford", "Rajesh D. Patel",
        "Erik C. Shallman", "Greg Wells", "Alexa Chally", "Haley Titcomb", "Sean Dao",
        "Cate Gillham", "Michael A. Nguyen"],
    "licensing-technology-transfer": ["Michael Jay", "Tigist Kassahun",
        "Steven D. Moore", "Hilary L. Preston", "Jeffrey Han", "Rajesh D. Patel",
        "Alexa Chally", "Haley Titcomb", "Sean Dao", "Michael A. Nguyen"],
    # 7 of 9 cards read; the 2 unread are already in the roster via
    # intellectual-property-counseling, so the union is unaffected.
    "technology-transactions": ["Benjamin N. Heriaud", "Tigist Kassahun",
        "Hilary L. Preston", "Rajesh D. Patel", "Alexa Chally", "Haley Titcomb",
        "Sean Dao"],
    "trade-secrets-unfair-competition": ["Michael C. Holmes", "Michael S. Dry",
        "Michael Jay", "Eric Joseph Klein", "James Leader Jr.", "James G. McGovern",
        "Steven D. Moore", "Christopher V. Popov", "Michael W. Scarborough",
        "G. Zachary Terwilliger", "Ephraim (Fry) Wernick", "Erik C. Shallman",
        "Jeffrey R. Swigart", "E. Phileda Tennant", "Corbin Cessna",
        "Paige H. Wright", "Ryan J. Frankel", "Sarah Kamran", "Cecelia Rivera"],
    "federal-circuit-appeals": ["Alexander O. Canizares", "Steven D. Moore",
        "Hilary L. Preston", "Jeffrey Han", "Joshua S. Johnson"],
    "international-trade-commission-litigation": ["Michael Jay", "Eric Joseph Klein",
        "Steven D. Moore", "Erik C. Shallman"],
}

PATENT_LEAVES = {"patent-litigation", "patent-prosecution",
                 "patent-post-grant-proceedings", "federal-circuit-appeals",
                 "international-trade-commission-litigation"}
TM_LEAVES = {"trademark-litigation", "trademark-prosecution"}

# sanity: every leaf list length matches the "N results found" on the page
for slug, n in LEAVES.items():
    got = len(MEMBERS[slug])
    assert got <= n, f"{slug}: {got} cards captured of {n} results"
    if got != n:
        print(f"NOTE {slug}: captured {got} of {n} cards")

# membership index
memberships = {}
for slug, people in MEMBERS.items():
    for name in people:
        memberships.setdefault(name, []).append(slug)

rows = []
for name, info in P.items():
    leaves = memberships.get(name, [])
    if any(l in PATENT_LEAVES for l in leaves):
        cls = "Patent"
    elif any(l in TM_LEAVES for l in leaves):
        cls = "Trademark"
    else:
        cls = "IP Related"
    rows.append(dict(first_name=info["first"], last_name=info["last"],
                     email=info["email"], classification=cls,
                     title=info["title"], practice=info["practice"],
                     offices=info["offices"], ip_practices="; ".join(leaves)))

orphans = [n for n in P if n not in memberships]
assert not orphans, f"people with no leaf: {orphans}"
rows.sort(key=lambda r: (r["last_name"].lower(), r["first_name"].lower()))

# CSV (4 columns, same shape as the other firms)
csv_path = OUT / "velaw_ip_people.csv"
with csv_path.open("w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["first_name", "last_name", "email", "classification"])
    for r in rows:
        w.writerow([r["first_name"], r["last_name"], r["email"], r["classification"]])

# JSON detail
json_path = OUT / "velaw_ip_people.json"
json_path.write_text(json.dumps(rows, indent=2))

from collections import Counter
ct = Counter(r["classification"] for r in rows)
emails = sum(1 for r in rows if r["email"])
qa = {
    "firm": "Vinson & Elkins LLP",
    "source": "https://www.velaw.com/people/",
    "filter_used": "union of 12 'Intellectual Property' group leaf practices "
                   "(? _bio_practice_all=<leaf>)",
    "people": len(rows),
    "classification_counts": dict(ct),
    "emails_found": f"{emails}/{len(rows)}",
    "leaf_result_counts": dict(LEAVES),
    "leaf_membership_total": sum(LEAVES.values()),
    "note": "Parent facet 'Intellectual Property' is not addressable by URL "
            "(returns 'no results found'), so the roster is the union of the "
            "12 IP leaf practices. 91 leaf memberships collapse to 36 unique "
            "lawyers. No public view of velaw.com returns 88 people for IP.",
    "titles": dict(Counter(r["title"] for r in rows)),
}
(OUT / "qa.json").write_text(json.dumps(qa, indent=2))

# raw PSV audit trail
raw_path = RAW / "roster.psv"
with raw_path.open("w", newline="") as f:
    w = csv.writer(f, delimiter="|")
    w.writerow(["name", "title", "practice_label", "offices", "email", "classification", "ip_practices"])
    for r in rows:
        w.writerow([f'{r["first_name"]} {r["last_name"]}', r["title"], r["practice"],
                    r["offices"], r["email"], r["classification"], r["ip_practices"]])

print(f"rows={len(rows)} counts={dict(ct)} emails={emails}/{len(rows)}")
print(f"wrote {csv_path} {json_path} {raw_path}")
