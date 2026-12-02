import re, time, html, json, sys, urllib.request, urllib.error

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
                log("OK", r.status, len(body), url)
                return body
        except urllib.error.HTTPError as e:
            log("HTTPERR", e.code, url)
        except Exception as e:
            log("ERR", type(e).__name__, e, url)
        time.sleep(2 + 2 * i)
    return None


FILTERS = {
    "Intellectual Property": "https://www.orrick.com/en/People?p=Intellectual+Property&t=personnel",
    "Trademark, Copyright & Media": "https://www.orrick.com/People?p=Trademark%252c%2BCopyright%2B%2526%2BMedia&t=personnel",
}

first = get(FILTERS["Intellectual Property"] + "&pg=1")
if first:
    with open("orrick_page1.html", "w", encoding="utf-8") as f:
        f.write(first)
    log("mailto_count", first.count("mailto:"))
    log("h3_count", len(re.findall(r"<h3", first)))
    m = re.search(r"([\d,]+)\s+items matching", first)
    log("items_matching", m.group(1) if m else "NONE")
    with open("orrick_debug.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(DEBUG) + "\n")
    sys.exit(0)

with open("orrick_debug.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(DEBUG) + "\n")
sys.exit(1)
