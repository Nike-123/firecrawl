import fs from 'node:fs';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const puppeteer = require(process.env.PUPPETEER_PATH || '/tmp/browser/node_modules/puppeteer');
const shard=Number(process.env.SHARD_INDEX||0);
const count=Number(process.env.SHARD_COUNT||1);
fs.mkdirSync('harrity/recovery',{recursive:true});
const wanted=new Set(JSON.parse(fs.readFileSync(new URL('../../harrity/archive-retry-indexes.json',import.meta.url),'utf8')));
const all=JSON.parse(fs.readFileSync(new URL('../../harrity/rows.json',import.meta.url),'utf8')).filter(r=>wanted.has(r.index)).filter((_,i)=>i%count===shard);
const browser=await puppeteer.launch({headless:true,args:['--no-sandbox','--disable-setuid-sandbox','--disable-dev-shm-usage','--disable-blink-features=AutomationControlled','--ignore-certificate-errors']});
const page=await browser.newPage();
await page.setUserAgent('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36');
await page.setExtraHTTPHeaders({'Accept-Language':'en-US,en;q=0.9'});
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
const cleanEmails=html=>[...new Set([...html.matchAll(/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/g)].map(m=>m[0].toLowerCase()))].filter(e=>!e.endsWith('.png')&&!e.endsWith('.jpg')&&!e.endsWith('.webp')&&!e.endsWith('.jpeg')&&!e.endsWith('.svg'));
const results=[];
for(let i=0;i<all.length;i++){
 const r=all[i];
 const url=`https://web.archive.org/web/20250701000000id_/${r.profileUrl}`;
 let status=0;
 for(let attempt=1;attempt<=5;attempt++){
  try{const res=await page.goto(url,{waitUntil:'domcontentloaded',timeout:60000});status=res?.status()||0;if(status===200)break;}catch(e){console.log('retry',attempt,r.name,e.message);}
  await sleep(5000*attempt);
 }
 await sleep(2000);
 let html='';try{html=await page.content();}catch(e){}
 const archiveUrl=page.url();
 const file=`harrity/recovery/archive-${String(r.index).padStart(3,'0')}-${r.slug}.html`;
 fs.writeFileSync(file,html);
 const text=await page.evaluate(()=>document.body?.innerText||'').catch(()=> '');
 const emails=[...new Set([...html.matchAll(/mailto:([^"'?#\s>]+)/gi)].map(m=>m[1].toLowerCase()))];
 const rawEmails=cleanEmails(html);
 const row={index:r.index,name:r.name,profileUrl:r.profileUrl,archiveUrl,status:status||null,httpStatus:status||null,file,emails,rawEmails,textExcerpt:text.slice(0,12000)};
 results.push(row);
 console.log('retry-archive',shard,r.index,r.name,'status',row.status,'emails',JSON.stringify([...new Set([...emails,...rawEmails])]));
 fs.writeFileSync(`harrity/archive-retry-${shard}.json`,JSON.stringify(results,null,2)+'\n');
}
await browser.close();
