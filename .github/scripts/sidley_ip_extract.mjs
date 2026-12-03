import fs from 'node:fs';

const outDir = 'sidley';
fs.mkdirSync(outDir, { recursive: true });
const ua = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36';
const listingUrl = 'https://www.sidley.com/en/people?q=intellectual%20property&cq=%40alltemplates%3D%3D(768E5951B28C42C2B2B944EEADE23F38)&numberOfResults=96';

const pageRes = await fetch(listingUrl, {
  headers: { 'user-agent': ua, accept: 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8', 'accept-language': 'en-US,en;q=0.9' },
  redirect: 'follow',
  signal: AbortSignal.timeout(120000),
});
const html = await pageRes.text();
fs.writeFileSync(`${outDir}/people.html`, html);
console.log('page', pageRes.status, html.length);
if (!pageRes.ok) throw new Error(`Sidley page failed: HTTP ${pageRes.status}`);
const token = html.match(/"coveoAccessToken":"([^"]+)"/)?.[1];
const org = html.match(/"coveoOrgId":"([^"]+)"/)?.[1] || 'sidleyaustincloud';
if (!token) throw new Error('Coveo access token not found in public page');
const endpoint = `https://${org}.org.coveo.com/rest/search/v2?organizationId=${org}`;
console.log('Coveo org', org, 'token found', token.length);

// Reproduce the rendered search request captured in sidley/browser/requests.json.
const base = {
  locale: 'en-US',
  debug: false,
  tab: 'default',
  referrer: null,
  timezone: 'UTC',
  cq: '@alltemplates==(768E5951B28C42C2B2B944EEADE23F38)',
  dq: '@titlecf=\\"intellectual property\\"*',
  context: { language: 'en', source: 'Coveo_web_index - SIDLEYAUST_SC103U0_LB' },
  fieldsToInclude: [
    'author', 'language', 'urihash', 'objecttype', 'collection', 'source', 'permanentid',
    'alltemplates', 'titlecf', 'searchimage', 'imageurl', 'displayz32xdate', 'date', 'datesort',
    'formatteddate', 'imagealt', 'contenttag', 'contenttype', 'shortz32xdescription', 'abstract',
    'desc', 'urllink', 'z95xid', 'firstz32xname', 'officeslinks', 'email', 'phone',
    'phonez32x2', 'phonez32x3', 'phonez32x4', 'officesz32xlinks', 'photoz32xconsent',
    'spokenz32xlanguages', 'prefiz120x', 'middlez32xname', 'lastz32xname', 'suffiz120x',
    'maidenz32xname', 'notz32xadmittedz32xtoz32xpracticez32xdisclaimer', 'titlename',
    'levelz32xoverride', 'hidez32xlevel', 'attachmentredirecturl', 'translatedprofessionalname',
    'associationstitles', 'servicestitles', 'officestitles', 'educationtitles', 'admissiontitles',
    'sectiontitle',
  ],
  q: 'intellectual property',
  enableQuerySyntax: false,
  searchHub: 'PeopleLanding jss',
  sortCriteria: 'relevancy',
  enableDidYouMean: false,
};

async function search(firstResult, numberOfResults) {
  const body = { ...base, numberOfResults, firstResult };
  let lastError;
  for (let attempt = 1; attempt <= 4; attempt++) {
    try {
      const res = await fetch(endpoint, {
        method: 'POST',
        headers: {
          authorization: `Bearer ${token}`,
          'content-type': 'application/json',
          accept: 'application/json',
          origin: 'https://www.sidley.com',
          referer: listingUrl,
          'user-agent': ua,
        },
        body: JSON.stringify(body),
        signal: AbortSignal.timeout(120000),
      });
      const text = await res.text();
      if (!res.ok) throw new Error(`HTTP ${res.status}: ${text.slice(0, 500)}`);
      const json = JSON.parse(text);
      if (typeof json.totalCount !== 'number' || !Array.isArray(json.results)) throw new Error('Malformed Coveo response');
      return json;
    } catch (e) {
      lastError = e;
      console.log(`attempt ${attempt} firstResult=${firstResult}:`, e.message);
      await new Promise(r => setTimeout(r, attempt * 1500));
    }
  }
  throw lastError;
}

const first = await search(0, 100);
console.log('totalCount', first.totalCount, 'first page', first.results.length);
const all = [...first.results];
for (let firstResult = 100; firstResult < first.totalCount; firstResult += 100) {
  const page = await search(firstResult, Math.min(100, first.totalCount - firstResult));
  console.log('page', firstResult, page.results.length);
  all.push(...page.results);
}
console.log('retrieved', all.length);
fs.writeFileSync(`${outDir}/coveo-all.json`, JSON.stringify(all, null, 2) + '\n');

const rows = all.map((r, i) => {
  const raw = r.raw || {};
  return {
    index: i + 1,
    fullName: raw.titlecf || r.title?.replace(/\s*\|\s*People\s*\|\s*Sidley Austin LLP\s*$/i, '').trim() || '',
    firstRaw: raw.firstz32xname || '',
    middleRaw: raw.middlez32xname || '',
    lastRaw: raw.lastz32xname || '',
    prefixRaw: raw.prefiz120x || '',
    suffixRaw: raw.suffiz120x || '',
    email: (raw.email || '').trim().toLowerCase(),
    title: raw.titlename || '',
    offices: raw.officestitles || [],
    services: raw.servicestitles || [],
    profileUrl: r.clickUri || '',
    permanentId: raw.permanentid || '',
    siteName: raw.z95xid || '',
  };
});
const unique = [...new Map(rows.map(r => [r.permanentId || r.profileUrl, r])).values()];
const emails = unique.map(r => r.email).filter(Boolean);
const duplicates = values => [...new Set(values.filter((v, i) => values.indexOf(v) !== i))];
const summary = {
  listingUrl,
  endpoint,
  sourceTotalCount: first.totalCount,
  retrievedCount: all.length,
  uniquePeople: unique.length,
  withEmail: emails.length,
  missingEmails: unique.filter(r => !r.email).map(r => ({ index: r.index, fullName: r.fullName, profileUrl: r.profileUrl })),
  nonSidleyEmails: unique.filter(r => r.email && !r.email.endsWith('@sidley.com')).map(r => ({ index: r.index, email: r.email })),
  duplicateEmails: duplicates(emails),
  duplicateNames: duplicates(unique.map(r => r.fullName.toLowerCase())),
  nameFields: {
    withMiddle: unique.filter(r => r.middleRaw).length,
    withPrefix: unique.filter(r => r.prefixRaw).length,
    withSuffix: unique.filter(r => r.suffixRaw).length,
    missingFirst: unique.filter(r => !r.firstRaw).length,
    missingLast: unique.filter(r => !r.lastRaw).length,
  },
  generatedAt: new Date().toISOString(),
};
fs.writeFileSync(`${outDir}/rows.json`, JSON.stringify(unique, null, 2) + '\n');
fs.writeFileSync(`${outDir}/summary.json`, JSON.stringify(summary, null, 2) + '\n');
console.log(JSON.stringify(summary, null, 2));
console.log('sample', unique.slice(0, 5));
console.log('last', unique.slice(-5));