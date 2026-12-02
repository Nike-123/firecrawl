import json, urllib.request, urllib.error

ORG="goodwinprocterllpproduction1jcg87w64"; TOKEN="xx0633259e-3d85-469c-93d5-14279c298d19"
URL=f"https://platform.cloud.coveo.com/rest/search/v2?organizationId={ORG}"
LOG=[]
def log(*a):
    s=" ".join(str(x) for x in a); print(s,flush=True); LOG.append(s)
def search(p):
    req=urllib.request.Request(URL,data=json.dumps(p).encode(),
        headers={"Authorization":f"Bearer {TOKEN}","Content-Type":"application/json","Accept":"application/json","User-Agent":"Mozilla/5.0 Chrome/120"})
    try:
        with urllib.request.urlopen(req,timeout=60) as r: return json.loads(r.read().decode())
    except urllib.error.HTTPError as e: log("HTTPERR",e.code,str(e.read()[:300]))
    except Exception as e: log("ERR",type(e).__name__,str(e)[:200])
    return None

for q in ["intellectual property","patent","trademark"]:
    r=search({"q":q,"numberOfResults":1,"searchHub":"GoodwinMainSearch","aq":'@itemtype=="People"'})
    if r: log("COUNT",q,r.get("totalCount"),r.get("totalCountFiltered"))

r=search({"q":"","numberOfResults":3,"searchHub":"GoodwinMainSearch","aq":'@itemtype=="People"'})
if r:
    log("ALL PEOPLE", r.get("totalCount"))
    json.dump(r,open("gw_probe.json","w"),indent=1)
    raw=r["results"][0].get("raw",{})
    log("ALL RAW KEYS", sorted(raw.keys()))
    for k,v in raw.items():
        if isinstance(v,(str,int)) and len(str(v))<160:
            log("  F",k,"=",v)
with open("gw_scout.txt","w",encoding="utf-8") as f: f.write("\n".join(LOG)+"\n")
