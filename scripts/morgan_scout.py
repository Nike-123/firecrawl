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
 s=requests.Session(impersonate='chrome',timeout=90);base='https://www.morganlewis.com';r=s.get(base+'/our-people');log('PAGE',r.status_code,len(r.content));t=r.text
 soup=BeautifulSoup(t,'html.parser')
 # Log all inputs/selects that the JS may serialize, plus key hidden fields.
 for el in soup.find_all(['input','select','textarea']):
  eid=el.get('id'); cls=' '.join(el.get('class') or []); val=el.get('value')
  if eid or 'qsFields' in cls or 'qsFields1' in cls:
   log('FIELD',el.name,'id='+str(eid),'class='+cls,'type='+str(el.get('type')),'value='+str(val),'name='+str(el.get('name')))
   if el.name=='select':
    log('OPTIONS',eid,[(o.get('value'),o.get_text(' ',strip=True),o.has_attr('selected')) for o in el.find_all('option')[:20]])
 # Log script srcs and the BioListingNew JS URL.
 for x in soup.select('script[src]'):
  src=x.get('src')
  if 'BioListing' in src or 'SearchResults' in src: log('SCRIPT',src)
 u=next(base+x.get('src') for x in soup.select('script[src]') if 'BioListingNew.min.' in x.get('src',''));j=s.get(u).text
 # Extract the full getServiceUrl function text (up to getResultPageUrl) for reference.
 ix=j.find('var getServiceUrl=function'); log('GETSERVICE',re.sub(r'\s+',' ',j[ix:ix+3500])[:3500])
 # Build params exactly like JS: pagenum, isInternalBioRequest, SortingField, pagesize, qsFields values.
 params={'pagenum':'1','isInternalBioRequest':'false'}
 for el in soup.find_all(['input','select']):
  eid=el.get('id'); cls=' '.join(el.get('class') or [])
  if 'qsFields' in cls and el.get('value'):
   params[eid]=el.get('value')
 sf=soup.find(id='GlobleSearchSortingValue')
 if sf and sf.get('value'): params['SortingField']=sf.get('value')
 ps=soup.find(id='oldSelectedPageSize_Global')
 if ps and ps.get('value'): params['pagesize']=ps.get('value')
 log('PARAMS',params)
 r=s.get(base+'/api/custom/biosearchnew/execute?',params=params);log('INITIAL',r.status_code,len(r.content),r.text[:15000])
except Exception:log('FATAL',traceback.format_exc()[:2500])
finally:F.close()
