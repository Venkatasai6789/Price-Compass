from datetime import datetime, timezone, timedelta
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from storage.json_store import JSONStore

store = JSONStore()
scheduler = AsyncIOScheduler()

async def update_trending_json() -> None:
    """Updates trending.json from the latest products database."""
    products_data = store.read("products.json", {"products": {}})
    products = products_data.get("products", {})
    
    # We select one representative product for each query in our trending list
    trending_queries = ["boat earbuds", "floral dress", "samsung galaxy s24", "iphone 15", "nike shoes", "water bottle"]
    
    trending_items = []
    
    # Import tokenizer from deduplicator to match products
    from core.deduplicator import calculate_similarity
    
    for query in trending_queries:
        # Find the best match in the database for this query
        best_product = None
        best_price = float("inf")
        
        for pid, p in products.items():
            # Calculate simple overlap with query
            title = p.get("canonical_title", "")
            brand = p.get("brand", "")
            sim = calculate_similarity(title, brand, query, "")
            
            if sim > 0.4: # decent match
                price = p.get("best_price", 999999)
                if price < best_price:
                    best_price = price
                    best_product = p
                    
        if best_product:
            trending_items.append({
                "product_id": best_product["product_id"],
                "canonical_title": best_product["canonical_title"],
                "brand": best_product["brand"],
                "image_url": best_product["image_url"],
                "best_price": best_product["best_price"],
                "best_store": best_product["best_store"],
                "best_url": best_product["best_url"],
                "discount_percent": best_product.get("discount_percent", 0),
                "category": best_product.get("category", "all")
            })
            
    # Persist
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    store.write("trending.json", {
        "trending": trending_items,
        "last_refreshed": now_iso
    })

async def refresh_trending_deals() -> None:
    """Re-scrape trending / high-discount products every 30 min."""
    from scrapers.orchestration import run_scrape_pipeline
    
    trending_queries = ["boat earbuds", "floral dress", "samsung galaxy s24", "iphone 15", "nike shoes", "water bottle"]
    
    for query in trending_queries:
        try:
            # Determine category dynamically if possible
            category = None
            if query in ["boat earbuds", "samsung galaxy s24", "iphone 15"]:
                category = "electronics"
            elif query in ["floral dress"]:
                category = "fashion"
            elif query in ["nike shoes"]:
                category = "shoes"
            elif query in ["water bottle"]:
                category = "home"
                
            await run_scrape_pipeline(query, category=category, force=True)
        except Exception:
            continue
            
    await update_trending_json()

async def refresh_cached_searches() -> None:
    """Re-scrape all queries that are near TTL expiry (within 3 minutes of 15 min TTL)."""
    from scrapers.orchestration import run_scrape_pipeline
    
    cache_data = store.read("cache.json", {"searches": {}})
    searches = cache_data.get("searches", {})
    
    now = datetime.now(timezone.utc)
    expired_queries = []
    
    for q_hash, entry in searches.items():
        cached_at = datetime.fromisoformat(entry["cached_at"].replace("Z", "+00:00"))
        ttl_minutes = entry.get("ttl_minutes", 15)
        # Check if entry is older than (ttl - 3) minutes
        near_expiry = cached_at + timedelta(minutes=ttl_minutes - 3)
        if now >= near_expiry:
            expired_queries.append((entry["query"], entry.get("category")))
            
    for query, category in expired_queries:
        try:
            await run_scrape_pipeline(query, category=category, force=True)
        except Exception:
            continue

# Setup jobs
scheduler.add_job(refresh_trending_deals, "interval", minutes=30, id="refresh_trending")
scheduler.add_job(refresh_cached_searches, "interval", minutes=15, id="refresh_cache")
