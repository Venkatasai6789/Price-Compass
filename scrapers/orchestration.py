import asyncio
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Any, Optional
import hashlib

from storage.json_store import JSONStore
from core.normalizer import generate_product_id, datetime_now_iso, clean_product_title
from core.deduplicator import find_matching_product_id, merge_offering_into_product, tokenize

# Import scrapers
from scrapers.flipkart import FlipkartScraper
from scrapers.amazon import AmazonScraper
from scrapers.meesho import MeeshoScraper
from scrapers.myntra import MyntraScraper
from scrapers.ajio import AjioScraper

store = JSONStore()

# Initialize scraper instances
scrapers = {
    "Flipkart": FlipkartScraper(),
    "Amazon": AmazonScraper(),
    "Meesho": MeeshoScraper(),
    "Myntra": MyntraScraper(),
    "AJIO": AjioScraper()
}

def extract_clean_search_query(title: str, brand: str) -> str:
    import re
    # Remove special chars and keep only alphanumeric
    clean = re.sub(r'[^\w\s]', ' ', title)
    words = clean.split()
    query_words = []
    if brand and brand.lower() not in title.lower():
        query_words.append(brand)
    for w in words:
        if len(query_words) >= 5:
            break
        if w.lower() not in [q.lower() for q in query_words]:
            query_words.append(w)
    return " ".join(query_words[:5])

def calculate_similarity(source_title: str, source_brand: str, candidate_title: str, candidate_brand: str, source_price: int, candidate_price: int) -> float:
    from core.deduplicator import tokenize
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

def generate_query_hash(query: str, category: Optional[str] = None) -> str:
    """Generates MD5 hash for cache lookup query + category key."""
    key = f"{query.lower().strip()}:{category.lower().strip() if category else 'all'}"
    return hashlib.md5(key.encode("utf-8")).hexdigest()

async def run_scrape_pipeline(query: str, category: Optional[str] = None, force: bool = False) -> List[Dict[str, Any]]:
    """
    Search pipeline:
    1. Checks cache (if force is False).
    2. Runs scrapers in parallel via asyncio.gather().
    3. Normalizes and deduplicates results.
    4. Persists results to products.json.
    5. Saves query results to cache.json.
    """
    import os
    if os.getenv("MOCK_SCRAPE", "false").lower() == "true":
        from core.deduplicator import tokenize
        products_data = store.read("products.json", {"products": {}})
        products = products_data.get("products", {})
        
        query_terms = tokenize(query)
        matched = []
        for pid, product in products.items():
            product_title_terms = tokenize(product.get("canonical_title", ""))
            intersection = query_terms.intersection(product_title_terms)
            if intersection:
                matched.append((len(intersection), product))
        if not matched:
            matched = [(0, p) for p in list(products.values())[:5]]
        # Sort by overlap count descending, then by price ascending
        matched.sort(key=lambda x: (-x[0], x[1].get("best_price", 0)))
        return [x[1] for x in matched]


    query_clean = query.lower().strip()
    query_hash = generate_query_hash(query_clean, category)
    
    # 1. Cache Check
    if not force:
        cache_data = store.read("cache.json", {"searches": {}})
        searches = cache_data.get("searches", {})
        if query_hash in searches:
            entry = searches[query_hash]
            cached_at = datetime.fromisoformat(entry["cached_at"].replace("Z", "+00:00"))
            ttl_minutes = entry.get("ttl_minutes", 15)
            expiry_time = cached_at + timedelta(minutes=ttl_minutes)
            
            if datetime.now(timezone.utc) < expiry_time:
                # Cache hit. Load products from products.json
                product_ids = entry.get("product_ids", [])
                products_data = store.read("products.json", {"products": {}})
                products = products_data.get("products", {})
                
                cached_results = []
                for pid in product_ids:
                    if pid in products:
                        cached_results.append(products[pid])
                        
                if cached_results:
                    return cached_results

    # Determine which platforms to scrape based on category
    # Myntra & AJIO are fashion/shoes only. Flipkart, Amazon, Meesho are general.
    active_stores = ["Flipkart", "Amazon", "Meesho"]
    cat_lower = category.lower().strip() if category else "all"
    if cat_lower in ["fashion", "shoes", "all"]:
        active_stores.extend(["Myntra", "AJIO"])
        
    # 2. Run Parallel Scrapers
    tasks = []
    for store_name in active_stores:
        scraper = scrapers[store_name]
        tasks.append(scraper.search(query_clean, limit=5))
        
    scraped_batches = await asyncio.gather(*tasks, return_exceptions=True)
    
    # Flatten results
    all_offerings = []
    for i, store_name in enumerate(active_stores):
        batch = scraped_batches[i]
        if isinstance(batch, list) and len(batch) > 0:
            all_offerings.extend(batch)

    if not all_offerings:
        return []

    # 3. Normalization and Deduplication
    products_data = store.read("products.json", {"products": {}})
    master_products = products_data.get("products", {})
    
    scraped_product_ids = []
    
    for offering in all_offerings:
        # Check if this offering matches any existing product in our master DB
        matching_id = find_matching_product_id(offering, master_products, threshold=0.85)
        
        if not matching_id:
            # Generate a new unique product id
            matching_id = generate_product_id(offering["title"], offering["brand"])
            
        # Merge offering into the product
        existing = master_products.get(matching_id)
        updated_product = merge_offering_into_product(matching_id, offering, existing)
        
        # Save back to master
        master_products[matching_id] = updated_product
        if matching_id not in scraped_product_ids:
            scraped_product_ids.append(matching_id)
            
    # Persist updated master products safely
    store.write("products.json", {"products": master_products})
    
    # 4. Cache results
    cache_data = store.read("cache.json", {"searches": {}})
    searches = cache_data.get("searches", {})
    searches[query_hash] = {
        "query": query_clean,
        "category": cat_lower,
        "product_ids": scraped_product_ids,
        "cached_at": datetime_now_iso(),
        "ttl_minutes": 15
    }
    store.write("cache.json", {"searches": searches})
    
    # Return sorted scraped products
    result_list = [master_products[pid] for pid in scraped_product_ids if pid in master_products]
    # Sort products by their best_price ascending
    result_list.sort(key=lambda x: x.get("best_price", 0))
    return result_list

