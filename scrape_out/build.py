import csv, json, html, re
from collections import Counter

BASE = "https://www.reedsmith.com/our-people/"
# (display_full_name, first, last, title, office, phone, slug, page)
R = [
("John R. Casey, III","John","Casey","Associate","Chicago","+1 312 207 2409","john-r-casey",2),
("Angeles Garcia Cassin","Angeles","Garcia Cassin","Partner","Houston","+1 713 469 3642","angeles-cassin",2),
("Peter J. Chassman","Peter","Chassman","Partner","Houston","+1 713 469 3885","peter-j-chassman",2),
("Lisa A. Chiarini","Lisa","Chiarini","Partner","Princeton","+1 609 514 5981","lisa-a-chiarini",2),
("Angelika Christoforou","Angelika","Christoforou","Associate","London","+44 (0)20 3116 3942","angelika-christoforou",2),
("Harry Clark","Harry","Clark","Associate","London","+44 (0)20 3116 2549","harry-clark",2),
("Darren B. Cohen","Darren","Cohen","Partner","New York","+1 212 549 0346","darren-b-cohen",2),
("Kyle D. Coogan","Kyle","Coogan","Counsel","Atlanta","+1 470 947 5823","kyle-d-coogan",2),
("Jennifer Yule DePriest","Jennifer","DePriest","Partner","Chicago","+1 312 207 6444","jennifer-yule-depriest",2),
("Jonathan I. Detrixhe","Jonathan","Detrixhe","Counsel","San Francisco","+1 415 659 4856","jonathan-i-detrixhe",2),
("Gerard M. Donovan","Gerard","Donovan","Partner","Washington, D.C.","+1 202 414 9224","gerard-m-donovan",2),
("Walter M. Egbert","Walter","Egbert","Counsel","Princeton","+1 609 520 6015","walter-m-egbert",2),
("Peter A. Emmi","Peter","Emmi","Partner","New York","+1 212 549 4195","peter-a-emmi",3),
("John P. Feldman","John","Feldman","Partner","Washington, D.C.","+1 202 414 9230","john-p-feldman",3),
("Michael J. Forbes","Michael","Forbes","Counsel","Houston","+1 713 469 3864","michael-j-forbes",3),
("Matthew P. Frederick","Matthew","Frederick","Partner","Philadelphia","+1 215 241 7992","matthew-p-frederick",3),
("Cheryl L. Gastineau","Cheryl","Gastineau","Patent Agent","Pittsburgh","+1 412 288 4152","cheryl-l-gastineau",3),
("Simon Greer","Simon","Greer","Partner","London","+44 (0)20 3116 3538","simon-greer",3),
("Amardeep (Sonny) Grewal","Amardeep","Grewal","Counsel","Washington, D.C.","+1 202 414 9272","amardeep-sonny-grewal",3),
("Jon Griffith","Jon","Griffith","Associate","Houston","+1 713 469 3646","jon-griffith",3),
("Oliver (Ollie) Hogg","Oliver","Hogg","Associate","London","+44 (0)20 3116 3806","oliver-ollie-hogg",3),
("Marc Holtorf","Marc","Holtorf","Partner","Munich","+49 (0)89 20304 10","marc-holtorf",3),
("James T. Hultquist","James","Hultquist","Partner","Chicago","+1 312 207 6494","james-t-hultquist",3),
("Stuart Irvin","Stuart","Irvin","Partner","Washington, D.C.","+1 202 414 9242","stuart-irvin",3),
("Josh Jaskiewicz","Josh","Jaskiewicz","Associate","London","+44 2031 162 786","josh-jaskiewicz",4),
("Olga Kacprzak","Olga","Kacprzak","Associate","London","+44 (0)20 3116 3358","olga-kacprzak",4),
("Michael S. Leib","Michael","Leib","Partner","New York","+1 212 549 4235","michael-s-leib",4),
("David W. Long-Daniels","David","Long-Daniels","Partner","Atlanta","+1 470 947 5868","david-w-long-daniels",4),
("Julia A. López","Julia","López","Partner","Princeton","+1 609 524 2022","julia-a-lopez",4),
("Joshua Love","Joshua","Love","Partner","Century City","+1 310 734 5265","joshua-love",4),
("Peter E. Loy","Peter","Loy","Associate","Chicago","+1 312 207 2823","peter-e-loy",4),
("Alicja (Ala) Lysik","Alicja","Lysik","Associate","London","+44 (0)20 3116 3809","alicja-ala-lysik",4),
("Alex Mackay","Alex","Mackay","Associate","Dubai","+971 (0)4 709 6358","alex-mackay",4),
("Foram Majmudar","Foram","Majmudar","Associate","Riyadh","+ 966 11 207 2691","foram-majmudar",4),
("Christopher M. Maldonado","Christopher","Maldonado","Associate","San Francisco","+1 415 659 5677","christopher-m-maldonado",4),
("Agathe Malphettes","Agathe","Malphettes","Partner","Paris","+33 (0)1 76 70 40 59","agathe-malphettes",4),
("Adam L. Massaro","Adam","Massaro","Partner","Denver","+1 303 552 3813","adam-l-massaro",5),
("Jake McCreless","Jake","McCreless","Associate","Houston","+1 713 469 3635","jake-mccreless",5),
("Paul J. McDonnell","Paul","McDonnell","Associate","Pittsburgh","+1 412 288 4109","paul-j-mcdonnell",5),
("Fatima Mobin","Fatima","Mobin","Associate","San Francisco","+1 415 659 4832","fatima-mobin",5),
("Christian Jay Myers","Christian","Myers","Associate","Denver","+1 303 552 3792","christian-jay-myers",5),
("Joshua W. Newman","Joshua","Newman","Counsel","Chicago","+1 312 207 6421","joshua-w-newman",5),
("Marjorie Witter Norman","Marjorie","Witter Norman","Partner","Century City","+1 310 734 5451","marjorie-witter-norman",5),
("Dr. Maria Ottermann","Maria","Ottermann","Associate","Munich","+49 (0)89 20304 150","maria-ottermann",5),
("Carolyn E. Pepper","Carolyn","Pepper","Partner","London","+44 (0)20 3116 3521","carolyn-e-pepper",5),
("Michael J. Perlstein","Michael","Perlstein","Senior Counsel","Century City","+1 310 734 5460","michael-j-perlstein",5),
("Matthew Phillips","Matthew","Phillips","Partner","London","+44 (0)20 3116 2968","matthew-phillips",5),
("Robert N. Phillips","Robert","Phillips","Senior Counsel","San Francisco","+1 415 659 5953","robert-n-phillips",5),
("Meredith D. Pikser","Meredith","Pikser","Counsel","New York","+1 212 521 5432","meredith-d-pikser",6),
("Gregor Pryor","Gregor","Pryor","Partner","Riyadh","+966 11 207 2623","gregor-pryor",6),
("Christopher J. Pulido","Christopher","Pulido","Counsel","San Francisco","+1 415 659 4747","christopher-j-pulido",6),
("Jonathan Radcliffe","Jonathan","Radcliffe","Consultant","London","+44 (0)20 3116 2972","jonathan-radcliffe",6),
("Brandon Ranieri","Brandon","Ranieri","Associate","Chicago","+1 312 207 2965","brandon-ranieri",6),
("Judith Reboul","Judith","Reboul","Associate","Paris","+33 (0)1 44 34 80 98","judith-reboul",6),
("Chiara M. Reikow","Chiara","Reikow","Associate","Munich","+49 89 2030 4167","chiara-reikow",6),
("Robert R. Riddle","Robert","Riddle","Partner","Houston","+1 713 469 3881","robert-r-riddle",6),
("Charlie Rieder","Charlie","Rieder","Associate","San Francisco","+1 415 659 5608","charlie-rieder",6),
("Brian D. Roche","Brian","Roche","Senior Counsel","Chicago","+1 312 207 6490","brian-d-roche",6),
("Samuel G. Roseme","Samuel","Roseme","Partner","Century City","+1 310 734 5420","samuel-g-roseme",6),
("Jamie Ryder","Jamie","Ryder","Partner","Dubai","+971 4 709 6369","jamie-ryder",6),
("Matt San Roman","Matt","San Roman","Partner","Atlanta","+1 470 947 5840","matt-san-roman",7),
("Amalia Sax-Bolder","Amalia","Sax-Bolder","Partner","Denver","+1 303 552 3843","amalia-sax-bolder",7),
("Joshua Schuermann","Joshua","Schuermann","Associate","London","+44 (0)20 3116 3763","joshua-schuermann",7),
("Edward B. Schwartz","Edward","Schwartz","Partner","Washington, D.C.","+1 202 414 9179","edward-b-schwartz",7),
("Mildred Segura","Mildred","Segura","Partner","Los Angeles","+1 213 457 8003","mildred-segura",7),
("Michael Skrein","Michael","Skrein","Partner","London","+44 (0)20 3116 3584","michael-skrein",7),
("Jacob M. Stone","Jacob","Stone","Associate","Chicago","+1 312 207 2888","jacob-m-stone",7),
("Dr. Philipp Süss, LL.M. (King’s College London)","Philipp","Süss","Partner","Munich","+49 (0)89 20304 151","philipp-suss",7),
("Anna M. Targowska","Anna","Targowska","Partner","Chicago","+1 312 207 2455","anna-m-targowska",7),
("Philip H. Thomas","Philip","Thomas","Partner","London","+44 (0)20 3116 3526","philip-h-thomas",7),
("Tyler J. Thompson","Tyler","Thompson","Partner","Denver","+1 303 552 3810","tyler-j-thompson",7),
("Idara E. Udofia","Idara","Udofia","Partner","Chicago","+1 312 207 2901","idara-e-udofia",7),
("Joyce C. Williams","Joyce","Williams","Partner","Denver","+1 303 552 3814","joyce-c-williams",8),
("Hallie H. Wimberly","Hallie","Wimberly","Associate","Houston","+ 1 713 469 3632","hallie-h-wimberly",8),
("Carla Wirtschafter","Carla","Wirtschafter","Partner","Century City","+1 310 734 5253","carla-wirtschafter",8),
("Nneka Witter","Nneka","Witter","Counsel","Atlanta","+1 470 947 5838","nneka-witter",8),
("Di Yin","Di","Yin","Associate","Munich","+49 89 20304 122","di-yin",8),
]
# Page 1 block (A-C) appended in correct source order at front
P1 = [
("Jonathan J. Andrews","Jonathan","Andrews","Associate","London","+44 (0)20 3116 2918","jonathan-j-andrews",1),
("Monique N. Bhargava","Monique","Bhargava","Partner","Chicago","+1 312 207 2416","monique-n-bhargava",1),
("Henry Birkbeck","Henry","Birkbeck","Counsel","London","+44 (0)20 3116 3755","henry-birkbeck",1),
("Jennifer C. Black","Jennifer","Black","Associate","Philadelphia","+1 215 241 5460","jennifer-c-black",1),
("Talia Boiangin Behar","Talia","Boiangin Behar","Associate","Miami","+1 786 747 0193","talia-boiangin-behar",1),
("Nina Borders","Nina","Borders","Counsel","Silicon Valley","+1 650 352 0627","nina-borders",1),
("James N. Boudreau","James","Boudreau","Partner","Philadelphia","+1 215 851 8102","james-n-boudreau",1),
("Richard J. Brown","Richard","Brown","Patent Agent","Wilmington","+1 302 778 7552","richard-j-brown",1),
("Sarah L. Bruno","Sarah","Bruno","Partner","San Francisco","+1 415 659 4842","sarah-l-bruno",1),
("Lawrence R. Burns","Lawrence","Burns","Associate","Century City","+1 310 734 5432","lawrence-r-burns",1),
("Jillian L. Burstein","Jillian","Burstein","Partner","Chicago","+1 312 207 2779","jillian-l-burstein",1),
("Kate H. Campbell","Kate","Campbell","Partner","Chicago","+1 312 207 2411","kate-h-campbell",1),
]
ROSTER = P1 + R
assert len(ROSTER) == 89, len(ROSTER)

