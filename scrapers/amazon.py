import os
import urllib.parse
from typing import List, Dict, Any, Optional
from bs4 import BeautifulSoup
from scrapers.base import BaseScraper
from scrapers.strategies import merge_strategies
from core.normalizer import normalize_product

class AmazonScraper(BaseScraper):
    def __init__(self):
        super().__init__("Amazon")
        self.search_url_tpl = "https://www.amazon.in/s?k={query}"

    async def search(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        # Real scraper
        # We try curl_cffi first. If it detects CAPTCHA, we switch to Playwright.
        results = []
        try:
            self.apply_delay()
            url = self.search_url_tpl.format(query=urllib.parse.quote(query))
            
            html = await self._fetch_with_curl_cffi(url)
            if not html or "Robot Check" in html or "captcha" in html.lower():
                # CAPTCHA detected or fetch failed, fall back to Playwright
                html = await self._fetch_with_playwright(url)
                
            if not html:
                return []
                
            soup = BeautifulSoup(html, "lxml")
            
            # Extract product list
            cards = soup.select("div[data-component-type='s-search-result']")
            if not cards:
                # Fallback: search for any div with data-asin
                cards = [div for div in soup.find_all("div") if div.get("data-asin")][:15]
                
            for card in cards[:limit]:
                try:
                    asin = card.get("data-asin")
                    if not asin:
                        continue
                        
                    title_el = card.select_one("h2.a-spacing-none span") or card.select_one("a.a-link-normal h2 span") or card.select_one("h2.a-size-medium span") or card.select_one("h2.a-size-base span") or card.select_one("h2 span") or card.select_one("h2")
                    title = title_el.text.strip() if title_el else ""
                    if not title:
                        continue
                        
                    price_el = card.select_one("span.a-price-whole")
                    price = price_el.text.strip() if price_el else ""
                    
                    mrp_el = card.select_one("span.a-price.a-text-price span.a-offscreen") or card.select_one("span.a-price.a-text-price")
                    mrp = mrp_el.text.strip() if mrp_el else price
                    
                    discount = None # calculated by normalizer if None
                    
                    link_el = card.select_one("h2 a") or card.find("a", class_="a-link-normal")
                    href = link_el.get("href") if link_el else ""
                    if not href:
                        continue
                    product_url = urllib.parse.urljoin("https://www.amazon.in", href)
                    
                    img_el = card.select_one("img.s-image")
                    image_url = img_el.get("src") if img_el else ""
                    
                    rating_el = card.select_one("span.a-icon-alt") or card.select_one("i.a-icon-star span")
                    rating = rating_el.text.strip() if rating_el else "0.0"
                    
                    reviews_el = card.select_one("span.a-size-base.s-underline-text") or card.select_one("span.a-size-base")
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
        except Exception:
            pass
            
        return results

    async def scrape_product_page(self, url: str) -> Optional[Dict[str, Any]]:
        # Real scraper
        try:
            self.apply_delay()
            html = await self._fetch_with_curl_cffi(url)
            if not html or "Robot Check" in html or "captcha" in html.lower():
                html = await self._fetch_with_playwright(url)
                
            if not html:
                return None
                
            soup = BeautifulSoup(html, "lxml")
            
            selectors = {
                "title": "span#productTitle",
                "price": "span.a-price-whole",
                "mrp": "span.a-price.a-text-price span.a-offscreen",
                "rating": "span#acrPopupText",
                "reviews_count": "span#acrCustomerReviewText",
                "image_url": "img#landingImage"
            }
            
            extracted = merge_strategies(soup, selectors)
            extracted["product_url"] = url
            extracted["store"] = self.store_name
            
            # Special case for Amazon price fraction
            fraction_el = soup.select_one("span.a-price-fraction")
            if fraction_el and "price" in extracted and extracted["price"]:
                extracted["price"] = f"{extracted['price']}.{fraction_el.text.strip()}"
                
            normalized = normalize_product(extracted)
            return normalized if self.is_high_quality(normalized) else None
        except Exception:
            return None

    async def _fetch_with_curl_cffi(self, url: str) -> Optional[str]:
        """Fetches URL using curl_cffi with Chrome impersonation."""
        from curl_cffi import requests as curl_requests
        try:
            headers = self.get_headers()
            r = curl_requests.get(url, headers=headers, impersonate="chrome", timeout=10)
            if r.status_code == 200:
                return r.text
        except Exception:
            pass
        return None

    async def _fetch_with_playwright(self, url: str) -> Optional[str]:
        """Fetches URL using Playwright as fallback when curl_cffi is blocked."""
        from playwright.async_api import async_playwright
        try:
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
                return content
        except Exception:
            pass
        return None
