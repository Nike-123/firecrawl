#!/usr/bin/env python3
"""
Haynes Boone - Intellectual Property practice -> 121 people.

Source: https://www.haynesboone.com/experience/practices-and-industries/intellectual-property
        ("Related People" widget, server-rendered, all 121 people on one page)
Filter equivalent: /people?f.RelatedPractices=a5366fd2-e4b4-3c07-78e2-3a19cbf41aa7 ("Showing 121 results")

Output format mirrors the Dentons deliverable:
  First Name, Middle, Last Name, Suffix, Email, Title, Office, Profile URL
"""
import csv, json, re

BASE = "https://www.haynesboone.com"
PRACTICE = f"{BASE}/experience/practices-and-industries/intellectual-property"

# (display_name, title, offices '|'-separated (primary first), phone, email, slug)
RAW = [
    # ---- Partners ----
    ("Purvi Patel Albers", "Partner", "Dallas", "+1 214.651.5917", "purvi.albers@haynesboone.com", "albers-patel-purvi"),
    ("Philip Albert", "Partner", "San Francisco|Palo Alto", "+1 415.293.8913", "Phil.Albert@haynesboone.com", "albert-philip"),
    ("Jeffrey Becker", "Partner", "Dallas", "+1 214.651.5066", "jeff.becker@haynesboone.com", "becker-jeffrey"),
    ("David Bell", "Partner", "Dallas", "+1 214.651.5248", "david.bell@haynesboone.com", "bell-david"),
    ("Dina Blikshteyn", "Partner | Co-Chair - AI and Deep Learning Practice Group", "New York", "+1 212.835.4809", "dina.blikshteyn@haynesboone.com", "blikshteyn-dina"),
    ("Jason Bloom", "Partner | Chair - Intellectual Property Litigation | Chair - Copyright Practice Group", "Dallas|New York", "+1 214.651.5655", "jason.bloom@haynesboone.com", "bloom-jason"),
    ("Jonathan Bowser", "Partner | Head of Patent Office Trials Practice Group", "Washington, D.C.|Northern Virginia", "+1 202.654.4503", "jonathan.bowser@haynesboone.com", "bowser-jonathan"),
    ("J. Nicholas Bunch", "Partner", "Dallas", "+1 214.651.5537", "Nick.Bunch@haynesboone.com", "bunch-nick"),
    ("Tom Chen", "Partner | Co-Chair - Haynes Boone Inclusion & Engagement", "Orange County|Palo Alto|San Diego", "+1 949.202.3030", "tom.chen@haynesboone.com", "chen-tom"),
    ("Calmann James Clements", "Partner", "Dallas - North", "+1 972.739.8638", "calmann.clements@haynesboone.com", "clements-calmann-james"),
    ("Randall Colson", "Partner | Head of Technology Transactions Practice Group", "Dallas", "+1 214.651.5665", "randy.colson@haynesboone.com", "colson-randall"),
    ("Tiffany Cooke", "Partner", "Denver|Dallas", "+1 214.651.5849", "tiffany.cooke@haynesboone.com", "cooke-tiffany"),
    ("Andrew Ehmke", "Partner", "Dallas - North|Dallas", "+1 214.651.5116", "andy.ehmke@haynesboone.com", "ehmke-andrew"),
    ("Russ Emerson", "Partner", "Dallas", "+1 214.651.5328", "russ.emerson@haynesboone.com", "emerson-russ"),
    ("Tiffany Ferris", "Partner | Chair \u2013 Trademark and Advertising Practice Group", "Dallas|Dallas - North|New York", "+1 214.651.5152", "tiffany.ferris@haynesboone.com", "ferris-tiffany"),
    ("Theodore Foster", "Partner", "Denver", "+1 303.382.6205", "theo.foster@haynesboone.com", "foster-theodore"),
    ("Adam Fowles", "Partner", "Dallas - North", "+1 972.739.8674", "adam.fowles@haynesboone.com", "fowles-adam"),
    ("Gavin George", "Partner", "Dallas", "+1 214.651.5148", "gavin.george@haynesboone.com", "george-gavin"),
    ("Angela Grant|Ph.D.", "Partner", "Washington, D.C.|Boston", "+1 202.654.4572", "Angela.Grant@haynesboone.com", "grant-angela"),
    ("Jonathan Hallman", "Partner", "Orange County", "+1 949.202.3015", "jon.hallman@haynesboone.com", "hallman-jonathan"),
    ("David Harper", "Partner", "Dallas", "+1 214.651.5247", "david.harper@haynesboone.com", "harper-david"),
    ("Alan Herda", "Partner", "Dallas|Fort Worth", "+1 214.651.5924", "alan.herda@haynesboone.com", "herda-alan"),
    ("Gregory Huh", "Partner", "Dallas - North", "+1 972.739.6939", "gregory.huh@haynesboone.com", "huh-gregory"),
    ("Scott Jarratt", "Partner", "Dallas - North|Dallas", "+1 972.739.8663", "scott.jarratt@haynesboone.com", "jarratt-scott"),
    ("Dustin Johnson", "Partner | Dallas-North Office Managing Partner", "Dallas - North|Fort Worth", "+1 972.739.6969", "dustin.johnson@haynesboone.com", "johnson-dustin"),
    ("Lee F. Johnston", "Partner", "Denver", "+1 303.382.6211", "lee.johnston@haynesboone.com", "johnston-lee"),
    ("Charles Jones", "Partner", "Dallas", "+1 214.651.5073", "charlie.jones@haynesboone.com", "jones-charles"),
    ("Brian Kwok", "Partner | San Francisco Office Managing Partner", "San Francisco|Palo Alto|Shanghai", "+1 415.293.8916", "brian.kwok@haynesboone.com", "kwok-brian"),
    ("Joseph Lawlor", "Partner", "New York", "+1 212.659.4985", "joseph.lawlor@haynesboone.com", "lawlor-joseph"),
    ("Jade Laye", "Partner", "Houston", "+1 713.547.2118", "jade.laye@haynesboone.com", "laye-jade"),
    ("Charlene Liu", "Partner", "San Francisco|Palo Alto", "+1 415.293.8917", "charlene.liu@haynesboone.com", "liu-charlene"),
    ("J. Andrew Lowes", "Partner | Chair - Intellectual Property Department", "Dallas - North", "+1 972.680.7557", "andrew.lowes@haynesboone.com", "lowes-j-andrew"),
    ("Michael A. McArthur", "Partner", "Dallas", "+1 214.651.5304", "mike.mcarthur@haynesboone.com", "mcarthur-mike"),
    ("David McCombs", "Partner", "Dallas|Washington, D.C.", "+1 214.651.5533", "david.mccombs@haynesboone.com", "mccombs-david"),
    ("Greg Michelson", "Partner | Orange County Office Managing Partner", "Orange County|San Diego", "+1 949.202.3022", "greg.michelson@haynesboone.com", "michelson-greg"),
    ("Jeffrey Morton", "Partner | Co-Chair - Biotechnology Practice Group, San Diego Office Managing Partner", "San Diego|Orange County|San Francisco|Palo Alto", "+1 619.849.5451", "Jeff.Morton@haynesboone.com", "morton-jeffrey"),
    ("William Nash", "Partner", "San Antonio|Dallas", "+1 210.978.7477", "bill.nash@haynesboone.com", "nash-william"),
    ("Julie Nickols", "Partner", "Dallas - North", "+1 972.739.8640", "julie.nickols@haynesboone.com", "nickols-julie"),
    ("David O'Brien", "Partner", "Austin", "+1 512.867.8457", "david.obrien@haynesboone.com", "obrien-david"),
    ("David O'Dell", "Partner | Chair - Patent Trials and Counseling Practice Group", "Dallas - North|Austin", "+1 972.739.8635", "david.odell@haynesboone.com", "odell-david"),
    ("Angela Oliver", "Partner", "Washington, D.C.|Dallas", "+1 202.654.4552", "angela.oliver@haynesboone.com", "oliver-angela"),
    ("Benjamin Pelletier", "Partner | Co-Chair - Biotechnology Practice Group", "San Francisco", "+1 415.293.8922", "Benjamin.Pelletier@haynesboone.com", "pelletier-benjamin"),
    ("Zachary Prince", "Partner", "Washington, D.C.", "+1 703.883.1633", "Zach.Prince@haynesboone.com", "prince-zachary"),
    ("Stephanie Sivinski", "Partner", "Dallas", "+1 214.651.5078", "stephanie.sivinski@haynesboone.com", "sivinski-stephanie"),
    ("Vera Suarez", "Partner | Co-Chair - Attorney Diversity, Equity, and Inclusion Committee", "Dallas", "+1 214.651.5129", "vera.suarez@haynesboone.com", "suarez-vera"),
    ("Mark Tidwell", "Partner", "Houston", "+1 713.547.2551", "mark.tidwell@haynesboone.com", "tidwell-mark"),
    ("Gregory Webb", "Partner", "Dallas - North", "+1 972.739.8641", "greg.webb@haynesboone.com", "webb-gregory"),
    ("Clint Wilkins", "Partner", "Dallas - North|Dallas", "+1 972.739.6927", "clint.wilkins@haynesboone.com", "wilkins-clint"),
    ("Jeffrey Wolfson", "Partner | Chair - Patent Prosecution Practice Group", "Washington, D.C.", "+1 202.654.4565", "jeff.wolfson@haynesboone.com", "wolfson-jeffrey"),
    ("Robert Ziemian", "Partner", "Denver|Boston", "+1 720.484.3713", "robert.ziemian@haynesboone.com", "ziemian-robert"),
    # ---- Senior Counsel ----
    ("Gary Edwards", "Senior Counsel | Palo Alto Office Managing Partner", "Palo Alto", "+1 650.687.8842", "gary.edwards@haynesboone.com", "edwards-gary"),
    ("Richard Rochford", "Senior Counsel", "New York|Washington, D.C.", "+1 212.659.4984", "richard.rochford@haynesboone.com", "rochford-richard"),
    # ---- Counsel ----
    ("Steven Allis", "Counsel", "Dallas - North", "+1 972.739.8644", "Steve.Allis@haynesboone.com", "allis-steven"),
    ("Brett Bostrom", "Counsel", "Denver", "+1 720.484.3715", "brett.bostrom@haynesboone.com", "bostrom-brett"),
    ("Andrew B Cohn", "Counsel", "Orange County", "+1 949.202.3068", "andrew.cohn@haynesboone.com", "cohn-andrew-b"),
    ("Sharon E. Crane", "Counsel", "Washington, D.C.", "+1 202.654.4544", "Sharon.Crane@haynesboone.com", "crane-sharon"),
    ("Rachel Davis", "Counsel", "Dallas - North", "+1 972.739.6904", "rachel.davis@haynesboone.com", "davis-rachel"),
    ("Brent Folsom", "Counsel", "Orange County", "+1 949.202.3013", "brent.folsom@haynesboone.com", "folsom-brent"),
    ("Caroline Fox", "Counsel", "Dallas", "+1 214.651.5262", "caroline.fox@haynesboone.com", "fox-caroline"),
    ("Marvin Glazer", "Counsel", "Palo Alto", "+1 650.687.8826", "Marvin.Glazer@haynesboone.com", "glazer-marvin"),
    ("Zachary Halbur", "Counsel", "Fort Worth|Dallas", "+1 817.347.6678", "zachary.halbur@haynesboone.com", "halbur-zachary"),
    ("Ryan Johnson", "Counsel", "Dallas - North", "+1 972.739.8664", "ryan.johnson@haynesboone.com", "johnson-ryan"),
    ("Daniel Kwok", "Counsel", "Orange County", "+1 949.202.3061", "daniel.kwok@haynesboone.com", "kwok-daniel"),
    ("Eric Li", "Counsel", "Dallas - North", "+1 972.739.6919", "eric.li@haynesboone.com", "li-eric"),
    ("Kelly Lyle", "Counsel", "Austin", "+1 512.867.8528", "kelly.lyle@haynesboone.com", "lyle-kelly"),
    ("Thomas E Moore|III", "Counsel", "Palo Alto", "+1 650.687.8829", "Thomas.Moore@haynesboone.com", "moore-thomas-e-iii"),
    ("Jeremy Jordan Neilson", "Counsel", "Dallas - North", "+1 972.739.8793", "jeremy.neilson@haynesboone.com", "neilson-jeremy-jordan"),
    ("Ian Rainey", "Counsel", "Denver", "+1 303.382.6202", "Ian.Rainey@haynesboone.com", "rainey-ian"),
    ("Michael Shenker", "Counsel", "Palo Alto", "+1 650.687.8857", "michael.shenker@haynesboone.com", "shenker-michael"),
    ("Hong Shi", "Counsel | Co-Chair - AI and Deep Learning Practice Group", "Austin", "+1 512.867.8440", "hong.shi@haynesboone.com", "shi-hong"),
    ("Dan Smith", "Counsel", "Dallas - North", "+1 972.739.8634", "Dan.Smith@haynesboone.com", "smith-dan"),
    ("Leanne Stendell", "Counsel", "Dallas", "+1 214.651.5424", "Leanne.Stendell@haynesboone.com", "stendell-leanne"),
    ("Michael Tobin", "Counsel", "Dallas", "+1 214.651.5195", "michael.tobin@haynesboone.com", "tobin-michael"),
    ("Evert Tu", "Counsel", "Orange County", "+1 949.202.3043", "evert.tu@haynesboone.com", "tu-evert"),
    ("Kelvin Varghese", "Counsel", "Houston|Dallas - North", "+1 972.739.6947", "kelvin.varghese@haynesboone.com", "varghese-kelvin"),
    ("Jay Yin", "Counsel", "Dallas - North", "+1 972.739.8653", "jay.yin@haynesboone.com", "yin-jay"),
    # ---- Associates ----
    ("Dirk Bernhardt", "Associate", "Dallas - North", "+1 972.739.8659", "dirk.bernhardt@haynesboone.com", "bernhardt-dirk"),
    ("Mallika Dargan", "Associate", "Dallas - North", "+1 972.739.8637", "Mallika.dargan@haynesboone.com", "dargan-mallika"),
    ("Braden Davies", "Associate", "Dallas", "+1 214.651.5381", "braden.davies@haynesboone.com", "davies-braden"),
    ("Lindsey Doncost", "Associate", "Orange County", "+1 949.202.3029", "Lindsey.Doncost@haynesboone.com", "doncost-lindsey"),
    ("Rachel Dorfner", "Associate", "Dallas - North", "+1 972.739.8645", "Rachel.Dorfner@haynesboone.com", "dorfner-rachel"),
    ("Akunna Ekeh", "Associate", "Dallas", "+1 214.651.5293", "Akunna.Ekeh@haynesboone.com", "ekeh-akunna"),
    ("Michelle Emeterio", "Associate", "Orange County", "+1 949.202.3042", "Michelle.Emeterio@haynesboone.com", "emeterio-michelle"),
    ("Dylan Freeman", "Associate", "Dallas", "+1 214.651.5185", "dylan.freeman@haynesboone.com", "freeman-dylan"),
    ("Marron Frith", "Associate", "Dallas", "+1 214.651.5147", "Marron.Frith@haynesboone.com", "frith-marron"),
    ("Sam Genovese", "Associate", "Dallas", "+1 214.651.5225", "Sam.Genovese@haynesboone.com", "genovese-sam"),
    ("Grant Gibson", "Associate", "Dallas", "+1 214.651.5063", "Grant.Gibson@haynesboone.com", "gibson-grant"),
    ("Kalyani Joshi", "Associate", "Washington, D.C.", "+1 202.654.4583", "kalyani.joshi@haynesboone.com", "joshi-kalyani"),
    ("Michael Lambert", "Associate", "Austin", "+1 512.867.8412", "Michael.Lambert@haynesboone.com", "lambert-michael"),
    ("Andrea Levenson", "Associate", "Orange County|San Francisco", "+1 949.202.3021", "andrea.levenson@haynesboone.com", "levenson-andrea"),
    ("Austin Lorch", "Associate", "Dallas - North", "+1 972.739.8624", "Austin.Lorch@haynesboone.com", "lorch-austin"),
    ("Preston Mason", "Associate", "Dallas", "+1 214.651.5352", "Preston.Mason@haynesboone.com", "mason-preston"),
    ("Savannah Olmstead", "Associate", "Dallas - North", "+1 972.739.8775", "savannah.olmstead@haynesboone.com", "olmstead-savannah"),
    ("Brooke Cohen Parker", "Associate", "San Antonio", "+1 210.978.7438", "brooke.parker@haynesboone.com", "parker-brooke-cohen"),
    ("Olivia Pesce", "Associate", "New York", "+1 212.835.4875", "olivia.pesce@haynesboone.com", "pesce-olivia"),
    ("Reid Pillifant", "Associate", "Austin", "+1 512.867.8436", "Reid.Pillifant@haynesboone.com", "pillifant-reid"),
    ("Jamie Raju", "Associate", "Dallas", "+1 214.651.5030", "jamie.raju@haynesboone.com", "raju-jamie"),
    ("Alyssa Rather", "Associate", "Dallas", "+1 214.651.5414", "Alyssa.Rather@haynesboone.com", "rather-alyssa"),
    ("Jereigha Robinson", "Associate", "Dallas", "+1 214.651.5282", "Jereigha.Robinson@haynesboone.com", "robinson-jereigha"),
    ("Abby Ryan", "Associate", "Dallas", "+1 214.651.5164", "Abby.Ryan@haynesboone.com", "ryan-abby"),
    ("Joshua Shetler", "Associate", "Dallas - North", "+1 972.739.8611", "joshua.shetler@haynesboone.com", "shetler-joshua"),
    ("Nicole Sims", "Associate", "Dallas", "+1 214.651.5053", "Nicole.Sims@haynesboone.com", "sims-nicole"),
    ("Dagim Tilahun", "Associate", "Washington, D.C.", "+1 202.654.4582", "dagim.tilahun@haynesboone.com", "tilahun-dagim"),
    ("Laura Vu", "Associate", "San Francisco|Washington, D.C.", "+1 415.293.8930", "Laura.Vu@haynesboone.com", "vu-laura"),
    ("Wade Witcher", "Associate", "Dallas", "+1 214.651.5319", "Wade.Witcher@haynesboone.com", "witcher-wade"),
    ("Victoria Yang", "Associate", "Shanghai", "+86 21.5117.8970", "Victoria.Yang@haynesboone.com", "yang-victoria"),
    ("Li Yang", "Associate", "Dallas - North", "+1 972.739.6934", "li.yang@haynesboone.com", "yang-li"),
    ("Barry Zhang", "Associate", "Dallas", "+1 214.651.5160", "Barry.Zhang@haynesboone.com", "zhang-barry"),
    # ---- Attorney ----
    ("Scott Benfield", "Attorney", "Washington, D.C.", "+1 202.654.4516", "scott.benfield@haynesboone.com", "benfield-scott"),
    # ---- Patent Agents / Scientific Advisors ----
    ("Michael Chen", "Senior Patent Agent", "Orange County", "+1 949.202.3069", "michael.chen@haynesboone.com", "chen-michael"),
    ("Wil McCarthy", "Senior Patent Agent", "Denver", "+1 303.382.6232", "wil.mccarthy@haynesboone.com", "mccarthy-wil"),
    ("Michael E. Ram\u00f3n|Ph.D.", "Senior Patent Agent", "Austin", "+1 512.867.8426", "michael.ramon@haynesboone.com", "ramon-phd-michael"),
    ("Iris Torres|Ph.D.", "Senior Patent Agent", "San Francisco", "+1 415.293.8929", "Iris.Torres@haynesboone.com", "torres-iris"),
    ("Noble C. Woo", "Senior Patent Agent", "Orange County|Palo Alto|San Francisco", "+1 949.202.3067", "Noble.Woo@haynesboone.com", "woo-noble"),
    ("Gemma He", "Patent Agent", "Dallas - North", "+1 972.739.6941", "Gemma.He@haynesboone.com", "he-gemma"),
    ("Sherry Huo", "Patent Agent", "Dallas - North", "+1 972.739.8643", "Sherry.Huo@haynesboone.com", "huo-yuchen"),
    ("Amy Xu", "Patent Agent", "Dallas - North", "+1 972.739.8647", "Amy.Xu@haynesboone.com", "xu-amy"),
    ("Linda Yen", "Patent Agent", "Palo Alto", "+1 650.687.8841", "Linda.Yen@haynesboone.com", "yen-linda"),
    ("Jinrong Yuan", "Patent Agent", "San Francisco", "+1 415.293.8926", "Jinrong.Yuan@haynesboone.com", "yuan-jinrong"),
    ("Sam Halprin", "Scientific Advisor", "Orange County", "+1 949.202.3072", "Samuel.Halprin@haynesboone.com", "halprin-sam"),
    ("Oliver Wang", "Scientific Advisor", "Dallas - North", "+1 972.739.8642", "oliver.wang@haynesboone.com", "wang-oliver"),
]

