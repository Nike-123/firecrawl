import fs from 'node:fs';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const puppeteer = require(process.env.PUPPETEER_PATH || '/tmp/browser/node_modules/puppeteer');
const rows = JSON.parse(fs.readFileSync('sughrue/rows.json', 'utf8'));
fs.mkdirSync('sughrue/vcards', { recursive: true });
const browser = await puppeteer.launch({ headless: true, args: ['--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage', '--disable-blink-features=AutomationControlled'] });
const page = await browser.newPage();
await page.setViewport({ width: 1440, height: 1200 });
await page.setUserAgent('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36');
const sleep = ms => new Promise(r => setTimeout(r, ms));
const retries = [];
for (const r of rows.filter(r => r.profileStatus !== 200)) {
  let result;
  for (let attempt = 1; attempt <= 5; attempt++) {
    const resp = await page.goto(r.profileUrl, { waitUntil: 'domcontentloaded', timeout: 90000 });
    await sleep(2500);
    const title = await page.title();
    if (resp?.status() === 200 && !/just a moment/i.test(title)) {
      const html = await page.content();
      const slug = r.profileUrl.split('/').filter(Boolean).pop();
      const file = `sughrue/profiles/${String(r.index).padStart(2, '0')}-${slug}.html`;
      fs.writeFileSync(file, html);
      const data = await page.evaluate(() => ({
        h1: document.querySelector('h1')?.innerText?.trim() || '',
        title: document.title,
        emails: [...new Set([...document.querySelectorAll('a[href^="mailto:"]')].map(a => a.getAttribute('href').replace(/^mailto:/i, '').split('?')[0].trim().toLowerCase()))],
        ld: [...document.querySelectorAll('script[type="application/ld+json"]')].map(s => s.textContent),
      }));
      let ld = [];
      for (const s of data.ld) { try { const j = JSON.parse(s); for (const x of Array.isArray(j) ? j : [j]) if (x.givenName || x.familyName) ld.push({ name: x.name, givenName: x.givenName, familyName: x.familyName, email: x.email, jobTitle: x.jobTitle }); } catch {} }
      result = { index: r.index, status: 200, h1: data.h1, title: data.title, emails: data.emails, ld, profileFile: file };
      break;
    }
    result = { index: r.index, status: resp?.status() || 0, title, attempt };
    await sleep(Math.min(30000, 3000 * 2 ** (attempt - 1)));
  }
  console.log('retry', JSON.stringify(result));
  retries.push(result);
}
const vcards = [];
for (const r of rows) {
  const slug = r.profileUrl.split('/').filter(Boolean).pop();
  const url = `${r.profileUrl}.vcf`;
  let result;
  for (let attempt = 1; attempt <= 5; attempt++) {
    const resp = await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 90000 });
    await sleep(1000);
    const text = await page.evaluate(() => document.body?.innerText || document.documentElement?.innerText || '');
    const status = resp?.status() || 0;
    if (status === 200 && /BEGIN:VCARD/i.test(text)) {
      const file = `sughrue/vcards/${String(r.index).padStart(2, '0')}-${slug}.txt`;
      fs.writeFileSync(file, text);
      result = { index: r.index, status, url, file, fn: text.match(/^FN[^:]*:(.*)$/mi)?.[1]?.trim(), n: text.match(/^N[^:]*:(.*)$/mi)?.[1]?.trim(), email: text.match(/^EMAIL[^:]*:(.*)$/mi)?.[1]?.trim().toLowerCase(), bytes: text.length };
      break;
    }
    result = { index: r.index, status, url, attempt, snippet: text.slice(0, 100) };
    await sleep(Math.min(30000, 2000 * 2 ** (attempt - 1)));
  }
  console.log('vcard', JSON.stringify(result));
  vcards.push(result);
}
fs.writeFileSync('sughrue/retry-profiles.json', JSON.stringify(retries, null, 2) + '\n');
fs.writeFileSync('sughrue/vcard-verification.json', JSON.stringify(vcards, null, 2) + '\n');
await browser.close();
