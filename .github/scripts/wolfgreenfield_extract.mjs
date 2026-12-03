import fs from 'node:fs';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const puppeteer = require(process.env.PUPPETEER_PATH || '/tmp/browser/node_modules/puppeteer');

fs.mkdirSync('wolfgreenfield/profiles', { recursive: true });
const browser = await puppeteer.launch({
  headless: true,
  args: ['--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage', '--disable-blink-features=AutomationControlled', '--ignore-certificate-errors'],
});
const page = await browser.newPage();
await page.setUserAgent('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36');
await page.setExtraHTTPHeaders({ 'Accept-Language': 'en-US,en;q=0.9' });
const sleep = ms => new Promise(r => setTimeout(r, ms));
const base = 'https://wolfgreenfield.com/professionals?q=&type=SITE_PAGE&pathPrefix=professionals&practice_groups=&location=&schools=&title=';

async function autoScroll() {
  await page.evaluate(async () => {
    await new Promise(resolve => {
      let y = 0;
      const timer = setInterval(() => {
        window.scrollBy(0, 1000);
        y += 1000;
        if (y >= document.body.scrollHeight) { clearInterval(timer); resolve(); }
      }, 150);
    });
  });
  await sleep(700);
}

await page.goto(base, { waitUntil: 'networkidle2', timeout: 120000 });
await sleep(2000);
await autoScroll();
const pagerCandidates = await page.evaluate(() => [...document.querySelectorAll('a,button')].map(el => ({
  tag: el.tagName,
  text: (el.textContent || '').replace(/\s+/g, ' ').trim(),
  href: el.href || '',
  rel: el.getAttribute('rel') || '',
  aria: el.getAttribute('aria-label') || '',
  cls: el.className || '',
})).filter(x => /next|previous|load|more|page/i.test(`${x.text} ${x.href} ${x.rel} ${x.aria} ${x.cls}`)).slice(0, 200));
console.log('PAGER_CANDIDATES', JSON.stringify(pagerCandidates));

const seenPages = new Set();
for (let i = 0; i < 40; i++) {
  const before = await page.evaluate(() => document.querySelectorAll('a[href*="/professionals/"]').length);
  const clicked = await page.evaluate(() => {
    const candidates = [...document.querySelectorAll('a,button')].filter(el => {
      const text = (el.textContent || '').replace(/\s+/g, ' ').trim();
      const aria = el.getAttribute('aria-label') || '';
      const rel = el.getAttribute('rel') || '';
      const disabled = el.disabled || el.getAttribute('aria-disabled') === 'true' || /disabled/i.test(el.className || '');
      return !disabled && (/^(next|next page|load more|show more|more)$/i.test(text) || /next/i.test(aria) || /(^|\s)next(\s|$)/i.test(rel));
    });
    const el = candidates[0];
    if (!el) return null;
    const label = (el.textContent || '').replace(/\s+/g, ' ').trim();
    el.click();
    return label || el.getAttribute('aria-label') || 'next';
  });
  if (!clicked) break;
  console.log('PAGER_CLICK', i + 1, clicked);
  await sleep(2500);
  await autoScroll();
  const after = await page.evaluate(() => document.querySelectorAll('a[href*="/professionals/"]').length);
  const key = `${after}:${await page.evaluate(() => document.body.innerText.length)}`;
  if (after === before && seenPages.has(key)) break;
  seenPages.add(key);
}

const html = await page.content();
fs.writeFileSync('wolfgreenfield/listing.html', html);
const listing = await page.evaluate(() => {
  const out = [];
  for (const a of document.querySelectorAll('a[href*="/professionals/"]')) {
    let url;
    try { url = new URL(a.href); } catch { continue; }
    const m = url.pathname.match(/^\/professionals\/([^/]+)\/?$/);
    if (!m) continue;
    const heading = a.querySelector('h1,h2,h3,h4,h5') || a.closest('div')?.querySelector('h1,h2,h3,h4,h5');
    const name = (heading?.textContent || a.getAttribute('aria-label') || a.getAttribute('title') || a.textContent || '').replace(/\s+/g, ' ').trim();
    if (!name) continue;
    const href = url.origin + url.pathname;
    if (out.some(x => x.profileUrl === href)) continue;
    out.push({ name, profileUrl: href, slug: m[1] });
  }
  return out;
});
console.log('LISTING', listing.length);
fs.writeFileSync('wolfgreenfield/listing.json', JSON.stringify(listing, null, 2) + '\n');

const rows = [];
for (let i = 0; i < listing.length; i++) {
  const item = listing[i];
  let status = 0;
  for (let attempt = 1; attempt <= 4; attempt++) {
    try {
      const res = await page.goto(item.profileUrl, { waitUntil: 'domcontentloaded', timeout: 60000 });
      status = res?.status() || 0;
      if (status === 200) break;
    } catch (e) {
      console.log('retry', attempt, item.name, e.message);
    }
    await sleep(2000 * attempt);
  }
  await sleep(700);
  let profileHtml = '';
  try { profileHtml = await page.content(); } catch {}
  const file = `wolfgreenfield/profiles/${String(i + 1).padStart(3, '0')}-${item.slug}.html`;
  fs.writeFileSync(file, profileHtml);
  const data = await page.evaluate(() => {
    const clean = s => (s || '').replace(/\s+/g, ' ').trim();
    const mail = [...document.querySelectorAll('a[href^="mailto:"]')].map(a => {
      let value = a.href.replace(/^mailto:/i, '').split('?')[0];
      try { value = decodeURIComponent(value); } catch {}
      return value.trim().toLowerCase();
    });
    const services = [...document.querySelectorAll('a[href*="practice"],a[href*="service"],a[href*="technolog"],a[href*="industry"]')].map(a => clean(a.textContent)).filter(Boolean);
    const vcard = [...document.querySelectorAll('a')].filter(a => /vcard|\.vcf/i.test(a.href)).map(a => a.href);
    return {
      title: document.title,
      h1: [...document.querySelectorAll('h1')].map(x => clean(x.textContent)).filter(Boolean),
      mail,
      services,
      vcard,
      text: document.body?.innerText || '',
    };
  }).catch(() => ({ title: '', h1: [], mail: [], services: [], vcard: [], text: '' }));
  rows.push({
    index: i + 1,
    ...item,
    status,
    file,
    title: data.title,
    h1: data.h1,
    emails: [...new Set(data.mail)],
    services: [...new Set(data.services)],
    vcardLinks: data.vcard,
    profileText: data.text.slice(0, 24000),
  });
  console.log('PROFILE', i + 1, item.name, status, JSON.stringify(rows[i].emails), JSON.stringify(rows[i].services));
  fs.writeFileSync('wolfgreenfield/rows.json', JSON.stringify(rows, null, 2) + '\n');
}
await browser.close();
console.log('DONE', rows.length);
