import json, time, urllib.request, urllib.error

ORG="goodwinprocterllpproduction1jcg87w64"; TOKEN="xx0633259e-3d85-469c-93d5-14279c298d19"
URL=f"https://platform.cloud.coveo.com/rest/search/v2?organizationId={ORG}"
LOG=[]
def log(*a):
    s=" ".join(str(x) for x in a); print(s,flush=True); LOG.append(s)
def search(p):
    for attempt in range(3):
        req=urllib.request.Request(URL,data=json.dumps(p).encode(),
            headers={"Authorization":f"Bearer {TOKEN}","Content-Type":"application/json",
                     "Accept":"application/json","User-Agent":"Mozilla/5.0 Chrome/120"})
        try:
            with urllib.request.urlopen(req,timeout=90) as r: return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            log("HTTPERR",e.code,str(e.read()[:200])); time.sleep(2)
        except Exception as e:
            log("ERR",type(e).__name__,str(e)[:200]); time.sleep(2)
    return None

FIELDS=["email","itemtitle","peoplez95xtitlename","servicesz95xpractices","associationz95xtitles","z95xdisplayname","clickableuri"]

rows={}
for q in ["intellectual property","patent","trademark"]:
    first=0
    total=None
    while True:
        r=search({"q":q,"numberOfResults":100,"firstResult":first,"searchHub":"GoodwinMainSearch",
                  "aq":'@itemtype=="People"',"fieldsToInclude":FIELDS})
        if not r:
            log("FAIL",q,"at",first); break
        if total is None:
            total=r.get("totalCount",0); log("TOTAL",q,total)
        res=r.get("results",[])
        log("PAGE",q,"first",first,"got",len(res))
        for it in res:
            raw=it.get("raw") or {}
            email=(raw.get("email") or "").strip().lower()
            name=(raw.get("itemtitle") or it.get("title") or "").strip()
            key=email or name.lower()
            if not key: continue
            if key not in rows:
                rows[key]={"name":name,"email":email,"q":set(),"title":raw.get("peoplez95xtitlename",""),
                           "uri":raw.get("clickableuri",""),"display":raw.get("z95xdisplayname","")}
            rows[key]["q"].add(q)
            if not rows[key]["name"] and name: rows[key]["name"]=name
            if not rows[key]["email"] and email: rows[key]["email"]=email
        first+=len(res)
        if not res or first>=total or first>=5000: break
        time.sleep(0.2)

with open("gw_raw.txt","w",encoding="utf-8") as f:
    for k,v in rows.items():
        f.write("%s|%s|%s|%s|%s|%s\n"%(v["name"],v["email"],",".join(sorted(v["q"])),v["title"],v["uri"],v["display"]))
log("UNIQUE",len(rows),"with_email",sum(1 for v in rows.values() if v["email"]))
from collections import Counter
log("BY_Q",Counter(tuple(sorted(v["q"])) for v in rows.values()))
log("NOTITLE_SAMPLE",[v["name"] for v in list(rows.values())[:3]])
with open("gw_scout.txt","w",encoding="utf-8") as f: f.write("\n".join(LOG)+"\n")

# ---- stage 2: fill missing display names via per-email lookups ----
missing=[]
for line in open("gw_raw.txt",encoding="utf-8"):
    p=line.rstrip("\n").split("|")
    if len(p)>=6 and p[1] and not p[5].strip():
        missing.append(p[1])
log("MISSING_DISPLAY",len(missing))
found={}
for i,e in enumerate(missing):
    r=search({"q":"","numberOfResults":5,"searchHub":"GoodwinMainSearch",
              "aq":'@itemtype=="People" AND @email=="%s"'%e,
              "fieldsToInclude":["email","z95xdisplayname","itemtitle"]})
    if not r: continue
    for it in r.get("results",[]):
        raw=it.get("raw") or {}
        if (raw.get("z95xdisplayname") or "").strip():
            found[e]=raw["z95xdisplayname"].strip(); break
    if i%20==0: log("lookup",i,len(found))
    time.sleep(0.05)
with open("gw_display.txt","w",encoding="utf-8") as f:
    for e,d in found.items(): f.write("%s|%s\n"%(e,d))
log("DISPLAY_FOUND",len(found))
with open("gw_scout.txt","w",encoding="utf-8") as f: f.write("\n".join(LOG)+"\n")