# Middle initials / name details verified against the People listing page (cards 1-20, which
# render full names) and against per-person VCARDs. The practice-page widget drops middle
# initials, so these restore them for the rows we could verify.
OVERRIDES = {
    "becker-jeffrey":   {"middle_name": "M."},   # listing: "Jeffrey M. Becker"
    "bell-david":       {"middle_name": "A."},   # listing: "David A. Bell"
    "bloom-jason":      {"middle_name": "P."},   # listing: "Jason P. Bloom"
    "bowser-jonathan":  {"middle_name": "R."},   # listing: "Jonathan R. Bowser"
    "colson-randall":   {"middle_name": "E."},   # listing: "Randall E. Colson"
    "ehmke-andrew":     {"middle_name": "S."},   # listing: "Andrew S. Ehmke"
    "bunch-nick":       {"first_name": "J. Nicholas", "middle_name": ""},  # vCard N:Bunch;J. Nicholas;
    "lowes-j-andrew":   {"first_name": "J. Andrew", "middle_name": ""},    # vCard N:Lowes;J. Andrew;
    "moore-thomas-e-iii": {"middle_name": "E.", "suffix": "III"},
    "ramon-phd-michael":  {"middle_name": "E.", "suffix": "Ph.D."},        # vCard FN: Michael E. Ramón
    "grant-angela":       {"suffix": "Ph.D."},   # published "Angela Grant, Ph.D."; vCard FN omits it
    "torres-iris":        {"suffix": "Ph.D."},   # published "Iris Torres, Ph.D."; vCard FN omits it
}

