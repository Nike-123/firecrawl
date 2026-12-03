import fs from 'node:fs';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const puppeteer = require(process.env.PUPPETEER_PATH || '/tmp/browser/node_modules/puppeteer');
fs.mkdirSync('dority-manning/profiles', { recursive: true });
const browser = await puppeteer.launch({ headless: true, args: ['--no-sandbox','--disable-setuid-sandbox','--disable-dev-shm-usage','--disable-blink-features=AutomationControlled','--ignore-certificate-errors'] });
const page = await browser.newPage();
await page.setUserAgent('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36');
await page.setExtraHTTPHeaders({ 'Accept-Language': 'en-US,en;q=0.9' });
await page.evaluateOnNewDocument(() => { Object.defineProperty(navigator, 'webdriver', { get: () => false }); });
const sleep = ms => new Promise(r => setTimeout(r, ms));
async function goto(url) {
  for (let attempt=1; attempt<=5; attempt++) {
    try { const res=await page.goto(url, { waitUntil:'networkidle2', timeout:120000 }); if ((res?.status()||0)<500) return res; } catch(e) { console.log('retry',attempt,url,e.message); }
    await sleep(Math.min(30000,2000*2**(attempt-1)));
  }
  return null;
}
const source='https://www.dority-manning.com/our-team/';
await goto(source);
await sleep(5000);
for(let i=0;i<12;i++){ await page.evaluate(()=>window.scrollBy(0,document.body.scrollHeight)); await sleep(1000); }
await page.evaluate(()=>window.scrollTo(0,0));
await sleep(1000);
fs.writeFileSync('dority-manning/our-team.html', await page.content());
const people = await page.evaluate(() => {
  const clean=s=>s?.replace(/\s+/g,' ').trim()||null;
  const mailtos=[...document.querySelectorAll('a[href^="mailto:"]')];
  const seen=new Set();
  const out=[];
  for(const a of mailtos){
    const email=a.getAttribute('href').replace(/^mailto:/i,'').split('?')[0].trim().toLowerCase();
    if(!email || seen.has(email)) continue;
    let card=a;
    for(let i=0;i<8 && card.parentElement;i++){
      card=card.parentElement;
      const profile=[...card.querySelectorAll('a[href*="/our-team/"]')].find(x=>/\/our-team\/[^/]+\/?$/.test(x.pathname));
      if(profile && card.querySelector('img')) break;
    }
    const profile=[...card.querySelectorAll('a[href*="/our-team/"]')].find(x=>/\/our-team\/[^/]+\/?$/.test(x.pathname));
    const heading=card.querySelector('h1,h2,h3,h4,h5,strong,b');
    const img=card.querySelector('img');
    let name=clean(heading?.textContent);
    if(!name && profile) name=clean(profile.textContent);
    if(!name) name=clean(a.closest('div')?.textContent)?.replace(email,'').trim();
    const lines=(card.innerText||'').split('\n').map(clean).filter(Boolean);
    const nameIdx=lines.findIndex(x=>x===name);
    const role=lines.slice(nameIdx>=0?nameIdx+1:0).find(x=>x!==name && !x.toLowerCase().includes(email) && !/^view|^read|^email/i.test(x)) || null;
    const href=profile?.href||null;
    seen.add(email);
    out.push({index:out.length+1,name,position:role,email,profileUrl:href,slug:href?.match(/\/our-team\/([^/]+)/)?.[1]||null,image:img?.currentSrc||img?.src||null,cardText:lines.join(' | ')});
  }
  return out;
});
fs.writeFileSync('dority-manning/listing.json',JSON.stringify(people,null,2)+'\n');
console.log('listing',people.length);
console.log(people.map(p=>`${p.index}\t${p.name}\t${p.position}\t${p.email}\t${p.profileUrl}`).join('\n'));
if(people.length<80 || people.length>100) throw new Error(`Unexpected Dority & Manning count ${people.length}`);
const rows=[];
for(const p of people){
  if(!p.profileUrl){ rows.push({...p,status:'no-profile-link'}); continue; }
  const res=await goto(p.profileUrl);
  await sleep(1200);
  const status=res?.status()||0;
  const html=await page.content();
  const file=`dority-manning/profiles/${String(p.index).padStart(2,'0')}-${p.slug}.html`;
  fs.writeFileSync(file,html);
  const data=await page.evaluate(()=>{
    const clean=s=>s?.replace(/\s+/g,' ').trim()||null;
    const mailto=[...document.querySelectorAll('a[href^="mailto:"]')].map(a=>a.href.replace(/^mailto:/i,'').split('?')[0].toLowerCase());
    const vcards=[...new Set([...document.querySelectorAll('a[href$=".vcf"]')].map(a=>a.href))];
    return {title:document.title,h1:clean(document.querySelector('h1')?.textContent),emails:[...new Set(mailto)],vcards,profileText:document.querySelector('main')?.innerText||document.body.innerText,schema:[...document.querySelectorAll('script[type="application/ld+json"]')].map(s=>s.textContent)};
  });
  rows.push({...p,status,profileFile:file,...data});
  console.log('profile',p.index,p.name,'status='+status,'emails='+JSON.stringify(data.emails),'vcards='+data.vcards.length,'h1='+data.h1);
}
fs.writeFileSync('dority-manning/rows.json',JSON.stringify(rows,null,2)+'\n');
fs.writeFileSync('dority-manning/summary.json',JSON.stringify({source,listingCount:people.length,profileCount:people.filter(p=>p.profileUrl).length,profilesFetched:rows.filter(r=>r.status===200).length,profileEmailMatches:rows.filter(r=>r.emails?.includes(r.email)).length,generatedAt:new Date().toISOString()},null,2)+'\n');
await browser.close();
