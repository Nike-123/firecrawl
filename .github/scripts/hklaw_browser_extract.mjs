import fs from 'node:fs/promises';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const puppeteer = require(process.env.PUPPETEER_PATH || '/tmp/browser/node_modules/puppeteer');

const base = 'https://www.hklaw.com/en/professionals?practice=97a32dbc-170e-4ef8-ad6d-2cc94a6450ef';
await fs.mkdir('hklaw/pages', { recursive: true });
await fs.mkdir('hklaw/profiles', { recursive: true });

const browser = await puppeteer.launch({
  headless: true,
  args: ['--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage'],
});
async function get(url, attempts = 4) {
  let last;
  for (let i = 1; i <= attempts; i++) {
    const page = await browser.newPage();
    try {
      await page.setUserAgent('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0 Safari/537.36');
      await page.setExtraHTTPHeaders({ 'accept-language': 'en-US,en;q=0.9' });
      const res = await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 90000 });
      const status = res?.status() ?? 0;
      await new Promise(r => setTimeout(r, 1500));
      const html = await page.content();
      const title = await page.title();
      await page.close();
      if (status === 200) return { status, title, html };
      last = `HTTP ${status}`;
    } catch (e) { last = e.message; try { await page.close(); } catch {} }
    await new Promise(r => setTimeout(r, 2000 * i));
  }
  throw new Error(`${url}: ${last}`);
}
function decode(s) {
  return s.replace(/<[^>]*>/g, '').replace(/&nbsp;/g, ' ').replace(/&#0?39;|&apos;/g, "'")
    .replace(/&quot;/g, '"').replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>')
    .replace(/&#(\d+);/g, (_, n) => String.fromCodePoint(+n))
    .replace(/&#x([0-9a-f]+);/gi, (_, n) => String.fromCodePoint(parseInt(n, 16)))
    .replace(/\s+/g, ' ').trim();
}
function parseListing(html, sourcePage, sourceUrl) {
  const out = [];
  const seen = new Set();
  const re = /<a\b[^>]*href=["']([^"']+)["'][^>]*>([\s\S]*?)<\/a>/gi;
  for (const m of html.matchAll(re)) {
    let href = m[1].replace(/&amp;/g, '&');
    if (href.startsWith('/')) href = new URL(href, 'https://www.hklaw.com').href;
    const url = href.split('?')[0];
    if (!/^https:\/\/www\.hklaw\.com\/en\/professionals\/[a-z]\/[a-z0-9-]+$/i.test(url)) continue;
    const name = decode(m[2]);
    if (!name || name.length < 2 || name.length > 100 || /^(email|read more|view profile|learn more|next|prev)$/i.test(name)) continue;
    if (seen.has(url)) continue;
    const after = html.slice(m.index + m[0].length, m.index + m[0].length + 3000);
    const mail = after.match(/href=["']mailto:([^"'?]+)[^"']*["']/i);
    if (!mail) continue;
    seen.add(url);
    const between = decode(after.slice(0, after.search(/href=["']mailto:/i)));
    const title = between && between.length < 80 ? between : '';
    const phone = after.match(/href=["']tel:([^"']+)["']/i)?.[1] || '';
    out.push({ displayName: name, email: decode(mail[1]).toLowerCase(), profileUrl: url, title, phone, sourcePage, sourceUrl });
  }
  return out;
}
function parsePractices(html) {
  // Scope strictly to the profile Practices qualification column, not the
  // similar-looking but empty Industries column or the navigation menu.
  const marker = /<div class="[^"]*\bbio-card__practices\b[^"]*">\s*<div class="bio-card__subtitle">Practices<\/div>/i.exec(html);
  let scope = '';
  if (marker) {
    const rest = html.slice(marker.index + marker[0].length);
    const end = rest.search(/<\/div>\s*<\/div>\s*<\/div>/i);
    scope = end >= 0 ? rest.slice(0, end) : rest.slice(0, 8000);
  } else {
    scope = '';
  }
  const links = [...scope.matchAll(/<a\b[^>]*href=["']([^"']*\/en\/services\/practices\/[^"']*)["'][^>]*>([\s\S]*?)<\/a>/gi)]
    .map(m => ({ name: decode(m[2]), url: m[1].replace(/&amp;/g, '&') }))
    .filter(x => x.name);
  const seen = new Set();
  return links.filter(x => !seen.has(x.url) && seen.add(x.url));
}

const pages = [base, ...[1, 2, 3, 4].map(n => `${base}&page=${n}`)];
const raw = [];
for (let i = 0; i < pages.length; i++) {
  const page = await get(pages[i]);
  await fs.writeFile(`hklaw/pages/page-${i + 1}.html`, page.html);
  const people = parseListing(page.html, i + 1, pages[i]);
  console.log(`page ${i + 1}: status=${page.status} bytes=${page.html.length} title=${page.title} parsed=${people.length} first=${people[0]?.displayName || '-'} last=${people.at(-1)?.displayName || '-'}`);
  if (!people.length) console.log(page.html.slice(0, 1500));
  raw.push(...people);
}
const seen = new Set();
const unique = raw.filter(p => !seen.has(p.profileUrl) && seen.add(p.profileUrl));
console.log(`listing raw=${raw.length} unique=${unique.length} emails=${new Set(unique.map(p => p.email)).size}`);
if (unique.length !== 89) throw new Error(`Expected 89 people, got ${unique.length}`);

const rows = [];
for (let i = 0; i < unique.length; i++) {
  const p = unique[i];
  const idx = i + 1;
  const slug = p.profileUrl.split('/').filter(Boolean).pop();
  const file = `hklaw/profiles/${String(idx).padStart(3, '0')}-${slug}.html`;
  try {
    const page = await get(p.profileUrl);
    await fs.writeFile(file, page.html);
    const profileEmails = [...new Set([...page.html.matchAll(/mailto:([^"'?]+)/gi)].map(m => decode(m[1]).toLowerCase()))];
    const h1 = decode(page.html.match(/<h1\b[^>]*>([\s\S]*?)<\/h1>/i)?.[1] || '');
    const practices = parsePractices(page.html);
    rows.push({ index: idx, ...p, status: page.status, profileEmails, profileH1: h1, profileTitleTag: page.title, practices, profileFile: file });
    console.log(`profile ${idx}/89 ${p.displayName}: status=${page.status} email=${profileEmails.includes(p.email)} practices=${practices.map(x => x.name).join(' | ')}`);
  } catch (e) {
    rows.push({ index: idx, ...p, status: 0, profileError: e.message, profileEmails: [], profileH1: '', profileTitleTag: '', practices: [], profileFile: file });
    console.log(`profile ${idx}/89 ${p.displayName}: ERROR ${e.message}`);
  }
  await fs.writeFile('hklaw/rows.json', JSON.stringify(rows, null, 2) + '\n');
}
const summary = {
  source: base,
  reportedTotal: 89,
  pages: pages.length,
  rawCount: raw.length,
  uniquePeople: unique.length,
  uniqueEmails: new Set(unique.map(p => p.email)).size,
  profilesFetched: rows.filter(r => r.status === 200).length,
  profileEmailsMatched: rows.filter(r => r.profileEmails.includes(r.email)).length,
  practiceCounts: Object.fromEntries([...new Set(rows.flatMap(r => r.practices.map(p => p.name)))].sort().map(n => [n, rows.filter(r => r.practices.some(p => p.name === n)).length])),
  generatedAt: new Date().toISOString(),
};
await fs.writeFile('hklaw/summary.json', JSON.stringify(summary, null, 2) + '\n');
console.log(JSON.stringify(summary, null, 2));
await browser.close();
