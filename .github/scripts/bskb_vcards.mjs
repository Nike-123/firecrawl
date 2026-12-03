import fs from 'node:fs';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const puppeteer = require(process.env.PUPPETEER_PATH || '/tmp/browser/node_modules/puppeteer');
const rows = JSON.parse(fs.readFileSync('bskb/rows.json', 'utf8'));
fs.mkdirSync('bskb/vcards', { recursive: true });
const browser = await puppeteer.launch({ headless: true, args: ['--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage'] });
const page = await browser.newPage();
await page.setUserAgent('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36');
await page.goto('https://www.bskb.com/professionals', { waitUntil: 'domcontentloaded', timeout: 120000 });
const sleep = ms => new Promise(r => setTimeout(r, ms));
const out = [];
for (const r of rows) {
  let url = r.vcards?.[0];
  if (!url) {
    const h = fs.readFileSync(r.profileFile, 'utf8');
    url = h.match(/<a[^>]+href="([^"]*\.vcf[^"]*)"/i)?.[1]?.replace(/&amp;/g, '&');
  }
  if (!url) { out.push({ index: r.index, status: 'no-vcard-link' }); console.log('vcard', r.index, 'no link'); continue; }
  let result;
  for (let attempt = 1; attempt <= 5; attempt++) {
    try {
      const f = await page.evaluate(async url => { const res = await fetch(url, { credentials: 'include' }); return { status: res.status, text: await res.text(), contentType: res.headers.get('content-type') }; }, url);
      if (f.status === 200 && /BEGIN:VCARD/i.test(f.text)) {
        const file = `bskb/vcards/${String(r.index).padStart(2, '0')}-${r.profileUrl.split('/').filter(Boolean).pop()}.txt`;
        fs.writeFileSync(file, f.text);
        result = { index: r.index, status: 200, url, file, fn: f.text.match(/^FN[^:]*:(.*)$/mi)?.[1]?.trim(), n: f.text.match(/^N[^:]*:(.*)$/mi)?.[1]?.trim(), email: f.text.match(/^EMAIL[^:]*:(.*)$/mi)?.[1]?.trim().toLowerCase(), title: f.text.match(/^TITLE[^:]*:(.*)$/mi)?.[1]?.trim(), bytes: f.text.length };
        break;
      }
      result = { index: r.index, status: f.status, url, attempt, snippet: f.text.slice(0, 120) };
    } catch (e) { result = { index: r.index, status: 0, url, attempt, error: e.message }; }
    await sleep(Math.min(20000, 1000 * 2 ** (attempt - 1)));
  }
  console.log('vcard', JSON.stringify(result));
  out.push(result);
}
fs.writeFileSync('bskb/vcard-verification.json', JSON.stringify(out, null, 2) + '\n');
await browser.close();
