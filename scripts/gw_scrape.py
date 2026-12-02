import json, urllib.request, urllib.error

ORG = "goodwinprocterllpproduction1jcg87w64"
TOKEN = "xx0633259e-3d85-469c-93d5-14279c298d19"
URL = f"https://platform.cloud.coveo.com/rest/search/v2?organizationId={ORG}"
LOG = []
def log(*a):
    s=" ".join(str(x) for x in a); print(s, flush=True); LOG.append(s)

def search(payload):
    req = urllib.request.Request(URL, data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {TOKEN}", "Content-Type":"application/json",
                 "Accept":"application/json","User-Agent":"Mozilla/5.0 Chrome/120"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        log("HTTPERR", e.code, str(e.read()[:300]))
    except Exception as e:
        log("ERR", type(e).__name__, str(e)[:200])
    return None

r = search({"q":"","numberOfResults":1,"searchHub":"GoodwinMainSearch",
            "facets":[{"field":"objecttype","numberOfValues":30},
                      {"field":"itemtype","numberOfValues":30},
                      {"field":"systype","numberOfValues":30},
                      {"field":"alltemplates","numberOfValues":30},
                      {"field":"filetype","numberOfValues":20}]})
if r:
    for f in r.get("facets", []):
        log("FACET", f.get("field"), [(v.get("value"), v.get("numberOfResults")) for v in f.get("values", [])][:15])

r2 = search({"q":"Kingsley Taft","numberOfResults":30,"searchHub":"GoodwinMainSearch"})
if r2:
    json.dump(r2, open("gw_probe.json","w"), indent=1)
    for res in r2.get("results", []):
        if "/people/" in (res.get("clickUri") or ""):
            log("PERSON title", res.get("title"), res.get("clickUri"))
            log("RAW", json.dumps(res.get("raw"), indent=1)[:4000])
            break
    else:
        log("no person result; first uri", r2.get("results",[{}])[0].get("clickUri"))

with open("gw_scout.txt","w",encoding="utf-8") as f:
    f.write("\n".join(LOG)+"\n")
