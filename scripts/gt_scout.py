import re, urllib.request, urllib.error, urllib.parse
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
LOG=[]
def log(*a):
    s=" ".join(str(x) for x in a); print(s,flush=True); LOG.append(s)
def get(u,t=60):
    try:
        req=urllib.request.Request(u,headers={"User-Agent":UA,"Accept":"text/html,application/xhtml+xml","Accept-Language":"en-US,en;q=0.9"})
        with urllib.request.urlopen(req,timeout=t) as r:
            b=r.read().decode("utf-8","replace")
            log("OK",r.status,len(b),u[:110]); return b
    except urllib.error.HTTPError as e:
        log("HTTPERR",e.code,u[:110],str(e.read()[:80]))
    except Exception as e:
        log("ERR",type(e).__name__,str(e)[:100],u[:110])
    return None

SVC="e9daf62b-974d-49e8-bca3-27df9df74c97|736f7526-b67e-46e9-a395-e74ff5a786bf|a5d426ac-5dff-44fe-953b-556e7edadaa3|983073e9-f02b-42cd-a13f-a0f182735be9"
base="https://www.gtlaw.com/en/professionals?services="+urllib.parse.quote(SVC, safe="")
p1=get(base)
if p1:
    open("gt_p1.html","w",encoding="utf-8").write(p1)
    m=re.search(r"Results\s*(\d+)", p1)
    log("RESULTS", m.group(1) if m else "?")
    log("emails", len(set(re.findall(r"[A-Za-z0-9._%+\-]+@gtlaw\.com", p1))))
    log("cards", p1.count("professionals/"))
    for pat in ["ViewMore","view-more","loadmore","load-more","page=","data-page","ajax"]:
        log("PAT",pat,p1.lower().count(pat.lower()))
for suffix in ["&page=2","&p=2","&pg=2","&currentPage=2"]:
    b=get(base+suffix)
    if b:
        log("suffix",suffix,"emails",len(set(re.findall(r"[A-Za-z0-9._%+\-]+@gtlaw\.com", b))))
with open("gt_scout.txt","w",encoding="utf-8") as f: f.write("\n".join(LOG)+"\n")
