from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import requests, re, urllib.parse as u
from bs4 import BeautifulSoup
from urllib3.util.retry import Retry
url='https://www.maynardnexsen.com/professionals?do_item_search=1&fullname=&position=**&office=**&area=470&industry=**&barcourt=**&school=**&keyword=#form-search-results'
def get(link,key):
 p=Path('raw',key);p.parent.mkdir(exist_ok=True)
 if not p.exists():
  s=requests.Session();s.mount('https://',requests.adapters.HTTPAdapter(max_retries=Retry(total=3,backoff_factor=1,status_forcelist=[403,429,500,502,503,504])))
  r=s.get(link,timeout=25,headers={'User-Agent':'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36','Accept':'text/html,text/vcard,*/*'})
  r.raise_for_status();p.write_bytes(r.content)
 return BeautifulSoup(p.read_bytes(),'html.parser')
def person(pair):
 i,link=pair
 try:
  page=get(link,str(i)+'.html')
  for a in page.select('a[href]'):
   if re.search('vcard|vcf',str(a),re.I):
    card=u.urljoin(link,a['href']);print(i,card);get(card,str(i)+'.vcf');break
 except requests.RequestException as e: print(i,e)
if __name__=='__main__':
 page=get(url,'index.html');links=list(dict.fromkeys(u.urljoin(url,a['href']) for a in page.select('a[href*="professionals-"]') if 'directory' not in a['href'] and a.get_text(strip=True)))
 print(links);assert 0<len(links)<100
 with ThreadPoolExecutor(3) as pool:list(pool.map(person,enumerate(links)))

