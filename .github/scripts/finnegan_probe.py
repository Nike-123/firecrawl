import json
from playwright.sync_api import sync_playwright

URLS = [
    "https://www.finnegan.com/en/site-search.html",
    "https://www.finnegan.com/en/site-search.html?page=2",
    "https://www.finnegan.com/en/professionals/index.html",
]


def main():
    network = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        def on_response(response):
            try:
                req = response.request
                network.append(
                    {
                        "url": response.url,
                        "status": response.status,
                        "resource_type": req.resource_type,
                        "method": req.method,
                    }
                )
            except Exception:
                pass

        page.on("response", on_response)

        for i, url in enumerate(URLS, start=1):
            page.goto(url, wait_until="domcontentloaded", timeout=90000)
            page.wait_for_timeout(12000)
            html = page.content()
            with open(f"probe_page_{i}.html", "w", encoding="utf-8") as f:
                f.write(html)
            text = page.inner_text("body")
            with open(f"probe_page_{i}.txt", "w", encoding="utf-8") as f:
                f.write(text)
            scripts = page.eval_on_selector_all("script[src]", "els => els.map(e => e.src)")
            with open(f"probe_page_{i}_scripts.json", "w", encoding="utf-8") as f:
                json.dump(scripts, f, indent=2)
            print(f"page {i}: {len(html)} chars, {len(scripts)} scripts", flush=True)

        browser.close()

    with open("probe_network.json", "w", encoding="utf-8") as f:
        json.dump(network, f, indent=2)


if __name__ == "__main__":
    main()