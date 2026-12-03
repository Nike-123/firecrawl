import fs from 'node:fs';

const outDir = 'sidley';
fs.mkdirSync(outDir, { recursive: true });
const query = new URL('https://www.sidley.com/en/people');
query.searchParams.set('q', 'intellectual property');
query.searchParams.set('cq', '@alltemplates==(768E5951B28C42C2B2B944EEADE23F38)');
query.searchParams.set('numberOfResults', '250');
const url = query.toString();
const ua = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36';

const res = await fetch(url, {
  headers: {
    'user-agent': ua,
    accept: 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'accept-language': 'en-US,en;q=0.9',
  },
  redirect: 'follow',
  signal: AbortSignal.timeout(120000),
});
const html = await res.text();
console.log('HTTP', res.status, 'final URL', res.url, 'bytes', html.length);
fs.writeFileSync(`${outDir}/people.html`, html);
if (!res.ok) throw new Error(`Sidley request failed: HTTP ${res.status}`);

function decode(s) {
  return s
    .replace(/&#x([0-9a-f]+);/gi, (_, h) => String.fromCodePoint(parseInt(h, 16)))
    .replace(/&#(\d+);/g, (_, d) => String.fromCodePoint(parseInt(d, 10)))
    .replace(/&nbsp;/g, ' ').replace(/&amp;/g, '&').replace(/&quot;/g, '"')
    .replace(/&#39;/g, "'").replace(/&apos;/g, "'").replace(/&lt;/g, '<').replace(/&gt;/g, '>');
}
function text(s) { return decode(s.replace(/<[^>]*>/g, ' ')).replace(/\s+/g, ' ').trim(); }

const showing = text(html.match(/Showing[\s\S]{0,100}?results?/i)?.[0] || '');
console.log('Showing text:', showing);

const people = [];
const anchors = [...html.matchAll(/<a\b[^>]*href=["']([^"']*\/en\/people\/[^"']+)["'][^>]*>([\s\S]*?)<\/a>/gi)];
for (const m of anchors) {
  const profileUrl = new URL(decode(m[1]), res.url).href;
  const fullName = text(m[2]);
  if (!fullName || /people/i.test(fullName) && fullName.length < 10) continue;
  const start = Math.max(0, m.index - 1200);
  const end = Math.min(html.length, m.index + m[0].length + 1800);
  const context = html.slice(start, end);
  const emailMatches = [...context.matchAll(/mailto:([^"'<>?\s]+)/gi)].map(x => decode(x[1]).toLowerCase());
  const email = emailMatches.find(e => e.endsWith('@sidley.com')) || '';
  const before = html.slice(start, m.index);
  const titleMatches = [...before.matchAll(/<(?:div|span|p)[^>]*>([\s\S]*?)<\/(?:div|span|p)>/gi)].map(x => text(x[1])).filter(Boolean);
  const title = titleMatches.filter(x => /^(Partner|Senior Counsel|Counsel|Senior Managing Associate|Managing Associate|Associate|Staff Attorney|Registered Foreign Lawyer)$/i.test(x)).at(-1) || '';
  people.push({ fullName, email, title, profileUrl });
}
const unique = [...new Map(people.map(p => [p.profileUrl, p])).values()];
console.log('anchors', anchors.length, 'unique people', unique.length);
const emails = unique.map(p => p.email).filter(Boolean);
const dupEmails = emails.filter((e, i) => emails.indexOf(e) !== i);
const names = unique.map(p => p.fullName.toLowerCase());
const dupNames = names.filter((n, i) => names.indexOf(n) !== i);
const missing = unique.filter(p => !p.email || !p.fullName);
console.log('missing', missing.length, 'duplicate emails', [...new Set(dupEmails)], 'duplicate names', [...new Set(dupNames)]);
console.log('sample', unique.slice(0, 5));
console.log('last', unique.slice(-5));
fs.writeFileSync(`${outDir}/rows.json`, JSON.stringify(unique, null, 2) + '\n');
fs.writeFileSync(`${outDir}/summary.json`, JSON.stringify({
  url,
  httpStatus: res.status,
  finalUrl: res.url,
  showing,
  totalUnique: unique.length,
  withEmail: emails.length,
  missing: missing.length,
  duplicateEmails: [...new Set(dupEmails)],
  duplicateNames: [...new Set(dupNames)],
  generatedAt: new Date().toISOString(),
}, null, 2) + '\n');