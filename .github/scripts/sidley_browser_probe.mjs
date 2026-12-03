import fs from 'node:fs';
import { createRequire } from 'node:module';

const outDir = 'sidley/browser';
fs.mkdirSync(outDir, { recursive: true });
const require = createRequire(import.meta.url);
const puppeteer = require(process.env.PUPPETEER_PATH || '/tmp/browser/node_modules/puppeteer');
const browser = await puppeteer.launch({
  headless: true,
  args: ['--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage'],
});
const page = await browser.newPage();
await page.setViewport({ width: 1440, height: 1200 });
await page.setUserAgent('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36');
let seq = 0;
const requests = [];
const summaries = [];
function interesting(url) {
  return /coveo|search|people/i.test(url) && !/\.(?:js|css|png|jpe?g|svg|woff2?|gif|ico)(?:\?|$)/i.test(url);
}
page.on('request', request => {
  try {
    const url = request.url();
    if (!interesting(url)) return;
    const rec = { id: String(requests.length + 1).padStart(3, '0'), url, method: request.method(), headers: request.headers(), postData: request.postData() };
    requests.push(rec);
    fs.writeFileSync(`${outDir}/requests.json`, JSON.stringify(requests, null, 2));
  } catch (e) {
    fs.appendFileSync(`${outDir}/errors.log`, `request ${request.url()}: ${e.message}\n`);
  }
});
page.on('response', async response => {
  try {
    const url = response.url();
    if (!interesting(url)) return;
    const text = await response.text();
    const id = String(++seq).padStart(3, '0');
    fs.writeFileSync(`${outDir}/${id}.txt`, text);
    let summary = { id, status: response.status(), url, contentType: response.headers()['content-type'], bytes: text.length };
    try {
      const j = JSON.parse(text);
      summary.json = true;
      summary.totalCount = j.totalCount;
      summary.totalCountFiltered = j.totalCountFiltered;
      summary.resultsCount = j.results?.length;
      summary.resultKeys = j.results?.[0] ? Object.keys(j.results[0]) : [];
      summary.firstResults = (j.results || []).slice(0, 5).map(r => ({ title: r.title, raw: r.raw }));
      fs.writeFileSync(`${outDir}/${id}.json`, JSON.stringify(j, null, 2));
    } catch {}
    summaries.push(summary);
    fs.writeFileSync(`${outDir}/summary.json`, JSON.stringify(summaries, null, 2));
  } catch (e) {
    fs.appendFileSync(`${outDir}/errors.log`, `${response.url()}: ${e.message}\n`);
  }
});
page.on('console', msg => fs.appendFileSync(`${outDir}/console.log`, `${msg.type()}: ${msg.text()}\n`));
const url = 'https://www.sidley.com/en/people?q=intellectual%20property&cq=%40alltemplates%3D%3D(768E5951B28C42C2B2B944EEADE23F38)&numberOfResults=96';
await page.goto(url, { waitUntil: 'networkidle2', timeout: 120000 });
await new Promise(r => setTimeout(r, 15000));
const text = await page.evaluate(() => document.body.innerText);
fs.writeFileSync(`${outDir}/page.txt`, text);
fs.writeFileSync(`${outDir}/page.html`, await page.content());
const cards = await page.evaluate(() => [...document.querySelectorAll('a[href*="/en/people/"]')].map(a => ({
  href: a.href,
  text: a.innerText,
  parentText: a.closest('li,article,div')?.innerText?.slice(0, 1000),
})));
fs.writeFileSync(`${outDir}/cards.json`, JSON.stringify(cards, null, 2));
fs.writeFileSync(`${outDir}/meta.json`, JSON.stringify({
  url: page.url(),
  title: await page.title(),
  cards: cards.length,
  bodySnippet: text.slice(0, 5000),
}, null, 2));
await browser.close();