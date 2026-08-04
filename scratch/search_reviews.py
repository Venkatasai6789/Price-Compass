import os

search_str = "reviews_count"
for root, dirs, files in os.walk("."):
    if "venv" in root or ".git" in root or ".gemini" in root:
        continue
    for file in files:
        path = os.path.join(root, file)
        try:
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
                if search_str in content:
                    print(f"Found in: {path}")
        except Exception as e:
            pass
