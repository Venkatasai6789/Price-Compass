import re
from typing import Dict, Any, Optional

CATEGORIES = {"all", "mobiles", "fashion", "shoes", "electronics", "home"}

def clean_product_title(raw_title: str) -> str:
    """Cleans product title by removing promotional text and broken characters."""
    if not raw_title:
        return ""
    title = str(raw_title).strip()
    
    # a) If title starts with "Buy " and contains "online at best price", extract actual product name
    buy_match = re.search(r'(?i)^buy\s+(.*?)\s+online\s+at\s+best\s+price', title)
    if buy_match:
        title = buy_match.group(1)
        
    # b) Remove description suffixes
    suffixes = [
        "features and specifications include",
        "compare ",
        "Charger in the Box",
        "free delivery"
    ]
    for suffix in suffixes:
        # Case insensitive removal from suffix onwards
        idx = re.search(f'(?i){re.escape(suffix)}', title)
        if idx:
            title = title[:idx.start()]
            
    # c) Strip orphaned leading/trailing punctuation or broken brackets
    title = re.sub(r'^[\W_]+', '', title) # leading punctuation
    title = re.sub(r'[\W_]+$', '', title) # trailing punctuation
    # Remove broken brackets at the end if any
    title = re.sub(r'[\(\[\{][^\)\]\}]*$', '', title)
    
    return title.strip()

def clean_price(price_val: Any) -> int:
    """Extracts integer value from a price string/number."""
    if price_val is None:
        return 0
    if isinstance(price_val, (int, float)):
        return int(price_val)
    
    val_str = str(price_val).strip()
    # Remove common currency text prefixes case-insensitively
    val_str = re.sub(r'(?i)\b(rs|inr|usd|eur)\b\.?', '', val_str)
    
    # Remove everything except digits and dots
    cleaned = re.sub(r"[^\d.]", "", val_str)
    if not cleaned:
        return 0
        
    # Strip leading dots (e.g., if "Rs." dot was left over or there is a stray leading dot)
    if cleaned.startswith(".") and len(cleaned) > 1:
        cleaned = cleaned.lstrip(".")
        
    try:
        # If there are multiple dots, e.g. "1.200.00", reconstruct with only the last dot
        if cleaned.count(".") > 1:
            parts = cleaned.split(".")
            cleaned = "".join(parts[:-1]) + "." + parts[-1]
            
        return int(float(cleaned))
    except ValueError:
        return 0

def clean_rating(rating_val: Any) -> float:
    """Extracts float rating (out of 5) from string/number."""
    if rating_val is None:
        return 0.0
    if isinstance(rating_val, (int, float)):
        return min(float(rating_val), 5.0)
    
    # Check for formats like "4.5 out of 5" or "4.5 / 5"
    match = re.search(r"(\d+(\.\d+)?)", str(rating_val))
    if match:
        try:
            val = float(match.group(1))
            return min(val, 5.0)
        except ValueError:
            return 0.0
    return 0.0

def clean_reviews(reviews_val: Any) -> int:
    """Extracts integer reviews count from string/number."""
    if reviews_val is None:
        return 0
    if isinstance(reviews_val, (int, float)):
        return int(reviews_val)
    
    val_str = str(reviews_val).strip()
    # Find the first sequence of digits (including commas/periods)
    # e.g., "5,755 Ratings & 374 Reviews" -> "5,755"
    match = re.search(r"(\d[\d,.]*)", val_str)
    if not match:
        return 0
        
    cleaned = re.sub(r"[^\d]", "", match.group(1))
    if not cleaned:
        return 0
    try:
        return int(cleaned)
    except ValueError:
        return 0

def generate_product_id(title: str, brand: str) -> str:
    """Generates a stable, unique lowercase slug identifier for a product."""
    # Combine brand and title
    combined = f"{brand.lower()} {title.lower()}"
    # Replace non-alphanumeric with spaces, then strip and replace spaces with underscores
    cleaned = re.sub(r"[^a-z0-9\s]", "", combined)
    slug = re.sub(r"\s+", "_", cleaned.strip())
    # Limit length to 60 chars
    return f"prod_{slug[:60]}"

