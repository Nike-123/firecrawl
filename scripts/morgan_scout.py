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
 scripts=re.findall(r'<script[^>]+src=["\']([^"\']+)',t,re.I);log('SCRIPTS',len(scripts))
 for i,src in enumerate(scripts):
  base=src.split('/')[-1]
  if not any(x in base.lower() for x in ['searchresult','biolisting','filter','utility']):continue
  full=src if src.startswith('http') else 'https://www.morganlewis.com'+(src if src.startswith('/') else '/'+src)
  try:
   q=s.get(full);j=q.text;log('FILE',base,q.status_code,len(j))
   terms=['$.ajax','ajax({','url:','fetch(','searchresults','currentpage','numpperpage','numperpage','practice','pageindex','page-size']
   for term in terms:
    starts=[m.start() for m in re.finditer(re.escape(term),j,re.I)]
    if starts:
     log('TERM',base,term,len(starts))
     for ix in starts[:8]:log(re.sub(r'\s+',' ',j[max(0,ix-300):ix+650])[:950])
  except Exception as e:log('JSERR',src,str(e)[:100])
 # Identify the practice facet HTML, nearby values and all filter ids.
 for term in ['Intellectual Property','c-filter__type-list','js-filterType-input','data-id=']:
  starts=[m.start() for m in re.finditer(re.escape(term),t,re.I)]
  log('HTMLTERM',term,len(starts))
  for ix in starts[:15]:log(re.sub(r'\s+',' ',t[max(0,ix-280):ix+650])[:950])
except Exception:log('FATAL',traceback.format_exc()[:2500])
finally:F.close()
