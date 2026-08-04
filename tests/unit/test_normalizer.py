import pytest
from core.normalizer import clean_price, clean_rating, clean_reviews, normalize_product, infer_brand

def test_price_cleaning():
    assert clean_price("₹67,999.00") == 67999
    assert clean_price("Rs. 1,200") == 1200
    assert clean_price(599) == 599
    assert clean_price(None) == 0

def test_rating_cleaning():
    assert clean_rating("4.5 out of 5") == 4.5
    assert clean_rating("4.1 / 5") == 4.1
    assert clean_rating(4.7) == 4.7
    assert clean_rating(None) == 0.0

def test_reviews_cleaning():
    assert clean_reviews("12,834 Reviews") == 12834
    assert clean_reviews(520) == 520
    assert clean_reviews(None) == 0

def test_product_normalization():
    raw = {
        "title": "  Apple iPhone 15 (Pink, 128 GB)  ",
        "price": "₹67,999",
        "mrp": "₹71,499",
        "product_url": "https://www.flipkart.com/apple-iphone-15",
        "image_url": "https://rukminim2.flixcart.com/image/...",
        "rating": "4.6",
        "store": "Flipkart"
    }
    
    normalized = normalize_product(raw)
    
    assert normalized["title"] == "Apple iPhone 15 (Pink, 128 GB)"
    assert normalized["price"] == 67999
    assert normalized["mrp"] == 71499
    assert normalized["discount_percent"] == 5
    assert normalized["brand"] == "Apple"
    assert normalized["category"] == "mobiles"
    assert normalized["store_logo"] == "/static/logos/flipkart.svg"
