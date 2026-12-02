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
 for src in scripts:
  base=src.split('/')[-1]
  if 'SearchResults.min.' not in base:continue
  full=src if src.startswith('http') else 'https://www.morganlewis.com'+(src if src.startswith('/') else '/'+src)
  q=s.get(full);j=q.text;log('FILE',base,q.status_code,len(j))
  for term in ['loadSearchResults=function','loadSearchResults1=function','loadSearchResults =','getServiceUrl','getResultPageUrl','api/custom','ajax({','endpoint','practiceOptions']:
   ix=j.lower().find(term.lower())
   if ix>=0:log('FOCUS',term,re.sub(r'\s+',' ',j[max(0,ix-900):ix+6500])[:7400])
  urls=sorted(set(re.findall(r'["\']([^"\']*(?:/api/|api/)[^"\']*)["\']',j,re.I)))
  log('URLSTRINGS',urls[:100])
 # print practice category markup and initial result setup details
 for term in ['Practice','c-filter__type-list','Your search results','js-numPerPage-input','siteSearchResults']:
  ix=t.find(term)
  if ix>=0:log('HTML',term,re.sub(r'\s+',' ',t[max(0,ix-800):ix+2000])[:2800])
except Exception:log('FATAL',traceback.format_exc()[:2500])
finally:F.close()
