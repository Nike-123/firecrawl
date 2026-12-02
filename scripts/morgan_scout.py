import os,sys,re,subprocess,traceback
F=open('morgan_scout.txt','w',encoding='utf-8')
def log(*a):
 s=' '.join(map(str,a)); print(s,flush=True); F.write(s+'\n'); F.flush()
try:
 p='/tmp/mlibs';os.makedirs(p,exist_ok=True);sys.path.insert(0,p)
 try:from curl_cffi import requests
 except Exception:
  x=subprocess.run([sys.executable,'-m','pip','install','-q','--no-input','--target',p,'--break-system-packages','curl_cffi','beautifulsoup4'],capture_output=True,text=True,timeout=600);log('pip',x.returncode,(x.stderr or '')[-250:]);sys.path.insert(0,p);from curl_cffi import requests
 from bs4 import BeautifulSoup
 s=requests.Session(impersonate='chrome',timeout=90);base='https://www.morganlewis.com';r=s.get(base+'/our-people');soup=BeautifulSoup(r.text,'html.parser')
 for x in soup.select('script[src]'):
  src=x.get('src')
  if 'bundle' not in src and 'redesign-search' not in src and 'filter.min' not in src: continue
  u=base+src if src.startswith('/') else src
  q=s.get(u);j=q.text;log('FILE',src,q.status_code,len(j))
  urls=sorted(set(re.findall(r'["\']([^"\']*(?:/api/|api/)[^"\']*)["\']',j,re.I)))
  log('URLS',urls[:60])
  for term in ['Intellectual Property','practices_sm','param_practices','/api/custom','execute?','our-people','filter']:
   ms=[m.start() for m in re.finditer(re.escape(term),j,re.I)]
   if ms:
    log('TERM',term,len(ms))
    for ix in ms[:3]: log(re.sub(r'\s+',' ',j[max(0,ix-500):ix+1200])[:1700])
except Exception:log('FATAL',traceback.format_exc()[:2500])
finally:F.close()
