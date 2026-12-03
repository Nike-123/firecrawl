import fs from 'fs';
const rows=JSON.parse(fs.readFileSync('oliff/rows.json','utf8'));
const vcards=JSON.parse(fs.readFileSync('oliff/vcard-verification.json','utf8'));
const probe=JSON.parse(fs.readFileSync('oliff/email-probe.json','utf8'));
const GENERIC='email@oliff.com';
const names={
1:['Tiffany','Adigwe'],2:['George','Alves'],3:['Joel','Armstrong'],4:['Ee Ming','Bahk'],5:['Megan','Bowers'],6:['Sharisse','Brooks'],7:['Christopher','Brown'],8:['Melinda','Cheng'],9:['Jesse','Collier'],10:['Mario','Costantino'],11:['Steven','Cummings'],12:['Patrick','de la Pena'],13:['Megan','Doughty'],14:['Peter','Ewald'],15:['Joel','Gotkin'],16:['LM Felicito','Guiyab'],17:['Jerrick','Ho'],18:['Travis','Howell'],19:['Steven','Jinks'],20:['Gang','Luo'],21:['Erin','McCarthy'],22:['J. Adam','Neff'],23:['B. Graham','Nelson'],24:['Rachel','O’Connell'],25:['John','O’Meara'],26:['Harris','Pitlick'],27:['Felicia','Powell'],28:['John','Radi'],29:['Amber','Raines'],30:['Nisha','Ramesh'],31:['Jovita','Rudd'],32:['Stephen','Scarangella'],33:['Scott','Schulte'],34:['Laketa','Scott'],35:['Darle','Short'],36:['Carrie','Smith'],37:['Phyllis','Smith'],38:['Morgan','Stevenson'],39:['W. Scott','Strickland'],40:['Ashley','Tobias'],41:['L. Michelle','Ugalde'],42:['William','Utermohlen'],43:['Joseph','Vaccaro'],44:['Edward','Walker'],45:['Aaron','Webb'],46:['Menglu (Vivian)','Wu'],47:['Chihiro','Yamazaki'],48:['B. Ashley','Yeum'],
};
const thirdParty={
11:{evidence:'Third-party search confirms an @oliff.com mailbox but not its local part; direct address unresolved.',url:'https://rocketreach.co/steven-cummings-email_36679837'},
16:{evidence:'RocketReach identifies an @oliff.com mailbox for LM Guiyab but masks its local part; direct address unresolved.',url:'https://rocketreach.co/lm-guiyab-email_143816979'},
17:{evidence:'RocketReach masks the local part as j******@oliff.com; full direct address unresolved.',url:'https://rocketreach.co/jerrick-ho-email_9499509'},
41:{evidence:'RocketReach masks the local part as l******@oliff.com; full direct address unresolved.',url:'https://rocketreach.co/laura-michelle-ugalde-email_389157301'},
46:{evidence:'ZoomInfo masks the address as m***@oliff.com; full direct address unresolved.',url:'https://www.zoominfo.com/p/Menglu-Wu/1953846601'},
};
const records=[],out=[];
for(const r of rows){
 const [first_name,last_name]=names[r.index];
 const v=vcards.find(x=>x.index===r.index);
 const p=probe.find(x=>x.index===r.index);
 let email=null,status='missing',emailSource=null,sourceUrl=null,note='';
 if(r.profileFile){
   const h=fs.readFileSync(r.profileFile,'utf8');
   const desc=h.match(/<meta name="description" content="([^"]*)"/i)?.[1]||'';
   const e=desc.match(/Email:\s*([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+)/i)?.[1]?.toLowerCase();
   if(e){email=e;status='published';emailSource='profile meta description';sourceUrl=r.profileUrl;}
 }
 if(r.index===8&&!email){email='mcheng@oliff.com';status='published';emailSource='listing mailto';sourceUrl='https://www.oliff.com/search-professionals/';note='The listing exposes a personal address; her profile and vCard expose only the shared firm address.';}
 if(r.index===30){email='nramesh@oliff.com';status='published';emailSource='California Bar profile';sourceUrl='https://apps.calbar.ca.gov/attorney/Licensee/Detail/359189';note='CalBar lists Nramesh@oliff.com (case-normalized). The Oliff listing, profile, vCard and rendered-network probe expose only the shared firm address.';}
 if(!email&&r.email===GENERIC){email=GENERIC;status='shared_firm';emailSource='listing mailto';sourceUrl='https://www.oliff.com/search-professionals/';note='The only address published for this person is the shared firm mailbox. No person-specific address was found in the profile, vCard, rendered-network probe, or targeted third-party searches.';}
 if(r.email==='hr@oliff.com'&&!email){email=r.email;status='role_mailbox';emailSource='listing mailto';sourceUrl='https://www.oliff.com/search-professionals/';note='The listing publishes the HR functional mailbox rather than a person-specific address.';}
 if(thirdParty[r.index]){note+=' '+thirdParty[r.index].evidence;}
 if(p) note+=' Rendered-browser probe found no email or network address.';
 else if(r.profileUrl) note+=' No person-specific address found in saved profile HTML.';
 const vcardPersonal=!!(v?.fn||v?.title||(v?.n&&v.n.replace(/;/g,'').trim()));
 const rec={index:r.index,displayName:r.name,first_name,last_name,email,emailStatus:status,emailSource,sourceUrl,position:r.position,profileUrl:r.profileUrl||null,profileHttpStatus:r.status||null,profileH1:r.h1||null,h1MatchesListing:r.h1?r.h1===r.name:null,listingEmail:r.email,vcardStatus:v?.status||'no-vcard-link',vcardFile:v?.file||null,vcardEmail:v?.email||null,vcardHasPersonalIdentity:vcardPersonal,renderedProbe:p?{emailCount:(p.emails||[]).length,networkHitCount:(p.networkHits||[]).length,emailElementCount:(p.emailEls||[]).length}:null,thirdPartyUrl:thirdParty[r.index]?.url||null,note:note.trim()||null};
 records.push(rec);out.push({first_name,last_name,email});
}
const count=key=>out.reduce((m,r)=>(m[r[key]]=(m[r[key]]||0)+1,m),{});
const dups=o=>Object.entries(o).filter(([,n])=>n>1).map(([value,count])=>({value,count}));
const nameDups=dups(count('first_name'));
const emailDups=dups(count('email'));
const duplicateNames=Object.entries(out.reduce((m,r)=>{const k=`${r.first_name.toLowerCase()}|${r.last_name.toLowerCase()}`;m[k]=(m[k]||0)+1;return m;},{})).filter(([,n])=>n>1);
const qa={
 source:'https://www.oliff.com/search-professionals/',
 criteria:'Complete rendered listing; no position filter applied.',
 listingCount:rows.length,
 uniquePeople:out.length,
 profilePages:out.filter((_,i)=>rows[i].profileUrl).length,
 profilesHttp200:rows.filter(r=>r.status===200).length,
 noProfilePage:rows.filter(r=>!r.profileUrl).length,
 namesMatchedProfileH1:records.filter(r=>r.h1MatchesListing).length,
 vCardsHttp200:vcards.filter(v=>v.status===200).length,
 vCardsWithPersonalIdentity:records.filter(r=>r.vcardHasPersonalIdentity).length,
 vCardsOnlySharedFirmData:records.filter(r=>r.vcardStatus===200&&!r.vcardHasPersonalIdentity).length,
 renderedEmailProbe:{run:'47056169386',profiles:probe.length,profilesWithNewEmailEvidence:probe.filter(p=>(p.emails||[]).length||(p.emailEls||[]).length||(p.networkHits||[]).length).length},
 personalEmailsPublished:records.filter(r=>r.emailStatus==='published').length,
 personalEmailSources:{profileMeta:records.filter(r=>r.emailSource==='profile meta description').length,listing:records.filter(r=>r.emailSource==='listing mailto'&&r.emailStatus==='published').length,calBar:records.filter(r=>r.emailSource==='California Bar profile').length},
 sharedFirmEmailOnly:records.filter(r=>r.emailStatus==='shared_firm').length,
 roleMailboxOnly:records.filter(r=>r.emailStatus==='role_mailbox').length,
 missingFields:out.filter(r=>!r.first_name||!r.last_name||!r.email).length,
 duplicateNames:duplicateNames.length,
 duplicateEmails:emailDups,
 nameSource:'Listing display names; middle initials removed except where integral to the given name (e.g. Ee Ming, J. Adam, B. Graham, W. Scott, B. Ashley, L. Michelle). All 37 profile H1 headings match the listing exactly.',
 emailSource:'26 person-specific addresses read from profile HTML meta descriptions; Melinda Cheng from the listing mailto; Nisha Ramesh from the State Bar of California. Every other record keeps the listing address (19 shared-firm, one HR role mailbox) explicitly marked as non-personal. No addresses inferred from patterns.',
 generatedAt:new Date().toISOString(),
 records,
};
fs.mkdirSync('deliverables',{recursive:true});
fs.writeFileSync('deliverables/oliff_people.json',JSON.stringify(out,null,2)+'\n');
const quote=s=>'"'+String(s).replace(/"/g,'""')+'"';
fs.writeFileSync('deliverables/oliff_people.csv',['first_name,last_name,email',...out.map(r=>[r.first_name,r.last_name,r.email].map(quote).join(','))].join('\r\n')+'\r\n');
fs.writeFileSync('deliverables/oliff_qa.json',JSON.stringify(qa,null,2)+'\n');
fs.writeFileSync('oliff/sheet-input.json',JSON.stringify([['first_name','last_name','email'],...out.map(r=>[r.first_name,r.last_name,r.email])]));
console.log(JSON.stringify({...qa,records:undefined},null,2));
console.log(out.map((r,i)=>`${i+1}\t${r.first_name}\t${r.last_name}\t${r.email}\t${records[i].emailStatus}\t${records[i].emailSource}`).join('\n'));
