from typing import Optional, List
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, HttpUrl

from storage.json_store import JSONStore
from scrapers.orchestration import run_scrape_pipeline, scrape_single_url, generate_query_hash

router = APIRouter(prefix="/products", tags=["products"])
store = JSONStore()

class LookupURLRequest(BaseModel):
    url: str

@router.get("/search")
async def search_products(
    q: str,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=50),
    category: Optional[str] = None,
    sort: Optional[str] = "relevance"
):
    # Check if there's a cached search to see if "cached" key is true/false
    query_hash = generate_query_hash(q, category)
    cache_data = store.read("cache.json", {"searches": {}})
    searches = cache_data.get("searches", {})
    cache_hit = False
    
    if query_hash in searches:
        cache_hit = True
        
    # Trigger scrape pipeline
    results = await run_scrape_pipeline(q, category=category)
    
    # Apply sorting
    if sort == "price_asc":
        results.sort(key=lambda x: x.get("best_price", 0))
    elif sort == "price_desc":
        results.sort(key=lambda x: x.get("best_price", 0), reverse=True)
    elif sort == "rating":
        results.sort(key=lambda x: x.get("rating", 0.0), reverse=True)
    elif sort == "discount":
        results.sort(key=lambda x: x.get("discount_percent", 0), reverse=True)
        
    # Apply pagination
    total = len(results)
    start_idx = (page - 1) * limit
    end_idx = start_idx + limit
    paginated_results = results[start_idx:end_idx]
    
    # Retrieve scraped timestamp
    scraped_at = None
    if query_hash in searches:
        scraped_at = searches[query_hash]["cached_at"]
    else:
        from core.normalizer import datetime_now_iso
        scraped_at = datetime_now_iso()
        
    return {
        "query": q,
        "total": total,
        "page": page,
        "results": paginated_results,
        "cached": cache_hit,
        "scraped_at": scraped_at
    }

@router.get("/trending")
def get_trending(
    category: Optional[str] = None,
    limit: int = Query(10, ge=1, le=20)
):
    trending_data = store.read("trending.json", {"trending": [], "last_refreshed": None})
    items = trending_data.get("trending", [])
    
    # Filter by category if requested
    if category and category.lower() != "all":
        items = [i for i in items if i.get("category", "").lower() == category.lower()]
        
    products_data = store.read("products.json", {"products": {}})
    products = products_data.get("products", {})
    
    full_items = []
    for item in items:
        pid = item.get("product_id")
        if pid in products:
            prod_detail = products[pid]
            merged = {
                "product_id": pid,
                "canonical_title": prod_detail.get("canonical_title", item.get("canonical_title")),
                "brand": prod_detail.get("brand", item.get("brand")),
                "image_url": prod_detail.get("image_url", item.get("image_url")),
                "best_price": prod_detail.get("best_price", item.get("best_price")),
                "best_store": prod_detail.get("best_store", item.get("best_store")),
                "best_url": prod_detail.get("best_url", item.get("best_url")),
                "discount_percent": prod_detail.get("discount_percent", item.get("discount_percent")),
                "category": prod_detail.get("category", item.get("category")),
                "rating": prod_detail.get("rating", 0.0),
                "review_count": prod_detail.get("review_count", 0),
                "platforms": prod_detail.get("platforms", [])
            }
            full_items.append(merged)
        else:
            full_items.append(item)
            
    return {
        "trending": full_items[:limit],
        "last_refreshed": trending_data.get("last_refreshed")
    }

@router.get("/{product_id}")
def get_product_detail(product_id: str):
    products_data = store.read("products.json", {"products": {}})
    products = products_data.get("products", {})
    
    if product_id not in products:
        raise HTTPException(status_code=404, detail="Product not found")
        
    product = products[product_id]
    
    # Guarantee platforms array is sorted by price ascending
    product["platforms"].sort(key=lambda x: x["price"])
    return product

@router.post("/lookup-url")
async def lookup_url(req: LookupURLRequest):
    product = await scrape_single_url(req.url)
    if not product:
        raise HTTPException(status_code=400, detail="Unsupported platform URL or failed to scrape product")
        
    product["platforms"].sort(key=lambda x: x["price"])
    return product

@router.post("/{product_id}/refresh")
async def force_refresh_product(product_id: str):
    products_data = store.read("products.json", {"products": {}})
    products = products_data.get("products", {})
    
    if product_id not in products:
        raise HTTPException(status_code=404, detail="Product not found")
        
    product = products[product_id]
    canonical_title = product.get("canonical_title")
    category = product.get("category")
    
    # Re-scrape using pipeline
    await run_scrape_pipeline(canonical_title, category=category, force=True)
    
    # Reload product details
    products_data = store.read("products.json", {"products": {}})
    products = products_data.get("products", {})
    refreshed_product = products.get(product_id)
    
    if not refreshed_product:
        raise HTTPException(status_code=500, detail="Failed to refresh product data")
        
    return {
        "success": True,
        "product_id": product_id,
        "message": "Prices refreshed successfully",
        "new_best_price": refreshed_product["best_price"],
        "new_best_store": refreshed_product["best_store"]
    }
