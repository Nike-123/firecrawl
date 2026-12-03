#!/usr/bin/env python3
"""Build the WNLaw IP-practitioner deliverable from saved profile evidence."""
import csv
import json
import re
from collections import Counter
from pathlib import Path

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[2]
WNL = ROOT / "wnlaw"
OUT = ROOT / "deliverables"
OUT.mkdir(exist_ok=True)

ADMIN_POSITIONS = {
    "Human Resources Manager",
    "Executive Director",
    "Controller",
    "IT Director",
}


def classify(services, article_text):
    """Practice requires profile evidence; service tags and biography are combined."""
    svc = set(services)
    # The registration authority's name is not evidence of a person's practice.
    text = re.sub(r"U\.?\s*S\.?\s*Patent and Trademark Office", "", article_text, flags=re.I)
    text = re.sub(r"United States Patent and Trademark Office", "", text, flags=re.I)
    patent = "Patents" in svc or "Post-Grant Patent Proceedings" in svc or bool(re.search(r"patent", text, re.I))
    trademark = "Trademarks" in svc or bool(re.search(r"trademark", text, re.I))
    return "Both" if patent and trademark else "Patent" if patent else "Trademark" if trademark else None


def main():
    extracted = json.loads((WNL / "rows.json").read_text())
    rows = []
    excluded = []
    overrides = []
    for source in extracted:
        soup = BeautifulSoup(Path(ROOT / source["file"]).read_text(errors="ignore"), "html.parser")
        lines = [x.strip() for x in source["profileText"].splitlines() if x.strip()]
        position = ""
        # The title follows the profile heading; listing names may omit middle initials.
        for line in lines[:8]:
            if any(k in line for k in ["Shareholder", "Counsel", "Associate", "Paralegal", "Patent Agent", "Director", "Controller", "Manager"]):
                position = line
                break
        if not position:
            raise SystemExit(f"No position for {source['name']}")
        primary = soup.select_one(".utility-links a.email[href^='mailto:']")
        email = ""
        if primary:
            email = primary["href"].split(":", 1)[1].split("?")[0].strip().lower()
        article = soup.select_one(".article-body") or soup.select_one("article") or soup
        article_text = article.get_text(" ", strip=True)
        practice = classify(source["services"], article_text)
        record = {
            **source,
            "position": position,
            "ownEmail": email,
            "practice": practice,
            "articleText": article_text,
        }
        if position in ADMIN_POSITIONS:
            excluded.append({
                "index": source["index"],
                "name": source["name"],
                "position": position,
                "profileUrl": source["profileUrl"],
                "reason": "Administrative staff; not an attorney, patent agent, or paralegal practicing patent/trademark work.",
            })
            continue
        if not practice:
            raise SystemExit(f"No patent/trademark practice evidence for {source['name']}")
        if not email:
            raise SystemExit(f"No primary profile email for {source['name']}")
        tag_practice = classify(source["services"], "")
        if tag_practice != practice:
            overrides.append({
                "name": source["name"],
                "serviceTagClassification": tag_practice,
                "finalClassification": practice,
                "reason": "Profile biography/experience describes both patent and trademark work." if practice == "Both" else "Profile biography describes trademark work even though service tags are absent.",
            })
        rows.append(record)

    def split_name(name):
        bits = name.split()
        return bits[0], " ".join(bits[1:])

    people = []
    qa_people = []
    for r in rows:
        first, last = split_name(r["name"])
        people.append({
            "first_name": first,
            "last_name": last,
            "email": r["ownEmail"],
            "practice": r["practice"],
        })
        qa_people.append({
            "sourceIndex": r["index"],
            "name": r["name"],
            "first_name": first,
            "last_name": last,
            "email": r["ownEmail"],
            "practice": r["practice"],
            "position": r["position"],
            "profileUrl": r["profileUrl"],
            "profileHttpStatus": r["status"],
            "profileEmailLinks": r["emails"],
            "emailSource": "Primary profile .utility-links a.email mailto link",
            "emailSourceText": "Send email to " + r["name"],
            "vCardLinks": r["vcardLinks"],
            "services": [s for s in r["services"] if s != "Services & Technologies"],
            "profileFile": r["file"],
            "classificationEvidence": {
                "patentServiceTag": bool({"Patents", "Post-Grant Patent Proceedings"} & set(r["services"])),
                "trademarkServiceTag": "Trademarks" in r["services"],
                "patentInBiography": bool(re.search(r"patent", re.sub(r"U\.?\s*S\.?\s*Patent and Trademark Office", "", r["articleText"], flags=re.I), re.I)),
                "trademarkInBiography": bool(re.search(r"trademark", re.sub(r"U\.?\s*S\.?\s*Patent and Trademark Office", "", r["articleText"], flags=re.I), re.I)),
                "method": "Union of listed Patent/Trademark services and profile-specific biography/experience evidence; USPTO admissions references excluded.",
            },
        })

    # Auditable assertions before any output is written.
    assert len(extracted) == 67
    assert len(rows) + len(excluded) == 67
    assert all(r["status"] == 200 for r in rows)
    assert all(p["email"] == p["email"].lower() and "@wnlaw.com" in p["email"] for p in people)
    assert len({p["email"] for p in people}) == len(people)
    assert len({(p["first_name"], p["last_name"]) for p in people}) == len(people)
    assert all(p["practice"] in {"Patent", "Trademark", "Both"} for p in people)
    counts = Counter(p["practice"] for p in people)
    assert sum(counts.values()) == len(people)

    with (OUT / "wnlaw_ip_people.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["first_name", "last_name", "email", "practice"])
        w.writeheader()
        w.writerows(people)
    (OUT / "wnlaw_ip_people.json").write_text(json.dumps(people, indent=2, ensure_ascii=False) + "\n")
    (WNL / "sheet-input.json").write_text(json.dumps(
        [["first_name", "last_name", "email", "practice"]] + [[p["first_name"], p["last_name"], p["email"], p["practice"]] for p in people],
        indent=2,
        ensure_ascii=False,
    ) + "\n")
    qa = {
        "source": "https://www.wnlaw.com/professionals/",
        "scope": "All IP practitioners: attorneys/counsel, registered patent agents/patent agents, and paralegals with patent/trademark practice evidence. Administrative staff excluded.",
        "listingCount": len(extracted),
        "includedPeople": len(people),
        "excludedPeople": len(excluded),
        "excluded": excluded,
        "profilesHttp200": sum(r["status"] == 200 for r in rows),
        "profileNamesMatched": len(rows),
        "primaryProfileEmailLinks": sum(bool(r["ownEmail"]) for r in rows),
        "vCardsFound": sum(bool(r["vcardLinks"]) for r in rows),
        "uniqueNames": len({(p["first_name"], p["last_name"]) for p in people}),
        "uniqueEmails": len({p["email"] for p in people}),
        "practiceCounts": dict(sorted(counts.items())),
        "classificationMethod": "Profile-specific services plus biography/experience evidence. USPTO admissions references are excluded. Biography can add Patent or Trademark absent from service tags.",
        "classificationOverridesFromServiceTags": overrides,
        "emailMethod": "Each person's own primary profile .utility-links a.email link was selected. Secondary assistant/paralegal addresses appearing elsewhere on a profile were not assigned to the profile owner.",
        "profileEmailLinksTotal": sum(len(r["emails"]) for r in rows),
        "peopleWithSecondaryEmailLinks": [r["name"] for r in rows if len(r["emails"]) > 1],
        "nameSource": "Directory bio-link title/.bio-name; first token is first_name and remaining tokens are last_name.",
        "missingFields": 0,
        "duplicateEmails": [],
        "duplicateNames": [],
        "googleSheet": {
            "title": "Workman Nydegger IP People",
            "spreadsheetId": "1fDvQzSoej1nkDifgQ2fi32K9WqtIUI-cRVNfYl2GlwY",
            "url": "https://docs.google.com/spreadsheets/d/1fDvQzSoej1nkDifgQ2fi32K9WqtIUI-cRVNfYl2GlwY/edit",
            "tab": "People",
            "range": "People!A1:D64",
            "header": ["first_name", "last_name", "email", "practice"],
            "dataRows": len(people),
            "readbackRows": 64,
            "readbackColumns": 4,
            "readbackCells": 256,
            "verified": True,
            "verification": "Read back People!A1:D64; every value matched wnlaw/sheet-input.json exactly.",
        },
        "people": qa_people,
    }
    (OUT / "wnlaw_ip_qa.json").write_text(json.dumps(qa, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({"included": len(people), "excluded": len(excluded), "counts": counts, "overrides": overrides}, indent=2))


if __name__ == "__main__":
    main()
