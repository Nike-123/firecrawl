import os,sys,re,subprocess,traceback,csv,time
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
 s.get(base+'/our-people')
 headers={'Referer':base+'/our-people','X-Requested-With':'XMLHttpRequest','Accept':'text/html, */*'}
 TOP='bb82d24a9d7a45bd938533994c4e775a'; IP='dc9de479ca8a4da1b47414967b7e2fad'
 CAT=f'{TOP}{{{IP}}}'
 log('CATEGORY',CAT)
 def fetch(page,per):
  params={'keyword':'','category':CAT,'sortBy':'lastname','pageNum':str(page),'numberPerPage':str(per),'numberPerSection':'5','additionalFilter':'','location':'','ssr':'','ssrIndexName':'','ssrIndexValue':'','fromDate':'','toDate':'','author':'','tag':'','cutoff':'true'}
  q=s.get(base+'/api/custom/peoplesearch/search',params=params,headers=headers)
  return q
 q=fetch(1,5)
 m=re.search(r'data-total="(\d+)"',q.text)
 log('TEST_TOTAL',m.group(1) if m else None,'status',q.status_code,'len',len(q.content))
 if not m or m.group(1)!='252':
  log('UNEXPECTED_TOTAL_ABORT'); raise SystemExit(1)
 total=252; per=100
 pages=(total+per-1)//per
 rows=[]; seen=set()
 SUFFIX={'JR','SR','II','III','IV','V','MD','JD','ESQ','PHD'}
 PREFIX={'DR','PROF','MR','MRS','MS'}
 def split_name(full):
  full=re.sub(r'\([^)]*\)',' ',full.strip())
  full=re.sub(r'\s+',' ',full.replace(',',' '))
  parts=full.split()
  normalize=lambda part:re.sub(r'[^A-Za-z0-9]','',part).upper()
  while parts and normalize(parts[-1]) in SUFFIX: parts.pop()
  while parts and normalize(parts[0]) in PREFIX: parts.pop(0)
  # Directory display names sometimes put a middle initial before the given name.
  if len(parts)>2 and len(normalize(parts[0]))==1: parts.pop(0)
  if not parts: return '',''
  if len(parts)==1: return parts[0].strip('.').title(),''
  return parts[0].strip('.').title(),parts[-1].strip('.').title()
 for pg in range(1,pages+1):
  q=fetch(pg,per)
  soup=BeautifulSoup(q.text,'html.parser')
  cards=soup.select('.c-content-team__card')
  log('PAGE',pg,'cards',len(cards))
  for c in cards:
   name_el=c.select_one('.c-content-team__name')
   if not name_el: continue
   full=name_el.get_text(' ',strip=True)
   email=''
   a=c.select_one('a[href^="mailto:"]')
   if a: email=a.get('href').replace('mailto:','').strip()
   bio=''
   link=c.select_one('a.c-content_team__link')
   if link and link.get('href'): bio=base+link.get('href') if link.get('href').startswith('/') else link.get('href')
   title_el=c.select_one('.c-content-team__title')
   title=title_el.get_text(' ',strip=True) if title_el else ''
   city_el=c.select_one('.c-content-team__city')
   city=city_el.get_text(' ',strip=True) if city_el else ''
   fn,ln=split_name(full)
   key=(fn.lower(),ln.lower(),email.lower())
   if key in seen: continue
   seen.add(key)
   rows.append({'first_name':fn,'last_name':ln,'email':email,'full_name':full.title(),'title':title,'office':city,'profile_url':bio})
  time.sleep(1)
 unique_emails=len(set(r['email'].lower() for r in rows if r['email']))
 missing_email=sum(1 for r in rows if not r['email'])
 log('ROWS',len(rows),'unique_emails',unique_emails,'missing_email',missing_email)
 if len(rows)!=total or unique_emails!=len(rows) or missing_email:
  raise RuntimeError(f'Incomplete/duplicate directory result: expected {total}, got {len(rows)}, unique emails {unique_emails}, missing emails {missing_email}')
 rows.sort(key=lambda r:(r['last_name'].lower(),r['first_name'].lower()))
 with open('morgan_ip_people.csv','w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=['first_name','last_name','email'])
  w.writeheader()
  for r in rows: w.writerow({'first_name':r['first_name'],'last_name':r['last_name'],'email':r['email']})
 with open('morgan_ip_people_full.csv','w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=['first_name','last_name','email','full_name','title','office','profile_url'])
  w.writeheader()
  for r in rows: w.writerow(r)
 missing=[r for r in rows if not r['email']]
 with open('morgan_STATUS.md','w',encoding='utf-8') as f:
  f.write('# Morgan Lewis Intellectual Property professionals\n\n')
  f.write(f'- Filtered directory records scraped from Morgan Lewis official people search (Practice = Intellectual Property): {len(rows)}.\n')
  f.write('- Directory total for the filter: 252.\n')
  f.write(f'- CSV records with an email: {sum(1 for r in rows if r["email"])}; missing email: {len(missing)}.\n')
  f.write('- Email addresses are taken from Morgan Lewis directory result cards (mailto links); deliverability was not tested.\n')
  f.write('- Google Sheet: [Morgan Lewis Intellectual Property Professionals](https://docs.google.com/spreadsheets/d/1lFLWqVbH7sJcsD0vOmL7iUBhfSbIrrPLqvitLzOZwhs/edit), tab `Attorneys`.\n')
  f.write('- Files: `morgan_ip_people.csv` (first_name, last_name, email) and `morgan_ip_people_full.csv` (includes title, office, profile URL).\n')
  if missing:
   f.write('- Missing-email profiles:\n')
   for r in missing: f.write(f'  - {r["full_name"]} ({r["profile_url"]})\n')
 log('DONE')
except Exception:log('FATAL',traceback.format_exc()[:2500])
finally:F.close()
