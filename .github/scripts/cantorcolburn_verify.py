import concurrent.futures,csv,html,json,os,pathlib,quopri,re,threading,time
from urllib.parse import urljoin,unquote
import requests
from bs4 import BeautifulSoup

BASE='https://www.cantorcolburn.com/'
URL=BASE+'professionals.html?do_item_search=1'
OUT=pathlib.Path('cantorcolburn_ci'); OUT.mkdir(exist_ok=True)
RAW=OUT/'raw'; RAW.mkdir(exist_ok=True)
S=requests.Session(); S.headers.update({'User-Agent':'Mozilla/5.0 (compatible; directory-quality-audit/1.0)','Accept':'text/html,text/vcard,text/plain,*/*'})

def fetch(url):
    for attempt in range(5):
        try:
            r=S.get(url,timeout=40,allow_redirects=True)
            if r.status_code in (403,429,500,502,503,504):
                if attempt==4: r.raise_for_status()
                retry=r.headers.get('Retry-After',''); time.sleep(min(int(retry),90) if retry.isdigit() else min(2**attempt,30)); continue
            r.raise_for_status(); return r
        except (requests.Timeout,requests.ConnectionError):
            if attempt==4: raise
            time.sleep(min(2**attempt,30))
    raise RuntimeError('retries exhausted')

def line(v,field):
    match=re.search(r'^'+field+r'(?:;[^:]*)?:(.*)$',v,re.M|re.I)
    return quopri.decodestring(match.group(1)).decode('cp1252',errors='replace').strip() if match else ''

r=fetch(URL); (RAW/'directory.html').write_text(r.text,encoding='utf-8')
soup=BeautifulSoup(r.content,'html.parser'); text=soup.get_text(' ',strip=True)
m=re.search(r'(\d+)\s+matches\.',text,re.I)
if not m: raise ValueError('source result count not found; refusing to interpret response')
total=int(m.group(1)); rows=list(csv.reader(open('cantorcolburn_export/records.tsv',encoding='utf-8'),delimiter='\t'))
if len(rows)!=total: raise ValueError(f'expected {total}, manual records {len(rows)}')
items=[]
for first,last,email,slug,vid in rows:
    url=urljoin(BASE,'professionals-'+slug+'.html'); card=urljoin(BASE,'vcard-'+vid+'.vcf')
    links=[a for a in soup.find_all('a',href=True) if urljoin(URL,html.unescape(a['href']))==url and a.get_text(' ',strip=True)]
    if not links: raise ValueError('profile anchor not found: '+url)
    item={'first_name':first,'last_name':last,'email':email,'profile_url':url,'vcard_url':card,'display_name':links[0].get_text(' ',strip=True),'id':vid}
    items.append(item)
if len({x['profile_url'] for x in items})!=len(items): raise ValueError('duplicate profiles')

def verify(item):
    vid=item['id']; out={'id':vid,'display_name':item['display_name'],'profile_url':item['profile_url'],'vcard_url':item['vcard_url'],'status':'fetch_failed','problems':[]}
    try:
        r=fetch(item['profile_url']); (RAW/f'profile-{vid}.html').write_text(r.text,encoding='utf-8')
        s=BeautifulSoup(r.content,'html.parser'); headings=[x.get_text(' ',strip=True) for x in s.find_all(['h1','h2'])]; emails=[unquote(a['href'][7:].split('?')[0]) for a in s.select('a[href^="mailto:"]')]; cards=[urljoin(r.url,html.unescape(a['href'])) for a in s.find_all('a',href=True) if '.vcf' in a['href'].lower()]
        out.update(profile_name_match=item['display_name'] in headings,profile_email_match=item['email'].lower() in [e.lower() for e in emails],profile_vcard_match=item['vcard_url'] in cards)
        if not all([out['profile_name_match'],out['profile_email_match'],out['profile_vcard_match']]): out['problems'].append('profile name, email, or vCard link differs')
    except requests.RequestException as e:
        out['problems'].append('profile fetch failed: '+str(e)); return out
    try:
        r=fetch(item['vcard_url']); v=r.content.decode('cp1252',errors='replace'); (RAW/f'vcard-{vid}.vcf').write_bytes(r.content)
        if 'BEGIN:VCARD' not in v or 'END:VCARD' not in v: raise ValueError('invalid vCard response')
        fn=line(v,'FN'); email=line(v,'EMAIL'); n=line(v,'N'); title=line(v,'TITLE'); given=n.split(';')[1] if len(n.split(';'))>1 else ''
        out.update(vcard_fn=fn,vcard_email=email,vcard_n=n,vcard_title=title,vcard_name_match=fn==item['display_name'],vcard_email_match=email.lower()==item['email'].lower(),vcard_given_match=given==item['first_name'])
        if not out['vcard_name_match'] or not out['vcard_email_match'] or not out['vcard_given_match']: out['problems'].append('vCard name, given name or email differs')
        out['status']='source_mismatch' if out['problems'] else 'fully_verified'
    except (requests.RequestException,ValueError) as e:
        out['problems'].append('vCard fetch/parse failed: '+str(e)); out['status']='profile_verified_vcard_unavailable' if not out.get('problems',[])[:-1] else 'source_mismatch'
    return out

results=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
    for i,x in enumerate(executor.map(verify,items),1):
        results.append(x); (OUT/'verification_checkpoint.json').write_text(json.dumps(results,indent=2,ensure_ascii=False),encoding='utf-8'); print(f'verified {i}/{total}: {x["display_name"]} {x["status"]}',flush=True)
(OUT/'verification.json').write_text(json.dumps(results,indent=2,ensure_ascii=False),encoding='utf-8')
(OUT/'summary.json').write_text(json.dumps({'reported_total':total,'results':len(items),'statuses':{s:sum(x['status']==s for x in results) for s in set(x['status'] for x in results)},'problems':[x for x in results if x['problems']]},indent=2),encoding='utf-8')
print((OUT/'summary.json').read_text(),flush=True)
