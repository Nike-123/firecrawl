import time

import requests

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36",
    "Accept": "text/plain",
}


def main():
    for page in (1, 2, 3, 67):
        url = f"https://r.jina.ai/https://www.finnegan.com/en/site-search.html?page={page}"
        resp = requests.get(url, headers=HEADERS, timeout=120)
        print(f"page {page}: HTTP {resp.status_code}, {len(resp.text)} chars", flush=True)
        with open(f"jina_page_{page}.txt", "w", encoding="utf-8") as f:
            f.write(resp.text)
        time.sleep(2)


if __name__ == "__main__":
    main()