import fs from 'node:fs';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const puppeteer = require(process.env.PUPPETEER_PATH || '/tmp/browser/node_modules/puppeteer');

const OUT = 'foleyhoag';
fs.mkdirSync(`${OUT}/probe`, { recursive: true });
fs.mkdirSync(`${OUT}/directory`, { recursive: true });
fs.mkdirSync(`${OUT}/landing`, { recursive: true });
fs.mkdirSync(`${OUT}/profiles`, { recursive: true });

// The 11 areas listed on https://foleyhoag.com/industries-practices/intellectual-property/
// plus "Licensing & Strategic Alliances", which is a separate directory practice term.
const PRACTICES = [
  'Patent Prosecution, Strategy & Management',
  'Patent Litigation',
  'Trade Secret Litigation',
  'Trademark, Copyright & Unfair Competition',
  'Trademark, Copyright & Unfair Competition Litigation',
  'PTAB Proceedings',
  'Licensing & Strategic Transactions',
  'Licensing & Strategic Alliances',
  'Advertising & Marketing Counseling',
  'Advertising & Marketing Litigation',
  'Royalty Monetization',
  'Sports & Entertainment',
];

const LANDINGS = {
  'Patent Prosecution, Strategy & Management': '/industries-practices/patent-prosecution-strategy-management/',
  'Patent Litigation': '/industries-practices/patent-litigation/',
  'Trade Secret Litigation': '/industries-practices/trade-secret-litigation/',
  'Trademark, Copyright & Unfair Competition': '/industries-practices/trademark,-copyright-unfair-competition/',
  'Trademark, Copyright & Unfair Competition Litigation':
    '/industries-practices/intellectual-property-litigation/trademark-copyright-unfair-competition-litigation/',
  'PTAB Proceedings': '/industries-practices/intellectual-property-litigation/ptab-proceedings/',
  'Licensing & Strategic Transactions': '/industries-practices/licensing-strategic-transactions/',
  'Licensing & Strategic Alliances': '/industries-practices/licensing-strategic-alliances/',
  'Advertising & Marketing Counseling': '/industries-practices/advertising-marketing-counseling/',
  'Advertising & Marketing Litigation': '/industries-practices/intellectual-property-litigation/advertising-marketing-litigation/',
  'Royalty Monetization': '/industries-practices/royalty-monetization/',
  'Sports & Entertainment': '/industries-practices/sports-entertainment/',
};

const ORIGIN = 'https://foleyhoag.com';
const slugify = s =>
  s.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 60);
const practiceParam = p => p.replace(/&/g, '%26').replace(/ /g, '+');

const sleep = ms => new Promise(r => setTimeout(r, ms));
const clean = s => (s || '').replace(/\s+/g, ' ').trim();

