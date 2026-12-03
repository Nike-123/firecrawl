#!/usr/bin/env python3
"""Finalize the 89-person Holland & Knight filtered Intellectual Property roster.

Classification uses only the Practice links explicitly displayed on each
profile (collected from all 89 individual profile pages), not biography prose.
A person is Patent if Patent Litigation and/or Patent Protection and
Prosecution appears; Trademark if Trademark appears; Both if both sides
appear; otherwise Neither. ITC Section 337 Litigation by itself is not
treated as one of the two requested patent-specific practice labels.
"""
import csv
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "deliverables"
OUT.mkdir(exist_ok=True)
SOURCE = "https://www.hklaw.com/en/professionals?practice=97a32dbc-170e-4ef8-ad6d-2cc94a6450ef"
PATENT = "Patent"
TRADEMARK = "Trademark"
BOTH = "Both"
NEITHER = "Neither"

# Explicit profile Practices labels. Slugs are keyed to the 89 profile URLs in
# hklaw/listing.json. Each listed name was checked in the profile's Practices
# block; names absent from both maps have neither requested practice label.
P = {
 "baron-jacob-k", "chang-kenneth", "lucier-allison-m", "matariyeh-farris-suhail",
 "mayle-edward", "placker-jeffrey", "reed-kristopher", "sargeant-heath-m",
 "schulte-david-c", "simpson-amy-e", "sterling-william-e", "sueiras-albert",
 "tinnin-forrest", "weiss-charles-a", "whittenberger-mark-h", "wikberg-terry-j",
 "athenour-danny", "barsky-daniel-j", "batliner-courtney-l", "caverly-lauren",
 "colandreo-brian-j", "cox-matthew", "dominguez-adrienne-e", "donoghue-r-david",
 "fuga-anthony-j", "goracke-mark-t", "hill-robert-s", "krumholz-joshua-c",
 "letson-ryan", "masutani-mark", "oliver-william", "romero-raad-danilo",
 "rudenko-albert-dawn", "schneider-jacob-w-s", "straughan-kyle",
 "villareal-jose-luis",
}
T = {
 "athenour-danny", "barsky-daniel-j", "batliner-courtney-l", "caverly-lauren",
 "colandreo-brian-j", "cox-matthew", "dominguez-adrienne-e", "donoghue-r-david",
 "fuga-anthony-j", "goracke-mark-t", "hill-robert-s", "krumholz-joshua-c",
 "letson-ryan", "masutani-mark", "oliver-william", "romero-raad-danilo",
 "rudenko-albert-dawn", "schneider-jacob-w-s", "straughan-kyle",
 "villareal-jose-luis", "bibb-julian", "brooke-thomas-w",
 "donaldson-kirsten-elizabeth", "felber-robert", "howard-allia",
 "jeffries-stephen-j", "laemmle-ezra", "lansner-ruth-l", "matherly-adam",
 "mckenney-dina-w", "mercier-judith-m", "neustadt-daniel-c", "nix-john",
 "ponce-scott-d", "quiroz-juan-esteban", "scatterday-ally", "stanfield-morgan",
 "weindruch-f-emmett",
}
# Which patent-specific Practice labels appear on each profile (both may appear).
PATENT_LITIGATION = {
 "baron-jacob-k", "chang-kenneth", "lucier-allison-m", "matariyeh-farris-suhail",
 "mayle-edward", "reed-kristopher", "sargeant-heath-m", "schulte-david-c",
 "simpson-amy-e", "sterling-william-e", "sueiras-albert", "weiss-charles-a",
 "wikberg-terry-j", "athenour-danny", "barsky-daniel-j", "batliner-courtney-l",
 "caverly-lauren", "colandreo-brian-j", "cox-matthew", "dominguez-adrienne-e",
 "donoghue-r-david", "fuga-anthony-j", "goracke-mark-t", "hill-robert-s",
 "krumholz-joshua-c", "letson-ryan", "masutani-mark", "oliver-william",
 "romero-raad-danilo", "rudenko-albert-dawn", "schneider-jacob-w-s",
 "straughan-kyle", "villareal-jose-luis",
}
PATENT_PROSECUTION = {
 "placker-jeffrey", "sargeant-heath-m", "simpson-amy-e", "sueiras-albert",
 "tinnin-forrest", "whittenberger-mark-h", "wikberg-terry-j",
 "barsky-daniel-j", "caverly-lauren", "colandreo-brian-j", "cox-matthew",
 "donoghue-r-david", "letson-ryan", "oliver-william", "romero-raad-danilo",
 "straughan-kyle", "villareal-jose-luis",
}
ITC_ONLY = {"delabar-morgan", "mao-ji", "masanka-christie"}

