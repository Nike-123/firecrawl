import os, sys, re, subprocess, traceback
LOG = open('kts_scout.txt','w',encoding='utf-8')
def log(*x):
 s=' '.join(map(str,x)); print(s,flush=True); LOG.write(s+'\n'); LOG.flush()
try:
 p='/tmp/ktslibs'; os.makedirs(p,exist_ok=True); sys.path.insert(0,p)
 try: from curl_cffi import requests
 except Exception:
  r=subprocess.run([sys.executable,'-m','pip','install','-q','--no-input','--target',p,'--break-system-packages','curl_cffi'],capture_output=True,text=True,timeout=600); log('pip',r.returncode,(r.stderr or '')[-400:]); sys.path.insert(0,p); from curl_cffi import requests
 s=requests.Session(impersonate='chrome',timeout=90)
 url='https://ktslaw.com/people?Services=Trademark%2C%20Copyright%20%26%20Advertising%3BPatent%20Litigation%3BPatents%3BTrademark%20Litigation%3BIntellectual%20Property;Adversarial%20Patent%20Prosecution%E2%84%A0'
 r=s.get(url); log('PAGE',r.status_code,len(r.content),r.url); html=r.text; open('kts_page.html','w',encoding='utf-8').write(html)
 scripts=re.findall(r'<script[^>]+src=["\']([^"\']+)',html,re.I)
 log('scripts',len(scripts))
 os.makedirs('kts_js',exist_ok=True)
 keys=['filterby','services','search','people','loadmore','load-more','pagination','api/','ajax','fetch(','axios','endpoint']
 for i,src in enumerate(scripts):
  full=src if src.startswith('http') else 'https://ktslaw.com'+(src if src.startswith('/') else '/'+src)
  try:
   q=s.get(full); tx=q.text
   if q.status_code==200 and len(tx)>0:
    safe=re.sub(r'[^A-Za-z0-9._-]','_',src.split('/')[-1])[:80]
    fn=f'kts_js/{i}_{safe}'; open(fn,'w',encoding='utf-8').write(tx)
    hits=[k for k in keys if k.lower() in tx.lower()]
    if hits: log('JS',i,q.status_code,len(tx),src,'hits='+','.join(hits),fn)
  except Exception as e: log('JSERR',src,str(e)[:100])
 # find API-like URLs and markup controls
 for pat in [r'(?i).{0,100}(?:api/|/people/|load.?more|pageSize|page_size|filterBy|searchTerm|services=).{0,180}',r'(?i)<[^>]*(?:filter|service|people|load|search)[^>]*>']:
  found=re.findall(pat,html)
  log('PATTERN',pat,'matches',len(found))
  for x in found[:80]: log(re.sub(r'\s+',' ',x)[:500])
except Exception: log('FATAL',traceback.format_exc()[:3000])
finally: LOG.close()
