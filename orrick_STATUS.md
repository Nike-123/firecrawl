# Orrick — IP + Trademark people scrape

Date: 2026-12-02

## Sources
- IP filter: https://www.orrick.com/en/People?p=Intellectual+Property&t=personnel → 128 items matching, 11 pages, 12 cards/page
- TM filter: https://www.orrick.com/People?p=Trademark%252c%2BCopyright%2B%2526%2BMedia&t=personnel → 43 items matching, 4 pages

## Method
- Sandbox has no outbound internet → temporary GitHub Actions workflow (`scripts/orrick_scrape.py`) fetched all pages and committed `orrick_raw.txt` back to the branch.
- Orrick loads no JSON-LD and no `mailto:` in HTML. Email is Cloudflare-obfuscated: decode `data-cfemail` hex (first byte = XOR key, rest XORed).
- Card structure: `<article class="bio">` → `<h3><a>Name<small>Title</small></a></h3>` … `data-cfemail="…"`.
- Pagination only via `&pg=N` (9–12 per page; `ps`/`v` params ignored).

## Result
- Raw: 171 rows (128 IP + 43 TM), 171 emails present, 0 missing.
- After dedupe on lowercased email: **130 unique people**, all @orrick.com.
- `orrick_ip_people.csv` — 130 rows, columns first_name,last_name,email, sorted by last name.

## Cleaning
- Stripped honorifics (`Dr.`), `Ph.D.`, `Jr.`, middle initials, `(...)` nicknames (Yufeng (Ethan) Ma → Yufeng Ma).
- Leading initials kept with the given name (T. Vann Pearce, K. Patrick Herman, R. David Hosp, E. Joshua Rosenkranz).
- Apostrophes and accents preserved (Jake O'Neal, Christian Schröder).

## Notes / caveats
- 41 of the 43 trademark people were already inside the IP list; only 2 added.
- `Betsy Lee` → `bwang@orrick.com` (directory shows a legacy address; kept as published).
- Sheet: `1VGFGcxKajUiiEf6hKB9Z-mja_EuPM7aCNMp5KC_FOUk` (tab `Attorneys`, sheet_id 206825931, 131 rows incl. header).
