import json, time
LOG=[]
def log(*a):
    s=" ".join(str(x) for x in a); print(s,flush=True); LOG.append(s)
BASE="https://www.sternekessler.com"
API=BASE+"/wp-json/sternekessler-api/v1/professionals/items"

JS_GET = """async (u) => {
  const r = await fetch(u, {headers: {'Accept':'application/json'}});
  const t = await r.text();
  return r.status + '::' + t;
}"""

def fetch(pg, url, tries=8):
    for i in range(tries):
        try:
            raw = pg.evaluate(JS_GET, url)
            st, body = raw.split("::", 1)
            if st == "200":
                return json.loads(body)
            log("retry", st, url)
        except Exception as e:
            log("exc", type(e).__name__, str(e)[:80])
        pg.wait_for_timeout(3000 + 2000 * i)
    return None

items = {}
try:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-blink-features=AutomationControlled"])
        ctx = b.new_context(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36", locale="en-US")
        pg = ctx.new_page()
        pg.goto(BASE + "/professionals/", wait_until="domcontentloaded", timeout=90000)
        pg.wait_for_timeout(6000)
        first = fetch(pg, API + "?page=1")
        if not first:
            log("FAIL first page")
        else:
            total_pages = first.get("totalPages") or 1
            log("totalPages", total_pages, "page1 items", len(first.get("items", [])))
            for it in first.get("items", []):
                items[it["id"]] = it
            for page in range(2, int(total_pages) + 1):
                d = fetch(pg, API + "?page=%d" % page)
                got = len(d.get("items", [])) if d else 0
                log("page", page, "got", got)
                if d:
                    for it in d.get("items", []):
                        items[it["id"]] = it
                pg.wait_for_timeout(1500)
        b.close()
except Exception as e:
    log("FATAL", type(e).__name__, str(e)[:300])

vals = list(items.values())
log("UNIQUE_ITEMS", len(vals))
with open("skf_raw.json", "w", encoding="utf-8") as f:
    json.dump(vals, f)
with open("skf_raw.txt", "w", encoding="utf-8") as f:
    for it in vals:
        f.write("%s|%s|%s|%s\n" % (it.get("name",""), it.get("email",""), it.get("position",""), it.get("permalink","")))
emails = [i.get("email","").lower() for i in vals if i.get("email")]
log("with_email", len(emails), "unique_emails", len(set(emails)))
from collections import Counter
log("positions", Counter(i.get("position","") for i in vals).most_common(30))
log("no_email", [i.get("name") for i in vals if not i.get("email")])
with open("skf_scout.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(LOG) + "\n")
