import os,sys,re,subprocess,traceback
F=open('morgan_scout.txt','w',encoding='utf-8')
def log(*a):
 s=' '.join(map(str,a)); print(s,flush=True); F.write(s+'\n'); F.flush()
try:
 p='/tmp/mlibs';os.makedirs(p,exist_ok=True);sys.path.insert(0,p)
 try:from curl_cffi import requests
 except Exception:
  x=subprocess.run([sys.executable,'-m','pip','install','-q','--no-input','--target',p,'--break-system-packages','curl_cffi'],capture_output=True,text=True,timeout=600);log('pip',x.returncode,(x.stderr or '')[-250:]);sys.path.insert(0,p);from curl_cffi import requests
 s=requests.Session(impersonate='chrome',timeout=90)
 u='https://www.morganlewis.com/our-people';r=s.get(u);log('PAGE',r.status_code,len(r.content));t=r.text
 # Save only source files initially for endpoint discovery; summarize inline scripts.
 scripts=re.findall(r'<script[^>]+src=["\']([^"\']+)',t,re.I);log('SCRIPTS',len(scripts))
 os.makedirs('morgan_js',exist_ok=True)
 for i,src in enumerate(scripts):
  full=src if src.startswith('http') else 'https://www.morganlewis.com'+(src if src.startswith('/') else '/'+src)
  try:
   q=s.get(full);j=q.text
   if q.status_code==200 and len(j)<1000000:
    name=re.sub(r'[^A-Za-z0-9._-]','_',src.split('/')[-1])[:90];open(f'morgan_js/{i}_{name}','w',encoding='utf-8').write(j)
    if any(k in j.lower() for k in ['our-people','people-search','searchresults','practice','getpeople','pageindex','page-size','page_size']):log('JSHIT',i,len(j),src)
  except Exception as e:log('JSERR',src,str(e)[:100])
 for pat in [r'(?i).{0,100}(?:api/|our-people|searchresult|search-result|practice|pageSize|pageSize|pageIndex|filter|facet).{0,160}',r'(?i)<(?:form|select|option|input|button)[^>]*(?:practice|filter|search|people|result)[^>]*>']:
  ms=re.findall(pat,t)
  log('PAT',pat,'COUNT',len(ms))
  for m in ms[:120]:log(re.sub(r'\s+',' ',m)[:450])
except Exception:log('FATAL',traceback.format_exc()[:2500])
finally:F.close()
