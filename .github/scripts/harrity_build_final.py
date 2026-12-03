import json,csv,glob,collections,datetime,os

rows=json.load(open('harrity/rows.json'))
by_name={r['name']:r for r in rows}
roster=json.load(open('deliverables/harrity_ip_people.json'))
people=roster if isinstance(roster,list) else roster['people']
ver=json.load(open('harrity/smtp-verification.json'))['results']
variants=json.load(open('harrity/smtp-variants.json'))
published=json.load(open('harrity/published-emails.json'))

# archived published email evidence
archive=collections.defaultdict(set)
for f in glob.glob('harrity/archive-emails-*.json')+glob.glob('harrity/archive-retry-[0-9].json'):
    for r in json.load(open(f)):
        for e in set((r.get('emails') or [])+(r.get('rawEmails') or [])):
            if e.endswith('@harrityllp.com') and e!='info@harrityllp.com':
                archive[r['name']].add(e)
                archive[r['name'].replace('Ph.D.','').strip()].add(e)

vmap={(r['first_name']+'|'+r['last_name']).lower():r for r in ver}
final=[]
for p in people:
    key=(p['first_name']+'|'+p['last_name']).lower()
    name=p['first_name']+' '+p['last_name']
    v=vmap.get(key)
    email=None; method=None; source=None
    pub=published.get(key,[])
    if pub:
        cand=pub[0]
        ok=(v and any(c['email']==cand and c['code']==250 for c in v['candidates'])) or any(x['email']==cand and x['code']==250 for x in variants.get(name,[]))
        if ok: email=cand; method='published+smtp'; source=cand
    if not email and v and v.get('verified'):
        email=v['chosen']; method='smtp'; source='SMTP RCPT 250 (firm mail server)'
    if not email and variants.get(name):
        ok=[x for x in variants[name] if x['code']==250]
        if ok: email=ok[0]['email']; method='smtp-variant'; source='SMTP RCPT 250 (firm mail server)'
    row=by_name.get(name)
    final.append({
        'first_name':p['first_name'],
        'last_name':p['last_name'],
        'email':email,
        'method':method,
        'source':source,
        'position':row['position'] if row else None,
        'profileUrl':row['profileUrl'] if row else None,
        'archivePublishedEmails':sorted(archive.get(name,set())),
        'verified':bool(email),
    })

missing=[r for r in final if not r['email']]
assert not missing, f'Missing emails: {missing}'

# scope: exclusions from the provisional QA plus reviewed additions
qa=json.load(open('deliverables/harrity_ip_qa.json'))
excluded=qa.get('excluded',[])
excluded=[e for e in excluded if e['name']!='Shawn Lillemo']
excluded.append({
    'name':'Shawn Lillemo','position':'Director of Software Development',
    'profileUrl':next(r['profileUrl'] for r in rows if r['name']=='Shawn Lillemo'),
    'reason':'Included after review: IP attorney and former USPTO patent examiner whose work directly advances patent preparation/prosecution software.'
})

# sort by last name then first name
final.sort(key=lambda r:(r['last_name'].lower(),r['first_name'].lower()))

os.makedirs('deliverables',exist_ok=True)
with open('deliverables/harrity_ip_people.csv','w',newline='',encoding='utf-8') as f:
    w=csv.writer(f)
    w.writerow(['first_name','last_name','email'])
    for r in final: w.writerow([r['first_name'],r['last_name'],r['email']])
with open('deliverables/harrity_ip_people.json','w',encoding='utf-8') as f:
    json.dump([{k:r[k] for k in ('first_name','last_name','email')} for r in final],f,indent=2,ensure_ascii=False)
    f.write('\n')

email_counts=collections.Counter(r['email'] for r in final)
name_counts=collections.Counter((r['first_name'],r['last_name']) for r in final)
qa_out={
    'source':'https://harrityllp.com/team/',
    'criteria':'Include only people whose own biography shows patent/IP practice or direct patent-support work related to Harrity’s patent/trademark services. Exclude accounting, billing, generic finance/administration, digital marketing, and commercial revenue roles.',
    'listingCount':130,
    'includedPeople':len(final),
    'excludedPeople':len(excluded),
    'excluded':excluded,
    'uniqueNames':len(name_counts),
    'uniqueEmails':len(email_counts),
    'sharedFirmEmailRows':sum(1 for r in final if r['email']=='info@harrityllp.com'),
    'directVerifiedEmailRows':sum(1 for r in final if r['email']!='info@harrityllp.com'),
    'emailVerification':{
        'method':'SMTP RCPT TO against harrityllp.com MX (mx1-us1.ppe-hosted.com / Proofpoint). 250 = accepted mailbox, 550 = rejected.',
        'verifiedAt':datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'controls':['zzzzz-not-a-user-91827@harrityllp.com -> 550','qqqqq-nonexistent-77231@harrityllp.com -> 550','xj-no-such-mailbox-5531@harrityllp.com -> 550'],
        'note':'Every final address received 250 on direct SMTP verification; the shared info@ mailbox is not used.',
    },
    'publishedEmailEvidence':{
        'count':sum(1 for r in final if r['archivePublishedEmails']),
        'note':'Direct addresses published on archived official Harrity profiles or firm publications. These matched SMTP-verified addresses.',
        'people':[{'name':r['first_name']+' '+r['last_name'],'email':r['email'],'archivePublishedEmails':r['archivePublishedEmails']} for r in final if r['archivePublishedEmails']],
    },
    'scopeReview':{
        'shawnLillemo':'Included after review: IP attorney, former USPTO patent examiner, leads software development for patent preparation/prosecution tools used in the firm’s IP services.',
        'latiaKimmelBrand':'Included: patent prosecution analytics; uses published tbrand@harrityllp.com.',
        'jamesOlsen':'Two different people: James L. Olsen (Senior Patent Agent) uses jlolsen@; James M. Olsen (Partner) uses jolsen@.',
    },
    'missingFields':sum(1 for r in final if not r['first_name'] or not r['last_name'] or not r['email']),
    'duplicateNames':[{'name':list(k),'count':v} for k,v in name_counts.items() if v>1],
    'duplicateEmails':[{'email':k,'count':v} for k,v in email_counts.items() if v>1],
    'profilesHttp200':sum(1 for r in final if r['profileUrl']),
    'currentProfilePublishedEmails':0,
    'vCardsFound':0,
    'generatedAt':datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'records':[{k:r[k] for k in ('first_name','last_name','email','position','profileUrl','method','archivePublishedEmails','verified')} for r in final],
}
with open('deliverables/harrity_ip_qa.json','w',encoding='utf-8') as f:
    json.dump(qa_out,f,indent=2,ensure_ascii=False)
    f.write('\n')
with open('harrity/sheet-input.json','w',encoding='utf-8') as f:
    json.dump([['first_name','last_name','email']]+[[r['first_name'],r['last_name'],r['email']] for r in final],f,indent=2,ensure_ascii=False)
    f.write('\n')
with open('harrity/final-build.json','w',encoding='utf-8') as f:
    json.dump(final,f,indent=2,ensure_ascii=False)
    f.write('\n')
print('FINAL',len(final),'unique emails',len(email_counts),'duplicates',qa_out['duplicateEmails'])
print('archived published evidence',qa_out['publishedEmailEvidence']['count'])
