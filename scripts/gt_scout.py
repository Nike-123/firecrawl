import re, sys, os, json, traceback, subprocess, urllib.parse

LOG = open("gt_scout.txt", "w", encoding="utf-8")
def log(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.write(s + "\n"); LOG.flush()

log("python", sys.version.split()[0])
TARGET = "/tmp/pylibs"
def pipinstall(pkgs):
    log("pip install", pkgs)
    os.makedirs(TARGET, exist_ok=True)
    if TARGET not in sys.path:
        sys.path.insert(0, TARGET)
    try:
        r = subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-input",
                            "--target", TARGET, "--break-system-packages"] + pkgs,
                           capture_output=True, text=True, timeout=600)
        log("pip rc", r.returncode, (r.stdout or "")[-400:], (r.stderr or "")[-800:])
    except Exception as e:
        log("pip EXC", traceback.format_exc()[-500:])

Fetcher = None
try:
    from curl_cffi import requests as creq
    sess = creq.Session(impersonate="chrome", timeout=60)
    Fetcher = "curl_cffi"
except Exception:
    log("curl_cffi import fail:\n" + traceback.format_exc()[-600:])
    pipinstall(["curl_cffi"])
    try:
        from curl_cffi import requests as creq
        sess = creq.Session(impersonate="chrome", timeout=60)
        Fetcher = "curl_cffi"
    except Exception:
        log("curl_cffi still fail:\n" + traceback.format_exc()[-600:])
        try:
            import cloudscraper
            sess = cloudscraper.create_scraper()
            Fetcher = "cloudscraper"
        except Exception:
            log("cloudscraper fail, installing")
            pipinstall(["cloudscraper"])
            try:
                import cloudscraper
                sess = cloudscraper.create_scraper()
                Fetcher = "cloudscraper"
            except Exception:
                log("cloudscraper still fail:\n" + traceback.format_exc()[-600:])
log("FETCHER", Fetcher)

def get(u, **kw):
    if Fetcher is None: return None, ""
    try:
        r = sess.get(u, **kw)
        t = r.text
        log("GET", r.status_code, len(t), u[:110])
        return r.status_code, t
    except Exception as e:
        log("GETEXC", type(e).__name__, str(e)[:150], u[:110]); return None, ""

SVC = "e9daf62b-974d-49e8-bca3-27df9df74c97|736f7526-b67e-46e9-a395-e74ff5a786bf|a5d426ac-5dff-44fe-953b-556e7edadaa3|983073e9-f02b-42cd-a13f-a0f182735be9"
BASE = "https://www.gtlaw.com/en/professionals?services=" + urllib.parse.quote(SVC, safe="")

def main():
    if not Fetcher: log("no fetcher"); return
    st, html = get(BASE)
    if not html: log("FATAL empty"); return
    if "Just a moment" in html or "challenge-platform" in html: log("CF_CHALLENGE")
    open("gt_p1.html", "w", encoding="utf-8").write(html)
    em = re.findall(r"[A-Za-z0-9._%+\-]+@gtlaw\.com", html)
    log("emails", len(em), len(set(em)))
    m = re.search(r"Results\s*(\d+)", html); log("results_label", m.group(1) if m else "?")
    log("cards", len(set(re.findall(r"/en/professionals/[a-z]/[a-z0-9\-]+", html))))
    inline = "\n".join(re.findall(r"<script[^>]*>(.*?)</script>", html, re.S))
    open("gt_inline.js", "w", encoding="utf-8").write(inline)
    log("inline_len", len(inline))
    for tok in ["viewmore","view-more","loadmore","load-more","pageNumber","pageIndex","pageSize","/api/","GetProfessionals","LoadMore"]:
        c = inline.lower().count(tok.lower())
        if c: log("tok", tok, c)
    mm = re.search(r"(?i)(viewmore|loadmore|load-more|view more)", inline)
    if mm:
        a = max(0, mm.start() - 500); log("CTX", inline[a:mm.start()+700].replace("\n"," ")[:1200])
    srcs = re.findall(r'<script[^>]+src="([^"]+)"', html)
    log("srcs", len(srcs))
    apis = set()
    for s in srcs[:80]:
        u = urllib.parse.urljoin("https://www.gtlaw.com/", s)
        if not re.search(r"\.js($|\?)", u): continue
        st2, body = get(u)
        if not body: continue
        low = body.lower()
        if any(t in low for t in ["viewmore","loadmore","load-more","professionals/search","pageindex","pagenumber"]):
            log("JS_HIT", u, len(body))
            open("gt_js_" + re.sub(r"\W+","",u)[-40:] + ".js", "w", encoding="utf-8").write(body)
            for m2 in re.finditer(r"(?i)(viewmore|loadmore|load-more)", body):
                a = max(0, m2.start() - 600); log("JSCTX", body[a:m2.start()+800].replace("\n"," ")[:1400]); break
            for x in re.findall(r'["\']([^"\']{0,140}(?:api|search|professionals|GetMore|LoadMore)[^"\']{0,80})["\']', body, re.I):
                apis.add(x)
    log("API_CANDIDATES", sorted(apis)[:60])
    def fe(h):
        m3 = re.search(r"[A-Za-z0-9._%+\-]+@gtlaw\.com", h); return m3.group(0) if m3 else None
    log("base_first", fe(html))
    for c in ["&page=2","&p=2","&pageIndex=2","&pageNumber=2","&currentPage=2","&start=10","&offset=10","&skip=10","&pagenumber=2","&ps=2"]:
        st3, b3 = get(BASE + c, timeout=45)
        if st3 != 200 or not b3: continue
        log("cand", c, len(b3), "first", fe(b3), "n", len(re.findall(r"@gtlaw\.com", b3)))

try:
    main()
except Exception:
    log("FATAL_EXC\n" + traceback.format_exc()[-2000:])
LOG.close()
