import json, sys
LOG=[]
def log(*a):
    s=" ".join(str(x) for x in a); print(s,flush=True); LOG.append(s)

API="https://www.sternekessler.com/wp-json/sternekessler-api/v1/professionals/items"

def fetch_via_playwright(url):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True, args=["--no-sandbox"])
        ctx = b.new_context(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                            locale="en-US")
        pg = ctx.new_page()
        pg.goto(url, wait_until="domcontentloaded", timeout=90000)
        for _ in range(20):
            txt = pg.inner_text("body")
            if '"items"' in txt:
                break
            pg.wait_for_timeout(1000)
        txt = pg.inner_text("body")
        log("PW len", len(txt), "has_items", '"items"' in txt)
        b.close()
        return txt

data=None
try:
    txt = fetch_via_playwright(API)
    data = json.loads(txt)
except Exception as e:
    log("PW FAIL", type(e).__name__, str(e)[:200])

if data:
    items = data.get("items") or []
    log("ITEMS", len(items))
    with open("skf_raw.json","w",encoding="utf-8") as f: json.dump(data,f)
    with open("skf_raw.txt","w",encoding="utf-8") as f:
        for it in items:
            f.write("%s|%s|%s|%s\n"%(it.get("name",""),it.get("email",""),it.get("position",""),it.get("permalink","")))
    emails=[i.get("email","").lower() for i in items if i.get("email")]
    log("with_email", len(emails), "unique", len(set(emails)))
    from collections import Counter
    log("positions", Counter(i.get("position","") for i in items).most_common(20))
    log("no_email", [i.get("name") for i in items if not i.get("email")])

with open("skf_scout.txt","w",encoding="utf-8") as f: f.write("\n".join(LOG)+"\n")
