import fs from 'node:fs';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const puppeteer = require(process.env.PUPPETEER_PATH || '/tmp/browser/node_modules/puppeteer');
fs.mkdirSync('oblon/profiles', { recursive: true });
const browser = await puppeteer.launch({ headless: true, args: ['--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage', '--disable-blink-features=AutomationControlled'] });
const page = await browser.newPage();
await page.setViewport({ width: 1440, height: 1200 });
await page.setUserAgent('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36');
const sleep = ms => new Promise(r => setTimeout(r, ms));
const clean = s => (s || '').replace(/\s+/g, ' ').trim();
await page.goto('https://www.oblon.com/our-people', { waitUntil: 'domcontentloaded', timeout: 120000 });
await sleep(8000);
fs.writeFileSync('oblon/people.html', await page.content());
fs.writeFileSync('oblon/people.txt', await page.evaluate(() => document.body?.innerText || ''));
const people = await page.evaluate(() => {
  const clean = s => (s || '').replace(/\s+/g, ' ').trim();
  const out = [], seen = new Set();
  for (const mail of document.querySelectorAll('a[href^="mailto:"]')) {
    let box = mail.parentElement, profile = null;
    for (let depth = 0; box && depth < 8; depth++, box = box.parentElement) {
      const a = [...box.querySelectorAll('a[href*="format=xml"]')].find(a => clean(a.textContent).length > 2);
      if (a) { profile = a; break; }
    }
    if (!profile) continue;
    const profileUrl = profile.href.replace(/&amp;/g, '&');
    const id = new URL(profileUrl).searchParams.get('A');
    if (!id || seen.has(id)) continue;
    seen.add(id);
    const card = box || mail.parentElement;
    out.push({ displayName: clean(profile.textContent), profileUrl, attorneyId: id, email: mail.getAttribute('href').replace(/^mailto:/i, '').split('?')[0].trim().toLowerCase(), cardText: clean(card?.innerText), cardLines: (card?.innerText || '').split('\n').map(clean).filter(Boolean) });
  }
  return out;
});
console.log('listing people', people.length);
if (people.length < 40) throw new Error(`Only found ${people.length} people; expected around 55`);
const verified = [];
for (let i = 0; i < people.length; i++) {
  const p = people[i];
  let result;
  for (let attempt = 1; attempt <= 4; attempt++) {
    try {
      const resp = await page.goto(p.profileUrl, { waitUntil: 'domcontentloaded', timeout: 90000 });
      await sleep(700);
      const title = await page.title();
      if (resp?.status() === 200 && !/just a moment|attention required/i.test(title)) {
        const html = await page.content();
        const file = `oblon/profiles/${String(i + 1).padStart(2, '0')}-${p.attorneyId}.html`;
        fs.writeFileSync(file, html);
        const data = await page.evaluate(() => {
          const clean = s => (s || '').replace(/\s+/g, ' ').trim();
          const text = document.body?.innerText || '';
          return {
            h1: clean(document.querySelector('h1')?.innerText),
            title: document.title,
            emails: [...new Set([...document.querySelectorAll('a[href^="mailto:"]')].map(a => a.getAttribute('href').replace(/^mailto:/i, '').split('?')[0].trim().toLowerCase()))],
            body: text.slice(0, 5000),
            vcards: [...document.querySelectorAll('a[href]')].filter(a => /vcard|\.vcf/i.test(a.href + a.textContent)).map(a => a.href),
            ld: [...document.querySelectorAll('script[type="application/ld+json"]')].map(s => s.textContent),
          };
        });
        let ld = [];
        for (const s of data.ld) { try { const j = JSON.parse(s); for (const x of Array.isArray(j) ? j : [j]) if (x.givenName || x.familyName || x.name) ld.push({ name: x.name, givenName: x.givenName, familyName: x.familyName, email: x.email, jobTitle: x.jobTitle }); } catch {} }
        result = { ...p, index: i + 1, status: 200, profileH1: data.h1, profileTitleTag: data.title, profileEmails: data.emails, profileContainsEmail: data.emails.includes(p.email), profileFile: file, ld, vcards: data.vcards, body: data.body };
        break;
      }
      result = { ...p, index: i + 1, status: resp?.status() || 0, title, attempt };
    } catch (e) { result = { ...p, index: i + 1, status: 0, error: e.message, attempt }; }
    await sleep(Math.min(20000, 1500 * 2 ** (attempt - 1)));
  }
  console.log(`profile ${i + 1}/${people.length} ${p.displayName} status=${result.status} emails=${(result.profileEmails || []).join('|')} h1=${JSON.stringify(result.profileH1)}`);
  verified.push(result);
}
fs.writeFileSync('oblon/rows.json', JSON.stringify(verified, null, 2) + '\n');
fs.writeFileSync('oblon/summary.json', JSON.stringify({ source: 'https://www.oblon.com/our-people', listingCount: people.length, uniqueIds: new Set(people.map(p => p.attorneyId)).size, uniqueEmails: new Set(people.map(p => p.email)).size, profilesFetched: verified.filter(p => p.status === 200).length, profileEmailsMatched: verified.filter(p => p.profileContainsEmail).length, generatedAt: new Date().toISOString() }, null, 2) + '\n');
await browser.close();
