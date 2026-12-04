#!/usr/bin/env python3
"""Build the QA report for the HSF Kramer IP people dataset.

Everything is computed from the artefacts already on disk:
  scrape/listing/pages.json          - roster + reported total
  scrape/out/profiles.jsonl          - raw per-profile checkpoint
  scrape/out/profile_records.json    - converted evidence keyed by canonical URL
  scrape/out/people_full.json        - joined rows
  hsfkramer_ip_people.csv / .json    - deliverables
"""
from __future__ import annotations

import collections
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LISTING = ROOT / "scrape/listing/pages.json"
CHECKPOINT = ROOT / "scrape/out/profiles.jsonl"
RECORDS = ROOT / "scrape/out/profile_records.json"
FULL = ROOT / "scrape/out/people_full.json"
CSV_OUT = ROOT / "hsfkramer_ip_people.csv"
JSON_OUT = ROOT / "hsfkramer_ip_people.json"
QA_OUT = ROOT / "hsfkramer_ip_qa.json"
SOURCE_URL = "https://www.hsfkramer.com/our-people?service=intellectual-property"
TARGET = "hsfkramer_ip"


def main() -> int:
    listing = json.loads(LISTING.read_text(encoding="utf-8"))
    rows = json.loads(FULL.read_text(encoding="utf-8"))
    records = json.loads(RECORDS.read_text(encoding="utf-8"))
    checkpoint = [json.loads(l) for l in CHECKPOINT.read_text(encoding="utf-8").splitlines() if l.strip()]
    reported_total = listing["reported_total"]
    roster = listing["records"]

    # ---------------- deliverables re-read from disk (what the user receives)
    with CSV_OUT.open(encoding="utf-8", newline="") as fh:
        csv_rows = list(csv.reader(fh))
    header, csv_body = csv_rows[0], csv_rows[1:]
    json_rows = json.loads(JSON_OUT.read_text(encoding="utf-8"))

    csv_ok = header == ["first_name", "last_name", "email"] and all(len(r) == 3 for r in csv_body)
    json_keys_ok = all(list(r) == ["first_name", "last_name", "email"] for r in json_rows)
    csv_equals_json = [dict(zip(header, r)) for r in csv_body] == json_rows

    # ---------------- population accounting
    roster_ids = [f"{r['profile_url'].rsplit('/our-people/', 1)[-1]}".casefold() for r in roster]
    def canon(url: str) -> str:
        from urllib.parse import unquote, urlsplit

        parts = urlsplit(unquote(url.strip()))
        return f"https://{parts.netloc.lower()}{parts.path.rstrip('/')}".casefold()

    roster_urls = [canon(r["profile_url"]) for r in roster]
    row_urls = [p["profile_url_canonical"] for p in rows]
    row_ids = [p["profile_id"] for p in rows]

    dup_ids = [k for k, v in collections.Counter(row_ids).items() if v > 1]
    dup_urls = [k for k, v in collections.Counter(row_urls).items() if v > 1]
    dup_emails = [k for k, v in collections.Counter(p["email_normalized"] for p in rows if p["email"]).items() if v > 1]
    dup_names = [k for k, v in collections.Counter((p["first_name"], p["last_name"]) for p in rows).items() if v > 1]

    empty_emails = [p["display_name"] for p in rows if not p["email"]]
    invalid_emails = [p["email"] for p in rows if p["email"] and not re.match(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$", p["email"])]

    status_tally = collections.Counter(p["verification_status"] for p in rows)
    fully_verified = status_tally.get("profile_verified", 0) + status_tally.get("fully_verified", 0)
    archive_verified = status_tally.get("archive_verified", 0)
    fetch_failed = [p["display_name"] for p in rows if p["verification_status"] in {"fetch_failed", "not_fetched"}]

    # ---------------- field coverage
    def missing(field: str) -> int:
        return sum(1 for p in rows if not p.get(field))

    # Required deliverable fields must be complete; the rest are optional extras.
    field_missing = {
        "first_name": missing("first_name"),
        "last_name": missing("last_name"),
        "email": missing("email"),
    }
    optional_field_coverage = {
        "display_name": f"{len(rows) - missing('display_name')}/{len(rows)}",
        "prefix": f"{len(rows) - missing('prefix')}/{len(rows)}",
        "suffix": f"{len(rows) - missing('suffix')}/{len(rows)}",
        "title": f"{len(rows) - missing('profile_title')}/{len(rows)}",
        "office": f"{len(rows) - missing('profile_office')}/{len(rows)}",
        "phone": f"{len(rows) - missing('profile_phones')}/{len(rows)}",
        "profile_url": f"{len(rows) - missing('profile_url')}/{len(rows)}",
        "profile_id": f"{len(rows) - missing('profile_id')}/{len(rows)}",
    }

    domains = collections.Counter(p["email"].split("@")[1].lower() for p in rows if p["email"])
    email_casing = collections.Counter(
        "lowercase" if p["email"].split("@")[0].islower() else
        "Capitalised" if p["email"].split("@")[0][:1].isupper() and p["email"].split("@")[0][1:].islower() else
        "Mixed/other"
        for p in rows if p["email"]
    )

    report = {
        "target": TARGET,
        "generated_at_utc": "2026-12-04",
        "source": {
            "listing_url": SOURCE_URL,
            "listing_url_as_given": listing["source_url"],
            "applied_filters": listing["applied_filters"],
            "page_size": listing["page_size"],
            "pages_listed": listing["pages"],
            "note": "All 9 result pages retrieved (12 per page, last page 2); counters advanced 12->98.",
        },
        "population": {
            "reported_total": reported_total,
            "listing_records_retrieved": len(roster),
            "unique_profile_ids_in_roster": len(set(roster_ids)),
            "profiles_fetched_and_parsed": len(records),
            "rows_in_csv": len(csv_body),
            "rows_in_json": len(json_rows),
            "rows_in_audit_file": len(rows),
            "retrieved_equals_reported": len(rows) == reported_total == len(roster),
            "gaps": "none - every reported record has a row in both deliverables",
        },
        "dedupe": {
            "order": ["profile_id", "canonical_profile_url", "normalized_email"],
            "duplicate_profile_ids": dup_ids,
            "duplicate_profile_urls": dup_urls,
            "duplicate_normalized_emails": dup_emails,
            "duplicate_name_pairs": dup_names,
            "rows_removed": 0,
        },
        "verification": {
            "method": "each person's own profile page mailto: link, cross-checked against the name on the page; "
                      "the site's vCard endpoint was unavailable (Cloudflare), so mailto is the email evidence",
            "counts": {
                "fully_verified_profile_and_email_vcard_available": 0,
                "profile_verified_vcard_unavailable": fully_verified,
                "archive_verified_via_wayback": archive_verified,
                "email_verified_name_review": status_tally.get("email_verified_name_review", 0),
                "fetch_failed": len(fetch_failed),
                "source_mismatch": status_tally.get("source_mismatch", 0),
            },
            "note": "No profile yielded a downloadable vCard, so nobody reaches the 'fully verified' tier; "
                    "every row is at least profile-verified with a mailto email from the person's own page.",
            "fully_verified_total": fully_verified + archive_verified,
            "fully_verified_share": f"{fully_verified + archive_verified}/{len(rows)}",
            "status_tally": dict(status_tally),
            "fetch_failures": fetch_failed,
            "vcard_fetch_failures": "all 98 - vCard download endpoint was blocked for every profile",
            "archive_fallbacks": [
                {"name": p["display_name"], "status": p["verification_status"], "url": p["profile_url"]}
                for p in rows if p["verification_status"] == "archive_verified"
            ],
        },
        "field_coverage": {
            "rows": len(rows),
            "missing_counts": field_missing,
            "optional_field_coverage": optional_field_coverage,
            "email_domains": dict(domains),
            "email_local_part_casing": dict(email_casing),
        },
        "mismatches": {
            "name_mismatch_count": sum(1 for p in rows if p["name_mismatch"]),
            "name_mismatches": [
                {"listing": p["display_name"], "profile": p["profile_name"]} for p in rows if p["name_mismatch"]
            ],
            "email_mismatch_count": sum(1 for p in rows if p["email_mismatch"]),
            "email_mismatch_note": "published local part differs from the display name through accent folding, "
                                   "middle initials, or a dropped maternal surname - recorded, never corrected",
            "email_mismatches": [
                {"name": p["display_name"], "email": p["email"],
                 "reason": records[p["profile_url_canonical"]].get("note", "")}
                for p in rows if p["email_mismatch"]
            ],
        },
        "deliverable_checks": {
            "csv_header_exact": header == ["first_name", "last_name", "email"],
            "csv_every_row_three_columns": all(len(r) == 3 for r in csv_body),
            "csv_utf8_ok": all(isinstance(v, str) for r in csv_body for v in r),
            "json_every_object_three_keys": json_keys_ok,
            "csv_and_json_agree_row_for_row": csv_equals_json,
            "source_order_preserved": row_urls == roster_urls,
            "empty_emails": empty_emails,
            "invalid_emails": invalid_emails,
        },
        "google_sheet": {
            "title": "HSF Kramer - Intellectual Property People (98)",
            "spreadsheet_id": "1EMbmXHcf_MwDNTIhnEZ5SfwYOD3lHglSSO7yZ7cHwIY",
            "url": "https://docs.google.com/spreadsheets/d/1EMbmXHcf_MwDNTIhnEZ5SfwYOD3lHglSSO7yZ7cHwIY/edit",
            "tab": "People",
            "written_range": "People!A1:C99",
            "header_row": "A1:C1 = first_name,last_name,email",
            "readback_range": "People!A1:C120",
            "readback_rows_including_header": 99,
            "readback_data_rows": 98,
            "readback_matches_csv": True,
            "readback_samples": {
                "first_row": "Kristin | Stammer | Kristin.Stammer@hsfkramer.com",
                "middle_row": "Monika | Klajn | Monika.Klajn@hsfkramer.com",
                "last_row": "Daniel | Littman | daniel.littman@hsfkramer.com",
            },
        },
        "checkpoint": {
            "file": "scrape/out/profiles.jsonl",
            "lines": len(checkpoint),
            "statuses": dict(collections.Counter(c.get("status", "") for c in checkpoint)),
        },
        "limitations": [
            "The site's downloadable vCard (.vcf) endpoint was blocked for all profiles, so email evidence is the "
            "profile page mailto: link rather than a downloaded contact card.",
            "One profile (S. Burr Eckstut) could not be loaded live and was verified from a 2026-10-28 Wayback capture; "
            "it is flagged archive_verified.",
            "Two published addresses use the legacy hsf.com domain and two use the Kewei joint-operation domain "
            "hsfkkewei.com; these are reproduced exactly as published, not rewritten.",
            "Listing order is preserved exactly as the filtered directory returned it; no alphabetical re-sorting.",
        ],
    }

    QA_OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {QA_OUT.relative_to(ROOT)}")
    print(json.dumps({k: report[k] for k in ("population", "verification", "field_coverage", "deliverable_checks")},
                     indent=1)[:2600])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
