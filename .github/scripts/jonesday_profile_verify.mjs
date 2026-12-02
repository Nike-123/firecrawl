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
function unfoldVcard(text) {
  return text.replace(/\r?\n[ \t]/g, '');
}
function vcardField(text, field) {
  const re = new RegExp(`^${field}(?:;[^:]*)?:(.*)$`, 'im');
  const m = text.match(re);
  return m ? m[1].trim() : '';
}
function parseVcard(text) {
  const clean = unfoldVcard(text);
  const n = vcardField(clean, 'N');
  const parts = n.split(';');
  return {
    fullName: vcardField(clean, 'FN'),
    familyName: parts[0] ?? '',
    givenName: parts[1] ?? '',
    additionalName: parts.slice(2).filter(Boolean).join(' '),
    email: vcardField(clean, 'EMAIL').toLowerCase(),
    rawN: n,
  };
}
async function fetchText(url, attempts = 3) {
  let lastError = null;
  for (let attempt = 1; attempt <= attempts; attempt++) {
    try {
      const res = await fetch(url, { headers: { 'user-agent': UA, accept: 'text/html,text/vcard,*/*' }, redirect: 'follow', signal: AbortSignal.timeout(60000) });
      const text = await res.text();
      if (res.ok) return { ok: true, status: res.status, finalUrl: res.url, text };
      lastError = `HTTP ${res.status}`;
    } catch (e) {
      lastError = `${e.name}: ${e.message}`;
    }
    await new Promise(r => setTimeout(r, 1000 * attempt));
  }
  return { ok: false, error: lastError };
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
    let record = {
      ...row,
      fetched: false, httpStatus: null, finalUrl: null, profileTitle: '', profileH1: '', pageEmails: [],
      vcardFetched: false, vcardFullName: '', vcardGivenName: '', vcardFamilyName: '', vcardAdditionalName: '', vcardEmail: '',
      emailVerified: false, error: null,
    };
    const profile = await fetchText(row.profileUrl);
    if (profile.ok) {
      record.fetched = true;
      record.httpStatus = profile.status;
      record.finalUrl = profile.finalUrl;
      record.profileTitle = extractTitle(profile.text);
      record.profileH1 = extractH1(profile.text);
      record.pageEmails = extractEmails(profile.text);
      if (!record.pageEmails.includes(row.email.toLowerCase())) {
        fs.writeFileSync(path.join(outDir, 'mismatch-html', `${row.index}.html`), profile.text);
      }
    } else {
      record.error = profile.error;
    }
    const vcard = await fetchText(`${row.profileUrl}?format=vcard`);
    if (vcard.ok && /BEGIN:VCARD/i.test(vcard.text)) {
      record.vcardFetched = true;
      const parsed = parseVcard(vcard.text);
      record.vcardFullName = parsed.fullName;
      record.vcardGivenName = parsed.givenName;
      record.vcardFamilyName = parsed.familyName;
      record.vcardAdditionalName = parsed.additionalName;
      record.vcardEmail = parsed.email;
      record.vcardRawN = parsed.rawN;
    }
    record.emailVerified = record.pageEmails.includes(row.email.toLowerCase()) && record.vcardEmail === row.email.toLowerCase();
    results[i] = record;
    console.log(`${row.index}/${rows.length} ${record.fetched ? 'OK' : 'FAIL'} ${record.vcardFetched ? 'VCARD_OK' : 'VCARD_FAIL'} ${record.emailVerified ? 'EMAIL_OK' : 'EMAIL_MISMATCH'} ${row.email} ${record.vcardGivenName} | ${record.vcardFamilyName}`);
    if (i % 10 === 0) save();
  }
}
await Promise.all(Array.from({ length: 4 }, worker));
save();
const ordered = results.filter(Boolean);
const summary = {
  total: rows.length,
  fetched: ordered.filter(r => r.fetched).length,
  vcardFetched: ordered.filter(r => r.vcardFetched).length,
  emailVerified: ordered.filter(r => r.emailVerified).length,
  emailMismatch: ordered.filter(r => !r.emailVerified).length,
  fetchFailed: ordered.filter(r => !r.fetched).length,
  missingVcardNames: ordered.filter(r => !r.vcardGivenName || !r.vcardFamilyName).length,
  mismatchRows: ordered.filter(r => !r.emailVerified).map(r => ({ index: r.index, fullName: r.fullName, email: r.email, profileTitle: r.profileTitle, pageEmails: r.pageEmails, vcardEmail: r.vcardEmail, httpStatus: r.httpStatus, error: r.error })),
  generatedAt: new Date().toISOString(),
};
fs.writeFileSync(path.join(outDir, 'summary.json'), JSON.stringify(summary, null, 2) + '\n');
console.log(JSON.stringify(summary, null, 2));