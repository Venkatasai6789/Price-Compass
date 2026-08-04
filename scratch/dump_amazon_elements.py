import asyncio
import sys
import json
from playwright.async_api import async_playwright
from bs4 import BeautifulSoup

# Reconfigure stdout to use UTF-8
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        await page.set_extra_http_headers({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        })
        await page.goto("https://www.amazon.in/s?k=iphone+15", wait_until="domcontentloaded", timeout=20000)
        content = await page.content()
        await browser.close()
        
        soup = BeautifulSoup(content, "lxml")
        results = soup.select("div[data-component-type='s-search-result']")
        print(f"Found {len(results)} results.")
        
        output = []
        for index, card in enumerate(results[:5]):
            # Try to find elements using the current selectors
            title_el = card.select_one("h2 a span") or card.select_one("h2 a")
            title = title_el.text.strip() if title_el else "NOT_FOUND"
            
            price_el = card.select_one("span.a-price-whole")
            price = price_el.text.strip() if price_el else "NOT_FOUND"
            
            img_el = card.select_one("img.s-image")
            img_src = img_el.get("src") if img_el else "NOT_FOUND"
            
            link_el = card.select_one("h2 a") or card.find("a", class_="a-link-normal")
            href = link_el.get("href") if link_el else "NOT_FOUND"
            
            output.append({
                "index": index,
                "title": title,
                "price": price,
                "img_src": img_src,
                "href": href,
                "all_spans": [span.text.strip() for span in card.find_all("span") if span.text.strip()][:15]
            })
            
        print(json.dumps(output, indent=2))

if __name__ == "__main__":
    asyncio.run(main())
