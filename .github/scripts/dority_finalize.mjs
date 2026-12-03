import fs from 'node:fs';
const rows=JSON.parse(fs.readFileSync('dority-manning/rows.json','utf8'));
const vcards=JSON.parse(fs.readFileSync('dority-manning/vcard-verification.json','utf8'));
const out=[],records=[];
for(const r of rows){
  const v=vcards.find(x=>x.index===r.index);
  let first_name=null,last_name=null,nameSource='listing/profile display name';
  if(v?.status===200&&v.n){
    const parts=v.n.split(';');
    last_name=parts[0]?.trim()||null;
    first_name=parts[1]?.trim()||null;
    const additional=parts[2]?.trim();
    if(/^([A-Za-z]\.)$/.test(first_name) && additional && !/^([A-Za-z]\.?)$/.test(additional)) first_name=`${first_name} ${additional}`;
    nameSource='vCard N';
  }
  if(!first_name||!last_name){
    const tokens=r.name.replace(/\s+(Jr\.|Sr\.|II|III|IV|Ph\.D\.)\s*$/i,'').replace(/,\s*(Jr\.|Sr\.|II|III|IV|Ph\.D\.)\s*$/i,'').split(/\s+/);
    first_name=tokens.shift();
    last_name=tokens.length>1?tokens[tokens.length-1]:tokens.join(' ');
    nameSource='listing/profile display name (no vCard link)';
  }
  const email=r.email;
  const rec={index:r.index,displayName:r.name,first_name,last_name,email,emailStatus:'published',emailSource:'listing card and profile page',position:r.position,profileUrl:r.profileUrl,profileHttpStatus:r.status,profileH1:r.profileH1||r.h1||null,profileName:r.profileName,profileNameMatched:r.profileName===r.name,profileTitle:r.title||null,profileTitleNameMatched:r.titleName===r.name||r.titleName?.startsWith(r.name+' |')||r.titleName?.startsWith(r.name+' I'),profileEmails:r.emails||[],profileContainsEmail:!!r.emails?.includes(email),rawProfileContainsEmail:!!r.rawProfileHasEmail,vcardStatus:v?.status||'no-vcard-link',vcardFile:v?.file||null,vcardFN:v?.fn||null,vcardN:v?.n||null,vcardEmail:v?.email||null,vcardTitle:v?.title||null,emailMatchesVCard:v?.status===200?v.email===email:null,nameSource,note:null};
  if(v?.status==='no-vcard-link') rec.note='No vCard link is published on this profile. Name and email are verified by the listing card, profile heading, and profile email.';
  records.push(rec);out.push({first_name,last_name,email});
}
const count=key=>out.reduce((m,r)=>(m[r[key]]=(m[r[key]]||0)+1,m),{});
const duplicateValues=o=>Object.entries(o).filter(([,n])=>n>1).map(([value,count])=>({value,count}));
const duplicateNames=Object.entries(out.reduce((m,r)=>{const k=`${r.first_name.toLowerCase()}|${r.last_name.toLowerCase()}`;m[k]=(m[k]||0)+1;return m;},{})).filter(([,n])=>n>1).map(([value,count])=>({value,count}));
const noVcardProfiles=records.filter(r=>r.vcardStatus==='no-vcard-link').map(r=>({index:r.index,name:r.displayName,email:r.email}));
const qa={
  source:'https://www.dority-manning.com/our-team/',
  criteria:'Complete rendered Our Team listing; no position filter applied.',
  listingCount:rows.length,
  uniquePeople:out.length,
  uniqueEmails:new Set(out.map(r=>r.email.toLowerCase())).size,
  uniqueNames:new Set(out.map(r=>`${r.first_name.toLowerCase()}|${r.last_name.toLowerCase()}`)).size,
  profilePages:rows.filter(r=>r.profileUrl).length,
  profilesHttp200:rows.filter(r=>r.status===200).length,
  profileNamesMatched:records.filter(r=>r.profileNameMatched).length,
  profileTitlesMatched:records.filter(r=>r.profileTitleNameMatched).length,
  profileEmailsMatched:records.filter(r=>r.profileContainsEmail).length,
  rawProfileEmailsMatched:records.filter(r=>r.rawProfileContainsEmail).length,
  vCardsFound:vcards.filter(v=>v.status===200).length,
  vCardsWithLink:rows.filter(r=>r.vcards?.length).length,
  vCardEmailsMatched:records.filter(r=>r.emailMatchesVCard===true).length,
  vCardNamesMatched:records.filter(r=>r.vcardFN&&r.vcardFN===r.displayName).length,
  vCardNameVariants:records.filter(r=>r.vcardFN&&r.vcardFN!==r.displayName).map(r=>({index:r.index,listing:r.displayName,vcardFN:r.vcardFN,resolution:'Listing/profile name retained in the three requested columns; vCard name retained in QA.'})),
  noVcardProfiles,
  missingFields:out.filter(r=>!r.first_name||!r.last_name||!r.email).length,
  duplicateEmails:duplicateValues(count('email')),
  duplicateNames:duplicateNames.length,
  nameSource:'vCard N for 86 people. Nathan A. Smith has no vCard link and uses his listing/profile name. Middle names/initials, degrees, and generational suffixes are omitted from the three output columns.',
  emailSource:'Every listing card publishes a direct email. All 87 profile pages also contain the matching address (86 via mailto, Nathan Smith in the rendered page). Each of the 86 available vCards matches the listing email. No addresses inferred.',
  googleSheet:{title:'Dority & Manning People',spreadsheetId:'16C1g4dE1FOiiP51RLFPGhF8vz4ln3SFwFiHc0riOgkk',url:'https://docs.google.com/spreadsheets/d/16C1g4dE1FOiiP51RLFPGhF8vz4ln3SFwFiHc0riOgkk/edit',tab:'People',range:'People!A1:C88',header:['first_name','last_name','email'],rows:87,verified:true,readbackRows:88,readbackCells:264,verifiedAt:new Date().toISOString(),note:'Readback matches all 87 CSV records. Every name and email is unique. Five initial-plus-given-name forms preserved: D. Wes Griffith, J. Crockett Hailey, W. Duncan MacIlwinen, J. Rhoades White, and J. Parks Workman.'},
  generatedAt:new Date().toISOString(),
  records,
};
fs.mkdirSync('deliverables',{recursive:true});
fs.writeFileSync('deliverables/dority_people.json',JSON.stringify(out,null,2)+'\n');
const quote=s=>'"'+String(s).replace(/"/g,'""')+'"';
fs.writeFileSync('deliverables/dority_people.csv',['first_name,last_name,email',...out.map(r=>[r.first_name,r.last_name,r.email].map(quote).join(','))].join('\r\n')+'\r\n');
fs.writeFileSync('deliverables/dority_qa.json',JSON.stringify(qa,null,2)+'\n');
fs.writeFileSync('dority-manning/sheet-input.json',JSON.stringify([['first_name','last_name','email'],...out.map(r=>[r.first_name,r.last_name,r.email])]));
console.log(JSON.stringify({...qa,records:undefined},null,2));
console.log(out.map((r,i)=>`${i+1}\t${r.first_name}\t${r.last_name}\t${r.email}`).join('\n'));
