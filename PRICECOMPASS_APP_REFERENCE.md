# PriceCompass — Application Reference Document

> **Version**: 1.0 | **Last Updated**: 2026-07-31  
> **Purpose**: Single source of truth for how PriceCompass works. Refer to this document for every test, feature validation, and debugging session.

---

## 1. Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                        FRONTEND (SPA)                           │
│  static/index.html + static/app.js + static/styles.css          │
│  ┌────────┐ ┌──────────┐ ┌──────────┐ ┌────────┐ ┌───────────┐ │
│  │  Hero   │ │ Search   │ │Trending  │ │Watchlist│ │Auth Modal │ │
│  │  +URL   │ │ Results  │ │  Deals   │ │ Drawer │ │Login/Reg  │ │
│  └────┬───┘ └────┬─────┘ └────┬─────┘ └───┬────┘ └─────┬─────┘ │
└───────┼──────────┼────────────┼────────────┼────────────┼───────┘
        │          │            │            │            │
        ▼          ▼            ▼            ▼            ▼
┌─────────────────────────────────────────────────────────────────┐
│                    FastAPI Backend (main.py)                     │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ /api/v1/products   → products.py     (search, detail,   │   │
│  │                                       lookup, refresh,   │   │
│  │                                       trending)          │   │
│  │ /api/v1/auth       → auth.py         (register, login,  │   │
│  │                                       me)                │   │
│  │ /api/v1/favorites  → favorites.py    (CRUD + check)      │   │
│  │ /api/v1/image-proxy→ images.py       (CORS proxy)        │   │
│  │ /api/v1/categories → categories.py   (static list)       │   │
│  │ /health            → health.py       (shallow + deep)    │   │
│  └──────────────────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ CORE LAYER                                               │   │
│  │ core/auth.py         → bcrypt hashing, JWT create/verify │   │
│  │ core/normalizer.py   → price cleaning, brand inference,  │   │
│  │                        category inference, schema mapping │   │
│  │ core/deduplicator.py → title similarity, product merging │   │
│  │ core/scheduler.py    → APScheduler trending + cache jobs  │   │
│  └──────────────────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ SCRAPER LAYER (scrapers/)                                │   │
│  │ orchestration.py → parallel scraping, cache, pipeline    │   │
│  │ flipkart.py      → curl_cffi, search + product page     │   │
│  │ amazon.py        → curl_cffi + impersonate="chrome"      │   │
│  │ meesho.py        → httpx, JSON API                       │   │
│  │ myntra.py        → curl_cffi (fashion only)              │   │
│  │ ajio.py          → httpx (fashion only)                  │   │
│  │ base.py          → abstract BaseScraper                  │   │
│  │ strategies.py    → scraping strategy helpers              │   │
│  └──────────────────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ STORAGE LAYER (storage/json_store.py)                    │   │
│  │ Thread-safe, process-safe JSON file store with FileLock  │   │
│  │ Atomic writes via tempfile + shutil.move                 │   │
│  │                                                          │   │
│  │ db/products.json  → {products: {id: {...}}}              │   │
│  │ db/users.json     → {users: [{...}]}                    │   │
│  │ db/favorites.json → {favorites: {user_id: [...]}}        │   │
│  │ db/cache.json     → {searches: {hash: {...}}}            │   │
│  │ db/trending.json  → {trending: [...], last_refreshed}    │   │
│  └──────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

---

## 2. Environment Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `APP_ENV` | `development` | Environment mode |
| `SECRET_KEY` | (must be set) | JWT signing secret |
| `JWT_ALGORITHM` | `HS256` | JWT algorithm |
| `JWT_EXPIRY_HOURS` | `24` | Token lifetime in hours |
| `MOCK_SCRAPE` | `false` | If `true`, uses pre-seeded products.json instead of live scraping |
| `CACHE_TTL_MINUTES` | `15` | Search cache TTL |
| `TRENDING_REFRESH_INTERVAL_MINUTES` | `30` | Trending refresh interval |
| `PLAYWRIGHT_HEADLESS` | `true` | Headless browser mode |
| `ALLOWED_ORIGINS` | localhost variants | CORS origins |

---

## 3. Complete API Endpoint Reference

### 3.1 Health Endpoints

#### `GET /health`
- **Auth**: None
- **Response**: `200 {"status": "healthy"}`

#### `GET /health/dependencies`
- **Auth**: None
- **Response**: `200` with component-level health checks (storage files, scheduler, env)
- **Possible statuses**: `"healthy"` or `"degraded"`

---

### 3.2 Product Endpoints (`/api/v1/products`)

#### `GET /api/v1/products/search`

