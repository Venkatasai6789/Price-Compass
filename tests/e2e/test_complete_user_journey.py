import os
import shutil
import tempfile
import pytest
from httpx import AsyncClient, ASGITransport
from main import app
from storage.json_store import JSONStore
import main

# Test database fixture
@pytest.fixture(autouse=True)
def setup_test_db():
    # Setup temporary directory for test storage
    temp_dir = tempfile.mkdtemp()
    test_store = JSONStore(db_dir=temp_dir)
    
    # Override store in main and routing modules
    main.store = test_store
    
    # Initialize empty db files
    test_store.read("users.json", {"users": []})
    
    mock_products = {
        "prod_apple_iphone_15_black_128_gb": {
            "product_id": "prod_apple_iphone_15_black_128_gb",
            "canonical_title": "Apple iPhone 15 (Black, 128 GB)",
            "brand": "Apple",
            "category": "mobiles",
            "best_price": 65999,
            "best_store": "Amazon",
            "best_url": "https://www.amazon.in/dp/example15",
            "discount_percent": 18,
            "rating": 4.6,
            "review_count": 1280,
            "image_url": "https://example.com/iphone15.jpg",
            "platforms": [
                {
                    "store": "Amazon",
                    "store_logo": "/static/logos/amazon.svg",
                    "price": 65999,
                    "mrp": 79900,
                    "discount_percent": 18,
                    "currency": "INR",
                    "product_url": "https://www.amazon.in/dp/example15",
                    "availability": "in_stock",
                    "label": "Best price"
                }
            ]
        },
        "prod_samsung_galaxy_s24_5g_256gb": {
            "product_id": "prod_samsung_galaxy_s24_5g_256gb",
            "canonical_title": "Samsung Galaxy S24 5G (256GB)",
            "brand": "Samsung",
            "category": "mobiles",
            "best_price": 74999,
            "best_store": "Flipkart",
            "best_url": "https://www.flipkart.com/dp/examples24",
            "discount_percent": 16,
            "rating": 4.5,
            "review_count": 850,
            "image_url": "https://example.com/s24.jpg",
            "platforms": [
                {
                    "store": "Flipkart",
                    "store_logo": "/static/logos/flipkart.svg",
                    "price": 74999,
                    "mrp": 89900,
                    "discount_percent": 16,
                    "currency": "INR",
                    "product_url": "https://www.flipkart.com/dp/examples24",
                    "availability": "in_stock",
                    "label": "Best price"
                },
                {
                    "store": "Amazon",
                    "store_logo": "/static/logos/amazon.svg",
                    "price": 75999,
                    "mrp": 89900,
                    "discount_percent": 15,
                    "currency": "INR",
                    "product_url": "https://www.amazon.in/dp/examples24",
                    "availability": "in_stock",
                    "label": ""
                }
            ]
        }
    }
    test_store.write("products.json", {"products": mock_products})
    test_store.read("favorites.json", {"favorites": {}})
    test_store.read("cache.json", {"searches": {}})
    test_store.read("trending.json", {"trending": [], "last_refreshed": None})
    
    # Override in other modules
    from api import auth, products, favorites, health
    from core import auth as core_auth, scheduler as core_scheduler
    from scrapers import orchestration
    
    auth.store = test_store
    products.store = test_store
    favorites.store = test_store
    health.store = test_store
    core_auth.store = test_store
    core_scheduler.store = test_store
    orchestration.store = test_store
    
    # Enable mock scrape in test environment
    os.environ["MOCK_SCRAPE"] = "true"
    
    yield
    
    # Teardown
    shutil.rmtree(temp_dir)

