with open("static/app.js", "r", encoding="utf-8") as f:
    for i, line in enumerate(f, 1):
        if "image_url" in line or "imgUrl" in line:
            print(f"Line {i}: {line.strip()}")