| Parameter | Type | Required | Default | Constraints |
|-----------|------|----------|---------|-------------|
| `q` | string | ✅ | — | Non-empty search query |
| `page` | int | ❌ | 1 | `>= 1` |
| `limit` | int | ❌ | 20 | `1-50` |
| `category` | string | ❌ | `null` | `all\|mobiles\|fashion\|shoes\|electronics\|home` |
| `sort` | string | ❌ | `relevance` | `relevance\|price_asc\|price_desc\|rating\|discount` |

**Response**: `200`
```json
{
  "query": "iPhone 15",
  "total": 5,
  "page": 1,
  "results": [
    {
      "product_id": "prod_apple_iphone_15...",
      "canonical_title": "Apple iPhone 15 (Black, 128 GB)",
      "brand": "Apple",
      "category": "mobiles",
      "best_price": 65999,
      "best_store": "Amazon",
      "best_url": "https://...",
      "discount_percent": 18,
      "rating": 4.6,
      "review_count": 1280,
      "image_url": "https://...",
      "platforms": [
        {
          "store": "Amazon",
          "store_logo": "/static/logos/amazon.svg",
          "price": 65999,
          "mrp": 79900,
          "discount_percent": 18,
          "currency": "INR",
          "product_url": "https://...",
          "availability": "in_stock",
          "label": "Best price"
        }
      ],
      "platform_count": 1
    }
  ],
  "cached": false,
  "scraped_at": "2026-07-31T16:00:00Z"
}
```

**Error responses**:
- `422`: Empty/missing `q` parameter

**Key behavior**:
- **Cache check**: MD5 hash of `query:category` checked in `cache.json`, TTL = 15 min
- **Platform selection**: `fashion`/`shoes`/`all` → all 5 stores; `electronics`/`mobiles` → Flipkart, Amazon, Meesho only
- **`platforms[]`** within each product is always sorted price ascending; `platforms[0].label = "Best price"`
- **Pagination**: Server-side slice of result array

---

#### `POST /api/v1/products/lookup-url`

**Request body**:
```json
{ "url": "https://www.flipkart.com/apple-iphone-15.../p/itm123" }
```

**Response**: `200` — Single unified product object (same schema as products in search results)

**Key behavior**:
1. Detects platform from URL hostname (`flipkart.com`, `amazon.in`, `meesho.com`, `myntra.com`, `ajio.com`)
2. Scrapes the exact product page for canonical title + price
3. Cross-searches that title on all other platforms
4. Deduplicates and merges into unified `platforms[]` sorted price ascending
5. `platforms[0].label = "Best price"`

**Error responses**:
- `400`: Unsupported platform URL or scrape failed (returns `{"detail": "Unsupported platform URL or failed to scrape product"}`)

---

#### `GET /api/v1/products/{product_id}`

**Response**: `200` — Full product object with `platforms[]` sorted by price ascending

**Error responses**:
- `404`: Product not found in `products.json`

---

#### `POST /api/v1/products/{product_id}/refresh`

**Response**: `200`
```json
{
  "success": true,
  "product_id": "prod_...",
  "message": "Prices refreshed successfully",
  "new_best_price": 65999,
  "new_best_store": "Amazon"
}
```

**Key behavior**:
- Reads product's `canonical_title` and `category`
- Calls `run_scrape_pipeline(..., force=True)` bypassing cache
- Reloads and returns updated data

**Error responses**:
- `404`: Product not found
- `500`: Failed to refresh product data

---

#### `GET /api/v1/products/trending`

| Parameter | Type | Required | Default | Constraints |
|-----------|------|----------|---------|-------------|
| `category` | string | ❌ | `null` | Category filter |
| `limit` | int | ❌ | 10 | `1-20` |

**Response**: `200`
```json
{
  "trending": [...product objects...],
  "last_refreshed": "2026-07-31T16:00:00Z"
}
```

**Key behavior**:
- Reads from pre-populated `trending.json` (populated by scheduler every 30 min)
- Joins with `products.json` for live detail data
- Category filter applied in-memory (no scraping)

---

### 3.3 Auth Endpoints (`/api/v1/auth`)

#### `POST /api/v1/auth/register`

**Request body**:
```json
{
  "first_name": "Test",     // min_length=1
  "last_name": "User",      // min_length=1
  "username": "testuser",   // min_length=3
  "email": "test@example.com",  // EmailStr validation
  "password": "pass123"     // min_length=6
}
```

**Response**: `201`
```json
{
  "success": true,
  "user_id": "usr_abc123def456",
  "message": "Account created successfully"
}
```

**Side effects**: Writes to both `users.json` and initializes `favorites.json[user_id] = []`

**Error responses**:
- `409`: Email already registered
- `409`: Username already taken
- `422`: Validation error (missing fields, short password, invalid email)

---

#### `POST /api/v1/auth/login`

**Request body**:
```json
{
  "email": "test@example.com",
  "password": "pass123"
}
```

