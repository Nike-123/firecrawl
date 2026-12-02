import json, urllib.request, urllib.error
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
LOG=[]
def log(*a):
    s=" ".join(str(x) for x in a); print(s,flush=True); LOG.append(s)
def get(url, hdr=None):
    h={"User-Agent":UA,"Accept":"*/*"}
    if hdr: h.update(hdr)
    try:
        req=urllib.request.Request(url,headers=h)
        with urllib.request.urlopen(req,timeout=60) as r:
            b=r.read().decode("utf-8","replace")
            log("OK",r.status,len(b),url)
            return b
    except urllib.error.HTTPError as e:
        log("HTTPERR",e.code,url,str(e.read()[:100]))
    except Exception as e:
        log("ERR",type(e).__name__,str(e)[:100],url)
    return None

urls=[
 "https://www.sternekessler.com/wp-json/",
 "https://www.sternekessler.com/wp-json/wp/v2/professionals?per_page=5",
 "https://www.sternekessler.com/wp-json/skf/v1/professionals",
 "https://www.sternekessler.com/wp-json/skf/v1/professionals?page=1",
 "https://www.sternekessler.com/professionals/",
]
for u in urls:
    b=get(u)
    if b: log("HEAD", b[:300].replace("\n"," "))
with open("skf_scout.txt","w",encoding="utf-8") as f: f.write("\n".join(LOG)+"\n")
