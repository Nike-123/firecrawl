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
 s=requests.Session(impersonate='chrome',timeout=90);base='https://www.morganlewis.com'
 headers={'Referer':base+'/our-people','X-Requested-With':'XMLHttpRequest','Accept':'text/html, */*'}
 params={'keyword':'','category':'bb82d24a9d7a45bd938533994c4e775a','sortBy':'lastname','pageNum':'1','numberPerPage':'10','numberPerSection':'5','additionalFilter':'','location':'','ssr':'','ssrIndexName':'','ssrIndexValue':'','fromDate':'','toDate':'','author':'','tag':'','cutoff':'true'}
 q=s.get(base+'/api/custom/peoplesearch/search',params=params,headers=headers)
 log('STATUS',q.status_code,len(q.content))
 t=q.text
 for term in ['Intellectual Property','data-json','json-subcategory','Practice','65e0fff506d341aea8877113cceb42bc','data-total']:
  ms=[m.start() for m in re.finditer(re.escape(term),t)]
  log('TERM',term,len(ms))
  for ix in ms[:3]: log(re.sub(r'\s+',' ',t[max(0,ix-400):ix+1200])[:1600])
 soup=BeautifulSoup(t,'html.parser')
 for el in soup.find_all(attrs={'data-json':True}):
  log('DATAJSON',el.name,el.get('class'),str(el.get('data-json'))[:3000])
 for el in soup.find_all(attrs={'data-json-subcategory':True}):
  log('DATASUB',el.name,el.get('class'),str(el.get('data-json-subcategory'))[:3000])
 # Count cards
 cards=soup.select('.c-content-team__card')
 log('CARDS',len(cards))
 for c in cards[:2]:
  log('CARD',re.sub(r'\s+',' ',c.get_text(' ',strip=True))[:500])
except Exception:log('FATAL',traceback.format_exc()[:2500])
finally:F.close()