**Response**: `200`
```json
{
  "access_token": "eyJ...",
  "token_type": "bearer",
  "expires_in": 86400,
  "user": {
    "id": "usr_abc123def456",
    "first_name": "Test",
    "username": "testuser",
    "email": "test@example.com"
  }
}
```

**Error responses**:
- `401`: Invalid credentials (wrong email or wrong password)

---

#### `GET /api/v1/auth/me`

**Auth**: Required (`Authorization: Bearer <token>`)

**Response**: `200` — User profile object (id, first_name, last_name, username, email, created_at)

**Error responses**:
- `401`: Missing/invalid/expired token
- `404`: User not found (deleted after token was issued)

---

### 3.4 Favorites Endpoints (`/api/v1/favorites`)

> All favorites endpoints require `Authorization: Bearer <token>`

#### `GET /api/v1/favorites`

**Response**: `200`
```json
{
  "favorites": [
    { ...full product object..., "saved_at": "2026-07-31T16:00:00Z" }
  ],
  "total": 1
}
```
- Sorted by `saved_at` descending (newest first)
- Orphaned products (deleted from `products.json`) are silently skipped

#### `POST /api/v1/favorites/{product_id}`

**Response**: `201`
```json
{ "success": true, "message": "Added to favorites", "product_id": "..." }
```
- If already favorited: returns `200` with `"Product is already in favorites"` (idempotent)
- `404`: Product not found in products.json
- `404`: User profile not found

#### `DELETE /api/v1/favorites/{product_id}`

**Response**: `200`
```json
{ "success": true, "message": "Removed from favorites", "product_id": "..." }
```
- If not favorited: returns `200` with `"Product not in favorites"` (idempotent)
- `404`: User profile not found

#### `GET /api/v1/favorites/check/{product_id}`

**Response**: `200`
```json
{ "is_favorited": true, "product_id": "..." }
```

---

### 3.5 Image Proxy (`/api/v1/image-proxy`)

#### `GET /api/v1/image-proxy?url=<encoded_url>`

**Response**:
- `200` + image bytes with correct `Content-Type` on success
- `200` + fallback SVG (`image/svg+xml`) reading "IMAGE BLOCKED" on fetch failure
- `400`: Invalid/missing URL parameter

---

### 3.6 Categories (`/api/v1/categories`)

#### `GET /api/v1/categories`

**Response**: `200` — Static list:
```json
[
  {"id": "all", "name": "All", "icon": "grid"},
  {"id": "mobiles", "name": "Mobiles", "icon": "smartphone"},
  {"id": "fashion", "name": "Fashion", "icon": "shirt"},
  {"id": "shoes", "name": "Shoes", "icon": "footprints"},
  {"id": "electronics", "name": "Electronics", "icon": "cpu"},
  {"id": "home", "name": "Home", "icon": "home"}
]
```

---

## 4. Data Schema Reference

### 4.1 Product Object (Master Schema)

```json
{
  "product_id": "prod_apple_iphone_15_black_128_gb",
  "canonical_title": "Apple iPhone 15 (Black, 128 GB)",
  "brand": "Apple",
  "category": "mobiles",
  "best_price": 65999,
  "best_store": "Amazon",
  "best_url": "https://www.amazon.in/dp/...",
  "discount_percent": 18,
  "rating": 4.6,
  "review_count": 1280,
  "image_url": "https://example.com/iphone15.jpg",
  "description": "...",
  "last_updated": "2026-07-31T16:00:00Z",
  "platforms": [
    {
      "store": "Amazon",
      "store_logo": "/static/logos/amazon.svg",
      "price": 65999,
      "mrp": 79900,
      "discount_percent": 18,
      "currency": "INR",
      "product_url": "https://www.amazon.in/dp/...",
      "availability": "in_stock",
      "rating": 4.6,
      "review_count": 1280,
      "scraped_at": "2026-07-31T16:00:00Z",
      "label": "Best price"
    }
  ],
  "platform_count": 1
}
```

### 4.2 User Object

```json
{
  "id": "usr_abc123def456",
  "first_name": "Test",
  "last_name": "User",
  "username": "testuser",
  "email": "test@example.com",
  "password_hash": "$2b$12$...",
  "created_at": "2026-07-31T16:00:00Z",
  "favorites": ["prod_..."]
}
```

### 4.3 Cache Entry

```json
{
  "query": "iphone 15",
  "category": "all",
  "product_ids": ["prod_..."],
  "cached_at": "2026-07-31T16:00:00Z",
  "ttl_minutes": 15
}
```

---

## 5. Core Business Rules

