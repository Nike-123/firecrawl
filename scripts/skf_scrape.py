import json
LOG=[]
def log(*a):
    s=" ".join(str(x) for x in a); print(s,flush=True); LOG.append(s)
BASE="https://www.sternekessler.com"
API="/wp-json/sternekessler-api/v1"
cands=["/professionals/items","/professionals/items/all","/professionals/items?all=1",
       "/professionals/items?page=2","/professionals/items?letter=a","/professionals/filters",
       "/professionals/items?per_page=500","/professionals/items?title=all"]

JS = """async (u) => {
  const r = await fetch(u, {headers: {'Accept':'application/json'}});
  const t = await r.text();
  let n = -1, keys = '';
  try { const j = JSON.parse(t); keys = Object.keys(j).join(','); if (Array.isArray(j.items)) n = j.items.length; } catch(e) {}
  return r.status + '::' + t.length + '::' + n + '::' + keys + '::' + t.slice(0,80);
}"""

try:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b=p.chromium.launch(headless=True,args=["--no-sandbox","--disable-blink-features=AutomationControlled"])
        ctx=b.new_context(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",locale="en-US")
        pg=ctx.new_page()
        pg.goto(BASE+"/professionals/", wait_until="domcontentloaded", timeout=90000)
        pg.wait_for_timeout(5000)
        for c in cands:
            try:
                log("R", c, str(pg.evaluate(JS, API+c))[:200])
            except Exception as e:
                log("E", c, type(e).__name__, str(e)[:120])
        try:
            log("DIRECT_API", str(pg.evaluate(JS, API+"/professionals/items"))[:200])
        except Exception as e:
            log("E direct", str(e)[:120])
        b.close()
except Exception as e:
    log("FATAL", type(e).__name__, str(e)[:300])

with open("skf_scout.txt","w",encoding="utf-8") as f: f.write("\n".join(LOG)+"\n")
