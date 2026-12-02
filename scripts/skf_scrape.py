import json, urllib.request, urllib.parse
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"
LOG=[]
def log(*a):
    s=" ".join(str(x) for x in a); print(s,flush=True); LOG.append(s)
API="https://www.sternekessler.com/wp-json/sternekessler-api/v1/professionals/items"
e=urllib.parse.quote(API,safe="")
tests={
 "allorigins_get":f"https://api.allorigins.win/get?url={e}",
 "cors_lol":f"https://api.cors.lol/?url={e}",
 "corsfix":f"https://proxy.corsfix.com/?{e}",
 "corsworkers":f"https://test.cors.workers.dev/?{e}",
 "isomorphic":f"https://cors.isomorphic-git.org/{API}",
 "cors_eu":f"https://cors.eu.org/{API}",
 "yacdn":f"https://yacdn.org/proxy/{API}",
 "thingproxy2":f"https://api.scraperapi.com?url={e}",
 "jina":f"https://r.jina.ai/{API}",
 "translate_goog":API.replace("https://www.sternekessler.com","https://www-sternekessler-com.translate.goog")+"?_x_tr_sl=en&_x_tr_tl=es&_x_tr_hl=en",
 "12ft":f"https://12ft.io/proxy?q={e}",
 "corsproxy_org":f"https://corsproxy.org/?{e}",
}
for name,u in tests.items():
    try:
        req=urllib.request.Request(u,headers={"User-Agent":UA,"Accept":"*/*"})
        with urllib.request.urlopen(req,timeout=60) as r:
            b=r.read().decode("utf-8","replace")
            ok = '"items"' in b
            log(name, r.status, len(b), "HAS_ITEMS", ok, b[:120].replace("\n"," "))
            if ok:
                open("skf_proxy_ok.txt","w",encoding="utf-8").write(b)
                open("skf_proxy_name.txt","w",encoding="utf-8").write(name)
                break
    except Exception as ex:
        log(name,"FAIL",type(ex).__name__,str(ex)[:80])
with open("skf_scout.txt","w",encoding="utf-8") as f: f.write("\n".join(LOG)+"\n")
