import re, json, urllib.request, urllib.error

LOG = []
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

def log(*a):
    line = " ".join(str(x) for x in a)
    print(line, flush=True); LOG.append(line)

def fetch(url, timeout=120):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        log("HTTPERR", e.code, url[:120]); 
    except Exception as e:
        log("ERR", type(e).__name__, str(e)[:100], url[:120])
    return None

chunks = [
 "https://www.goodwinlaw.com/_next/static/chunks/main-265d2cdceeb947f7.js",
 "https://www.goodwinlaw.com/_next/static/chunks/pages/_app-9d26e8a37338bcb3.js",
 "https://www.goodwinlaw.com/_next/static/chunks/586-b33f9ca980867ee2.js",
 "https://www.goodwinlaw.com/_next/static/chunks/3654-d9d37f74980378f1.js",
 "https://www.goodwinlaw.com/_next/static/chunks/3277-dfb7f8c19246dacc.js",
 "https://www.goodwinlaw.com/_next/static/chunks/pages/%5B%5B...path%5D%5D-e591dc7b43ee3624.js",
]
for c in chunks:
    b = fetch(c)
    if not b:
        continue
    low = b.lower()
    log("chunk", c.split('/')[-1], len(b), "coveo", low.count("coveo"), "orgid", low.count("organizationid"), "searchtoken", low.count("searchtoken"))
    for pat in ["organizationid", "searchtoken", "platform.cloud.coveo", "coveoapi", "apikey"]:
        i = low.find(pat)
        if i > 0:
            log("   CTX", pat, b[max(0,i-200):i+260].replace("\n"," "))

with open("gw_scout.txt","w",encoding="utf-8") as f:
    f.write("\n".join(LOG)+"\n")
