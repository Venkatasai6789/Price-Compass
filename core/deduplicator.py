import re
from typing import Dict, Any, List, Optional
import difflib
from core.normalizer import generate_product_id

def tokenize(text: str) -> set[str]:
    """Helper to tokenize a text string into normalized lowercase alphanumeric words."""
    cleaned = re.sub(r"[^a-z0-9\s]", " ", text.lower())
    return set(cleaned.split())

def calculate_similarity(source_title: str, source_brand: str, candidate_title: str, candidate_brand: str, source_price: int = 0, candidate_price: int = 0) -> float:
    s_tokens = tokenize(source_title)
    c_tokens = tokenize(candidate_title)
    
    stop_words = {'online', 'buy', 'at', 'best', 'price', 'in', 'india'}
    s_tokens = s_tokens - stop_words
    c_tokens = c_tokens - stop_words
    
    if not s_tokens:
        return 0.0
        
    recall = len(s_tokens.intersection(c_tokens)) / len(s_tokens)
    
    s_brand = source_brand.lower().strip()
    c_brand = candidate_brand.lower().strip()
    if s_brand and c_brand:
        if s_brand == c_brand or s_brand in c_brand or c_brand in s_brand:
            recall += 0.1
            
    accessory_keywords = {'case', 'cover', 'protector', 'charger', 'cable', 'adapter', 'strap', 'band'}
    s_has_acc = bool(s_tokens.intersection(accessory_keywords))
    c_has_acc = bool(c_tokens.intersection(accessory_keywords))
    if s_has_acc != c_has_acc:
        return 0.0
        
    if source_price and candidate_price:
        if candidate_price < 0.35 * source_price or candidate_price > 2.50 * source_price:
            return 0.0
            
    return min(recall, 1.0)

def find_matching_product_id(new_item: Dict[str, Any], existing_products: Dict[str, Any], threshold: float = 0.85) -> Optional[str]:
    """
    Scans the master products database to find an existing product matching the new scraped item.
    Returns the matching product_id, or None if no match meets the threshold.
    """
    new_title = new_item.get("title", "")
    new_brand = new_item.get("brand", "")
    new_price = new_item.get("price", 0)
    
    best_id = None
    best_score = 0.0
    
    for pid, product in existing_products.items():
        existing_title = product.get("canonical_title", "")
        existing_brand = product.get("brand", "")
        existing_price = product.get("best_price", 0)
        
        sim = calculate_similarity(existing_title, existing_brand, new_title, new_brand, existing_price, new_price)
        if sim >= threshold and sim > best_score:
            best_score = sim
            best_id = pid
            
    return best_id

def merge_offering_into_product(product_id: str, new_offering: Dict[str, Any], existing_product: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Merges a platform-specific offering into a master product record.
    Returns the updated product dictionary.
    """
    from datetime import datetime, timezone
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    
    if not existing_product:
        # Create a new product entry
        existing_product = {
            "product_id": product_id,
            "canonical_title": new_offering["title"],
            "brand": new_offering["brand"],
            "category": new_offering["category"],
            "description": new_offering.get("description", ""),
            "rating": new_offering.get("rating", 0.0),
            "review_count": new_offering.get("reviews_count", 0),
            "image_url": new_offering.get("image_url", ""),
            "last_updated": now_iso,
            "platforms": []
        }
    
    # Add or update the platform offering
    platform_entry = {
        "store": new_offering["store"],
        "store_logo": new_offering["store_logo"],
        "price": new_offering["price"],
        "mrp": new_offering["mrp"],
        "discount_percent": new_offering["discount_percent"],
        "currency": new_offering["currency"],
        "product_url": new_offering["product_url"],
        "availability": new_offering.get("availability", "in_stock"),
        "label": None, # Will be set during sorting
        "scraped_at": new_offering.get("scraped_at", now_iso)
    }
    
    # Remove existing entry for the same store if it exists
    platforms = [p for p in existing_product["platforms"] if p["store"] != new_offering["store"]]
    platforms.append(platform_entry)
    
    # Sort platforms by price ascending
    platforms.sort(key=lambda x: x["price"])
    
    # Set labels: Index 0 is "Best price", others are null
    for i, p in enumerate(platforms):
        p["label"] = "Best price" if i == 0 else None
        
    existing_product["platforms"] = platforms
    
    # Update master attributes based on the cheapest platform available
    cheapest = platforms[0]
    existing_product["best_price"] = cheapest["price"]
    existing_product["best_store"] = cheapest["store"]
    existing_product["best_url"] = cheapest["product_url"]
    existing_product["discount_percent"] = cheapest["discount_percent"]
    
    # Use better master details if cheapest platform is missing them
    if not existing_product["description"] and new_offering.get("description"):
        existing_product["description"] = new_offering["description"]
    if existing_product["rating"] == 0.0 and new_offering.get("rating", 0.0) > 0.0:
        existing_product["rating"] = new_offering["rating"]
        existing_product["review_count"] = new_offering.get("reviews_count", 0)
    if not existing_product["image_url"] and new_offering.get("image_url"):
        existing_product["image_url"] = new_offering["image_url"]
        
    existing_product["last_updated"] = now_iso
    
    return existing_product
