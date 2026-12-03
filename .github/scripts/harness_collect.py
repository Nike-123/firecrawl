import concurrent.futures,hashlib,json,pathlib,re,threading,time,datetime,email.utils
from urllib.parse import urljoin,urlparse,unquote
import requests
from bs4 import BeautifulSoup
ROOT='https://www.harnessip.com/people/'
OUT=pathlib.Path('harnessip_ci'); RAW=OUT/'raw'; RAW.mkdir(parents=True,exist_ok=True)
log=[]; lock=threading.Lock()
def fetch(url,save):
 if urlparse(url).hostname!='www.harnessip.com': raise ValueError('unexpected host '+url)
 last=''
 for attempt in range(5):
  time.sleep(.3)
  try:
   r=requests.get(url,timeout=(15,40),headers={'User-Agent':'Mozilla/5.0 (compatible; directory-audit/1.0)'},allow_redirects=True)
   with lock: log.append({'url':url,'attempt':attempt+1,'status':r.status_code,'final_url':r.url})
   if r.status_code in (403,429,500,502,503,504):
    if attempt==4: r.raise_for_status()
    wait=r.headers.get('Retry-After','');
    try: delay=float(wait)
    except ValueError:
     try: delay=max(0,(email.utils.parsedate_to_datetime(wait)-datetime.datetime.now(datetime.timezone.utc)).total_seconds())
     except (TypeError,ValueError): delay=2**attempt
    time.sleep(min(delay,120)); continue
   r.raise_for_status()
   if urlparse(r.url).hostname!='www.harnessip.com': raise ValueError('redirected off host')
   data=r.content
   # vCards embed a large base64 photo. Save all other fields, and hash full response.
   if save.suffix=='.vcf':
    text=r.text; text=re.sub(r'(?im)^PHOTO[^:]*:.*(?:\r?\n[ \t].*)*', 'PHOTO:[embedded image omitted]',text); save.write_text(text,encoding='utf8')
   else: save.write_bytes(data)
   return {'url':r.url,'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data),'path':str(save)}
  except (requests.RequestException,ValueError) as e:
   last=str(e)
   with lock: log.append({'url':url,'attempt':attempt+1,'error':last})
   if attempt<4: time.sleep(2**attempt)
 raise RuntimeError(last or 'retries exhausted')
def norm(t): return ' '.join(t.split())
def run():
 dr=fetch(ROOT,RAW/'directory.html'); soup=BeautifulSoup((RAW/'directory.html').read_bytes(),'html.parser')
 cards=soup.select('section.attorney-listing article.contactinfo.card'); items=[]
 for card in cards:
  a=card.select_one('a.imagelink[href]'); h=a.select_one('h3') if a else None
  if not h: continue
  url=urljoin(ROOT,a['href']); mid=h.get('id',''); items.append({'directory_name':norm(h.get_text(' ',strip=True)),'profile_url':url,'id':mid})
 (OUT/'directory.json').write_text(json.dumps({'fetch':dr,'cards':items},indent=2,ensure_ascii=False),encoding='utf8')
 print('directory cards',len(cards),'parsed',len(items),flush=True)
 if not items: raise ValueError('directory cards not parsed')
 def one(pair):
  idx,x=pair; prefix=f'{idx:03d}'; out={**x}
  try:
   out['profile_fetch']=fetch(x['profile_url'],RAW/(prefix+'-profile.html'))
   s=BeautifulSoup((RAW/(prefix+'-profile.html')).read_bytes(),'html.parser'); h=s.find('h1'); out['profile_name']=norm(h.get_text(' ',strip=True)) if h else ''
   address=s.select_one('address.vcard-box'); out['profile_address_text']=norm(address.get_text(' ',strip=True)) if address else ''
   out['profile_emails']=sorted(set(re.findall(r'[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}',out['profile_address_text'])))
   links=[urljoin(out['profile_fetch']['url'],a['href']) for a in s.select('address.vcard-box a[href]') if '/vcard' in a['href']]
   out['vcard_url']=links[0] if links else None
   if out['vcard_url']:
    out['vcard_fetch']=fetch(out['vcard_url'],RAW/(prefix+'-vcard.vcf'))
    text=(RAW/(prefix+'-vcard.vcf')).read_text(encoding='utf8'); text=re.sub(r'\r?\n[ \t]','',text)
    for key in ['FN','N','EMAIL','TITLE','URL']:
     vals=re.findall(r'^'+key+r'(?:;[^:]*)?:(.*)$',text,re.I|re.M); out['vcard_'+key.lower()]=[v.strip() for v in vals]
   else: out['vcard_error']='not linked'
  except Exception as e: out['error']=str(e)
  return out
 results=[]
 with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
  for i,out in enumerate(ex.map(one,enumerate(items,1)),1):
   results.append(out); (OUT/'checkpoint.json').write_text(json.dumps(results,indent=2,ensure_ascii=False),encoding='utf8'); print(i,len(items),out['directory_name'],out.get('error','ok'),flush=True)
 (OUT/'results.json').write_text(json.dumps(results,indent=2,ensure_ascii=False),encoding='utf8')
try: run()
finally: (OUT/'fetch_log.json').write_text(json.dumps(log,indent=2,ensure_ascii=False),encoding='utf8')
