import fs from 'node:fs';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const puppeteer = require(process.env.PUPPETEER_PATH || '/tmp/browser/node_modules/puppeteer');
const rows = JSON.parse(fs.readFileSync('oliff/rows.json','utf8'));
const targets = rows.filter(r => r.profileUrl && !(fs.readFileSync(r.profileFile,'utf8').match(/[A-Za-z0-9._%+-]+@oliff\.com/i)));
console.log('targets', targets.map(t=>t.index+':'+t.name).join(', '));
const browser = await puppeteer.launch({ headless: true, args: ['--no-sandbox','--disable-setuid-sandbox','--disable-dev-shm-usage','--ignore-certificate-errors','--disable-blink-features=AutomationControlled'] });
const page = await browser.newPage();
await page.setUserAgent('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36');
await page.evaluateOnNewDocument(()=>{Object.defineProperty(navigator,'webdriver',{get:()=>false});});
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
const out=[];
for(const r of targets){
  const hits=[];
  const onResponse=async res=>{
    try{
      const ct=res.headers()['content-type']||'';
      if(!/json|text|javascript|html/.test(ct)) return;
      const text=await res.text();
      if(/@oliff\.com/i.test(text) && !/EMAIL;PREF;INTERNET:email@oliff\.com/i.test(text)) hits.push({url:res.url(),status:res.status(),matches:[...new Set([...text.matchAll(/[A-Za-z0-9._%+-]+@oliff\.com/gi)].map(m=>m[0].toLowerCase()))]});
    }catch{}
  };
  page.on('response',onResponse);
  await page.goto(r.profileUrl,{waitUntil:'networkidle2',timeout:120000});
  await sleep(7000);
  await page.evaluate(()=>window.scrollTo(0,document.body.scrollHeight));
  await sleep(3000);
  const data=await page.evaluate(()=>({
    metaDesc:document.querySelector('meta[name="description"]')?.content||null,
    ogDesc:document.querySelector('meta[property="og:description"]')?.content||null,
    emails:[...new Set([...document.documentElement.innerHTML.matchAll(/[A-Za-z0-9._%+-]+@oliff\.com/gi)].map(m=>m[0].toLowerCase()))],
    emailEls:[...document.querySelectorAll('.email, [class*="email"], a[href^="mailto:"]')].map(e=>({text:e.textContent,html:e.outerHTML.slice(0,500)})),
    body:document.body.innerText.slice(0,1500),
  }));
  page.off('response',onResponse);
  const rec={index:r.index,name:r.name,profileUrl:r.profileUrl,...data,networkHits:hits};
  console.log('probe',JSON.stringify({index:r.index,name:r.name,metaDesc:data.metaDesc,emails:data.emails,emailEls:data.emailEls,networkHits:hits}));
  out.push(rec);
  fs.writeFileSync(`oliff/profiles/${String(r.index).padStart(2,'0')}-${r.slug}-probe.json`,JSON.stringify(rec,null,2));
}
fs.writeFileSync('oliff/email-probe.json',JSON.stringify(out,null,2)+'\n');
await browser.close();
