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
 u=next(base+x.get('src') for x in soup.select('script[src]') if 'BioListingNew.min.' in x.get('src',''));j=s.get(u).text
 # find function S definition and nearby helpers
 for pat in [r'function S\(',r'function y\(',r'function x\(',r'function P\(',r'function I\(',r'function getFilterValuesInQS',r'function getFilterValues']:
  ms=[m.start() for m in re.finditer(pat,j)]
  log('PAT',pat,len(ms))
  for ix in ms[:3]: log(re.sub(r'\s+',' ',j[max(0,ix-300):ix+2200])[:2500])
 # log all element IDs present in page that match S targets
 targets=['designation_s','SearchString','sectorServiceSearchString','personschool_sm','schoolsearchstring','courtsearchstring','judgesearchstring','personclerkshipcourts_sm','personclerkshipjudges_sm','groupName','GlobleSearchSortingValue','oldSelectedPageSize_Global','bioNewPageURL','ddlPageSize_Global','generalOptions']
 for tid in targets:
  el=soup.find(id=tid); log('EL',tid, bool(el), el.get('value') if el else None, el.name if el else None)
 # Try API with browser-like headers and POST as well as GET.
 headers={'Referer':base+'/our-people','X-Requested-With':'XMLHttpRequest','Accept':'application/json, text/javascript, */*; q=0.01'}
 params={'pagenum':'1','isInternalBioRequest':'false','SortingField':'lastname','pagesize':'10'}
 q=s.get(base+'/api/custom/biosearchnew/execute?',params=params,headers=headers);log('GETHDR',q.status_code,len(q.content),q.text[:800])
 q=s.post(base+'/api/custom/biosearchnew/execute',params=params,headers=headers);log('POSTHDR',q.status_code,len(q.content),q.text[:800])
except Exception:log('FATAL',traceback.format_exc()[:2500])
finally:F.close()
