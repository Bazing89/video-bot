"""Main FastAPI application for Video Bot."""

import os
import time
import asyncio
import json
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer
from redis import Redis
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from api.routes.analytics import router as analytics_router
from api.routes.auth import router as auth_router
from api.routes.index import router as index_router
from api.routes.views import router as views_router
from models.database_models import Base, View


def _async_database_url(url: str) -> str:
    """Use asyncpg with SQLAlchemy's async engine."""
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+asyncpg://", 1)
    return url


DATABASE_URL = _async_database_url(
    os.getenv("DATABASE_URL", "postgresql://user:password@localhost:5432/viewbot")
)
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
AUTHORIZED_VIDEO_IDS = {
    item.strip()
    for item in os.getenv("AUTHORIZED_VIDEO_IDS", "").split(",")
    if item.strip()
}

engine = create_async_engine(DATABASE_URL, echo=False)
session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
redis = Redis.from_url(REDIS_URL, decode_responses=True)


async def _process_playback_job(job: dict) -> None:
    """Process one queued authorized playback verification job."""
    view_id = int(job["view_id"])
    async with session_factory() as session:
        view = await session.get(View, view_id)
        if view is None:
            return
        view.status = "processing"
        await session.commit()

    video_id = job.get("video_id")
    if not video_id or video_id not in AUTHORIZED_VIDEO_IDS:
        async with session_factory() as session:
            view = await session.get(View, view_id)
            if view:
                view.status = "failed"
                view.error_message = "Video ID is not in AUTHORIZED_VIDEO_IDS."
                await session.commit()
        return

    try:
        from bot.youtube_player import verify_authorized_playback

        result = await verify_authorized_playback(job["video_url"], minimum_seconds=5.0)
        async with session_factory() as session:
            view = await session.get(View, view_id)
            if view:
                if result.get("status") == "success":
                    view.status = "playback_verified"
                    view.playback_seconds = result.get("playback_seconds")
                    view.completed_at = datetime.now(timezone.utc)
                else:
                    view.status = "failed"
                    view.error_message = result.get("message", "Playback verification failed.")
                await session.commit()
    except Exception as exc:
        async with session_factory() as session:
            view = await session.get(View, view_id)
            if view:
                view.status = "failed"
                view.error_message = str(exc)
                await session.commit()


async def _job_worker() -> None:
    """Continuously consume jobs from the durable Redis queue."""
    while True:
        item = await asyncio.to_thread(redis.brpop, "playback_jobs", timeout=1)
        if item:
            await _process_playback_job(json.loads(item[1]))


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Create tables and initialize the development rate-limit counter."""
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    redis.setex("rate_limit_reset_time", 3600, str(int(time.time()) + 3600))
    worker = asyncio.create_task(_job_worker())
    try:
        yield
    finally:
        worker.cancel()
        await asyncio.gather(worker, return_exceptions=True)
    await engine.dispose()
    redis.close()


app = FastAPI(
    title="Video Bot API",
    description="YouTube View Generation and Analytics System",
    version="1.0.0",
    lifespan=lifespan,
)
app.state.session_factory = session_factory
app.state.redis = redis

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "*").split(","),
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root() -> dict:
    return {"service": "Video Bot API", "version": "1.0.0", "docs": "/docs"}


@app.get("/health")
async def health_check() -> dict:
    return {"status": "healthy"}


@app.get("/health/live")
async def live_check() -> dict:
    return {"status": "alive"}


@app.get("/health/ready")
async def ready_check() -> dict:
    try:
        async with session_factory() as session:
            await session.execute(text("SELECT 1"))
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database unavailable",
        ) from exc
    return {"status": "ready"}


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

app.include_router(index_router, tags=["Index"])
app.include_router(views_router, prefix="/api/v1/views", tags=["Views"])
app.include_router(auth_router, prefix="/api/v1/auth", tags=["Authentication"])
app.include_router(analytics_router, prefix="/api/v1/analytics", tags=["Analytics"])
