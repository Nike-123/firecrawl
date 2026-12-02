import fs from 'node:fs';
import path from 'node:path';

const rows = JSON.parse(fs.readFileSync('out/jonesday_ip_rows.json', 'utf8'));
const outDir = 'verification';
fs.mkdirSync(path.join(outDir, 'mismatch-html'), { recursive: true });
const UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36';

function decodeEntities(s) {
  return s
    .replace(/&#x([0-9a-f]+);/gi, (_, h) => String.fromCodePoint(parseInt(h, 16)))
    .replace(/&#(\d+);/g, (_, d) => String.fromCodePoint(parseInt(d, 10)))
    .replace(/&amp;/g, '&').replace(/&quot;/g, '"').replace(/&#39;/g, "'")
    .replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&nbsp;/g, ' ');
}
function stripTags(s) { return decodeEntities(s.replace(/<[^>]*>/g, ' ')).replace(/\s+/g, ' ').trim(); }
function extractTitle(html) {
  const m = html.match(/<title>([\s\S]*?)<\/title>/i);
  return m ? decodeEntities(m[1]).replace(/\s*\|\s*Lawyers\s*\|\s*Jones Day\s*$/i, '').trim() : '';
}
function extractEmails(html) {
  const set = new Set();
  for (const m of html.matchAll(/mailto:([^"'<>?\s]+)/gi)) {
    const email = decodeEntities(m[1]).trim().toLowerCase();
    if (/^[a-z0-9._%+-]+@jonesday\.com$/.test(email)) set.add(email);
  }
  return [...set];
}
function extractH1(html) {
  const m = html.match(/<h1[^>]*>([\s\S]*?)<\/h1>/i);
  return m ? stripTags(m[1]) : '';
}

let next = 0;
const results = new Array(rows.length);
function save() {
  const ordered = results.filter(Boolean).sort((a, b) => a.index - b.index);
  fs.writeFileSync(path.join(outDir, 'profile_verification.json'), JSON.stringify(ordered, null, 2) + '\n');
}
async function worker() {
  while (true) {
    const i = next++;
    if (i >= rows.length) return;
    const row = rows[i];
    let record = { ...row, fetched: false, httpStatus: null, finalUrl: null, profileTitle: '', profileH1: '', pageEmails: [], emailVerified: false, error: null };
    for (let attempt = 1; attempt <= 3; attempt++) {
      try {
        const res = await fetch(row.profileUrl, { headers: { 'user-agent': UA, accept: 'text/html' }, redirect: 'follow', signal: AbortSignal.timeout(60000) });
        const html = await res.text();
        record.httpStatus = res.status;
        record.finalUrl = res.url;
        if (res.ok) {
          record.fetched = true;
          record.profileTitle = extractTitle(html);
          record.profileH1 = extractH1(html);
          record.pageEmails = extractEmails(html);
          record.emailVerified = record.pageEmails.includes(row.email.toLowerCase());
          if (!record.emailVerified) fs.writeFileSync(path.join(outDir, 'mismatch-html', `${row.index}.html`), html);
          break;
        }
        record.error = `HTTP ${res.status}`;
      } catch (e) {
        record.error = `${e.name}: ${e.message}`;
      }
      await new Promise(r => setTimeout(r, 1000 * attempt));
    }
    results[i] = record;
    console.log(`${row.index}/${rows.length} ${record.fetched ? 'OK' : 'FAIL'} ${record.emailVerified ? 'EMAIL_OK' : 'EMAIL_MISMATCH'} ${row.email} ${record.profileTitle || record.error}`);
    if (i % 10 === 0) save();
  }
}
await Promise.all(Array.from({ length: 4 }, worker));
save();
const ordered = results.filter(Boolean);
const summary = {
  total: rows.length,
  fetched: ordered.filter(r => r.fetched).length,
  emailVerified: ordered.filter(r => r.emailVerified).length,
  emailMismatch: ordered.filter(r => r.fetched && !r.emailVerified).length,
  fetchFailed: ordered.filter(r => !r.fetched).length,
  mismatchRows: ordered.filter(r => !r.emailVerified).map(r => ({ index: r.index, fullName: r.fullName, email: r.email, profileTitle: r.profileTitle, pageEmails: r.pageEmails, httpStatus: r.httpStatus, error: r.error })),
  generatedAt: new Date().toISOString(),
};
fs.writeFileSync(path.join(outDir, 'summary.json'), JSON.stringify(summary, null, 2) + '\n');
console.log(JSON.stringify(summary, null, 2));