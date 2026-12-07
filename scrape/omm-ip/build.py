#!/usr/bin/env python3
"""O'Melveny & Myers IP practice -> 4-column email list (first_name, last_name, email, classification).

Source of truth: omm.com
  * Roster + email + title + office: /api/professionals?practice=3557&page=1..7
    (3557 = "Intellectual Property & Technology", the practice the user's URL filters on)
  * Sub-practice membership per person: filterPractices[] on the same records, matched
    against IDs read off the firm's own practice pages:
        3339 = Intellectual Property: Patent Law
        3674 = Intellectual Property: Post-Grant Review Proceedings
        3015 = Intellectual Property: Life Sciences
        3653 = Intellectual Property: Copyright & Trademark
        3331 = Intellectual Property: ITC Section 337
        3557 = Intellectual Property & Technology (parent)
        others = non-IP / industry tags, ignored for bucketing
Classification rule (evidence-based, no guessing):
  Patent    -> tagged Patent Law / Post-Grant Review / Life Sciences
  Trademark -> not patent-tagged, but tagged Copyright & Trademark
  IP Related-> parent IP practice only (litigation / trade secrets / IP-adjacent)
"""
import csv
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "deliverable")

PATENT_IDS = {3339, 3674, 3015}
TM_IDS = {3653}

