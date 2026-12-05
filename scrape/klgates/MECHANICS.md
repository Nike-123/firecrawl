# K&L Gates People Directory — pagination mechanics (SOLVED)

## Filter URL (IP practice + US region)
https://www.klgates.com/people#LangCode=en-US&service=104370&region=38281
- service=104370  -> Intellectual Property
- region=38281    -> United States

## The trap: TWO different lists on this page
1. "Meet Our New Partners" carousel at the top (repeats, cycles)
2. The ACTUAL results list ("### N Results")

`?page=N` (URL query) paginates the CAROUSEL, not the results.
`#page=N`  (hash) paginates the RESULTS list.

## Fetch caching
fetch_page caches by URL path and IGNORES the hash, so
`...#page=3` right after `...#page=2` returns the cached page 2.
FIX: add a dummy query param that changes per page, e.g.
  https://www.klgates.com/people?service=104370&region=38281&LangCode=en-US&p=3#page=3
The `p=N` value is there only to defeat the cache.

## Page size
Fixed at 5 cards per page. `itemsperpage=` and `pageSize=` are ignored.
45 pages x 5 = 225 results (matches the site-reported "225 Results").

## Where the cards live in the markdown
Results cards are in the LAST chunks. `#page=1` -> 8 chunks total, cards in
chunk 7. `#page=3` -> 8 chunks, cards in chunk 7. Always read the final 1-2
chunks; do not bother with chunks 0-6 (they are the filter form: bar
admissions, schools, etc. -- tens of thousands of characters of noise).

## Card shape (server-rendered, no JS needed, robots.txt is fully open)
[![Name](photo)](https://www.klgates.com/lawyers/<Slug>)
[Name](https://www.klgates.com/lawyers/<Slug>)
<Title>
[Email](mailto:x.y@klgates.com) [V-Card](https://www.klgates.com/bio/vcard/<id>?LangCode=en-US)
<Office>
[+1.xxx.xxx.xxxx](tel:+1.xxx.xxx.xxxx)
