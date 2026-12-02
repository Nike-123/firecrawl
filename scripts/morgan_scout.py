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
 s=requests.Session(impersonate='chrome',timeout=90);base='https://www.morganlewis.com'
 headers={'Referer':base+'/our-people','X-Requested-With':'XMLHttpRequest','Accept':'text/html, */*'}
 IP='dc9de479ca8a4da1b47414967b7e2fad'; TOP='bb82d24a9d7a45bd938533994c4e775a'
 variants=[
  ('ip_only',IP),
  ('top_ip',TOP+';'+IP),
  ('ip_top',IP+';'+TOP),
  ('full',TOP+':65e0fff506d341aea8877113cceb42bc:Intellectual Property:'+IP),
 ]
 for name,cat in variants:
  params={'keyword':'','category':cat,'sortBy':'lastname','pageNum':'1','numberPerPage':'5','numberPerSection':'5','additionalFilter':'','location':'','ssr':'','ssrIndexName':'','ssrIndexValue':'','fromDate':'','toDate':'','author':'','tag':'','cutoff':'true'}
  q=s.get(base+'/api/custom/peoplesearch/search',params=params,headers=headers)
  m=re.search(r'data-total="(\d+)"',q.text)
  soup=BeautifulSoup(q.text,'html.parser')
  cards=soup.select('.c-content-team__card')
  log(name,q.status_code,len(q.content),'total=',m.group(1) if m else None,'cards=',len(cards))
  if cards:
   c=cards[0]
   log('SAMPLE',re.sub(r'\s+',' ',c.get_text(' ',strip=True))[:300])
   # find mailto
   for a in c.select('a[href^="mailto:"]'): log('MAILTO',a.get('href'))
   for a in c.select('a'): log('LINK',a.get('href'),re.sub(r'\s+',' ',a.get_text(' ',strip=True))[:80])
except Exception:log('FATAL',traceback.format_exc()[:2500])
finally:F.close()
