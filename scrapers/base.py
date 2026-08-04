import abc
import random
import time
from typing import Dict, Any, List, Optional

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:126.0) Gecko/20100101 Firefox/126.0",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Edge/123.0.0.0"
]

class BaseScraper(abc.ABC):
    def __init__(self, store_name: str):
        self.store_name = store_name

    def get_headers(self) -> Dict[str, str]:
        """Generates typical browser headers with a random User-Agent."""
        return {
            "User-Agent": random.choice(USER_AGENTS),
            "Accept-Language": "en-IN,en;q=0.9,hi;q=0.8",
            "Accept-Encoding": "gzip, deflate, br",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
            "DNT": "1",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1"
        }

    def apply_delay(self) -> None:
        """Applies a Poisson-distributed delay with mean of 2.0 seconds to throttle scraping."""
        import os
        if os.getenv("MOCK_SCRAPE", "false").lower() == "true":
            return
        # Poisson distribution approximation: lambda = 2.0
        # Wait time generated using exponential distribution (standard way to generate Poisson intervals)
        delay = random.expovariate(1.0 / 2.0)
        # Clamp between 1.0 and 4.0 seconds for safety
        delay = max(1.0, min(delay, 4.0))
        time.sleep(delay)


    def calculate_quality_score(self, item: Dict[str, Any]) -> float:
        """
        Calculates a data quality score (0.0 to 1.0) for a scraped item.
        Scores based on presence of title, price, url, image, and rating.
        """
        score = 0.0
        if item.get("title"):
            score += 0.3
        if item.get("price") and int(item["price"]) > 0:
            score += 0.3
        if item.get("product_url"):
            score += 0.2
        if item.get("image_url") or item.get("image"):
            score += 0.1
        if item.get("rating") is not None:
            score += 0.1
        return round(score, 2)

    def is_high_quality(self, item: Dict[str, Any], min_score: float = 0.6) -> bool:
        """Determines if the item quality is acceptable for persistence."""
        return self.calculate_quality_score(item) >= min_score

    @abc.abstractmethod
    async def search(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Performs a search for products on the platform."""
        pass

    @abc.abstractmethod
    async def scrape_product_page(self, url: str) -> Optional[Dict[str, Any]]:
        """Scrapes a single product page directly."""
        pass
