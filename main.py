import os
import logging
import json
from contextlib import asynccontextmanager
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

from fastapi import FastAPI, APIRouter
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from storage.json_store import JSONStore
from core.scheduler import scheduler, refresh_trending_deals, update_trending_json

# Import API routers
from api import auth, products, favorites, images, health, categories

# Structured JSON logging setup
class JSONFormatter(logging.Formatter):
    def format(self, record):
        log_entry = {
            "timestamp": self.formatTime(record, self.datefmt),
            "level": record.levelname,
            "message": record.getMessage(),
            "module": record.module,
            "line": record.lineno
        }
        if record.exc_info:
            log_entry["exception"] = self.formatException(record.exc_info)
        return json.dumps(log_entry)

# Set up logging directories and files
os.makedirs("logging", exist_ok=True)
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# File handler for app logging
file_handler = logging.FileHandler("logging/app.log")
file_handler.setFormatter(JSONFormatter())
logger.addHandler(file_handler)

# Console handler
console_handler = logging.StreamHandler()
console_handler.setFormatter(logging.Formatter("[%(levelname)s] %(message)s"))
logger.addHandler(console_handler)

# Specific scraper logger
scraper_logger = logging.getLogger("scraper")
sf_handler = logging.FileHandler("logging/scraper.log")
sf_handler.setFormatter(JSONFormatter())
scraper_logger.addHandler(sf_handler)

# Initialize storage and default empty db structures
store = JSONStore()

def init_db_files():
    """Ensures JSON storage files are initialized with correct default structures."""
    store.read("users.json", {"users": []})
    store.read("products.json", {"products": {}})
    store.read("favorites.json", {"favorites": {}})
    store.read("cache.json", {"searches": {}})
    store.read("trending.json", {"trending": [], "last_refreshed": None})

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup Events
    logging.info("Initializing database files...")
    init_db_files()
    
    logging.info("Starting scheduler...")
    scheduler.start()
    
    # Run trending deals refresh in background task to pre-fetch on startup
    import asyncio
    asyncio.create_task(refresh_trending_deals())
    
    yield
    
    # Shutdown Events
    logging.info("Shutting down scheduler...")
    scheduler.shutdown()

app = FastAPI(
    title="PriceCompass API",
    description="Dynamic Backend for India E-Commerce Price Comparison",
    version="1.0.0",
    lifespan=lifespan
)

# CORS configuration
allowed_origins_raw = os.getenv(
    "ALLOWED_ORIGINS",
    "https://t-20.lovable.app,http://localhost:3000,http://localhost:8000,http://127.0.0.1:8000"
)
allowed_origins = [o.strip() for o in allowed_origins_raw.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Version 1 API router
v1_router = APIRouter(prefix="/api/v1")
v1_router.include_router(auth.router)
v1_router.include_router(products.router)
v1_router.include_router(favorites.router)
v1_router.include_router(images.router)
v1_router.include_router(categories.router)

# Mount API routers
app.include_router(v1_router)

# Root-level health check (both shallow health and dependencies under root /health too)
app.include_router(health.router) # maps /health and /health/dependencies

# Ensure static directories exist
os.makedirs("static/logos", exist_ok=True)
os.makedirs("static/placeholders", exist_ok=True)

# Mount static folder
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
def root():
    """Redirects root path to the index.html page served from static folder."""
    return RedirectResponse(url="/static/index.html")
