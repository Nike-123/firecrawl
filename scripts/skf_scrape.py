import json
LOG=[]
def log(*a):
    s=" ".join(str(x) for x in a); print(s,flush=True); LOG.append(s)
BASE="https://www.sternekessler.com"

from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(headless=True,args=["--no-sandbox","--disable-blink-features=AutomationControlled"])
    ctx=b.new_context(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",locale="en-US")
    pg=ctx.new_page()
    reqs=[]
    pg.on("request", lambda r: reqs.append(r.url) if ("wp-json" in r.url or "api" in r.url) else None)
    pg.goto(BASE+"/professionals/#/?page=1", wait_until="domcontentloaded", timeout=90000)
    pg.wait_for_timeout(12000)
    log("TITLE",pg.title())
    log("REQS",len(reqs))
    for u in dict.fromkeys(reqs): log("  R",u)
    body=pg.inner_text("body")
    open("skf_page.txt","w",encoding="utf-8").write(body)
    log("BODY len",len(body))
    log("BODY head",body[:600].replace("\n"," | "))
    b.close()
with open("skf_scout.txt","w",encoding="utf-8") as f: f.write("\n".join(LOG)+"\n")
