import asyncio
from bs4 import BeautifulSoup
from curl_cffi import requests

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
}

r = requests.get("https://www.amazon.in/s?k=iphone+15", headers=headers, impersonate="chrome")
soup = BeautifulSoup(r.text, "lxml")
card = soup.select_one("div[data-component-type='s-search-result']")

if card:
    print("=== Card Selectors ===")
    
    # Selector: a.a-link-normal h2 span
    sel_1 = card.select_one("a.a-link-normal h2 span")
    print(f"a.a-link-normal h2 span: {repr(sel_1.text.strip()) if sel_1 else None}")
    
    # Selector: h2.a-spacing-none span
    sel_2 = card.select_one("h2.a-spacing-none span")
    print(f"h2.a-spacing-none span: {repr(sel_2.text.strip()) if sel_2 else None}")

    # Selector: h2.a-size-medium span
    sel_3 = card.select_one("h2.a-size-medium span")
    print(f"h2.a-size-medium span: {repr(sel_3.text.strip()) if sel_3 else None}")

    # Selector: h2.a-size-base-plus span
    sel_4 = card.select_one("h2.a-size-base-plus span")
    print(f"h2.a-size-base-plus span: {repr(sel_4.text.strip()) if sel_4 else None}")
    
    # Selector: a.s-underline-link h2 span
    sel_5 = card.select_one("a.s-underline-link h2 span")
    print(f"a.s-underline-link h2 span: {repr(sel_5.text.strip()) if sel_5 else None}")
else:
    print("No card found.")