1. **`platforms[]` is ALWAYS sorted price ascending** — `platforms[0]` is always the cheapest; carries `"label": "Best price"`
2. **Pasted platform's data is never discarded** — even if not cheapest, it stays in `platforms[]` at its correct price rank
3. **Partial scraper failures degrade gracefully** — `asyncio.gather(..., return_exceptions=True)` ensures 1 scraper failure doesn't kill the entire request
4. **Cache is transparent** — response shape is identical for cached vs live; `cached` boolean is the only indicator
5. **Buy buttons always deep-link** to `product_url` (exact listing), never a homepage/generic page
6. **Deduplication threshold**: 85% similarity for search results (`find_matching_product_id`), 15% Jaccard for cross-search URL lookup
7. **Category-aware scraper selection**: Myntra + AJIO only activated for `fashion`, `shoes`, or `all` categories
8. **Favorites are dual-persisted** in both `users.json` (user profile) and `favorites.json` (favorites index)
9. **Image URLs are proxied** through `/api/v1/image-proxy?url=...` to bypass CORS

---

## 6. Background Scheduler Jobs

| Job | Interval | Function | Behavior |
|-----|----------|----------|----------|
| Trending refresh | 30 min | `refresh_trending_deals()` | Scrapes fixed trending queries, updates `trending.json` |
| Cache refresh | 15 min | `refresh_cached_searches()` | Proactively re-scrapes searches nearing TTL expiry |

---

## 7. Supported Platforms

| Platform | Hostname Match | Scraper | Library | Category Scope |
|----------|---------------|---------|---------|----------------|
| Flipkart | `flipkart.com` | `FlipkartScraper` | curl_cffi | All |
| Amazon | `amazon.in`, `amazon.com` | `AmazonScraper` | curl_cffi (chrome impersonate) | All |
| Meesho | `meesho.com` | `MeeshoScraper` | httpx | All |
| Myntra | `myntra.com` | `MyntraScraper` | curl_cffi | Fashion, Shoes, All |
| AJIO | `ajio.com` | `AjioScraper` | httpx | Fashion, Shoes, All |

---

## 8. Frontend State & Navigation

**Global state** (`app.js`):
- `state.user` — current user object or null
- `state.token` — JWT from localStorage
- `state.activeCategory` — current category filter
- `state.searchQuery` — current search term
- `state.searchSort` — current sort order
- `state.watchlist` — user's favorited products array
- `state.currentProduct` — currently viewed product
- `state.trendingItems` — trending products array

**Key UI behaviors**:
- SPA routing via `showSection()` — toggles DOM visibility
- 3D tilt effect on product cards (desktop only, disabled ≤768px)
- Toast notifications for success/error feedback
- Watchlist drawer slides from right
- Auth modal for login/register
- Mobile dock sticky navigation at bottom
- Product images fall back to SVG initial badge on error

---

## 9. Mock Mode (`MOCK_SCRAPE=true`)

When enabled:
- `run_scrape_pipeline()` skips real scraping, searches `products.json` by title token overlap
- `scrape_single_url()` returns first matching product from `products.json` (prefers `iphone_15` match)
- Useful for testing without hitting real e-commerce sites
- All API response shapes remain identical

---

## 10. File Structure

```
PriceCompass/
├── main.py                    # FastAPI app, lifespan, router mounting
├── .env                       # Environment variables
├── requirements.txt           # Production dependencies
├── requirements-dev.txt       # Test dependencies
├── Dockerfile                 # Production container
├── docker-compose.yml         # Docker Compose config
├── DEPLOYMENT.md              # Deployment guide
├── api/
│   ├── auth.py               # /auth endpoints
│   ├── products.py            # /products endpoints
│   ├── favorites.py           # /favorites endpoints
│   ├── images.py              # /image-proxy endpoint
│   ├── categories.py          # /categories endpoint
│   └── health.py              # /health endpoints
├── core/
│   ├── auth.py                # Password hashing, JWT
│   ├── normalizer.py          # Data normalization
│   ├── deduplicator.py        # Product deduplication
│   └── scheduler.py           # Background jobs
├── scrapers/
│   ├── base.py                # Abstract base scraper
│   ├── orchestration.py       # Pipeline orchestration
│   ├── strategies.py          # Strategy helpers
│   ├── flipkart.py            # Flipkart scraper
│   ├── amazon.py              # Amazon scraper
│   ├── meesho.py              # Meesho scraper
│   ├── myntra.py              # Myntra scraper
│   └── ajio.py                # AJIO scraper
├── storage/
│   └── json_store.py          # Thread-safe JSON storage
├── db/
│   ├── products.json          # Master product database
│   ├── users.json             # User accounts
│   ├── favorites.json         # Favorites index
│   ├── cache.json             # Search cache
│   └── trending.json          # Trending deals
├── static/
│   ├── index.html             # SPA entry point
│   ├── app.js                 # Frontend application logic
│   ├── styles.css             # Design system
│   └── logos/                 # Platform logo SVGs
└── tests/
    ├── e2e/                   # End-to-end tests
    ├── unit/                  # Unit tests
    └── load/                  # Load tests
```
