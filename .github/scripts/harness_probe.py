import pathlib,requests
out=pathlib.Path('harnessip_probe'); out.mkdir(exist_ok=True)
for name,url in [('directory','https://www.harnessip.com/people/'),('profile','https://www.harnessip.com/people/benjamin-alston/'),('vcard','https://www.harnessip.com/people/benjamin-alston/vcard')]:
 try:
  r=requests.get(url,timeout=30,headers={'User-Agent':'Mozilla/5.0'},allow_redirects=True); print(name,r.status_code,r.url,len(r.content)); (out/(name+'.txt')).write_text(r.text[:20000] if name=='vcard' else r.text,encoding='utf8')
 except Exception as e: print(name,repr(e))
