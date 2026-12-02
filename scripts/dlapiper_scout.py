import os,sys,re,json,subprocess,traceback,urllib.parse
LOG=open('dlapiper_scout.txt','w',encoding='utf-8')
def log(*a):
 s=' '.join(str(x) for x in a); print(s,flush=True); LOG.write(s+'\n'); LOG.flush()
TARGET='/tmp/dlapiper-libs';os.makedirs(TARGET,exist_ok=True);sys.path.insert(0,TARGET)
try:
 try:
  from curl_cffi import requests
 except Exception:
  p=subprocess.run([sys.executable,'-m','pip','install','-q','--no-input','--target',TARGET,'--break-system-packages','curl_cffi','beautifulsoup4'],capture_output=True,text=True,timeout=600)
  log('pip',p.returncode,(p.stderr or '')[-600:]);sys.path.insert(0,TARGET)
  from curl_cffi import requests
 from bs4 import BeautifulSoup
 sess=requests.Session(impersonate='chrome',timeout=75)
 base='https://www.dlapiper.com'
 url=base+'/en/people?sort=professional_level_ascending&t=All&f:CountriesID=[United%20States]&f:RelatedCapabilityID=[Intellectual%20Property,Patent%20Litigation,Trademark%20and%20Copyright%20Litigation]'
 r=sess.get(url,headers={'Accept':'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8','Accept-Language':'en-US,en;q=0.9'})
 html=r.text
 log('FETCH',r.status_code,len(html),r.url,r.headers.get('content-type'))
 # If Vercel serves its JavaScript verification page to the HTTP client, try the normal
 # public page in a real Chromium browser before inspecting its search scripts.
 if r.status_code==429 or 'Vercel Security Checkpoint' in html:
  try:
   from playwright.sync_api import sync_playwright
  except Exception:
   p=subprocess.run([sys.executable,'-m','pip','install','-q','--no-input','--target',TARGET,'--break-system-packages','playwright'],capture_output=True,text=True,timeout=600)
   log('PLAYWRIGHT_PIP',p.returncode,(p.stderr or '')[-500:]);sys.path.insert(0,TARGET)
   try: from playwright.sync_api import sync_playwright
   except Exception: log('PLAYWRIGHT_IMPORT_FAILED',traceback.format_exc()[-1000:]); raise
  env=os.environ.copy();env['PYTHONPATH']=TARGET+os.pathsep+env.get('PYTHONPATH','')
  p=subprocess.run([sys.executable,'-m','playwright','install','--with-deps','chromium'],capture_output=True,text=True,timeout=900,env=env)
  log('CHROMIUM_INSTALL',p.returncode,(p.stdout or '')[-700:],(p.stderr or '')[-900:])
  with sync_playwright() as pw:
   try: browser=pw.chromium.launch(channel='chrome',headless=True,args=['--disable-dev-shm-usage'])
   except Exception: browser=pw.chromium.launch(headless=True,args=['--disable-dev-shm-usage'])
   page=browser.new_page(locale='en-US',viewport={'width':1440,'height':1000})
   response=page.goto(url,wait_until='domcontentloaded',timeout=120000)
   log('BROWSER_GOTO',response.status if response else None,'url',page.url,'title',page.title())
   page.wait_for_timeout(12000)
   html=page.content()
   text=page.locator('body').inner_text(timeout=20000)
   log('BROWSER_AFTER',len(html),'TITLE',page.title(),'TEXT',re.sub(r'\s+',' ',text)[:2500])
   for s in page.locator('script[src]').evaluate_all('(els)=>els.map(e=>e.src)')[:60]: log('BROWSER_SCRIPT',s)
   browser.close()
 soup=BeautifulSoup(html,'html.parser')
 log('TITLE',soup.title.get_text(' ',strip=True) if soup.title else '')
 log('BODYTEXT',re.sub(r'\s+',' ',soup.get_text(' ',strip=True))[:2200])
 log('SCRIPT_COUNT',len(soup.select('script[src]')))
 for s in soup.select('script[src]'):
  src=urllib.parse.urljoin(base,s.get('src',''))
  log('SCRIPT',src)
 for el in soup.select('script:not([src])'):
  tx=el.string or el.get_text()
  if tx and any(x in tx.lower() for x in ['people','search','sitecore','initialstate','countriesid','relatedcapability']):
   log('INLINE',re.sub(r'\s+',' ',tx)[:2500])
 for term in ['RelatedCapabilityID','CountriesID','Intellectual Property','dlapiper.com/en/people','Results','pagination','__NEXT_DATA__','sitecore','graphql','search']:
  matches=[m.start() for m in re.finditer(re.escape(term),html,re.I)]
  log('HTMLTERM',term,len(matches))
  for at in matches[:2]: log('HTMLCTX',re.sub(r'\s+',' ',html[max(0,at-260):at+900])[:1200])
 # Download candidate scripts; collect API/search endpoint strings and terms.
 scripts=[urllib.parse.urljoin(base,s.get('src','')) for s in soup.select('script[src]')]
 hits=[]; patterns=['relatedcapabilityid','countriesid','relatedcapability','/api/','graphql','search', 'professional_level_ascending','f:']
 for idx,u in enumerate(scripts):
  if idx>=65: break
  try:
   q=sess.get(u,headers={'Referer':r.url},timeout=60)
   body=q.text
   if q.status_code!=200 or len(body)<200: continue
   low=body.lower(); counts={p:low.count(p) for p in patterns if p in low}
   if counts:
    log('JSHIT',q.status_code,len(body),u,counts)
    for term in ['RelatedCapabilityID','CountriesID','relatedCapability','graphql','/api/']:
     ms=[m.start() for m in re.finditer(re.escape(term),body,re.I)]
     for at in ms[:2]:
      log('JSCTX',term,re.sub(r'\s+',' ',body[max(0,at-240):at+700])[:980])
    for ep in re.findall(r'["\']([^"\']{0,180}(?:/api/|graphql|search|people)[^"\']{0,120})["\']',body,re.I):
     hits.append(ep)
  except Exception as e: log('JSERR',type(e).__name__,str(e)[:150],u[:150])
 log('ENDPOINT_STRINGS',json.dumps(sorted(set(hits))[:160],ensure_ascii=False))
except Exception:
 log('FATAL',traceback.format_exc()[-3500:])
finally: LOG.close()
