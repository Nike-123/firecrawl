import fs from 'node:fs/promises';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const puppeteer = require(process.env.PUPPETEER_PATH || '/tmp/browser/node_modules/puppeteer');

const source = 'https://www.troutman.com/our-people/?_bio_practice=intellectual-property';
const expectedTotal = 170; // 24 initially visible + 146 remaining shown by Load More.
const outDir = 'troutman';
await fs.mkdir(`${outDir}/pages`, { recursive: true });

const browser = await puppeteer.launch({
  headless: true,
  args: ['--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage'],
});
const page = await browser.newPage();
await page.setUserAgent('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0 Safari/537.36');
await page.setExtraHTTPHeaders({ 'accept-language': 'en-US,en;q=0.9' });
await page.setViewport({ width: 1440, height: 1200 });

function decode(s) {
  return s.replace(/<[^>]*>/g, '').replace(/&nbsp;/g, ' ').replace(/&#0?39;|&apos;/g, "'")
    .replace(/&quot;/g, '"').replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>')
    .replace(/&#(\d+);/g, (_, n) => String.fromCodePoint(+n))
    .replace(/&#x([0-9a-f]+);/gi, (_, n) => String.fromCodePoint(parseInt(n, 16)))
    .replace(/\s+/g, ' ').trim();
}
function parsePeople(html, sourceUrl) {
  const out = [];
  const seen = new Set();
  const re = /<a\b[^>]*href=["']([^"']+)["'][^>]*>([\s\S]*?)<\/a>/gi;
  for (const m of html.matchAll(re)) {
    let href = m[1].replace(/&amp;/g, '&');
    if (href.startsWith('/')) href = new URL(href, 'https://www.troutman.com').href;
    const url = href.split('?')[0].replace(/#.*$/, '');
    if (!/^https:\/\/www\.troutman\.com\/professionals\/[a-z0-9-]+\/?$/i.test(url)) continue;
    const name = decode(m[2]);
    if (!name || name.length < 2 || name.length > 120 || /^(email|read more|view profile|learn more|next|prev)$/i.test(name)) continue;
    if (seen.has(url)) continue;
    const after = html.slice(m.index + m[0].length, m.index + m[0].length + 3500);
    const mail = after.match(/href=["']mailto:([^"'?]+)[^"']*["']/i);
    if (!mail) continue;
    seen.add(url);
    const beforeMail = after.slice(0, after.search(/href=["']mailto:/i));
    const title = decode(beforeMail.match(/<p class=["']title["'][^>]*>([\s\S]*?)<\/p>/i)?.[1] || '').replace(/<a[\s\S]*$/i, '').trim();
    const phone = after.match(/href=["']tel:([^"']+)["']/i)?.[1] || '';
    const office = [...beforeMail.matchAll(/<p class=["']location["'][^>]*>([\s\S]*?)<\/p>/gi)]
      .flatMap(m => [...m[1].matchAll(/<a\b[^>]*>([\s\S]*?)<\/a>/gi)].map(x => decode(x[1]))).filter(Boolean);
    out.push({ displayName: name, email: decode(mail[1]).toLowerCase(), profileUrl: url, title, phone, office, sourceUrl });
  }
  return out;
}
async function countProfiles() {
  return await page.evaluate(() => new Set([...document.querySelectorAll('a[href*="/professionals/"]')]
    .map(a => a.href.split('?')[0].replace(/#.*$/, ''))
    .filter(h => /^https:\/\/www\.troutman\.com\/professionals\/[a-z0-9-]+\/?$/i.test(h))).size);
}
async function snapshot(label) {
  const html = await page.content();
  await fs.writeFile(`${outDir}/pages/${label}.html`, html);
  return html;
}

let status = 0;
let lastErr;
for (let attempt = 1; attempt <= 6; attempt++) {
  try {
    const res = await page.goto(source, { waitUntil: 'networkidle2', timeout: 120000 });
    status = res?.status() ?? 0;
    if (status === 200) break;
    lastErr = `HTTP ${status}`;
  } catch (e) { lastErr = e.message; }
  await new Promise(r => setTimeout(r, 5000 * attempt));
}
if (status !== 200) throw new Error(`Filtered listing failed: ${lastErr}`);
await new Promise(r => setTimeout(r, 2500));
await snapshot('initial');
const initialVisible = await countProfiles();
const remainingLabel = await page.evaluate(() => {
  const el = [...document.querySelectorAll('button, a')].find(x => /load\s*more/i.test((x.innerText || x.textContent || '').trim()));
  const m = (el?.innerText || el?.textContent || '').match(/\(\s*(\d+)\s*\)/);
  return m ? Number(m[1]) : 0;
});
const derivedTotal = initialVisible + remainingLabel;
console.log(`initial visible=${initialVisible} remaining=${remainingLabel} derivedTotal=${derivedTotal} expectedTotal=${expectedTotal}`);

let clicks = 0;
for (let i = 0; i < 30; i++) {
  const before = await countProfiles();
  if (before >= expectedTotal) break;
  const clicked = await page.evaluate(() => {
    const candidates = [...document.querySelectorAll('button, a, input[type="button"], input[type="submit"]')];
    const el = candidates.find(x => /load\s*more/i.test((x.innerText || x.value || x.textContent || '').trim()));
    if (!el) return false;
    el.scrollIntoView({ block: 'center' });
    el.click();
    return true;
  });
  if (!clicked) break;
  clicks++;
  let after = before;
  for (let w = 0; w < 30; w++) {
    await new Promise(r => setTimeout(r, 1000));
    after = await countProfiles();
    if (after > before) break;
  }
  console.log(`load-more click=${clicks} profiles=${before}->${after}`);
  await snapshot(`load-${String(clicks).padStart(2, '0')}`);
  if (after === before) break;
}

const html = await snapshot('all');
const people = parsePeople(html, source);
const rawCount = people.length;
const seen = new Set();
const unique = people.filter(p => !seen.has(p.profileUrl) && seen.add(p.profileUrl));
console.log(`listing unique=${unique.length} emails=${new Set(unique.map(p => p.email)).size} loadMoreClicks=${clicks}`);
console.log(`first=${unique[0]?.displayName || '-'} last=${unique.at(-1)?.displayName || '-'}`);
if (unique.length !== expectedTotal) {
  console.log(html.slice(0, 2000));
  throw new Error(`Expected ${expectedTotal} people, got ${unique.length}`);
}
await fs.writeFile(`${outDir}/listing.json`, JSON.stringify(unique, null, 2) + '\n');
const summary = {
  source,
  reportedTotal: expectedTotal,
  uniquePeople: unique.length,
  uniqueEmails: new Set(unique.map(p => p.email)).size,
  rawCount,
  loadMoreClicks: clicks,
  generatedAt: new Date().toISOString(),
};
await fs.writeFile(`${outDir}/summary.json`, JSON.stringify(summary, null, 2) + '\n');
console.log(JSON.stringify(summary, null, 2));
await browser.close();