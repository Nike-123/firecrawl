#!/usr/bin/env python3
"""Build the Lowenstein Sandler LLP IP-practice deliverable.

Source: https://www.lowenstein.com/people/lawyers-advisors
        ?letter=&practice=intellectual-property&location=&position=&page=1
        &pageSize=100&lawSchool=&college=&undergraduate=&subTotal=8

Paging note: the directory footer says "1 to 45 of 45 results". The `subTotal=8`
query param is stale (the same URL at pageSize=25 still returned only 8 per
"page" worth of unique cards), so it was ignored. `&pageSize=100` renders every
matching card on one HTML page; that page was read end-to-end and the repeated
card blocks (each card appears ~3x in the markup) were de-duplicated by profile
slug. Every one of the 45 results is emitted - no title filtering.

Buckets = exactly 3: Patent / Trademark / IP Related.
Rule: Patent = patent prosecution / USPTO patent-bar anchored practice.
      Trademark = trademark/copyright brand work, no patent core.
      IP Related = technology/IP transactions, contracts, privacy, or other
                   work that is only tagged to IP.
"""
import csv, json, os
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "raw")
OUT = os.path.join(HERE, "deliverable")
os.makedirs(OUT, exist_ok=True)

SOURCE = ("https://www.lowenstein.com/people/lawyers-advisors?letter=&practice=intellectual-property"
          "&location=&position=&page=1&pageSize=100&lawSchool=&college=&undergraduate=&subTotal=8")
ORDER = ["Patent", "Trademark", "IP Related"]

rows = []
with open(os.path.join(RAW, "roster.psv"), encoding="utf-8") as fh:
    for line in fh:
        line = line.rstrip("\n")
        if not line.strip() or line.startswith("#"):
            continue
        p = line.split("|")
        assert len(p) == 11, (len(p), p[1])
        slug, full, first, last, title, email, phone, office, badge, cls, ev = [x.strip() for x in p]
        assert cls in ORDER, cls
        rows.append(dict(
            first_name=first, last_name=last, full_name=full, slug=slug, title=title,
            email=email, phone=phone, office=office, badge_practice=badge,
            classification=cls, evidence=ev,
            profile_url=f"https://www.lowenstein.com/people/attorneys/{slug}",
        ))

rows.sort(key=lambda r: (ORDER.index(r["classification"]), r["last_name"], r["first_name"]))
assert len(rows) == 45, len(rows)