// Extract every attorney card on the page, marking whether it appears before the
// generic "Executive Committee" / "Business Services Leadership" sections.
const CARD_EXTRACTOR = () => {
  const clean = s => (s || '').replace(/\s+/g, ' ').trim();
  const headingText = el => clean(el.innerText);
  const anchors = [...document.querySelectorAll('a[href*="/people/"]')].filter(a => {
    const m = new URL(a.href, location.href).pathname.match(/^\/people\/([a-z0-9][a-z0-9\-]*)\/?$/i);
    return !!m;
  });
  const sectionHeads = [...document.querySelectorAll('h1,h2,h3,h4,h5,h6')].filter(h =>
    /^(Executive Committee|Business Services Leadership)$/.test(headingText(h))
  );
  const beforeSection = el => {
    for (const h of sectionHeads) {
      // h follows el  =>  el is after the section heading
      if (h.compareDocumentPosition(el) & Node.DOCUMENT_POSITION_FOLLOWING) return false;
    }
    return true;
  };
  const cardOf = el => {
    let n = el;
    while (n && n !== document.body) {
      if (n.querySelector && n.querySelector('a[href^="mailto:"]')) return n;
      n = n.parentElement;
    }
    return el.parentElement || el;
  };
  const out = [];
  for (const a of anchors) {
    const profileUrl = new URL(a.href, location.href).href.split('#')[0];
    const card = cardOf(a);
    const lines = (card.innerText || '').split('\n').map(clean).filter(Boolean);
    const mail = card.querySelector('a[href^="mailto:"]');
    const tel = card.querySelector('a[href^="tel:"]');
    const nameLink = [...card.querySelectorAll('a[href*="/people/"]')].find(x => {
      const t = clean(x.innerText);
      return t && t.length > 3 && !/^https?:/.test(t) && !/foleyhoag\.com/.test(t);
    });
    const name = clean(nameLink ? nameLink.innerText : a.innerText);
    let title = '';
    let office = '';
    const idx = name ? lines.findIndex(l => l === name) : -1;
    if (idx >= 0) {
      title = lines[idx + 1] || '';
      office = lines[idx + 2] || '';
    }
    out.push({
      name,
      title,
      office,
      phone: clean(tel ? tel.innerText : ''),
      email: mail ? mail.getAttribute('href').replace(/^mailto:/i, '').split('?')[0].trim().toLowerCase() : '',
      profileUrl,
      inResults: beforeSection(card),
      cardText: clean(card.innerText),
      lines,
    });
  }
  // de-duplicate on profile url, keeping the richest record
  const byUrl = new Map();
  for (const c of out) {
    const prev = byUrl.get(c.profileUrl);
    if (!prev) { byUrl.set(c.profileUrl, c); continue; }
    const score = r => (r.name ? 2 : 0) + (r.email ? 2 : 0) + (r.title ? 1 : 0) + (r.phone ? 1 : 0);
    if (score(c) > score(prev)) byUrl.set(c.profileUrl, c);
  }
  const pagerText = clean([...document.querySelectorAll('*')]
    .filter(el => el.children.length === 0 && /\d+\s+of\s+\d+/i.test(el.innerText || ''))
    .map(el => clean(el.innerText)).join(' | '));
  const noResults = /Sorry, no results could be found/i.test(document.body.innerText || '');
  return { cards: [...byUrl.values()], pagerText, noResults };
};

const browser = await puppeteer.launch({
  headless: true,
  args: ['--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage', '--disable-blink-features=AutomationControlled'],
});
const page = await browser.newPage();
await page.setViewport({ width: 1444, height: 1400 });
await page.setUserAgent(
  'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
);
page.setDefaultNavigationTimeout(120000);

async function open(url) {
  for (let attempt = 1; attempt <= 4; attempt++) {
    try {
      const resp = await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 120000 });
      await sleep(1600);
      const title = await page.title();
      if (resp && resp.status() >= 500) throw new Error('status ' + resp.status());
      return { resp, title };
    } catch (err) {
      console.log(`  retry ${attempt} ${url}: ${err.message}`);
      await sleep(2500 * attempt);
    }
  }
  return { resp: null, title: '' };
}

// Click the "Load More" widget until the results stop growing.
async function expandAll(maxRounds = 20) {
  let rounds = 0;
  for (;;) {
    const before = await page.evaluate(() => document.querySelectorAll('a[href*="/people/"]').length);
    const clicked = await page.evaluate(() => {
      const clean = s => (s || '').replace(/\s+/g, ' ').trim();
      const btns = [...document.querySelectorAll('a,button,span,div')].filter(el => {
        const t = clean(el.innerText);
        if (t !== 'Load More') return false;
        return el.offsetParent !== null;
      });
      if (!btns.length) return false;
      btns[0].click();
      return true;
    });
    if (!clicked) break;
    rounds++;
    await sleep(2200);
    const after = await page.evaluate(() => document.querySelectorAll('a[href*="/people/"]').length);
    if (after === before) {
      // one more chance in case the widget needed a second tap
      const again = await page.evaluate(() => {
        const clean = s => (s || '').replace(/\s+/g, ' ').trim();
        const btns = [...document.querySelectorAll('a,button,span,div')].filter(el => {
          const t = clean(el.innerText);
          return t === 'Load More' && el.offsetParent !== null;
        });
        if (!btns.length) return false;
        btns[0].click();
        return true;
      });
      if (!again) break;
      await sleep(2200);
      const after2 = await page.evaluate(() => document.querySelectorAll('a[href*="/people/"]').length);
      if (after2 === after) break;
    }
    if (rounds >= maxRounds) break;
  }
  return rounds;
}

