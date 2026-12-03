import fs from 'node:fs/promises';

const base = 'https://www.sughrue.com/people';
const search = 'search%5Bpost_type%5D=person&search%5Bkeyword%5D=intellectual%20property';
const UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36';
await fs.mkdir('sughrue/pages', { recursive: true });
await fs.mkdir('sughrue/profiles', { recursive: true });

async function fetchText(url, attempts = 5) {
  let last;
  for (let i = 1; i <= attempts; i++) {
    try {
      const res = await fetch(url, { headers: { 'user-agent': UA, accept: 'text/html,application/xhtml+xml', 'accept-language': 'en-US,en;q=0.9' }, redirect: 'follow', signal: AbortSignal.timeout(60000) });
      const text = await res.text();
      if (res.ok) return { status: res.status, url: res.url, text };
      last = `HTTP ${res.status}`;
      if (res.status !== 429 && res.status < 500) break;
    } catch (e) { last = `${e.name}: ${e.message}`; }
    await new Promise(r => setTimeout(r, Math.min(20000, 1000 * 2 ** (i - 1))));
  }
  throw new Error(`${url}: ${last}`);
}

function decode(s) {
  return s.replace(/<[^>]*>/g, '').replace(/&nbsp;/g, ' ').replace(/&#0?39;|&apos;/g, "'").replace(/&quot;/g, '"').replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&#(\d+);/g, (_, n) => String.fromCodePoint(+n)).replace(/&#x([0-9a-f]+);/gi, (_, n) => String.fromCodePoint(parseInt(n, 16))).replace(/\s+/g, ' ').trim();
}

function parsePage(html) {
  const people = [];
  const re = /<a\b[^>]*href=["']([^"']+)["'][^>]*>([\s\S]*?)<\/a>/gi;
  const seen = new Set();
  for (const m of html.matchAll(re)) {
    let href = m[1].replace(/&amp;/g, '&');
    if (href.startsWith('/')) href = new URL(href, 'https://www.sughrue.com').href;
    if (!/^https?:\/\/(?:www\.)?sughrue\.com\/[a-z0-9-]+\/?$/i.test(href) || /\/(people|news|events|services|about|contact|search|careers|locations|privacy|cookie-policy|legal|professionals)\b/i.test(href)) continue;
    const label = decode(m[2]);
    if (!label || label.length < 3 || label.length > 120 || /^(email|read more|view profile|next|prev)$/i.test(label)) continue;
    const after = html.slice(m.index + m[0].length, m.index + m[0].length + 1800);
    const mail = after.match(/href=["']mailto:([^"'?]+)[^"']*["']/i);
    if (!mail || seen.has(href)) continue;
    seen.add(href);
    const title = decode(after.match(/class=["'][^"']*(?:position|title|job)[^"']*["'][^>]*>([\s\S]*?)<\/[^>]+>/i)?.[1] || '');
    const phone = after.match(/href=["']tel:([^"']+)["']/i)?.[1] || '';
    people.push({ displayName: label, email: decode(mail[1]).toLowerCase(), profileUrl: href, title, phone });
  }
  return people;
}

const offsets = [0, 30];
const raw = [];
for (let i = 0; i < offsets.length; i++) {
  const url = offsets[i] === 0 ? `${base}?${search}` : `${base}?search%5Bkeyword%5D=intellectual%20property&search%5Bpost_type%5D=person&from=${offsets[i]}`;
  const page = await fetchText(url);
  await fs.writeFile(`sughrue/pages/page-${i + 1}.html`, page.text);
  const people = parsePage(page.text);
  console.log(`page ${i + 1}: status=${page.status} finalUrl=${page.url} bytes=${page.text.length} title=${decode(page.text.match(/<title[^>]*>([\s\S]*?)<\/title>/i)?.[1] || '')} parsed=${people.length}`);
  if (!people.length) console.log(page.text.slice(0, 3000));
  raw.push(...people.map(p => ({ ...p, sourcePage: i + 1, sourceUrl: url })));
}
const seen = new Set();
const unique = raw.filter(p => !seen.has(p.profileUrl) && seen.add(p.profileUrl));
const verified = [];
for (let i = 0; i < unique.length; i += 3) {
  const batch = unique.slice(i, i + 3);
  const results = await Promise.all(batch.map(async (p, j) => {
    const idx = i + j + 1;
    try {
      const page = await fetchText(p.profileUrl);
      const file = `sughrue/profiles/${String(idx).padStart(2, '0')}-${p.profileUrl.split('/').filter(Boolean).pop()}.html`;
      await fs.writeFile(file, page.text);
      const text = decode(page.text);
      const profileEmails = [...new Set([...page.text.matchAll(/mailto:([^"'?]+)/gi)].map(m => decode(m[1]).toLowerCase()))];
      const h1 = decode(page.text.match(/<h1\b[^>]*>([\s\S]*?)<\/h1>/i)?.[1] || '');
      const titleTag = decode(page.text.match(/<title\b[^>]*>([\s\S]*?)<\/title>/i)?.[1] || '');
      return { index: idx, ...p, profileStatus: page.status, profileEmails, profileH1: h1, profileTitleTag: titleTag, profileContainsEmail: profileEmails.includes(p.email), profileFile: file };
    } catch (e) {
      return { index: idx, ...p, profileStatus: 0, profileError: e.message, profileEmails: [], profileContainsEmail: false };
    }
  }));
  verified.push(...results);
  console.log(`profiles ${Math.min(i + 3, unique.length)}/${unique.length}`);
}
await fs.writeFile('sughrue/rows.json', JSON.stringify(verified, null, 2) + '\n');
await fs.writeFile('sughrue/summary.json', JSON.stringify({
  source: `${base}?${search}`,
  reportedTotal: 52,
  pages: offsets.length,
  rawCount: raw.length,
  uniquePeople: unique.length,
  uniqueEmails: new Set(unique.map(p => p.email)).size,
  profilesFetched: verified.filter(p => p.profileStatus === 200).length,
  profileEmailsMatched: verified.filter(p => p.profileContainsEmail).length,
  generatedAt: new Date().toISOString()
}, null, 2) + '\n');
