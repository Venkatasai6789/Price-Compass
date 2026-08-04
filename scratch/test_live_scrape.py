import asyncio
import os
from scrapers.amazon import AmazonScraper
from scrapers.flipkart import FlipkartScraper

async def main():
    os.environ["MOCK_SCRAPE"] = "false"
    print("Testing AmazonScraper...")
    amazon = AmazonScraper()
    amazon_res = await amazon.search("iphone 15", limit=2)
    print("Amazon Results:")
    for r in amazon_res:
        print(f"- Title: {r.get('title')}")
        print(f"  Price: {r.get('price')}")
        print(f"  Image: {r.get('image_url')}")
        print(f"  Rating: {r.get('rating')}")
        print(f"  Reviews: {r.get('review_count')}")
        print(f"  URL: {r.get('product_url')}")

    print("\nTesting FlipkartScraper...")
    flipkart = FlipkartScraper()
    fk_res = await flipkart.search("iphone 15", limit=2)
    print("Flipkart Results:")
    for r in fk_res:
        print(f"- Title: {r.get('title')}")
        print(f"  Price: {r.get('price')}")
        print(f"  Image: {r.get('image_url')}")
        print(f"  Rating: {r.get('rating')}")
        print(f"  Reviews: {r.get('review_count')}")
        print(f"  URL: {r.get('product_url')}")

if __name__ == "__main__":
    asyncio.run(main())
