import fs from 'node:fs';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const puppeteer = require(process.env.PUPPETEER_PATH || '/tmp/browser/node_modules/puppeteer');
fs.mkdirSync('wnlaw/profiles',{recursive:true});
const browser=await puppeteer.launch({headless:true,args:['--no-sandbox','--disable-setuid-sandbox','--disable-dev-shm-usage','--disable-blink-features=AutomationControlled','--ignore-certificate-errors']});
const page=await browser.newPage();
await page.setUserAgent('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36');
await page.setExtraHTTPHeaders({'Accept-Language':'en-US,en;q=0.9'});
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
const base='https://www.wnlaw.com/professionals/';
await page.goto(base,{waitUntil:'networkidle2',timeout:120000});
await sleep(2000);
const html=await page.content();
fs.writeFileSync('wnlaw/listing.html',html);
const allHrefs=await page.evaluate(()=>[...document.querySelectorAll('a')].map(a=>a.href).slice(0,40));
console.log('ANCHOR_SAMPLE',JSON.stringify(allHrefs));
console.log('ANCHOR_COUNT',await page.evaluate(()=>document.querySelectorAll('a').length));
const listing=await page.evaluate(()=>{
  const out=[];
  for(const a of document.querySelectorAll('a[href*="/professional/"]')){
    const href=a.href;
    const m=href.match(/\/professional\/([^/]+)\/?$/);
    if(!m)continue;
    const name=(a.getAttribute('title')||a.closest('.bio-card')?.querySelector('.bio-name')?.textContent||a.textContent||'').replace(/\s+/g,' ').trim();
    if(!name)continue;
    if(out.some(x=>x.profileUrl===href))continue;
    out.push({name,profileUrl:href,slug:m[1]});
  }
  return out;
});
console.log('LISTING',listing.length);
const rows=[];
for(let i=0;i<listing.length;i++){
  const item=listing[i];
  let status=0;
  for(let attempt=1;attempt<=4;attempt++){
    try{const res=await page.goto(item.profileUrl,{waitUntil:'domcontentloaded',timeout:60000});status=res?.status()||0;if(status===200)break;}catch(e){console.log('retry',attempt,item.name,e.message);}
    await sleep(2000*attempt);
  }
  await sleep(700);
  let ph='';try{ph=await page.content();}catch(e){}
  const file=`wnlaw/profiles/${String(i+1).padStart(3,'0')}-${item.slug}.html`;
  fs.writeFileSync(file,ph);
  const data=await page.evaluate(()=>{
    const txt=document.body?.innerText||'';
    const mail=[...document.querySelectorAll('a[href^="mailto:"]')].map(a=>a.href.replace(/^mailto:/i,'').split('?')[0].toLowerCase());
    const h1=[...document.querySelectorAll('h1')].map(x=>x.textContent.trim()).filter(Boolean);
    const services=[...document.querySelectorAll('a[href*="/services/"]')].map(a=>a.textContent.replace(/\s+/g,' ').trim()).filter(Boolean);
    const vcard=[...document.querySelectorAll('a[href*="vcard"]')].map(a=>a.href);
    return {title:document.title,h1,mail,services,vcard,text:txt};
  }).catch(()=>({title:'',h1:[],mail:[],services:[],vcard:[],text:''}));
  const row={index:i+1,...item,status,file,title:data.title,h1:data.h1,emails:[...new Set(data.mail)],services:[...new Set(data.services)],vcardLinks:data.vcard,profileText:data.text.slice(0,16000)};
  rows.push(row);
  console.log('PROFILE',i+1,item.name,status,JSON.stringify(row.emails),JSON.stringify(row.services));
  fs.writeFileSync('wnlaw/rows.json',JSON.stringify(rows,null,2)+'\n');
}
fs.writeFileSync('wnlaw/listing.json',JSON.stringify(listing,null,2)+'\n');
await browser.close();
console.log('DONE',rows.length);
