import fs from 'node:fs';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const puppeteer = require(process.env.PUPPETEER_PATH || '/tmp/browser/node_modules/puppeteer');
const browser = await puppeteer.launch({ headless: true, args: ['--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage', '--disable-blink-features=AutomationControlled', '--ignore-certificate-errors'] });
const page = await browser.newPage();
await page.setUserAgent('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36');
await page.setExtraHTTPHeaders({ 'Accept-Language': 'en-US,en;q=0.9' });
await page.evaluateOnNewDocument(() => { Object.defineProperty(navigator, 'webdriver', { get: () => false }); });
const errors=[];
for (const url of ['https://www.oliff.com/search-professionals/', 'https://www.oliff.com/search-professionals']) {
  try {
    const resp=await page.goto(url,{waitUntil:'networkidle2',timeout:120000});
    errors.push({url,status:resp?.status()});
    if(await page.$('a[href*="/professional/"]')) break;
  } catch(e) { errors.push({url,error:e.message}); }
}
await new Promise(r=>setTimeout(r,5000));
const html=await page.content(); fs.writeFileSync('oliff/listing.html',html);
const info=await page.evaluate(()=>({
  title:document.title,
  links:[...document.querySelectorAll('a[href*="/professional/"]')].map(a=>({href:a.href,text:a.innerText.trim(),html:a.outerHTML.slice(0,500)})),
  mailtos:[...document.querySelectorAll('a[href^="mailto:"]')].map(a=>({href:a.href,text:a.innerText.trim(),html:a.outerHTML.slice(0,300)})),
  cfemails:[...document.querySelectorAll('[data-cfemail]')].map(x=>({cf:x.dataset.cfemail,text:x.textContent,html:x.outerHTML.slice(0,300)})),
  body:document.body.innerText.slice(0,30000),
}));
fs.writeFileSync('oliff/listing-inspect.json',JSON.stringify(info,null,2));
console.log('errors',JSON.stringify(errors),'title',info.title,'links',info.links.length,'mailtos',info.mailtos.length,'cfemails',info.cfemails.length);
console.log(info.links.slice(0,10)); console.log(info.mailtos.slice(0,10)); console.log(info.cfemails.slice(0,10));
await browser.close();
