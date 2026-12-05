# K&L Gates — what is SOLVED vs NOT

## SOLVED
- Filter combo: service=104370&region=38281 (IP + United States)
  * Unfiltered ("225 Results", 45 pages) = IP worldwide, everyone
  * With region + no itemsperpage: paginator shows 1..7  (~35 = 175/5)
  * With itemsperpage=ALL in hash: paginator shows 1..35 (175 = 35*5)
  => The region filter DOES work: 175 IP people in the US.
- Page size: FIXED at 5 per page. `itemsperpage=` in the QUERY is ignored.
- robots.txt = fully open. Emails are plain `mailto:` on every card. No vCard
  gymnastics needed (unlike Dentons).
- Card markup is fully server-rendered and stable.

## NOT SOLVED (hard blocker)
`#page=N` is NOT honoured server-side. Every request returns the same first
5 cards (Abasi, Aguayo, Andrews, Andrews, Bailey) no matter what N is.
Pages 2+ are rendered by JS on click. Confirmed by:
  - #page=2,3,4,5,7 all returned the identical 5 cards (or the carousel)
  - adding `ips=all` to the query made the PAGE-1 card list render properly
    (which is why the paginator then said 1..35), but page 2 still returned
    page 1's cards.
  - fetch_page caches by URL path and ignores the hash, so cache-busting with
    dummy query params was tried; it changes which chunk the carousel lands in
    but not which 5 results render.

## Next lever to try
1. The site may expose a JSON/API endpoint behind the listing (inspect JS).
2. Sitemap.xml lists every lawyer URL (198 chunks). Fetch /people with
   items per page ALL *as page 1 only* -> cannot.
3. Per-office pages (https://www.klgates.com/Chicago etc.) may render people
   lists server-side with their own pagination.
4. Per-letter: https://www.klgates.com/people/... letter buckets.
