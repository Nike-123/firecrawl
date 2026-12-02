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
 # Log all filter-related elements
 for el in soup.find_all(True):
  cls=' '.join(el.get('class') or [])
  if 'filter' in cls.lower() or 'js-filterType' in cls:
   log('EL',el.name,cls,'id='+str(el.get('id')),'value='+str(el.get('value')),'data-id='+str(el.get('data-id')),'text='+re.sub(r'\s+',' ',el.get_text(' ',strip=True))[:200])
 # Log all inputs with class js-filterType-input
 for el in soup.select('input.js-filterType-input'):
  log('CHK','id='+str(el.get('id')),'value='+str(el.get('value')),'data-id='+str(el.get('data-id')),'checked='+str(el.has_attr('checked')),'parent_text='+re.sub(r'\s+',' ',el.parent.get_text(' ',strip=True))[:300] if el.parent else '')
 # Log filter container HTML snippet
 fc=soup.select_one('.c-filter__container')
 if fc: log('FILTERHTML',re.sub(r'\s+',' ',str(fc))[:8000])
 else: log('NOFILTERCONTAINER')
 # Log data attributes on js-data-container
 for el in soup.select('.js-data-container'):
  log('DATACONT',el.attrs)
except Exception:log('FATAL',traceback.format_exc()[:2500])
finally:F.close()
