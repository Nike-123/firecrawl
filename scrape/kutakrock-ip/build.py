#!/usr/bin/env python3
"""Build the Kutak Rock LLP IP-service deliverable.

Source: https://www.kutakrock.com/people?service=b5ac4bb6-4b1c-4c55-935d-574aee06e563
        |dfe2c408-78fc-43e2-be19-9832216556c0|a35fdaeb-0365-4e0e-b8ea-08b0bd2e14c4
        3 service IDs = Patent + Trademark + Intellectual Property -> 46 people.

Paging note: the directory server-renders only the first 25 (A-M). `&page=` and
`&skip=` are ignored, but `&letter=<A-Z>` filters server-side, so the roster was
reconstructed from 46 = sum of per-letter counts (A1 B4 C2 D2 E3 F3 G2 H1 J2 K3
M4 N1 P5 R1 S6 T2 V1 W3) and every letter page was read for titles/emails.

Buckets = exactly 3: Patent / Trademark / IP Related.
Rule: Patent = patent prosecution/litigation or USPTO patent-bar anchored.
      Trademark = trademark/copyright brand work, no patent core.
      IP Related = transactional/privacy/litigation support tagged to IP only.
"""
import csv, json, os
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "raw")
OUT = os.path.join(HERE, "deliverable")
os.makedirs(OUT, exist_ok=True)

ORDER = ["Patent", "Trademark", "IP Related"]
BADGE = {
    "intellectual-property": "Intellectual Property",
}

rows = []
letters = {}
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
            profile_url=f"https://www.kutakrock.com/people/{slug[0]}/{slug}",
        ))
        letters[last[0].upper()] = letters.get(last[0].upper(), 0) + 1

rows.sort(key=lambda r: (ORDER.index(r["classification"]), r["last_name"], r["first_name"]))
assert len(rows) == 46, len(rows)

SITE_COUNTS = {"A": 1, "B": 4, "C": 2, "D": 2, "E": 3, "F": 3, "G": 2, "H": 1, "J": 2,
               "K": 3, "M": 4, "N": 1, "P": 5, "R": 1, "S": 6, "T": 2, "V": 1, "W": 3}

