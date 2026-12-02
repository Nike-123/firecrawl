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
 ix=j.find('/api/custom/biolisting/execute?')
 # find start of enclosing function: search backwards for 'function' or 'getService' etc.
 start=max(j.rfind('function',0,ix), j.rfind('getService',0,ix), j.rfind('loadSearchResults',0,ix))
 log('FUNCSTART',start)
 log(re.sub(r'\s+',' ',j[start-200:ix+200])[:6000])
 # Also log autosuggest endpoint usage for filter names
 for term in ['getautosuggestresult','catcompleteGroup','FilterIndexName','param_practices_sm','practices_sm']:
  ms=[m.start() for m in re.finditer(re.escape(term),j)]
  log('TERM',term,len(ms))
  for k in ms[:3]: log(re.sub(r'\s+',' ',j[max(0,k-500):k+1200])[:1700])
 # Try autosuggest for Intellectual Property
 headers={'Referer':base+'/our-people','X-Requested-With':'XMLHttpRequest','Accept':'application/json, text/javascript, */*; q=0.01'}
 for term in ['Intellectual Property','Intellectual','IP']:
  q=s.get(base+'/api/custom/biolisting/getautosuggestresult',params={'term':term,'languageCode':'en'},headers=headers)
  log('AUTO',term,q.status_code,len(q.content),q.text[:2000])
except Exception:log('FATAL',traceback.format_exc()[:2500])
finally:F.close()
