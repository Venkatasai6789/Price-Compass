import os
import urllib.parse
from typing import List, Dict, Any, Optional
from bs4 import BeautifulSoup
from scrapers.base import BaseScraper
from scrapers.strategies import merge_strategies
from core.normalizer import normalize_product

class MyntraScraper(BaseScraper):
    def __init__(self):
        super().__init__("Myntra")
        self.search_url_tpl = "https://www.myntra.com/{query}?rawQuery={query}"

    async def search(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        # Real scraper
        # Myntra search endpoints return page content. We fetch using curl_cffi.
        from curl_cffi import requests as curl_requests
        results = []
        try:
            self.apply_delay()
            url = self.search_url_tpl.format(query=urllib.parse.quote(query))
            
            headers = self.get_headers()
            r = curl_requests.get(url, headers=headers, impersonate="chrome", timeout=10)
            if r.status_code != 200:
                return []
                
            soup = BeautifulSoup(r.text, "lxml")
            
            # Myntra results are often inside a script containing window.searchData
            # or in a grid with class product-base. We parse the script or HTML tags.
            cards = soup.select("li.product-base")
            if not cards:
                # Fallback to finding all li with class product-base or anchor containing Myntra links
                cards = [a for a in soup.find_all("a", class_="product-base")]
                
            for card in cards[:limit]:
                try:
                    title_el = card.select_one("h4.product-product") or card.select_one(".product-product")
                    title = title_el.text.strip() if title_el else ""
                    
                    brand_el = card.select_one("h3.product-brand") or card.select_one(".product-brand")
                    brand = brand_el.text.strip() if brand_el else ""
                    
                    price_el = card.select_one("span.product-discountedPrice") or card.select_one(".product-price")
                    price = price_el.text.strip() if price_el else ""
                    
                    mrp_el = card.select_one("span.product-strike") or price_el
                    mrp = mrp_el.text.strip() if mrp_el else price
                    
                    link_el = card if card.name == "a" else card.find("a")
                    href = link_el.get("href") if link_el else ""
                    if not href:
                        continue
                    product_url = urllib.parse.urljoin("https://www.myntra.com", href)
                    
                    img_el = card.find("img")
                    image_url = img_el.get("src") or img_el.get("data-src") if img_el else ""
                    
                    raw_item = {
                        "title": f"{brand} {title}".strip(),
                        "brand": brand,
                        "price": price,
                        "mrp": mrp,
                        "product_url": product_url,
                        "image_url": image_url,
                        "store": self.store_name,
                        "category": "fashion"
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
        # Real Myntra scrape
        from curl_cffi import requests as curl_requests
        try:
            self.apply_delay()
            headers = self.get_headers()
            r = curl_requests.get(url, headers=headers, impersonate="chrome", timeout=10)
            if r.status_code != 200:
                return None
                
            soup = BeautifulSoup(r.text, "lxml")
            
            selectors = {
                "title": "h1.pdp-name",
                "brand": "h1.pdp-title",
                "price": "span.pdp-price strong",
                "mrp": "span.pdp-mrp s",
                "discount_percent": "span.pdp-discount",
                "rating": "div.index-overallRating",
                "image_url": "img.img-responsive"
            }
            
            extracted = merge_strategies(soup, selectors)
            extracted["product_url"] = url
            extracted["store"] = self.store_name
            
            # If title is extracted separately, prepend brand
            if extracted.get("title") and extracted.get("brand"):
                if extracted["brand"] not in extracted["title"]:
                    extracted["title"] = f"{extracted['brand']} {extracted['title']}"
                    
            normalized = normalize_product(extracted)
            return normalized if self.is_high_quality(normalized) else None
        except Exception:
            return None
