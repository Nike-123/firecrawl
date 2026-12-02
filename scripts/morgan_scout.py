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
 u=next(base+x.get('src') for x in soup.select('script[src]') if 'redesign-search' in x.get('src',''));j=s.get(u).text
 # Find y( function definition: search for 'function y(' or 'y=function' or 'y(' near ajax
 for pat in [r'function y\(',r'y=function',r'function p\(',r'p=function',r'\$\.ajax',r'ajax\(']:
  ms=[m.start() for m in re.finditer(pat,j)]
  log('PAT',pat,len(ms))
  for ix in ms[:4]: log(re.sub(r'\s+',' ',j[max(0,ix-400):ix+2000])[:2400])
 # Find the people search request builder: look for 'listContainerPeople' or 'pagePeople' etc.
 for term in ['listContainerPeople','pagePeople','peopleSearch','ssrIndexName','ssrIndexValue','pageNum','keyword']:
  ms=[m.start() for m in re.finditer(re.escape(term),j)]
  log('TERM',term,len(ms))
  for ix in ms[:3]: log(re.sub(r'\s+',' ',j[max(0,ix-600):ix+1500])[:2100])
except Exception:log('FATAL',traceback.format_exc()[:2500])
finally:F.close()
