import fs from 'node:fs';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const puppeteer = require(process.env.PUPPETEER_PATH || '/tmp/browser/node_modules/puppeteer');
fs.mkdirSync('harrity/recovery',{recursive:true});
const browser=await puppeteer.launch({headless:true,args:['--no-sandbox','--disable-setuid-sandbox','--disable-dev-shm-usage','--disable-blink-features=AutomationControlled','--ignore-certificate-errors']});
const page=await browser.newPage();
await page.setUserAgent('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36');
await page.setExtraHTTPHeaders({'Accept-Language':'en-US,en;q=0.9'});
await page.evaluateOnNewDocument(()=>{Object.defineProperty(navigator,'webdriver',{get:()=>false});});
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
const cleanEmails=html=>[...new Set([...html.matchAll(/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/g)].map(m=>m[0].toLowerCase()))].filter(e=>!e.endsWith('.png')&&!e.endsWith('.jpg')&&!e.endsWith('.webp')&&!e.endsWith('.jpeg')&&!e.endsWith('.svg'));
const targets=process.env.SKIP_SITE_TARGETS==='1'?[]:[
 'https://harrityllp.com/',
 'https://harrityllp.com/contact-us/',
 'https://harrityllp.com/sitemap.xml',
 'https://harrityllp.com/wp-sitemap.xml',
 'https://harrityllp.com/page-sitemap.xml',
 'https://harrityllp.com/team-sitemap.xml',
 'https://harrityllp.com/robots.txt',
 'https://harrityllp.com/wp-json/wp/v2/team?per_page=100&page=1',
 'https://harrityllp.com/wp-json/wp/v2/types',
 'https://harrityllp.com/wp-json/wp/v2/search?search=harrityllp.com&per_page=100',
 'https://harrityllp.com/wp-content/uploads/2024/01/H4C-DGHH-Sponsor-Info.pdf',
 'https://harrityllp.com/diversity/',
 'https://harrityllp.com/harrity4charity/',
 'https://harrityllp.com/patent300/',
 'https://harrityllp.com/news/',
 'https://harrityllp.com/commitment-to-progress/',
 'https://harrityllp.com/tag/minorities-in-ip/',
 'https://harrityllp.com/cryptography-and-security-ranks-as-the-10-technology-area-in-the-2019-patent-300-report/'
];
const results=[];
for(let i=0;i<targets.length;i++){
 const url=targets[i];
 for(let attempt=1;attempt<=4;attempt++){
  try{const res=await page.goto(url,{waitUntil:'networkidle2',timeout:120000});if((res?.status()||0)<500)break;}catch(e){console.log('retry',attempt,url,e.message);}
  await sleep(2000*attempt);
 }
 await sleep(1200);
 let html='';try{html=await page.content();}catch(e){}
 const status=await page.evaluate(()=>performance.getEntriesByType('navigation')[0]?.responseStatus||0).catch(()=>0);
 const file=`harrity/recovery/${String(i+1).padStart(2,'0')}-${url.replace(/^https?:\/\//,'').replace(/[^a-z0-9]+/gi,'-').replace(/^-|-$/g,'').slice(0,80)}.html`;
 fs.writeFileSync(file,html);
 const text=await page.evaluate(()=>document.body?.innerText||document.documentElement?.innerText||'').catch(()=> '');
 const data=await page.evaluate(()=>({title:document.title,h1:[...document.querySelectorAll('h1')].map(x=>x.textContent.trim()),mailto:[...document.querySelectorAll('a[href^="mailto:"]')].map(a=>a.href.replace(/^mailto:/i,'').split('?')[0].toLowerCase()),links:[...document.querySelectorAll('a[href]')].map(a=>a.href)})).catch(()=>({title:'',h1:[],mailto:[],links:[]}));
 const rawEmails=cleanEmails(html);
 const row={index:i+1,url,status:status||null,file,title:data.title,h1:data.h1,emails:data.mailto,rawEmails,pdf:url.endsWith('.pdf'),sameDomainLinks:[...new Set((data.links||[]).filter(u=>u.startsWith('https://harrityllp.com')))],textExcerpt:text.slice(0,12000)};
 results.push(row);
 console.log('recovery',i+1,url,'status',row.status,'emails',JSON.stringify([...new Set([...row.emails,...row.rawEmails])]));
 fs.writeFileSync('harrity/recovery-index.json',JSON.stringify(results,null,2)+'\n');
}
const archiveRows=JSON.parse(fs.readFileSync(new URL('../../harrity/rows.json',import.meta.url),'utf8'));
if(process.env.ARCHIVE_LIMIT)archiveRows.splice(Number(process.env.ARCHIVE_LIMIT));
const archiveTargets=archiveRows.map(r=>`https://web.archive.org/web/20250701000000id_/${r.profileUrl}`);
const archiveResults=[];
for(let i=0;i<archiveTargets.length;i++){
 const url=archiveTargets[i];const r=archiveRows[i];
 for(let attempt=1;attempt<=4;attempt++){
  try{const res=await page.goto(url,{waitUntil:'domcontentloaded',timeout:90000});const s=res?.status()||0;if(s<500)break;}catch(e){console.log('archive retry',attempt,r.name,e.message);}
  await sleep(2000*attempt);
 }
 await sleep(600);
 let html='';try{html=await page.content();}catch(e){}
 const archiveUrl=page.url();
 const status=await page.evaluate(()=>performance.getEntriesByType('navigation')[0]?.responseStatus||0).catch(()=>0);
 const file=`harrity/recovery/archive-${String(r.index).padStart(3,'0')}-${r.slug}.html`;
 fs.writeFileSync(file,html);
 const text=await page.evaluate(()=>document.body?.innerText||'').catch(()=> '');
 const emails=[...new Set([...html.matchAll(/mailto:([^"'?#\s>]+)/gi)].map(m=>m[1].toLowerCase()))];
 const rawEmails=cleanEmails(html);
 const row={index:r.index,name:r.name,profileUrl:r.profileUrl,archiveUrl,status:status||null,httpStatus:status||null,file,emails,rawEmails,textExcerpt:text.slice(0,12000)};
 archiveResults.push(row);
 console.log('archive',r.index,r.name,'status',row.status,'emails',JSON.stringify([...new Set([...emails,...rawEmails])]));
 if(i%10===0)fs.writeFileSync('harrity/archive-emails.json',JSON.stringify(archiveResults,null,2)+'\n');
}
fs.writeFileSync('harrity/archive-emails.json',JSON.stringify(archiveResults,null,2)+'\n');
await browser.close();
