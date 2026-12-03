#!/usr/bin/env python3
"""Independent profile-HTML verification for the Holland & Knight deliverable.

Reads the browser-captured HTML for all 89 profile URLs, extracts only the
Practices block (div.bio-card__practices), and compares the explicit
Patent/Trademark labels and resulting classifications with the delivered CSV.
"""
import csv
import json
import re
from collections import Counter
from html import unescape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
H = ROOT / "hklaw"

def decode(s):
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]*>", "", s))).strip()

def practices(html):
    m = re.search(r'<div class="[^"]*\bbio-card__practices\b[^"]*">\s*<div class="bio-card__subtitle">Practices</div>(.*?)</div>', html, re.S)
    if not m:
        return []
    block = m.group(1)
    out, seen = [], set()
    for href, text in re.findall(r'<a\b[^>]*href="([^"]*\/en\/services\/practices\/[^"]*)"[^>]*>(.*?)</a>', block, re.S):
        name = decode(text)
        url = unescape(href)
        if name and url not in seen:
            seen.add(url)
            out.append({"name": name, "url": url})
    return out

def main():
    source = json.loads((H / "rows.json").read_text())
    delivered = list(csv.DictReader((ROOT / "deliverables/hklaw_ip_people.csv").open()))
    assert len(source) == len(delivered) == 89
    mismatches, output = [], []
    for src, out in zip(source, delivered):
        slug = src["profileUrl"].rstrip("/").rsplit("/", 1)[-1]
        file = ROOT / src["profileFile"]
        html = file.read_text()
        assert src["status"] == 200
        assert src["email"].lower() in [e.lower() for e in src["profileEmails"]]
        assert f"{out['first_name']} {out['last_name']}" == src["displayName"], (slug, out, src["displayName"])
        assert out["email"].lower() == src["email"].lower()
        pr = practices(html)
        names = {p["name"] for p in pr}
        patent = bool(names & {"Patent Litigation", "Patent Protection and Prosecution"})
        trademark = "Trademark" in names
        calc = "Both" if patent and trademark else "Patent" if patent else "Trademark" if trademark else "Neither"
        if calc != out["practice"]:
            mismatches.append({"slug": slug, "expected": calc, "delivered": out["practice"], "practices": sorted(names)})
        output.append({
            "index": src["index"], "name": src["displayName"], "email": src["email"],
            "profileUrl": src["profileUrl"], "httpStatus": src["status"],
            "profileEmailMatched": True, "practices": pr,
            "classification": calc, "deliveredClassification": out["practice"],
            "matches": calc == out["practice"], "profileFile": src["profileFile"],
        })
    report = {
        "source": "https://www.hklaw.com/en/professionals?practice=97a32dbc-170e-4ef8-ad6d-2cc94a6450ef",
        "profileHtmlFiles": len(list((H / "profiles").glob("*.html"))),
        "profilesChecked": len(output),
        "http200": sum(r["httpStatus"] == 200 for r in output),
        "emailsMatched": sum(r["profileEmailMatched"] for r in output),
        "counts": dict(Counter(r["classification"] for r in output)),
        "mismatches": mismatches,
        "validated": not mismatches and len(output) == 89,
        "people": output,
    }
    (ROOT / "deliverables/hklaw_profile_verification.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"profiles": len(output), "mismatches": len(mismatches), "counts": report["counts"], "validated": report["validated"]}))
    if mismatches:
        raise SystemExit(1)

if __name__ == "__main__":
    main()
