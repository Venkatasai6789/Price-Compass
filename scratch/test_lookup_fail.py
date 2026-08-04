import asyncio
import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from scrapers.orchestration import scrapers, run_scrape_pipeline, scrape_single_url

async def main():
    os.environ["MOCK_SCRAPE"] = "false"
    
    url = "https://www.amazon.in/dp/B0DGHT4K6Q"
    print("Testing full lookup URL workflow for:", url)
    
    # 1. Scrape the source product page first
    scraper = scrapers["Amazon"]
    source_product = await scraper.scrape_product_page(url)
    print("Source product:", source_product)
    
    if source_product:
        canonical_title = source_product["title"]
        category = source_product.get("category", "all")
        print(f"Canonical title: '{canonical_title}', Category: '{category}'")
        
        # 2. Let's run the cross search but capture any exceptions
        active_stores = ["Flipkart", "Amazon", "Meesho"]
        if category in ["fashion", "shoes", "all"]:
            active_stores.extend(["Myntra", "AJIO"])
            
        print("Scraping stores:", active_stores)
        tasks = []
        for store_name in active_stores:
            s = scrapers[store_name]
            tasks.append(s.search(canonical_title, limit=5))
            
        scraped_batches = await asyncio.gather(*tasks, return_exceptions=True)
        
        for i, store_name in enumerate(active_stores):
            batch = scraped_batches[i]
            if isinstance(batch, Exception):
                print(f"Store {store_name} failed with Exception: {batch}")
                import traceback
                traceback.print_exception(type(batch), batch, batch.__traceback__)
            else:
                print(f"Store {store_name} scraped {len(batch) if batch else 0} results")
                
        # 3. Call the actual scrape_single_url to see if it finishes or returns None
        res = await scrape_single_url(url)
        print("Final scrape_single_url result:", res)

if __name__ == "__main__":
    asyncio.run(main())
