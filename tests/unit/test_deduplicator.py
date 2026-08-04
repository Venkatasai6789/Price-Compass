import pytest
from core.deduplicator import calculate_similarity, find_matching_product_id, merge_offering_into_product

def test_title_similarity():
    # Similar products
    sim1 = calculate_similarity("Apple iPhone 15 (128 GB) - Pink", "Apple", "Apple iPhone 15 (128GB) - Pink", "Apple")
    assert sim1 >= 0.85
    
    # Different products
    sim2 = calculate_similarity("Apple iPhone 15 (128 GB) - Pink", "Apple", "Samsung Galaxy S24 Ultra", "Samsung")
    assert sim2 < 0.50

def test_find_matching_product():
    existing_db = {
        "prod_apple_iphone_15_pink": {
            "canonical_title": "Apple iPhone 15 (128 GB) - Pink",
            "brand": "Apple"
        }
    }
    
    new_item = {
        "title": "Apple iPhone 15 (128GB) - Pink",
        "brand": "Apple"
    }
    
    match_id = find_matching_product_id(new_item, existing_db)
    assert match_id == "prod_apple_iphone_15_pink"

def test_merge_offering():
    product_id = "prod_apple_iphone_15_pink"
    offering = {
        "title": "Apple iPhone 15 (128 GB) - Pink",
        "brand": "Apple",
        "category": "mobiles",
        "price": 67999,
        "mrp": 71499,
        "discount_percent": 5,
        "currency": "INR",
        "product_url": "https://www.flipkart.com/apple-iphone-15",
        "image_url": "https://...",
        "rating": 4.6,
        "reviews_count": 18000,
        "store": "Flipkart",
        "store_logo": "/static/logos/flipkart.svg"
    }
    
    product = merge_offering_into_product(product_id, offering, None)
    
    assert product["product_id"] == product_id
    assert len(product["platforms"]) == 1
    assert product["best_price"] == 67999
    
    # Add a second offering (cheaper)
    offering2 = offering.copy()
    offering2["store"] = "Amazon"
    offering2["store_logo"] = "/static/logos/amazon.svg"
    offering2["price"] = 65999
    offering2["discount_percent"] = 7
    
    updated_product = merge_offering_into_product(product_id, offering2, product)
    
    assert len(updated_product["platforms"]) == 2
    # The cheapest must occupy the first index
    assert updated_product["platforms"][0]["store"] == "Amazon"
    assert updated_product["platforms"][0]["label"] == "Best price"
    assert updated_product["platforms"][1]["label"] is None
    assert updated_product["best_price"] == 65999
    assert updated_product["best_store"] == "Amazon"
