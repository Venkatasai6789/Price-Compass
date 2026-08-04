import asyncio
import sys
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
        if results:
            print("First result HTML structure:")
            # print it cleanly formatted
            print(results[0].prettify()[:4000])

if __name__ == "__main__":
    asyncio.run(main())
