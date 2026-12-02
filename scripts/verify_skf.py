import json, socket, time, urllib.request, urllib.parse, traceback
F=open("skf_verify_log.txt","w",encoding="utf-8")
def log(*a):
    s=" ".join(str(x) for x in a); print(s,flush=True); F.write(s+"\n"); F.flush()
UA="Mozilla/5.0 Chrome/120"
def get(u,t=25):
    req=urllib.request.Request(u,headers={"User-Agent":UA,"Accept":"application/json"})
    with urllib.request.urlopen(req,timeout=t) as r: return json.loads(r.read().decode())
try:
    j=get("https://dns.google/resolve?name=sternekessler.com&type=MX")
    mx=[a["data"].split()[-1].rstrip(".") for a in j.get("Answer",[]) if a.get("type")==15]
    log("MX", mx)
    for host in mx:
        for port in (25,):
            try:
                s=socket.create_connection((host,port), timeout=15)
                banner=s.recv(200).decode(errors="replace").strip()
                log("SMTP_OK", host, port, banner[:80])
                s.close()
            except Exception as ex:
                log("SMTP_FAIL", host, port, type(ex).__name__, str(ex)[:80])
except Exception:
    log("FATAL", traceback.format_exc()[:1200])
finally:
    F.close()
