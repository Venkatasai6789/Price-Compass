import json
import re
from typing import Dict, Any, Optional
from bs4 import BeautifulSoup

def extract_json_ld(soup: BeautifulSoup) -> Dict[str, Any]:
    """Attempts to extract product schema from JSON-LD blocks."""
    result = {}
    json_ld_scripts = soup.find_all("script", type="application/ld+json")
    for script in json_ld_scripts:
        try:
            data = json.loads(script.string or "")
            if isinstance(data, list):
                for item in data:
                    if isinstance(item, dict) and item.get("@type") == "Product":
                        result.update(_parse_product_json_ld(item))
                        break
            elif isinstance(data, dict):
                if data.get("@graph"):
                    for item in data["@graph"]:
                        if item.get("@type") == "Product":
                            result.update(_parse_product_json_ld(item))
                            break
                elif data.get("@type") == "Product":
                    result.update(_parse_product_json_ld(data))
        except Exception:
            continue
    return result

def _parse_product_json_ld(data: Dict[str, Any]) -> Dict[str, Any]:
    """Helper to parse a Product type JSON-LD dict."""
    parsed = {}
    if "name" in data:
        parsed["title"] = data["name"]
    if "brand" in data:
        brand_data = data["brand"]
        if isinstance(brand_data, dict):
            parsed["brand"] = brand_data.get("name")
        else:
            parsed["brand"] = brand_data
    if "description" in data:
        parsed["description"] = data["description"]
    if "image" in data:
        img = data["image"]
        if isinstance(img, list) and img:
            parsed["image_url"] = img[0]
        elif isinstance(img, dict):
            parsed["image_url"] = img.get("url")
        else:
            parsed["image_url"] = img
            
    # Parse offers
    if "offers" in data:
        offers = data["offers"]
        if isinstance(offers, list) and offers:
            offers = offers[0]
        if isinstance(offers, dict):
            parsed["price"] = offers.get("price")
            parsed["currency"] = offers.get("priceCurrency")
            parsed["availability"] = "in_stock" if "InStock" in str(offers.get("availability")) else "out_of_stock"
            
    # Parse reviews/ratings
    if "aggregateRating" in data:
        rating_data = data["aggregateRating"]
        if isinstance(rating_data, dict):
            parsed["rating"] = rating_data.get("ratingValue")
            parsed["reviews_count"] = rating_data.get("reviewCount") or rating_data.get("ratingCount")
            
    return parsed

def extract_opengraph(soup: BeautifulSoup) -> Dict[str, Any]:
    """Extracts metadata from OpenGraph and Twitter meta tags."""
    result = {}
    
    # helper
    def get_meta(property_name: str) -> Optional[str]:
        tag = soup.find("meta", property=property_name) or soup.find("meta", attrs={"name": property_name})
        return tag.get("content") if tag else None
        
    title = get_meta("og:title") or get_meta("twitter:title")
    if title:
        result["title"] = title
        
    image = get_meta("og:image") or get_meta("twitter:image")
    if image:
        result["image_url"] = image
        
    desc = get_meta("og:description") or get_meta("twitter:description")
    if desc:
        result["description"] = desc
        
    # Standard properties
    price = get_meta("product:price:amount") or get_meta("og:price:amount")
    if price:
        result["price"] = price
        
    brand = get_meta("product:brand")
    if brand:
        result["brand"] = brand
        
    return result

def extract_heuristics(soup: BeautifulSoup) -> Dict[str, Any]:
    """DOM heuristic fallback for title, price, and images when structured data & selectors fail."""
    result = {}
    
    # 1. Try to find main heading
    h1 = soup.find("h1")
    if h1 and len(h1.text.strip()) > 3:
        result["title"] = h1.text.strip()
        
    # 2. Try to find pricing patterns (e.g. ₹99,999 or Rs. 10,000)
    # Search all text nodes for price patterns
    price_pattern = re.compile(r"(?:₹|Rs\.?)\s*(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)")
    # Search inside common price container tags
    for tag in soup.find_all(["span", "div", "p", "h2", "h3"], class_=re.compile(r"price|prc|amt", re.I)):
        text = tag.text.strip()
        match = price_pattern.search(text)
        if match:
            result["price"] = match.group(1)
            break
            
    # 3. Find the main product image
    # Look for image tags within product containers or with "product" in class/id
    for img in soup.find_all("img"):
        src = img.get("src") or img.get("data-src")
        if not src:
            continue
        # Filter out small trackers, icons, logos
        width = img.get("width")
        height = img.get("height")
        try:
            if width and int(width) < 150: continue
            if height and int(height) < 150: continue
        except ValueError:
            pass
            
        alt = img.get("alt", "").lower()
        img_class = " ".join(img.get("class", [])).lower()
        img_id = img.get("id", "").lower()
        
        if "product" in alt or "product" in img_class or "product" in img_id or "gallery" in img_class:
            result["image_url"] = src
            break
            
    return result

def extract_with_selectors(soup: BeautifulSoup, selectors: Dict[str, str]) -> Dict[str, Any]:
    """Extracts values from BeautifulSoup based on a map of CSS selectors."""
    result = {}
    for key, selector in selectors.items():
        if not selector:
            continue
        try:
            element = soup.select_one(selector)
            if element:
                if key == "image_url" or key == "image":
                    result[key] = element.get("src") or element.get("data-src") or element.get("data-zoom-image")
                elif key == "product_url":
                    result[key] = element.get("href")
                else:
                    result[key] = element.text.strip()
        except Exception:
            continue
    return result

def merge_strategies(soup: BeautifulSoup, selectors: Dict[str, str]) -> Dict[str, Any]:
    """Runs all extraction strategies and merges results in order of descending reliability."""
    # Priority: Selector -> JSON-LD -> OpenGraph -> Heuristics
    data = {}
    
    # 1. Heuristics first as baseline
    data.update(extract_heuristics(soup))
    # 2. OpenGraph metadata
    data.update(extract_opengraph(soup))
    # 3. JSON-LD structured data
    data.update(extract_json_ld(soup))
    # 4. Specific CSS selectors (most precise if matching)
    data.update(extract_with_selectors(soup, selectors))
    
    return data
