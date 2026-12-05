# K&L Gates pagination - SOLVED

## The URL pattern (verified pages 1,2,3)
https://www.klgates.com/people?service=104370&region=38281&LangCode=en-US&p=N#LangCode=en-US&service=104370&region=38281&page=N

## Why earlier attempts failed
- `#page=N` alone: hash is NOT sent to server; only the JS reads it -> page 1 HTML.
- `?page=N`: the site's own paginator uses `?page=N` ONLY inside the hash of the
  link it renders (`...&p=3#page=4`). The server-side param is **p**.
- The random-looking successes were the server returning the results block when
  the query string carried the full filter set + p=; carousel otherwise.
- Deterministic marker: **totalChunks == 8** -> results block present.
  totalChunks == 11 -> carousel (managing partners / new partners) = retry.

## Page geometry
- 5 cards per page, 35 pages => 175 IP+US people.
- Results cards render in the LAST chunk (7 of 8). Chunk 7 contains all 5 cards
  + "Additional Result Pages" + disclaimer.
- Page-size selector (5/10/20/ALL) is client-side only; server ignores it.

## Card fields available per person
name, profile URL (/lawyers/<Slug> or /<Name>), title, mailto email,
office(s) + phone(s) (up to 2 offices), V-Card id.