# firstName, lastName, title, office, email, profile_slug, practice_ids (deduped from API)
PEOPLE = [
    ("David", "Almeling", "Partner", "San Francisco", "dalmeling@omm.com", "david-s-almeling", [3026, 3557, 3339, 3674, 3653, 3331, 3014]),
    ("Sharon M.", "Bunzel", "Partner", "San Francisco", "sbunzel@omm.com", "sharon-michelle-bunzel", [3502, 3557, 3014, 3026, 3669]),
    ("Brian", "Cook", "Partner", "Los Angeles", "bcook@omm.com", "brian-m-cook", [3557, 3653, 3331, 3015, 3339, 3674, 3014]),
    ("Kristin", "Cope", "Partner", "Dallas", "kcope@omm.com", "kristin-cope", [3179, 14240, 3431, 3557, 3298, 3164, 3351, 3105, 3339, 3014, 3026]),
    ("Andrew", "Dolak", "Partner", "Newport Beach", "adolak@omm.com", "andrew-s-dolak", [3557, 3119, 3150, 3597, 3304]),
    ("Timothy S.", "Durst", "Partner", "Dallas", "tdurst@omm.com", "timothy-s-durst", [3105, 3179, 14240, 3557, 3014, 3164, 3351, 3339]),
    ("David R.", "Eberhart", "Partner", "San Francisco", "deberhart@omm.com", "david-r-eberhart", [3557, 3026, 3653, 3339, 3351, 3105]),
    ("Tim", "Fink", "Partner", "Washington, DC", "tfink@omm.com", "tim-fink", [3557, 3653, 3331, 3339, 3674, 3014]),
    ("Ben", "Haber", "Partner", "Los Angeles", "bhaber@omm.com", "benjamin-mathes-haber", [3557, 3339, 3331, 3674, 3014]),
    ("Timothy B.", "Heafner", "Partner", "Century City", "theafner@omm.com", "timothy-b-heafner", [3597, 3179, 3164, 3513, 3557, 15344, 3427, 3014]),
    ("John", "Kappos", "Partner", "Dallas", "jkappos@omm.com", "john-c-kappos", [3557, 3566, 3674, 3339, 3331, 3014, 3653]),
    ("Geoff", "Kuziemko", "Partner", "San Francisco", "gkuziemko@omm.com", "geoff-kuziemko", [3526, 3119, 3566, 3557]),
    ("Mark", "Liang", "Partner", "San Francisco", "mliang@omm.com", "mark-liang", [3098, 3557, 3339, 3304, 3331, 3674]),
    ("David", "Marroso", "Partner", "Century City", "dmarroso@omm.com", "david-j-marroso", [3179, 3653, 3164, 3597, 3513, 15885, 3557, 3014]),
    ("Lisa B.", "Pensabene", "Partner", "New York", "lpensabene@omm.com", "lisa-b-pensabene", [3566, 3674, 3015, 3339, 3653, 3340, 3557, 3014, 3092]),
    ("Marc J.", "Pensabene", "Partner", "New York", "mpensabene@omm.com", "marc-joseph-pensabene", [3569, 3566, 3557, 3653, 3331, 3015, 3339, 3674, 3026, 3014]),
    ("Leif", "Cervantes de Reinstein", "Partner", "Century City", "lreinstein@omm.com", "leif-cervantes-de-reinstein", [3451, 3222, 3473, 3597, 8120, 3526, 3418, 3119, 3557]),
    ("Hassen", "Sayeed", "Partner", "New York", "hsayeed@omm.com", "hassen-sayeed", [3566, 3015, 3339, 3557, 3014]),
    ("Dawn", "Sestito", "Partner", "Los Angeles", "dsestito@omm.com", "dawn-sestito", [3427, 14240, 3599, 3239, 3483, 3014, 3556, 3164, 3351, 3105, 3051, 3557, 3683, 3549]),
    ("Youngwook", "Shin", "Partner", "Seoul", "yshin@omm.com", "young-wook-shin", [3161, 3222, 3451, 3557, 3192, 3178]),
    ("Luann L.", "Simmons", "Partner", "San Francisco", "lsimmons@omm.com", "luann-l-simmons", [3674, 3026, 3653, 3339, 3557, 3014]),
    ("Darin", "Snyder", "Partner", "San Francisco", "dsnyder@omm.com", "darin-w-snyder", [3339, 3026, 3331, 3674, 3557, 3014]),
    ("Nicholas", "Whilt", "Partner", "Los Angeles", "nwhilt@omm.com", "nicholas-j-whilt", [3557, 3653, 3331, 3339, 3674, 3026, 3014]),
    ("Brett J.", "Williamson", "Partner", "Newport Beach", "bwilliamson@omm.com", "brett-j-williamson", [3557, 3339, 3026, 3015, 3161, 3351, 3105, 3653, 3674, 3014]),
    ("Vision", "Winter", "Partner", "Century City", "vwinter@omm.com", "vision-l-winter", [3179, 3557, 3339, 3026, 3331, 3682]),
    ("Ryan K.", "Yagura", "Partner", "Los Angeles", "ryagura@omm.com", "ryan-k-yagura", [3339, 3331, 3674, 3557, 3026, 3653, 3014, 3164]),
    ("Shawnna", "Yashar", "Partner", "Washington, DC", "syashar@omm.com", "shawnna-yashar", [3557, 3339, 3014]),
    ("Vincent", "Zhou", "Partner", "Los Angeles", "vzhou@omm.com", "xin-yi-zhou", [3557, 3339, 3331, 3026, 3674]),
    ("Jae Wan", "Chi", "Of Counsel", "Seoul", "jchi@omm.com", "jae-wan-chi", [3161, 3179, 3557, 3017, 3192, 3526, 3033]),
    ("Evan M.", "Jones", "Of Counsel", "Los Angeles", "ejones@omm.com", "evan-m-jones", [3222, 3120, 3466, 3597, 3557]),
    ("Mark", "Samuels", "Of Counsel", "Los Angeles", "msamuels@omm.com", "mark-a-samuels", [3161, 3557, 3026, 3653, 3339, 3351, 3105, 3014, 3331]),
    ("Jeff", "Baxter", "Senior Counsel", "Dallas", "jbaxter@omm.com", "jeff-baxter", [3557, 3026, 3653, 3339]),
    ("Laura", "Burson", "Senior Counsel", "Los Angeles", "lburson@omm.com", "laura-burson", [3557, 3331, 3339, 3026, 3014]),
    ("Lindsay Hersh", "Autz", "Special Counsel", "New York", "lautz@omm.com", "lindsay-heidi-hersh", [3557, 3014]),
    ("Scott W.", "Pink", "Special Counsel", "Silicon Valley", "spink@omm.com", "scott-w-pink", [3105, 3119, 3340, 3597, 3483, 3557, 3653, 3339]),
    ("Kristin", "Alvarado", "Counsel", "Dallas", "kalvarado@omm.com", "kristin-alvarado", [3557, 3014]),
    ("Brad", "Berg", "Counsel", "Newport Beach", "bmberg@omm.com", "bradley-m-berg", [3557, 3014, 3653, 3339, 3674]),
    ("Cason G.", "Cole", "Counsel", "Dallas", "ccole@omm.com", "cason-g-cole", [3557, 3339, 3014]),
    ("Laura B.", "Gore", "Counsel", "New York", "lgore@omm.com", "laura-bayne-gore", [3557, 3331, 3015, 3339, 3014]),
    ("Katie", "Gosewehr", "Counsel", "San Francisco", "kgosewehr@omm.com", "kaitlyn-gosewehr", [3557, 3014, 3026, 3653, 3339]),
    ("Clint", "Harris", "Counsel", "Newport Beach", "clintharris@omm.com", "clint-harris", [3557, 3339, 3026]),
    ("Caitlin P.", "Hogan", "Counsel", "New York", "chogan@omm.com", "caitlin-patricia-hogan", [3557, 3339, 3015, 3014]),
    ("Nate", "Legum", "Counsel", "New York", "nlegum@omm.com", "nate-legum", [3557, 3014, 3339]),
    ("Khanh", "Leon", "Counsel", "Washington, DC", "kleon@omm.com", "khanh-leon", [3014, 3557]),
    ("James Yi", "Li", "Counsel", "New York", "jli@omm.com", "james-yi-li", [3557, 3015, 3339, 3014]),
    ("Rui", "Li", "Counsel", "San Francisco", "rli@omm.com", "rui-li", [3557, 3339, 3331, 3014]),
    ("Amy K.", "Liang", "Counsel", "San Francisco", "aliang@omm.com", "amy-k-liang", [3557, 3339, 3014]),
    ("Miao", "Liu", "Counsel", "Washington, DC", "mliu@omm.com", "miao-liu", [3596, 3452, 3557, 3331, 3339, 3014]),
    ("Frances", "Mackay", "Counsel", "Dallas", "fmackay@omm.com", "frances-mackay", [3557, 3339, 3014, 3304]),
    ("Raj", "Paul", "Counsel", "Washington, DC", "rpaul@omm.com", "rajesh-paul", [3014, 3557, 3331, 3339, 3674]),
    ("Chris B.", "Phillips", "Counsel", "San Francisco", "cphillips@omm.com", "christopher-b-phillips", [3014, 3026, 3653, 3557, 3339, 3298]),
    ("Patrick V.", "Plassio", "Counsel", "Dallas", "pplassio@omm.com", "patrick-v-plassio", [3557, 3014, 3339]),
    ("Clarence", "Rowland", "Counsel", "San Francisco", "crowland@omm.com", "clarence-rowland", [3557, 3339, 3014]),
    ("Nancy L.", "Schroeder", "Counsel", "Los Angeles", "nschroeder@omm.com", "nancy-lynn-schroeder", [3557, 3331, 3339, 3674, 3014]),
    ("Liza", "Sneitzer", "Counsel", "Washington, DC", "lsneitzer@omm.com", "liza-sneitzer", [3557, 3014, 3653, 3331, 3339]),
    ("Bill", "Trac", "Counsel", "San Francisco", "btrac@omm.com", "bill-trac", [3557, 3339, 3331, 3653, 3026, 3014]),
    ("Hailey S.", "Verano", "Counsel", "New York", "hverano@omm.com", "hailey-verano", [3014, 3557, 3015, 3566]),
    ("Brooke M.", "Wilner", "Counsel", "Washington, DC", "brookewilner@omm.com", "brooke-wilner", [3557, 3014]),
    ("Sorin", "Zaharia", "Counsel", "San Francisco", "szaharia@omm.com", "sorin-zaharia", [3557, 3339, 3331, 3014]),
    ("Renia", "Zervos", "Counsel", "Washington, DC", "rzervos@omm.com", "argirenia-zervos", [3557, 3014, 3339, 3674]),
    ("Amy", "Zhao", "Counsel", "New York", "amyzhao@omm.com", "amy-zhao", [3557, 3014, 3015, 3339]),
    ("Liam K.", "Azartash", "Associate", "Washington, DC", "lazartash@omm.com", "liam-k-azartash", [3014, 3557, 3026]),
    ("Joanne", "Bae", "Associate", "New York", "jbae@omm.com", "joanne-bae", [3557, 3566, 3339, 3653, 3015]),
    ("Jacob", "Boesch", "Associate", "Washington, DC", "jboesch@omm.com", "jacob-boesch", [3557, 3339, 3014]),
    ("Mathis", "Brazeal", "Associate", "Washington, DC", "mbrazeal@omm.com", "mathis-brazeal", [3557, 3014, 3331, 3229]),
    ("Tiffany", "Chiang", "Associate", "New York", "ychiang@omm.com", "yune-ting-chiang", [3557, 3015, 3566, 3014]),
    ("Jon", "Clark", "Associate", "New York", "jclark@omm.com", "jonathan-clark", [3015, 3339, 3557, 3014]),
    ("Kurt", "Fredrickson", "Associate", "San Francisco", "kfredrickson@omm.com", "kurt-fredrickson", [3557, 3339]),
    ("Matthew", "Gerges", "Associate", "Newport Beach", "mgerges@omm.com", "matthew-gerges", [3557, 3339, 3014]),
    ("Li", "Guo", "Associate", "San Francisco", "lguo@omm.com", "li-guo", [3339, 3557, 3014]),
    ("Karnik", "Hajjar", "Associate", "San Francisco", "khajjar@omm.com", "karnik-hajjar", [3557, 3014]),
    ("Michael", "Ingraham", "Associate", "Newport Beach", "mingraham@omm.com", "michael-ingraham", [3014, 3351, 3557, 3454, 3548]),
    ("Justin", "Jiang", "Associate", "Newport Beach", "jjiang@omm.com", "runkun-jiang", [3557, 3014]),
    ("Paige H.", "Kellerman", "Associate", "Los Angeles", "pkellerman@omm.com", "paige-hardy-kellerman", [3557, 3339, 3014]),
    ("Jing", "Kong", "Associate", "New York", "jkong@omm.com", "jing-kong", [3015, 3339, 3557, 3566, 3014]),
    ("Monica E.", "Lee", "Associate", "New York", "monicalee@omm.com", "monica-lee", [3557, 3014]),
    ("Grace", "McFee", "Associate", "Los Angeles", "gmcfee@omm.com", "grace-mcfee", [3557, 3339, 3331, 3229, 3014]),
    ("James A.", "Midkiff", "Associate", "San Francisco", "jmidkiff@omm.com", "james-a-midkiff", [3119, 3596, 3452, 3557, 3526, 3328, 3561]),
    ("Ryan M.", "Moon", "Associate", "Los Angeles", "ryanmoon@omm.com", "ryan-m-moon", [3339, 3557, 3014]),
    ("Eric T.", "Ong", "Associate", "San Francisco", "eong@omm.com", "eric-ong", [3557, 3014]),
    ("Shane", "Scott", "Associate", "Washington, DC", "sscott@omm.com", "shane-scott", [3179, 3557, 3339, 3331]),
    ("Gregory", "Sefian", "Associate", "Los Angeles", "gsefian@omm.com", "gregory-sefian", [3557, 3014]),
    ("Madeleine T.", "Palmer", "Staff Attorney", "San Francisco", "mpalmer@omm.com", "madeleine-t-palmer", [3557, 3014]),
]