SUFFIX_RE = re.compile(r",?\s*(Ph\.D\.|P\.E\.|M\.D\.|J\.D\.|Jr\.|Sr\.|II|III|IV)\s*$", re.IGNORECASE)


def split_name(display):
    """Return (first, middle, last, suffix) from a published display name."""
    raw = display.strip().replace("*", "").strip()   # '*' = site footnote marker
    suffix = ""
    if "|" in raw:                                   # explicit suffix hint from vCard FN
        raw, suffix = raw.split("|", 1)
        raw, suffix = raw.strip(), suffix.strip()
        toks = raw.split()
        if len(toks) == 1: return "", "", toks[0], suffix
        if len(toks) == 2: return toks[0], "", toks[1], suffix
        return toks[0], " ".join(toks[1:-1]), toks[-1], suffix
    m = SUFFIX_RE.search(raw)
    if m:
        suffix = m.group(1).replace("Ph.D.", "Ph.D.").strip()
        raw = raw[: m.start()].strip().rstrip(",").strip()
    toks = raw.split()
    if len(toks) == 1:
        return "", "", toks[0], suffix
    if len(toks) == 2:
        return toks[0], "", toks[1], suffix
    # 3+ tokens -> first, middle (all between), last
    return toks[0], " ".join(toks[1:-1]), toks[-1], suffix


