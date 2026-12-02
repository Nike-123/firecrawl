import json, urllib.request, urllib.parse, re
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"
LOG=[]
def log(*a):
    s=" ".join(str(x) for x in a); print(s,flush=True); LOG.append(s)

API="https://www.sternekessler.com/wp-json/sternekessler-api/v1/professionals/items"

def via_ml(sel, attr):
    q=urllib.parse.quote(API, safe="")
    u=f"https://api.microlink.io/?url={q}&data.x.selector={urllib.parse.quote(sel)}&data.x.attr={attr}&meta=false"
    try:
        req=urllib.request.Request(u, headers={"User-Agent":UA})
        with urllib.request.urlopen(req, timeout=150) as r:
            d=json.loads(r.read().decode())
        v=(d.get("data") or {}).get("x")
        log("ML", sel, attr, d.get("status"), "len", len(v or ""))
        return v or ""
    except Exception as e:
        log("MLERR", sel, attr, type(e).__name__, str(e)[:120]); return ""

for sel, attr in [("body","textContent"),("body","innerText"),("pre","textContent")]:
    v = via_ml(sel, attr)
    if len(v) > 1000:
        try:
            data = json.loads(v)
            items = data.get("items") or []
            log("PARSED", len(items))
            with open("skf_raw.json","w",encoding="utf-8") as f: json.dump(data,f)
            with open("skf_raw.txt","w",encoding="utf-8") as f:
                for it in items:
                    f.write("%s|%s|%s|%s|%s\n"%(it.get("name",""),it.get("email",""),it.get("position",""),it.get("phone",""),it.get("permalink","")))
            break
        except Exception as e:
            log("PARSEFAIL", type(e).__name__, str(e)[:120], v[:200])

with open("skf_scout.txt","w",encoding="utf-8") as f: f.write("\n".join(LOG)+"\n")
