import fs from 'node:fs';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const puppeteer = require(process.env.PUPPETEER_PATH || '/tmp/browser/node_modules/puppeteer');
const out='mbhb'; fs.mkdirSync(`${out}/pages`,{recursive:true}); fs.mkdirSync(`${out}/profiles`,{recursive:true});
const browser=await puppeteer.launch({headless:true,args:['--no-sandbox','--disable-setuid-sandbox','--disable-dev-shm-usage']});
const page=await browser.newPage(); await page.setViewport({width:1440,height:1200});
await page.setUserAgent('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36');
const start='https://www.mbhb.com/people/'; const queue=[start], visited=new Set(), entries=new Map();
while(queue.length && visited.size<60){
 const url=queue.shift(); if(visited.has(url)) continue; visited.add(url);
 const response=await page.goto(url,{waitUntil:'domcontentloaded',timeout:120000}); await new Promise(r=>setTimeout(r,2500));
 const html=await page.content(); fs.writeFileSync(`${out}/pages/page-${String(visited.size).padStart(2,'0')}.html`,html);
 const data=await page.evaluate(()=>{
   const clean=s=>(s||'').replace(/\s+/g,' ').trim(); const cards=[];
   for(const mail of document.querySelectorAll('a[href^="mailto:"]')){
     let el=mail; for(let i=0;i<7&&el;i++,el=el.parentElement){
       const profile=[...el.querySelectorAll('a[href*="/people/"]')].find(a=>/^https?:\/\/www\.mbhb\.com\/people\/[a-z0-9-]+\/?$/i.test(a.href)&&clean(a.innerText));
       if(profile){const name=clean(profile.innerText); const email=mail.getAttribute('href').replace(/^mailto:/i,'').split('?')[0].trim().toLowerCase();
         if(email.includes('@'))cards.push({displayName:name,email,profileUrl:profile.href.replace(/\/$/,'')}); break;}
     }
   }
   return {cards,links:[...document.querySelectorAll('a[href]')].map(a=>a.href).filter(h=>/^https:\/\/www\.mbhb\.com\/people\//.test(h)),body:document.body?.innerText||'',title:document.title};
 });
 console.log(`PAGE ${url} status=${response?.status()} cards=${data.cards.length} title=${data.title}`);
 for(const p of data.cards) entries.set(p.profileUrl,p);
 const nexts=[...new Set(data.links.filter(h=>!/^https:\/\/www\.mbhb\.com\/people\/[a-z0-9-]+\/?$/i.test(h)))];
 for(const n of nexts) if(!visited.has(n)&&!queue.includes(n)) queue.push(n);
 // Only follow explicit pagination links, not unrelated people profiles.
 const pagination=await page.evaluate(()=>[...document.querySelectorAll('a[href]')].filter(a=>/next|older|[›»→]|\b2\b/i.test((a.innerText||'')+' '+a.className+' '+a.getAttribute('rel'))).map(a=>a.href));
 for(const n of pagination) if(n.startsWith(start)&&!visited.has(n)&&!queue.includes(n)) queue.push(n);
}
const people=[...entries.values()]; console.log(`DIRECTORY unique=${people.length} pages=${visited.size}`);
const profiles=[];
for(let i=0;i<people.length;i++){
 const p=people[i]; let profile={...p,status:0,practices:[],services:[],body:''};
 try{const r=await page.goto(p.profileUrl,{waitUntil:'domcontentloaded',timeout:90000}); await new Promise(x=>setTimeout(x,600)); profile.status=r?.status()||0;
 const info=await page.evaluate(()=>{const text=(document.body?.innerText||''); const headings=[...document.querySelectorAll('h1')].map(x=>x.innerText.trim()); const services=[...document.querySelectorAll('a[href*="/services/"]')].map(a=>a.innerText.trim()).filter(Boolean); const emails=[...document.querySelectorAll('a[href^="mailto:"]')].map(a=>a.getAttribute('href').replace(/^mailto:/i,'').split('?')[0].trim().toLowerCase()); return {h1:headings[0]||'',services:[...new Set(services)],emails:[...new Set(emails)],body:text.slice(0,18000),html:document.documentElement.outerHTML};});
 profile.h1=info.h1; profile.services=info.services; profile.emails=info.emails; profile.emailVerified=info.emails.includes(p.email); profile.body=info.body;
 const slug=p.profileUrl.split('/').filter(Boolean).pop(); fs.writeFileSync(`${out}/profiles/${String(i+1).padStart(3,'0')}-${slug}.html`,info.html);
 }catch(e){profile.error=e.message;}
 profiles.push(profile); console.log(`PROFILE ${i+1}/${people.length} ${p.displayName} ${profile.status} services=${profile.services.join('|')}`);
}
fs.writeFileSync(`${out}/people.json`,JSON.stringify(profiles,null,2)+'\n');
fs.writeFileSync(`${out}/summary.json`,JSON.stringify({source:start,directoryPages:visited.size,uniquePeople:profiles.length,uniqueEmails:new Set(people.map(x=>x.email)).size,profilesFetched:profiles.filter(x=>x.status===200).length,emailsVerified:profiles.filter(x=>x.emailVerified).length,generatedAt:new Date().toISOString()},null,2)+'\n');
await browser.close();
