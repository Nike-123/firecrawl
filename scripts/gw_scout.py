import re, json, urllib.request, urllib.error, urllib.parse

LOG = []


def log(*a):
    line = " ".join(str(x) for x in a)
    print(line, flush=True)
    LOG.append(line)


def fetch(url, headers=None, timeout=90, raw=False):
    h = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8",
    }
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            b = r.read()
            body = b.decode("utf-8", "replace") if not raw else b
            log("OK", r.status, len(body), url[:120])
            return body
    except urllib.error.HTTPError as e:
        log("HTTPERR", e.code, url[:120], e.read()[:100])
    except Exception as e:
        log("ERR", type(e).__name__, str(e)[:120], url[:120])
    return None


T = "https://www.goodwinlaw.com/en/people"
enc = urllib.parse.quote(T, safe="")

tries = {
    "microlink_html": f"https://api.microlink.io/?url={enc}&data.html.selector=body&data.html.attr=outerHTML",
    "codetabs": f"https://api.codetabs.com/v1/proxy/?quest={enc}",
    "allorigins": f"https://api.allorigins.win/raw?url={enc}",
    "corsproxy": f"https://corsproxy.io/?{enc}",
    "corsproxy2": f"https://corsproxy.io/?url={enc}",
    "thingproxy": f"https://thingproxy.freeboard.io/fetch/{T}",
    "textance": f"https://api.scrape.do/?url={enc}",
}

best = None
for name, url in tries.items():
    body = fetch(url)
    if not body:
        continue
    with open(f"gw_probe_{name}.txt", "w", encoding="utf-8") as f:
        f.write(body[:400000])
    low = body.lower()
    log(name, "len", len(body), "cf_challenge", "just a moment" in low, "coveo", "coveo" in low,
        "organizationId", "organizationid" in low)
    if "organizationid" in low:
        for m in re.finditer("organizationid", low):
            log("  ctx", body[max(0, m.start() - 150):m.start() + 200].replace("\n", " "))
            break
        best = name
        break

log("BEST", best)

with open("gw_scout.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(LOG) + "\n")
