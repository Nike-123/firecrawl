import json
import re
import time
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

BASE = "https://www.finnegan.com/en/site-search.html"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
}
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@finnegan\.com")


def extract_page(html, page_url):
    soup = BeautifulSoup(html, "html.parser")
    records = []
    seen = set()
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        if "/en/professionals/" not in href:
            continue
        if href.rstrip("/").endswith("/professionals/index.html"):
            continue
        if href.rstrip("/").endswith("/professionals"):
            continue
        name = a.get_text(" ", strip=True)
        if not name or name == "Our Professionals":
            continue
        full_url = urljoin(page_url, href)
        if full_url in seen:
            continue
        seen.add(full_url)

        email = None
        container = a
        for _ in range(6):
            container = container.parent
            if container is None:
                break
            text = container.get_text(" ", strip=True)
            matches = EMAIL_RE.findall(text)
            if len(matches) == 1:
                email = matches[0]
                break
            if len(matches) > 1:
                # Choose the closest email in the container text.
                email = matches[0]
                break
        records.append({"name": name, "email": email, "profile_url": full_url})
    return records


def main():
    all_records = []
    page_counts = {}
    session = requests.Session()
    for page in range(1, 68):
        url = BASE if page == 1 else f"{BASE}?page={page}"
        resp = session.get(url, headers=HEADERS, timeout=60)
        print(f"page {page}: HTTP {resp.status_code}, {len(resp.text)} bytes", flush=True)
        if page in (1, 2, 67):
            with open(f"finnegan_page_{page}.html", "w", encoding="utf-8") as f:
                f.write(resp.text)
        resp.raise_for_status()
        if page in (1, 2, 67):
            with open(f"finnegan_page_{page}.html", "w", encoding="utf-8") as f:
                f.write(resp.text)
        records = extract_page(resp.text, url)
        page_counts[page] = len(records)
        print(f"page {page}: {len(records)} records", flush=True)
        all_records.extend(records)
        time.sleep(0.4)

    # Dedupe by profile URL while preserving order.
    deduped = []
    seen = set()
    duplicates = []
    for rec in all_records:
        key = rec["profile_url"]
        if key in seen:
            duplicates.append(rec)
            continue
        seen.add(key)
        deduped.append(rec)

    missing_email = [r for r in deduped if not r["email"]]
    print("total raw:", len(all_records))
    print("total unique:", len(deduped))
    print("duplicates:", len(duplicates))
    print("missing email:", len(missing_email))
    print("page counts:", page_counts)

    with open("finnegan_professionals.json", "w", encoding="utf-8") as f:
        json.dump(
            {
                "total_raw": len(all_records),
                "total_unique": len(deduped),
                "duplicates": duplicates,
                "missing_email": missing_email,
                "page_counts": page_counts,
                "records": deduped,
            },
            f,
            ensure_ascii=False,
            indent=2,
        )


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback

        with open("finnegan_error.log", "w", encoding="utf-8") as f:
            f.write(traceback.format_exc())
        raise