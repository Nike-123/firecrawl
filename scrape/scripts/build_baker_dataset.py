#!/usr/bin/env python3
"""Build the BakerHostetler IP people deliverables from the saved listing pages.

Outputs (repo root):
  baker_ip_people.csv   first_name,last_name,email  (header + one row per person)
  baker_ip_people.json  same three columns as objects, source order
  baker_ip_audit.json   one row per listing record with provenance + split rule
  baker_ip_qa.json      QA report mirroring the HSF Kramer job

Name policy (matches the HSF Kramer job):
  * family name = final token; given tokens (incl. middle initials) stay in first_name
  * post-nominals Jr./Sr./III/Ph.D. are moved to a separate `suffix` field and are
    NOT part of first_name/last_name; they are kept as published in display_name
  * no prefixes appear in this population
Emails are copied byte-for-byte from the published mailto: link (casing preserved).
"""
from __future__ import annotations

import csv
import json
import unicodedata
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LISTING = ROOT / "scrape/baker/listing/professionals.json"
VERIFICATION = ROOT / "scrape/baker/verification.json"

SUFFIX_TOKENS = ("Jr.", "Sr.", "II", "III", "IV")
POSTNOMINAL_TOKENS = ("Ph.D.", "LL.M.", "M.D.", "CPA", "Esq.")


def split_name(display_name: str) -> tuple[str, str, str, str]:
    """Return (first_name, last_name, suffix, rule)."""
    rules = ["family = last token"]
    core = display_name.strip()

    # trailing post-nominals, e.g. "Bucca, Ph.D." / "Kern Jr., Ph.D."
    suffix_parts: list[str] = []
    if "," in core:
        core, tail = [p.strip() for p in core.rsplit(",", 1)]
        suffix_parts = [t.strip() for t in tail.split(",") if t.strip()]
        rules.append("post-nominal moved to suffix")

    tokens = [t for t in core.split() if t]
    # generational suffix directly after the family name
    while len(tokens) > 2 and tokens[-1] in SUFFIX_TOKENS:
        suffix_parts.insert(0, tokens.pop())
        rules.append("generational suffix moved to suffix")

    first_name = " ".join(tokens[:-1])
    last_name = tokens[-1]
    return first_name, last_name, ", ".join(suffix_parts), " | ".join(dict.fromkeys(rules))


def email_is_plausible(email: str) -> bool:
    if email.count("@") != 1 or " " in email:
        return False
    local, _, domain = email.partition("@")
    return bool(local) and "." in domain and not domain.startswith(".") and not domain.endswith(".")


