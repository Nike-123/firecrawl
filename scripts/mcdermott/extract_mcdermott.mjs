#!/usr/bin/env node
/**
 * Meticulous extraction & verification script for:
 * https://www.mcdermottlaw.com/people/?cap=Intellectual+Property
 *
 * Implements:
 * 1. Real Chromium browser (Puppeteer) navigation & full network/XHR/fetch inspection
 * 2. Discovery of DOM structure, embedded JSON/globals, filter controls, and pagination API
 * 3. Exhaustive pagination ("VIEW MORE" / underlying AJAX) until all reported results are retrieved
 * 4. Official IP sub-capability filter membership extraction for accurate classification
 * 5. Profile HTML + vCard fetching with concurrency=3, timeouts, Retry-After & exponential backoff,
 *    checkpointing/resume, HTML-entity decoding, and new URL(href, profileUrl) resolution
 * 6. Compact, complete raw audit preservation (stripping only base64 JPEG photo payloads in vCards)
 */

import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const puppeteerPath = process.env.PUPPETEER_PATH || 'puppeteer';
const puppeteer = require(puppeteerPath);

const TARGET_URL = 'https://www.mcdermottlaw.com/people/?cap=Intellectual+Property';
const OUT_DIR = path.resolve(process.cwd(), 'data/mcdermott');
const RAW_PAGES_DIR = path.join(OUT_DIR, 'raw_pages');
const CHECKPOINT_FILE = path.join(OUT_DIR, 'checkpoint_profiles.json');

const CONCURRENCY = 3;
const HTTP_TIMEOUT_MS = 30000;
const MAX_RETRIES = 4;
const USER_AGENT =
  'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36';

