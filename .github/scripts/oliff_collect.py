import requests,bs4,json,pathlib,time,hashlib,concurrent.futures,threading
from urllib.parse import urljoin,urlparse
from email.utils import parsedate_to_datetime
base='https://www.oliff.com/search-professionals/'; out=pathlib.Path('oliff_ci'); raw=out/'raw';raw.mkdir(parents=True,exist_ok=True)
lock=threading.Lock(); log=[]
def fetch(url,filename):
 for attempt in range(5):
  try:
   r=requests.get(url,timeout=(12,35),headers={'User-Agent':'Mozilla/5.0 (compatible; research directory)'},allow_redirects=True)
   with lock: log.append({'url':url,'status':r.status_code,'attempt':attempt+1,'final_url':r.url})
   if r.status_code in (403,429,500,502,503,504) and attempt<4:
    h=r.headers.get('Retry-After','');
    try: delay=float(h)
    except ValueError:
     try: delay=max(0,(parsedate_to_datetime(h)-__import__('datetime').datetime.now(__import__('datetime').timezone.utc)).total_seconds())
     except Exception: delay=2**attempt
    time.sleep(min(delay,60));continue
   r.raise_for_status(); (raw/filename).write_bytes(r.content);return r.text
  except Exception as e:
   with lock: log.append({'url':url,'error':str(e),'attempt':attempt+1})
   if attempt==4:return None
   time.sleep(2**attempt)
html=fetch(base,'directory.html'); assert html
import re
m=re.search(r'window\.professional_search_data\s*=\s*(\[.*?\]);',html,re.S)
assert m, 'Missing directory data'
data=json.loads(m.group(1)); data.sort(key=lambda x:x['sort_name'].lower())
(out/'directory_all.json').write_text(json.dumps(data,indent=2))
links=[{'name':x['name'],'url':x['permalink'],'id':x['ID'],'sort_name':x['sort_name'],'position':x['position'],'listing_email':x['email']} for x in data if not ({238,334} & set(x['position_ids']))]
assert len(links)>0
(out/'directory.json').write_text(json.dumps(links,indent=2)); print('links',len(links),flush=True)
def work(x):
 slug=urlparse(x['url']).path.strip('/').split('/')[-1];filename=slug+'.html';html=fetch(x['url'],filename)
 if html is None:return {**x,'error':'profile fetch failed'}
 s=bs4.BeautifulSoup(html,'html.parser'); vc=[]
 for a in s.select('a[href]'):
  u=urljoin(x['url'],a['href'])
  if '.vcf' in u.lower() and u not in vc:vc.append(u)
 cards=[]
 for i,u in enumerate(vc):
  body=fetch(u,slug+'-'+str(i)+'.vcf');cards.append({'url':u,'body_fetched':body is not None})
 return {**x,'file':filename,'sha256':hashlib.sha256((raw/filename).read_bytes()).hexdigest(),'vcards':cards}
checkpoint=out/'checkpoint.json'; done=json.loads(checkpoint.read_text()) if checkpoint.exists() else {}; todo=[x for x in links if x['url'] not in done or done[x['url']].get('error')]
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
 for x in ex.map(work,todo):
  done[x['url']]=x; checkpoint.write_text(json.dumps(done,indent=2)); print(len(done),x['name'],flush=True)
(out/'results.json').write_text(json.dumps([done[x['url']] for x in links],indent=2)); (out/'fetch_log.json').write_text(json.dumps(log,indent=2))
