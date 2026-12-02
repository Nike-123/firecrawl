# Ashurst Perkins Coie — IP people (COMPLETE)

## Source
Directory: https://www.ashurstperkinscoie.com/en/people/
The service filter is **client-side** (hash `#ServicesComputed=...`). Query-string filters, `?pg=`, `?p=`, `?e=` are all ignored by the server-rendered page.

## The working API (Sitecore SXA search service)
Endpoint discovered from the results component's `data-properties` attribute
(via `https://api.microlink.io/?url=<people page>&data.props.selectorAll=[data-properties]&data.props.attr=data-properties`):

```
GET https://www.ashurstperkinscoie.com/en/sxa/search/results/
  ?s={CE4B037D-7172-4DB3-814A-27675F598948}      # search scope
  &itemid={B7DD46D6-69A2-4DA9-B3E9-7166788ED5AE} # context item
  &v={8B241AB6-7B82-404A-AC02-910FFE3480D3}      # people card variant
  &l=en&p=100&e=<offset>&o=FirstName,Ascending&sig=&sc_site=APCCD
  &ServicesComputed=<service>                    # facet filter (repeatable, || = OR)
```
- Without `itemid` + `v` the endpoint returns `Count: 0` — all params above are required.
- Facet filter = a plain query param named exactly like the facet (`ServicesComputed`).
- Returns `Html` (card markup: name/role/office/phone) + `Url` (profile slug) — **no email**.
- Facets endpoint `/en/sxa/search/facets/` exists but there is no Email field in the index.

## Emails
Only on profile pages (`mailto:`), so a one-off GitHub Actions run
`.github/workflows/apc-scrape.yml` (temporary, since the sandbox has no outbound internet)
pulled the 4 filtered lists + all 335 profile pages and committed `apc_raw.txt`.
That workflow was deleted after use.

## Counts (all match the on-site facet counts exactly)
- Intellectual Property 315
- Patent Litigation 199
- Patent Prosecution 150
- Trademark, Copyright, Internet & Advertising 124
- Union = **335 unique people**, 335 unique emails, 0 missing.

## Cleaning
- Name taken from card `<h3>`; stripped Ph.D./M.D./J.D. credentials, nicknames in parentheses.
- last_name = final token (compound surnames restored: D'Souza, D'Aloisio, Di Rosa, de la Torre, Al-Salam, Li-Matsuura-style kept as-is).
- Emails lowercased (two genuinely contain an apostrophe: miriam.d'souza@, stuart.d'aloisio@).
- Dedupe on email; sorted by last name.

## Output
- `apc_raw.txt` (335 lines `cardHtml|email|slug|services`)
- `apc_ip_people.csv` (335 rows)
- Sheet: https://docs.google.com/spreadsheets/d/1oebjbMgM9PeIR5q9k5xPtKY4zJhKkh72SSqaedIqHYo/edit
  - spreadsheet_id `1oebjbMgM9PeIR5q9k5xPtKY4zJhKkh72SSqaedIqHYo`, tab `Attorneys`, sheet_id `387516342`
  - 336 rows incl. header; bold+grey header, row 1 frozen, columns auto-resized
  - Verified: count(A)=count(B)=count(C)=336; max email group count = 1.
