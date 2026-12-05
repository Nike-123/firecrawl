#!/usr/bin/env python3
"""
Honigman LLP - Intellectual Property practice.

ROSTER SOURCE (authoritative, scope of "all IP related"):
  https://www.honigman.com/practices-intellectual-property
  -> "Related People" widget, server-rendered, lists the whole IP group
     (99 people: attorneys, patent agents, technology specialists, paralegals)
     with profile URLs. Saved to scrape/honigman/roster.json.

EMAIL SOURCE:
  - https://www.honigman.com/professionals-directory  (whole-firm SSR cards,
    each carrying a published `mailto:` email) -> covers the 57 IP lawyers.
  - https://www.honigman.com/professionals-<slug>     (profile header, also
    `mailto:`) -> covers the 42 patent agents / specialists / paralegals that
    the "Lawyers" directory does not list.
  NOTE: robots.txt disallows /*.vcf$ and *.pdf, so the vCard shortcut used on
  other firms is off-limits here; every email below is the site's own mailto.

Raw harvest is stored in email_map.json (slug -> email/title/phone/office).
"""
import csv, json, re, os

BASE = "https://www.honigman.com"
HERE = os.path.dirname(os.path.abspath(__file__))

SUFFIX_RE = re.compile(r",?\s*(Ph\.D\.|P\.E\.|M\.D\.|J\.D\.|Jr\.|Sr\.|II|III|IV|CPA|CIPP/US|CIPM|CFA)\s*\.?$", re.IGNORECASE)

AREA_CODE_OFFICE = {
    "313": "Detroit",
    "248": "Bloomfield Hills",
    "312": "Chicago",
    "202": "Washington, DC",
    "269": "Grand Rapids",
    "616": "Grand Rapids",
    "517": "Lansing",
    "734": "Ann Arbor",
    "617": "Boston",
}


def _norm(tok):
    return re.sub(r"[^a-z]", "", tok.lower())


def fmt_initial(tok):
    if len(tok) == 1:
        return tok.upper()
    if tok.isupper() and len(tok) <= 3:
        return tok
    return tok[:1].upper() + tok[1:].lower()


def parse_name(display, slug):
    """Names come from the IP page; the profile slug (`first-middle-last`) is
    the firm's own canonical split, so it arbitrates ambiguous cases like
    'Karen Brinkley Pontello' (a compound surname, middle initial 'D')."""
    raw = (display or "").replace("*", "").strip()

    suffix = ""
    m = SUFFIX_RE.search(raw)
    if m:
        suffix = m.group(1)
        raw = raw[: m.start()].rstrip(", ").strip()

    nick = [w for p in re.findall(r"\(([^)]+)\)", raw) for w in p.split()]
    body = [t for t in re.sub(r"[()]", " ", raw).split() if t]
    body = [t for t in body if t not in nick] or body

    body_norm = set()
    for t in body:
        body_norm.add(_norm(t))
        for part in re.split(r"[-']", t):
            if part:
                body_norm.add(_norm(part))

    slug_toks = [t for t in slug.split("-") if t]
    slug_mid = [t for t in slug_toks if _norm(t) and _norm(t) not in body_norm]

    if (slug_mid or nick) and len(body) > 1:
        first = body[0]
        last = " ".join(body[1:])
        mid_toks = nick + slug_mid
    else:
        first = body[0]
        last = body[-1] if len(body) > 1 else ""
        mid_toks = body[1:-1]

    seen, mid_clean = set(), []
    for t in mid_toks:
        k = _norm(t)
        if k and k not in seen:
            seen.add(k)
            mid_clean.append(fmt_initial(t))

    return first, " ".join(mid_clean), last, suffix


# Practice-area membership comes from each group page's "Connect with a Professional"
# widget (Patent / Trademark and Copyright / IP Litigation). Five IP-department staff
# (paralegals) appear on no group page, so they are classified from their own
# profile Overview text -- see practice_groups.json:manual_profile_classification.
_PG_PATH = os.path.join(HERE, "scrape", "honigman", "practice_groups.json")
_PG = json.load(open(_PG_PATH, encoding="utf-8")) if os.path.exists(_PG_PATH) else {}
PAT, TM, LIT = set(_PG.get("patent", [])), set(_PG.get("trademark", [])), set(_PG.get("ip_litigation", []))


def classify_practice(slug):
    """Primary practice-area label for the row (user-facing)."""
    p, t, l = slug in PAT, slug in TM, slug in LIT
    if p and t:
        return "Patent & Trademark"
    if p and l:
        return "Patent & IP Litigation"
    if p:
        return "Patent"
    if t:
        return "Trademark"
    if l:
        return "IP Litigation"
    return "Intellectual Property"


def practice_groups(slug):
    """Full membership list, semicolon-separated (a person can sit in more than one)."""
    g = []
    if slug in PAT:
        g.append("Patent")
    if slug in TM:
        g.append("Trademark & Copyright")
    if slug in LIT:
        g.append("IP Litigation")
    return "; ".join(g) or "Intellectual Property"


def office_from_phone(phone):
    m = re.match(r"(\d{3})", (phone or "").strip())
    return AREA_CODE_OFFICE.get(m.group(1), "") if m else ""


def main():
    roster = json.load(open(os.path.join(HERE, "scrape", "honigman", "roster.json"), encoding="utf-8"))
    emap_path = os.path.join(HERE, "email_map.json")
    emap = json.load(open(emap_path, encoding="utf-8")) if os.path.exists(emap_path) else {}


    rows, missing = [], []
    for r in roster:
        slug, name = r["slug"], r["name"]
        first, middle, last, suffix = parse_name(name, slug)
        info = emap.get(slug, {})
        email = (info.get("email") or "").strip()
        if not email:
            missing.append(name)
        rows.append({
            "slug": slug,
            "display_name": name,
            "first_name": first,
            "middle_name": middle,
            "last_name": last,
            "suffix": suffix,
            "email": email,
            "title": info.get("title", ""),
            "practice_area": classify_practice(slug),
            "practice_groups": practice_groups(slug),
            "office": info.get("office") or office_from_phone(info.get("phone", "")),
            "phone": info.get("phone", ""),
            "profile_url": f"{BASE}/professionals-{slug}",
        })

    seen, uniq = set(), []
    for r in rows:
        k = r["email"].lower()
        if k and k in seen:
            print(f"!! duplicate email {r['email']} ({r['display_name']})")
            continue
        if k:
            seen.add(k)
        uniq.append(r)

    with open(os.path.join(HERE, "honigman_ip_people.json"), "w", encoding="utf-8") as f:
        json.dump(uniq, f, indent=2, ensure_ascii=False)

    cols = ["First Name", "Middle", "Last Name", "Suffix", "Email", "Title",
            "Practice Area", "Practice Groups", "Office", "Profile URL"]
    with open(os.path.join(HERE, "honigman_ip_people.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r in uniq:
            w.writerow([r["first_name"], r["middle_name"], r["last_name"], r["suffix"],
                        r["email"], r["title"], r["practice_area"], r["practice_groups"],
                        r["office"], r["profile_url"]])

    with open(os.path.join(HERE, "honigman_ip_contacts.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["First Name", "Last Name", "Email"])
        for r in uniq:
            w.writerow([r["first_name"], r["last_name"], r["email"]])

    print(f"roster people : {len(roster)}")
    print(f"rows written  : {len(uniq)}")
    print(f"with email    : {sum(1 for r in uniq if r['email'])}")
    print(f"missing email : {len(missing)}")
    if missing:
        print("  ->", ", ".join(missing))


if __name__ == "__main__":
    main()
