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
        # Set a standard desktop User-Agent to avoid immediate block
        await page.set_extra_http_headers({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        })
        print("Navigating to Amazon search...")
        await page.goto("https://www.amazon.in/s?k=iphone+15", wait_until="domcontentloaded", timeout=20000)
        content = await page.content()
        await browser.close()
        
        soup = BeautifulSoup(content, "lxml")
        print("Page Title:", soup.title.text if soup.title else "None")
        
        # Check if CAPTCHA or Robot check is displayed
        if "Robot Check" in content or "captcha" in content.lower():
            print("Detected Robot Check / CAPTCHA page!")
            # Print a snippet of the page to inspect
            print(content[:1000])
            return
            
        # Find search results
        results = soup.select("div[data-component-type='s-search-result']")
        print(f"Found {len(results)} results via selector div[data-component-type='s-search-result']")
        
        if not results:
            # Try div[data-asin]
            asins = [div for div in soup.find_all("div") if div.get("data-asin")]
            print(f"Found {len(asins)} divs with data-asin attribute.")
            if asins:
                print("First data-asin HTML excerpt:")
                print(str(asins[0])[:800])
        else:
            print("First search result HTML excerpt:")
            print(str(results[0])[:800])

if __name__ == "__main__":
    asyncio.run(main())
