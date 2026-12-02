import json, socket, time, traceback, re

F = open("skf_verify_log.txt", "w", encoding="utf-8")
def log(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); F.write(s + "\n"); F.flush()

HOSTS = ["us-smtp-inbound-1.mimecast.com", "us-smtp-inbound-2.mimecast.com"]
FROM = "postmaster@example.com"

class SMTP:
    def __init__(self, host):
        self.s = socket.create_connection((host, 25), timeout=20)
        self.f = self.s.makefile("rwb", buffering=0)
        self.resp()
        self.cmd("EHLO mail.example.com")
    def resp(self):
        lines = []
        while True:
            line = self.f.readline().decode(errors="replace").rstrip("\r\n")
            lines.append(line)
            if len(line) < 4 or line[3] != "-":
                break
        return lines[-1] if lines else ""
    def cmd(self, c):
        self.s.sendall((c + "\r\n").encode())
        return self.resp()
    def close(self):
        try: self.cmd("QUIT")
        except Exception: pass
        try: self.s.close()
        except Exception: pass

def load_emails():
    out = []
    for line in open("skf_raw.txt", encoding="utf-8"):
        p = line.rstrip("\n").split("|")
        if len(p) >= 2 and p[1].strip():
            out.append(p[1].strip().lower())
    return out

def main():
    emails = load_emails()
    log("emails", len(emails))
    results = {}
    conn = None
    host_i = 0
    for i, e in enumerate(emails):
        for attempt in range(3):
            try:
                if conn is None:
                    conn = SMTP(HOSTS[host_i % len(HOSTS)]); host_i += 1
                conn.cmd("RSET")
                r1 = conn.cmd("MAIL FROM:<%s>" % FROM)
                if not r1.startswith("2"):
                    log("MAILFROM odd", r1); conn.close(); conn = None; continue
                r2 = conn.cmd("RCPT TO:<%s>" % e)
                code = r2[:3]
                if code.startswith("2"):
                    results[e] = ("valid", r2)
                elif code.startswith("5"):
                    results[e] = ("invalid", r2)
                else:
                    results[e] = ("unknown", r2)
                break
            except Exception as ex:
                try: conn.close()
                except Exception: pass
                conn = None
                time.sleep(1.5)
                if attempt == 2:
                    results[e] = ("error", type(ex).__name__)
        if i % 40 == 0:
            v = sum(1 for x in results.values() if x[0] == "valid")
            iv = sum(1 for x in results.values() if x[0] == "invalid")
            log("progress", i, "valid", v, "invalid", iv)
        time.sleep(0.35)
    if conn: conn.close()

    v = [e for e, r in results.items() if r[0] == "valid"]
    iv = [e for e, r in results.items() if r[0] == "invalid"]
    un = [e for e, r in results.items() if r[0] == "unknown"]
    er = [e for e, r in results.items() if r[0] == "error"]
    log("SUMMARY valid", len(v), "invalid", len(iv), "unknown", len(un), "error", len(er))
    log("INVALID_LIST", iv[:30])
    log("UNKNOWN_LIST", un[:10])
    log("ERROR_LIST", er[:10])
    with open("skf_verify.txt", "w", encoding="utf-8") as f:
        for e, e_res in results.items():
            f.write("%s|%s|%s\n" % (e, e_res[0], e_res[1][:80].replace("|", "/")))
    json.dump({e: list(r) for e, r in results.items()}, open("skf_verify.json", "w"), indent=1)

try:
    main()
except Exception:
    log("FATAL", traceback.format_exc()[:1500])
finally:
    F.close()