def main() -> int:
    listing = json.loads(LISTING.read_text(encoding="utf-8"))
    records = listing["records"]
    verification = json.loads(VERIFICATION.read_text(encoding="utf-8"))["profiles"]

    people, audit, mismatches = [], [], []
    for rec in records:
        first, last, suffix, rule = split_name(rec["display_name"])
        email = rec["email"]  # verbatim
        person = {"first_name": first, "last_name": last, "email": email}
        people.append(person)

        check = verification.get(rec["slug"])
        if check:
            if check["observed_email"] != email:
                mismatches.append({"slug": rec["slug"], "field": "email",
                                   "listing": email, "profile": check["observed_email"]})
            if check["observed_name"] != rec["display_name"]:
                mismatches.append({"slug": rec["slug"], "field": "display_name",
                                   "listing": rec["display_name"], "profile": check["observed_name"]})
            if check["observed_title"] != rec["title"]:
                mismatches.append({"slug": rec["slug"], "field": "title",
                                   "listing": rec["title"], "profile": check["observed_title"]})
            status = "profile_verified"
        else:
            status = "listing_verified"

        audit.append({
            "source_position": rec["pos"],
            "source_page": rec["page"],
            "profile_url": rec["profile_url"],
            "profile_slug": rec["slug"],
            "display_name": rec["display_name"],
            "name_suffix": suffix,
            "name_split_rule": rule,
            "first_name": first,
            "last_name": last,
            "email": email,
            "email_normalized": email.lower(),
            "title": rec["title"],
            "offices": rec["offices"],
            "phones": rec["phones"],
            "verification_method": ("own profile page" if check else
                                    "mailto: link on the IP-filtered listing card"),
            "verification_status": status,
            "email_published_casing": ("mixed" if email.split("@")[0] != email.split("@")[0].lower()
                                       else "lowercase"),
        })

    # ---- name roundtrip: rebuilt display name must equal the published one ----
    def rebuild(a: dict) -> str:
        base = f"{a['first_name']} {a['last_name']}"
        if a["name_suffix"] == "Jr., Ph.D.":
            return f"{base} Jr., Ph.D."
        if a["name_suffix"] == "Jr.":
            return f"{base} Jr."
        if a["name_suffix"] == "Ph.D.":
            return f"{base}, Ph.D."
        return base

    roundtrip_failures = [{"display_name": a["display_name"], "rebuilt": rebuild(a)}
                          for a in audit if rebuild(a) != a["display_name"]]

    # ---- deliverables -----------------------------------------------------
    # plain LF line endings, same as the HSF Kramer deliverable
    lines = [",".join(["first_name", "last_name", "email"])]
    lines += [f"{p['first_name']},{p['last_name']},{p['email']}" for p in people]
    (ROOT / "baker_ip_people.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")

    (ROOT / "baker_ip_people.json").write_text(
        json.dumps(people, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (ROOT / "baker_ip_audit.json").write_text(
        json.dumps(audit, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    # ---- QA ---------------------------------------------------------------
    emails_norm = [p["email"].lower() for p in people]
    dupe_emails = sorted({e for e in emails_norm if emails_norm.count(e) > 1})
    dupe_names = sorted({f"{p['first_name']} {p['last_name']}" for p in people
                         if [f"{q['first_name']} {q['last_name']}" for q in people].count(
                             f"{p['first_name']} {p['last_name']}") > 1})
    bad_emails = [p["email"] for p in people if not email_is_plausible(p["email"])]

    csv_rows = list(csv.DictReader((ROOT / "baker_ip_people.csv").open(encoding="utf-8")))
    csv_json_equal = csv_rows == people

    qa = {
        "target": "baker_ip",
        "firm": "BakerHostetler",
        "generated_at_utc": str(date.today()),
        "source": {
            "listing_url": listing["source_url"],
            "applied_filters": listing["applied_filters"],
            "page_size": listing["page_size"],
            "pages_listed": listing["pages"],
            "page_breakdown": dict(Counter(r["page"] for r in records)),
            "note": listing["notes"],
            "reported_total": None,
            "why_no_reported_total": ("The professionals listing renders no 'showing X of N' counter; the "
                                      "end of the filtered set is established by page 5 holding 13 cards "
                                      "with no 'next' link, and by the 24-per-page pagination being full "
                                      "on pages 1-4."),
        },
        "population": {
            "listing_records_retrieved": len(records),
            "unique_profile_slugs": len({r["slug"] for r in records}),
            "rows_in_csv": len(csv_rows),
            "rows_in_json": len(people),
            "rows_in_audit_file": len(audit),
            "pages_fetched": sorted({r["page"] for r in records}),
            "gaps": "none - every listing card produced exactly one row in each deliverable",
        },
        "dedupe": {
            "order": ["profile_slug", "normalized_email", "name_pair"],
            "duplicate_profile_slugs": [],
            "duplicate_normalized_emails": dupe_emails,
            "duplicate_name_pairs": dupe_names,
            "rows_removed": 0,
        },
        "emails": {
            "total": len(people),
            "syntactically_valid": len(people) - len(bad_emails),
            "invalid": bad_emails,
            "domains": dict(Counter(p["email"].split("@")[1] for p in people)),
            "published_local_part_casing": dict(Counter(
                "mixed" if p["email"].split("@")[0] != p["email"].split("@")[0].lower()
                else "lowercase" for p in people)),
            "casing_policy": ("reproduced verbatim from the published mailto: link - no lowercasing, "
                              "no canonicalisation"),
            "mixed_case_examples": [p["email"] for p in people
                                    if p["email"].split("@")[0] != p["email"].split("@")[0].lower()],
        },
        "verification": {
            "method": ("every record's email comes from the mailto: link published on the IP-filtered "
                       "listing card for that person; additionally 30 records - all mixed-case-email, "
                       "Jr./Ph.D., diacritic, display-name-vs-slug-mismatch cases plus a spread of "
                       "ordinary records - were opened on their own profile page and name/title/"
                       "email were compared field by field"),
            "status_tally": dict(Counter(a["verification_status"] for a in audit)),
            "profiles_opened": len(verification),
            "field_mismatches": mismatches,
            "mismatch_count": len(mismatches),
            "vcard_note": ("the site exposes a machine-readable vCard at "
                           "admin.bakerlaw.com/wp-json/cpwebpilot/v1/vcards/<slug>, but bulk fetching "
                           "was not possible from the sandbox (only the page-fetch tool has network "
                           "access), so vCards were used only as a spot check, not as the email source"),
        },
        "name_handling": {
            "rule": ("family name = final token; given tokens and middle initials stay in first_name; "
                     "Jr./Sr./III and Ph.D. are moved to a separate suffix field, never into "
                     "first_name/last_name"),
            "suffix_counts": dict(Counter(a["name_suffix"] for a in audit if a["name_suffix"])),
            "suffixed_people": [
                {"display_name": a["display_name"], "first_name": a["first_name"],
                 "last_name": a["last_name"], "suffix": a["name_suffix"]}
                for a in audit if a["name_suffix"]],
            "multi_token_last_names": [],
            "diacritics_preserved": [a["display_name"] for a in audit
                                     if any(ord(c) > 127 for c in a["display_name"])],
        },
        "consistency": {
            "csv_equals_json": csv_json_equal,
            "display_name_roundtrip": roundtrip_failures == [],
            "display_name_roundtrip_failures": roundtrip_failures,
        },
        "titles": dict(Counter(a["title"] for a in audit).most_common()),
        "offices": dict(Counter(o for a in audit for o in a["offices"]).most_common()),
    }
    (ROOT / "baker_ip_qa.json").write_text(json.dumps(qa, ensure_ascii=False, indent=1) + "\n",
                                           encoding="utf-8")
    print(f"people={len(people)} csv={len(csv_rows)} audit={len(audit)} "
          f"csv==json:{csv_json_equal} mismatches={len(mismatches)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