def infer_brand(title: str) -> str:
    """Infers brand from title using a heuristic list of popular brands."""
    brands = [
        "Apple", "Samsung", "OnePlus", "Xiaomi", "Redmi", "Realme", "Oppo", "Vivo",
        "Nike", "Adidas", "Puma", "Reebok", "Zara", "H&M", "Bata", "Woodland",
        "Sony", "boAt", "JBL", "Noise", "Fire-Boltt", "Dell", "HP", "Lenovo", "Asus",
        "Philips", "Bajaj", "Usha", "Milton", "Cello"
    ]
    title_lower = title.lower()
    for b in brands:
        if b.lower() in title_lower:
            return b
    # Default to first word of title
    first_word = title.split()[0] if title else "Generic"
    # Strip special chars from first word
    first_word = re.sub(r"[^a-zA-Z]", "", first_word)
    return first_word if first_word else "Generic"

def infer_category(title: str, category_hint: Optional[str] = None) -> str:
    """Infers standard category from product title and hint."""
    if category_hint and category_hint.lower() in CATEGORIES:
        return category_hint.lower()
        
    title_lower = title.lower()
    
    # Keywords map
    keywords = {
        "mobiles": ["phone", "mobile", "iphone", "samsung galaxy", "oneplus", "redmi", "realme"],
        "shoes": ["shoes", "sneakers", "boots", "sandals", "slippers", "footwear", "crocs"],
        "fashion": ["shirt", "tshirt", "jeans", "dress", "kurta", "jacket", "top", "trousers", "saree"],
        "electronics": ["laptop", "earbuds", "headphone", "watch", "smartwatch", "tv", "television", "charger", "soundbar", "speaker"],
        "home": ["bottle", "kettle", "mop", "cushion", "bedsheet", "pan", "cooker", "container", "wardrobe", "table", "chair"]
    }
    
    for cat, words in keywords.items():
        if any(w in title_lower for w in words):
            return cat
            
    return "electronics" # Default fallback

def normalize_product(raw_item: Dict[str, Any], category_hint: Optional[str] = None) -> Dict[str, Any]:
    """
    Normalizes a scraped product dictionary into a unified schema.
    Required keys in raw_item: title, price, product_url, store
    Optional keys: brand, mrp, discount_percent, image_url, rating, reviews_count, description
    """
    title = str(raw_item.get("title", "")).strip()
    title = clean_product_title(title)
    store = str(raw_item.get("store", "")).strip()
    product_url = str(raw_item.get("product_url", "")).strip()
    
    price = clean_price(raw_item.get("price", 0))
    mrp = clean_price(raw_item.get("mrp", price))
    if mrp < price:
        mrp = price
        
    discount = raw_item.get("discount_percent")
    if discount is None:
        if mrp > 0:
            discount = round(((mrp - price) / mrp) * 100)
        else:
            discount = 0
    else:
        discount = int(clean_price(discount))
        
    brand = raw_item.get("brand")
    if not brand:
        brand = infer_brand(title)
    brand = str(brand).strip()
    
    category = infer_category(title, category_hint or raw_item.get("category"))
    rating = clean_rating(raw_item.get("rating", 0.0))
    reviews = clean_reviews(raw_item.get("reviews_count") or raw_item.get("reviews", 0))
    
    image_url = raw_item.get("image_url") or raw_item.get("image", "")
    image_url = str(image_url).strip()
    
    description = raw_item.get("description", "")
    description = str(description).strip()
    
    # Store logo mapping
    store_logos = {
        "Flipkart": "/static/logos/flipkart.svg",
        "Amazon": "/static/logos/amazon.svg",
        "Meesho": "/static/logos/meesho.png",
        "Myntra": "/static/logos/myntra.svg",
        "AJIO": "/static/logos/ajio.svg"
    }
    
    store_logo = store_logos.get(store, "/static/logos/placeholder.svg")
    
    return {
        "title": title,
        "brand": brand,
        "category": category,
        "price": price,
        "mrp": mrp,
        "discount_percent": discount,
        "currency": "INR",
        "product_url": product_url,
        "image_url": image_url,
        "rating": rating,
        "reviews_count": reviews,
        "description": description,
        "store": store,
        "store_logo": store_logo,
        "availability": "in_stock",
        "scraped_at": datetime_now_iso()
    }

def datetime_now_iso() -> str:
    """Returns ISO 8601 string for current time."""
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
