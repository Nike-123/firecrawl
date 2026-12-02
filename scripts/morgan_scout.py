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
 u=next(base+x.get('src') for x in soup.select('script[src]') if 'BioListing.min.' in x.get('src',''));j=s.get(u).text
 for term in ['loadFacets','getJSON','loadSearchResults','getServiceUrl','function get','pagenum','pagesize','PersonFacets']:
  ms=[m.start() for m in re.finditer(re.escape(term),j)]
  log('TERM',term,len(ms))
  for ix in ms[:4]: log(re.sub(r'\s+',' ',j[max(0,ix-700):ix+1600])[:2300])
 headers={'Referer':base+'/our-people','X-Requested-With':'XMLHttpRequest','Accept':'application/json, text/javascript, */*; q=0.01'}
 # Try variants to get PersonFacets
 variants=[
  {'pagenum':'1','pagesize':'10','loadFacets':'true'},
  {'pagenum':'1','pagesize':'10','loadCategories':'true'},
  {'pagenum':'1','pagesize':'10','isLoadPagination':'true'},
 ]
 for i,params in enumerate(variants):
  q=s.get(base+'/api/custom/biolisting/execute?',params=params,headers=headers)
  try:
   d=q.json();log('VAR',i,q.status_code,'PersonFacets',str(d.get('PersonFacets'))[:2000],'Facets',str(d.get('Facets'))[:500])
  except Exception as e: log('VAR',i,q.status_code,'err',e,q.text[:300])
except Exception:log('FATAL',traceback.format_exc()[:2500])
finally:F.close()
