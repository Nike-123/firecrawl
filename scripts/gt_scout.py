import re, sys, urllib.parse, subprocess, os, json

def pipinstall(pkgs):
    try:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q"] + pkgs, check=False, timeout=300)
    except Exception as e:
        print("pip fail", e, flush=True)

try:
    from curl_cffi import requests as creq
    print("curl_cffi present", flush=True)
except Exception:
    pipinstall(["curl_cffi"])
    from curl_cffi import requests as creq
    print("curl_cffi installed", flush=True)

LOG = open("gt_scout.txt", "w", encoding="utf-8")
def log(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.write(s + "\n"); LOG.flush()

SVC = "e9daf62b-974d-49e8-bca3-27df9df74c97|736f7526-b67e-46e9-a395-e74ff5a786bf|a5d426ac-5dff-44fe-953b-556e7edadaa3|983073e9-f02b-42cd-a13f-a0f182735be9"
BASE = "https://www.gtlaw.com/en/professionals?services=" + urllib.parse.quote(SVC, safe="")
sess = creq.Session(impersonate="chrome124", timeout=60)

def get(u, **kw):
    try:
        r = sess.get(u, **kw)
        txt = r.text
        log("GET", r.status_code, len(txt), u[:100])
        return r.status_code, txt
    except Exception as e:
        log("EXC", type(e).__name__, str(e)[:120], u[:100]); return None, ""

st, html = get(BASE)
if not html:
    log("FATAL"); LOG.close(); sys.exit(0)
if "Just a moment" in html or "challenge-platform" in html:
    log("CF_CHALLENGE detected")
open("gt_p1.html", "w", encoding="utf-8").write(html)
em = re.findall(r"[A-Za-z0-9._%+\-]+@gtlaw\.com", html)
log("emails", len(em), len(set(em)))
log("results_label", (re.search(r"Results\s*(\d+)", html) or ["?"])[0] if re.search(r"Results\s*(\d+)", html) else "?")
log("cards", len(set(re.findall(r"/en/professionals/[a-z]/[a-z0-9\-]+", html))))

inline = "\n".join(re.findall(r"<script[^>]*>(.*?)</script>", html, re.S))
open("gt_inline.js", "w", encoding="utf-8").write(inline)
log("inline_len", len(inline))
for tok in ["viewmore", "view-more", "loadmore", "load-more", "pageNumber", "pageIndex", "pageSize", "/api/", "GetProfessionals", "searchresults"]:
    c = inline.lower().count(tok.lower())
    if c: log("tok", tok, c)
m = re.search(r"(?i)(viewmore|loadmore|load-more|view more)", inline)
if m:
    a = max(0, m.start() - 500); log("CTX", inline[a:m.start()+700].replace("\n", " ")[:1200])

srcs = re.findall(r'<script[^>]+src="([^"]+)"', html)
log("srcs", len(srcs))
apis = set()
for s in srcs[:80]:
    u = urllib.parse.urljoin("https://www.gtlaw.com/", s)
    if not re.search(r"\.js($|\?)", u): continue
    st2, body = get(u)
    if not body: continue
    low = body.lower()
    if any(t in low for t in ["viewmore", "loadmore", "load-more", "professionals/search", "pageindex", "pagenumber"]):
        log("JS_HIT", u, len(body))
        open("gt_js_" + re.sub(r"\W+", "", u)[-40:] + ".js", "w", encoding="utf-8").write(body)
        for mm in re.finditer(r"(?i)(viewmore|loadmore|load-more)", body):
            a = max(0, mm.start() - 600); log("JSCTX", body[a:mm.start()+800].replace("\n", " ")[:1400]); break
        for x in re.findall(r'["\']([^"\']*(?:api|search|professionals|GetMore|LoadMore)[^"\']{0,80})["\']', body, re.I):
            if len(x) < 160: apis.add(x)
log("API_CANDIDATES", sorted(apis)[:60])

def first_email(h):
    m = re.search(r"[A-Za-z0-9._%+\-]+@gtlaw\.com", h)
    return m.group(0) if m else None
log("base_first", first_email(html))
for c in ["&page=2", "&p=2", "&pg=2", "&pageIndex=2", "&pageNumber=2", "&currentPage=2", "&start=10", "&offset=10", "&skip=10", "&pagenumber=2", "&ps=2", "&sort=alphabetical"]:
    st3, b3 = get(BASE + c, timeout=45)
    if st3 != 200 or not b3: continue
    log("cand", c, len(b3), "first", first_email(b3), "n", len(re.findall(r"@gtlaw\.com", b3)))
LOG.close()
