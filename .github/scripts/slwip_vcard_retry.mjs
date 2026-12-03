import fs from 'node:fs';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const puppeteer = require(process.env.PUPPETEER_PATH || '/tmp/browser/node_modules/puppeteer');
const rows = JSON.parse(fs.readFileSync('slwip/rows.json', 'utf8'));
const targets = [18, 19, 20, 21];
const browser = await puppeteer.launch({ headless: true, args: ['--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage'] });
const page = await browser.newPage();
await page.setUserAgent('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36');
const sleep = ms => new Promise(r => setTimeout(r, ms));
const out = [];
for (const i of targets) {
  const r = rows.find(x => x.index === i);
  await page.goto(r.profileUrl, { waitUntil: 'domcontentloaded', timeout: 90000 });
  await sleep(5000);
  const url = r.vcards[0];
  let result;
  for (let attempt = 1; attempt <= 8; attempt++) {
    const f = await page.evaluate(async url => { const res = await fetch(url, { credentials: 'include' }); return { status: res.status, text: await res.text(), contentType: res.headers.get('content-type') }; }, url);
    if (f.status === 200 && /BEGIN:VCARD/i.test(f.text)) {
      const file = `slwip/vcards/${String(r.index).padStart(3, '0')}-${r.slug}.txt`;
      fs.writeFileSync(file, f.text);
      result = { index: r.index, status: 200, url, file, fn: f.text.match(/^FN[^:]*:(.*)$/mi)?.[1]?.trim(), n: f.text.match(/^N[^:]*:(.*)$/mi)?.[1]?.trim(), email: f.text.match(/^(?:item\d+\.)?EMAIL[^:]*:(.*)$/mi)?.[1]?.trim().toLowerCase(), title: f.text.match(/^TITLE[^:]*:(.*)$/mi)?.[1]?.trim(), bytes: f.text.length };
      break;
    }
    result = { index: r.index, status: f.status, url, attempt, snippet: f.text.slice(0, 100) };
    await sleep(Math.min(60000, 4000 * 2 ** (attempt - 1)));
  }
  console.log('retry', JSON.stringify(result));
  out.push(result);
}
fs.writeFileSync('slwip/vcard-retry.json', JSON.stringify(out, null, 2) + '\n');
await browser.close();
