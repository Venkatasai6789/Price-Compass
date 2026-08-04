import urllib.request
import os

os.makedirs("static/logos", exist_ok=True)

urls = {
    "amazon": "https://upload.wikimedia.org/wikipedia/commons/a/a9/Amazon_logo.svg",
    "flipkart": "https://upload.wikimedia.org/wikipedia/commons/2/29/Flipkart_Logo.svg",
    "myntra": "https://upload.wikimedia.org/wikipedia/commons/b/bc/Myntra_Logo.svg",
    "ajio": "https://assets.ajio.com/static/img/Ajio-Logo.svg",
}

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
}

for name, url in urls.items():
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=10) as response:
            code = response.getcode()
            if code == 200:
                content = response.read()
                dest = f"static/logos/{name}.svg"
                with open(dest, "wb") as f:
                    f.write(content)
                print(f"Downloaded {name} logo successfully ({len(content)} bytes)")
            else:
                print(f"Failed to download {name} logo: HTTP {code}")
    except Exception as e:
        print(f"Error downloading {name} logo from {url}: {e}")
