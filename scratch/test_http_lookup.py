import httpx
import sys

def main():
    url = "http://127.0.0.1:8000/api/v1/products/lookup-url"
    payload = {
        "url": "https://www.amazon.in/dp/B0DGHT4K6Q"
    }
    print("Testing POST request to:", url)
    try:
        r = httpx.post(url, json=payload, timeout=30)
        print("Status code:", r.status_code)
        if r.status_code == 200:
            print("Response product ID:", r.json().get("product_id"))
            print("Response platforms:", [p.get("store_name") for p in r.json().get("platforms", [])])
        else:
            print("Error detail:", r.text)
    except Exception as e:
        print("HTTP error:", e)

if __name__ == "__main__":
    main()
