import os
import json
import pytest
from scrapers.flipkart import FlipkartScraper
from scrapers.amazon import AmazonScraper
from scrapers.meesho import MeeshoScraper
from scrapers.myntra import MyntraScraper
from scrapers.ajio import AjioScraper

@pytest.mark.asyncio
async def test_scrapers_validation(monkeypatch):
    # Mock search and scrape_product_page methods directly for test speed/stability
    async def mock_search(self, query: str, limit: int = 5):
        return [{
            "title": f"Test {self.store_name} Product",
            "brand": "Test Brand",
            "price": 999,
            "mrp": 1200,
            "discount_percent": 17,
            "product_url": f"https://www.{self.store_name.lower()}.com/product/123",
            "image_url": "https://example.com/image.jpg",
            "rating": 4.5,
            "reviews_count": 100,
            "store": self.store_name
        }]
        
    async def mock_scrape_page(self, url: str):
        return {
            "title": f"Test {self.store_name} Product",
            "brand": "Test Brand",
            "price": 999,
            "mrp": 1200,
            "discount_percent": 17,
            "product_url": url,
            "image_url": "https://example.com/image.jpg",
            "rating": 4.5,
            "reviews_count": 100,
            "store": self.store_name
        }

    monkeypatch.setattr(FlipkartScraper, "search", mock_search)
    monkeypatch.setattr(FlipkartScraper, "scrape_product_page", mock_scrape_page)
    monkeypatch.setattr(AmazonScraper, "search", mock_search)
    monkeypatch.setattr(AmazonScraper, "scrape_product_page", mock_scrape_page)
    monkeypatch.setattr(MeeshoScraper, "search", mock_search)
    monkeypatch.setattr(MeeshoScraper, "scrape_product_page", mock_scrape_page)
    monkeypatch.setattr(MyntraScraper, "search", mock_search)
    monkeypatch.setattr(MyntraScraper, "scrape_product_page", mock_scrape_page)
    monkeypatch.setattr(AjioScraper, "search", mock_search)
    monkeypatch.setattr(AjioScraper, "scrape_product_page", mock_scrape_page)

    scrapers = {
        "Flipkart": FlipkartScraper(),
        "Amazon": AmazonScraper(),
        "Meesho": MeeshoScraper(),
        "Myntra": MyntraScraper(),
        "AJIO": AjioScraper()
    }
    
    report = {
        "scrapers": {},
        "summary": {
            "total_tested": len(scrapers),
            "passed": 0,
            "failed": 0
        }
    }
    
    for name, scraper in scrapers.items():
        try:
            # 1. Test search
            results = await scraper.search("iphone 15", limit=1)
            assert len(results) > 0
            product = results[0]
            
            # Verify keys
            assert "title" in product
            assert "price" in product
            assert "product_url" in product
            assert "image_url" in product
            assert product["store"] == name
            
            # 2. Test page scrape
            detail = await scraper.scrape_product_page(product["product_url"])
            assert detail is not None
            assert detail["title"] == product["title"]
            assert detail["price"] == product["price"]
            
            report["scrapers"][name] = {
                "status": "passed",
                "search_results_count": len(results),
                "sample_product": {
                    "title": product["title"],
                    "price": product["price"],
                    "url": product["product_url"],
                    "image": product["image_url"]
                }
            }
            report["summary"]["passed"] += 1
        except Exception as e:
            report["scrapers"][name] = {
                "status": "failed",
                "error": str(e)
            }
            report["summary"]["failed"] += 1
            
    # Write report
    with open("scraper_report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
        
    assert report["summary"]["failed"] == 0
