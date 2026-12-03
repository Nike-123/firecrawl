import fs from 'node:fs';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const puppeteer = require(process.env.PUPPETEER_PATH || '/tmp/browser/node_modules/puppeteer');
fs.mkdirSync('oliff/profiles', { recursive: true });
const browser = await puppeteer.launch({ headless: true, args: ['--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage', '--disable-blink-features=AutomationControlled', '--ignore-certificate-errors'] });
const page = await browser.newPage();
await page.setUserAgent('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36');
await page.setExtraHTTPHeaders({ 'Accept-Language': 'en-US,en;q=0.9' });
await page.evaluateOnNewDocument(() => { Object.defineProperty(navigator, 'webdriver', { get: () => false }); });
const sleep = ms => new Promise(r => setTimeout(r, ms));
async function goto(url) {
  for (let attempt=1; attempt<=5; attempt++) {
    try { const res=await page.goto(url, { waitUntil: 'networkidle2', timeout: 120000 }); if ((res?.status()||0) < 500) return res; } catch(e) { console.log('retry',attempt,url,e.message); }
    await sleep(Math.min(30000, 2000*2**(attempt-1)));
  }
  return null;
}
await goto('https://www.oliff.com/search-professionals/');
await sleep(5000);
fs.writeFileSync('oliff/search-professionals.html', await page.content());
const people = await page.evaluate(() => {
  const results = [...document.querySelectorAll('.search-result')];
  return results.map((el, index) => {
    const a = el.querySelector('.name a');
    const nameEl = el.querySelector('.name');
    const emailEl = el.querySelector('.email a[href^="mailto:"]');
    const img = el.querySelector('.professional-thumbnail');
    const bg = img ? getComputedStyle(img).backgroundImage : null;
    return {
      index: index + 1,
      name: nameEl?.textContent?.trim().replace(/\s+/g,' '),
      position: el.querySelector('.position')?.textContent?.trim().replace(/\s+/g,' '),
      email: emailEl?.getAttribute('href')?.replace(/^mailto:/i,'').trim().toLowerCase(),
      profileUrl: a?.href || null,
      slug: a?.href?.match(/\/professional\/([^/]+)/)?.[1] || null,
      image: bg && bg !== 'none' ? bg.match(/url\("([^"]+)"/)?.[1] : null,
    };
  });
});
fs.writeFileSync('oliff/listing.json', JSON.stringify(people, null, 2) + '\n');
console.log('listing people', people.length);
if (people.length !== 48) throw new Error(`Expected 48 Oliff people, got ${people.length}`);
const rows = [];
for (const p of people) {
  if (!p.profileUrl) { rows.push({ ...p, status: 'no-profile-link' }); console.log('profile',p.index,p.name,'no profile'); continue; }
  const res = await goto(p.profileUrl);
  await sleep(1500);
  const status = res?.status() || 0;
  const html = await page.content();
  const file = `oliff/profiles/${String(p.index).padStart(2,'0')}-${p.slug}.html`;
  fs.writeFileSync(file, html);
  const data = await page.evaluate(() => {
    const clean = s => s?.replace(/\s+/g,' ').trim() || null;
    const mailto = [...document.querySelectorAll('a[href^="mailto:"]')].map(a=>a.href.replace(/^mailto:/i,'').split('?')[0].toLowerCase());
    return {
      title: document.title,
      h1: clean(document.querySelector('h1')?.textContent),
      name: clean(document.querySelector('.professional-name, .name, h1')?.textContent),
      position: clean(document.querySelector('h2')?.textContent),
      emails: [...new Set(mailto)],
      vcards: [...new Set([...document.querySelectorAll('a[href$=".vcf"]')].map(a=>a.href))],
      phones: [...document.querySelectorAll('a[href^="tel:"]')].map(a=>a.textContent.trim()),
      profileText: document.querySelector('main')?.innerText || document.body.innerText,
      biography: document.querySelector('#biography')?.innerText || null,
      schema: [...document.querySelectorAll('script[type="application/ld+json"]')].map(s=>s.textContent),
    };
  });
  const row = { ...p, status, profileFile: file, ...data };
  rows.push(row);
  console.log('profile',p.index,p.name,'status='+status,'emails='+JSON.stringify(data.emails),'vcards='+data.vcards.length,'h1='+data.h1);
}
fs.writeFileSync('oliff/rows.json', JSON.stringify(rows, null, 2) + '\n');
fs.writeFileSync('oliff/summary.json', JSON.stringify({ source: 'https://www.oliff.com/search-professionals/', listingCount: people.length, withProfiles: people.filter(p=>p.profileUrl).length, profilesFetched: rows.filter(r=>r.status===200).length, profileEmails: rows.filter(r=>r.emails?.length).length, generatedAt: new Date().toISOString() }, null, 2) + '\n');
await browser.close();
