import re, sys, os, json, traceback, subprocess, urllib.parse
LOG = open("gt_scout.txt", "w", encoding="utf-8")
def log(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.write(s + "\n"); LOG.flush()
TARGET = "/tmp/pylibs"
os.makedirs(TARGET, exist_ok=True); sys.path.insert(0, TARGET)
def pipinstall(pkgs):
    r = subprocess.run([sys.executable,"-m","pip","install","-q","--no-input","--target",TARGET,"--break-system-packages"]+pkgs, capture_output=True, text=True, timeout=600)
    log("pip", pkgs, r.returncode, (r.stderr or "")[-300:])
try:
    from curl_cffi import requests as creq
except Exception:
    pipinstall(["curl_cffi"]); from curl_cffi import requests as creq
    pipinstall(["curl_cffi"]); from curl_cffi import requests as creq
sess = creq.Session(impersonate="chrome", timeout=90)
H = {"Referer": "https://www.gtlaw.com/en/professionals", "X-Requested-With": "XMLHttpRequest"}

GUIDS = ["e9daf62b-974d-49e8-bca3-27df9df74c97","736f7526-b67e-46e9-a395-e74ff5a786bf","a5d426ac-5dff-44fe-953b-556e7edadaa3","983073e9-f02b-42cd-a13f-a0f182735be9"]

def jget(u):
    try:
        r = sess.get(u, headers=H)
        log("GET", r.status_code, len(r.text), u[:160])
        try: return json.loads(r.text)
        except Exception: return {"_raw": r.text[:800]}
    except Exception as e:
        log("EXC", str(e)[:150]); return None

f = jget("https://www.gtlaw.com/sitecore/api/ssc/webapi/search/1/GetFilters/?searchType=Professionals&language=en")
if isinstance(f, dict):
    open("gt_filters.json","w").write(json.dumps(f)[:3_000_000])
    data = f.get("data", f)
    log("filters_keys", list(data.keys())[:20] if isinstance(data, dict) else type(data))
    s = json.dumps(f)
    log("has_guid", [g[:8] for g in GUIDS if g in s])
    # find filter entries referencing guids
    seen = {}
    def walk(node, path=""):
        if isinstance(node, dict):
            for k,v in node.items():
                if isinstance(v,str) and v.lower() in GUIDS:
                    log("FILTER_HIT", path, k, v[:8], json.dumps({kk:vv for kk,vv in node.items() if not isinstance(vv,(list,dict))})[:300])
                walk(v, path+"/"+k)
        elif isinstance(node, list):
            for i,v in enumerate(node): walk(v, path+f"[{i}]")
    walk(f)

base = "https://www.gtlaw.com/sitecore/api/ssc/webapi/search/1/Professionals/"
for qs in ["?pageNum=0&pageSize=10", "?pageNum=1&pageSize=10&services=" + urllib.parse.quote("|".join(GUIDS), safe="")]:
    d = jget(base + qs)
    if isinstance(d, dict) and "data" in d:
        dd = d["data"]
        log("count", dd.get("count"), "list", len(dd.get("list") or []))
        lst = dd.get("list") or []
        if lst:
            open("gt_item0.json","w").write(json.dumps(lst[0], indent=1)[:20000])
            log("KEYS", list(lst[0].keys()))
            log("EMAILS", [x.get("email") or x.get("Email") for x in lst][:10])
LOG.close()
