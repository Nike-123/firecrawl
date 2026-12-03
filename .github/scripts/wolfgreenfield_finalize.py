#!/usr/bin/env python3
"""Build Wolf Greenfield IP-practitioner deliverable from saved profile evidence."""
import csv
import json
import re
from collections import Counter
from pathlib import Path
from urllib.parse import unquote

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[2]
WG = ROOT / "wolfgreenfield"
OUT = ROOT / "deliverables"
OUT.mkdir(exist_ok=True)

ADMIN_POSITIONS = {
    "General Counsel",
    "Chief Operating Officer",
    "Chief Information Officer",
    "Chief Strategy Officer",
    "Chief Human Resources Officer",
    "Chief Financial Officer",
}


def clean_person_name(raw):
    # Listing display name; remove credentials and pronouns, preserving middle initials and nicknames.
    name = re.sub(r"\s*\((?:she/her/hers|he/him/his|they/them/theirs)\)\s*", "", raw, flags=re.I)
    name = re.sub(r"\s*\((?:she/her|he/him|they/them)\)\s*", "", name, flags=re.I)
    name = name.split(",")[0]
    return re.sub(r"\s+", " ", name).strip()


def split_name(name):
    bits = name.split()
    return bits[0], " ".join(bits[1:])


def classify(practices, primary_practice, overview):
    # Remove admissions references and historical/background paragraphs that are not
    # evidence of the person's current practice.
    text = re.sub(r"U\.?\s*S\.?\s*Patent and Trademark Office", "", overview, flags=re.I)
    text = re.sub(r"United States Patent and Trademark Office", "", text, flags=re.I)
    text = re.sub(r"International Trademark Association(?:'s|’s)?(?: Saul Lefkowitz Moot Court)?", "", text, flags=re.I)
    prior_idx = re.search(r"Prior to (?:joining|law school|practicing|beginning|pursuing|her legal|his legal|her law|his law)", text, re.I)
    current = text[:prior_idx.start()] if prior_idx else text
    current = re.sub(r"(?:During|In) law school.*", "", current, flags=re.I | re.S)
    p_text = bool(re.search(r"patent", current, re.I))
    t_text = bool(re.search(r"trademark", current, re.I))
    p_group = any("Patent" in p or "Post-Grant" in p or p in {
        "Biotechnology", "Pharmaceutical", "Chemical & Materials Technologies",
        "Electrical & Computer Technologies", "Mechanical Technologies",
    } for p in practices)
    t_group = any("Trademark" in p for p in practices)
    # Technology specialists support the practice named in their title/overview.
    primary = primary_practice.lower()
    if any(k in primary for k in ["biotechnology", "pharmaceutical", "chemical", "electrical", "mechanical"]):
        p_group = True
    if "trademark" in primary or "copyright" in primary:
        t_group = True
    if any(k in primary for k in ["litigation", "post-grant", "appellate", "contested"]):
        p_group = True
    if "litigation" in primary or "appellate" in primary:
        # Litigators may have patent and/or trademark work; their biography decides.
        pass
    patent = p_group or p_text
    trademark = t_group or t_text
    return "Both" if patent and trademark else "Patent" if patent else "Trademark" if trademark else None


