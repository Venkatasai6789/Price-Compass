from locust import HttpUser, task, between

class PriceCompassLoadUser(HttpUser):
    # Simulated user wait time between tasks: 1 to 3 seconds
    wait_time = between(1, 3)
    
    # Store token and product_ids globally for simulated sessions
    token = None
    product_ids = ["prod_apple_iphone_15_pink", "prod_boat_airdopes_141_wireless_earbuds"]

    def on_start(self):
        """Simulates user registration and login to get auth token."""
        # Register a unique user for this virtual user session
        import uuid
        username = f"user_{uuid.uuid4().hex[:6]}"
        email = f"{username}@example.com"
        
        register_payload = {
            "first_name": "Load",
            "last_name": "Tester",
            "username": username,
            "email": email,
            "password": "password123"
        }
        
        # Self-register
        self.client.post("/api/v1/auth/register", json=register_payload)
        
        # Log in
        login_payload = {
            "email": email,
            "password": "password123"
        }
        r = self.client.post("/api/v1/auth/login", json=login_payload)
        if r.status_code == 200:
            self.token = r.json().get("access_token")

    @task(3)
    def test_trending(self):
        """Hits trending deals endpoint (highly accessed)."""
        self.client.get("/api/v1/products/trending")

    @task(5)
    def test_search(self):
        """Simulates a user searching for items."""
        import random
        queries = ["iphone", "samsung", "boat", "shoes", "bottle"]
        q = random.choice(queries)
        self.client.get(f"/api/v1/products/search?q={q}")

    @task(2)
    def test_product_detail(self):
        """Hits product details view."""
        import random
        pid = random.choice(self.product_ids)
        self.client.get(f"/api/v1/products/{pid}")

    @task(1)
    def test_favorites_flow(self):
        """Simulates adding, retrieving, and removing a product from favorites tray."""
        if not self.token:
            return
            
        headers = {"Authorization": f"Bearer {self.token}"}
        pid = "prod_apple_iphone_15_pink"
        
        # 1. Add to favorites
        self.client.post(f"/api/v1/favorites/{pid}", headers=headers)
        
        # 2. Get favorites list
        self.client.get("/api/v1/favorites", headers=headers)
        
        # 3. Remove from favorites
        self.client.delete(f"/api/v1/favorites/{pid}", headers=headers)
