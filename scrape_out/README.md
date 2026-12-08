# Reed Smith — Intellectual Property people (89)

Source URL: https://www.reedsmith.com/our-people/?practices%5B0%5D=Intellectual%20Property
Scraped: 2026-12-08 (UTC)

## Files
| File | Contents |
|---|---|
| `reedsmith_ip_people.csv` | Deliverable: exactly `first_name,last_name,email`, 1 header + 89 rows, source order |
| `reedsmith_ip_people.json` | Deliverable: array of 89 `{first_name,last_name,email}` objects |
| `reedsmith_ip_people_full.csv` | Enriched (position, title, office, phone, profile_url, source_page, verification_status) |
| `reedsmith_ip_qa.json` | Full QA report (counts, duplicates, missing values, spot checks, limitations) |
| `build.py` | Deterministic builder + QA generator |

## Population
- Reported total: **89** (facet `Intellectual Property (89)`; pagination "Last page = 9"; page 9 renders "No results found")
- Retrieved: **89 unique** people (12 per page: pages 1–7 = 12 each, page 8 = 5)
- Deduplicated: **89** — zero duplicate profile URLs / names / emails
- Title cross-check vs site facets: Partner 43, Associate 29, Counsel 14 (incl. 3 Senior Counsel), Patent Agent 2, Consultant 1 = 89 ✔

## Email finding (important)
`reedsmith.com` publishes **no attorney email addresses**. Verified on rendered DOM and raw HTML:
no `mailto:`, no `data-email`, no Cloudflare `__cf_email__`, no email inside the profile's JSON-LD `Person`
schema, no vCard/download endpoint (`/vcard`, `/vcard/`, `/api/people/vcard` → 404). The "Email me"
control is JavaScript-only. The `email` column is therefore **empty for all 89 rows** — no address was
guessed from name patterns (third-party "email format" sources contradict each other, e.g. FLast 77–87 %
vs `{first}{last}` 43 %, so they were rejected).

## Google Sheet
Tabs: `IP People` (A1:C90) and `QA` (A1:B27)
https://docs.google.com/spreadsheets/d/1R_bYBAW_hWjRjX34oEkd7Y060se_4JUpldmTMe2NeZw/edit