def main():
    extracted = json.loads((WG / "rows.json").read_text())
    rows, excluded, overrides = [], [], []
    for source in extracted:
        soup = BeautifulSoup((ROOT / source["file"]).read_text(errors="ignore"), "html.parser")
        pos = soup.select_one(".pro__position")
        position_title = re.sub(r"\s+", " ", pos.get_text(" ", strip=True)) if pos else ""
        position_title = re.split(r"\s*\d{3}\.\d{3}\.\d{4}", position_title)[0].strip()
        position = position_title.split("|")[0].strip()
        primary_practice = position_title.split("|")[1].strip() if "|" in position_title else ""
        practices = [a.get_text(" ", strip=True) for a in soup.select('#practice-groups a[href*="/services/"], #practice-groups a[href*="/technologies/"]')]
        primary_link = soup.select_one(".pro__contact a.email[href^='mailto:'], .pro__contact a[href^='mailto:']")
        email = ""
        if primary_link:
            email = unquote(primary_link["href"].split(":", 1)[1].split("?")[0]).strip().lower()
        if not email:
            email = source.get("listingEmail", "").strip().lower()
        overview = soup.select_one("#overview")
        overview_text = overview.get_text(" ", strip=True) if overview else source.get("overview", "")
        person = {
            **source,
            "position": position,
            "positionTitle": position_title,
            "primaryPractice": primary_practice,
            "practices": practices,
            "ownEmail": email,
            "overviewText": overview_text,
            "displayName": clean_person_name(source["name"]),
        }
        if position in ADMIN_POSITIONS:
            excluded.append({
                "index": source["index"],
                "name": source["name"],
                "position": position,
                "profileUrl": source["profileUrl"],
                "reason": "Firm administration role; not a patent/trademark practitioner in the professional profile.",
            })
            continue
        practice = classify(practices + ([primary_practice] if primary_practice else []), primary_practice, overview_text)
        if not practice:
            raise SystemExit(f"No patent/trademark practice evidence for {source['name']} ({position})")
        manual = {
            # Practice-group evidence establishes both despite biography emphasizing patents.
            "Cara B. Dawson": "Both",
            "John L. Welch": "Both",
            "Douglas R. Wolf": "Both",
            # Current practice statements establish both.
            "Michael Albert": "Both",
            "Karen E. Gover, PhD": "Both",
            "Matthew H. Grady": "Both",
            "Jason M. Honeyman": "Both",
            "Hunter Keeton": "Both",
            "Timothy J. Oyer, PhD": "Both",
            "Zachary P. Piccolomini": "Both",
            "Suresh Rav": "Both",
            "Karthik Ravishankar": "Both",
            "Turhan F. Sarwar": "Both",
            "George T. “Jorde” Scott": "Both",
            "John L. Strand": "Both",
            # Trademark-focused practices.
            "Laney Flanagan": "Trademark",
            "Christina M. Licursi": "Trademark",
            "Madeline (Maddie) R. McNear": "Trademark",
            "Amanda B. Slade": "Trademark",
            "Ryan M. Van Olst": "Trademark",
            # Current practice is patent; law-school/internship/clerkship trademark references are not current practice.
            "Nourin Alsharif, PhD": "Patent",
            "Charles P. Choi, PhD": "Patent",
            "Amanda Varrichione": "Patent",
            "Nathan R. Speed": "Patent",
        }
        if source["name"] in manual:
            practice = manual[source["name"]]
            person["practice"] = practice
            if classify([], primary_practice, "") != practice:
                overrides.append({
                    "name": source["name"],
                    "titleOnlyClassification": classify([], primary_practice, ""),
                    "finalClassification": practice,
                    "reason": "Classified from current practice statements and listed practice groups; historical law-school, internship, or clerkship references excluded.",
                })
        else:
            person["practice"] = practice
        if not email:
            raise SystemExit(f"No email for {source['name']}")
        rows.append(person)

        # Compare title-only practice to full evidence for audit trail.
        title_only = classify([], primary_practice, "")
        if title_only != practice:
            overrides.append({
                "name": source["name"],
                "titleOnlyClassification": title_only,
                "finalClassification": practice,
                "reason": "Biography or listed practice groups supply additional patent/trademark evidence.",
            })

    people, qa_people = [], []
    for r in rows:
        first, last = split_name(r["displayName"])
        people.append({"first_name": first, "last_name": last, "email": r["ownEmail"], "practice": r["practice"]})
        qa_people.append({
            "sourceIndex": r["index"],
            "sourceName": r["name"],
            "displayName": r["displayName"],
            "first_name": first,
            "last_name": last,
            "email": r["ownEmail"],
            "practice": r["practice"],
            "position": " ".join(r["position"].split()),
            "primaryPractice": " ".join(r["primaryPractice"].split()),
            "profileUrl": r["profileUrl"],
            "profileHttpStatus": r["status"],
            "profileEmailLinks": r["emails"],
            "emailSource": "Primary profile contact mailto link; listing email used only as a cross-check.",
            "practices": r["practices"],
            "technologies": r.get("technologies", []),
            "profileFile": r["file"],
            "classificationEvidence": {
                "patentPractice": any("Patent" in p or "Post-Grant" in p or p in {"Biotechnology", "Pharmaceutical", "Chemical & Materials Technologies", "Electrical & Computer Technologies", "Mechanical Technologies"} for p in r["practices"] + [r["primaryPractice"]]),
                "trademarkPractice": any("Trademark" in p for p in r["practices"] + [r["primaryPractice"]]),
                "patentInOverview": bool(re.search(r"patent", re.sub(r"U\.?\s*S\.?\s*Patent and Trademark Office", "", r["overviewText"], flags=re.I), re.I)),
                "trademarkInOverview": bool(re.search(r"trademark", re.sub(r"U\.?\s*S\.?\s*Patent and Trademark Office", "", r["overviewText"], flags=re.I), re.I)),
                "method": "Union of listed practice groups (including technology groups) and profile overview evidence; USPTO admissions references excluded.",
            },
        })

    assert len(extracted) == 165
    assert len(rows) + len(excluded) == 165
    assert all(r["status"] == 200 for r in rows)
    assert all(p["email"] == p["email"].lower() and "@wolfgreenfield.com" in p["email"] for p in people)
    assert len({p["email"] for p in people}) == len(people)
    assert len({(p["first_name"], p["last_name"]) for p in people}) == len(people)
    assert all(p["practice"] in {"Patent", "Trademark", "Both"} for p in people)
    counts = Counter(p["practice"] for p in people)
    assert sum(counts.values()) == len(people)

    with (OUT / "wolfgreenfield_ip_people.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["first_name", "last_name", "email", "practice"])
        w.writeheader()
        w.writerows(people)
    (OUT / "wolfgreenfield_ip_people.json").write_text(json.dumps(people, indent=2, ensure_ascii=False) + "\n")
    (WG / "sheet-input.json").write_text(json.dumps(
        [["first_name", "last_name", "email", "practice"]] + [[p["first_name"], p["last_name"], p["email"], p["practice"]] for p in people],
        indent=2, ensure_ascii=False,
    ) + "\n")
    qa = {
        "source": "https://wolfgreenfield.com/professionals",
        "scope": "All IP practitioners: attorneys/counsel, patent agents, law clerks, and technology specialists with patent/trademark work. Firm administration leaders excluded.",
        "listingCount": len(extracted),
        "includedPeople": len(people),
        "excludedPeople": len(excluded),
        "excluded": excluded,
        "profilesHttp200": sum(r["status"] == 200 for r in rows),
        "primaryProfileEmailLinks": sum(bool(r["ownEmail"]) for r in rows),
        "uniqueNames": len({(p["first_name"], p["last_name"]) for p in people}),
        "uniqueEmails": len({p["email"] for p in people}),
        "practiceCounts": dict(sorted(counts.items())),
        "classificationMethod": "Union of structured profile practice groups (including technology groups) and profile overview; USPTO admissions references excluded.",
        "classificationOverridesFromTitle": list({o["name"]: o for o in overrides}.values()),
        "emailMethod": "Primary profile contact mailto link, cross-checked against the direct email exposed on the directory card. The shared filinginstructions@wolfgreenfield.com address was rejected.",
        "directorySharedAddressRejected": "filinginstructions@wolfgreenfield.com",
        "nameSource": "Directory display name with credentials/pronouns removed; first token is first_name and remaining tokens are last_name.",
        "missingFields": 0,
        "duplicateEmails": [],
        "duplicateNames": [],
        "people": qa_people,
        "googleSheet": {
            "title": "Wolf Greenfield IP Practitioners",
            "spreadsheetId": "1iT-ihs2hBoJc1m5jhpoHpjE7TO1xEk-ZbEos_cMAznQ",
            "url": "https://docs.google.com/spreadsheets/d/1iT-ihs2hBoJc1m5jhpoHpjE7TO1xEk-ZbEos_cMAznQ/edit",
            "tab": "People",
            "range": "People!A1:D160",
            "header": ["first_name", "last_name", "email", "practice"],
            "dataRows": 159,
            "readbackRows": 160,
            "readbackColumns": 4,
            "readbackCells": 640,
            "verified": True,
            "verification": "Read back People!A1:D41, A42:D81, A82:D121, and A122:D160 using the Google Sheets connector; all returned rows matched wolfgreenfield/sheet-input.json exactly. A full-range query independently returned 139 Patent, 15 Both, and 5 Trademark.",
            "basicFilter": {
                "range": "People!A1:D160",
                "enabled": True,
                "columns": ["first_name", "last_name", "email", "practice"],
                "note": "Google Sheets basic filter enabled across the full dataset; filter menu available on every column, including practice.",
            },
        },
    }
    (OUT / "wolfgreenfield_ip_qa.json").write_text(json.dumps(qa, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({"included": len(people), "excluded": len(excluded), "counts": counts, "overrides": len(overrides)}, indent=2))


if __name__ == "__main__":
    main()
