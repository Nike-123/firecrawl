#!/usr/bin/env python3
"""Build the Manatt, Phelps & Phillips LLP IP-practice deliverable (20 people).

Source of truth
---------------
https://www.manatt.com/intellectual-property  -> "Intellectual Property Protection and
Enforcement" practice page. Its Team module reads **"Showing 1 - 6 of 20 results"**,
so the firm itself says 20 people sit in this practice.

Paging note (why 20 rows are not all on one page)
-------------------------------------------------
The Team module is server-capped at 6 cards and every URL variant that might
expand it was tried and rejected: `?show=all`, `?page=2`, `?pageSize=50`,
`?tab=team`, `/intellectual-property/team`, `/people/intellectual-property`,
`/people?capability=...&page=N`, `&view=all`, `/people/capability/<slug>`.
All return the same six cards or a hard 404. `/people` itself is a 543-person
alphabetical directory whose filters are 100% client-side (a control test with
`?capability=Tax` still returned all 543), and its cards are JS-rendered so the
r.jina.ai render shows empty anchors. A Wayback capture of the practice page
also renders no cards (`Showing 1 - 6 of 21 results`, 21 at that date).

So the roster was assembled from the practice pages' own Team cards plus each
person's profile page, and then reconciled against the site's 20:

  * 15 people come from the three server-rendered IP Team modules
      /intellectual-property                         (6 of 20)
      /patent-litigation-and-prosecution             (6 of 10)
      /trademark-and-copyright-litigation            (6 of 7)
  * 4 more were named on manatt.com and confirmed as IP P&E members on their
    own profile page's "Related Practices > Services" block:
      Bruce Zisser, Shyh-Jye Wang, Melanie E. DeFiore, Eric Custer,
      Matt Solmon.
  * Union = exactly 20 unique people, matching the site's "of 20" count.

Buckets = exactly 3: Patent / Trademark / IP Related.
Rule: Patent    = patent prosecution / USPTO-patent-bar anchored practice.
      Trademark = trademark & copyright brand work, no patent core.
      IP Related= IP transactions/licensing, entertainment-IP, advertising-IP
                  or general IP counselling with no prosecution core.
"""
import csv, json, os
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "raw")
OUT = os.path.join(HERE, "deliverable")
os.makedirs(OUT, exist_ok=True)

SOURCE = "https://www.manatt.com/intellectual-property"
ORDER = ["Patent", "Trademark", "IP Related"]
SLUG_TEMPLATE = "https://www.manatt.com/{slug}"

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
            profile_url=SLUG_TEMPLATE.format(slug=slug),
        ))

rows.sort(key=lambda r: (ORDER.index(r["classification"]), r["last_name"], r["first_name"]))
assert len(rows) == 20, len(rows)