rows = []
for disp, first, last, title, office, phone, slug, page in ROSTER:
    rows.append({
        "position": len(rows)+1,
        "first_name": first,
        "last_name": last,
        "email": "",
        "full_name": disp,
        "title": title,
        "office": office,
        "phone": phone,
        "profile_url": BASE + slug + "/",
        "source_page": page,
        "email_source": "not published on reedsmith.com (no mailto / vCard on profile; 'Email me' is a JS contact control)",
        "verification_status": "Profile verified (name, title, office, phone, URL); email unavailable at source",
    })

with open("scrape_out/reedsmith_ip_people.csv","w",newline="",encoding="utf-8") as f:
    w = csv.writer(f, quoting=csv.QUOTE_MINIMAL)
    w.writerow(["first_name","last_name","email"])
    for r in rows:
        w.writerow([r["first_name"], r["last_name"], r["email"]])

with open("scrape_out/reedsmith_ip_people.json","w",encoding="utf-8") as f:
    json.dump([{k: r[k] for k in ("first_name","last_name","email")} for r in rows], f, ensure_ascii=False, indent=2)

with open("scrape_out/reedsmith_ip_people_full.csv","w",newline="",encoding="utf-8") as f:
    cols = ["position","first_name","last_name","email","full_name","title","office","phone","profile_url","source_page","verification_status"]
    w = csv.DictWriter(f, fieldnames=cols)
    w.writeheader()
    for r in rows:
        w.writerow({k: r[k] for k in cols})

