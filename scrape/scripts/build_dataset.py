#!/usr/bin/env python3
"""Build the HSF Kramer IP people dataset from the collected listing pages.

Inputs:
  scrape/listing/pages.json         - 98 listing records (name/title/profile URL, source order)
  scrape/out/profile_records.json   - profile-page evidence keyed by canonical profile URL
                                      (name, title, office, emails, phones, verification status)

Outputs:
  hsfkramer_ip_people.csv           - exactly first_name,last_name,email
  hsfkramer_ip_people.json          - array of {first_name,last_name,email}
  scrape/out/people_full.json       - internal audit file with every captured field
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LISTING = ROOT / "scrape/listing/pages.json"
PROFILES = ROOT / "scrape/out/profile_records.json"
CSV_OUT = ROOT / "hsfkramer_ip_people.csv"
JSON_OUT = ROOT / "hsfkramer_ip_people.json"
FULL_OUT = ROOT / "scrape/out/people_full.json"

# ---------------------------------------------------------------- name handling
# Title prefixes that are not part of the given name.
PREFIXES = {"dr", "dr.", "mr", "mr.", "ms", "ms.", "mrs", "mrs.", "prof", "prof."}

# Name suffixes / post-nominal letters that are not part of the family name.
SUFFIXES = {"jr", "jr.", "sr", "sr.", "ii", "iii", "iv", "ll.m.", "llm", "k.c.", "qc", "cbe", "obe"}

# Multi-word family names verified from the source display name / profile pages.
# Anything ending with one of these is treated as a compound surname instead of
# splitting at the last space.  Keys are exact (case/accent-insensitive) tails.
COMPOUND_SURNAMES = {
    "vom feld",              # Dr Ina vom Feld  (German: von/vom particles)
    "carrión rodríguez",     # Francisco Carrión Rodríguez (Spanish double surname)
    "dubois ahlqvist",       # Clémence Dubois Ahlqvist (double surname)
}

# Given names that legitimately consist of two tokens (kept together).
TWO_PART_GIVEN = {
    "iole maria",            # Iole Maria Garufi
}


def _fold(text: str) -> str:
    """Casefold + strip accents for tolerant matching only."""
    nfkd = unicodedata.normalize("NFKD", text)
    return "".join(c for c in nfkd if not unicodedata.combining(c)).casefold().strip()


def split_display_name(display: str) -> dict:
    """Split a directory display name into prefix / given / family / suffix.

    Rules (documented per record in people_full.json):
      * leading honourifics ("Dr") -> prefix
      * trailing post-nominals (", Jr.", ", LL.M.") -> suffix
      * known compound family names kept whole
      * known two-token given names kept whole
      * otherwise the final token is the family name
    """
    original = display.strip()
    work = original
    prefix = ""
    suffix = ""

    # trailing post-nominals after a comma
    if "," in work:
        before, after = work.split(",", 1)
        if _fold(after) in SUFFIXES:
            suffix = after.strip()
            work = before.strip()

    tokens = work.split()
    if tokens and _fold(tokens[0]) in PREFIXES:
        prefix = tokens.pop(0)

    # compound surname check (two or three trailing tokens)
    family = ""
    for span in (3, 2):
        if len(tokens) > span:
            tail = " ".join(tokens[-span:])
            if _fold(tail) in COMPOUND_SURNAMES:
                family = tail
                tokens = tokens[:-span]
                break
    if not family:
        family = tokens.pop()

    given = " ".join(tokens)
    # keep a known two-token given name intact (already joined above)
    rule = "default: family = last token"
    if family and " " in family:
        rule = "compound surname matched"
    if prefix:
        rule += " | honourific moved to prefix"
    if suffix:
        rule += " | post-nominal moved to suffix"
    if _fold(given) in TWO_PART_GIVEN:
        rule += " | two-part given name kept whole"

    return {
        "display_name": original,
        "prefix": prefix,
        "first_name": given,
        "last_name": family,
        "suffix": suffix,
        "split_rule": rule,
    }


# ---------------------------------------------------------------- normalisation
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+'\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")


def valid_email(email: str) -> bool:
    return bool(email) and bool(EMAIL_RE.match(email)) and ".." not in email


def norm_email(email: str) -> str:
    return email.strip().casefold()


def canon_profile(url: str) -> str:
    """Canonical profile URL (decode + strip query/fragment + lowercase host)."""
    from urllib.parse import urlsplit, unquote

    parts = urlsplit(unquote(url.strip()))
    path = parts.path.rstrip("/")
    return f"https://{parts.netloc.lower()}{path}".casefold()


def profile_id(url: str) -> str:
    """Permanent profile id = final two path segments of the canonical URL."""
    path = canon_profile(url).split("://", 1)[1]
    segs = [s for s in path.split("/") if s]
    return "/".join(segs[-2:])


# ---------------------------------------------------------------- build
def main() -> int:
    listing = json.loads(LISTING.read_text(encoding="utf-8"))
    records = listing["records"]
    profiles = json.loads(PROFILES.read_text(encoding="utf-8")) if PROFILES.exists() else {}

    if not records:
        print("FATAL: no listing records", file=sys.stderr)
        return 2

    people = []
    for rec in records:
        parsed = split_display_name(rec["display_name"])
        key = canon_profile(rec["profile_url"])
        prof = profiles.get(key) or {}

        profile_emails = [e for e in prof.get("emails", []) if valid_email(e)]
        # Source only ever publishes one address per person; if several mailto
        # links appear, keep the first and record the rest for the audit trail.
        email = profile_emails[0] if profile_emails else ""

        people.append(
            {
                "source_position": rec["pos"],
                "source_page": rec["page"],
                "profile_url": rec["profile_url"],
                "profile_url_canonical": key,
                "profile_id": profile_id(rec["profile_url"]),
                "prefix": parsed["prefix"],
                "first_name": parsed["first_name"],
                "last_name": parsed["last_name"],
                "suffix": parsed["suffix"],
                "display_name": parsed["display_name"],
                "name_split_rule": parsed["split_rule"],
                "listing_title": rec["title_line"],
                "email": email,
                "email_normalized": norm_email(email) if email else "",
                "profile_emails_all": profile_emails,
                "profile_name": prof.get("profile_name", ""),
                "profile_title": prof.get("profile_title", ""),
                "profile_office": prof.get("profile_office", ""),
                "profile_phones": prof.get("phones", []),
                "vcard_url": prof.get("vcard_url", ""),
                "vcard_fields": prof.get("vcard_fields", {}),
                "profile_fetch_attempts": prof.get("attempts", 0),
                "vc_fetch_error": prof.get("fetch_error", ""),
                "verification_status": prof.get("verification_status", "not_fetched"),
                "name_mismatch": bool(prof.get("name_mismatch", False)),
                "email_mismatch": bool(prof.get("email_mismatch", False)),
            }
        )

    # ---- CSV (exactly three columns)
    import csv

    with CSV_OUT.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh, quoting=csv.QUOTE_MINIMAL, lineterminator="\n")
        writer.writerow(["first_name", "last_name", "email"])
        for p in people:
            writer.writerow([p["first_name"], p["last_name"], p["email"]])

    # ---- JSON (exactly three keys)
    payload = [
        {"first_name": p["first_name"], "last_name": p["last_name"], "email": p["email"]}
        for p in people
    ]
    JSON_OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # ---- internal audit
    FULL_OUT.parent.mkdir(parents=True, exist_ok=True)
    FULL_OUT.write_text(json.dumps(people, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"wrote {len(people)} people -> {CSV_OUT.name}, {JSON_OUT.name}, {FULL_OUT.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
