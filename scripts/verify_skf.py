import csv, json, re, time, urllib.request, urllib.parse
LOG=[]
def log(*a):
    s=" ".join(str(x) for x in a); print(s,flush=True); LOG.append(s)
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"
def get(u, timeout=25):
    req=urllib.request.Request(u, headers={"User-Agent":UA,"Accept":"application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())

rows=list(csv.reader(open("skf_ip_people.csv")))[1:]
EMAIL_RE=re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
syntax_bad=[e for _,_,e in rows if not EMAIL_RE.match(e)]
log("total", len(rows), "syntax_bad", len(syntax_bad), syntax_bad[:5])

# MX check via Google public DNS
domains=sorted({e.split("@")[1] for _,_,e in rows})
for d in domains:
    try:
        j=get("https://dns.google/resolve?name=%s&type=MX"%urllib.parse.quote(d))
        mx=[a["data"] for a in j.get("Answer",[]) if a.get("type")==15]
        log("MX", d, len(mx), mx[:3])
    except Exception as ex:
        log("MXERR", d, type(ex).__name__, str(ex)[:100])

# pingutil validation (free, no key)
res={}
ok=bad=unknown=0
for i,(fn,ln,e) in enumerate(rows):
    try:
        j=get("https://api.eva.pingutil.com/email?email="+urllib.parse.quote(e))
        d=j.get("data") or {}
        res[e]={"status":j.get("status"),"deliverable":d.get("deliverable"),"disposable":d.get("disposable"),
                "domain":d.get("domain"),"reason":d.get("reason"),"syntax":d.get("syntax"),
                "role":d.get("role_account")}
        if d.get("deliverable") is True: ok+=1
        elif d.get("deliverable") is False: bad+=1
        else: unknown+=1
    except Exception as ex:
        res[e]={"error":type(ex).__name__,"msg":str(ex)[:80]}
        unknown+=1
    if i%25==0: log("checked",i,"ok",ok,"bad",bad,"unknown",unknown)
    time.sleep(0.35)
log("FINAL ok",ok,"bad",bad,"unknown",unknown)
json.dump(res, open("skf_verify.json","w"), indent=1)
with open("skf_verify.txt","w",encoding="utf-8") as f:
    for e,v in res.items():
        f.write("%s|%s|%s|%s\n"%(e, v.get("deliverable"), v.get("disposable"), v.get("reason") or v.get("error")))
with open("skf_verify_log.txt","w",encoding="utf-8") as f: f.write("\n".join(LOG)+"\n")
