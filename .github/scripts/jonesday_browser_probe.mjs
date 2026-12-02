import fs from 'node:fs';
import { createRequire } from 'node:module';

const outDir = 'probe/browser';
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
const summaries = [];
const requests = [];
page.on('request', request => {
  try {
    const url = request.url();
    if (!url.includes('/coveo/') || !url.includes('search')) return;
    requests.push({ id: String(requests.length + 1).padStart(3, '0'), url, method: request.method(), headers: request.headers(), postData: request.postData() });
    fs.writeFileSync(`${outDir}/requests.json`, JSON.stringify(requests, null, 2));
  } catch (e) {
    fs.appendFileSync(`${outDir}/errors.log`, `request ${request.url()}: ${e.message}\n`);
  }
});
page.on('response', async (response) => {
  try {
    const url = response.url();
    if (!url.includes('/coveo/') || !url.includes('search')) return;
    const text = await response.text();
    const id = String(++seq).padStart(3, '0');
    fs.writeFileSync(`${outDir}/${id}.json`, text);
    let summary = { id, status: response.status(), url };
    try {
      const j = JSON.parse(text);
      summary = { ...summary, totalCount: j.totalCount, totalCountFiltered: j.totalCountFiltered,
        results: (j.results || []).map(r => ({ title: r.title, raw: { email: r.raw?.resultz95xemail, name: r.raw?.z95xname, permanentid: r.raw?.permanentid, language: r.raw?.syslanguage, latest: r.raw?.z95xlatestversion, uri: r.raw?.sysuri }, isRecommendation: r.isRecommendation, isTopResult: r.isTopResult })),
        facets: j.facets?.map(f => ({ field: f.field, values: f.values?.filter(v => v.state === 'selected' || /Intellectual Property/.test(v.value)).map(v => ({ value: v.value, state: v.state, numberOfResults: v.numberOfResults })) })) };
    } catch { summary.parseError = true; }
    summaries.push(summary);
    fs.writeFileSync(`${outDir}/summary.json`, JSON.stringify(summaries, null, 2));
  } catch (e) {
    fs.appendFileSync(`${outDir}/errors.log`, `${response.url()}: ${e.message}\n`);
  }
});
page.on('console', msg => fs.appendFileSync(`${outDir}/console.log`, `${msg.type()}: ${msg.text()}\n`));
const url = 'https://www.jonesday.com/en/lawyers#sort=%40fieldz95xlevelsort%20ascending&f:@facetz95xpractice=[Intellectual%20Property]';
await page.goto(url, { waitUntil: 'networkidle2', timeout: 120000 });
await new Promise(r => setTimeout(r, 15000));
const text = await page.evaluate(() => document.body.innerText);
fs.writeFileSync(`${outDir}/page.txt`, text);
fs.writeFileSync(`${outDir}/page.html`, await page.content());
const cards = await page.evaluate(() => [...document.querySelectorAll('.CoveoResult')].map(el => ({ text: el.innerText, html: el.innerHTML.slice(0, 1000) })));
fs.writeFileSync(`${outDir}/cards.json`, JSON.stringify(cards, null, 2));
fs.writeFileSync(`${outDir}/meta.json`, JSON.stringify({ url: page.url(), title: await page.title(), cards: cards.length, bodySnippet: text.slice(0, 3000) }, null, 2));
await browser.close();
