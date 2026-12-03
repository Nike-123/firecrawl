import fs from 'node:fs';
const rows=JSON.parse(fs.readFileSync('chambers/rows.json','utf8'));
const ipPattern=/intellectual property|\bIP\b|trademark|trade\s*mark|\bIPR\b|patent|copyright|design right|industrial design|brand protection|domain name|passing off|trade secret|geographical indication/i;
const selected=[];
const excluded=[];
for(const r of rows){
 const matches=[...new Set((r.profileText||'').match(new RegExp(ipPattern.source,'gi'))||[])];
 if(matches.length){
   const idx=r.profileText.search(ipPattern);
   selected.push({row:r,matches,excerpt:r.profileText.slice(Math.max(0,idx-180),idx+340).replace(/\s+/g,' ').trim()});
 }else{
   excluded.push({index:r.index,name:r.name,position:r.position,profileUrl:r.profileUrl,reason:'No intellectual-property, trademark, patent, copyright, or related IP/brand practice stated in the profile.'});
 }
}
if(selected.length!==1||selected[0].row.index!==4) throw new Error('Unexpected IP selection: '+selected.map(x=>x.row.name).join(', '));
const out=[],records=[];
for(const {row:r,matches,excerpt} of selected){
 const first_name='Konstantina',last_name='Diola';
 const h=fs.readFileSync(r.profileFile,'utf8');
 const vcardLinks=[...new Set([...h.matchAll(/href="([^"]+\.vcf(?:\?[^"]*)?)"/gi)].map(m=>m[1]))];
 const rawEmail=r.rawEmails.find(e=>e!=='info@chambers.law')||null;
 const email=rawEmail||'info@chambers.law';
 const rec={index:r.index,displayName:r.name,first_name,last_name,email,emailStatus:rawEmail?'published':'shared_firm',emailSource:rawEmail?'profile page':'firm-wide email in profile page',position:r.position,profileUrl:r.profileUrl,profileHttpStatus:r.status,profileH1:r.h1[0]||null,profileTitle:r.title,profileNameMatched:r.h1.includes(r.name)&&r.title.startsWith(r.name),ipEvidence:{matches:[...new Set(matches.map(x=>x.toLowerCase()))],excerpt},profileEmails:r.emails,profileEmail:r.emails.includes(email),vcardStatus:vcardLinks.length?'vcard-link-found':'no-vcard-link',vcardLinks,note:rawEmail?'Direct personal email published on the profile.':'The profile publishes only the firm-wide info@chambers.law address. No person-specific address was found on the profile, in its raw HTML/metadata, or in targeted exact-name searches; the shared address is retained and flagged rather than inferring a personal email.'};
 out.push({first_name,last_name,email});records.push(rec);
}
const duplicateEmails=Object.entries(out.reduce((m,r)=>(m[r.email]=(m[r.email]||0)+1,m),{})).filter(([,n])=>n>1).map(([value,count])=>({value,count}));
const qa={
 source:'https://www.chambers.law/our-people/',
 criteria:'Only people whose own profile describes intellectual-property, trademark, patent, copyright, or closely related IP/brand work. General corporate, iGaming licensing, marketing, accounting, and administrative roles are excluded even when they involve licensing or brand work.',
 listingCount:rows.length,
 includedPeople:out.length,
 excludedPeople:excluded.length,
 excluded,
 uniqueNames:new Set(out.map(r=>`${r.first_name.toLowerCase()}|${r.last_name.toLowerCase()}`)).size,
 uniqueEmails:new Set(out.map(r=>r.email.toLowerCase())).size,
 screening:{profileTextsScreened:rows.length,rawProfileHtmlCrossCheck:true,rawHtmlNavigationFalsePositiveDetected:true,method:'Profile-level visible body text was screened. An additional raw-HTML pass showed that the global website navigation includes an "Intellectual Property Litigation" practice-area link on all 24 pages. That shared navigation was excluded; only the selected profile contains intellectual-property experience in the lawyer biography.',excludedSharedNavMatches:23},
 profilesHttp200:records.filter(r=>r.profileHttpStatus===200).length,
 profileNamesMatched:records.filter(r=>r.profileNameMatched).length,
 profileEmailsMatched:records.filter(r=>r.profileEmail).length,
 personalEmailsPublished:records.filter(r=>r.emailStatus==='published').length,
 sharedFirmEmailOnly:records.filter(r=>r.emailStatus==='shared_firm').length,
 vCardsFound:records.filter(r=>r.vcardStatus==='vcard-link-found').length,
 missingFields:out.filter(r=>!r.first_name||!r.last_name||!r.email).length,
 duplicateEmails,
 duplicateNames:0,
 nameSource:'Listing and profile heading.',
 emailSource:'The firm-wide info@chambers.law address is the only address published on the selected profile and in its raw HTML/metadata. Targeted exact-name searches did not yield a direct address. No address inferred from an email pattern.',
 googleSheet:{title:'Chambers IP People',spreadsheetId:'1ZjLzHSS3fjOP_kQBZpsnneSQINNE8nXkXNYuAnks4h0',url:'https://docs.google.com/spreadsheets/d/1ZjLzHSS3fjOP_kQBZpsnneSQINNE8nXkXNYuAnks4h0/edit',tab:'People',range:'People!A1:C2',header:['first_name','last_name','email'],rows:1,verified:true,readbackRows:2,readbackCells:6,note:'Readback exactly matches the one-record CSV. Only Konstantina Diola was included; 23 other people were excluded for lack of IP/trademark practice evidence. The email is the firm-wide shared address, not a personal email.'},
 generatedAt:new Date().toISOString(),
 records,
};
fs.mkdirSync('deliverables',{recursive:true});
fs.writeFileSync('deliverables/chambers_ip_people.json',JSON.stringify(out,null,2)+'\n');
const quote=s=>'"'+String(s).replace(/"/g,'""')+'"';
fs.writeFileSync('deliverables/chambers_ip_people.csv',['first_name,last_name,email',...out.map(r=>[r.first_name,r.last_name,r.email].map(quote).join(','))].join('\r\n')+'\r\n');
fs.writeFileSync('deliverables/chambers_ip_qa.json',JSON.stringify(qa,null,2)+'\n');
fs.writeFileSync('chambers/sheet-input.json',JSON.stringify([['first_name','last_name','email'],...out.map(r=>[r.first_name,r.last_name,r.email])]));
console.log(JSON.stringify({...qa,excluded:undefined,records},null,2));
console.log(out);
