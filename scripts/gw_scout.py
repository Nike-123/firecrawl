import re, json, urllib.request, urllib.error, urllib.parse

LOG = []
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"


def log(*a):
    line = " ".join(str(x) for x in a)
    print(line, flush=True)
    LOG.append(line)


def fetch(url, headers=None, timeout=120):
    h = {"User-Agent": UA, "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8"}
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read().decode("utf-8", "replace")
            log("OK", r.status, len(body), url[:140])
            return body
    except urllib.error.HTTPError as e:
        log("HTTPERR", e.code, url[:140], e.read()[:100])
    except Exception as e:
        log("ERR", type(e).__name__, str(e)[:120], url[:140])
    return None


T = urllib.parse.quote("https://www.goodwinlaw.com/en/people", safe="")
ml = fetch(f"https://api.microlink.io/?url={T}&data.head.selector=head&data.head.attr=outerHTML&data.body.selector=body&data.body.attr=outerHTML")
if ml:
    open("gw_probe_head.json", "w", encoding="utf-8").write(ml)
    try:
        d = json.loads(ml)
        head = (d.get("data") or {}).get("head") or ""
        log("HEAD len", len(head))
        srcs = re.findall(r'<script[^>]+src="([^"]+)"', head)
        log("SCRIPTS", len(srcs))
        for s in srcs:
            log("  S", s)
        for pat in ["organizationId", "coveo", "COVEO", "searchToken", "apiKey"]:
            if pat.lower() in head.lower():
                i = head.lower().find(pat.lower())
                log("HIT", pat, head[max(0, i - 200):i + 300].replace("\n", " "))
    except Exception as e:
        log("PARSE ERR", e)

with open("gw_scout.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(LOG) + "\n")
