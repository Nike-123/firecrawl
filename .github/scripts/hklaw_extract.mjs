import fs from 'node:fs/promises';

const base = 'https://www.hklaw.com/en/professionals?practice=97a32dbc-170e-4ef8-ad6d-2cc94a6450ef';
const UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0 Safari/537.36';
await fs.mkdir('hklaw/pages', { recursive: true });
await fs.mkdir('hklaw/profiles', { recursive: true });

async function fetchText(url, attempts = 5) {
  let last;
  for (let i = 1; i <= attempts; i++) {
    try {
      const res = await fetch(url, {
        headers: { 'user-agent': UA, accept: 'text/html,application/xhtml+xml', 'accept-language': 'en-US,en;q=0.9' },
        redirect: 'follow',
        signal: AbortSignal.timeout(90000),
      });
      const text = await res.text();
      if (res.ok) return { status: res.status, url: res.url, text };
      last = `HTTP ${res.status}`;
      if (res.status !== 429 && res.status < 500) break;
    } catch (e) { last = `${e.name}: ${e.message}`; }
    await new Promise(r => setTimeout(r, Math.min(20000, 1500 * 2 ** (i - 1))));
  }
  throw new Error(`${url}: ${last}`);
}

function decode(s) {
  return s.replace(/<[^>]*>/g, '')
    .replace(/&nbsp;/g, ' ')
    .replace(/&#0?39;|&apos;/g, "'")
    .replace(/&quot;/g, '"')
    .replace(/&amp;/g, '&')
    .replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>')
    .replace(/&#(\d+);/g, (_, n) => String.fromCodePoint(+n))
    .replace(/&#x([0-9a-f]+);/gi, (_, n) => String.fromCodePoint(parseInt(n, 16)))
    .replace(/\s+/g, ' ')
    .trim();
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
    if (!/[?&]service=97a32dbc-170e-4ef8-ad6d-2cc94a6450ef/i.test(href) && sourcePage > 0) {
      // profile links in the directory normally carry the practice filter; keep if label is valid
    }
    const name = decode(m[2]);
    if (!name || name.length < 2 || name.length > 100 || /^(email|read more|view profile|learn more|next|prev)$/i.test(name)) continue;
    if (seen.has(url)) continue;
    const after = html.slice(m.index + m[0].length, m.index + m[0].length + 3000);
    const mail = after.match(/href=["']mailto:([^"'?]+)[^"']*["']/i);
    if (!mail) continue;
    seen.add(url);
    const mailIdx = after.search(/href=["']mailto:/i);
    const between = decode(after.slice(0, mailIdx));
    const title = between && between.length < 80 ? between : '';
    const phone = after.match(/href=["']tel:([^"']+)["']/i)?.[1] || '';
    out.push({ displayName: name, email: decode(mail[1]).toLowerCase(), profileUrl: url, title, phone, sourcePage, sourceUrl });
  }
  return out;
}

function parsePractices(html) {
  let scope = '';
  const marker = /<([a-z0-9]+)\b[^>]*>\s*Practices\s*<\/\1>/i.exec(html);
  if (marker) {
    const rest = html.slice(marker.index + marker[0].length);
    const end = rest.search(/<([a-z0-9]+)\b[^>]*>\s*(?:Industries|Industry|Overview|Credentials|Education|Bar Admissions)\s*<\/\1>/i);
    scope = end >= 0 ? rest.slice(0, end) : rest.slice(0, 8000);
  } else {
    scope = html.slice(0, 20000);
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
  const page = await fetchText(pages[i]);
  await fs.writeFile(`hklaw/pages/page-${i + 1}.html`, page.text);
  const people = parseListing(page.text, i + 1, pages[i]);
  console.log(`page ${i + 1}: status=${page.status} bytes=${page.text.length} parsed=${people.length} first=${people[0]?.displayName || '-'} last=${people.at(-1)?.displayName || '-'}`);
  if (!people.length) console.log(page.text.slice(0, 3000));
  raw.push(...people);
}
const seen = new Set();
const unique = raw.filter(p => !seen.has(p.profileUrl) && seen.add(p.profileUrl));
console.log(`listing raw=${raw.length} unique=${unique.length} emails=${new Set(unique.map(p => p.email)).size}`);
if (unique.length !== 89) throw new Error(`Expected 89 people, got ${unique.length}`);
if (new Set(unique.map(p => p.email)).size !== 89) throw new Error('Duplicate emails in listing');

const rows = [];
for (let i = 0; i < unique.length; i += 4) {
  const batch = unique.slice(i, i + 4);
  const results = await Promise.all(batch.map(async (p, j) => {
    const idx = i + j + 1;
    const slug = p.profileUrl.split('/').filter(Boolean).pop();
    const file = `hklaw/profiles/${String(idx).padStart(3, '0')}-${slug}.html`;
    try {
      const page = await fetchText(p.profileUrl);
      await fs.writeFile(file, page.text);
      const profileEmails = [...new Set([...page.text.matchAll(/mailto:([^"'?]+)/gi)].map(m => decode(m[1]).toLowerCase()))];
      const h1 = decode(page.text.match(/<h1\b[^>]*>([\s\S]*?)<\/h1>/i)?.[1] || '');
      const titleTag = decode(page.text.match(/<title\b[^>]*>([\s\S]*?)<\/title>/i)?.[1] || '');
      const practices = parsePractices(page.text);
      return { index: idx, ...p, status: page.status, profileEmails, profileH1: h1, profileTitleTag: titleTag, practices, profileFile: file };
    } catch (e) {
      return { index: idx, ...p, status: 0, profileError: e.message, profileEmails: [], profileH1: '', profileTitleTag: '', practices: [], profileFile: file };
    }
  }));
  rows.push(...results);
  console.log(`profiles ${Math.min(i + 4, unique.length)}/${unique.length}`);
}
await fs.writeFile('hklaw/rows.json', JSON.stringify(rows, null, 2) + '\n');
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
if (summary.profilesFetched !== 89 || summary.profileEmailsMatched !== 89) throw new Error('Profile fetch or email verification incomplete');
