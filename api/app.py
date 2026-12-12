"""Main FastAPI Application for Video Bot"""
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from api.routes.views import router as views_router
from api.routes.auth import router as auth_router
from api.routes.verification import router as verification_router  # NEW: View verification endpoints
from models.user import Base, get_db
from redis import Redis

app = FastAPI(
    title="Video Bot API",
    description="YouTube View Generation and Analytics System",
    version="1.0.0"
)

# Configure database
DATABASE_URL = "postgresql://user:password@localhost:5432/viewbot"
engine = create_async_engine(DATABASE_URL, echo=False)
async_session_local = sessionmaker(
    bind=engine, 
    class_=AsyncSession, 
    expire_on_commit=False
)

# Redis for caching and queues
REDIS_URL = "redis://localhost:6379/0"
redis = Redis.from_url(REDIS_URL, decode_responses=True)

@app.on_event("startup")
async def startup():
    """Initialize database tables on startup"""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    # Initialize rate limit counters
    redis.setex("rate_limit_reset_time", 3600, str(int(time.time()) + 3600))
    print("Database tables created, Redis connected")

@app.on_event("shutdown")
async def shutdown():
    """Cleanup on shutdown"""
    await engine.dispose()
    redis.close()

@app.get("/")
async def root():
    return {
        "service": "Video Bot API",
        "version": "1.0.0",
        "docs": "/docs"
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}

@app.get("/health/ready")
async def ready_check():
    """Readiness probe - checks database connection"""
    async with async_session_local() as session:
        try:
            await session.execute("SELECT 1")
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Database unavailable"
            )
    
    return {"status": "ready"}

@app.get("/health/live")
async def live_check():
    """Liveness probe - always healthy if process running"""
    return {"status": "alive"}

# Mount routers
app.include_router(views_router, prefix="/api/v1/views", tags=["Views"])
app.include_router(auth_router, prefix="/api/v1/auth", tags=["Authentication"])
app.include_router(verification_router, prefix="/api/v1/verify", tags=["Verification"])

# Import OAuth2 for future use (defined in auth.py)
oauth2_scheme = OAuth2PasswordBearer(tokenName="access_token")

from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup logic already in app.on_event("startup")
    yield
    # Cleanup logic already in app.on_event("shutdown")

app = FastAPI(lifespan=lifespan)
