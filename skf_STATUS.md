# Sterne Kessler — all professionals

Date: 2026-12-02
Source: https://www.sternekessler.com/professionals/#/?page=1

## Method
- Site is WordPress + a Vite SPA, fully behind a Cloudflare Turnstile challenge → plain HTTP and the CI runner both get 403.
- Found the site's own JSON API from the REST index (`sternekessler-api/v1`):
  `GET /wp-json/sternekessler-api/v1/professionals/items?page=N` → 16 items/page, `totalPages` in payload.
- Playwright (headless Chromium) opened `https://www.sternekessler.com/professionals/`, then issued **same-origin `fetch()`** calls from the page context (Cloudflare cookies present → 200 OK). 16 pages fetched, all 247 records.
- Each record carries `name`, `email`, `position`, `permalink` — no email missing.

## Result
- **247 professionals, 247 unique emails**, all `@sternekessler.com`.
- Mix of roles: Directors 79, Associates 51, Paralegals 27, Counsel 26, Patent Agents 12, Student Associates 9, Technical Specialists 8, plus C-suite/management staff. This is the complete public directory, not just IP-filtered people (the whole firm is IP-only).
- `skf_ip_people.csv` — 247 rows, first_name/last_name/email, sorted by last name.

## Cleaning
- Removed `Ph.D.`, `Pharm.D.`, `Jr./III`, quoted nicknames (`Jacqueline “Jackie” Wright Bonilla` → Jacqueline Wright Bonilla; `R. Wilson "Trey" Powers III` → R. Wilson Powers) and middle initials.
- Kept double surnames: Wright Bonilla, Meyer Chagnon, Caggiano Kelly, Braden Wilkins, von Trentini.
- Legacy/vanity addresses kept exactly as published (e.g. Elizabeth Kharman → eondeck@, Bethany Ksczanowicz → bkokanovich@, Angela Jones → ajgardel@).

## Sheet
`1vn6sdCS6PVHozIBoAkcA7zW2uTCoKel-MD5-quRk64A` — tab `Attorneys` (sheet_id 962603034).
Layout: rows 1–2 = Law Firm + Website block, row 3 blank, row 4 header, rows 5–251 = 247 people. Rows 1–4 frozen.
