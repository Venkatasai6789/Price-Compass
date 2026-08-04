import os
import time
import subprocess
import pytest
from playwright.sync_api import sync_playwright

PORT = 8199
BASE_URL = f"http://127.0.0.1:{PORT}"

@pytest.fixture(scope="module", autouse=True)
def run_server():
    """Starts the FastAPI backend as a subprocess for testing with an isolated database."""
    import tempfile
    import shutil
    from storage.json_store import JSONStore
    
    temp_dir = tempfile.mkdtemp()
    test_store = JSONStore(db_dir=temp_dir)
    
    # Initialize db structures and seed mock products
    test_store.read("users.json", {"users": []})
    test_store.read("favorites.json", {"favorites": {}})
    test_store.read("cache.json", {"searches": {}})
    test_store.read("trending.json", {"trending": [], "last_refreshed": None})
    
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
    
    env = os.environ.copy()
    # Force mock mode for scraper reliability
    env["MOCK_SCRAPE"] = "true"
    env["PORT"] = str(PORT)
    env["DB_DIR"] = temp_dir
    
    # Run uvicorn main:app
    cmd = ["python", "-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", str(PORT)]
    print(f"Launching test server: {' '.join(cmd)}")
    server_process = subprocess.Popen(
        cmd,
        env=env,
        stdout=None,
        stderr=None,
        text=True
    )
    
    # Wait for server to boot
    time.sleep(3.0)
    
    # Ensure it didn't crash
    if server_process.poll() is not None:
        print("Server failed to start!")
        shutil.rmtree(temp_dir)
        raise RuntimeError("FastAPI test server failed to launch.")
        
    yield server_process
    
    # Terminate server
    print("Stopping test server...")
    server_process.terminate()
    try:
        server_process.wait(timeout=5.0)
    except subprocess.TimeoutExpired:
        server_process.kill()
        
    # Cleanup database files
    shutil.rmtree(temp_dir)

