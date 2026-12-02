import os,sys,re,subprocess,traceback
F=open('morgan_scout.txt','w',encoding='utf-8')
def log(*a):
 s=' '.join(map(str,a)); print(s,flush=True); F.write(s+'\n'); F.flush()
try:
 p='/tmp/mlibs';os.makedirs(p,exist_ok=True);sys.path.insert(0,p)
 try:from curl_cffi import requests
 except Exception:
  x=subprocess.run([sys.executable,'-m','pip','install','-q','--no-input','--target',p,'--break-system-packages','curl_cffi'],capture_output=True,text=True,timeout=600);log('pip',x.returncode,(x.stderr or '')[-250:]);sys.path.insert(0,p);from curl_cffi import requests
 s=requests.Session(impersonate='chrome',timeout=90);base='https://www.morganlewis.com';r=s.get(base+'/our-people');t=r.text;log('PAGE',r.status_code,len(r.content))
 scripts=re.findall(r'<script[^>]+src=["\']([^"\']+)',t,re.I)
 for src in scripts:
  file=src.split('/')[-1]
  if not any(k in file.lower() for k in ['searchresults.min','biolistingnew.min','biolisting.min','filter.min']):continue
  u=src if src.startswith('http') else base+(src if src.startswith('/') else '/'+src)
  q=s.get(u);j=q.text;log('FILE',file,q.status_code,len(j))
  for term in ['getServiceUrl','getResultPageUrl','execute?','loadSearchResults1','function getService','function getResultPageUrl','searchType','pageSize']:
   matches=[m.start() for m in re.finditer(re.escape(term),j,re.I)]
   if matches:
    log('TERM',file,term,len(matches))
    for ix in matches[:4]:log(re.sub(r'\s+',' ',j[max(0,ix-650):ix+2000])[:2650])
  urls=sorted(set(re.findall(r'["\']([^"\']*(?:/api/|api/)[^"\']*)["\']',j,re.I)));log('URLSTRINGS',file,urls[:80])
except Exception:log('FATAL',traceback.format_exc()[:2500])
finally:F.close()
