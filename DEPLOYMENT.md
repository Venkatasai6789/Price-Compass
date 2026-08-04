# PriceCompass 2026 Deployment Guide

This handbook provides instructions for launching the **PriceCompass** application on modern cloud infrastructure (Railway, Render, Fly.io) or using Docker.

---

## Environment Variables Checklist

Ensure the following variables are configured in your cloud settings:

| Variable | Recommended Value | Description |
| :--- | :--- | :--- |
| `APP_ENV` | `production` | Swaps application behaviors for production. |
| `SECRET_KEY` | *[Generate a 64-char string]* | JWT signature secret key. Keep secure! |
| `JWT_ALGORITHM` | `HS256` | Token algorithm. |
| `ALLOWED_ORIGINS` | `https://t-20.lovable.app,http://localhost:3000` | Whitelisted origins for CORS. |
| `MOCK_SCRAPE` | `false` | Set to `false` to enable live scraping on Amazon/Flipkart/etc. |
| `PLAYWRIGHT_HEADLESS` | `true` | Runs Playwright in headless mode. |

---

## 1. Deploying via Docker (Self-Hosted)

### Prerequisites
- Docker & Docker Compose installed.

### Commands
```bash
# Clone the repository
git clone <your-repo-url> price-compass
cd price-compass

# Create production .env file
cp .env.example .env

# Build and start services
docker-compose up -d --build
```
The application will run on `http://localhost:8000`.

---

## 2. Deploying on Fly.io

Fly.io is recommended for Python/Playwright applications due to its raw Docker support and volume mount capabilities.

### Steps
1. Install the Fly CLI and log in.
2. Initialize the project:
   ```bash
   fly launch --no-deploy
   ```
3. Add a persistent volume for storage so data isn't lost on restarts:
   ```bash
   fly volumes create price_compass_db_vol --size 1 --region <your-region>
   ```
4. Update `fly.toml` to mount the volume to `/app/db`:
   ```toml
   [[mounts]]
     source = "price_compass_db_vol"
     destination = "/app/db"
   ```
5. Set secrets:
   ```bash
   fly secrets set SECRET_KEY="your-production-secret-key" ALLOWED_ORIGINS="https://your-frontend.com"
   ```
6. Deploy:
   ```bash
   fly deploy
   ```

---

## 3. Deploying on Railway

Railway supports deploying from a `Dockerfile` out of the box.

### Steps
1. Connect your Github repository to Railway.
2. Under **Variables**, add the keys from the environment variables checklist.
3. Click **Deploy**. Railway will build the container, pull system dependencies, run playwright installs, and serve the port.

---

## 4. Post-Deployment Verification

Verify that the server is functional by checking the following endpoints:
1. **Shallow Health**: `GET https://your-backend.com/health` (should return `{"status": "healthy"}`)
2. **Deep Dependency Verification**: `GET https://your-backend.com/health/dependencies` (checks JSON storage and scheduler state).
3. **Docs Panel**: `GET https://your-backend.com/docs` (interactive Swagger UI).
