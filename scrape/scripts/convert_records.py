#!/usr/bin/env python3
"""Convert the scrape/out/profiles.jsonl checkpoint into profile_records.json.

Output shape consumed by build_dataset.py: a dict keyed by canonical profile URL
with profile_name/profile_title/profile_office/emails[]/phones[]/attempts/
verification_status/name_mismatch/email_mismatch.  Nothing is invented: every
value is copied from the checkpoint line, and the raw checkpoint stays on disk.
"""
from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "scrape/out/profiles.jsonl"
DST = ROOT / "scrape/out/profile_records.json"

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+'\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")


def fold(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", text or "")
    return "".join(c for c in nfkd if not unicodedata.combining(c)).casefold()


def canon(url: str) -> str:
    """Canonical profile URL; Wayback capture URLs are reduced to the live profile path."""
    raw = unquote((url or "").strip())
    if "web.archive.org/web/" in raw:
        raw = re.sub(r"^https?://web\.archive\.org/web/\d+/", "", raw)
    parts = urlsplit(raw)
    return f"https://{parts.netloc.lower()}{parts.path.rstrip('/')}".casefold()


def name_mismatch(listing_name: str, profile_name: str) -> bool:
    """True when the profile H1 differs from the directory card beyond case/spacing."""
    def norm(s: str) -> str:
        return re.sub(r"[^a-z0-9]+", " ", fold(s)).strip()
    return bool(profile_name) and norm(listing_name) != norm(profile_name)


def email_mismatch(display: str, email: str) -> bool:
    """True when the published local part does not carry both name tokens."""
    if not email or "@" not in email:
        return False
    local = re.sub(r"[^a-z0-9]", "", fold(email.split("@", 1)[0]))
    tokens = [t for t in re.split(r"[^a-z0-9]+", fold(display)) if t]
    drop = {"dr", "mr", "mrs", "ms", "prof", "ll", "m", "jr", "sr", "ii", "iii", "iv", "qc", "kc", "cbe", "obe"}
    tokens = [t for t in tokens if t not in drop]
    if not tokens:
        return False
    first, last = tokens[0], tokens[-1]
    return not (first in local and last in local)


def main() -> int:
    listing = json.loads((ROOT / "scrape/listing/pages.json").read_text(encoding="utf-8"))
    by_canon = {canon(r["profile_url"]): r for r in listing["records"]}

    records: dict[str, dict] = {}
    for lineno, line in enumerate(SRC.read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        row = json.loads(line)
        key = canon(row["url"])
        if key in records:
            raise SystemExit(f"duplicate checkpoint entry for {key}")
        listing_row = by_canon.get(key)
        if listing_row is None:
            raise SystemExit(f"checkpoint entry not in listing roster: {key}")

        email = (row.get("email") or "").strip()
        if email and not EMAIL_RE.match(email):
            raise SystemExit(f"invalid email on line {lineno}: {email!r}")

        records[key] = {
            "source_position": listing_row["pos"],
            "profile_name": row.get("name", ""),
            "profile_title": row.get("title", ""),
            "profile_office": row.get("office", ""),
            "emails": [email] if email else [],
            "phones": row.get("phones", []),
            "attempts": 1,
            "verification_status": row.get("status", ""),
            "name_mismatch": name_mismatch(listing_row["display_name"], row.get("name", "")),
            "email_mismatch": email_mismatch(row.get("name", ""), email),
            "note": row.get("note", ""),
        }

    missing = sorted(set(by_canon) - set(records))
    if missing:
        raise SystemExit(f"checkpoint missing {len(missing)} roster profiles: {missing[:5]}")

    DST.write_text(json.dumps(records, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"wrote {len(records)} records -> {DST.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
