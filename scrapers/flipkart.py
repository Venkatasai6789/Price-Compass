import os
import urllib.parse
from typing import List, Dict, Any, Optional
from bs4 import BeautifulSoup
from scrapers.base import BaseScraper
from scrapers.strategies import merge_strategies
from core.normalizer import normalize_product

class FlipkartScraper(BaseScraper):
    def __init__(self):
        super().__init__("Flipkart")
        self.search_url_tpl = "https://www.flipkart.com/search?q={query}&otracker=search"

    async def search(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        # Real scraping using Playwright
        from playwright.async_api import async_playwright
        results = []
        try:
            self.apply_delay()
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                # Use stealth context settings
                context = await browser.new_context(
                    user_agent=self.get_headers()["User-Agent"],
                    viewport={"width": 1280, "height": 800}
                )
                page = await context.new_page()
                url = self.search_url_tpl.format(query=urllib.parse.quote(query))
                await page.goto(url, wait_until="domcontentloaded", timeout=15000)
                
                content = await page.content()
                await browser.close()
                
                # Parse HTML content
                soup = BeautifulSoup(content, "lxml")
                
                # Try finding product cards
                # Flipkart uses different class names, e.g. a._1fQZEK (list view) or div._4ddWQC (grid view)
                card_selectors = ["a._1fQZEK", "div._1AtVbE", "a._2rpwqI", "div._2kHMtA", "a._31qSD5", "div._4ddWQC"]
                cards = []
                for selector in card_selectors:
                    cards = soup.select(selector)
                    if cards:
                        break
                
                # If selectors fail, fallback to heuristics (finding any anchor with /p/ in href)
                if not cards:
                    cards = [a for a in soup.find_all("a") if a.get("href") and "/p/" in a.get("href")][:15]
                
                for card in cards[:limit]:
                    try:
                        # Extract details from card using heuristics or selectors
                        title_el = card.select_one("div.RG5Slk") or card.select_one("div._4rR01T") or card.select_one("a.IRpwTa") or card.select_one("div.s1Q9rs")
                        title = title_el.text.strip() if title_el else ""
                        if not title:
                            # Try finding any image alt text inside card
                            img_el = card.find("img")
                            title = img_el.get("alt", "") if img_el else ""
                        
                        if not title:
                            continue
                            
                        price_el = card.select_one("div.hZ3P6w.DeU9vF") or card.select_one("div.hZ3P6w") or card.select_one("div._30jeq3") or card.select_one("div._30jeq3._16Jk6d")
                        price = price_el.text.strip() if price_el else ""
                        
                        mrp_el = card.select_one("div.kRYCnD.gxR4EY") or card.select_one("div._3I9_wc") or card.select_one("div._3I9_wc._2p6lqe")
                        mrp = mrp_el.text.strip() if mrp_el else price
                        
                        discount_el = card.select_one("div.HQe8jr") or card.select_one("div._3Ay6Sb") or card.select_one("div._3Ay6Sb._31Dcoz")
                        discount = discount_el.text.strip() if discount_el else None
                        
                        link_el = card if card.name == "a" else (card.find("a") or card.select_one("a._1fQZEK") or card.select_one("a.k7wcnx"))
                        href = link_el.get("href") if link_el else ""
                        if not href:
                            continue
                        product_url = urllib.parse.urljoin("https://www.flipkart.com", href)
                        
                        img_el = card.find("img")
                        image_url = img_el.get("src") or img_el.get("data-src") if img_el else ""
                        
                        rating_el = card.select_one("span.CjyrHS") or card.select_one("div._3LWZlK")
                        rating = rating_el.text.strip() if rating_el else "0.0"

                        reviews_el = card.select_one("span.PvbNMB") or card.select_one("span._2_R_DZ")
                        reviews = reviews_el.text.strip() if reviews_el else "0"
                        
                        raw_item = {
                            "title": title,
                            "price": price,
                            "mrp": mrp,
                            "discount_percent": discount,
                            "product_url": product_url,
                            "image_url": image_url,
                            "rating": rating,
                            "reviews_count": reviews,
                            "store": self.store_name
                        }
                        
                        normalized = normalize_product(raw_item)
                        if self.is_high_quality(normalized):
                            results.append(normalized)
                    except Exception:
                        continue
        except Exception as e:
            # Silently log and return whatever we scraped (or empty)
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
                await page.goto(url, wait_until="domcontentloaded", timeout=15000)
                content = await page.content()
                await browser.close()
                
                soup = BeautifulSoup(content, "lxml")
                
                # Use resilient merge strategies
                selectors = {
                    "title": "span.B_NuCI",
                    "price": "div._30jeq3._16Jk6d",
                    "mrp": "div._3I9_wc._2p6lqe",
                    "discount_percent": "div._3Ay6Sb._31Dcoz span",
                    "rating": "div._3LWZlK",
                    "reviews_count": "span._2_R_DZ",
                    "image_url": "img._396cs4._2amPTt._3qGmMb"
                }
                
                extracted = merge_strategies(soup, selectors)
                extracted["product_url"] = url
                extracted["store"] = self.store_name
                
                normalized = normalize_product(extracted)
                return normalized if self.is_high_quality(normalized) else None
        except Exception:
            return None
