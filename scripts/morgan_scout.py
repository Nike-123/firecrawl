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
 s=requests.Session(impersonate='chrome',timeout=90);base='https://www.morganlewis.com';r=s.get(base+'/our-people');log('PAGE',r.status_code,len(r.content),'cookies',s.cookies.get_dict())
 headers={'Referer':base+'/our-people','X-Requested-With':'XMLHttpRequest','Accept':'application/json, text/javascript, */*; q=0.01'}
 tests=[
  ('biosearchnew',base+'/api/custom/biosearchnew/execute?',{'pagenum':'1','isInternalBioRequest':'false','SortingField':'lastname','pagesize':'10'}),
  ('biolisting',base+'/api/custom/biolisting/execute?',{'pagenum':'1','pagesize':'10'}),
  ('searchresults',base+'/api/custom/searchresults/execute?',{'pagenum':'1','pagesize':'10','param_sitecontentcategory':'Our People'}),
  ('biosearchnew0',base+'/api/custom/biosearchnew/execute?',{'pagenum':'0','isInternalBioRequest':'false','SortingField':'lastname','pagesize':'10'}),
  ('biosearchnew_nopage',base+'/api/custom/biosearchnew/execute?',{'isInternalBioRequest':'false','SortingField':'lastname','pagesize':'10'}),
 ]
 for name,u,params in tests:
  q=s.get(u,params=params,headers=headers);log(name,q.status_code,len(q.content),q.headers.get('content-type'),q.text[:600])
except Exception:log('FATAL',traceback.format_exc()[:2500])
finally:F.close()