def bucket(ids):
    s = set(ids)
    if s & PATENT_IDS:
        return "Patent"
    if s & TM_IDS:
        return "Trademark"
    return "IP Related"


def main():
    os.makedirs(OUT, exist_ok=True)
    rows, evidence = [], []
    for first, last, title, office, email, slug, ids in PEOPLE:
        cls = bucket(ids)
        rows.append({"first_name": first, "last_name": last, "email": email, "classification": cls})
        evidence.append({
            "first_name": first,
            "last_name": last,
            "title": title,
            "office": office,
            "email": email,
            "profile_url": f"https://omm.com/professionals/{slug}/",
            "practice_ids": " ".join(str(i) for i in sorted(set(ids))),
            "classification": cls,
        })

    assert len(rows) == 83, len(rows)
    assert len({r["email"] for r in rows}) == len(rows), "duplicate email"

    with open(os.path.join(OUT, "omm_ip_people.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["first_name", "last_name", "email", "classification"])
        w.writeheader()
        w.writerows(rows)

    with open(os.path.join(OUT, "omm_ip_people.json"), "w", encoding="utf-8") as f:
        json.dump(rows, f, indent=2, ensure_ascii=False)
        f.write("\n")

    with open(os.path.join(HERE, "raw", "people_practices.tsv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(evidence[0].keys()), delimiter="\t")
        w.writeheader()
        w.writerows(evidence)

    counts = {}
    for r in rows:
        counts[r["classification"]] = counts.get(r["classification"], 0) + 1
    titles = {}
    for first, last, title, *_ in PEOPLE:
        titles[title] = titles.get(title, 0) + 1

    qa = {
        "firm": "O'Melveny & Myers LLP",
        "source": "https://omm.com/professionals?page=1&practice=3557&engine=elastic&filter=title",
        "practice": "Intellectual Property & Technology (omm.com practice id 3557)",
        "pages_scraped": 7,
        "total_people": len(rows),
        "classification_counts": counts,
        "title_counts": titles,
        "emails_present": sum(1 for r in rows if r["email"]),
        "emails_missing": [f'{r["first_name"]} {r["last_name"]}' for r in rows if not r["email"]],
        "method": "Roster, title, office and email read from omm.com's own professionals JSON feed filtered on practice 3557; "
                  "each person's sub-practice tags (filterPractices) matched against practice ids published on the firm's "
                  "six IP practice pages (Patent Law 3339, Post-Grant Review 3674, Life Sciences 3015, Copyright & Trademark 3653, "
                  "ITC 3371/3331, IP & Technology 3557).",
        "classification_rule": "Patent if tagged Patent Law / Post-Grant Review / Life Sciences; otherwise Trademark if tagged "
                               "Copyright & Trademark; otherwise IP Related (parent practice only). No title-based guessing.",
        "notes": "Names split on the site's own first/last fields; middle initials kept with the first name. "
                 "Trademark bucket is deliberately small: the firm's dedicated copyright/trademark partners (Lens, Kline, Breuder, "
                 "Barker, Seto, Petrocelli, Lucas) are tagged only to Copyright & Trademark, not to the parent 3557 practice "
                 "the URL filters on, so they are outside this roster.",
    }
    with open(os.path.join(OUT, "qa.json"), "w", encoding="utf-8") as f:
        json.dump(qa, f, indent=2, ensure_ascii=False)
        f.write("\n")

    print("rows:", len(rows), counts)
    print("emails missing:", len(qa["emails_missing"]))


if __name__ == "__main__":
    main()