# ---------- simple deliverable ----------
with open(os.path.join(OUT, "lowenstein_ip_people.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["first_name", "last_name", "email", "classification"])
    for r in rows:
        w.writerow([r["first_name"], r["last_name"], r["email"], r["classification"]])

# ---------- detailed ----------
DETAIL_COLS = ["first_name", "last_name", "full_name", "title", "email", "phone",
               "office", "classification", "badge_practice", "evidence", "profile_url"]
with open(os.path.join(OUT, "lowenstein_ip_people_detailed.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(DETAIL_COLS)
    for r in rows:
        w.writerow([r[c] for c in DETAIL_COLS])

# ---------- QA ----------
emails = [r["email"].lower() for r in rows]
dupe_emails = {e: n for e, n in Counter(emails).items() if n > 1}
dupe_names = {f"{k[0]} {k[1]}": n for k, n in
              Counter((r["first_name"].lower(), r["last_name"].lower()) for r in rows).items() if n > 1}
bad_emails = [r["email"] for r in rows
              if "@" not in r["email"] or not r["email"].lower().endswith("@lowenstein.com")]
missing = [{k: r[k] for k in ("first_name", "last_name", "email", "classification", "title", "phone") if not r[k]}
           for r in rows]
missing = [m for m in missing if m]

qa = {
    "firm": "Lowenstein Sandler LLP",
    "deliverable": "Intellectual Property practice directory (practice=intellectual-property)",
    "source_directory": SOURCE,
    "practice_area": ("Intellectual Property practice: Patent Counseling & Prosecution; Trademarks, Copyrights, "
                      "Trade Secrets & Advertising; IP & Tech Transactions; Commercial Contracts"),
    "method": ("The filtered directory reports '1 to 45 of 45 results'. `&pageSize=100` server-renders all 45 cards "
               "on one page, so that single page was read end-to-end (15 content chunks). Each card appears ~3x in "
               "the markup; cards were de-duplicated by profile slug to 45 unique people. Names, titles, practice "
               "tags, offices, direct T/M/F phones and mailto emails were copied verbatim from the cards; "
               "classification came from the card's practice badges plus the profile bio/Related Areas/Admissions "
               "for the ambiguous cases (Kesslen, Savare, Moss, Rippe, Appel, McGee, Mushahwar)."),
    "buckets": "Exactly 3: Patent / Trademark / IP Related",
    "total_rows": len(rows),
    "by_classification": {k: sum(1 for r in rows if r["classification"] == k) for k in ORDER},
    "by_title": dict(Counter(r["title"] for r in rows)),
    "by_office": dict(Counter(r["office"] for r in rows)),
    "by_badge_practice": dict(Counter(r["badge_practice"] for r in rows)),
    "missing_fields": missing,
    "duplicate_emails": dupe_emails,
    "duplicate_names": dupe_names,
    "invalid_emails": bad_emails,
    "email_validity_pct": round(100.0 * (len(rows) - len(bad_emails)) / max(len(rows), 1), 1),
    "site_result_count": 45,
    "rows_emitted": len(rows),
    "roster_reconciliation": "45 of 45 site results emitted; no drops, no additions.",
    "count_audit": {
        "site_footer": "1 to 45 of 45 results",
        "unique_slugs_found": len({r['slug'] for r in rows}),
        "stale_url_param": "subTotal=8 - meaningless; the site returned 45 results with this URL unchanged.",
        "match": len(rows) == 45,
    },
    "classification_rule": ("Patent = patent prosecution/USPTO patent-bar anchored practice (Patent Counseling & "
                            "Prosecution badge, Patent Agent/Patent Engineer title, or USPTO admission). "
                            "Trademark = trademark/copyright clearance, prosecution, portfolio, brand enforcement "
                            "and advertising work with no patent core. IP Related = technology/IP licensing and "
                            "transactions, commercial contracts, privacy, or general corporate work tagged to IP "
                            "without prosecution."),
    "classification_judgement_calls": [
        "Mark P. Kesslen -> Patent despite the card's lead badge being IP & Tech Transactions: admissions list the USPTO, he holds a Patent Counseling & Prosecution badge, was a board member of the Intellectual Property Owners Association and chaired the Patents Working Group.",
        "Matt Savare -> IP Related even though he carries a Patent Counseling & Prosecution badge: admissions are New York/New Jersey only, no USPTO, and the practice is venture/tech transactions.",
        "Diane Moss -> IP Related: bio is explicitly technology transactions and IP licensing plus AI governance; no prosecution.",
        "Chloe Rippe -> IP Related: badged only to Intellectual Property, but the bio is software licensing/strategic alliances plus data privacy.",
        "Steven M. Appel -> IP Related: Intellectual Property + Commercial Contracts badges, no patent or trademark badge and no prosecution practice.",
        "Kathleen A. McGee and Amy S. Mushahwar -> IP Related: their only badges are Data Privacy/Security (McGee also White Collar Defense); they appear because the IP practice filter includes them, not because they do patent or trademark work.",
        "Lisa Harvey, Nicholas Mehler, Brianne Polito -> IP Related: Emerging Companies/Commercial Contracts/IP & Tech Transactions transactional practices.",
    ],
    "data_notes": [
        "Every person on the filtered directory is included, whatever their practice badge - no title filtering was applied. The roster even includes a Patent Agent, a Patent Engineer and a Law Clerk.",
        "Emails are copied from lowenstein.com only - no pattern guessing; every row's address ends @lowenstein.com (all 45 are unique).",
        "Phone = the direct office line printed on the card (T:), kept verbatim including the second number where Lowenstein lists two offices (Kesslen, Moss). Mobile numbers, where present, are not emitted.",
        "Hao Zhang is listed on the directory as 'Hao Zhang Ph.D.'; Ph.D. is a credential, so the name field carries 'Hao Zhang' and the credential is recorded here instead of being passed off as part of the surname.",
        "The firm's practice badges are recorded separately in badge_practice so the breadth of the IP filter is auditable (Corporate, ECVC, Data Privacy and Life Sciences all appear as lead badges).",
    ],
    "scope_note": ("The practice filter returns 45 people, but a good part of that 45 does not do patent or trademark "
                   "work: the filter pulls in venture/ECVC partners, commercial-contract counsel and two data-privacy "
                   "partners. All 45 are delivered as asked; the 3-bucket label shows the IP core of each person's work."),
    "ip_related_caveat": ("IP Related (9) is genuinely mixed: tech/IP transactions and licensing (Nehler, Harvey, Polito, "
                          "Moss, Rippe), commercial contracts (Appel) and privacy (McGee, Mushahwar)."),
}
json.dump(qa, open(os.path.join(OUT, "qa.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
json.dump(rows, open(os.path.join(OUT, "lowenstein_ip_people.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)

print("rows:", len(rows))
print("by class:", qa["by_classification"])
print("by title:", qa["by_title"])
print("unique emails:", len(set(emails)), "| dupes:", dupe_emails or "none",
      "| invalid:", bad_emails or "none", "| missing:", missing or "none")
for r in rows:
    print(f"  {r['classification']:<11} {r['full_name']:<24} {r['email']:<30} {r['title']:<16} {r['office']}")
