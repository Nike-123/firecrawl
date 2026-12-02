import re, json, urllib.request, urllib.error, ssl

HDRS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

OUT = []


def log(*a):
    line = " ".join(str(x) for x in a)
    print(line, flush=True)
    OUT.append(line)


def get(url, extra=None, data=None):
    h = dict(HDRS)
    if extra:
        h.update(extra)
    req = urllib.request.Request(url, headers=h, data=data)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            body = r.read().decode("utf-8", "replace")
            log("OK", r.status, len(body), url)
            return body
    except urllib.error.HTTPError as e:
        log("HTTPERR", e.code, url, e.read()[:300])
    except Exception as e:
        log("ERR", type(e).__name__, e, url)
    return None


page = get("https://www.goodwinlaw.com/en/people")
if page:
    open("gw_people.html", "w", encoding="utf-8").write(page)
    for pat in [r"organizationId[\"'\s:=]+([A-Za-z0-9_-]{6,})",
                r"coveo[^\n]{0,200}",
                r"access_token[\"'\s:=]+([^\s\"',]{10,})",
                r"apiKey[\"'\s:=]+([^\s\"',]{10,})",
                r"searchHub[\"'\s:=]+([^\s\"',]{3,})",
                r"[\w.-]*coveo[\w./-]*\.js"]:
        hits = re.findall(pat, page, re.I)
        log("PAT", pat, "->", json.dumps(hits[:10])[:600])

    scripts = re.findall(r'<script[^>]+src="([^"]+)"', page)
    log("SCRIPTS", len(scripts))
    for s in scripts:
        log("SCRIPT", s)

with open("gw_scout.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(OUT) + "\n")
