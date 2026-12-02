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
 s=requests.Session(impersonate='chrome',timeout=90);base='https://www.morganlewis.com';r=s.get(base+'/our-people');t=r.text;soup=BeautifulSoup(t,'html.parser')
 log('PAGE',r.status_code,len(r.content))
 for term in ['Intellectual Property','Practice','252','2,080','2080','Our People','people','filter','api','__NEXT','window.','data-']:
  ms=[m.start() for m in re.finditer(re.escape(term),t,re.I)]
  log('TERM',term,len(ms))
  for ix in ms[:4]: log(re.sub(r'\s+',' ',t[max(0,ix-500):ix+1200])[:1700])
 log('SCRIPTS')
 for x in soup.select('script[src]'): log(x.get('src'))
 log('LINKS')
 for x in soup.select('link[href]'):
  h=x.get('href')
  if any(k in h.lower() for k in ['js','css','people','bio']): log(h)
 # inline scripts containing interesting tokens
 for i,x in enumerate(soup.find_all('script')):
  txt=x.get_text() or ''
  if any(k in txt.lower() for k in ['api','people','filter','practice','intellectual','252','2080']):
   log('INLINE',i,len(txt),re.sub(r'\s+',' ',txt)[:3000])
except Exception:log('FATAL',traceback.format_exc()[:2500])
finally:F.close()
