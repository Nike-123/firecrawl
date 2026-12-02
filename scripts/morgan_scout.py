import os,sys,re,subprocess,traceback,json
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
 u=next(base+x.get('src') for x in soup.select('script[src]') if 'BioListing.min.' in x.get('src',''));j=s.get(u).text
 for term in ['getServiceUrl','execute?','loadSearchResults1','filter','practice','sector','pagesize','pagenum']:
  ms=[m.start() for m in re.finditer(re.escape(term),j,re.I)]
  log('TERM',term,len(ms))
  for ix in ms[:3]: log(re.sub(r'\s+',' ',j[max(0,ix-600):ix+1800])[:2400])
 headers={'Referer':base+'/our-people','X-Requested-With':'XMLHttpRequest','Accept':'application/json, text/javascript, */*; q=0.01'}
 q=s.get(base+'/api/custom/biolisting/execute?',params={'pagenum':'1','pagesize':'10'},headers=headers)
 log('RESP',q.status_code,len(q.content))
 try:
  d=q.json();log('KEYS',list(d.keys()))
  for k,v in d.items():
   if isinstance(v,list): log('LIST',k,len(v),str(v[:1])[:1200])
   else: log('VAL',k,str(v)[:1200])
 except Exception as e: log('JSONERR',e,q.text[:1000])
except Exception:log('FATAL',traceback.format_exc()[:2500])
finally:F.close()
