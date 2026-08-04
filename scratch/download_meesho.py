import urllib.request

url = "https://upload.wikimedia.org/wikipedia/commons/e/e0/Meesho_logo.png"
headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
}

try:
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=10) as response:
        content = response.read()
        with open("static/logos/meesho.png", "wb") as f:
            f.write(content)
        print(f"Downloaded meesho.png successfully ({len(content)} bytes)")
except Exception as e:
    print(f"Error downloading meesho.png: {e}")
