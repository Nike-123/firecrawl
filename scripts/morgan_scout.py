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
 s=requests.Session(impersonate='chrome',timeout=90);base='https://www.morganlewis.com';r=s.get(base+'/our-people');log('PAGE',r.status_code,len(r.content));t=r.text
 soup=BeautifulSoup(t,'html.parser')
 u=next(base+x.get('src') for x in soup.select('script[src]') if 'BioListingNew.min.' in x.get('src',''));j=s.get(u).text
 m=re.search(r'var getServiceUrl=function\(e,i\).*?return\"([^\"]+execute\?)',j)
 for term in ['getFilterValues=function','biosearchnew/execute?','filterValues','filter-indexname']:
  ix=j.find(term);log('FOCUS',term,re.sub(r'\s+',' ',j[max(ix-600,0):ix+3000])[:3500] if ix>=0 else 'missing')
 r=s.get(base+'/api/custom/biosearchnew/execute?',params={'pagenum':1,'isInternalBioRequest':'false','pagesize':100,'loadCategories':'true'});log('INITIAL',r.status_code,len(r.content),r.text[:12000])
except Exception:log('FATAL',traceback.format_exc()[:2500])
finally:F.close()
