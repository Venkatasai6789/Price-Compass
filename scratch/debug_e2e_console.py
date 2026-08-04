import os
import time
import subprocess
from playwright.sync_api import sync_playwright

PORT = 8199
BASE_URL = f"http://127.0.0.1:{PORT}"

def run_debug():
    env = os.environ.copy()
    env["MOCK_SCRAPE"] = "true"
    env["PORT"] = str(PORT)
    cmd = ["python", "-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", str(PORT)]
    print("Launching test server...")
    server = subprocess.Popen(cmd, env=env)
    time.sleep(3.0)

    try:
        with sync_playwright() as p:
            print("Launching browser...")
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()

            page.on("console", lambda msg: print(f"[BROWSER CONSOLE] {msg.type}: {msg.text}"))
            page.on("pageerror", lambda err: print(f"[BROWSER ERROR] {err}"))

            print("Navigating...")
            page.goto(BASE_URL)
            page.wait_for_load_state("networkidle")

            # Search first to populate grid
            print("Performing search...")
            search_input = page.locator("#header-search-input")
            search_input.fill("iphone 15")
            search_input.press("Enter")
            time.sleep(2.0)

            # Click home to reset
            print("Clicking home...")
            page.locator("#nav-btn-home").click()
            time.sleep(1.0) # wait for trending deals to load

            # Try to click the favorite button
            print("Clicking favorite button...")
            first_card = page.locator("#main-products-grid .product-card").first
            watchlist_btn = first_card.locator(".btn-favorite-card")
            watchlist_btn.click()
            time.sleep(1.0)

            modal_backdrop = page.locator("#app-modal-backdrop")
            print(f"Modal backdrop classes: {modal_backdrop.get_attribute('class')}")
            
            modal_content = page.locator("#modal-content-area")
            print(f"Modal content HTML: {modal_content.inner_html()[:500]}")

            browser.close()
    finally:
        print("Stopping server...")
        server.terminate()
        server.wait()

if __name__ == "__main__":
    run_debug()
