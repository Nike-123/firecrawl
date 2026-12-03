import fs from 'node:fs';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const puppeteer = require(process.env.PUPPETEER_PATH || '/tmp/browser/node_modules/puppeteer');
fs.mkdirSync('harrity/profiles', { recursive: true });
const browser = await puppeteer.launch({ headless:true, args:['--no-sandbox','--disable-setuid-sandbox','--disable-dev-shm-usage','--disable-blink-features=AutomationControlled','--ignore-certificate-errors'] });
const page=await browser.newPage();
await page.setUserAgent('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36');
await page.setExtraHTTPHeaders({'Accept-Language':'en-US,en;q=0.9'});
await page.evaluateOnNewDocument(()=>{Object.defineProperty(navigator,'webdriver',{get:()=>false});});
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
async function goto(url){
 for(let attempt=1;attempt<=5;attempt++){
  try{const res=await page.goto(url,{waitUntil:'networkidle2',timeout:120000});if((res?.status()||0)<500)return res;}catch(e){console.log('retry',attempt,url,e.message);}
  await sleep(Math.min(30000,2000*2**(attempt-1)));
 }
 return null;
}
function cleanEmails(html){
 return [...new Set([...html.matchAll(/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/g)].map(m=>m[0].toLowerCase()))].filter(e=>!e.endsWith('.png')&&!e.endsWith('.jpg')&&!e.endsWith('.webp')&&!e.endsWith('.jpeg')&&!e.endsWith('.svg'));
}
const source='https://harrityllp.com/team/';
const res=await goto(source); await sleep(4000);
for(let i=0;i<10;i++){await page.evaluate(()=>window.scrollBy(0,document.body.scrollHeight));await sleep(600);}
fs.writeFileSync('harrity/team.html',await page.content());
const people=await page.evaluate(()=>{
 const clean=s=>s?.replace(/\s+/g,' ').trim()||null;
 const out=[]; const seen=new Set();
 for(const card of document.querySelectorAll('.team-card')){
  const a=card.querySelector('a.team-link')||card.querySelector('a[href]');
  const heading=card.querySelector('h3')||a?.querySelector('h1,h2,h3,h4,h5');
  const rawHref=a?.getAttribute('href');
  if(!rawHref)continue;
  const href=new URL(rawHref,location.href).href.split('#')[0].split('?')[0];
  if(!/\/team\/[^/]+\/?$/.test(href)||seen.has(href))continue;
  const name=clean(heading?.textContent)||clean(card.getAttribute('data-name'));
  if(!name||name.length>80)continue;
  const lines=(card.innerText||'').split('\n').map(clean).filter(Boolean);
  const position=clean(card.querySelector('.role')?.textContent)||lines.find(x=>x!==name&&x.length<90&&!/view profile/i.test(x))||null;
  const img=card.querySelector('img');
  seen.add(href);
  out.push({index:out.length+1,name,position,profileUrl:href,slug:href.match(/\/team\/([^/]+)/)?.[1]||null,image:img?.currentSrc||img?.src||null});
 }
 return out;
});
fs.writeFileSync('harrity/listing.json',JSON.stringify(people,null,2)+'\n');
console.log('listing',people.length,'sourceStatus',res?.status()||0);
console.log(people.map(p=>`${p.index}\t${p.name}\t${p.position}\t${p.profileUrl}`).join('\n'));
if(people.length<120) throw new Error('Unexpectedly small Harrity listing: '+people.length);
const rows=[];
for(const p of people){
 const res=await goto(p.profileUrl); await sleep(650);
 const status=res?.status()||0;
 const html=await page.content();
 const file=`harrity/profiles/${String(p.index).padStart(3,'0')}-${p.slug}.html`;
 fs.writeFileSync(file,html);
 const data=await page.evaluate(()=>{
  const clean=s=>s?.replace(/\s+/g,' ').trim()||null;
  const emails=[...new Set([...document.querySelectorAll('a[href^="mailto:"]')].map(a=>a.href.replace(/^mailto:/i,'').split('?')[0].toLowerCase()))];
  const main=document.querySelector('main')||document.querySelector('article')||document.body;
  return {title:document.title,h1:[...document.querySelectorAll('h1')].map(x=>clean(x.textContent)).filter(Boolean),emails,profileText:main?.innerText||document.body.innerText,bodyText:document.body.innerText,schema:[...document.querySelectorAll('script[type="application/ld+json"]')].map(s=>s.textContent)};
 });
 const rawEmails=cleanEmails(html);
 const vcardLinks=[...new Set([...html.matchAll(/href="([^"]+\.vcf(?:\?[^"]*)?)"/gi)].map(m=>m[1]))];
 const row={...p,status,profileFile:file,...data,rawEmails,vcardLinks};
 rows.push(row);
 console.log('profile',p.index,p.name,'status='+status,'emails='+JSON.stringify(data.emails),'raw='+JSON.stringify(rawEmails));
 fs.writeFileSync('harrity/rows.json',JSON.stringify(rows,null,2)+'\n');
}
const ipTerms=/intellectual property|\bIP\b|trademark|trade mark|patent|copyright|design right|industrial design|brand protection|domain name|IPR|passing off|trade secret|geographical indication/i;
fs.writeFileSync('harrity/summary.json',JSON.stringify({source,listingCount:people.length,profilesFetched:rows.filter(r=>r.status===200).length,rowsWithPublishedEmails:rows.filter(r=>r.emails.length||r.rawEmails.length).length,rowsWithVCards:rows.filter(r=>r.vcardLinks.length).length,ipCandidates:rows.filter(r=>ipTerms.test(r.profileText)).map(r=>({index:r.index,name:r.name,position:r.position,matches:[...new Set((r.profileText.match(new RegExp(ipTerms.source,'gi'))||[]).map(x=>x.toLowerCase()))]})),generatedAt:new Date().toISOString()},null,2)+'\n');
await browser.close();