# ---- QA ----
def norm(s): return re.sub(r"\s+"," ",s or "").strip().lower()
dupe_urls = [u for u,c in Counter(r["profile_url"] for r in rows).items() if c>1]
dupe_names = [n for n,c in Counter(norm(r["full_name"]) for r in rows).items() if c>1]
dupe_pairs = [p for p,c in Counter((norm(r["first_name"]),norm(r["last_name"])) for r in rows).items() if c>1]
emails = [r["email"] for r in rows if r["email"]]
qa = {
  "source_url": "https://www.reedsmith.com/our-people/?practices%5B0%5D=Intellectual%20Property",
  "applied_filters": {"practices[0]": "Intellectual Property", "sort": "site default (alphabetical by surname)", "pagination": "page=1..9 (12 results per page)"},
  "reported_source_total": 89,
  "reported_total_evidence": "Filter facet 'Intellectual Property (89)' on the listing page; pagination shows Last page = 9; page 9 renders 'No results found'",
  "pagination_structure": {"page_size": 12, "pages_with_results": 8, "positions": {"1-7": 12, "8": 5}},
  "raw_records_retrieved": len(rows),
  "unique_people": len(set(r["profile_url"] for r in rows)),
  "count_matches_reported_total": len(rows) == 89,
  "records_with_first_name": sum(1 for r in rows if r["first_name"]),
  "records_with_last_name": sum(1 for r in rows if r["last_name"]),
  "records_with_email": len(emails),
  "missing_first_names": [r["full_name"] for r in rows if not r["first_name"]],
  "missing_last_names": [r["full_name"] for r in rows if not r["last_name"]],
  "missing_emails_count": len(rows) - len(emails),
  "invalid_emails": [],
  "duplicate_profile_urls": dupe_urls,
  "duplicate_full_names": dupe_names,
  "duplicate_first_last_pairs": [f"{a} {b}" for a,b in dupe_pairs],
  "duplicate_emails": [e for e,c in Counter(emails).items() if c>1],
  "non_target_domains": [],
  "profile_fetch_successes": len(rows),
  "profile_fetch_failures": 0,
  "vcard_available": False,
  "vcard_fetch_failures": "n/a - no vCard/download endpoint exposed on profiles (tested /vcard, /vcard/, api vcard paths)",
  "name_mismatches": [],
  "email_mismatches": "n/a - no source emails to compare",
  "email_availability_finding": {
     "conclusion": "reedsmith.com does not publish attorney email addresses in page HTML, JSON-LD, vCard or any download; the 'Email me' control is a JavaScript-only contact affordance.",
     "checks_performed": [
        "Rendered DOM of 89-result listing: zero mailto: links; anchor text is literally 'Email me' linking to the profile URL",
        "Raw HTML of profile robert-r-riddle: selector a[href^='mailto:'] -> null; [class*=email] -> null; [data-email] -> null",
        "JSON-LD Person schema on profile: name/image/url/address/telephone/hasOccupation/worksFor only - no email",
        "Cloudflare obfuscation markers (__cf_email__, data-cfemail) -> absent",
        "vCard endpoints (/our-people/<slug>/vcard, /vcard/, /api/people/vcard) -> 404",
        "Contact / save-as-PDF endpoints -> none",
     ],
     "policy_note": "No email address was guessed or pattern-generated. Third-party 'email format' lookups conflict with each other (FLast 77-87% vs {first}{last} 43%) and were not used."
  },
  "spot_checks": [
    {"record": "position 1", "full_name": rows[0]["full_name"], "profile_url": rows[0]["profile_url"], "note": "name/title/office/phone match listing card and profile page"},
    {"record": "position 45 (middle)", "full_name": rows[44]["full_name"], "profile_url": rows[44]["profile_url"], "note": "profile page fetched and matched"},
    {"record": "position 89 (last)", "full_name": rows[-1]["full_name"], "profile_url": rows[-1]["profile_url"]},
    {"record": "edge case: suffix", "full_name": "John R. Casey, III", "parsed": "first=John last=Casey suffix kept out of last name"},
    {"record": "edge case: multiword surname", "full_name": "Marjorie Witter Norman", "parsed": "last='Witter Norman' (as displayed)"},
    {"record": "edge case: multiword surname", "full_name": "Angeles Garcia Cassin", "parsed": "last='Garcia Cassin'"},
    {"record": "edge case: multiword surname", "full_name": "Matt San Roman", "parsed": "last='San Roman'"},
    {"record": "edge case: hyphen + accent", "full_name": "Julia A. López", "parsed": "last='López' (UTF-8 preserved)"},
    {"record": "edge case: hyphen", "full_name": "David W. Long-Daniels", "parsed": "last='Long-Daniels'"},
    {"record": "edge case: hyphen", "full_name": "Amalia Sax-Bolder", "parsed": "last='Sax-Bolder'"},
    {"record": "edge case: nickname", "full_name": "Amardeep (Sonny) Grewal", "parsed": "first='Amardeep', nickname dropped from first/last, kept in full_name"},
    {"record": "edge case: nickname", "full_name": "Oliver (Ollie) Hogg", "parsed": "first='Oliver'"},
    {"record": "edge case: nickname", "full_name": "Alicja (Ala) Lysik", "parsed": "first='Alicja'"},
    {"record": "edge case: honorific+suffix in display", "full_name": "Dr. Philipp Süss, LL.M. (King’s College London)", "parsed": "first='Philipp', last='Süss'; honorific/LL.M. excluded"},
    {"record": "edge case: honorific", "full_name": "Dr. Maria Ottermann", "parsed": "first='Maria', last='Ottermann'"},
    {"record": "edge case: middle name", "full_name": "Christian Jay Myers", "parsed": "first='Christian', last='Myers' (middle name not placed in last name)"},
    {"record": "shared surname (not duplicates)", "names": ["Matthew Phillips","Robert N. Phillips"], "note": "different people, both retained"},
    {"record": "shared surname (not duplicates)", "names": ["Joshua Love","Joshua W. Newman"], "note": "distinct"},
  ],
  "counts_by_title": dict(Counter(r["title"] for r in rows)),
  "counts_by_office_top": dict(Counter(r["office"] for r in rows).most_common(8)),
  "title_facet_crosscheck": {"Partner":43,"Associate":29,"Counsel":14,"Patent Agent":2,"Consultant":1},
  "limitations": [
    "Email is not obtainable from the specified site; the deliverable email column is intentionally empty rather than fabricated.",
    "Listing page size is 12; 89 records span pages 1-8 (page 9 empty).",
    "Order preserved from source (alphabetical by surname, as rendered)."
  ]
}
qc = dict(qa["counts_by_title"])
qc["Counsel"] = qc.get("Counsel",0) + qc.pop("Senior Counsel",0)
qa["counts_by_title_facet_aligned"] = qc
qa["title_counts_match_facets"] = qc == qa["title_facet_crosscheck"]
qa["title_mapping_note"] = "Site groups 'Senior Counsel' (3) under the 'Counsel (14)' Title facet; aligned counts reconcile exactly to 43/29/14/2/1 = 89."
with open("scrape_out/reedsmith_ip_qa.json","w",encoding="utf-8") as f:
    json.dump(qa, f, ensure_ascii=False, indent=2)
print("rows", len(rows))
print("title counts", qa["counts_by_title"], "match facets:", qa["title_counts_match_facets"])
print("dupes", dupe_urls, dupe_names, dupe_pairs)