const summary = { practices: {}, landings: {}, errors: [] };

// ---------------------------------------------------------------- directory
for (const practice of PRACTICES) {
  const key = slugify(practice);
  const file = `${OUT}/directory/${key}.json`;
  const url = `${ORIGIN}/people/?practice=${practiceParam(practice)}`;
  console.log(`\n=== ${practice} ===`);
  const { resp, title } = await open(url);
  if (!resp) { summary.errors.push({ practice, stage: 'open', url }); continue; }
  const html = await page.content();
  const rounds = await expandAll();
  const extracted = await page.evaluate(CARD_EXTRACTOR);
  const results = extracted.cards.filter(c => c.inResults);
  const excluded = extracted.cards.filter(c => !c.inResults);
  fs.writeFileSync(file, JSON.stringify({
    practice, url, httpStatus: resp.status(), title, loadMoreRounds: rounds,
    pagerText: extracted.pagerText, noResults: extracted.noResults,
    results, excludedLeadership: excluded.map(c => ({ name: c.name, profileUrl: c.profileUrl })),
  }, null, 2));
  summary.practices[practice] = {
    url, httpStatus: resp.status(), loadMoreRounds: rounds,
    pagerText: extracted.pagerText, noResults: extracted.noResults,
    resultCount: results.length, leadershipCount: excluded.length,
    names: results.map(r => r.name),
  };
  console.log(`  status=${resp.status()} rounds=${rounds} pager=${JSON.stringify(extracted.pagerText)} results=${results.length} leadership=${excluded.length}`);

  // save one representative page as raw evidence
  if (!fs.existsSync(`${OUT}/probe/directory-${key}.html`)) {
    fs.writeFileSync(`${OUT}/probe/directory-${key}.html`, html);
  }
}

// ------------------------------------------------------- letter enumeration
const LETTERS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ';
for (const practice of PRACTICES) {
  const key = slugify(practice);
  const file = `${OUT}/directory/${key}-letters.json`;
  const results = [];
  for (const letter of LETTERS) {
    const url = `${ORIGIN}/people/?practice=${practiceParam(practice)}&letter=${letter}`;
    const { resp } = await open(url);
    if (!resp) { summary.errors.push({ practice, letter, stage: 'open' }); continue; }
    await expandAll(8);
    const extracted = await page.evaluate(CARD_EXTRACTOR);
    const people = extracted.cards.filter(c => c.inResults);
    results.push({ letter, pagerText: extracted.pagerText, noResults: extracted.noResults, people });
    console.log(`  ${practice} letter=${letter} -> ${people.length} (${extracted.pagerText})`);
  }
  fs.writeFileSync(file, JSON.stringify({ practice, letters: results }, null, 2));
}

// ------------------------------------------------------------ landing pages
for (const [practice, path] of Object.entries(LANDINGS)) {
  const key = slugify(practice);
  const url = `${ORIGIN}${path}`;
  const { resp, title } = await open(url);
  if (!resp) { summary.errors.push({ practice, stage: 'landing', url }); continue; }
  const html = await page.content();
  const data = await page.evaluate(() => {
    const clean = s => (s || '').replace(/\s+/g, ' ').trim();
    const people = [...new Set([...document.querySelectorAll('a[href*="/people/"]')]
      .map(a => new URL(a.href, location.href).href.split('#')[0])
      .filter(u => /\/people\/[a-z0-9][a-z0-9\-]*\/?$/i.test(new URL(u).pathname)))];
    return { people, body: (document.body.innerText || '').slice(0, 40000) };
  });
  fs.writeFileSync(`${OUT}/landing/${key}.json`, JSON.stringify({ practice, url, httpStatus: resp.status(), title, ...data }, null, 2));
  if (!fs.existsSync(`${OUT}/probe/landing-${key}.html`)) fs.writeFileSync(`${OUT}/probe/landing-${key}.html`, html);
  summary.landings[practice] = { url, httpStatus: resp.status(), people: data.people.length };
  console.log(`landing ${practice}: ${data.people.length} people links`);
}

