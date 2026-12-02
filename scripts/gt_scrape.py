import re, sys, os, json, traceback, subprocess, urllib.parse, time
LOG = open("gt_scrape.txt", "w", encoding="utf-8")
def log(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.write(s + "\n"); LOG.flush()
TARGET = "/tmp/pylibs"; os.makedirs(TARGET, exist_ok=True); sys.path.insert(0, TARGET)
try:
    from curl_cffi import requests as creq
except Exception:
    subprocess.run([sys.executable,"-m","pip","install","-q","--no-input","--target",TARGET,"--break-system-packages","curl_cffi"], timeout=600)
    sys.path.insert(0, TARGET)
    from curl_cffi import requests as creq
sess = creq.Session(impersonate="chrome", timeout=90)
H = {"Referer": "https://www.gtlaw.com/en/professionals", "X-Requested-With": "XMLHttpRequest"}
GUIDS = "e9daf62b-974d-49e8-bca3-27df9df74c97|736f7526-b67e-46e9-a395-e74ff5a786bf|a5d426ac-5dff-44fe-953b-556e7edadaa3|983073e9-f02b-42cd-a13f-a0f182735be9"
BASE = "https://www.gtlaw.com/sitecore/api/ssc/webapi/search/1/Professionals/?services=" + urllib.parse.quote(GUIDS, safe="")

items = {}
total = None
pageNum = 0
PS = 50
while True:
    u = f"{BASE}&pageNum={pageNum}&pageSize={PS}"
    try:
        r = sess.get(u, headers=H)
    except Exception as e:
        log("EXC", str(e)[:120]); break
    if r.status_code != 200:
        log("BAD", r.status_code, pageNum); break
    try:
        d = json.loads(r.text)["data"]
    except Exception:
        log("PARSE_FAIL", r.text[:300]); break
    if total is None:
        total = d.get("count")
    lst = d.get("list") or []
    log("page", pageNum, "got", len(lst), "total", total)
    if not lst: break
    for it in lst:
        key = (it.get("EntityId") or it.get("Url") or "").strip()
        if key and key not in items: items[key] = it
    pageNum += 1
    if total and len(items) >= total: break
    if pageNum > 60: break
    time.sleep(0.4)

log("collected", len(items), "expected", total)
json.dump(list(items.values()), open("gt_all.json","w"), indent=1)
rows = []
for it in items.values():
    name = (it.get("EntityTitle") or "").strip()
    mail = (it.get("Email") or "").strip()
    rows.append((name, mail, (it.get("Title") or "").strip(), (it.get("Url") or "").strip()))
seen = {}
for n, m, t, u in rows:
    if not m: continue
    k = m.lower()
    if k in seen: log("DUP", m, n, "|", seen[k]); continue
    seen[k] = n
log("with_email", len(seen), "no_email", len([1 for n,m,t,u in rows if not m]))
with open("gt_raw.txt","w",encoding="utf-8") as f:
    for n, m, t, u in rows:
        if m: f.write(f"{n}|{m}|{t}|{u}\n")
log("wrote gt_raw.txt")
LOG.close()
