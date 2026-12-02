import json, re, urllib.request, urllib.error, urllib.parse
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
LOG=[]
def log(*a):
    s=" ".join(str(x) for x in a); print(s,flush=True); LOG.append(s)
def ml(url, sel="body", attr="outerHTML"):
    q=urllib.parse.quote(url,safe="")
    u=f"https://api.microlink.io/?url={q}&data.x.selector={sel}&data.x.attr={attr}&meta=false"
    try:
        req=urllib.request.Request(u,headers={"User-Agent":UA})
        with urllib.request.urlopen(req,timeout=120) as r:
            d=json.loads(r.read().decode())
        log("ML",d.get("status"),url)
        return (d.get("data") or {}).get("x") or ""
    except Exception as e:
        log("MLERR",type(e).__name__,str(e)[:120],url); return ""

page=ml("https://www.sternekessler.com/professionals/","html","outerHTML")
if page:
    open("skf_page.html","w",encoding="utf-8").write(page)
    log("PAGE len",len(page))
    for pat in ["wp-json","admin-ajax","graphql","/api/","skf","professionals"]:
        hits=[m.start() for m in re.finditer(pat,page,re.I)][:4]
        log("PAT",pat,len([m for m in re.finditer(pat,page,re.I)]))
        for h in hits[:2]:
            log("   ctx",page[max(0,h-160):h+180].replace("\n"," "))
    srcs=re.findall(r'<script[^>]+src="([^"]+)"',page)
    log("SCRIPTS",len(srcs))
    for s in srcs[:25]: log("  S",s)
with open("skf_scout.txt","w",encoding="utf-8") as f: f.write("\n".join(LOG)+"\n")
