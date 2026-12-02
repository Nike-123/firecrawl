import csv, json, re, time, urllib.request, urllib.parse, traceback, os
F=open("skf_verify_log.txt","w",encoding="utf-8")
def log(*a):
    s=" ".join(str(x) for x in a); print(s,flush=True); F.write(s+"\n"); F.flush()
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"
def get(u, timeout=25):
    req=urllib.request.Request(u, headers={"User-Agent":UA,"Accept":"application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())

try:
    rows=[(l.split("|")[0], "", l.split("|")[1]) for l in open("skf_raw.txt",encoding="utf-8") if l.strip()]
    rows=[(n,"",e.strip().lower()) for n,_,e in rows if e.strip()]
    log("rows", len(rows))
    EMAIL_RE=re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
    bad_syntax=[e for _,_,e in rows if not EMAIL_RE.match(e)]
    log("syntax_bad", len(bad_syntax), bad_syntax[:5])

    # probe one email validation endpoint
    probe=None
    for base in ["https://api.eva.pingutil.com/email?email=",
                 "https://api.mailcheck.co/v1/verify?email=",
                 "https://open.kickbox.com/v1/disposable/"]:
        try:
            u=base+urllib.parse.quote(rows[0][2])
            j=get(u)
            log("PROBE_OK", base, json.dumps(j)[:300])
            probe=base; break
        except Exception as ex:
            log("PROBE_FAIL", base, type(ex).__name__, str(ex)[:120])
    log("USING", probe)

    if probe:
        res={}
        ok=bad=unk=0
        for i,(fn,ln,e) in enumerate(rows):
            try:
                j=get(probe+urllib.parse.quote(e))
                d=j.get("data") if isinstance(j.get("data"), dict) else j
                deliverable=d.get("deliverable")
                res[e]={"deliverable":deliverable,
                        "disposable":d.get("disposable"),
                        "domain":d.get("domain"),
                        "syntax":d.get("syntax"),
                        "reason":j.get("message") or d.get("reason")}
                if deliverable is True: ok+=1
                elif deliverable is False: bad+=1
                else: unk+=1
            except Exception as ex:
                res[e]={"error":type(ex).__name__,"msg":str(ex)[:80]}
                unk+=1
            if i%40==0: log("checked", i, "ok", ok, "bad", bad, "unk", unk)
            time.sleep(0.25)
        log("FINAL", "ok", ok, "bad", bad, "unknown", unk)
        json.dump(res, open("skf_verify.json","w"), indent=1)
        with open("skf_verify.txt","w",encoding="utf-8") as f:
            for e,v in res.items():
                f.write("%s|%s|%s|%s\n"%(e, v.get("deliverable"), v.get("disposable"), str(v.get("reason") or v.get("error"))[:60]))
except Exception:
    log("FATAL", traceback.format_exc()[:1500])
finally:
    F.close()
