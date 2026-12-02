import { mkdirSync, writeFileSync } from "node:fs";

const ENDPOINT = "https://www.jonesday.com/coveo/rest/search/v2";
const PAGE_SIZE = 100;

const baseParams = {
  q: "",
  numberOfResults: String(PAGE_SIZE),
  fieldsToInclude: JSON.stringify(["title", "resultz95xemail", "z95xname"]),
  excerptLength: "0",
  firstSentencesLength: "0",
  summaryLength: "0",
  sortCriteria: "@fieldz95xlevelsort ascending",
  enableDuplicateFiltering: "true",
  filterField: "permanentid",
  aq: '@facetz95xpractice=="Intellectual Property" AND @z95xtemplatename=="Lawyer"',
  cq: '@z95xdatabase=="web"',
};

async function fetchPage(firstResult) {
  const url = `${ENDPOINT}?${new URLSearchParams({
    ...baseParams,
    firstResult: String(firstResult),
  })}`;
  const response = await fetch(url, {
    headers: {
      accept: "application/json",
      "user-agent":
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36",
    },
  });
  if (!response.ok) {
    throw new Error(
      `Coveo request failed (${response.status}) for firstResult=${firstResult}: ${await response.text()}`
    );
  }
  return response.json();
}

function normalizeEmail(value) {
  if (Array.isArray(value)) return value[0] ?? "";
  return value ?? "";
}

const firstPage = await fetchPage(0);
const totalCount = firstPage.totalCount;
const results = [...(firstPage.results ?? [])];

for (let firstResult = PAGE_SIZE; firstResult < totalCount; firstResult += PAGE_SIZE) {
  const page = await fetchPage(firstResult);
  results.push(...(page.results ?? []));
}

const rows = results.map((result, index) => ({
  index: index + 1,
  fullName: result.title ?? "",
  displayName: result.raw?.z95xname ?? "",
  email: normalizeEmail(result.raw?.resultz95xemail),
  profileUrl: (result.clickUri ?? "")
    .replace("https://jonesday.admin.onenorth.com", "https://www.jonesday.com")
    .replace("http://localhost:10610", "https://www.jonesday.com"),
  isRecommendation: Boolean(result.isRecommendation),
  isTopResult: Boolean(result.isTopResult),
}));

mkdirSync("out", { recursive: true });
writeFileSync(
  "out/jonesday_ip_raw.json",
  JSON.stringify({ totalCount, retrievedCount: results.length, results }, null, 2)
);
writeFileSync(
  "out/jonesday_ip_debug.json",
  JSON.stringify(
    {
      totalCount,
      retrievedCount: results.length,
      recommendations: results.filter((r) => r.isRecommendation).length,
      topResults: results.filter((r) => r.isTopResult).length,
      flagged: results
        .filter((r) => r.isRecommendation || r.isTopResult)
        .map((r) => ({ title: r.title, email: r.raw?.resultz95xemail, isRecommendation: r.isRecommendation, isTopResult: r.isTopResult })),
      rows: rows.map(({ index, fullName, displayName, email, isRecommendation, isTopResult }) => ({ index, fullName, displayName, email, isRecommendation, isTopResult })),
    },
    null,
    2
  )
);
writeFileSync("out/jonesday_ip_rows.json", JSON.stringify(rows, null, 2));

const escapeCsv = (value) => `"${String(value).replaceAll('"', '""')}"`;
writeFileSync(
  "out/jonesday_ip.csv",
  [
    ["Full Name", "Email", "Profile URL"].map(escapeCsv).join(","),
    ...rows.map((row) =>
      [row.fullName, row.email, row.profileUrl].map(escapeCsv).join(",")
    ),
  ].join("\n")
);

console.log(`totalCount=${totalCount}`);
console.log(`retrievedCount=${results.length}`);
console.log(`missingEmail=${rows.filter((row) => !row.email).length}`);
console.log(`duplicateEmails=${rows.length - new Set(rows.map((row) => row.email)).size}`);
console.log(rows.slice(0, 10));