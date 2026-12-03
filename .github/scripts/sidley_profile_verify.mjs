import fs from 'node:fs';
import path from 'node:path';

const rows = JSON.parse(fs.readFileSync('sidley/rows.json', 'utf8'));
const outDir = 'sidley/verification';
fs.mkdirSync(outDir, { recursive: true });
const UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36';
function decode(s) {
  return s.replace(/&#x([0-9a-f]+);/gi, (_, h) => String.fromCodePoint(parseInt(h, 16)))
    .replace(/&#(\d+);/g, (_, d) => String.fromCodePoint(parseInt(d, 10)))
    .replace(/&amp;/g, '&').replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&nbsp;/g, ' ');
}
function text(s) { return decode(s.replace(/<[^>]*>/g, ' ')).replace(/\s+/g, ' ').trim(); }
function title(html) { return decode(html.match(/<title>([\s\S]*?)<\/title>/i)?.[1] || '').replace(/\s*\|\s*People\s*\|\s*Sidley Austin LLP\s*$/i, '').trim(); }
function h1(html) { return text(html.match(/<h1[^>]*>([\s\S]*?)<\/h1>/i)?.[1] || ''); }
function emails(html) {
  const set = new Set();
  for (const m of html.matchAll(/mailto:([^"'<>?\s]+)/gi)) {
    const email = decode(m[1]).trim().toLowerCase();
    if (/^[a-z0-9._%+-]+@sidley\.com$/.test(email)) set.add(email);
  }
  return [...set];
}
function vcardField(text, field) {
  const clean = text.replace(/\r?\n[ \t]/g, '');
  const m = clean.match(new RegExp(`^${field}(?:;[^:]*)?:(.*)$`, 'im'));
  return m ? m[1].trim() : '';
}
async function fetchText(url, attempts = 7) {
  let lastError;
  for (let attempt = 1; attempt <= attempts; attempt++) {
    try {
      const res = await fetch(url, { headers: { 'user-agent': UA, accept: '*/*', 'accept-language': 'en-US,en;q=0.9' }, redirect: 'follow', signal: AbortSignal.timeout(60000) });
      const body = await res.text();
      if (res.ok) return { ok: true, status: res.status, finalUrl: res.url, body };
      lastError = `HTTP ${res.status}`;
      if (res.status !== 429 && res.status !== 403 && res.status < 500) break;
    } catch (e) { lastError = `${e.name}: ${e.message}`; }
    const delay = Math.min(30000, 1500 * 2 ** (attempt - 1));
    console.log(`retry ${attempt}/${attempts} in ${delay}ms: ${lastError}`);
    await new Promise(r => setTimeout(r, delay));
  }
  return { ok: false, error: lastError };
}
let next = 0;
const results = new Array(rows.length);
function save() { fs.writeFileSync(path.join(outDir, 'profile_verification.json'), JSON.stringify(results.filter(Boolean).sort((a, b) => a.index - b.index), null, 2) + '\n'); }
async function worker() {
  while (true) {
    const i = next++;
    if (i >= rows.length) return;
    const row = rows[i];
    const rec = {
      ...row,
      fetched: false, httpStatus: null, profileTitle: '', profileH1: '', pageEmails: [],
      vcardFetched: false, vcardFullName: '', vcardEmail: '', vcardTitle: '', emailVerified: false, error: null,
    };
    const profile = await fetchText(row.profileUrl);
    if (profile.ok) {
      rec.fetched = true;
      rec.httpStatus = profile.status;
      rec.profileTitle = title(profile.body);
      rec.profileH1 = h1(profile.body);
      rec.pageEmails = emails(profile.body);
      const vcardHref = profile.body.match(/href=["']([^"']*\/api\/vcard[^"']+)["']/i)?.[1];
      rec.vcardUrl = vcardHref ? new URL(decode(vcardHref), row.profileUrl).href : '';
    } else rec.error = profile.error;
    const vcardUrl = rec.vcardUrl || `https://www.sidley.com/api/vcard?id=${row.siteName}&slug=${row.profileUrl.split('/').pop()}&site=main`;
    const vcard = await fetchText(vcardUrl);
    if (vcard.ok && /BEGIN:VCARD/i.test(vcard.body)) {
      rec.vcardFetched = true;
      rec.vcardFullName = vcardField(vcard.body, 'FN');
      rec.vcardEmail = vcardField(vcard.body, 'EMAIL').toLowerCase();
      rec.vcardTitle = vcardField(vcard.body, 'TITLE');
    }
    rec.emailVerified = rec.pageEmails.includes(row.email) && rec.vcardEmail === row.email;
    results[i] = rec;
    console.log(`${row.index}/${rows.length} ${rec.fetched ? 'OK' : 'FAIL'} ${rec.vcardFetched ? 'VCARD_OK' : 'VCARD_FAIL'} ${rec.emailVerified ? 'EMAIL_OK' : 'EMAIL_MISMATCH'} ${row.email} ${rec.vcardFullName}`);
    if (i % 10 === 0) save();
  }
}
await Promise.all(Array.from({ length: 2 }, worker));
save();
const done = results.filter(Boolean);
const summary = {
  total: rows.length,
  fetched: done.filter(r => r.fetched).length,
  vcardFetched: done.filter(r => r.vcardFetched).length,
  emailVerified: done.filter(r => r.emailVerified).length,
  emailMismatch: done.filter(r => !r.emailVerified).length,
  fetchFailed: done.filter(r => !r.fetched).length,
  nameDifferencesFromCoveo: done.filter(r => r.vcardFullName && r.vcardFullName !== r.fullName).map(r => ({ index: r.index, coveo: r.fullName, vcard: r.vcardFullName, profileTitle: r.profileTitle, email: r.email })),
  generatedAt: new Date().toISOString(),
};
fs.writeFileSync(path.join(outDir, 'summary.json'), JSON.stringify(summary, null, 2) + '\n');
console.log(JSON.stringify(summary, null, 2));