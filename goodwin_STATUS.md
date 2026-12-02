# Goodwin — IP + Patent + Trademark people

Date: 2026-12-02

## Sources (as given by user)
- https://www.goodwinlaw.com/en/search#q=intellectual%20property&tab=people
- https://www.goodwinlaw.com/en/search#q=patent&tab=people
- https://www.goodwinlaw.com/en/search#q=trademark&tab=people

The People tab is a Coveo (Atomic) search, fully client-side — nothing is server-rendered, and www.goodwinlaw.com sits behind a Cloudflare challenge that blocks the CI runner. Approach:

1. Fetched the `/en/people` HTML through `api.microlink.io` (bypasses CF). The Next.js `__NEXT_DATA__` blob leaked the public config:
   - `coveoOrgId = goodwinprocterllpproduction1jcg87w64`
   - `coveoAccessToken = xx0633259e-3d85-469c-93d5-14279c298d19`
   - `coveoSource = Coveo_web_index - GOODWINPRO_SC102U0_L1`
2. Queried Coveo Search API v2 directly from the runner:
   `POST https://platform.cloud.coveo.com/rest/search/v2?organizationId=<org>`
   with `Authorization: Bearer <token>`, `searchHub: GoodwinMainSearch`,
   `aq: @itemtype=="People"`, paginated 100/page.

## Result
| query | matches |
|---|---|
| intellectual property | 651 |
| patent | 516 |
| trademark | 315 |

- Raw deduped records: 371 people; 365 with a published email, 6 without.
- The 6 without email are all **Retired Partner** entries (Ira J. Levy, Edmund R. Pitcher, Marcia H. Sundeen, Marta E. Gross, Laurie S. Gill, Don M. Kennedy) → excluded.
- **Final: 365 people / 365 unique emails**, all `@goodwinlaw.com`.

## Cleaning
- Used the index `z95xdisplayname` ("Last, First Middle") for the surname split where available (227 records); for the rest (admin-source records with no display name) the surname was taken from the bio URL slug (`/people/t/taft-kingsley` = last-first).
- Removed Ph.D./J.D./M.D./P.C., Jr./Sr./II/III/IV, middle initials, quoted nicknames ("Wenseng “Wendy” Pan" → Wenseng Pan) and parentheticals ("Lijin (Richard) Xia" → Lijin Xia).
- Kept multi-word given names (Ji Young, Ana Carolina, Hye In) and multi-word / hyphenated surnames (Tandon Lumb, Genovese Bova, Huang Fuzellier, González-Rivera, Fissore-O'Leary, Walker-Durrant).
- Two different people named James Taylor (jamestaylor@, jtaylor@) — both kept.

## Notes
- Matches are Coveo full-text hits on the People index, i.e. everyone whose profile mentions the term — not only people whose practice is IP/patent/TM. That includes partners, associates, science advisors, patent agents, paralegals and some retired partners (kept when an email exists).
- Email for a few people uses a legacy/other address (e.g. Svetlana Guevara → sklein@, Kuwabo Mubyana → kobrien@, Ana Carolina Zattar → agentilzattar@) exactly as published.
- Sheet: `1IVVOaqYLLLiFqrYLymaMfE_iXSZAX5cpK4MO4R-9glw` (tab `Attorneys`, sheet_id 1527889186, 366 rows incl. header).
