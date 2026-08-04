import os
import urllib.parse
from typing import List, Dict, Any, Optional
from bs4 import BeautifulSoup
from scrapers.base import BaseScraper
from scrapers.strategies import merge_strategies
from core.normalizer import normalize_product

class AjioScraper(BaseScraper):
    def __init__(self):
        super().__init__("AJIO")
        self.search_url_tpl = "https://www.ajio.com/search/?query={query}"

    async def search(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        # Real scraper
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
            
            # AJIO products list
            cards = soup.select(".item, .product-grid-item")
            if not cards:
                cards = [div for div in soup.find_all("div") if "product" in div.get("class", [""])[0] or "item" in div.get("class", [""])[0]]
                
            for card in cards[:limit]:
                try:
                    title_el = card.select_one(".name") or card.select_one(".product-name")
                    title = title_el.text.strip() if title_el else ""
                    
                    brand_el = card.select_one(".brand") or card.select_one(".product-brand")
                    brand = brand_el.text.strip() if brand_el else ""
                    
                    price_el = card.select_one(".price") or card.select_one(".product-price")
                    price = price_el.text.strip() if price_el else ""
                    
                    mrp_el = card.select_one(".orgprc") or price_el
                    mrp = mrp_el.text.strip() if mrp_el else price
                    
                    link_el = card.find("a")
                    href = link_el.get("href") if link_el else ""
                    if not href:
                        continue
                    product_url = urllib.parse.urljoin("https://www.ajio.com", href)
                    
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
        # Real AJIO scrape
        from curl_cffi import requests as curl_requests
        try:
            self.apply_delay()
            headers = self.get_headers()
            r = curl_requests.get(url, headers=headers, impersonate="chrome", timeout=10)
            if r.status_code != 200:
                return None
                
            soup = BeautifulSoup(r.text, "lxml")
            
            selectors = {
                "title": "h1.prod-name",
                "price": "span.prod-sp",
                "mrp": "span.prod-cp",
                "discount_percent": "span.prod-discnt",
                "image_url": "img.rilrtl-lazy-img"
            }
            
            extracted = merge_strategies(soup, selectors)
            extracted["product_url"] = url
            extracted["store"] = self.store_name
            
            normalized = normalize_product(extracted)
            return normalized if self.is_high_quality(normalized) else None
        except Exception:
            return None
