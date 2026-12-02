import re, time, html, sys, urllib.request, urllib.error

HDRS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

DEBUG = []


def log(*a):
    line = " ".join(str(x) for x in a)
    print(line, flush=True)
    DEBUG.append(line)


def get(url, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=HDRS)
            with urllib.request.urlopen(req, timeout=60) as r:
                body = r.read().decode("utf-8", "replace")
                return body
        except urllib.error.HTTPError as e:
            log("HTTPERR", e.code, url)
        except Exception as e:
            log("ERR", type(e).__name__, e, url)
        time.sleep(2 + 2 * i)
    return None


def cfdecode(h):
    h = h.strip()
    if len(h) < 4:
        return None
    try:
        key = int(h[:2], 16)
        return "".join(chr(int(h[i:i + 2], 16) ^ key) for i in range(2, len(h), 2))
    except ValueError:
        return None


def parse(page):
    out = []
    for art in re.findall(r'<article class="bio">(.*?)</article>', page, re.S):
        m = re.search(r"<h3>\s*<a[^>]*>(.*?)</a>", art, re.S)
        if not m:
            continue
        name = re.sub(r"<small>.*?</small>", "", m.group(1), flags=re.S)
        name = html.unescape(re.sub(r"<[^>]+>", " ", name))
        name = re.sub(r"\s+", " ", name).strip()
        if not name:
            continue
        emails = [e for e in (cfdecode(x) for x in re.findall(r'data-cfemail="([0-9a-fA-F]+)"', art)) if e]
        # fall back to plain mailto if present
        emails += [e.strip() for e in re.findall(r'mailto:([^"\'?>]+)', art)]
        emails = sorted(set(emails))
        if emails:
            out.append((name, emails[0]))
        else:
            out.append((name, ""))
    return out


FILTERS = {
    "Intellectual Property": "https://www.orrick.com/en/People?p=Intellectual+Property&t=personnel",
    "Trademark, Copyright & Media": "https://www.orrick.com/People?p=Trademark%252c%2BCopyright%2B%2526%2BMedia&t=personnel",
}

rows = []
for label, base in FILTERS.items():
    total = None
    for pg in range(1, 30):
        page = get(f"{base}&pg={pg}")
        if not page:
            log(label, "pg", pg, "FETCH FAILED")
            break
        if total is None:
            m = re.search(r"([\d,]+)\s+items matching", page)
            total = m.group(1) if m else "?"
        cards = parse(page)
        log(label, "pg", pg, "total", total, "cards", len(cards))
        if not cards:
            break
        for name, email in cards:
            rows.append((name, email, label))
        time.sleep(0.3)

with open("orrick_raw.txt", "w", encoding="utf-8") as f:
    for name, email, label in rows:
        f.write(f"{name}|{email}|{label}\n")

emails = [r[1].lower() for r in rows if r[1]]
log("TOTAL", len(rows), "with_email", len(emails), "unique_emails", len(set(emails)), "no_email", sum(1 for r in rows if not r[1]))

with open("orrick_debug.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(DEBUG) + "\n")
