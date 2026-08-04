import urllib.request
import json
import urllib.parse

filename = "File:Meesho logo.png"
headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
}

try:
    encoded_name = urllib.parse.quote(filename)
    url = f"https://commons.wikimedia.org/w/api.php?action=query&titles={encoded_name}&prop=imageinfo&iiprop=url&format=json"
    
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=10) as response:
        data = json.loads(response.read().decode("utf-8"))
        pages = data.get("query", {}).get("pages", {})
        for page_id, page_info in pages.items():
            imageinfo = page_info.get("imageinfo", [])
            if imageinfo:
                direct_url = imageinfo[0].get("url")
                print(f"Resolved Meesho direct URL: {direct_url}")
                
                # Download it
                dl_req = urllib.request.Request(direct_url, headers=headers)
                with urllib.request.urlopen(dl_req, timeout=10) as dl_resp:
                    content = dl_resp.read()
                    with open("static/logos/meesho.png", "wb") as f:
                        f.write(content)
                    print(f"Downloaded meesho.png successfully ({len(content)} bytes)")
except Exception as e:
    print(f"Error: {e}")
