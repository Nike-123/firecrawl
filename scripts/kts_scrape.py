import os, sys, re, csv, json, time, subprocess, traceback, html as htmlmod
from urllib.parse import urljoin
LOG=open('kts_scrape_log.txt','w',encoding='utf-8')
def log(*x):
 s=' '.join(map(str,x)); print(s,flush=True); LOG.write(s+'\n'); LOG.flush()
TARGET='/tmp/ktslibs'; os.makedirs(TARGET,exist_ok=True); sys.path.insert(0,TARGET)
try:
 try: from curl_cffi import requests
 except Exception:
  r=subprocess.run([sys.executable,'-m','pip','install','-q','--no-input','--target',TARGET,'--break-system-packages','curl_cffi'],capture_output=True,text=True,timeout=600)
  log('pip',r.returncode,(r.stderr or '')[-300:]); sys.path.insert(0,TARGET); from curl_cffi import requests
 s=requests.Session(impersonate='chrome',timeout=90)
 root='https://ktslaw.com/'
 services='Trademark, Copyright & Advertising;Patent Litigation;Patents;Trademark Litigation;Intellectual Property;Adversarial Patent Prosecution℠'
 listing='https://ktslaw.com/people?Services=Trademark%2C%20Copyright%20%26%20Advertising%3BPatent%20Litigation%3BPatents%3BTrademark%20Litigation%3BIntellectual%20Property;Adversarial%20Patent%20Prosecution%E2%84%A0#filterBy'
 # Establish a first-party session and use the exact request body constructed by the site's infinite-scroll handler.
 page=s.get(listing); log('listing',page.status_code,len(page.content))
 headers={'Referer':listing,'X-Requested-With':'XMLHttpRequest','Content-Type':'application/json; charset=utf-8','Accept':'application/json, text/javascript, */*; q=0.01'}
 people={}; empty_at=None
 for offset in range(0,6000,12):
  payload={'searchType':'Bio','currentCount':offset,'getCount':12,'searchTerm':'','letter':'','facetStr':'|Services='+services}
  r=s.post(urljoin(root,'/api/sitecore/Solr/GetSearchResults'),json=payload,headers=headers)
  if r.status_code!=200: log('HTTP_ERROR',offset,r.status_code,r.text[:250]); break
  try: fragment=r.json()
  except Exception: fragment=r.text
  if isinstance(fragment,str): fragment=htmlmod.unescape(fragment)
  elif isinstance(fragment,dict): fragment=htmlmod.unescape(str(fragment.get('d',fragment)))
  cards=re.split(r'(?=<div class="result-cell\b)',fragment)
  cards=[c for c in cards if 'class="result-cell' in c]
  new=0
  for card in cards:
   murl=re.search(r'<a\s+href="(/en/people/[^"?#]+)"',card,re.I)
   mn=re.search(r'<h2\s+class="bio-heading">.*?<a[^>]*>(.*?)</a>',card,re.I|re.S)
   me=re.search(r'attr-email=["\']mailto:([^"\'?]+)',card,re.I)
   mt=re.search(r'<p\s+class="profile">(.*?)</p>',card,re.I|re.S)
   if not murl or not mn: continue
   slug=murl.group(1).strip()
   name=re.sub(r'<[^>]+>',' ',mn.group(1)); name=htmlmod.unescape(re.sub(r'\s+',' ',name)).strip()
   email=htmlmod.unescape(me.group(1).strip()) if me else ''
   title=htmlmod.unescape(re.sub(r'<[^>]+>',' ',mt.group(1))).strip() if mt else ''
   if slug not in people:
    people[slug]={'name':name,'email':email,'title':title,'url':urljoin(root,slug)}; new+=1
  log('page',offset,'cards',len(cards),'new',new,'collected',len(people))
  if not cards or not new:
   empty_at=offset; break
  if len(cards)<12:
   empty_at=offset+len(cards); break
  time.sleep(.25)
 log('TOTAL',len(people),'end',empty_at)
 # Save directory-transcribed records for review and as source provenance.
 with open('kts_people_raw.txt','w',encoding='utf-8') as f:
  for x in people.values(): f.write(f"{x['name']}|{x['email']}|{x['title']}|{x['url']}\n")

 # Split display names into first and last names; preserve particles and known multiword surnames.
 particles={'de','del','della','di','du','van','von','der','den','la','le','da','dos','ter','ten','st.','st','al','el','bin','ben'}
 suffixes={'jr','jr.','sr','sr.','ii','iii','iv','ph.d.','ph.d','phd','j.d.','jd','m.d.','md','m.b.a.','mba','m.sc.','msc','msc.','esq.','esq','ll.m.','llm','p.e.','pe','cpa'}
 overrides={
  'Mehrnaz Boroumand Smith':('Mehrnaz','Boroumand Smith'),
  'Briana W. Bell-Willis':('Briana','Bell-Willis'),
  'Jabeen S. Ahmad Ph.D.':('Jabeen','Ahmad'),
  'D. Lawson Allen':('D. Lawson','Allen'),
  'D. Lawson Allen':('D. Lawson','Allen'),
 }
 def splitname(raw):
  if raw in overrides:return overrides[raw]
  n=raw.replace('’',"'").strip()
  n=re.sub(r'^(?:Dr|Mr|Ms|Mrs)\.?\s+','',n,flags=re.I)
  n=re.sub(r'\s*\([^)]*\)','',n)
  n=re.sub(r',\s*(?:Ph\.?D\.?|J\.?D\.?|M\.?D\.?|Esq\.?|Jr\.?|Sr\.?|II|III|IV|M\.?B\.?A\.?).*$','',n,flags=re.I)
  toks=n.split()
  while len(toks)>1 and toks[-1].lower().rstrip(',') in suffixes:toks.pop()
  toks=[t.rstrip(',') for t in toks]
  if not toks:return '',''
  if len(toks)==1:return toks[0],''
  # Initials between given and family names are omitted from first/last fields.
  if len(toks)>2 and re.fullmatch(r'[A-Z]\.?',toks[0]):
   return ' '.join(toks[:-1]),toks[-1]
  core=[t for i,t in enumerate(toks) if i==0 or i==len(toks)-1 or not re.fullmatch(r'[A-Z]\.?',t)]
  if len(core)<2:core=toks
  last=[core[-1]]
  if len(core)>2 and core[-2].lower().rstrip('.') in particles: last.insert(0,core[-2])
  first=core[0]
  return first,' '.join(last)
 rows=[]; byemail={}
 for x in people.values():
  first,last=splitname(x['name']); email=x['email'].strip()
  if not email:
   # Profile pages sometimes expose email when the result tile does not.
   try:
    pr=s.get(x['url'],headers={'Referer':listing}); mm=re.search(r'attr-email=["\']mailto:([^"\'?]+)',pr.text,re.I)
    if mm:email=htmlmod.unescape(mm.group(1).strip()); x['email']=email
   except Exception as e: log('PROFILE_ERROR',x['url'],str(e)[:120])
  if not email:
   log('NO_EMAIL',x['name'],x['url']); continue
  k=email.lower()
  if k in byemail:
   log('DUP_EMAIL',email,x['name'],'previous',byemail[k]); continue
  byemail[k]=x['name']; rows.append((first,last,email))
 rows.sort(key=lambda z:(z[1].casefold(),z[0].casefold()))
 with open('kts_people.csv','w',newline='',encoding='utf-8') as f:
  w=csv.writer(f);w.writerow(['first_name','last_name','email']);w.writerows(rows)
 log('CSV_ROWS',len(rows),'UNIQUE_EMAILS',len(byemail),'FILTERED_RECORDS',len(people),'NO_EMAIL_COUNT',len(people)-sum(bool(x['email']) for x in people.values()))
 with open('kts_STATUS.md','w',encoding='utf-8') as f:
  f.write('# Kilpatrick Townsend IP professionals\n\n')
  f.write(f'- Filtered directory records scraped from KTS official people search: {len(people)}.\n')
  f.write('- Services: Trademark, Copyright & Advertising; Patent Litigation; Patents; Trademark Litigation; Intellectual Property; Adversarial Patent Prosecution℠.\n')
  f.write(f'- CSV records with an email: {len(rows)}; emails deduplicated case-insensitively.\n')
  f.write('- Email addresses are taken from KTS directory result tiles or corresponding profile pages; deliverability was not tested.\n')
  f.write('- Google Sheet: [Kilpatrick Townsend IP Professionals](https://docs.google.com/spreadsheets/d/1-AMQiw9_k_k_Vcyt6CAAEnSq2fsZpHan39QU4v6-ziM/edit), tab `Attorneys`.\n')
  f.write('- Sheet layout: firm/site block in rows 1–2, header at row 4, four frozen rows.\n')
  f.write('- File: `kts_people.csv` (first_name, last_name, email).\n')
except Exception: log('FATAL',traceback.format_exc()[:3000])
finally: LOG.close()
