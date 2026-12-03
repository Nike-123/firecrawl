import csv
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PEOPLE = ROOT / "deliverables" / "troutman_ip_people.csv"
JSON_OUT = ROOT / "deliverables" / "troutman_ip_people.json"
QA_OUT = ROOT / "deliverables" / "troutman_ip_qa.json"

COMPOUND_LAST = {
    "Heather Morehouse Ettinger": "Morehouse Ettinger",
    "Puja Patel Lea": "Patel Lea",
    "Danielle Lee Olive": "Lee Olive",
    "Ana E. Spone Callif": "Spone Callif",
    "Nathalie Vega Orlandini": "Vega Orlandini",
}
NAME_OVERRIDES = {
    "A. Tucker Davison": ("Tucker", "Davison"),
    "L. Andrew Tseng": ("Andrew", "Tseng"),
    "Lou Lou Yan": ("Lou", "Yan"),
}


def clean_name(display):
    if display in NAME_OVERRIDES:
        return NAME_OVERRIDES[display]
    s = re.sub(r'"[^"]*"', '', display)
    s = re.sub(r'\s*,\s*(Ph\.D\.|J\.D\.|Esq\.?|III|IV|V|Jr\.?|Sr\.?)\s*$', '', s, flags=re.I)
    s = re.sub(r'\s+(Ph\.D\.|J\.D\.|Esq\.?)\s*$', '', s, flags=re.I)
    s = re.sub(r'\s+', ' ', s).strip(' ,')
    if s in COMPOUND_LAST:
        return s.split()[0], COMPOUND_LAST[s]
    tokens = s.split()
    if not tokens:
        return "", ""
    if len(tokens) > 1 and re.fullmatch(r"[A-Z]\.?", tokens[0]):
        tokens = tokens[1:]
    return tokens[0], tokens[-1]


def main():
    listing = json.loads((ROOT / "troutman" / "listing.json").read_text())
    assert len(listing) == 170, len(listing)
    assert all(x["title"] and len(x["title"]) < 80 and "<a" not in x["title"] and not re.search(r"\d{3}[-.]", x["title"]) for x in listing), [x["title"] for x in listing]
    assert len({x["profileUrl"] for x in listing}) == 170
    assert len({x["email"].lower() for x in listing}) == 170

    records = []
    evidence = []
    for x in listing:
        first, last = clean_name(x["displayName"])
        email = x["email"].lower()
        assert first and last and re.fullmatch(r"[^@\s]+@troutman\.com", email), (x, first, last)
        records.append({"first_name": first, "last_name": last, "email": email})
        evidence.append({
            "displayName": x["displayName"],
            "first_name": first,
            "last_name": last,
            "email": email,
            "title": x["title"],
            "office": x["office"],
            "profileUrl": x["profileUrl"],
        })

    assert len({(r["first_name"], r["last_name"], r["email"]) for r in records}) == 170
    with PEOPLE.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["first_name", "last_name", "email"])
        w.writeheader()
        w.writerows(records)
    JSON_OUT.write_text(json.dumps(records, indent=2, ensure_ascii=False) + "\n")
    qa = {
        "source": "https://www.troutman.com/our-people/?_bio_practice=intellectual-property",
        "totalPeople": 170,
        "uniqueEmails": 170,
        "uniqueProfileUrls": 170,
        "pagination": {"initialVisible": 24, "reportedRemaining": 146, "loadMoreClicks": 7, "batchSizes": [24, 48, 72, 96, 120, 144, 168, 170]},
        "deliverableFields": ["first_name", "last_name", "email"],
        "nameRule": "First and last name only; middle names, middle initials, credentials, and suffixes omitted. Compound surnames preserved.",
        "titleCounts": dict(sorted(Counter(x["title"] for x in listing).items())),
        "records": evidence,
        "validation": "TROUTMAN_FINAL_VALIDATION_OK",
    }
    QA_OUT.write_text(json.dumps(qa, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({"people": len(records), "uniqueEmails": len({r['email'] for r in records}), "titles": len(qa['titleCounts'])}, indent=2))


if __name__ == "__main__":
    main()
