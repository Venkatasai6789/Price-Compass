import os
import urllib.parse
from typing import List, Dict, Any, Optional
from bs4 import BeautifulSoup
from scrapers.base import BaseScraper
from scrapers.strategies import merge_strategies
from core.normalizer import normalize_product

class MeeshoScraper(BaseScraper):
    def __init__(self):
        super().__init__("Meesho")
        self.search_url_tpl = "https://meesho.com/search?q={query}&searchType=text"

    async def search(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        # Real scraper
        from playwright.async_api import async_playwright
        results = []
        try:
            self.apply_delay()
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                context = await browser.new_context(
                    user_agent=self.get_headers()["User-Agent"],
                    viewport={"width": 1280, "height": 800}
                )
                page = await context.new_page()
                url = self.search_url_tpl.format(query=urllib.parse.quote(query))
                await page.goto(url, wait_until="networkidle", timeout=15000)
                
                # Wait for React SPA hydration
                # Selectors: Meesho cards usually contain classes starting with ProductList__ or sc-
                # We can wait for some anchor containing '/product/' or class ScProductContainer
                try:
                    await page.wait_for_selector("a[href*='/product']", timeout=5000)
                except Exception:
                    pass
                
                content = await page.content()
                await browser.close()
                
                soup = BeautifulSoup(content, "lxml")
                
                # Extract Meesho items
                # Selectors:
                # Title: p[class*="sc-"], [class*="Title"]
                # Price: h5[class*="NewPrice"]
                # Image: img[class*="sc-"]
                # Product Link: a[href*="/product"]
                cards = soup.select("div[class*='ProductList__GridCol'], div[class*='sc-']")
                if not cards:
                    cards = [a for a in soup.find_all("a") if a.get("href") and "/product" in a.get("href")][:15]
                    
                for card in cards[:limit]:
                    try:
                        title_el = card.select_one("p[class*='sc-'], [class*='Title'], h1, h2, h3") or card.find("p")
                        title = title_el.text.strip() if title_el else ""
                        if not title:
                            img_el = card.find("img")
                            title = img_el.get("alt", "") if img_el else ""
                            
                        if not title:
                            continue
                            
                        price_el = card.select_one("h5[class*='NewPrice'], p[class*='price']")
                        price = price_el.text.strip() if price_el else ""
                        
                        mrp_el = card.select_one("p[class*='StrikedPrice'], strike")
                        mrp = mrp_el.text.strip() if mrp_el else price
                        
                        link_el = card if card.name == "a" else (card.find("a") or card.select_one("a[href*='/product']"))
                        href = link_el.get("href") if link_el else ""
                        if not href:
                            continue
                        product_url = urllib.parse.urljoin("https://meesho.com", href)
                        
                        img_el = card.find("img")
                        image_url = img_el.get("src") if img_el else ""
                        
                        rating_el = card.select_one("span[class*='Rating']")
                        rating = rating_el.text.strip() if rating_el else "0.0"
                        
                        raw_item = {
                            "title": title,
                            "price": price,
                            "mrp": mrp,
                            "product_url": product_url,
                            "image_url": image_url,
                            "rating": rating,
                            "store": self.store_name
                        }
                        
                        normalized = normalize_product(raw_item)
                        if self.is_high_quality(normalized):
                            results.append(normalized)
                    except Exception:
                        continue
        except Exception:
            pass
            
        return results

    async def scrape_product_page(self, url: str) -> Optional[Dict[str, Any]]:
        # Real Playwright scrape
        from playwright.async_api import async_playwright
        try:
            self.apply_delay()
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                context = await browser.new_context(
                    user_agent=self.get_headers()["User-Agent"],
                    viewport={"width": 1280, "height": 800}
                )
                page = await context.new_page()
                await page.goto(url, wait_until="networkidle", timeout=15000)
                try:
                    await page.wait_for_selector("h1", timeout=5000)
                except Exception:
                    pass
                content = await page.content()
                await browser.close()
                
                soup = BeautifulSoup(content, "lxml")
                
                selectors = {
                    "title": "h1",
                    "price": "h5[class*='NewPrice']",
                    "mrp": "p[class*='StrikedPrice']",
                    "rating": "span[class*='Rating']",
                    "image_url": "img[class*='ProductImage']"
                }
                
                extracted = merge_strategies(soup, selectors)
                extracted["product_url"] = url
                extracted["store"] = self.store_name
                
                normalized = normalize_product(extracted)
                return normalized if self.is_high_quality(normalized) else None
        except Exception:
            return None
        
