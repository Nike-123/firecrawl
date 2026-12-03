import fs from 'node:fs';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const puppeteer = require(process.env.PUPPETEER_PATH || '/tmp/browser/node_modules/puppeteer');
fs.mkdirSync('slwip/profiles', { recursive: true });
const browser = await puppeteer.launch({ headless: true, args: ['--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage', '--disable-blink-features=AutomationControlled'] });
const page = await browser.newPage();
await page.setViewport({ width: 1440, height: 1200 });
await page.setUserAgent('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36');
const sleep = ms => new Promise(r => setTimeout(r, ms));
const clean = s => (s || '').replace(/\s+/g, ' ').trim();
const url = 'https://slwip.com/our-people/?_service=patents';
await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 120000 });
await sleep(4000);
// Ask FacetWP to render every result instead of paginating 20 at a time.
const showAll = await page.evaluate(() => {
  const select = document.querySelector('.facetwp-per-page-select');
  if (!select) return null;
  select.value = '-1';
  select.dispatchEvent(new Event('change', { bubbles: true }));
  return { tag: select.tagName, value: select.value, text: select.options[select.selectedIndex]?.textContent };
});
console.log('show all selected', showAll);
await page.waitForFunction(() => document.querySelectorAll('a[href^="mailto:"]').length > 40, { timeout: 60000 }).catch(() => console.log('timed out waiting for all results'));
await sleep(7000);
console.log('facetwp state', await page.evaluate(() => ({ mailtos: document.querySelectorAll('a[href^="mailto:"]').length, pager: window.FWP_JSON?.preload_data?.pager, perPage: document.querySelector('.facetwp-per-page-select')?.value })));
fs.writeFileSync('slwip/people.html', await page.content());
fs.writeFileSync('slwip/people.txt', await page.evaluate(() => document.body?.innerText || ''));
const people = await page.evaluate(() => {
  const clean = s => (s || '').replace(/\s+/g, ' ').trim();
  const out = [], seen = new Set();
  for (const mail of document.querySelectorAll('a[href^="mailto:"]')) {
    let box = mail.parentElement, person = null;
    for (let depth = 0; box && depth < 8; depth++, box = box.parentElement) {
      const a = [...box.querySelectorAll('a[href*="/people/"]')].find(a => /\/people\/[a-z0-9-]+\/?$/i.test(new URL(a.href).pathname) && clean(a.textContent).length > 1);
      if (a) { person = a; break; }
    }
    if (!person) continue;
    const profileUrl = person.href.split('#')[0];
    if (seen.has(profileUrl)) continue;
    seen.add(profileUrl);
    const card = box || mail.parentElement;
    const slug = new URL(profileUrl).pathname.split('/').filter(Boolean).pop();
    out.push({ displayName: clean(person.textContent), profileUrl, slug, email: mail.getAttribute('href').replace(/^mailto:/i, '').split('?')[0].trim().toLowerCase(), cardText: clean(card?.innerText), cardLines: (card?.innerText || '').split('\n').map(clean).filter(Boolean) });
  }
  return out;
});
console.log('listing people', people.length);
if (people.length < 50) throw new Error(`Expected all patents people, only found ${people.length}`);
const verified = [];
for (let i = 0; i < people.length; i++) {
  const p = people[i];
  let result;
  for (let attempt = 1; attempt <= 4; attempt++) {
    try {
      const resp = await page.goto(p.profileUrl, { waitUntil: 'domcontentloaded', timeout: 90000 });
      await sleep(600);
      const title = await page.title();
      if (resp?.status() === 200 && !/just a moment|attention required/i.test(title)) {
        const html = await page.content();
        const file = `slwip/profiles/${String(i + 1).padStart(3, '0')}-${p.slug}.html`;
        fs.writeFileSync(file, html);
        const data = await page.evaluate(() => {
          const clean = s => (s || '').replace(/\s+/g, ' ').trim();
          return {
            h1: clean(document.querySelector('h1')?.innerText),
            title: document.title,
            body: document.body?.innerText || '',
            emails: [...new Set([...document.querySelectorAll('a[href^="mailto:"]')].map(a => a.getAttribute('href').replace(/^mailto:/i, '').split('?')[0].trim().toLowerCase()))],
            vcards: [...document.querySelectorAll('a[href]')].filter(a => /vcard|\.vcf/i.test(a.href + a.textContent)).map(a => a.href),
            ld: [...document.querySelectorAll('script[type="application/ld+json"]')].map(s => s.textContent),
          };
        });
        let ld = [];
        for (const s of data.ld) { try { const j = JSON.parse(s); for (const x of Array.isArray(j) ? j : [j]) if (x.givenName || x.familyName || x.name) ld.push({ name: x.name, givenName: x.givenName, familyName: x.familyName, email: x.email, jobTitle: x.jobTitle }); } catch {} }
        result = { ...p, index: i + 1, status: 200, profileH1: data.h1, profileTitleTag: data.title, profileEmails: data.emails, profileContainsEmail: data.emails.includes(p.email), profileFile: file, ld, vcards: data.vcards, profileBody: data.body };
        break;
      }
      result = { ...p, index: i + 1, status: resp?.status() || 0, title, attempt };
    } catch (e) { result = { ...p, index: i + 1, status: 0, error: e.message, attempt }; }
    await sleep(Math.min(20000, 1500 * 2 ** (attempt - 1)));
  }
  console.log(`profile ${i + 1}/${people.length} ${p.displayName} status=${result.status} emails=${(result.profileEmails || []).join('|')} h1=${JSON.stringify(result.profileH1)}`);
  verified.push(result);
}
fs.writeFileSync('slwip/rows.json', JSON.stringify(verified, null, 2) + '\n');
fs.writeFileSync('slwip/summary.json', JSON.stringify({ source: url, showAll, listingCount: people.length, uniqueProfiles: new Set(people.map(p => p.profileUrl)).size, uniqueEmails: new Set(people.map(p => p.email)).size, profilesFetched: verified.filter(p => p.status === 200).length, profileEmailsMatched: verified.filter(p => p.profileContainsEmail).length, generatedAt: new Date().toISOString() }, null, 2) + '\n');
await browser.close();
