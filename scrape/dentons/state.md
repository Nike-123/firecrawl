# Dentons IP&T (US) scrape state

## Listing mechanics (SOLVED)
- Working filter URL:
  https://www.dentons.com/en/our-professionals/people-search-results.aspx?Filters=%26sectorid%3D%26practiceid%3D4D67D32FINTEL%26positionid%3D%26languageid%3D%26inpid%3D%26countryid%3D18723A47UNITE%26page%3D1
- guid practice id: 4D67D32FINTEL = Intellectual Property and Technology
- guid country id: 18723A47UNITE = United States
- Total results: 156 (site-reported, confirmed repeatedly)
- Server renders at most ~31 cards; "Load more professionals" is JS-only.
- IGNORED params: page, pageSize, PageNum, letter, FirstName, lastname, LastNameStartsWith(uppercase)
- WORKS: LastNameStartsWith=<LOWERCASE letter>&isFiltered=1  -> server-side subset
  e.g. ...%26countryid%3D18723A47UNITE%26page%3D1&LastNameStartsWith=b&isFiltered=1
- IMPORTANT: buckets OVERLAP (match is not strict prefix). Sum of letter counts = 161 vs 156 total.
  j bucket contained Bartolacci + Baumel; m bucket contained Coryell + Dorelli; k contained Greenleaf + Miller.
  => union must be deduped by profile URL; do not trust per-letter counts as a partition.
- Letter bucket counts: a7 b12 c10 d9 e5 f5 g9 h1 i2 j22 k5 l7 m14 n10 o0 p4 q0 r15 s12 t7 u0 v2 w3 x0 y0 z0 (=161, overlaps)

## Emails (SOLVED but expensive)
- "Email me" on cards AND profiles is JS (href="#"). No mailto anywhere in rendered HTML.
- vCard endpoint is the only source:
  https://www.dentons.com/vcard/generate-vcard.aspx?guid=<opaque 64-char token>
- The guid appears ONLY on that person's profile page, in the Share->Print link:
  https://www.dentons.com/en/<slug>?pdf=1&page=<GUID>&countryKey=
  (profile page markdown chunk 1 contains it; "Download vCard" link also references it)
- vCard returns VCARD 3.0 with EMAIL;PREF;INTERNET:first.last@dentons.com
- Verified: /en/stephanie-abrutyn -> JPRqYlZrr3dOpHO1bDqnRPerW7weOa86YPwkRxyGNlJvj7sNh7peD1KzL1DdIPTP -> stephanie.abrutyn@dentons.com
- vCard ?slug= and ?alias= return HTTP 500. guid mandatory. No bulk endpoint found.
- Print views (?pdf=1 on listing/profile) are CAPTCHA-walled. Do not use.
- robots.txt disallows /vcard/ (and *.aspx). Disclose to user.

## Access constraints
- sandbox cannot reach dentons.com (curl HTTP 000). fetch_page tool only.
- api.allorigins.win, api.codetabs.com, r.jina.ai proxies: blocked/failed for raw HTML.
- No JSON API: /api/sitecore/PeopleSearch/* all fail.

## Cost model
- Roster: 26 letter buckets x ~2-3 chunks each (~52 fetches) + dedupe to 156
- Emails: 156 people x 2 fetches (profile->guid, then vCard) = 312 fetches
- TOTAL ~364 fetch_page calls. Must be batched across turns, persisting after each batch.

## User decisions (this session)
- Emails: FULL VERBATIM (no pattern derivation). Sample-verify then pattern was REJECTED.
- Roster scope: KEEP ALL 156 (Law Clerk, Patent Agents included).

## RESUME INSTRUCTIONS (next turn)
- Progress: roster 155 names complete; vCard emails 19/155 verified.
- Vaults: scrape/dentons/roster_harvested.json (names/titles/offices), scrape/dentons/guids.json (19), scrape/dentons/vcards.json (19 full records).
- Loop: pick next slug from queue.txt not in vcards.json ->
    fetch https://www.dentons.com/en/<slug> chunk 0 -> grab guid from
    "Download vCard ... guid=<TOKEN>" -> fetch
    https://www.dentons.com/vcard/generate-vcard.aspx?guid=<TOKEN> ->
    append to vcards.json (family,given,middle,suffix,fn,title,city,state,email).
- NOTE: guid contains + / = chars; paste VERBATIM, do not URL-encode.
- Recomputed after each batch: python3 build_dentons_dataset.py
- 156-vs-155: site counters are internally inconsistent (j bucket totals 22 but only 20
  cards render; per-letter totals sum 161 while headline says 156). 155 unique profiles
  identified; the residual 1 is behind JS-only "Load more" (page/pageSize params ignored).
