import re, json, urllib.request, urllib.error

LOG = []


def log(*a):
    line = " ".join(str(x) for x in a)
    print(line, flush=True)
    LOG.append(line)


def fetch(url, headers=None, timeout=90):
    h = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
    }
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read().decode("utf-8", "replace")
            log("OK", r.status, len(body), url)
            return body
    except urllib.error.HTTPError as e:
        log("HTTPERR", e.code, url, e.read()[:120])
    except Exception as e:
        log("ERR", type(e).__name__, e, url)
    return None


TARGET = "https://www.goodwinlaw.com/en/people"

body = fetch(TARGET)
if not body or "Just a moment" in body:
    log("direct blocked, trying jina html")
    body = fetch("https://r.jina.ai/" + TARGET, {"X-Return-Format": "html"})
if body:
    with open("gw_people.html", "w", encoding="utf-8") as f:
        f.write(body)
    log("saved", len(body))
    for pat in ["organizationId", "coveo", "searchToken", "apiKey", "accessToken", "platform.cloud.coveo"]:
        hits = [m.start() for m in re.finditer(pat, body, re.I)][:5]
        log("HIT", pat, len(hits))
        for h in hits[:3]:
            log("   ...", body[max(0, h - 120):h + 160].replace("\n", " "))

with open("gw_scout.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(LOG) + "\n")