# ---------- simple deliverable: first_name,last_name,email,classification ----------
with open(os.path.join(OUT, "kutakrock_ip_people.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["first_name", "last_name", "email", "classification"])
    for r in rows:
        w.writerow([r["first_name"], r["last_name"], r["email"], r["classification"]])

# ---------- detailed ----------
DETAIL_COLS = ["first_name", "last_name", "full_name", "title", "email", "phone",
               "office", "classification", "badge_practice", "evidence", "profile_url"]
with open(os.path.join(OUT, "kutakrock_ip_people_detailed.csv"), "w", newline="", encoding="utf-8") as fh:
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
              if "@" not in r["email"] or not r["email"].lower().endswith("@kutakrock.com")]
missing = [{k: r[k] for k in ("first_name", "last_name", "email", "classification", "title", "phone") if not r[k]}
           for r in rows]
missing = [m for m in missing if m]

qa = {
    "firm": "Kutak Rock LLP",
    "deliverable": "Intellectual Property service filter (Patent + Trademark + Intellectual Property)",
    "source_directory": ("https://www.kutakrock.com/people?service=b5ac4bb6-4b1c-4c55-935d-574aee06e563"
                        "|dfe2c408-78fc-43e2-be19-9832216556c0|a35fdaeb-0365-4e0e-b8ea-08b0bd2e14c4"),
    "practice_area": "Patent (16) + Trademark (27) + Intellectual Property (46) service IDs; union = 46 people",
    "method": ("Directory is server-rendered but paginated at 25; `&page=`/`&skip=` are ignored by the CMS. "
               "The `&letter=` filter does work server-side, so all 18 occupied letters were fetched "
               "(A,B,C,D,E,F,G,H,J,K,M,N,P,R,S,T,V,W) and the 46 people were reconciled against the site's "
               "own 'Showing X of Y results' counters plus the full 25-row A-M block. Titles, emails, phones "
               "and offices were copied verbatim from the cards; classification came from each person's bio "
               "(practice description, USPTO admissions, Related Services) plus the firm's own Patent/Trademark "
               "service tags as a cross-check."),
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
    "site_result_count": 46,
    "rows_emitted": len(rows),
    "roster_reconciliation": "46 of 46 site results emitted; no drops, no additions.",
    "letter_audit": {
        "per_letter_site_counts": SITE_COUNTS,
        "per_letter_scraped_counts": dict(sorted(letters.items())),
        "sum_site_counts": sum(SITE_COUNTS.values()),
        "sum_scraped": sum(letters.values()),
        "letters_with_zero_results_checked": ["I", "L", "O", "Q", "U", "X", "Y", "Z"],
        "match": dict(sorted(letters.items())) == SITE_COUNTS,
    },
    "firm_service_tag_counts": {
        "Patent": 16,
        "Trademark": 27,
        "Intellectual Property (superset)": 46,
        "note": "15 people carry both the Patent and Trademark tags, so the firm's tags alone cannot produce a partition.",
    },
    "both_tag_resolution": ("15 people sit in both the firm's Patent and Trademark service lists, so the 3 buckets "
                            "were assigned from the bios: USPTO patent-bar admission + patent prosecution/litigation "
                            "text => Patent; trademark/copyright brand work with no patent core => Trademark; "
                            "transactional, privacy or general-litigation support => IP Related."),
    "email_anomalies": [
        "Victoria \"Tori\" L. Donovan -> victoria.donovan@kutakrock.com (nickname not used)",
        "Whitney Arnot Kopicky -> whitney.kopicky@kutakrock.com (middle name 'Arnot' dropped)",
        "Y. Kamaal Patterson -> kamaal.patterson@kutakrock.com (leading initial dropped)",
        "Edwin J. Richards -> ed.richards@kutakrock.com (Ed, not edwin)",
        "Ed Marquette -> ed.marquette@kutakrock.com (Ed, not edward)",
        "Isaiah Wilson II -> isaiah.wilson@kutakrock.com (suffix dropped)",
        "Lukas D. Fields' directory title is 'Attorney' (not Associate) - kept verbatim",
        "James H. Jeffries' title is 'Transition Partner' - kept verbatim",
        "Edwin J. Richards lists Irvine and Los Angeles; the sheet carries the Irvine number (949)",
    ],
    "data_notes": [
        "Every person on the filtered directory is included, whatever their practice badge (corporate, real estate, "
        "K-12, privacy, litigation) - no title filtering was applied.",
        "A-M are the 25 rows the site would show on page 1; N-W were recovered via the per-letter pages.",
        "Emails are copied from kutakrock.com only - no pattern guessing, and every row's address ends @kutakrock.com.",
        "The firm's badge practice is recorded separately in badge_practice so the service filter's breadth is auditable.",
    ],
    "scope_note": ("The 3 service IDs return 46 people, but only part of that 46 has IP as the lead practice: the "
                   "filter also pulls corporate, real estate, K-12 education, privacy and commercial-litigation "
                   "partners who touch IP. All 46 are delivered as asked, with the 3-bucket label showing the "
                   "IP core of each person's work."),
    "classification_rule": ("Patent = patent prosecution/litigation or a USPTO patent-bar anchored practice. "
                            "Trademark = trademark/copyright clearance, prosecution, portfolio and brand enforcement "
                            "with no patent core. IP Related = technology/IP licensing and transactions, privacy, or "
                            "general litigation/corporate work that is only tagged to IP."),
    "ip_related_caveat": ("IP Related here is genuinely mixed: it holds tech-transaction partners (Bydalek, Saltzman, "
                          "Scioli, Portwood, Grennan, Caskey) next to corporate/real-estate/education partners "
                          "(Donovan, Forbes, Kopicky, Kistler, Wilson) and litigators with an IP strand "
                          "(Cox, Passarelli, Perkins, Van Dessel, Richards, Boyer, Morbach, Wolf, Baker, Widman)."),
}
json.dump(qa, open(os.path.join(OUT, "qa.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
json.dump(rows, open(os.path.join(OUT, "kutakrock_ip_people.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)

print("rows:", len(rows))
print("by class:", qa["by_classification"])
print("by title:", qa["by_title"])
print("letter match:", qa["letter_audit"]["match"], sum(letters.values()))
print("dupes:", dupe_emails or "none", "| invalid:", bad_emails or "none", "| missing:", missing or "none")
for r in rows:
    print(f"  {r['classification']:<11} {r['full_name']:<26} {r['email']:<34} {r['title']:<18} {r['office']}")
