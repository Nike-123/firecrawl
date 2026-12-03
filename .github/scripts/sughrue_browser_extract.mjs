import fs from 'node:fs';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const puppeteer = require(process.env.PUPPETEER_PATH || '/tmp/browser/node_modules/puppeteer');
const out = 'sughrue';
fs.mkdirSync(`${out}/pages`, { recursive: true });
fs.mkdirSync(`${out}/profiles`, { recursive: true });
const browser = await puppeteer.launch({ headless: true, args: ['--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage', '--disable-blink-features=AutomationControlled'] });
const page = await browser.newPage();
await page.setViewport({ width: 1440, height: 1200 });
await page.setUserAgent('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36');
await page.setExtraHTTPHeaders({ 'accept-language': 'en-US,en;q=0.9' });
const urls = [
  'https://www.sughrue.com/people?search%5Bpost_type%5D=person&search%5Bkeyword%5D=intellectual%20property',
  'https://www.sughrue.com/people?search%5Bkeyword%5D=intellectual%20property&search%5Bpost_type%5D=person&from=30',
];
function parseCards() {
  const out = [];
  const seen = new Set();
  const clean = s => (s || '').replace(/\s+/g, ' ').trim();
  for (const mail of document.querySelectorAll('a[href^="mailto:"]')) {
    let container = mail.parentElement;
    let person = null;
    for (let depth = 0; container && depth < 7; depth++, container = container.parentElement) {
      const candidates = [...container.querySelectorAll('a[href]')].filter(a => {
        try {
          const u = new URL(a.href);
          return /(^|\.)sughrue\.com$/.test(u.hostname) && /^\/[a-z0-9-]+\/?$/i.test(u.pathname) && clean(a.textContent).length > 2 && !/^(email|read more|view profile)$/i.test(clean(a.textContent));
        } catch { return false; }
      });
      if (candidates.length) { person = candidates[0]; break; }
    }
    if (!person) continue;
    const url = person.href.replace(/\/$/, '');
    if (seen.has(url)) continue;
    seen.add(url);
    const email = mail.getAttribute('href').replace(/^mailto:/i, '').split('?')[0].trim().toLowerCase();
    const card = container || mail.parentElement;
    const lines = (card?.innerText || '').split('\n').map(clean).filter(Boolean);
    out.push({ displayName: clean(person.textContent), profileUrl: url, email, cardText: clean(card?.innerText), cardLines: lines });
  }
  return out;
}
const raw = [];
for (let i = 0; i < urls.length; i++) {
  const resp = await page.goto(urls[i], { waitUntil: 'domcontentloaded', timeout: 120000 });
  await new Promise(r => setTimeout(r, 8000));
  const title = await page.title();
  const body = await page.evaluate(() => document.body?.innerText || '');
  const html = await page.content();
  fs.writeFileSync(`${out}/pages/page-${i + 1}.html`, html);
  fs.writeFileSync(`${out}/pages/page-${i + 1}.txt`, body);
  console.log(`page=${i + 1} status=${resp?.status()} title=${JSON.stringify(title)} bytes=${html.length} body=${JSON.stringify(body.slice(0, 150))}`);
  const cards = await page.evaluate(parseCards);
  console.log(`page ${i + 1} parsed ${cards.length}`);
  raw.push(...cards.map(c => ({ ...c, sourcePage: i + 1, sourceUrl: urls[i] })));
}
const seen = new Set();
const unique = raw.filter(p => !seen.has(p.profileUrl) && seen.add(p.profileUrl));
const verified = [];
for (let i = 0; i < unique.length; i++) {
  const p = unique[i];
  try {
    const resp = await page.goto(p.profileUrl, { waitUntil: 'domcontentloaded', timeout: 90000 });
    await new Promise(r => setTimeout(r, 900));
    const html = await page.content();
    const slug = p.profileUrl.split('/').filter(Boolean).pop();
    const file = `${out}/profiles/${String(i + 1).padStart(2, '0')}-${slug}.html`;
    fs.writeFileSync(file, html);
    const data = await page.evaluate(() => ({
      h1: document.querySelector('h1')?.innerText?.trim() || '',
      title: document.title,
      emails: [...new Set([...document.querySelectorAll('a[href^="mailto:"]')].map(a => a.getAttribute('href').replace(/^mailto:/i, '').split('?')[0].trim().toLowerCase()))],
      body: (document.body?.innerText || '').slice(0, 3000),
    }));
    verified.push({ index: i + 1, ...p, profileStatus: resp?.status() || 0, profileH1: data.h1, profileTitleTag: data.title, profileEmails: data.emails, profileContainsEmail: data.emails.includes(p.email), profileFile: file });
  } catch (e) {
    verified.push({ index: i + 1, ...p, profileStatus: 0, profileError: e.message, profileEmails: [], profileContainsEmail: false });
  }
  console.log(`profile ${i + 1}/${unique.length} ${p.displayName} status=${verified.at(-1).profileStatus} emails=${verified.at(-1).profileEmails.join('|')}`);
}
fs.writeFileSync(`${out}/rows.json`, JSON.stringify(verified, null, 2) + '\n');
fs.writeFileSync(`${out}/summary.json`, JSON.stringify({
  source: urls[0], reportedTotal: 52, pages: urls.length, rawCount: raw.length,
  uniquePeople: unique.length, uniqueEmails: new Set(unique.map(p => p.email.toLowerCase())).size,
  profilesFetched: verified.filter(p => p.profileStatus === 200).length,
  profileEmailsMatched: verified.filter(p => p.profileContainsEmail).length,
  generatedAt: new Date().toISOString(),
}, null, 2) + '\n');
await browser.close();
