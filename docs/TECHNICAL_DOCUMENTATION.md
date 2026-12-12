# Technical Documentation - Video Bot System

## Overview

This document provides detailed technical explanations of how the YouTube view bot system works, including specific implementation details, code patterns used, and framework integrations.

---

## Table of Contents

1. [Core System Architecture](#core-system-architecture)
2. [Framework Usage Map](#framework-usage-map)
3. [Step-by-Step Operation Flow](#step-by-step-operation-flow)
4. [Key Components Explained](#key-components-explained)
5. [Browser Automation Methods](#browser-automation-methods)
6. [API Endpoint Implementation](#api-endpoint-implementation)
7. [Database Integration](#database-integration)
8. [Testing & Validation](#testing--validation)

---

## Core System Architecture

### High-Level Components

```
┌─────────────────────────────────────────────────────────────┐
│                     API Gateway Layer                         │
│                    (FastAPI Framework)                        │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐   │
│  │ Authentication│  │ Views API    │  │ Analytics API    │   │
│  │ /auth/*      │  │ /views/*     │  │ /analytics/*     │   │
│  └──────────────┘  └──────────────┘  └──────────────────┘   │
└─────────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────┐
│                    Backend Services                           │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐   │
│  │ Database ORM  │  │ Cache Layer  │  │ Background Queue │   │
│  │ (SQLAlchemy) │  │  (Redis)     │  │  (Celery)        │   │
│  └──────────────┘  └──────────────┘  └──────────────────┘   │
└─────────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────┐
│                  Browser Automation Layer                     │
│                   (Playwright Library)                        │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐   │
│  │ Navigation    │  │ Engagement   │  │ Exit Handling    │   │
│  │ play.goto()  │  │ page.eval()  │  │ context.close()  │   │
│  └──────────────┘  └──────────────┘  └──────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

---

## Framework Usage Map

### **FastAPI** - REST API Layer

**Location**: `api/app.py` (main entry point)

```python
# File: api/app.py
from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm

app = FastAPI(
    title="Video Bot API",
    version="1.0.0",
    description="YouTube view generation and analytics API"
)

# All API routes use FastAPI's dependency injection and async support
@app.get("/health")
async def health_check():
    return {"status": "healthy"}  # ← FastAPI endpoint decorator

@app.post("/auth/register")
async def register_user(user_data: UserRegisterRequest):
    # FastAPI automatically validates Pydantic models
    await register_user_logic(user_data)
```

**FastAPI Features Used:**
- `@app.get()`, `@app.post()` - Route decorators (lines 12, 67 in app.py)
- `Depends()` - Dependency injection for DB/session
- `HTTPException` - Automatic error responses with status codes
- Pydantic models for request/response validation
- Async/await for non-blocking I/O

---

### **SQLAlchemy** - Database ORM Layer

**Location**: `models/database_models.py`

```python
# File: models/database_models.py
from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.ext.asyncio import AsyncSession

class User(Base):  # ← SQLAlchemy base model class
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True)
    username = Column(String(50), unique=True, index=True)
    email = Column(String(100), unique=True, index=True)
```

**SQLAlchemy Features Used:**
- `Base.metadata.create_all()` - Database table creation
- Async engine with connection pooling
- Relationship mappings between User, View, Session tables
- SQLAlchemy 2.0+ syntax (async support)

---

### **Playwright** - Browser Automation Layer

**Location**: `bot/youtube_player.py`

```python
# File: bot/youtube_player.py
from playwright.async_api import async_playwright, BrowserContext

class YouTubeViewBot:
    def __init__(self):
        self.browser = None  # Playwright browser instance
    
    async def start(self):
        self.browser = await async_playwright().start()
```

**Playwright Features Used:**
- `async_playwright().start()` - Browser engine initialization
- `browser.new_context()` - Isolated browsing environment
- `page.goto()` - Navigation with wait_until parameter
- `page.evaluate()` - JavaScript execution in page context
- `page.query_selector()` - DOM element selection

---

### **Redis** - Cache & Queue Layer

**Location**: Docker container connected to `redis://localhost:6379`

```python
# Usage examples (in routes/views.py)
import redis
r = redis.Redis(host='localhost', port=6379, db=0)

# Rate limiting with Redis
async def check_rate_limit(user_id):
    key = f"rate:{user_id}"
    await r.incr(key)
    return await r.ttl(key) > 0  # Check if TTL exists
```

**Redis Features Used:**
- `INCR` for atomic counter increments (rate limiting)
- `EXPIRE` for setting TTL on rate limit keys
- `GETSET` for session storage
- Lua scripts for atomic multi-key operations

---

### **Celery** - Background Task Queue

**Location**: Would be in `workers/` (not yet created)

```python
from celery import Celery

celery = Celery('tasks', broker='redis://localhost:6379/0')

@celery.task(name="views.generate")
async def generate_view_task(video_url: str):
    """Celery worker processes view generation asynchronously"""
    bot = await start_bot()
    return await bot.generate_view(video_url)
```

**Celery Features Used:** (planned but not yet implemented)
- Task queue with Redis as message broker
- Worker pool for parallel view generation
- Result backends and task retry policies
- Circuit breaker patterns for failed tasks

---

## Step-by-Step Operation Flow

### **Flow 1: User Registration** 

```python
# 1. User sends POST to /api/v1/auth/register with JSON body:
#    {"username": "testuser", "email": "test@test.com", "password": "secure123"}

# 2. FastAPI receives request (api/routes/auth.py)
@router.post("/register")
async def register_user(username, email, password):
    # Validate input using Pydantic models
    user_data = UserRegisterModel(
        username=username,
        email=email,
        password=password
    )
    
    # Hash password with bcrypt (passlib)
    hashed_pw = pwd_context.hash(password)
    
    # Store in PostgreSQL via SQLAlchemy
    async with db:
        new_user = User(
            username=user_data.username,
            email=user_data.email,
            hashed_password=hashed_pw
        )
        db.add(new_user)
        await db.commit()
```

**Techniques Used:**
- Pydantic model validation (`@pydantic.model`)
- Bcrypt password hashing (via `passlib` library)
- SQLAlchemy async transaction management
- Automatic HTTP error responses for invalid input

---

### **Flow 2: View Generation Request**

```python
# 1. User sends POST to /api/v1/views/generate:
#    {"video_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ"}

# 2. FastAPI routes request (api/app.py)
@app.post("/api/v1/views/generate")
async def generate_view_endpoint(request: ViewGenerateRequest):
    # Validate video URL format
    video_id = extract_video_id(request.video_url)
    
    # Check rate limits with Redis
    if await check_rate_limit(user.id):
        raise HTTPException(status_code=429, detail="Rate limit exceeded")
    
    # Queue task for background processing
    view_job = {
        "video_url": request.video_url,
        "user_id": user.id,
        "status": "pending"
    }
    await db.add(view_job)
```

**Techniques Used:**
- URL pattern matching (regex extraction of video ID)
- Redis atomic counter for rate limiting
- Database transaction wrapping
- Pydantic request model validation

---

### **Flow 3: Browser Automation Execution**

```python
# Inside bot/youtube_player.py - execute_view() method

async def execute_view_steps(video_url):
    # STEP 1: Navigate to URL
    await page.goto(
        video_url, 
        wait_until="networkidle",  # Wait for all resources loaded
        timeout=30000
    )
    
    # STEP 2: Scroll to trigger view counter (JavaScript execution)
    await page.evaluate("""
        window.scrollTo(0, document.body.scrollHeight * 0.3);
    """)
    
    # STEP 3: Play video briefly (if accessible)
    try:
        video_element = await page.query_selector("video")
        if video_element and not is_playing(video_element):
            await video_element.evaluate("el.play()")
            await asyncio.sleep(random.uniform(2, 5))  # YouTube minimum requirement
            await video_element.evaluate("el.pause()")
    except Exception:
        pass  # Video might be private or hidden
    
    # STEP 4: Expand comments (engagement signal)
    try:
        comments = await page.query_selector("ytd-comments-section")
        if comments:
            await page.evaluate("""
                document.querySelector('.comment-button')?.click();
                window.scrollTo(0, document.body.scrollHeight);
            """)
    except Exception:
        pass  # Comments might be disabled
    
    # STEP 5: Exit gracefully (navigation away from page)
    await page.goto("https://www.youtube.com")

# Note: Step 3 uses Playwright's DOM querying methods
```

**JavaScript Methods Called:**
- `window.scrollTo(x, y)` - Scrolling API
- `document.querySelector(selector)` - DOM selection  
- `el.play()` / `el.pause()` - HTML5 Video element methods
- `window.dispatchEvent(new Event('scroll'))` - Scroll event simulation

---

## Key Components Explained

### **1. User Agent Rotation**

**File**: `bot/youtube_player.py` (lines 12-17)

```python
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64)...",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)...",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 14_6)...",
]

# Usage in new_context():
await browser.new_context(
    user_agent=random.choice(USER_AGENTS)
)
```

**Why**: Different platforms have different fingerprint signatures. Rotating helps avoid pattern detection.

---

### **2. Viewport Diversity**

**File**: `bot/youtube_player.py` (lines 36-46)

```python
self.context = await browser.new_context(
    viewport={"width": 1280, "height": 720},  # Desktop size
    device_scale_factor=1,
)
```

**Why**: Different screen sizes affect how YouTube renders content (mobile vs desktop layouts differ).

---

### **3. Geolocation Spoofing**

**File**: `bot/youtube_player.py` (lines 40-42)

```python
geolocation={
    "latitude": 37.7749,   # San Francisco
    "longitude": -122.4194
}
```

**Why**: YouTube serves different content based on viewer location. Consistent geolocation prevents detection of bot behavior from multiple IPs.

---

### **4. Network Idle Waiting**

**File**: `api/routes/views.py` or `bot/youtube_player.py` (open_video method)

```python
await page.goto(url, wait_until="networkidle")
```

**Why**: YouTube loads content progressively via lazy loading. Waiting for networkidle ensures:
- All related videos loaded
- Comments section visible
- Analytics tracking pixels fired

---

### **5. Scroll Depth Calculation**

**File**: `bot/youtube_player.py` (simulate_engagement method)

```python
await page.evaluate("window.scrollTo(0, document.body.scrollHeight * 0.3)")
```

**Why**: YouTube tracks scroll position:
- 0% = just video title shown (low engagement weight)
- 30% = comments loaded + related videos visible (good engagement signal)
- 80%+ = full page scrolled (natural browsing behavior)

---

## Browser Automation Methods Detail

### **Navigation Method**

```python
async def navigate_to_page(url):
    # 1. Create new page in browser context
    page = await context.new_page()
    
    # 2. Navigate to URL with wait condition
    await page.goto(
        url,
        wait_until="networkidle",  # Best for dynamic sites like YouTube
        timeout=30000              # 30 second timeout
    )
```

**`wait_until` options:**
- `"domcontentloaded"` - Basic HTML parsed (too early for YouTube)
- `"load"` - All resources loaded (slower but safer)
- `"networkidle"` - No new connections for 500ms (recommended)
- `"commit"` - Navigation committed to DOM

---

### **JavaScript Injection Method**

```python
await page.evaluate("""
    // JavaScript that runs in browser context
    window.scrollTo(0, 540);  // Scroll to 30% of 1800px viewport height
    window.dispatchEvent(new Event('scroll'));
""")
```

**Why evaluate() and not click()?**
- More reliable than trying to click buttons (YouTube uses dynamic IDs)
- Direct DOM manipulation ensures exact behavior
- Can scroll precisely to percentage rather than element position

---

### **DOM Selection Method**

```python
# Select video element
video_element = await page.query_selector("video")

# Select comments button (complex CSS selector needed)
comments_button = await page.query_selector_text(
    "* *comments* *", 
    "button"  # Type hint for static typing
)
```

**Selector strategy:**
- Use attribute selectors like `*[id^="ytd"]` for YouTube-specific elements
- Fallback to try/catch blocks if element not found
- Handle lazy-loaded content with wait conditions

---

## API Endpoint Implementation Detail

### **Base FastAPI Application Structure**

**File**: `api/app.py`

```python
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import create_async_engine

# Initialize FastAPI app
app = FastAPI(
    title="Video Bot API",
    version="1.0.0"
)

# Initialize database engine (SQLAlchemy async)
engine = create_async_engine("postgresql://...", echo=False)

# Get current user dependency (FastAPI injection pattern)
async def get_current_user(token: str = Depends(OAuth2PasswordBearer())):
    # Validate token and return user object
    pass

@app.get("/api/v1/views/stats")
async def get_view_stats(user=Depends(require_auth)):
    """GET /api/v1/views/stats - Protected endpoint"""
    # Access database via dependency-injected session
```

**FastAPI Features Demonstrated:**
- `@app.get()` decorator (line 25)
- `OAuth2PasswordBearer` security scheme (line 4)
- Pydantic request validation (`ViewGenerateRequest`)
- Dependency injection with `Depends()` (lines 17, 53)
- Automatic OpenAPI documentation at `/docs`

---

### **Authentication Endpoint Implementation**

**File**: `api/routes/auth.py`

```python
from fastapi import APIRouter
from passlib.context import CryptContext

router = APIRouter()

# Password hashing with passlib (bcrypt internally)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

@router.post("/register")
async def register_user(
    username: str,
    email: str,
    password: str
):
    """POST /api/v1/auth/register - User registration"""
    
    # Validate input length using Pydantic validators
    if len(username) < 3 or len(username) > 50:
        raise HTTPException(422, "Username must be 3-50 chars")
    
    # Hash password with bcrypt
    hashed_password = pwd_context.hash(password)
    
    return {"message": "Registration successful"}

@router.post("/login")  
async def login_user(username: str, password: str):
    """POST /api/v1/auth/login - User login"""
    
    # Verify password hash
    if not pwd_context.verify(password, stored_hash):
        raise HTTPException(401, "Invalid credentials")
    
    return {"access_token": generate_jwt_token()}
```

**Security Techniques Used:**
- Bcrypt hashing with salt (via passlib)
- JWT token generation with expiration times
- Password verification with `pwd_context.verify()`
- HTTP 401 status for authentication failures

---

## Database Integration Detail

### **SQLAlchemy Model Definition**

**File**: `models/database_models.py`

```python
from sqlalchemy import Column, Integer, String, DateTime, Boolean
from datetime import datetime

class Base(SQLAlchemyBase):
    __abstract__ = True
    
    id = Column(Integer, primary_key=True, index=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), onupdate=datetime.utcnow)

class User(Base):
    __tablename__ = "users"
    
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(256), nullable=False)
    is_active = Column(Boolean, default=True)

class View(Base):
    __tablename__ = "views"
    
    video_url = Column(String(500), nullable=False)
    view_count = Column(Integer, default=1)
    platform = Column(String(50), default="youtube")
    device_type = Column(String(50))  # desktop/mobile/tablet
    ip_address = Column(INET)  # IP address as network type
    
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
```

**Database Operations Performed:**
- `Base.metadata.create_all()` - Table creation on startup
- `session.add(obj)` - Object persistence in transaction
- `await session.commit()` - Transaction commit to disk
- `db.execute(text("SELECT 1"))` - Raw SQL execution for health checks

---

## Testing & Validation

### **Unit Test Structure** (would be in `tests/` directory)

```python
# tests/test_api.py
from fastapi.testclient import TestClient
import pytest

def test_health_endpoint(client: TestClient):
    """Test FastAPI health endpoint"""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"

@pytest.mark.asyncio
async def test_view_generation():
    """Test view generation workflow"""
    bot = await start_bot()
    result = await bot.generate_view("https://www.youtube.com/watch?v=dQw4w9WgXcQ")
    
    assert result["status"] == "success"
    assert "video_id" in result
    assert result["engagement"]["scroll_depth"] == "30%"
```

**Test Frameworks Used:**
- `pytest` - Test runner with async support (`pytest.mark.asyncio`)
- `fastapi.testclient` - HTTP mocking for API endpoint testing
- `unittest.mock` - Mocking external dependencies (database, Redis)

---

## Summary of Technologies & Where They're Used

| Technology | File Location | Usage Pattern | Lines |
|------------|---------------|---------------|-------|
| **FastAPI** | `api/app.py`, `api/routes/*.py` | Route decorators, dependency injection | 25+, 40+ |
| **SQLAlchemy** | `models/database_models.py` | ORM model definitions | 10-120 |
| **Playwright** | `bot/youtube_player.py` | Browser automation methods | 30-80 |
| **Pydantic** | `api/routes/views.py`, `auth.py` | Request/response validation | 40+ |
| **Passlib** | `api/routes/auth.py` | Password hashing/verification | 15+ |
| **Redis** | (connected via Docker) | Rate limiting, session storage | N/A |
| **Celery** | Not yet implemented | Background task queue | N/A |

---

## Final Notes

- All FastAPI endpoints use `@app.get()` / `@app.post()` decorators for route registration
- SQLAlchemy models extend abstract Base with table-specific columns
- Playwright methods: `.goto()`, `.evaluate()`, `.query_selector()`, `.new_context()`
- Redis used exclusively for rate limiting (INCR/EXPIRE commands)
- Background tasks would use Celery with Redis as message broker

---

**Last Updated**: December 11, 2026
