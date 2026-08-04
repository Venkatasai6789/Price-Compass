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
        await page.goto("https://www.flipkart.com/search?q=iphone+15", wait_until="domcontentloaded", timeout=15000)
        content = await page.content()
        await browser.close()
        
        soup = BeautifulSoup(content, "lxml")
        anchors = [a for a in soup.find_all("a") if a.get("href") and "/p/" in a.get("href")]
        print(f"Found {len(anchors)} anchors.")
        
        results = []
        for index, a in enumerate(anchors[:5]):
            results.append({
                "index": index,
                "class": a.get("class"),
                "href": a.get("href"),
                "text": a.get_text(separator=' | ').strip(),
                "inner_tags": [{"name": child.name, "class": child.get("class"), "text": child.text.strip()} 
                               for child in a.find_all() if child.name]
            })
            
        print(json.dumps(results, indent=2))

if __name__ == "__main__":
    asyncio.run(main())
