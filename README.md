# PriceCompass — Dynamic E-Commerce Price Comparison Engine

PriceCompass is a modern, high-performance price comparison web application that aggregates live product listings from India's top e-commerce platforms — **Flipkart, Amazon.in, Meesho, Myntra, and AJIO** — and presents users with the cheapest options first, complete with direct buy links and multi-store price analytics.

---

## 📋 System Requirements

Before running the project, ensure your environment meets the following requirements:

- **Python**: `Python 3.10` or higher (Python 3.11 / 3.12 recommended)
- **Pip**: Latest version
- **Operating System**: Windows, macOS, or Linux
- **Internet Connection**: Active connection required for live web scraping

---

## 🚀 Step-by-Step Setup & Execution Instructions

Follow these step-by-step instructions after extracting the project ZIP archive.

### Step 1: Extract the ZIP Archive
Unzip the downloaded archive to your preferred directory.
```bash
# Example directory
cd PriceCompass
```

---

### Step 2: Create a Python Virtual Environment
Creating a virtual environment ensures clean, isolated dependency management.

**On Windows (PowerShell / Command Prompt):**
```powershell
python -m venv venv
venv\Scripts\activate
```

**On macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

---

### Step 3: Install Required Dependencies
Install all required Python packages listed in `requirements.txt`:
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

---

### Step 4: Install Playwright Browsers
PriceCompass relies on Playwright for headless browser automation and anti-bot bypass. Install the Chromium browser binary:
```bash
playwright install chromium
```

---

### Step 5: Configure Environment Variables
Ensure a `.env` file exists in the root project directory (a template is provided in the project). 

Create or verify `.env`:
```env
APP_ENV=development
SECRET_KEY=your-jwt-secret-key-here
JWT_ALGORITHM=HS256
JWT_EXPIRY_HOURS=24

ALLOWED_ORIGINS=http://localhost:8000,http://127.0.0.1:8000,http://localhost:3000

# Scraper Settings
MOCK_SCRAPE=false
SCRAPE_DELAY_MIN=1.5
SCRAPE_DELAY_MAX=3.0
PLAYWRIGHT_HEADLESS=true

# Server Config
HOST=0.0.0.0
PORT=8000
```

> **Note**: Set `MOCK_SCRAPE=false` for live real-time scraping, or `MOCK_SCRAPE=true` for offline testing mode using pre-seeded test datasets.

---

### Step 6: Run the PriceCompass Application
Start the FastAPI server using Uvicorn:
```bash
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

You should see output similar to:
```
INFO: Started server process
INFO: Waiting for application startup.
[INFO] Initializing database files...
[INFO] Starting scheduler...
[INFO] Application startup complete.
INFO: Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
```

---

### Step 7: Access the Application

Once the server is running, open your web browser and navigate to:

- 🌐 **Web Interface**: [http://localhost:8000](http://localhost:8000)
- 📚 **Interactive API Docs (Swagger UI)**: [http://localhost:8000/docs](http://localhost:8000/docs)
- 🔍 **Health Check Endpoint**: [http://localhost:8000/health](http://localhost:8000/health)

---

## 🧪 Running Automated Tests

To execute the complete E2E test suite covering all 48 PRD scenarios:

```bash
pytest tests/ -v
```

To run with test coverage reporting:
```bash
pytest tests/ -v --cov=. --cov-report=term-missing
```

---

## 📂 Project Architecture

```
PriceCompass/
├── api/                    # FastAPI endpoint routers (products, auth, favorites, images)
├── core/                   # Core business logic (normalizer, deduplicator, auth, scheduler)
├── scrapers/               # Multi-platform scrapers (Flipkart, Amazon, Meesho, Myntra, AJIO)
├── storage/                # Thread-safe JSON persistence layer
├── db/                     # Data stores (products.json, trending.json, users.json)
├── static/                 # Frontend SPA assets (index.html, styles.css, app.js, logos)
├── tests/                  # Unit and E2E test suites
├── main.py                 # FastAPI application entry point
├── requirements.txt        # Python dependency manifest
└── README.md               # Project documentation
```

---

## 🔧 Troubleshooting & FAQ

1. **Port 8000 Already in Use**:
   If port 8000 is occupied, run Uvicorn on a different port:
   ```bash
   python -m uvicorn main:app --port 8080 --reload
   ```

2. **Playwright Chromium Launch Error**:
   If Playwright fails to launch, re-run:
   ```bash
   playwright install --with-deps chromium
   ```

3. **CORS Errors**:
   Add your client domain to `ALLOWED_ORIGINS` in `.env`.
