import requests,bs4,json,pathlib,time,re,concurrent.futures,threading
from urllib.parse import urljoin,urlparse
from email.utils import parsedate_to_datetime
from datetime import datetime,timezone
out=pathlib.Path('slater_ci'); raw=out/'raw';raw.mkdir(parents=True,exist_ok=True); log=[]; lock=threading.Lock()
def fetch(url,path):
 for i in range(5):
  try:
   r=requests.get(url,timeout=(12,30),headers={'User-Agent':'Mozilla/5.0'},allow_redirects=True)
   with lock: log.append({'url':url,'status':r.status_code,'attempt':i+1,'final_url':r.url})
   if r.status_code in (403,429,500,502,503,504) and i<4:
    try: delay=float(r.headers.get('Retry-After',''))
    except ValueError:
     try: delay=max(0,(parsedate_to_datetime(r.headers['Retry-After'])-datetime.now(timezone.utc)).total_seconds())
     except Exception: delay=2**i
    time.sleep(min(delay,60));continue
   r.raise_for_status();path.write_bytes(r.content);return r.text
  except Exception as e:
   with lock:log.append({'url':url,'attempt':i+1,'error':str(e)})
   if i==4:return None
   time.sleep(2**i)
base='https://slatermatsil.com/professionals/'; html=fetch(base,raw/'directory.html');assert html
s=bs4.BeautifulSoup(html,'html.parser'); links=[];seen=set()
for a in s.select('a[href]'):
 u=urljoin(base,a['href']).split('#')[0].rstrip('/'); p=urlparse(u)
 if p.hostname=='slatermatsil.com' and re.fullmatch(r'/professionals/(?!view$)[^/]+',p.path) and u not in seen:
  seen.add(u);links.append({'url':u,'text':a.get_text(' ',strip=True)})
(out/'directory.json').write_text(json.dumps(links,indent=2));print('links',len(links),flush=True)
checkpoint=out/'checkpoint.json';done=json.loads(checkpoint.read_text()) if checkpoint.exists() else {}
def work(x):
 slug=urlparse(x['url']).path.split('/')[-1];html=fetch(x['url'],raw/(slug+'.html'))
 if html is None:return {**x,'error':'fetch failed'}
 s=bs4.BeautifulSoup(html,'html.parser');cards=[]
 for a in s.select('a[href]'):
  u=urljoin(x['url'],a['href'])
  if ('.vcf' in u.lower() or 'vcard' in u.lower()) and u not in cards and urlparse(u).hostname=='slatermatsil.com':cards.append(u)
 for i,u in enumerate(cards):fetch(u,raw/(slug+f'-{i}.vcf'))
 return {**x,'file':slug+'.html','vcards':cards}
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
 for x in ex.map(work,[x for x in links if x['url'] not in done or done[x['url']].get('error')]):
  done[x['url']]=x;checkpoint.write_text(json.dumps(done,indent=2));print(len(done),x['url'],flush=True)
(out/'results.json').write_text(json.dumps([done[x['url']] for x in links],indent=2));(out/'fetch_log.json').write_text(json.dumps(log,indent=2))
for x in links:
 slug=urlparse(x['url']).path.split('/')[-1]; u=base+'modal/'+slug
 fetch(u,raw/(slug+'-modal.html'))
(out/'fetch_log.json').write_text(json.dumps(log,indent=2))
