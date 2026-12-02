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
 for term in ['plugin_bioNew.init=function','plugin_bioNew.settings','loadSearchResults1(','pagingInfo.pageSize','GlobleSearchSortingValue','oldSelectedPageSize_Global','bioNewPageURL','searchString','SearchString','SortingField','pagesize','loadCategories']:
  ms=[m.start() for m in re.finditer(re.escape(term),j)]
  log('TERM',term,len(ms))
  for ix in ms[:5]: log(re.sub(r'\s+',' ',j[max(0,ix-700):ix+1800])[:2500])
 # Try a few minimal API variants and log status + first bytes.
 variants=[
  {'pagenum':'1','isInternalBioRequest':'false','SortingField':'lastname','pagesize':'10'},
  {'pagenum':'1','isInternalBioRequest':'false','SortingField':'lastname','pagesize':'10','searchString':'*'},
  {'pagenum':'1','isInternalBioRequest':'false','SortingField':'lastname','pagesize':'10','SearchString':'*'},
  {'pagenum':'1','isInternalBioRequest':'false','SortingField':'lastname','pagesize':'10','param_sitecontentcategory':'Our People'},
  {'pagenum':'1','isInternalBioRequest':'false','SortingField':'lastname','pagesize':'10','loadCategories':'true'},
 ]
 for i,params in enumerate(variants):
  q=s.get(base+'/api/custom/biosearchnew/execute?',params=params);log('VAR',i,q.status_code,len(q.content),q.text[:1200])
except Exception:log('FATAL',traceback.format_exc()[:2500])
finally:F.close()