// ------------------------------------------------------- profile pages
const profileUrls = new Set();
for (const practice of PRACTICES) {
  const file = `${OUT}/directory/${slugify(practice)}.json`;
  if (!fs.existsSync(file)) continue;
  const data = JSON.parse(fs.readFileSync(file, 'utf8'));
  for (const r of data.results || []) if (r.profileUrl) profileUrls.add(r.profileUrl);
}
for (const [practice, path] of Object.entries(LANDINGS)) {
  const file = `${OUT}/landing/${slugify(practice)}.json`;
  if (!fs.existsSync(file)) continue;
  const data = JSON.parse(fs.readFileSync(file, 'utf8'));
  for (const u of data.people || []) profileUrls.add(u);
}
console.log(`\nprofiles to fetch: ${profileUrls.size}`);

const profileList = [...profileUrls];
const profiles = [];
for (let i = 0; i < profileList.length; i++) {
  const url = profileList[i];
  const { resp } = await open(url);
  if (!resp) { summary.errors.push({ url, stage: 'profile' }); continue; }
  const slug = new URL(url).pathname.split('/').filter(Boolean).pop();
  const data = await page.evaluate(() => {
    const clean = s => (s || '').replace(/\s+/g, ' ').trim();
    const body = document.body.innerText || '';
    const emails = [...new Set([...document.querySelectorAll('a[href^="mailto:"]')]
      .map(a => a.getAttribute('href').replace(/^mailto:/i, '').split('?')[0].trim().toLowerCase()))];
    const phones = [...new Set([...document.querySelectorAll('a[href^="tel:"]')]
      .map(a => clean(a.innerText)))];
    const headings = [...document.querySelectorAll('h1,h2,h3,h4,h5,h6')].map(h => clean(h.innerText)).filter(Boolean);
    return {
      h1: clean(document.querySelector('h1')?.innerText),
      emails, phones, headings,
      body: body.slice(0, 16000),
      bodyLength: body.length,
    };
  });
  profiles.push({ url, slug, ...data });
  fs.writeFileSync(`${OUT}/profiles/${slug}.json`, JSON.stringify({ url, ...data }, null, 2));
  if (i % 10 === 0) console.log(`  profile ${i + 1}/${profileList.length} ${slug}`);
}
fs.writeFileSync(`${OUT}/profiles-index.json`, JSON.stringify(profiles.map(p => ({ url: p.url, slug: p.slug, h1: p.h1, emails: p.emails, phones: p.phones })), null, 2));

// ------------------------------------------------------------------- vocab
{
  const { resp } = await open(`${ORIGIN}/people/`);
  const vocab = await page.evaluate(() => {
    const clean = s => (s || '').replace(/\s+/g, ' ').trim();
    const groups = {};
    for (const sel of document.querySelectorAll('select')) {
      const name = sel.name || sel.id || '';
      const opts = [...sel.options].map(o => clean(o.textContent)).filter(Boolean);
      if (opts.length > 3) groups[name] = opts;
    }
    return groups;
  });
  fs.writeFileSync(`${OUT}/facet-vocabulary.json`, JSON.stringify(vocab, null, 2));
  console.log('facet vocabulary keys:', Object.keys(vocab).join(', '));
}

fs.writeFileSync(`${OUT}/summary.json`, JSON.stringify(summary, null, 2));
console.log('\nDONE');
await browser.close();

// nudge to trigger workflow registration