def test_e2e_flow():
    """Performs full end-to-end browser integration testing."""
    with sync_playwright() as p:
        # Launch browser headless
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        
        # 1. Navigate to landing page
        print("Navigating to PriceCompass...")
        page.goto(BASE_URL)
        page.wait_for_load_state("networkidle")
        
        # Verify title & brand elements
        assert "PriceCompass" in page.title()
        assert page.locator(".logo span").text_content() == "PRICECOMPASS"
        
        # 2. Check Radar Nodes
        print("Verifying interactive radar nodes...")
        # Hover over radar node 1
        radar_node_1 = page.locator(".radar-node").nth(0)
        radar_node_1.hover()
        # Verify node label text
        node_1_store = radar_node_1.locator(".radar-node-label").text_content()
        assert any(store in node_1_store.upper() for store in ["AMAZON", "FLIPKART", "MEESHO", "MYNTRA", "AJIO"])
        
        # 3. Perform a Search
        print("Testing search and results...")
        search_input = page.locator("#header-search-input")
        search_input.fill("iphone 15")
        
        # Submit the search form
        search_input.press("Enter")
        page.wait_for_load_state("networkidle")
        time.sleep(2.0) # wait for mock scrape pipeline simulation
        
        # Verify grid display
        grid_title = page.locator("#grid-title-display").text_content()
        assert "IPHONE 15" in grid_title
        
        # Verify items loaded in grid
        first_product_card = page.locator("#main-products-grid .product-card").first
        first_title = first_product_card.locator(".product-title").text_content()
        assert "IPHONE 15" in first_title.upper()
        
        # 4. Open Product Detail Modal
        print("Testing product details modal...")
        first_product_card.click()
        time.sleep(1.0)
        
        # Verify modal is visible
        modal_backdrop = page.locator("#app-modal-backdrop")
        modal_content = page.locator("#modal-content-area")
        assert "open" in modal_backdrop.get_attribute("class")
        modal_title = modal_content.locator(".modal-title").text_content()
        assert "IPHONE 15" in modal_title.upper()
        
        # Check comparison row count
        rows = modal_content.locator(".comparison-row")
        assert rows.count() > 0
        
        # Verify the BUY link exists and has correct href format
        buy_link = rows.first.locator("a.btn-primary")
        assert buy_link.is_visible()
        href = buy_link.get_attribute("href")
        assert "http" in href
        
        # Close modal
        page.locator("#btn-modal-close").click()
        time.sleep(0.5)
        assert "open" not in modal_backdrop.get_attribute("class")
        
        # 5. Product URL Lookup
        print("Testing product URL lookup...")
        page.locator("#nav-btn-home").click()
        time.sleep(0.5)
        url_input = page.locator("#hero-url-input")
        url_input.fill("https://www.flipkart.com/apple-iphone-15-pink-128-gb/p/itm123")
        
        page.locator("#hero-url-form button[type='submit']").click()
        time.sleep(2.0) # wait for lookup simulation
        
        # Details modal should open automatically on success
        assert "open" in modal_backdrop.get_attribute("class")
        lookup_title = modal_content.locator(".modal-title").text_content()
        assert "IPHONE 15" in lookup_title.upper()
        
        # Close modal
        page.locator("#btn-modal-close").click()
        time.sleep(0.5)
        
        # 6. User Auth & Watchlist
        print("Testing Registration and Login...")
        # Capture the title of the first card to verify it in the watchlist later
        first_card = page.locator("#main-products-grid .product-card").first
        target_title = first_card.locator(".product-title").text_content().strip().upper()
        
        # Try adding to watchlist while logged out -> triggers login modal
        watchlist_btn = first_card.locator(".btn-favorite-card")
        watchlist_btn.click()
        time.sleep(0.5)
        
        # Login modal should be visible
        assert "open" in modal_backdrop.get_attribute("class")
        assert page.locator("#auth-login-view").count() > 0
        
        # Go to register
        modal_content.locator("#link-show-register").click()
        time.sleep(0.5)
        assert page.locator("#auth-register-view").count() > 0
        
        # Fill registration details
        username = f"testuser_{int(time.time())}"
        email = f"{username}@domain.com"
        
        modal_content.locator("#reg-first-name").fill("Test")
        modal_content.locator("#reg-last-name").fill("User")
        modal_content.locator("#reg-username").fill(username)
        modal_content.locator("#reg-email").fill(email)
        modal_content.locator("#reg-password").fill("password123")
        
        # Submit registration
        modal_content.locator("#register-form button[type='submit']").click()
        time.sleep(1.0)
        
        # Registration success toast should show and switch back to login
        assert page.locator("#auth-login-view").count() > 0
        
        # Log in
        modal_content.locator("#login-email").fill(email)
        modal_content.locator("#login-password").fill("password123")
        modal_content.locator("#login-form button[type='submit']").click()
        time.sleep(1.0)
        
        # Modal should close and login widget show user
        assert "open" not in modal_backdrop.get_attribute("class")
        assert page.locator("#auth-nav-container").text_content().upper() == "LOGOUT" or "HI, " in page.locator("#auth-nav-container").text_content().upper()
        
        # 7. Add favorite & Watchlist tray
        print("Testing watchlist saving...")
        # Add first card to watchlist
        watchlist_btn.click()
        time.sleep(0.5)
        
        # Open watchlist drawer
        page.locator("#nav-btn-watchlist").click()
        time.sleep(0.5)
        
        # Watchlist panel should be visible and contain the favorited item
        drawer_body = page.locator("#app-drawer-body")
        assert drawer_body.is_visible()
        assert drawer_body.locator(".watchlist-item").count() == 1
        saved_title = drawer_body.locator(".watchlist-item-title").text_content().strip().upper()
        assert target_title in saved_title or saved_title in target_title
        
        # Close watchlist drawer
        page.locator("#btn-drawer-close").click()
        time.sleep(0.5)
        assert not drawer_body.is_visible()
        
        # 8. Log out
        print("Testing logout...")
        page.locator("#btn-logout").click()
        time.sleep(0.5)
        assert page.locator("#btn-header-login").is_visible()
        
        browser.close()
        print("E2E verification completed successfully!")

if __name__ == "__main__":
    pytest.main(["-v", __file__])
