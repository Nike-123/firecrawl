import json
LOG=[]
def log(*a):
    s=" ".join(str(x) for x in a); print(s,flush=True); LOG.append(s)
BASE="https://www.sternekessler.com"
API="/wp-json/sternekessler-api/v1"
cands=[
 "/professionals/items/all",
 "/professionals/items?all=1",
 "/professionals/items?page=1&per_page=500",
 "/professionals/items?per_page=500",
 "/professionals/items?type=all",
 "/professionals/items?letter=a",
 "/professionals/filters",
 "/professionals/items?paged=1",
 "/professionals/items?page=2",
]
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(headless=True,args=["--no-sandbox","--disable-blink-features=AutomationControlled"])
    ctx=b.new_context(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",locale="en-US")
    pg=ctx.new_page()
    pg.goto(BASE+"/professionals/", wait_until="domcontentloaded", timeout=90000)
    pg.wait_for_timeout(4000)
    for c in cands:
        try:
            r=pg.evaluate("/url/ => fetch(url,{headers:{'Accept':'application/json'}}).then(r=>r.text().then(t=>r.status+'::'+t.length+'::'+t.slice(0,90)))".replace("/url/", json.dumps(c)), API+c)
            log("R", c, r.replace("\n"," "))
        except Exception as e:
            log("E", c, type(e).__name__, str(e)[:100])
    # total items via full items call
    total=pg.evaluate("/url/ => fetch(url,{headers:{'Accept':'application/json'}}).then(r=>r.json()).then(j=>Object.keys(j)+':'+(j.items||[]).length)".replace("/url/", json.dumps("/wp-json/sternekessler-api/v1/professionals/items")), "")
    log("ITEMS_TOTAL", total)
    b.close()
with open("skf_scout.txt","w",encoding="utf-8") as f: f.write("\n".join(LOG)+"\n")
