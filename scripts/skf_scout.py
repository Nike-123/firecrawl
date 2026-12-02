import json, re, urllib.request, urllib.parse
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"
LOG=[]
def log(*a):
    s=" ".join(str(x) for x in a); print(s,flush=True); LOG.append(s)
def ml(url, sel="body", attr="textContent"):
    q=urllib.parse.quote(url,safe="")
    u=f"https://api.microlink.io/?url={q}&data.x.selector={sel}&data.x.attr={attr}&meta=false"
    try:
        req=urllib.request.Request(u,headers={"User-Agent":UA})
        with urllib.request.urlopen(req,timeout=150) as r:
            d=json.loads(r.read().decode())
        v=(d.get("data") or {}).get("x") or ""
        log("ML",d.get("status"),len(v),url)
        return v
    except Exception as e:
        log("MLERR",type(e).__name__,str(e)[:120],url); return ""

js=ml("https://www.sternekessler.com/app/themes/sternekessler/dist/main.js")
if js:
    open("skf_main.js","w",encoding="utf-8").write(js)
    for pat in ["wp-json","ajax","api/","professionals"]:
        idxs=[m.start() for m in re.finditer(pat,js,re.I)][:6]
        log("PAT",pat,len(idxs))
        for i in idxs[:4]:
            log("   ",js[max(0,i-140):i+160].replace("\n"," "))

root=ml("https://www.sternekessler.com/wp-json/","body","textContent")
if root:
    open("skf_wpjson.txt","w",encoding="utf-8").write(root)
    log("ROUTES head", root[:800].replace("\n"," "))
with open("skf_scout.txt","w",encoding="utf-8") as f: f.write("\n".join(LOG)+"\n")
