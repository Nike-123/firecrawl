import fs from 'node:fs';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const puppeteer = require(process.env.PUPPETEER_PATH || '/tmp/browser/node_modules/puppeteer');
const browser = await puppeteer.launch({ headless: true, args: ['--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage', '--disable-blink-features=AutomationControlled'] });
const page = await browser.newPage();
await page.setUserAgent('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36');
await page.evaluateOnNewDocument(() => { Object.defineProperty(navigator, 'webdriver', { get: () => false }); Object.defineProperty(navigator, 'languages', { get: () => ['en-US','en'] }); Object.defineProperty(navigator, 'plugins', { get: () => [1,2,3,4,5] }); });
let last;
for (const url of ['https://www.oliff.com/search-professionals/', 'https://oliff.com/search-professionals/']) {
  for (let attempt=1;attempt<=3;attempt++) {
    try { await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 120000 }); break; }
    catch(e){ last=e; console.log('goto retry',url,attempt,e.message); await new Promise(r=>setTimeout(r,10000)); }
  }
  if(await page.$('a[href*="/professional/"]')) break;
}
await new Promise(r=>setTimeout(r,10000));
const html=await page.content();
fs.writeFileSync('oliff/listing.html',html);
const info=await page.evaluate(()=>({
  title:document.title,
  url:location.href,
  links:[...document.querySelectorAll('a[href*="/professional/"]')].map(a=>({href:a.href,text:a.innerText.trim(),html:a.outerHTML.slice(0,500)})),
  mailtos:[...document.querySelectorAll('a[href^="mailto:"]')].map(a=>({href:a.href,text:a.innerText.trim(),html:a.outerHTML.slice(0,300)})),
  cfemails:[...document.querySelectorAll('[data-cfemail]')].map(x=>({cf:x.dataset.cfemail,text:x.textContent,html:x.outerHTML.slice(0,300)})),
  body:document.body.innerText.slice(0,30000),
}));
fs.writeFileSync('oliff/listing-inspect.json',JSON.stringify(info,null,2));
console.log('last error',last?.message,'title',info.title,'url',info.url,'links',info.links.length,'mailtos',info.mailtos.length,'cfemails',info.cfemails.length);
console.log(info.links.slice(0,10));
console.log(info.mailtos.slice(0,10));
console.log(info.cfemails.slice(0,10));
await browser.close();