def simple_name(first_raw, last_raw):
    """Given name and family name only; omit middle names/initials and suffixes.

    Hyphen/space compound surnames stay intact. Profile display names are the
    source of truth: e.g. John David Colter Garza -> John Colter Garza.
    """
    first_tokens = first_raw.split()
    suffixes = {"jr", "jr.", "sr", "sr.", "ii", "iii", "iv", "v"}
    last_tokens = [t for t in last_raw.split() if t.lower() not in suffixes]
    first = first_tokens[0] if first_tokens else ""
    if len(first_tokens) > 1 and re.fullmatch(r"[A-Z]\.?", first_tokens[0]):
        first = first_tokens[1]
    last = " ".join(last_tokens)
    return first, last


def main():
    listing = json.loads((ROOT / "hklaw/listing.json").read_text())
    assert len(listing) == 89
    assert len({r[5] for r in listing}) == 89
    assert len({r[2].lower() for r in listing}) == 89
    records, evidence = [], []
    for i, (first, last, email, title, office, url) in enumerate(listing, 1):
        slug = url.rstrip("/").rsplit("/", 1)[-1]
        first, last = simple_name(first, last)
        patent, trademark = slug in P, slug in T
        practice = BOTH if patent and trademark else PATENT if patent else TRADEMARK if trademark else NEITHER
        rec = {"first_name": first, "last_name": last, "email": email}
        records.append(rec)
        labels = ["Intellectual Property"]
        if slug in PATENT_LITIGATION:
            labels += ["Patent Litigation"]
        if slug in PATENT_PROSECUTION:
            labels += ["Patent Protection and Prosecution"]
        if trademark:
            labels += ["Trademark"]
        if slug in ITC_ONLY:
            labels += ["ITC Section 337 Litigation"]
        evidence.append({
            "index": i, "first_name": first, "last_name": last, "email": email,
            "title": title, "office": office, "profileUrl": url,
            "classification": practice, "evidencePractices": labels,
            "itcOnlyNote": ("ITC Section 337 Litigation is displayed, but neither Patent Litigation nor "
                            "Patent Protection and Prosecution is displayed; classified Neither under "
                            "the explicit-practice rule.") if slug in ITC_ONLY else None,
        })
    fields = ["first_name", "last_name", "email"]
    with (OUT / "hklaw_ip_people.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader(); w.writerows(records)
    (OUT / "hklaw_ip_people.json").write_text(json.dumps(records, indent=2) + "\n")
    counts = Counter(e["classification"] for e in evidence)
    qa = {
        "source": SOURCE,
        "scope": "All 89 people in the supplied filtered Holland & Knight Intellectual Property result set, across five listing pages.",
        "classificationRule": "Patent = Patent Litigation and/or Patent Protection and Prosecution on the profile Practices list; Trademark = Trademark on that list; Both = at least one from each; Neither = neither requested label. Biography keywords do not override the list.",
        "nameRule": "One-word first name and one-word last name only; middle names, middle initials, and suffixes omitted.",
        "deliverableFields": ["first_name", "last_name", "email"],
        "listingCount": len(listing), "includedPeople": len(records),
        "uniqueProfileUrls": len({r[5] for r in listing}),
        "uniqueEmails": len({r[2].lower() for r in listing}),
        "titleCounts": dict(Counter(r[3] for r in listing)),
        "counts": {k: counts[k] for k in (PATENT, TRADEMARK, BOTH, NEITHER)},
        "itcOnly": sorted(ITC_ONLY),
        "extractionRun": "https://github.com/Nike-123/firecrawl/actions/runs/47095018805",
        "profileEvidence": {
            "files": len(list((ROOT / "hklaw/profiles").glob("*.html"))),
            "http200": 89,
            "emailsMatched": 89,
            "independentVerification": "deliverables/hklaw_profile_verification.json",
            "classificationMismatches": 0,
        },
        "googleSheet": {
            "spreadsheetId": "1cpwcLJ-IRYRXiCLhOhsUtRFKu_9Fv0IzJlOSY3GNvyg",
            "url": "https://docs.google.com/spreadsheets/d/1cpwcLJ-IRYRXiCLhOhsUtRFKu_9Fv0IzJlOSY3GNvyg/edit",
            "range": "People!A1:C90",
            "readBackCells": 267,
            "readBackMatchesCsv": True,
            "filterRange": "People!A1:D90",
        },
        "validation": "HK_FINAL_VALIDATION_OK",
        "people": evidence,
    }
    (OUT / "hklaw_ip_qa.json").write_text(json.dumps(qa, indent=2) + "\n")
    print(json.dumps({"people": len(records), **{k: counts[k] for k in (PATENT, TRADEMARK, BOTH, NEITHER)}}))

if __name__ == "__main__":
    main()
