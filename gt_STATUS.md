# Greenberg Traurig IP & Technology Professionals

- Source: Greenberg Traurig's official professional search endpoint (`/sitecore/api/ssc/webapi/search/1/Professionals/`), filtered to IP & Technology, IP Litigation, Patents and Innovation Strategies, and Trademark & Brand Management.
- Source-reported result count: 335; scraped all seven API pages and received 335 records.
- Output: `gt_ip_people.csv` (335 records; `first_name`, `last_name`, `email`), deduplicated case-insensitively by email. Email addresses are sourced from the firm's directory; deliverability was not tested.
- Google Sheet: [Greenberg Traurig IP & Technology Professionals](https://docs.google.com/spreadsheets/d/1nsn4VCywRAKpZ9kgB7GxYlCb6TsvuKUrBMy6xg4GDOY/edit), tab `Attorneys`.
- Sheet checks: 335 populated names and emails; maximum email duplicate count is 1; firm/site block at rows 1–2, header at row 4, four frozen rows.
- Name fields are split from the directory's displayed names; selected compound given names and surnames are retained where clear. The firm's source spelling and email text are preserved in the raw scrape (`gt_raw.txt`).