def main():
    rows = []
    for display, title, offices, phone, email, slug in RAW:
        first, middle, last, suffix = split_name(display)
        ov = OVERRIDES.get(slug, {})
        first = ov.get("first_name", first)
        middle = ov.get("middle_name", middle)
        last = ov.get("last_name", last)
        suffix = ov.get("suffix", suffix)
        off_list = [o.strip() for o in offices.split("|") if o.strip()]
        rows.append({
            "slug": slug,
            "display_name": display,
            "first_name": first,
            "middle_name": middle,
            "last_name": last,
            "suffix": suffix,
            "email": email,
            "title": title,
            "office": off_list[0],
            "offices": off_list,
            "phone": phone,
            "profile_url": f"{BASE}/people/{slug}",
            "vcard_url": f"{BASE}/people/{slug}.vcf",
            "email_source": "practice_page_related_people",
        })

    # de-dup by email, preserving order
    seen, uniq = set(), []
    for r in rows:
        if r["email"].lower() in seen:
            print(f"!! DUPLICATE EMAIL: {r['email']} ({r['display_name']})")
            continue
        seen.add(r["email"].lower())
        uniq.append(r)

    with open("haynesboone_ip_people.json", "w", encoding="utf-8") as f:
        json.dump(uniq, f, indent=2, ensure_ascii=False)

    cols = ["First Name", "Middle", "Last Name", "Suffix", "Email", "Title", "Office", "Profile URL"]
    with open("haynesboone_ip_people.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r in uniq:
            w.writerow([r["first_name"], r["middle_name"], r["last_name"], r["suffix"],
                        r["email"], r["title"], r["office"], r["profile_url"]])

    with open("haynesboone_ip_contacts.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["First Name", "Last Name", "Email"])
        for r in uniq:
            w.writerow([r["first_name"], r["last_name"], r["email"]])

    # ---- QA ----
    print(f"rows: {len(uniq)}  (target 121)")
    blanks = [(r["display_name"], k) for r in uniq for k in
              ("first_name", "last_name", "email", "title", "office", "profile_url") if not r[k]]
    print(f"blank required fields: {len(blanks)} {blanks if blanks else ''}")
    bad = [r["email"] for r in uniq if not re.fullmatch(r"[^@\s]+@haynesboone\.com", r["email"])]
    print(f"non-conforming emails: {len(bad)} {bad if bad else ''}")
    titles = {}
    for r in uniq:
        base = r["title"].split("|")[0].strip()
        titles[base] = titles.get(base, 0) + 1
    print("title breakdown:", dict(sorted(titles.items(), key=lambda kv: -kv[1])))
    offs = {}
    for r in uniq:
        offs[r["office"]] = offs.get(r["office"], 0) + 1
    print("primary office breakdown:", dict(sorted(offs.items(), key=lambda kv: -kv[1])))
    multi = [r["display_name"] for r in uniq if len(r["offices"]) > 1]
    print(f"multi-office people: {len(multi)}")
    sufs = [r for r in uniq if r["suffix"]]
    print(f"with suffix: {len(sufs)} -> {[ (r['display_name'], r['suffix']) for r in sufs ]}")
    mids = [r for r in uniq if r["middle_name"]]
    print(f"with middle name/initial: {len(mids)}")


if __name__ == "__main__":
    main()
