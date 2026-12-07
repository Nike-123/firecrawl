#!/usr/bin/env python3
"""V&E: Trademark-only + Patent-only subset from firm keyword facets."""
import csv, json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "deliverable"
OUT.mkdir(exist_ok=True)

TM_DATA = """Stephen M. Cohen|scohen|Counsel|Complex Commercial Litigation|Washington, DC
Sarah Smati|ssmati|Associate|Complex Commercial Litigation|Houston
Sarah Kamran|skamran|Associate||Los Angeles
Corbin Cessna|ccessna|Senior Associate|Complex Commercial Litigation|Austin
Erik C. Shallman|eshallman|Counsel|Intellectual Property|Austin
Eric Joseph Klein|eklein|Partner|Intellectual Property|Dallas
Michael Jay|mjay|Partner|Intellectual Property|Los Angeles
Steven D. Moore|stevemoore|Partner|Intellectual Property|San Francisco
Adam L. Hudes|ahudes|Partner|Antitrust|Washington, DC
Jeffrey R. Swigart|jswigart|Counsel|Intellectual Property|Dallas
Jeffrey Han|jhan|Counsel|Intellectual Property|Austin
Rajesh D. Patel|rdpatel|Counsel|Technology Transactions & Intellectual Property|Houston
George M. Kryder|gkryder|Senior Partner|Commercial & Business Litigation|Dallas
Michael A. Nguyen|michaelnguyen|Associate|Corporate|New York
Josh Rutenberg|jrutenberg|Associate|Corporate|Houston
Hilary L. Preston|hpreston|Partner||New York; Austin
Jason M. Powers|jpowers|Partner|Commercial & Business Litigation|Houston
Haley Titcomb|htitcomb|Senior Associate|Corporate|Austin
Paige H. Wright|pwright|Senior Associate|Intellectual Property|Dallas"""

PAT_DATA = """Paige H. Wright|pwright|Senior Associate|Intellectual Property|Dallas
Cecelia Rivera|crivera|Associate||San Francisco
Jeffrey R. Swigart|jswigart|Counsel|Intellectual Property|Dallas
Corbin Cessna|ccessna|Senior Associate|Complex Commercial Litigation|Austin
Jeffrey Han|jhan|Counsel|Intellectual Property|Austin
Sarah Kamran|skamran|Associate||Los Angeles
Steven D. Moore|stevemoore|Partner|Intellectual Property|San Francisco
Eric Joseph Klein|eklein|Partner|Intellectual Property|Dallas
Michael Jay|mjay|Partner|Intellectual Property|Los Angeles
Hilary L. Preston|hpreston|Partner||New York; Austin
Erik C. Shallman|eshallman|Counsel|Intellectual Property|Austin
Haley Titcomb|htitcomb|Senior Associate|Corporate|Austin
Rajesh D. Patel|rdpatel|Counsel|Technology Transactions & Intellectual Property|Houston
Darren Tucker|darrentucker|Partner|Antitrust|Washington, DC
Dylan Ballard|dballard|Partner|Antitrust|San Francisco
Adam L. Hudes|ahudes|Partner|Antitrust|Washington, DC
George M. Kryder|gkryder|Senior Partner|Commercial & Business Litigation|Dallas
Michael A. Nguyen|michaelnguyen|Associate|Corporate|New York
Josh Rutenberg|jrutenberg|Associate|Corporate|Houston
Robert Levy|rlevy|Associate|Complex Commercial Litigation|Dallas
Christopher V. Popov|cpopov|Partner|Commercial & Business Litigation|Houston
Jose F. Sanchez|josesanchez|Partner|International Dispute Resolution & Arbitration|New York
Jason M. Powers|jpowers|Partner|Commercial & Business Litigation|Houston
Sarah H. Mitchell|smitchell|Partner|Mergers & Acquisitions and Capital Markets|Dallas"""


def parse(block, tag):
    out = {}
    for line in block.strip().split("\n"):
        name, local, title, practice, offices = line.split("|")
        out[local] = {
            "name": name, "email": f"{local}@velaw.com", "title": title,
            "practice": practice, "offices": offices, "tags": {tag},
        }
    return out


def split_name(n):
    parts = n.replace("(Fry) ", "").split()
    return parts[0], parts[-1]


tm, pat = parse(TM_DATA, "Trademark"), parse(PAT_DATA, "Patent")

merged = {}
for src in (tm, pat):
    for local, rec in src.items():
        if local in merged:
            merged[local]["tags"] |= rec["tags"]
            for f in ("title", "practice", "offices"):
                if not merged[local][f] and rec[f]:
                    merged[local][f] = rec[f]
        else:
            merged[local] = {**rec, "tags": set(rec["tags"])}

rows = []
for local, rec in merged.items():
    first, last = split_name(rec["name"])
    tags = sorted(rec["tags"])
    rows.append({
        "first_name": first, "last_name": last, "email": rec["email"],
        "classification": "Trademark & Patent" if len(tags) == 2 else tags[0],
        "title": rec["title"], "practice": rec["practice"], "offices": rec["offices"],
    })

rows.sort(key=lambda r: (r["last_name"].lower(), r["first_name"].lower()))

# CSV: 4-col core
with open(OUT / "velaw_trademark_patent.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["first_name", "last_name", "email", "classification"])
    for r in rows:
        w.writerow([r["first_name"], r["last_name"], r["email"], r["classification"]])

# CSV: extended detail
with open(OUT / "velaw_trademark_patent_detail.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["first_name", "last_name", "email", "classification", "title", "practice", "offices"])
    for r in rows:
        w.writerow([r["first_name"], r["last_name"], r["email"], r["classification"],
                    r["title"], r["practice"], r["offices"]])

with open(OUT / "velaw_trademark_patent.json", "w") as f:
    json.dump(rows, f, indent=2)

from collections import Counter
c = Counter(r["classification"] for r in rows)
print("TOTAL:", len(rows))
print("breakdown:", dict(c))
print("trademark facet:", len(tm), "/ 19 (exact)")
print("patent facet:", len(pat), "/ 25 (24 unique rendered, 1 unrendered)")
print("emails:", sum(1 for r in rows if r["email"]), "/", len(rows))
