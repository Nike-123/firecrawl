import json, urllib.request, urllib.error

ORG = "goodwinprocterllpproduction1jcg87w64"
TOKEN = "xx0633259e-3d85-469c-93d5-14279c298d19"
URL = f"https://platform.cloud.coveo.com/rest/search/v2?organizationId={ORG}"

LOG = []
def log(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.append(s)

def search(payload):
    req = urllib.request.Request(URL, data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json",
                 "Accept": "application/json",
                 "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        log("HTTPERR", e.code, e.read()[:400])
    except Exception as e:
        log("ERR", type(e).__name__, str(e)[:200])
    return None

probes = [
    {"q": "patent", "numberOfResults": 5, "searchHub": "GoodwinMainSearch"},
    {"q": "patent", "numberOfResults": 5, "searchHub": "GoodwinMainSearch", "aq": '@objecttype=="People"'},
    {"q": "", "numberOfResults": 5, "searchHub": "GoodwinMainSearch", "aq": '@objecttype=="People"'},
]
for i, p in enumerate(probes):
    r = search(p)
    if not r:
        continue
    log("PROBE", i, "total", r.get("totalCount"), r.get("totalCountFiltered"))
    for res in r.get("results", [])[:2]:
        log("  title", res.get("title"))
        log("  uri", res.get("clickUri"))
        log("  rawkeys", sorted((res.get("raw") or {}).keys())[:60])
        raw = res.get("raw") or {}
        for k in ["objecttype", "email", "practices", "practiceareas", "firstname", "lastname", "title"]:
            if k in raw:
                log("   ", k, "=", str(raw[k])[:200])

with open("gw_scout.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(LOG) + "\n")