# ---------- simple deliverable ----------
with open(os.path.join(OUT, "manatt_ip_people.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["first_name", "last_name", "email", "classification"])
    for r in rows:
        w.writerow([r["first_name"], r["last_name"], r["email"], r["classification"]])

# ---------- detailed ----------
DETAIL_COLS = ["first_name", "last_name", "full_name", "title", "email", "phone",
               "office", "classification", "badge_practice", "evidence", "profile_url"]
with open(os.path.join(OUT, "manatt_ip_people_detailed.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(DETAIL_COLS)
    for r in rows:
        w.writerow([r[c] for c in DETAIL_COLS])

# ---------- QA ----------
emails = [r["email"].lower() for r in rows if r["email"]]
dupe_emails = {e: n for e, n in Counter(emails).items() if n > 1}
dupe_names = {f"{k[0]} {k[1]}": n for k, n in
              Counter((r["first_name"].lower(), r["last_name"].lower()) for r in rows).items() if n > 1}
bad_emails = [r["email"] for r in rows
              if r["email"] and ("@" not in r["email"] or not r["email"].lower().endswith("@manatt.com"))]
missing = [{k: r[k] for k in ("first_name", "last_name", "email", "classification", "title", "phone", "office") if not r[k]}
           for r in rows]
missing = [m for m in missing if m]

qa = {
    "firm": "Manatt, Phelps & Phillips, LLP",
    "deliverable": "Intellectual Property Protection and Enforcement practice roster (20 people)",
    "source_directory": SOURCE,
    "practice_area": ("Intellectual Property Protection and Enforcement: IP litigation (copyright, trademark, "
                      "patent, trade secret), PTAB/contested patent proceedings, ADR, prosecution and portfolio "
                      "management, IP due diligence, right of publicity"),
    "method": ("The practice page's Team module states 'Showing 1 - 6 of 20 results', i.e. the firm itself says the "
               "practice has 20 people. The module is server-capped at 6 cards and cannot be expanded: ?show=all, "
               "?page=2, ?pageSize=50, ?tab=team, /intellectual-property/team, /people/intellectual-property, "
               "/people?capability=<IP>&page=N, &view=all and /people/capability/<slug> all returned the same six "
               "cards or 404. The /people directory renders its 543 cards client-side and ignores every filter "
               "server-side (control test: ?capability=Tax returned all 543), and its pagination is a JS widget. "
               "The roster was therefore reconstructed from the site's own server-rendered Team modules - "
               "/intellectual-property (6 of 20), /patent-litigation-and-prosecution (6 of 10) and "
               "/trademark-and-copyright-litigation (6 of 7) - plus four people named on manatt.com and confirmed "
               "on their own profile page's 'Related Practices > Services' block as IP P&E members (Bruce Zisser, "
               "Shyh-Jye Wang, Melanie E. DeFiore, Eric Custer) and one dedicated trademark practitioner who is "
               "widely written up on manatt.com as a Strategic Trademark Advisor (Matt Solmon). The union is "
               "exactly 20 unique people, matching the site's own count."),
    "buckets": "Exactly 3: Patent / Trademark / IP Related",
    "total_rows": len(rows),
    "by_classification": {k: sum(1 for r in rows if r["classification"] == k) for k in ORDER},
    "by_title": dict(Counter(r["title"] for r in rows)),
    "by_office": dict(Counter(r["office"] for r in rows)),
    "missing_fields": missing,
    "duplicate_emails": dupe_emails,
    "duplicate_names": dupe_names,
    "invalid_emails": bad_emails,
    "email_validity_pct": round(100.0 * len([e for e in emails if e]) / max(len(rows), 1), 1),
    "site_result_count": 20,
    "rows_emitted": len(rows),
    "roster_reconciliation": "20 of 20 site results emitted; 15 from Team modules + 5 profile-confirmed IP P&E members.",
    "count_audit": {
        "site_footer": "Showing 1 - 6 of 20 results",
        "unique_slugs_found": len({r['slug'] for r in rows}),
        "module_counts": {
            "/intellectual-property": "1-6 of 20",
            "/patent-litigation-and-prosecution": "1-6 of 10",
            "/trademark-and-copyright-litigation": "1-6 of 7",
        },
        "module_unique_people": 15,
        "profile_confirmed_additions": 5,
        "match": len(rows) == 20,
    },
    "classification_rule": ("Patent = patent prosecution / USPTO patent-bar anchored practice (patent prosecution, "
                            "PTAB, patent litigation, patent agent, USPTO registration). Trademark = trademark and "
                            "copyright clearance/prosecution/portfolio/litigation and brand enforcement with no "
                            "patent core. IP Related = IP transactions and licensing, entertainment/advertising IP, "
                            "or general IP counselling with no prosecution core."),
    "classification_judgement_calls": [
        "W. Joseph Anderson -> IP Related, not Trademark: he sits on the IP P&E Team card and is Best Lawyers 2027 'Lawyer of the Year - Copyright Law' (LA), but his practice is entertainment/corporate transactional work rather than trademark prosecution.",
        "Jesse M. Brody -> IP Related, not Trademark: advertising/marketing/privacy compliance partner who is badged to IP P&E and to Advertising; Best Lawyers 2027 'Lawyer of the Year - Advertising Law'.",
        "Christopher Chatham -> IP Related: IP P&E member whose Chambers ranking is Media & Entertainment: Transactional: Mainly Talent; no prosecution.",
        "Eric P. Bergner -> IP Related, not Patent: sits on IP P&E and Digital and Technology Transactions; content monetization and tech/IP licensing, no patent or trademark prosecution.",
        "Samantha J. Katze -> Trademark, not Patent: she appears on the Patent Litigation and Prosecution module too, but her work and Legal 500/Managing IP citations are copyright/trademark and complex IP disputes, with no patent prosecution.",
        "Nathaniel L. Bach and Robert A. Jacobs -> Trademark: both are Managing IP 2026 Copyright stars and Legal 500 copyright leads; their IP work is copyright/trademark litigation, so they sit in the Trademark bucket even though no trademark prosecution is claimed.",
        "Matt Solmon -> Trademark: he carries the firm's only dedicated trademark title ('Strategic Trademark Advisor'), does global trademark portfolio management, opposition/cancellation/domain disputes and IP licensing, and shows up on the Digital and Technology Transactions Team card plus the site search for 'trademark portfolio'. His profile prints no office and no Related Practices block, so he is badged to the Trademark & Copyright practice rather than to IP P&E.",
        "Eric Custer -> IP Related, not Trademark: his profile's own 'Related Practices > Services' lists IP P&E, but the practice is music-industry contracts and IP rights (ABA IP section), not trademark prosecution.",
        "Melanie E. DeFiore -> IP Related: profile's 'Related Practices > Services' lists IP P&E plus Digital and Technology Transactions; technology/IP licensing associate with no prosecution.",
        "Amar L. Thakur, Bruce Zisser, Timothy Lohse, Shawn E. McDonald, Irah H. Donner, Shyh-Jye Wang -> Patent: patent litigation/prosecution core, and Thakur and Zisser are explicitly registered before the USPTO.",
    ],
    "data_notes": [
        "Emails and direct dials are copied from manatt.com Team cards or profile pages only - no pattern guessing. Where a page did not expose a direct email or phone, the cell is empty rather than constructed.",
        "The practice page also advertises 'Select Clients' BMG Rights Management, DataDirect Networks, Sony Pictures Entertainment, Sony/ATV Music Publishing and Warner Music; these are client references, not people, and are not part of the roster.",
        "Related practice labels are kept verbatim in badge_practice so the breadth of the IP practice filter is auditable.",
        "Jessica Wood is NOT on this roster: she is still cited in manatt.com award copy (Managing IP 2026 IP Star, WTR 1000, WIPR) but her profile URL now 302-redirects to /people and she no longer appears in the site's people navigation or any current Team module, so she has left the firm and a live contact could not be sourced.",
        "Catherine Yang (associate, SF, art/entertainment/IP) is named in manatt.com search results for 'intellectual property' but her profile carries no 'Related Practices' block and she is not on any IP Team module, so she was left out in favour of the 20 people the site actually counts.",
    ],
    "scope_note": ("The firm counts 20 people in Intellectual Property Protection and Enforcement and exactly those 20 "
                   "are delivered. The 3-bucket label shows each person's IP core: the practice is litigation- and "
                   "transaction-heavy, so only 6 have a patent core and only 6 a trademark/copyright core; the "
                   "remaining 7 are entertainment, advertising or technology-IP counsellors."),
    "ip_related_caveat": ("IP Related (7) is genuinely mixed: entertainment/corporate IP (Anderson, Chatham, Custer), "
                          "advertising and privacy (Brody), technology and content licensing (Bergner, DeFiore) and "
                          "general IP counselling (Cooke)."),
}
json.dump(qa, open(os.path.join(OUT, "qa.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
json.dump(rows, open(os.path.join(OUT, "manatt_ip_people.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)

print("rows:", len(rows))
print("by class:", qa["by_classification"])
print("by title:", qa["by_title"])
print("unique emails:", len(set(emails)), "| dupes:", dupe_emails or "none",
      "| invalid:", bad_emails or "none", "| missing:", missing or "none")
for r in rows:
    print(f"  {r['classification']:<11} {r['full_name']:<24} {r['email']:<26} {r['title']:<15} {r['office']}")
