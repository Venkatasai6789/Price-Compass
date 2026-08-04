import asyncio
from playwright.async_api import async_playwright
from bs4 import BeautifulSoup

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        print("Navigating to Flipkart search...")
        await page.goto("https://www.flipkart.com/search?q=iphone+15", wait_until="domcontentloaded", timeout=15000)
        content = await page.content()
        await browser.close()
        
        soup = BeautifulSoup(content, "lxml")
        
        # Print some sample links
        anchors = [a for a in soup.find_all("a") if a.get("href") and "/p/" in a.get("href")]
        print(f"Found {len(anchors)} product anchors.")
        if anchors:
            a = anchors[0]
            print("Anchor tag HTML excerpt:")
            print(str(a)[:500])
            print("Anchor child text content:")
            print(a.get_text(separator=' | '))

if __name__ == "__main__":
    asyncio.run(main())