@pytest.mark.asyncio
async def test_complete_user_journey():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        
        # ----------------------------------------------------
        # Scenario 1: Register -> Login -> Search -> Favorite -> Verify -> Remove
        # ----------------------------------------------------
        
        # 1. Register
        register_payload = {
            "first_name": "Test",
            "last_name": "User",
            "username": "testuser",
            "email": "testuser@example.com",
            "password": "password123"
        }
        r = await ac.post("/api/v1/auth/register", json=register_payload)
        assert r.status_code == 201
        assert r.json()["success"] is True
        
        # 2. Login
        login_payload = {
            "email": "testuser@example.com",
            "password": "password123"
        }
        r = await ac.post("/api/v1/auth/login", json=login_payload)
        assert r.status_code == 200
        token_data = r.json()
        assert "access_token" in token_data
        token = token_data["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # 3. Search iPhone 15
        r = await ac.get("/api/v1/products/search?q=iPhone 15")
        assert r.status_code == 200
        search_data = r.json()
        assert search_data["total"] > 0
        products_list = search_data["results"]
        target_product = products_list[0]
        product_id = target_product["product_id"]
        
        # 4. Open Product Details
        r = await ac.get(f"/api/v1/products/{product_id}")
        assert r.status_code == 200
        detail = r.json()
        assert detail["product_id"] == product_id
        
        # Check initial favorite status
        r = await ac.get(f"/api/v1/favorites/check/{product_id}", headers=headers)
        assert r.status_code == 200
        assert r.json()["is_favorited"] is False
        
        # 5. Favorite Product
        r = await ac.post(f"/api/v1/favorites/{product_id}", headers=headers)
        assert r.status_code == 201
        assert r.json()["success"] is True
        
        # 6. Verify Favorite
        r = await ac.get(f"/api/v1/favorites/check/{product_id}", headers=headers)
        assert r.status_code == 200
        assert r.json()["is_favorited"] is True
        
        # Retrieve favorites tray
        r = await ac.get("/api/v1/favorites", headers=headers)
        assert r.status_code == 200
        favorites_list = r.json()["favorites"]
        assert len(favorites_list) == 1
        assert favorites_list[0]["product_id"] == product_id
        
        # 7. Remove Favorite
        r = await ac.delete(f"/api/v1/favorites/{product_id}", headers=headers)
        assert r.status_code == 200
        assert r.json()["success"] is True
        
        # Verify removed
        r = await ac.get(f"/api/v1/favorites/check/{product_id}", headers=headers)
        assert r.status_code == 200
        assert r.json()["is_favorited"] is False
        
        # ----------------------------------------------------
        # Scenario 2: Search Samsung S24 (Verify sorted by price)
        # ----------------------------------------------------
        r = await ac.get("/api/v1/products/search?q=Samsung S24&sort=price_asc")
        assert r.status_code == 200
        search_data = r.json()
        assert len(search_data["results"]) > 0
        results = search_data["results"]
        # Verify sorted ascending
        prices = [p["best_price"] for p in results]
        assert prices == sorted(prices)
        
        # ----------------------------------------------------
        # Scenario 3: Lookup Flipkart URL (Verify cross-platform comparison generated)
        # ----------------------------------------------------
        lookup_payload = {
            "url": "https://www.flipkart.com/apple-iphone-15-pink-128-gb/p/itm123"
        }
        r = await ac.post("/api/v1/products/lookup-url", json=lookup_payload)
        assert r.status_code == 200
        comparison = r.json()
        assert len(comparison["platforms"]) > 0
        # Check cheapest is at Index 0
        prices = [p["price"] for p in comparison["platforms"]]
        assert prices == sorted(prices)
        assert comparison["platforms"][0]["label"] == "Best price"
        
        # ----------------------------------------------------
        # Scenario 4: Trending endpoint
        # ----------------------------------------------------
        # Populate trending deals manually to test (since startup task runs in background async)
        from core.scheduler import refresh_trending_deals
        await refresh_trending_deals()
        
        r = await ac.get("/api/v1/products/trending")
        assert r.status_code == 200
        trending = r.json()["trending"]
        assert len(trending) > 0
        
        # ----------------------------------------------------
        # Scenario 5: Image proxy
        # ----------------------------------------------------
        target_img_url = "https://rukminim2.flixcart.com/image/832/832/xif0q/mobile/k/l/l/-original-imagtc5fz5gkq3nt.jpeg"
        # URL encode
        r = await ac.get(f"/api/v1/image-proxy?url={target_img_url}")
        assert r.status_code == 200
        # In mock mode or if fetch fails/succeeds, it should return binary content
        assert len(r.content) > 0
