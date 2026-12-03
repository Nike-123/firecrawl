import fs from 'node:fs';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const puppeteer = require(process.env.PUPPETEER_PATH || '/tmp/browser/node_modules/puppeteer');
fs.mkdirSync('bskb/pages', { recursive: true });
fs.mkdirSync('bskb/profiles', { recursive: true });
const browser = await puppeteer.launch({ headless: true, args: ['--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage', '--disable-blink-features=AutomationControlled'] });
const page = await browser.newPage();
await page.setViewport({ width: 1440, height: 1200 });
await page.setUserAgent('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36');
const sleep = ms => new Promise(r => setTimeout(r, ms));
const clean = s => (s || '').replace(/\s+/g, ' ').trim();
const listingUrls = [];
for (let p = 1; p <= 6; p++) listingUrls.push(`https://www.bskb.com/professionals?&pager=${p}`);
const all = [];
for (let i = 0; i < listingUrls.length; i++) {
  const url = listingUrls[i];
  const resp = await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 120000 });
  await sleep(2500);
  const title = await page.title();
  const html = await page.content();
  const body = await page.evaluate(() => document.body?.innerText || '');
  fs.writeFileSync(`bskb/pages/page-${i + 1}.html`, html);
  fs.writeFileSync(`bskb/pages/page-${i + 1}.txt`, body);
  const cards = await page.evaluate(() => {
    const clean = s => (s || '').replace(/\s+/g, ' ').trim();
    return [...document.querySelectorAll('a[href*="/professionals/"]')].filter(a => /\/professionals\/[a-z0-9-]+/i.test(a.href) && !/\/professionals\/?$/.test(new URL(a.href).pathname)).map(a => {
      const card = a.closest('li,article,div') || a.parentElement;
      return { displayName: clean(card?.querySelector('h1,h2,h3,h4,h5')?.innerText || a.innerText), profileUrl: a.href.split('#')[0], cardText: clean(card?.innerText) };
    }).filter((x, i, arr) => x.profileUrl && arr.findIndex(y => y.profileUrl === x.profileUrl) === i);
  });
  console.log(`page ${i + 1} status=${resp?.status()} title=${JSON.stringify(title)} bytes=${html.length} cards=${cards.length}`);
  all.push(...cards.map(c => ({ ...c, sourcePage: i + 1, sourceUrl: url })));
}
const seen = new Set();
const people = all.filter(p => !seen.has(p.profileUrl) && seen.add(p.profileUrl));
console.log('unique listing people', people.length);
if (people.length < 40) throw new Error(`Expected ~48 professionals, only found ${people.length}`);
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
        const slug = new URL(p.profileUrl).pathname.split('/').filter(Boolean).pop();
        const file = `bskb/profiles/${String(i + 1).padStart(2, '0')}-${slug}.html`;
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
        const body = data.body;
        const ipMatches = [...new Set((body.match(/[^\n.]{0,100}(?:intellectual property|patent|trademark|copyright|IP litigation|IP portfolio|IP strategy|IP counseling|post[- ]grant|PTAB|licensing)[^.\n]{0,160}/gi) || []).map(clean))].slice(0, 40);
        result = { ...p, index: i + 1, status: 200, profileH1: data.h1, profileTitleTag: data.title, profileEmails: data.emails, profileFile: file, ld, vcards: data.vcards, profileBody: body, ipMatches };
        break;
      }
      result = { ...p, index: i + 1, status: resp?.status() || 0, title, attempt };
    } catch (e) { result = { ...p, index: i + 1, status: 0, error: e.message, attempt }; }
    await sleep(Math.min(20000, 1500 * 2 ** (attempt - 1)));
  }
  console.log(`profile ${i + 1}/${people.length} ${p.displayName} status=${result.status} emails=${(result.profileEmails || []).join('|')} ipMatches=${result.ipMatches?.length ?? 0}`);
  verified.push(result);
}
fs.writeFileSync('bskb/rows.json', JSON.stringify(verified, null, 2) + '\n');
fs.writeFileSync('bskb/summary.json', JSON.stringify({ source: 'https://www.bskb.com/professionals?&pager=1', pages: 6, rawCount: all.length, uniquePeople: people.length, profilesFetched: verified.filter(p => p.status === 200).length, profilesWithIpEvidence: verified.filter(p => p.ipMatches?.length).length, generatedAt: new Date().toISOString() }, null, 2) + '\n');
await browser.close();
