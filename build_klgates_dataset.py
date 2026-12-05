#!/usr/bin/env python3
"""
K&L Gates — Intellectual Property (service=104370) x United States (region=38281)
Scraped from https://www.klgates.com/people with the paginated filter.

Source of truth: scrape/klgates/confirmed.json  (35 pages x 5 cards = 175 people)

Emits:
  klgates_ip_people.json  - list of dicts
  klgates_ip_people.csv   - flat table for sheets/excel
"""
import json, csv, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
SRC  = os.path.join(HERE, "scrape", "klgates", "confirmed.json")

PROFILE_FALLBACK = "https://www.klgates.com/lawyers/{slug}"

def slug_from_name(name):
    s = name.replace(",", "").replace(".", "").replace("(", "").replace(")", "")
    return re.sub(r"\s+", "-", s.strip())

def load():
    with open(SRC, encoding="utf-8") as f:
        raw = json.load(f)["pages"]
    rows, seen = [], set()
    for page in sorted(raw, key=int):
        for r in raw[page]:
            email = (r.get("e") or "").strip().lower()
            url   = (r.get("u") or "").strip()
            key   = url or email or r["n"].lower()
            if key in seen:          # protect against carousel contamination
                continue
            seen.add(key)
            rows.append({
                "Name":        r["n"].strip(),
                "Title":       (r.get("t") or "").strip(),
                "Email":       (r.get("e") or "").strip(),
                "Office":      (r.get("o") or "").strip(),
                "Phone":       (r.get("p") or "").strip(),
                "Profile URL": url or PROFILE_FALLBACK.format(slug=slug_from_name(r["n"])),
                "V-Card ID":   (r.get("v") or "").strip(),
                "Page":        int(page),
                "Practice":    "Intellectual Property",
                "Region":      "United States",
            })
    rows.sort(key=lambda x: x["Name"].lower().replace("dr. ", ""))
    return rows

def main():
    rows = load()
    jpath = os.path.join(HERE, "klgates_ip_people.json")
    cpath = os.path.join(HERE, "klgates_ip_people.csv")
    with open(jpath, "w", encoding="utf-8") as f:
        json.dump({"firm": "K&L Gates LLP",
                   "source": "https://www.klgates.com/people?service=104370&region=38281",
                   "filters": {"service": "104370 (Intellectual Property)",
                               "region": "38281 (United States)"},
                   "count": len(rows), "people": rows}, f, indent=1, ensure_ascii=False)
    with open(cpath, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    emails = [r for r in rows if r["Email"]]
    print(f"people      : {len(rows)}")
    print(f"with email  : {len(emails)}")
    print(f"with phone  : {sum(1 for r in rows if r['Phone'])}")
    print(f"with title  : {sum(1 for r in rows if r['Title'])}")
    print(f"unique firms? offices: {len(set(r['Office'] for r in rows if r['Office']))}")
    print(f"wrote       : {jpath}\n              {cpath}")

if __name__ == "__main__":
    main()
