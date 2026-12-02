import re, json, urllib.request, urllib.error, urllib.parse

LOG = []
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

def log(*a):
    line = " ".join(str(x) for x in a)
    print(line, flush=True); LOG.append(line)

def fetch(url, timeout=180):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json,*/*"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        log("HTTPERR", e.code, url[:130])
    except Exception as e:
        log("ERR", type(e).__name__, str(e)[:100], url[:130])
    return None

def ml(url):
    q = urllib.parse.quote(url, safe="")
    r = fetch(f"https://api.microlink.io/?url={q}&data.body.selector=body&data.body.attr=textContent&meta=false")
    if not r:
        return None
    try:
        d = json.loads(r)
    except Exception:
        return None
    body = (d.get("data") or {}).get("body")
    log("ml ok?", d.get("status"), url.split('/')[-1], "len", len(body or ""))
    return body

targets = [
 "https://www.goodwinlaw.com/_next/static/chunks/pages/_app-9d26e8a37338bcb3.js",
 "https://www.goodwinlaw.com/_next/static/chunks/pages/%5B%5B...path%5D%5D-e591dc7b43ee3624.js",
]
alljs = ""
for t in targets:
    b = ml(t)
    if b:
        alljs += "\n/*=== %s ===*/\n" % t + b
        low = b.lower()
        for pat in ["organizationid", "searchtoken", "coveo", "platform.cloud.coveo", "access_token"]:
            i = low.find(pat)
            if i > 0:
                log("CTX", t.split('/')[-1], pat, b[max(0,i-250):i+300].replace("\n"," "))
if alljs:
    open("gw_alljs.txt","w",encoding="utf-8").write(alljs)
with open("gw_scout.txt","w",encoding="utf-8") as f:
    f.write("\n".join(LOG)+"\n")