async def scrape_single_url(url: str) -> Optional[Dict[str, Any]]:
    """
    Lookup URL pipeline:
    1. Detects platform from URL hostname.
    2. Scrapes product from that platform to get details and canonical title.
    3. Searches all other platforms using the canonical title.
    4. Merges, deduplicates, and returns unified price comparison.
    """
    import os
    if os.getenv("MOCK_SCRAPE", "false").lower() == "true":
        products_data = store.read("products.json", {"products": {}})
        products = products_data.get("products", {})
        for pid, product in products.items():
            if "iphone_15" in pid:
                return product
        if products:
            return list(products.values())[0]
        return None

    url_lower = url.lower()
    detected_store = None
    
    if "flipkart.com" in url_lower:
        detected_store = "Flipkart"
    elif "amazon.in" in url_lower or "amazon.com" in url_lower:
        detected_store = "Amazon"
    elif "meesho.com" in url_lower:
        detected_store = "Meesho"
    elif "myntra.com" in url_lower:
        detected_store = "Myntra"
    elif "ajio.com" in url_lower:
        detected_store = "AJIO"
        
    if not detected_store:
        return None
        
    # Scrape the source product page
    scraper = scrapers[detected_store]
    source_product = await scraper.scrape_product_page(url)
    
    if not source_product:
        return None
        
    source_product["title"] = clean_product_title(source_product["title"])
    canonical_title = source_product["title"]
    category = source_product.get("category", "all")
    
    # 1. Initialize product ID and record in master database
    product_id = generate_product_id(source_product["title"], source_product["brand"])
    
    products_data = store.read("products.json", {"products": {}})
    master_products = products_data.get("products", {})
    
    # Merge source offering first
    product_record = merge_offering_into_product(product_id, source_product, master_products.get(product_id))
    master_products[product_id] = product_record
    
    # Determine active stores to cross-search
    active_stores = ["Flipkart", "Amazon", "Meesho", "Myntra", "AJIO"]
        
    # Search all stores except the one we just scraped the URL for
    other_stores = [s for s in active_stores if s != detected_store]
    
    search_query = extract_clean_search_query(source_product["title"], source_product.get("brand", ""))
    
    tasks = []
    for store_name in other_stores:
        s_inst = scrapers[store_name]
        tasks.append(asyncio.wait_for(s_inst.search(search_query, limit=5), timeout=8.0))
        
    scraped_batches = await asyncio.gather(*tasks, return_exceptions=True)
    
    # Process batches
    for i, store_name in enumerate(other_stores):
        batch = scraped_batches[i]
        if isinstance(batch, list) and len(batch) > 0:
            best_offering = None
            best_score = 0.0
            
            for offering in batch:
                offering["title"] = clean_product_title(offering["title"])
                score = calculate_similarity(
                    source_product["title"], source_product.get("brand", ""),
                    offering["title"], offering.get("brand", ""),
                    source_product.get("price", 0), offering.get("price", 0)
                )
                if score > best_score:
                    best_score = score
                    best_offering = offering
            
            # Merge the best matching offering
            if best_offering and best_score >= 0.70:
                product_record = merge_offering_into_product(product_id, best_offering, product_record)
                
    if "platforms" in product_record:
        product_record["platforms"].sort(key=lambda x: x.get("price", float('inf')))
        for plat in product_record["platforms"]:
            if "label" in plat:
                del plat["label"]
        if product_record["platforms"]:
            product_record["platforms"][0]["label"] = "Best price"

    master_products[product_id] = product_record
    store.write("products.json", {"products": master_products})
    
    return product_record
