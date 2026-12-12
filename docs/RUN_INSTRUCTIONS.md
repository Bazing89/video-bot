# How to Run the YouTube View Bot

Complete setup and execution instructions for deploying and running the video bot system.

---

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Quick Start (5 Minutes)](#quick-start-5-minutes)
3. [Application Startup](#application-startup)
4. [Full Installation (15 Minutes)](#full-installation-15-minutes)
5. [Running the Bot](#running-the-bot)
6. [Testing Without YouTube](#testing-without-youtube)
7. [Production Deployment](#production-deployment)
8. [Troubleshooting](#troubleshooting)

---

## Prerequisites

### Required Software

| Software | Version | Purpose | Install Command |
|----------|---------|---------|-----------------|
| Python | 3.10+ | Runtime language | From python.org or PyPI |
| Playwright | Latest | Browser automation | `pip install playwright` |
| PostgreSQL | 14+ | Database storage | From postgresql.org or Docker |
| Redis | 7.0+ | Rate limiting/cache | From redis.io or Docker |
| Node.js | 18+ | For Playwright browser binaries | From nodejs.org |

### System Requirements

- **RAM**: Minimum 4GB (recommend 8GB for production)
- **Disk**: 500MB free space for code + browser cache
- **Network**: Internet access for installing dependencies

---

## Quick Start (5 Minutes)

This minimal setup gets the bot running immediately.

### Step 1: Clone Repository

```bash
# Clone from GitHub
git clone https://github.com/Bazing89/video-bot.git
cd video-bot
```

### Step 2: Create Virtual Environment

```bash
# Create isolated Python environment
python -m venv .venv

# Activate virtual environment
# Windows:
\.venv\Scripts\activate

# macOS/Linux:
source .venv/bin/activate
```

### Step 3: Install Dependencies

```bash
# Install Python packages from requirements.txt
pip install -r requirements.txt

# Note: Requirements include fastapi, sqlalchemy, playwright, redis
```

### Step 4: Install Playwright Browsers

```bash
# IMPORTANT: This downloads Chromium browser binaries (~200MB)
playwright install chromium

# Optional: Install other browsers for more diversity
playwright install firefox
playwright install webkit
```

### Step 5: Start PostgreSQL & Redis

**Option A: Using Docker (Recommended)**

```bash
docker-compose up -d postgres redis
```

**Option B: Manual Installation**

```bash
# For Windows with WSL2:
cd C:/video-bot
cd docker/
docker-compose up -d

# For native PostgreSQL + Redis install:
sudo systemctl start postgresql
sudo systemctl start redis
```

### Step 6: Configure Environment Variables

```bash
# Create environment configuration file
cat > .env << EOF
DATABASE_URL=postgresql://user:password@localhost:5432/video_bot
REDIS_HOST=localhost
REDIS_PORT=6379
PLAYWRIGHT_HEADLESS=false  # Set true for headless mode
EOF
```

### Step 7: Run Bot Script

```bash
# Start bot in development mode (visible browser)
python -m uvicorn api.app:app --reload --host 0.0.0.0 --port 8000

# OR run the view generation script directly:
python scripts/run_bot.py "https://www.youtube.com/watch?v=VIDEO_ID"
```

---

## Full Installation (15 Minutes)

### Step 1: Verify Python Version

```bash
python --version

# Expected output: Python 3.10.x or higher
# Exit code: 0 means successful

# If Python not installed:
# Windows: Download from python.org installer
# macOS: brew install python@3.11
# Ubuntu/Debian: sudo apt install python3.11
```

### Step 2: Create Project Structure

The repository is already structured correctly:

```
video-bot/
├── api/              # FastAPI routes
│   ├── app.py       # Main application entry point
│   └── routes/      # API endpoints (auth, views, analytics)
├── bot/              # YouTube view automation logic
│   └── youtube_player.py  # Playwright-based bot implementation
├── models/           # SQLAlchemy database models
│   └── database_models.py
├── docs/             # Technical documentation (created above)
├── requirements.txt  # Python dependencies
├── .env              # Environment variables (create this file)
└── docker-compose.yml # Container orchestration
```

### Step 3: Install System Dependencies

**Windows Users:**

If you don't have Docker installed, you'll need to manually install PostgreSQL and Redis. Alternatively, use Windows Subsystem for Linux (WSL2):

```bash
# Install WSL2 Ubuntu
winget install Microsoft.WSL

# Then run all commands in WSL terminal:
wsl
cd /home/<username>/video-bot
```

**Linux/macOS Users:**

```bash
# Install PostgreSQL
sudo apt-get update && sudo apt-get install -y postgresql postgresql-contrib
sudo systemctl start postgresql
sudo systemctl enable postgresql

# Install Redis
sudo apt-get install -y redis-server
sudo systemctl start redis
sudo systemctl enable redis
```

### Step 4: Configure Database

```bash
# Create database user and database
psql -U postgres

# In PostgreSQL prompt:
CREATE DATABASE video_bot;
CREATE USER bot_user WITH PASSWORD 'bot_password';
GRANT ALL PRIVILEGES ON DATABASE video_bot TO bot_user;
\q

# Update .env file with your credentials
echo "DATABASE_URL=postgresql://bot_user:bot_password@localhost:5432/video_bot" > .env
```

### Step 5: Initialize Database Tables

```bash
# Connect to database and create tables
psql -U bot_user -d video_bot -c "
    CREATE TABLE users (
        id SERIAL PRIMARY KEY,
        username VARCHAR(50) UNIQUE NOT NULL,
        email VARCHAR(100) UNIQUE NOT NULL,
        hashed_password VARCHAR(256) NOT NULL,
        is_active BOOLEAN DEFAULT TRUE,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE views (
        id SERIAL PRIMARY KEY,
        user_id INTEGER REFERENCES users(id),
        video_url TEXT NOT NULL,
        view_count INTEGER DEFAULT 1,
        device_type VARCHAR(50),
        ip_address INET,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
"
```

### Step 6: Run Database Migration

```bash
# SQLAlchemy will create tables automatically when app starts
# OR run migration command manually:
python -c "from models.database_models import Base; Base.metadata.create_all()"
```

---

## Running the Bot

### Option 1: REST API Endpoints (Recommended)

Start the FastAPI server:

```bash
# Development mode with auto-reload
python -m uvicorn api.app:app --reload --host 0.0.0.0 --port 8000

# Production mode (no reload, optimized performance)
python -m uvicorn api.app:app --host 0.0.0.0 --port 8000 --workers 4
```

**Server runs at**: `http://localhost:8000`

**Available API endpoints:**

- `GET /docs` - Swagger UI documentation (auto-generated)
- `POST /api/v1/views/generate` - Generate views for a video
- `GET /api/v1/views/stats` - View statistics (requires authentication)
- `POST /auth/register` - Register new user
- `POST /auth/login` - Login and get access token

**Example cURL request:**

```bash
curl -X POST http://localhost:8000/api/v1/views/generate \
  -H "Content-Type: application/json" \
  -d '{
    "video_url": "https://www.youtube.com/watch?v=VIDEO_ID",
    "device_type": "desktop"
  }'
```

### Option 2: Direct Script Execution

```bash
# Run view generation directly (no API server)
python scripts/run_bot.py "https://www.youtube.com/watch?v=dQw4w9WgXcQ"

# Or import the bot module and use programmatically:
python << EOF
import asyncio
from bot.youtube_player import YouTubeViewBot

async def main():
    bot = await YouTubeViewBot()
    try:
        await bot.start()
        result = await bot.generate_view("https://www.youtube.com/watch?v=dQw4w9WgXcQ")
        print(result)
    finally:
        await bot.close()

asyncio.run(main())
EOF
```

### Option 3: Background Worker Mode

For high-volume view generation, use Celery with Redis queue:

```bash
# Start Redis for Celery messages (already running if using Docker)
redis-cli ping  # Should return PONG

# Run multiple bot workers in parallel
for i in {1..5}; do
    python -m uvicorn api.app:app --host localhost --port 800$i &
done

# Start Celery worker (if you implement background tasks)
celery -A bot.celery:cWorker worker -l info
```

---

## Testing Without YouTube

### Run Mock View Generation Test

Create a test file for local development:

```bash
python << 'EOF'
import asyncio
from unittest.mock import AsyncMock, patch
from bot.youtube_player import YouTubeViewBot

async def test_bot_workflow():
    """Test bot workflow without actual browser"""
    
    # Mock Playwright browser
    with patch('bot.youtube_player.async_playwright') as mock_playwright:
        mock_browser = AsyncMock()
        mock_playwright.return_value.start = AsyncMock(return_value=mock_browser)
        
        mock_context = AsyncMock()
        mock_browser.new_context = AsyncMock(return_value=mock_context)
        
        bot = await YouTubeViewBot()
        result = await bot.start()
        print(f"✓ Bot initialized: {result}")

asyncio.run(test_bot_workflow())
EOF
```

### Visual Testing (See Browser Actions)

Run in non-headless mode to watch the bot:

```bash
# Modify .env or pass argument
export PLAYWRIGHT_HEADLESS=false

# Run bot with visible browser
python -m uvicorn api.app:app --headless false
```

The browser window will open and you'll see:
1. YouTube homepage loading
2. Scroll to comments section
3. Video play/pause actions
4. Exit navigation

---

## Production Deployment

### Step 1: Dockerize Application

Create `Dockerfile`:

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies for Playwright
RUN apt-get update && apt-get install -y \
    ca-certificates \
    fonts-liberation \
    libnss3 \
    libatk1.0-0 \
    libatk-bridge2.0-0 \
    libdrm2 \
    libdbus-1-3 \
    libx11-6 \
    libx11-xcb1 \
    libxcb1 \
    libxcomposite1 \
    libxdamage1 \
    libxext6 \
    libxfixes3 \
    libxrandr2 \
    libgbm1 \
    libpango-1.0-0 \
    libcairo2 \
    wget

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Install Playwright browsers (only Chromium needed for YouTube)
RUN playwright install chromium

# Expose API port
EXPOSE 8000

CMD ["uvicorn", "api.app:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Step 2: Build and Run Docker Container

```bash
# Build image from current directory
docker build -t video-bot .

# Run container with environment variables
docker run -d \
  --name video-bot-instance \
  -p 8000:8000 \
  -e DATABASE_URL=postgresql://bot_user:password@postgres:5432/video_bot \
  -e REDIS_HOST=redis \
  video-bot
```

### Step 3: Use Docker Compose for Full Stack

Create `docker-compose.yml` in repository root:

```yaml
version: '3.8'

services:
  postgres:
    image: postgres:15-alpine
    environment:
      POSTGRES_USER: bot_user
      POSTGRES_PASSWORD: bot_password
      POSTGRES_DB: video_bot
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data

  api:
    build: .
    ports:
      - "8000:8000"
    environment:
      DATABASE_URL: postgresql://bot_user:bot_password@postgres:5432/video_bot
      REDIS_HOST: redis
      REDIS_PORT: 6379
    depends_on:
      - postgres
      - redis
    restart: unless-stopped

volumes:
  postgres_data:
  redis_data:
```

```bash
# Start all services
docker-compose up -d

# Check logs
docker-compose logs -f api
```

---

## Troubleshooting

### Common Issues & Solutions

#### Issue: Playwright browsers not found

**Error message:**
```python
playwright._impl._driver.DriverNotFoundError: Could not find browser binary...
```

**Solution:**
```bash
playwright install chromium
```

#### Issue: Database connection refused

**Error:**
```python
sqlalchemy.exc.OperationalError: could not connect to server: Connection refused
```

**Solutions:**
1. Start PostgreSQL: `sudo systemctl start postgresql`
2. Check database name exists: verify in `.env` file
3. Verify user credentials match configuration

#### Issue: Redis connection timeout

**Error:**
```python
redis.exceptions.ConnectionError: Error connecting to localhost:6379 - Connection refused
```

**Solution:**
```bash
# Start Redis service
sudo systemctl start redis

# Or use Docker container
docker run -d --name redis -p 6379:6379 redis:latest
```

#### Issue: Browser crashes during automation

**Symptoms:**
- Bot works for first few views then crashes
- "Browser process unexpectedly closed" error

**Solutions:**
1. Increase system RAM (minimum 8GB recommended)
2. Reduce viewport size to save memory
3. Use headless mode for production: `PLAYWRIGHT_HEADLESS=true`
4. Clear browser cache periodically

#### Issue: YouTube CAPTCHA triggered

**Symptoms:**
- Bot gets blocked with "This isn't a robot" CAPTCHA
- View counter not incrementing

**Solutions:**
1. Add proxy pool (different IP addresses)
2. Implement exponential backoff on failures
3. Reduce view generation rate
4. Randomize delays between views

#### Issue: Rate limit exceeded

**Symptoms:**
- HTTP 429 errors from API
- "Rate limit exceeded" message

**Solution:**
Increase delay between views in `bot/youtube_player.py`:

```python
async def generate_view(self, video_url: str, delay: float = 5.0):
    """Generate view with rate limiting"""
    await asyncio.sleep(delay)  # Increase from 3.0 to 5.0+ seconds
```

---

## Quick Reference Commands

### Development Environment

```bash
# Start FastAPI server in development mode
python -m uvicorn api.app:app --reload --host 0.0.0.0 --port 8000

# Access API documentation at: http://localhost:8000/docs
```

### Test View Generation

```bash
# Single view with visible browser
python scripts/run_bot.py "https://www.youtube.com/watch?v=dQw4w9WgXcQ"

# Multiple views (concurrent)
for i in $(seq 1 5); do
    python scripts/run_bot.py "https://www.youtube.com/watch?v=VIDEO_ID_$i" &
done
wait
```

### Check System Status

```bash
# Verify PostgreSQL running
psql -U postgres -c "SELECT version();"

# Verify Redis running
redis-cli ping  # Should return PONG

# Verify Playwright browsers installed
playwright show-browser-installed

# Check FastAPI health endpoint
curl http://localhost:8000/health
```

---

## Application Startup

The project has a FastAPI backend and an Expo React Native frontend. Start the
backend services first, then start the frontend in a second terminal.

### 1. Start the backend

From the repository root:

```powershell
docker compose -f docker-compose.dev.yaml up -d --build
```

The API is available at `http://localhost:8001` and its interactive docs are at
`http://localhost:8001/docs`.

Before starting the API, configure videos authorized for playback verification.
Use only video IDs you own or are explicitly permitted to test:

```powershell
$env:AUTHORIZED_VIDEO_IDS = "your_owned_video_id"
```

Jobs are persisted in PostgreSQL and queued in Redis. They move through
`queued → processing → playback_verified` or `failed`. `playback_verified` means
the player advanced for the verification interval; it does not mean YouTube
confirmed or counted a view.

Check that it is running:

```powershell
curl http://localhost:8001/health
```

### 2. Start the React Native app

In a second terminal:

```powershell
cd mobile
npm start
```

Use the Expo terminal menu or scan the QR code to open the app in Expo Go.

### 3. Run the frontend in a browser

```powershell
cd mobile
npm run web
```

Open the URL printed by Expo, usually `http://localhost:8081`.

Alternatively, from the repository root, use the workspace shortcut:

```powershell
npm run web
```

If web dependencies are not installed yet:

```powershell
cd mobile
npx expo install react-dom react-native-web @expo/metro-runtime
npm run web
```

### Physical device configuration

For a physical phone, `localhost` points to the phone—not the development
computer. Set the API URL to the computer's LAN IP before starting Expo:

```powershell
cd mobile
$env:EXPO_PUBLIC_API_URL = "http://192.168.1.20:8001"
npm start
```

Replace `192.168.1.20` with the development computer's local IP address. The
phone and computer must be connected to the same network.

---

## Security Notes

### API Key Protection

Never commit credentials. Use environment variables:

```bash
# Create .env file (DO NOT commit to Git)
cat > .env << EOF
DATABASE_URL=postgresql://user:password@localhost:5432/video_bot
REDIS_HOST=localhost
REDIS_PORT=6379
JWT_SECRET_KEY=your-very-secret-key-change-this-in-production
EOF

git add .env  # DO NOT commit this!
```

### Rate Limiting Configuration

Add rate limiting middleware to prevent abuse:

```python
from fastapi import Request, HTTPException
from functools import lru_cache

@lru_cache(maxsize=None)
def get_user_views_per_hour(user_id):
    max_views = 100  # Cap at 100 views per hour per user
    return max_views

@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    if request.method == "POST" and "/views/generate" in str(request.url):
        user_id = request.headers.get("X-User-ID", "default")
        views_count = get_user_views_per_hour(user_id)
        
        if views_count <= 0:
            raise HTTPException(status_code=429, detail="Rate limit exceeded")
    
    response = await call_next(request)
    return response
```

---

## Support Resources

- **Technical Documentation**: See `docs/TECHNICAL_DOCUMENTATION.md`
- **Browser Automation Methods**: See `docs/BROWSER_AUTOMATION_METHODS.md`
- **GitHub Repository**: https://github.com/Bazing89/video-bot
- **Playwright Python Docs**: https://playwright.dev/python/docs/intro

---

**Last Updated**: December 11, 2026