fs.mkdirSync(RAW_PAGES_DIR, { recursive: true });

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function decodeHtmlEntities(str) {
  if (!str) return '';
  return str
    .replace(/&amp;/gi, '&')
    .replace(/&#0*38;/g, '&')
    .replace(/&#x0*26;/gi, '&')
    .replace(/&quot;/gi, '"')
    .replace(/&#0*39;/g, "'")
    .replace(/&#8217;/g, '’')
    .replace(/&#8211;/g, '–')
    .replace(/&#8212;/g, '—')
    .replace(/&nbsp;/gi, ' ');
}

function stripVcardPhoto(vcardRaw) {
  if (!vcardRaw) return { stripped: '', photoBytes: 0 };
  const lines = vcardRaw.split(/\r?\n/);
  const kept = [];
  let inPhoto = false;
  let photoChars = 0;
  for (const line of lines) {
    if (!inPhoto && /^PHOTO[;:]/i.test(line)) {
      inPhoto = true;
      const idx = line.indexOf(':');
      if (idx !== -1) photoChars += line.length - idx - 1;
      kept.push(line.slice(0, idx !== -1 ? idx + 1 : line.length) + '[BASE64_OMITTED]');
      continue;
    }
    if (inPhoto) {
      if (/^[ \t]/.test(line) || (/^[A-Za-z0-9+/=]+$/.test(line.trim()) && !line.includes(':'))) {
        photoChars += line.trim().length;
        continue;
      } else {
        inPhoto = false;
      }
    }
    kept.push(line);
  }
  return { stripped: kept.join('\n'), photoBytes: Math.floor((photoChars * 3) / 4) };
}

function parseVcard(vcardRaw) {
  if (!vcardRaw) return null;
  // RFC 6350 line unfolding
  const unfolded = vcardRaw.replace(/\r?\n[ \t]/g, '');
  const lines = unfolded.split(/\r?\n/);
  const result = {
    valid: /^BEGIN:VCARD/im.test(vcardRaw) && /END:VCARD\s*$/im.test(vcardRaw.trim()),
    n_raw: null,
    n_parts: null,
    fn: null,
    emails: [],
    titles: [],
    orgs: [],
    phones: [],
    addresses: [],
  };

  const unescapeVal = (v) =>
    (v || '')
      .replace(/\\,/g, ',')
      .replace(/\\;/g, ';')
      .replace(/\\n/gi, ' ')
      .replace(/\\\\/g, '\\')
      .trim();

  for (const line of lines) {
    if (!line || /^PHOTO[;:]/i.test(line)) continue;
    const colonIdx = line.indexOf(':');
    if (colonIdx === -1) continue;
    const propPart = line.slice(0, colonIdx);
    const valPart = line.slice(colonIdx + 1);
    const propName = propPart.split(';')[0].trim().toUpperCase();

    if (propName === 'N') {
      result.n_raw = valPart;
      // Split on unescaped semicolons
      const parts = valPart.split(/(?<!\\);/).map(unescapeVal);
      result.n_parts = {
        family: parts[0] || '',
        given: parts[1] || '',
        additional: parts[2] || '',
        prefix: parts[3] || '',
        suffix: parts[4] || '',
      };
    } else if (propName === 'FN') {
      result.fn = unescapeVal(valPart);
    } else if (propName === 'EMAIL') {
      const em = unescapeVal(valPart);
      if (em) result.emails.push(em);
    } else if (propName === 'TITLE' || propName === 'ROLE') {
      const t = unescapeVal(valPart);
      if (t) result.titles.push(t);
    } else if (propName === 'ORG') {
      const o = unescapeVal(valPart);
      if (o) result.orgs.push(o);
    } else if (propName === 'TEL') {
      const p = unescapeVal(valPart);
      if (p) result.phones.push(p);
    } else if (propName === 'ADR') {
      const a = valPart
        .split(/(?<!\\);/)
        .map(unescapeVal)
        .filter(Boolean)
        .join(', ');
      if (a) result.addresses.push(a);
    }
  }
  return result;
}

async function fetchWithRetry(url, options = {}, browserPageFallback = null) {
  let lastErr = null;
  for (let attempt = 1; attempt <= MAX_RETRIES; attempt++) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), HTTP_TIMEOUT_MS);
    try {
      const resp = await fetch(url, {
        redirect: 'follow',
        signal: controller.signal,
        headers: {
          'User-Agent': USER_AGENT,
          Accept:
            options.accept ||
            'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
          'Accept-Language': 'en-US,en;q=0.9',
          ...(options.headers || {}),
        },
      });
      clearTimeout(timer);

      if ([429, 403, 500, 502, 503, 504].includes(resp.status)) {
        const retryAfter = resp.headers.get('retry-after');
        let waitMs = Math.min(2000 * Math.pow(2, attempt - 1), 20000);
        if (retryAfter) {
          const parsedSec = Number(retryAfter);
          if (!Number.isNaN(parsedSec) && parsedSec > 0) {
            waitMs = Math.min(parsedSec * 1000, 30000);
          }
        }
        console.warn(
          `[HTTP ${resp.status}] ${url} (attempt ${attempt}/${MAX_RETRIES}), waiting ${waitMs}ms...`
        );
        if (resp.status === 403 && browserPageFallback && attempt >= 2) {
          console.log(`[Fallback] Using browser context for ${url}`);
          return await browserFetchFallback(browserPageFallback, url);
        }
        await sleep(waitMs);
        continue;
      }

      const text = await resp.text();
      return {
        ok: resp.ok,
        status: resp.status,
        finalUrl: resp.url,
        headers: Object.fromEntries(resp.headers.entries()),
        text,
        via: 'node-fetch',
      };
    } catch (err) {
      clearTimeout(timer);
      lastErr = err;
      const waitMs = Math.min(2000 * Math.pow(2, attempt - 1), 15000);
      console.warn(
        `[Fetch Error] ${url} (attempt ${attempt}/${MAX_RETRIES}): ${err.message}. Waiting ${waitMs}ms...`
      );
      await sleep(waitMs);
    }
  }
  if (browserPageFallback) {
    try {
      return await browserFetchFallback(browserPageFallback, url);
    } catch (fallbackErr) {
      lastErr = fallbackErr;
    }
  }
  throw lastErr || new Error(`Failed to fetch ${url} after ${MAX_RETRIES} attempts`);
}

async function browserFetchFallback(browserPageOnOrigin, url) {
  return await browserPageOnOrigin.evaluate(async (targetUrl) => {
    const controller = new AbortController();
    const t = setTimeout(() => controller.abort(), 30000);
    try {
      const resp = await fetch(targetUrl, {
        credentials: 'same-origin',
        redirect: 'follow',
        signal: controller.signal,
      });
      const text = await resp.text();
      const headers = {};
      resp.headers.forEach((v, k) => {
        headers[k] = v;
      });
      return {
        ok: resp.ok,
        status: resp.status,
        finalUrl: resp.url,
        headers,
        text,
        via: 'browser-same-origin-fetch',
      };
    } finally {
      clearTimeout(t);
    }
  }, url);
}

function extractProfileDataFromHtml(html, profileUrl, finalUrl) {
  // Validate expected content (not Cloudflare challenge or empty 404)
  const isChallenge =
    /Attention Required! \| Cloudflare|Just a moment\.\.\.|cf-browser-verification/i.test(html) &&
    !/<h1/i.test(html);

  // Extract H1 text and any inner spans
  const h1Match = html.match(/<h1[^>]*>([\s\S]*?)<\/h1>/i);
  const h1RawHtml = h1Match ? h1Match[1] : '';
  const h1Spans = [];
  if (h1RawHtml) {
    const spanRe = /<span([^>]*)>([\s\S]*?)<\/span>/gi;
    let m;
    while ((m = spanRe.exec(h1RawHtml)) !== null) {
      h1Spans.push({
        attrs: m[1].trim(),
        text: decodeHtmlEntities(m[2].replace(/<[^>]+>/g, '')).trim(),
      });
    }
  }
  const h1Text = decodeHtmlEntities(
    h1RawHtml.replace(/<\/span>/gi, ' ').replace(/<[^>]+>/g, ' ')
  )
    .replace(/\s+/g, ' ')
    .trim();

  // Extract page <title>
  const titleTagMatch = html.match(/<title[^>]*>([\s\S]*?)<\/title>/i);
  const pageTitle = titleTagMatch
    ? decodeHtmlEntities(titleTagMatch[1].replace(/<[^>]+>/g, '')).trim()
    : '';

  // Extract post_id from body class, shortlink, or vcard link
  let postId = null;
  const bodyClassMatch = html.match(/<body[^>]*class=["']([^"']*postid-(\d+)[^"']*)["']/i);
  if (bodyClassMatch) postId = bodyClassMatch[2];
  if (!postId) {
    const shortlinkMatch = html.match(/rel=["']shortlink["'][^>]*href=["'][^"']*\?p=(\d+)["']/i);
    if (shortlinkMatch) postId = shortlinkMatch[1];
  }

  // Extract vCard link(s)
  const vcardLinks = [];
  const hrefRe = /<a\b[^>]*href=["']([^"']*vcard\.php[^"']*)["'][^>]*>/gi;
  let vm;
  while ((vm = hrefRe.exec(html)) !== null) {
    const rawHref = vm[1];
    const decodedHref = decodeHtmlEntities(rawHref).trim();
    const resolved = new URL(decodedHref, finalUrl || profileUrl).href;
    vcardLinks.push({ rawHref, decodedHref, resolved });
    if (!postId) {
      const pidMatch = resolved.match(/[?&]post_id=(\d+)/i);
      if (pidMatch) postId = pidMatch[1];
    }
  }

  // Extract mailto links AND any @mcdermottlaw.com / @mwe.com / @srz.com emails in HTML/attributes
  const mailtoEmails = new Set();
  const mailtoRe = /href=["']mailto:([^"'?&\s]+)(?:\?[^"']*)?["']/gi;
  let mm;
  while ((mm = mailtoRe.exec(html)) !== null) {
    const decoded = decodeHtmlEntities(decodeURIComponent(mm[1])).trim();
    if (decoded) mailtoEmails.add(decoded);
  }

  const htmlEmails = new Set();
  const emailAttrRe = /([a-zA-Z0-9._%+-]+@(?:mcdermottlaw|mwe|srz)\.com)/gi;
  let em;
  while ((em = emailAttrRe.exec(html)) !== null) {
    const addr = em[1].trim();
    // Ignore generic firm info addresses if any
    if (!/^(info|media|press|privacy|webmaster|recruiting|careers)@/i.test(addr)) {
      htmlEmails.add(addr);
    }
  }

  // Extract tel links
  const phones = [];
  const telRe = /<a\b[^>]*href=["']tel:([^"']+)["'][^>]*>([\s\S]*?)<\/a>/gi;
  let tm;
  while ((tm = telRe.exec(html)) !== null) {
    const txt = decodeHtmlEntities(tm[2].replace(/<[^>]+>/g, '')).trim() || tm[1].trim();
    if (txt && !phones.includes(txt)) phones.push(txt);
  }

  // Extract Capabilities links on profile
  const capabilityLinks = [];
  const capLinkRe = /<a\b[^>]*href=["']([^"']*\/capabilities\/[^"']*)["'][^>]*>([\s\S]*?)<\/a>/gi;
  let cm;
  while ((cm = capLinkRe.exec(html)) !== null) {
    const href = cm[1];
    const label = decodeHtmlEntities(cm[2].replace(/<[^>]+>/g, '')).replace(/\s+/g, ' ').trim();
    // Exclude global nav duplicates if possible by recording unique labels+hrefs; we will also parse the Capabilities section specifically
    if (label && !capabilityLinks.some((c) => c.href === href && c.label === label)) {
      capabilityLinks.push({ label, href });
    }
  }

  // Extract specific sections after H1 (to avoid header navigation noise!)
  const mainHtml = h1Match ? html.slice(h1Match.index) : html;
  // Also cut off footer/disclaimer noise
  const footerIdx = mainHtml.search(/<footer\b|### Disclaimer|id=["']colophon["']/i);
  const bodySlice = footerIdx !== -1 ? mainHtml.slice(0, footerIdx) : mainHtml;

  // Capabilities specifically inside the profile body (after h1, before footer)
  const profileCapabilities = [];
  let pcm;
  const bodyCapRe = /<a\b[^>]*href=["']([^"']*\/capabilities\/[^"']*)["'][^>]*>([\s\S]*?)<\/a>/gi;
  while ((pcm = bodyCapRe.exec(bodySlice)) !== null) {
    const href = pcm[1];
    const label = decodeHtmlEntities(pcm[2].replace(/<[^>]+>/g, '')).replace(/\s+/g, ' ').trim();
    if (label && !profileCapabilities.some((c) => c.href === href && c.label === label)) {
      profileCapabilities.push({ label, href });
    }
  }

  // Plain text of profile body for Areas of Focus / USPTO / Bio verification
  const bodyText = decodeHtmlEntities(
    bodySlice
      .replace(/<script[\s\S]*?<\/script>/gi, ' ')
      .replace(/<style[\s\S]*?<\/style>/gi, ' ')
      .replace(/<[^>]+>/g, ' ')
  )
    .replace(/\s+/g, ' ')
    .trim();

  // Check USPTO admission specifically
  const hasUspto = /Patent and Trademark Office|USPTO/i.test(bodyText);

  return {
    isChallenge,
    hasH1: Boolean(h1Match && h1Text),
    h1Text,
    h1Spans,
    pageTitle,
    postId,
    vcardUrl: vcardLinks.length > 0 ? vcardLinks[0].resolved : null,
    vcardLinks,
    mailtoEmails: [...mailtoEmails],
    htmlEmails: [...htmlEmails],
    phones,
    profileCapabilities,
    hasUspto,
    bodyTextExcerpt: bodyText.slice(0, 6000),
  };
}

async function extractDirectoryListing(page, networkLog, label = 'main') {
  // Dismiss OneTrust cookie banner if visible so it doesn't obscure buttons
  await page.evaluate(() => {
    const btn = document.querySelector('#onetrust-accept-btn-handler');
    if (btn && btn.offsetParent !== null) btn.click();
  });
  await sleep(400);

  // Inspect initial state
  const initialMeta = await page.evaluate(() => {
    const bodyText = document.body.innerText || '';
    const showingMatch = bodyText.match(/Showing\s+([\d,]+)\s+results?/i);
    const reportedTotal = showingMatch ? Number(showingMatch[1].replace(/,/g, '')) : null;

    // Inspect all people links/cards currently in DOM (visible vs hidden)
    const findCards = () => {
      // Find the ordered/unordered list or container holding profile cards
      const anchors = [...document.querySelectorAll('a[href*="/people/"]')].filter((a) => {
        const href = a.getAttribute('href') || '';
        return /^https?:\/\/[^/]+\/people\/[^/?#]+\/?$/i.test(href) || /^\/people\/[^/?#]+\/?$/i.test(href);
      });
      return anchors.map((a) => {
        const li = a.closest('li') || a.parentElement;
        const style = li ? window.getComputedStyle(li) : null;
        const visible = li
          ? style.display !== 'none' && style.visibility !== 'hidden' && li.offsetParent !== null
          : true;
        return {
          href: a.href,
          visible,
          parentTag: li ? li.tagName : null,
          parentClass: li ? li.className : null,
        };
      });
    };

    // Find VIEW MORE button
    const buttons = [...document.querySelectorAll('button, a, div[role="button"], span')].filter(
      (el) => /^\s*view\s+more\s*$/i.test(el.textContent || '')
    );
    const viewMoreInfo = buttons.map((b) => ({
      tag: b.tagName,
      id: b.id,
      className: b.className,
      href: b.getAttribute('href'),
      dataset: { ...b.dataset },
      visible: b.offsetParent !== null && window.getComputedStyle(b).display !== 'none',
      outerHTML: b.outerHTML.slice(0, 500),
    }));

    return {
      url: location.href,
      title: document.title,
      showingText: showingMatch ? showingMatch[0] : null,
      reportedTotal,
      initialAnchorsCount: findCards().length,
      initialVisibleAnchorsCount: findCards().filter((c) => c.visible).length,
      viewMoreInfo,
    };
  });

  console.log(`[${label}] Initial state:`, JSON.stringify(initialMeta, null, 2));

  // Click VIEW MORE until all results are visible or button disappears
  let clickCount = 0;
  let stagnantRounds = 0;
  const clickAudit = [];

  while (clickCount < 60) {
    const stateBefore = await page.evaluate(() => {
      const isPersonSlugHref = (href) =>
        /^https?:\/\/[^/]+\/people\/(?!page\/)[^/?#]+\/?$/i.test(href || '');
      const candidateLists = [...document.querySelectorAll('ol, ul, div')].filter((el) => {
        const directItems = [...el.children].filter((ch) => {
          const a = ch.querySelector('a[href*="/people/"]');
          return a && isPersonSlugHref(a.href);
        });
        return directItems.length >= 2;
      });
      // Pick the list with the most direct person-card children (preferring <ol>/<ul>)
      candidateLists.sort((a, b) => {
        const aIsList = a.tagName === 'OL' || a.tagName === 'UL' ? 1 : 0;
        const bIsList = b.tagName === 'OL' || b.tagName === 'UL' ? 1 : 0;
        if (aIsList !== bIsList) return bIsList - aIsList;
        return b.children.length - a.children.length;
      });
      const peopleList = candidateLists[0] || null;
      const resultItems = peopleList
        ? [...peopleList.children].filter((ch) => {
            const a = ch.querySelector('a[href*="/people/"]');
            return a && isPersonSlugHref(a.href);
          })
        : [];
      const visibleItems = resultItems.filter((li) => {
        const st = window.getComputedStyle(li);
        return st.display !== 'none' && st.visibility !== 'hidden';
      });

      const candidates = [...document.querySelectorAll('button, a')].filter((el) =>
        /^\s*view\s+more\s*$/i.test(el.textContent || '')
      );
      const btn = candidates.find((el) => {
        const st = window.getComputedStyle(el);
        return st.display !== 'none' && st.visibility !== 'hidden' && el.offsetParent !== null;
      });

      return {
        totalLiInDom: resultItems.length,
        visibleLiCount: visibleItems.length,
        hasVisibleViewMore: Boolean(btn),
        btnText: btn ? btn.textContent.trim() : null,
      };
    });

    if (!stateBefore.hasVisibleViewMore) {
      console.log(
        `[${label}] VIEW MORE button no longer visible. visibleLiCount=${stateBefore.visibleLiCount}, totalLiInDom=${stateBefore.totalLiInDom}`
      );
      break;
    }

    const netCountBefore = networkLog.length;
    clickCount++;

    await page.evaluate(() => {
      const candidates = [...document.querySelectorAll('button, a')].filter((el) =>
        /^\s*view\s+more\s*$/i.test(el.textContent || '')
      );
      const btn = candidates.find((el) => {
        const st = window.getComputedStyle(el);
        return st.display !== 'none' && st.visibility !== 'hidden' && el.offsetParent !== null;
      });
      if (btn) {
        btn.scrollIntoView({ block: 'center' });
        btn.click();
      }
    });

    // Wait for either network activity + DOM update or DOM visibility change
    let updated = null;
    for (let w = 0; w < 25; w++) {
      await sleep(350);
      updated = await page.evaluate(() => {
        const isPersonSlugHref = (href) =>
          /^https?:\/\/[^/]+\/people\/(?!page\/)[^/?#]+\/?$/i.test(href || '');
        const candidateLists = [...document.querySelectorAll('ol, ul, div')].filter((el) => {
          const directItems = [...el.children].filter((ch) => {
            const a = ch.querySelector('a[href*="/people/"]');
            return a && isPersonSlugHref(a.href);
          });
          return directItems.length >= 2;
        });
        candidateLists.sort((a, b) => {
          const aIsList = a.tagName === 'OL' || a.tagName === 'UL' ? 1 : 0;
          const bIsList = b.tagName === 'OL' || b.tagName === 'UL' ? 1 : 0;
          if (aIsList !== bIsList) return bIsList - aIsList;
          return b.children.length - a.children.length;
        });
        const peopleList = candidateLists[0] || null;
        const items = peopleList
          ? [...peopleList.children].filter((ch) => {
              const a = ch.querySelector('a[href*="/people/"]');
              return a && isPersonSlugHref(a.href);
            })
          : [];
        const vis = items.filter((li) => {
          const st = window.getComputedStyle(li);
          return st.display !== 'none' && st.visibility !== 'hidden';
        });
        const candidates = [...document.querySelectorAll('button, a')].filter((el) =>
          /^\s*view\s+more\s*$/i.test(el.textContent || '')
        );
        const btn = candidates.find((el) => {
          const st = window.getComputedStyle(el);
          return st.display !== 'none' && st.visibility !== 'hidden' && el.offsetParent !== null;
        });
        return {
          totalLiInDom: items.length,
          visibleLiCount: vis.length,
          hasVisibleViewMore: Boolean(btn),
        };
      });
      if (
        updated.visibleLiCount > stateBefore.visibleLiCount ||
        updated.totalLiInDom > stateBefore.totalLiInDom ||
        !updated.hasVisibleViewMore
      ) {
        // Give 250ms extra settle time
        await sleep(250);
        break;
      }
    }

    const newNetCalls = networkLog.slice(netCountBefore);
    clickAudit.push({
      click: clickCount,
      before: stateBefore.visibleLiCount,
      after: updated ? updated.visibleLiCount : null,
      totalLiInDom: updated ? updated.totalLiInDom : null,
      newNetworkRequests: newNetCalls.map((n) => ({ url: n.url, method: n.method, status: n.status })),
    });
    console.log(
      `[${label}] Click #${clickCount}: visible ${stateBefore.visibleLiCount} -> ${
        updated ? updated.visibleLiCount : '?'
      } (DOM total=${updated ? updated.totalLiInDom : '?'}, newNet=${newNetCalls.length})`
    );

    if (updated && updated.visibleLiCount === stateBefore.visibleLiCount) {
      stagnantRounds++;
      if (stagnantRounds >= 3) {
        console.warn(`[${label}] Stopping after 3 stagnant clicks.`);
        break;
      }
    } else {
      stagnantRounds = 0;
    }
  }

  // Extract all cards in exact source order from the results container
  const extractedListing = await page.evaluate(() => {
    const bodyText = document.body.innerText || '';
    const showingMatch = bodyText.match(/Showing\s+([\d,]+)\s+results?/i);
    const reportedTotal = showingMatch ? Number(showingMatch[1].replace(/,/g, '')) : null;

    const isPersonSlugHref = (href) =>
      /^https?:\/\/[^/]+\/people\/(?!page\/)[^/?#]+\/?$/i.test(href || '');
    const candidateLists = [...document.querySelectorAll('ol, ul, div')].filter((el) => {
      const directItems = [...el.children].filter((ch) => {
        const a = ch.querySelector('a[href*="/people/"]');
        return a && isPersonSlugHref(a.href);
      });
      return directItems.length >= 2;
    });
    candidateLists.sort((a, b) => {
      const aIsList = a.tagName === 'OL' || a.tagName === 'UL' ? 1 : 0;
      const bIsList = b.tagName === 'OL' || b.tagName === 'UL' ? 1 : 0;
      if (aIsList !== bIsList) return bIsList - aIsList;
      return b.children.length - a.children.length;
    });
    const peopleOl = candidateLists[0] || null;

    // Also check if there are any OTHER /people/<slug>/ links outside peopleOl (e.g., featured/ad cards) so we distinguish organic results from recommendations/ads!
    const allPeopleLinks = [...document.querySelectorAll('a[href*="/people/"]')].filter((a) =>
      isPersonSlugHref(a.href)
    );
    const nonOrganicLinks = allPeopleLinks
      .filter((a) => !peopleOl || !peopleOl.contains(a))
      .map((a) => ({
        href: a.href,
        text: a.innerText.replace(/\s+/g, ' ').trim(),
        containerClass: a.parentElement ? a.parentElement.className : '',
      }));

    if (!peopleOl) {
      return { reportedTotal, resultsOlClass: null, cards: [], nonOrganicLinks };
    }

    const items = [...peopleOl.children].filter((ch) => {
      const a = ch.querySelector('a[href*="/people/"]');
      return a && isPersonSlugHref(a.href);
    });
    const cards = items.map((li, idx) => {
      const st = window.getComputedStyle(li);
      const visible = st.display !== 'none' && st.visibility !== 'hidden';
      const anchor = li.querySelector('a[href*="/people/"]');
      const href = anchor ? anchor.href : null;

      // Capture structured child elements inside the card!
      const spans = [...li.querySelectorAll('span, p, div, h2, h3, h4, strong')].map((el) => ({
        tag: el.tagName.toLowerCase(),
        className: el.className || '',
        text: (el.childNodes.length === 1 && el.childNodes[0].nodeType === 3
          ? el.textContent
          : el.innerText || ''
        )
          .replace(/\s+/g, ' ')
          .trim(),
      })).filter((s) => s.text);

      // Extract post_id or data attributes on li / anchor if present
      const liData = { ...li.dataset };
      const anchorData = anchor ? { ...anchor.dataset } : {};

      // Clean full card text lines
      const lines = (li.innerText || '')
        .split('\n')
        .map((s) => s.trim())
        .filter(Boolean);

      return {
        source_rank: idx + 1,
        visible,
        profile_url: href,
        li_id: li.id || null,
        li_class: li.className || null,
        li_data: liData,
        anchor_title: anchor ? anchor.getAttribute('title') : null,
        anchor_data: anchorData,
        lines,
        spans,
        raw_html: li.outerHTML,
      };
    });

    return {
      reportedTotal,
      resultsOlClass: peopleOl.className || null,
      cards,
      nonOrganicLinks,
    };
  });

  return {
    initialMeta,
    clickCount,
    clickAudit,
    ...extractedListing,
  };
}

async function main() {
  console.log('=== Starting McDermott IP Extraction & Verification ===');
  console.log(`Target URL: ${TARGET_URL}`);

  const browser = await puppeteer.launch({
    headless: 'new',
    args: ['--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage'],
  });

  const networkLog = [];
  let savedAjaxCounter = 0;

  try {
    const page = await browser.newPage();
    await page.setViewport({ width: 1440, height: 900 });
    await page.setUserAgent(USER_AGENT);

    page.on('response', async (resp) => {
      try {
        const req = resp.request();
        const rType = req.resourceType();
        const url = resp.url();
        if (['xhr', 'fetch', 'document'].includes(rType) && url.includes('mcdermottlaw.com')) {
          const entry = {
            url,
            method: req.method(),
            resourceType: rType,
            postData: req.postData() || null,
            status: resp.status(),
            contentType: resp.headers()['content-type'] || '',
          };
          if (rType === 'xhr' || rType === 'fetch') {
            const body = await resp.text().catch(() => null);
            if (body) {
              savedAjaxCounter++;
              const ext = entry.contentType.includes('json') ? 'json' : 'txt';
              const fname = `xhr_${String(savedAjaxCounter).padStart(3, '0')}.${ext}`;
              fs.writeFileSync(path.join(RAW_PAGES_DIR, fname), body);
              entry.savedFile = `raw_pages/${fname}`;
              entry.bodyBytes = Buffer.byteLength(body);
            }
          }
          networkLog.push(entry);
        }
      } catch (e) {
        // Ignore detached response errors
      }
    });

    console.log('Navigating to target URL...');
    const mainNavResp = await page.goto(TARGET_URL, {
      waitUntil: 'networkidle2',
      timeout: 60000,
    });
    console.log(`Main navigation HTTP status: ${mainNavResp ? mainNavResp.status() : 'unknown'}`);

    // Inspect script globals & filter structure in the page
    const discoveryDom = await page.evaluate(() => {
      // Inspect window variables related to WP / AJAX / search
      const interestingGlobals = {};
      for (const k of Object.keys(window)) {
        if (/mwe|ajax|wp|search|people|algolia|elastic|facet/i.test(k)) {
          try {
            const v = window[k];
            if (v && typeof v === 'object' && !(v instanceof Element)) {
              interestingGlobals[k] = JSON.parse(JSON.stringify(v));
            } else if (typeof v === 'string' || typeof v === 'number') {
              interestingGlobals[k] = v;
            }
          } catch (_) {
            interestingGlobals[k] = '[unserializable]';
          }
        }
      }

      // Inspect Capabilities filter inputs / links under Intellectual Property
      const filterElements = [];
      const allFilterEls = [
        ...document.querySelectorAll('input, select, option, a, label, li[data-value], [data-cap], [data-slug], [data-taxonomy]'),
      ];
      for (const el of allFilterEls) {
        const txt = (el.textContent || el.value || '').replace(/\s+/g, ' ').trim();
        if (
          /Intellectual Property|Patent Litigation|Patent Portfolio|Trademark|IP Licensing|Trade Secrets/i.test(
            txt
          ) &&
          txt.length < 120
        ) {
          filterElements.push({
            tag: el.tagName.toLowerCase(),
            type: el.getAttribute('type'),
            name: el.getAttribute('name'),
            id: el.id || null,
            value: el.getAttribute('value'),
            href: el.getAttribute('href'),
            className: el.className || null,
            dataset: { ...el.dataset },
            checked: el.checked || false,
            text: txt,
            parentHtml: el.parentElement ? el.parentElement.outerHTML.slice(0, 400) : null,
          });
        }
      }

      return {
        finalUrl: location.href,
        interestingGlobals,
        filterElements: filterElements.slice(0, 80),
      };
    });

    // Extract complete primary population from ?cap=Intellectual+Property
    const mainExtraction = await extractDirectoryListing(page, networkLog, 'IP_MAIN');

    console.log(
      `Primary extraction summary: reportedTotal=${mainExtraction.reportedTotal}, cardsInDom=${mainExtraction.cards.length}, visibleCards=${
        mainExtraction.cards.filter((c) => c.visible).length
      }`
    );

    if (
      !mainExtraction.reportedTotal ||
      mainExtraction.cards.length !== mainExtraction.reportedTotal
    ) {
      console.warn(
        `WARNING: cards.length (${mainExtraction.cards.length}) !== reportedTotal (${mainExtraction.reportedTotal})`
      );
    }

    // Save raw listing cards (without bulky outerHTML duplicated if needed, actually 110 li outerHTMLs is ~150KB total, keep it!)
    fs.writeFileSync(
      path.join(OUT_DIR, 'listing_raw.json'),
      JSON.stringify(
        {
          targetUrl: TARGET_URL,
          extractedAt: new Date().toISOString(),
          reportedTotal: mainExtraction.reportedTotal,
          clickCount: mainExtraction.clickCount,
          clickAudit: mainExtraction.clickAudit,
          nonOrganicLinks: mainExtraction.nonOrganicLinks,
          cards: mainExtraction.cards,
        },
        null,
        2
      )
    );

    // Secondary pass: Extract official McDermott sub-capability memberships under Intellectual Property!
    // Look at how filters work in the DOM so we can trigger each sub-capability cleanly on a fresh page.
    const targetSubcaps = [
      'Patent Litigation',
      'Patent Portfolio Strategy & Counseling',
      'Trademark & Copyright Strategy & Counseling',
      'Trademark, Copyright, & Advertising Litigation',
      'IP Licensing & Transactions',
    ];
    const subcapMemberships = {};

    for (const subcapName of targetSubcaps) {
      const subPage = await browser.newPage();
      try {
        await subPage.setViewport({ width: 1440, height: 900 });
        await subPage.setUserAgent(USER_AGENT);
        await subPage.goto(TARGET_URL, { waitUntil: 'networkidle2', timeout: 60000 });
        await subPage.evaluate(() => {
          const btn = document.querySelector('#onetrust-accept-btn-handler');
          if (btn && btn.offsetParent !== null) btn.click();
        });
        await sleep(300);

        // Open Filters panel if needed and click the sub-capability link/checkbox while unchecking parent or selecting child
        const clickedSubcap = await subPage.evaluate((targetName) => {
          // Find the exact sub-capability anchor or input matching targetName(count)
          const norm = (s) => s.replace(/\(\d[\d,]*\)/g, '').replace(/\s+/g, ' ').trim().toLowerCase();
          const targetNorm = targetName.toLowerCase();

          // Open filter menu first if present
          const filterToggle = [...document.querySelectorAll('a, button')].find((el) =>
            /^\s*Filter\s*$/i.test(el.innerText || el.textContent || '')
          );
          if (filterToggle) filterToggle.click();

          // Find matching anchor/label/input
          const candidates = [...document.querySelectorAll('a, label, input')];
          for (const el of candidates) {
            const txt = norm(el.textContent || el.value || '');
            if (txt === targetNorm) {
              // First clear "Intellectual Property" parent filter if clicking child adds to OR-filter!
              // Wait: let's inspect what clicking child does or check URL/DOM!
              el.click();
              return {
                matchedTag: el.tagName,
                matchedText: (el.textContent || '').trim(),
                outerHTML: el.outerHTML.slice(0, 300),
              };
            }
          }
          return null;
        }, subcapName);

        if (clickedSubcap) {
          // Wait for results to reload / update, or submit filter form if there is an Apply button
          await sleep(1500);
          // Check if URL changed or if there is an Apply/Submit button
          const afterClickInfo = await subPage.evaluate(() => {
            const applyBtn = [...document.querySelectorAll('button, input[type="submit"], a')].find(
              (el) => /^\s*(apply|search|submit|show results)\s*$/i.test(el.innerText || el.value || '')
            );
            if (applyBtn && applyBtn.offsetParent !== null) {
              applyBtn.click();
              return { clickedApply: true, url: location.href };
            }
            return { clickedApply: false, url: location.href };
          });
          if (afterClickInfo.clickedApply) {
            await sleep(2000);
          } else {
            await subPage.waitForNetworkIdle({ idleTime: 800, timeout: 10000 }).catch(() => {});
          }

          // Wait: if parent Intellectual Property (110) remained selected (OR logic -> still 110 results), uncheck Intellectual Property parent so only subcap is active!
          const checkTotal = await subPage.evaluate(() => {
            const m = (document.body.innerText || '').match(/Showing\s+([\d,]+)\s+results?/i);
            return { total: m ? Number(m[1].replace(/,/g, '')) : null, url: location.href };
          });
          console.log(`[Subcap ${subcapName}] After click: total=${checkTotal.total}, url=${checkTotal.url}`);

          if (checkTotal.total === mainExtraction.reportedTotal) {
            // Try removing parent Intellectual Property chip/tag so only subcap remains!
            await subPage.evaluate(() => {
              // Look for active filter chip for "Intellectual Property"
              const chips = [...document.querySelectorAll('li, span, a, button')].filter((el) => {
                const t = (el.textContent || '').replace(/[×x✕]/gi, '').trim();
                return /^Intellectual Property$/i.test(t) && el.children.length <= 2;
              });
              for (const c of chips) {
                const closeBtn = c.querySelector('button, a, span') || c;
                closeBtn.click();
              }
            });
            await sleep(2000);
            await subPage.waitForNetworkIdle({ idleTime: 800, timeout: 10000 }).catch(() => {});
          }

          const subListing = await extractDirectoryListing(
            subPage,
            [],
            `SUBCAP_${subcapName.slice(0, 18)}`
          );
          subcapMemberships[subcapName] = {
            url: subPage.url(),
            reportedTotal: subListing.reportedTotal,
            retrievedCount: subListing.cards.length,
            urls: subListing.cards.map((c) => c.profile_url),
          };
        } else {
          subcapMemberships[subcapName] = { error: 'Element not found in filter DOM' };
        }
      } catch (subErr) {
        console.warn(`[Subcap ${subcapName}] warning: ${subErr.message}`);
        subcapMemberships[subcapName] = { error: subErr.message };
      } finally {
        await subPage.close();
      }
    }

    fs.writeFileSync(
      path.join(OUT_DIR, 'discovery.json'),
      JSON.stringify(
        {
          targetUrl: TARGET_URL,
          discoveryDom,
          networkRequestsCount: networkLog.length,
          networkLog,
          subcapMemberships,
        },
        null,
        2
      )
    );

    // Step 5: Fetch & verify every person's canonical profile page and vCard with concurrency=3 & checkpointing
    let checkpoint = {};
    if (fs.existsSync(CHECKPOINT_FILE)) {
      try {
        checkpoint = JSON.parse(fs.readFileSync(CHECKPOINT_FILE, 'utf8'));
        console.log(`Loaded checkpoint with ${Object.keys(checkpoint).length} completed profiles.`);
      } catch (_) {
        checkpoint = {};
      }
    }

    const cards = mainExtraction.cards;
    console.log(`Fetching profiles and vCards for ${cards.length} records (concurrency=${CONCURRENCY})...`);

    let nextIdx = 0;
    let completedSinceSave = 0;

    async function worker(workerId) {
      while (true) {
        const idx = nextIdx++;
        if (idx >= cards.length) break;
        const card = cards[idx];
        const profileUrl = card.profile_url;

        if (!profileUrl) {
          checkpoint[`rank_${card.source_rank}`] = {
            source_rank: card.source_rank,
            profile_url: null,
            profileFetchOk: false,
            error: 'Missing profile_url on card',
          };
          continue;
        }

        if (checkpoint[profileUrl] && checkpoint[profileUrl].profileFetchOk && checkpoint[profileUrl].vcardFetchOk) {
          continue;
        }

        const record = {
          source_rank: card.source_rank,
          listing_url: profileUrl,
          canonical_url: null,
          profile_http_status: null,
          profile_fetch_via: null,
          profileFetchOk: false,
          profile: null,
          vcard_url: null,
          vcard_http_status: null,
          vcardFetchOk: false,
          vcard_raw_stripped: null,
          vcard_photo_bytes: 0,
          vcard: null,
          errors: [],
        };

        try {
          const profResp = await fetchWithRetry(profileUrl, {}, page);
          record.profile_http_status = profResp.status;
          record.canonical_url = profResp.finalUrl;
          record.profile_fetch_via = profResp.via;

          const parsedProfile = extractProfileDataFromHtml(
            profResp.text,
            profileUrl,
            profResp.finalUrl
          );
          record.profile = parsedProfile;

          if (profResp.ok && !parsedProfile.isChallenge && parsedProfile.hasH1) {
            record.profileFetchOk = true;
          } else {
            record.errors.push(
              `Profile validation failed: status=${profResp.status}, isChallenge=${parsedProfile.isChallenge}, hasH1=${parsedProfile.hasH1}`
            );
          }

          // Fetch vCard if present
          if (parsedProfile.vcardUrl) {
            record.vcard_url = parsedProfile.vcardUrl;
            try {
              const vcResp = await fetchWithRetry(
                parsedProfile.vcardUrl,
                { accept: 'text/vcard,text/x-vcard,*/*;q=0.8' },
                page
              );
              record.vcard_http_status = vcResp.status;
              const { stripped, photoBytes } = stripVcardPhoto(vcResp.text);
              record.vcard_raw_stripped = stripped;
              record.vcard_photo_bytes = photoBytes;
              const parsedVc = parseVcard(vcResp.text);
              record.vcard = parsedVc;
              if (vcResp.ok && parsedVc && parsedVc.valid) {
                record.vcardFetchOk = true;
              } else {
                record.errors.push(
                  `vCard validation failed: status=${vcResp.status}, valid=${parsedVc ? parsedVc.valid : false}`
                );
              }
            } catch (vcErr) {
              record.errors.push(`vCard fetch error: ${vcErr.message}`);
            }
          } else {
            record.errors.push('No vCard link found in profile HTML');
          }
        } catch (profErr) {
          record.errors.push(`Profile fetch error: ${profErr.message}`);
        }

        checkpoint[profileUrl] = record;
        completedSinceSave++;

        if (completedSinceSave >= 10 || idx === cards.length - 1) {
          completedSinceSave = 0;
          fs.writeFileSync(CHECKPOINT_FILE, JSON.stringify(checkpoint, null, 2));
          console.log(
            `[Worker ${workerId}] Checkpointed ${Object.keys(checkpoint).length}/${cards.length} profiles (latest: ${profileUrl})`
          );
        }
      }
    }

    await Promise.all(
      Array.from({ length: CONCURRENCY }, (_, i) => worker(i + 1))
    );

    // Final save of checkpoint + ordered verified raw dataset
    fs.writeFileSync(CHECKPOINT_FILE, JSON.stringify(checkpoint, null, 2));

    const orderedRecords = cards.map((c) => ({
      card: {
        source_rank: c.source_rank,
        visible: c.visible,
        profile_url: c.profile_url,
        li_id: c.li_id,
        li_class: c.li_class,
        li_data: c.li_data,
        anchor_title: c.anchor_title,
        lines: c.lines,
        spans: c.spans,
      },
      verification: checkpoint[c.profile_url] || checkpoint[`rank_${c.source_rank}`] || null,
    }));

    fs.writeFileSync(
      path.join(OUT_DIR, 'people_verified_raw.json'),
      JSON.stringify(
        {
          targetUrl: TARGET_URL,
          extractedAt: new Date().toISOString(),
          reportedTotal: mainExtraction.reportedTotal,
          retrievedCount: orderedRecords.length,
          records: orderedRecords,
        },
        null,
        2
      )
    );

    const okProfiles = orderedRecords.filter((r) => r.verification?.profileFetchOk).length;
    const okVcards = orderedRecords.filter((r) => r.verification?.vcardFetchOk).length;
    console.log(
      `=== Extraction Complete: ${orderedRecords.length}/${mainExtraction.reportedTotal} records | profileOk=${okProfiles} | vcardOk=${okVcards} ===`
    );

    if (orderedRecords.length === 0) {
      process.exit(1);
    }
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  console.error('FATAL ERROR in extract_mcdermott.mjs:', err);
  process.exit(1);
});
