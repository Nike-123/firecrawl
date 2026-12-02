import json
LOG=[]
def log(*a):
    s=" ".join(str(x) for x in a); print(s,flush=True); LOG.append(s)

API_PATH="/wp-json/sternekessler-api/v1/professionals/items"
BASE="https://www.sternekessler.com"

def run():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b=p.chromium.launch(headless=True,args=["--no-sandbox","--disable-blink-features=AutomationControlled"])
        ctx=b.new_context(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
                          locale="en-US", viewport={"width":1440,"height":900})
        pg=ctx.new_page()
        pg.goto(BASE+"/professionals/", wait_until="domcontentloaded", timeout=90000)
        for i in range(30):
            pg.wait_for_timeout(1000)
            t=pg.title()
            if "Just a moment" not in t and ("Professionals" in t or "Sterne" in t):
                break
        log("TITLE", pg.title())
        log("BODY_HEAD", pg.inner_text("body")[:200].replace("\n"," "))
        txt=pg.evaluate("""async () => {
            const r = await fetch('%s', {headers: {'Accept':'application/json'}});
            return r.status + '::' + (await r.text());
        }""" % API_PATH)
        log("FETCH len", len(txt), "head", txt[:120])
        b.close()
        return txt

try:
    txt=run()
    if "::" in txt:
        status, body = txt.split("::",1)
        log("STATUS", status)
        data=json.loads(body)
        items=data.get("items") or []
        log("ITEMS", len(items))
        with open("skf_raw.json","w",encoding="utf-8") as f: json.dump(data,f)
        with open("skf_raw.txt","w",encoding="utf-8") as f:
            for it in items:
                f.write("%s|%s|%s|%s\n"%(it.get("name",""),it.get("email",""),it.get("position",""),it.get("permalink","")))
        emails=[i.get("email","").lower() for i in items if i.get("email")]
        log("with_email",len(emails),"unique",len(set(emails)))
        from collections import Counter
        log("positions",Counter(i.get("position","") for i in items).most_common(25))
        log("no_email",[i.get("name") for i in items if not i.get("email")])
except Exception as e:
    log("FAIL",type(e).__name__,str(e)[:300])

with open("skf_scout.txt","w",encoding="utf-8") as f: f.write("\n".join(LOG)+"\n")
