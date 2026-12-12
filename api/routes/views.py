"""Persistent authorized playback-verification jobs."""

import json
import re
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Body, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select

from models.database_models import View

router = APIRouter()
VIDEO_ID_PATTERN = re.compile(r"(?:youtube\.com/watch\?v=|youtu\.be/|youtube\.com/shorts/)([^&?/]+)", re.I)


class ViewGenerateRequest(BaseModel):
    video_url: str = Field(..., min_length=1, max_length=500, pattern=r"^(https?://)?(www\.)?(youtube\.com|youtu\.be)/.*$")
    device_type: Optional[str] = Field(default="desktop", pattern=r"^(mobile|desktop|tablet)$")


class ViewStatsResponse(BaseModel):
    total_views: int
    unique_users: int
    platforms: List[str]
    success_rate: float


def extract_video_id(url: str) -> Optional[str]:
    match = VIDEO_ID_PATTERN.search(url)
    return match.group(1) if match else None


async def get_view(request: Request, view_id: int) -> View:
    async with request.app.state.session_factory() as session:
        view = await session.get(View, view_id)
        if view is None:
            raise HTTPException(status_code=404, detail="Job not found")
        return view


@router.get("/")
async def list_views(request: Request):
    async with request.app.state.session_factory() as session:
        result = await session.execute(select(View).order_by(View.created_at.desc()).limit(50))
        views = result.scalars().all()
        return [{"id": view.id, "video_id": view.video_id, "status": view.status, "created_at": view.created_at} for view in views]


@router.post("/generate", status_code=status.HTTP_202_ACCEPTED)
async def generate_view(request: Request, payload: ViewGenerateRequest):
    video_id = extract_video_id(payload.video_url)
    if not video_id:
        raise HTTPException(status_code=422, detail="Could not extract a YouTube video ID.")

    async with request.app.state.session_factory() as session:
        view = View(
            video_url=payload.video_url,
            video_id=video_id,
            device_type=payload.device_type,
            status="queued",
            created_at=datetime.now(timezone.utc),
        )
        session.add(view)
        await session.commit()
        await session.refresh(view)
        request.app.state.redis.lpush(
            "playback_jobs",
            json.dumps({"view_id": view.id, "video_id": video_id, "video_url": payload.video_url}),
        )
        return {
            "job_id": view.id,
            "video_id": video_id,
            "status": view.status,
            "message": "Playback verification queued.",
        }


@router.get("/generate/{view_id}")
async def get_generation_status(request: Request, view_id: int):
    async with request.app.state.session_factory() as session:
        view = await session.get(View, view_id)
        if view is None:
            raise HTTPException(status_code=404, detail="Job not found")
        return {
            "job_id": view.id,
            "video_id": view.video_id,
            "status": view.status,
            "error": view.error_message,
            "playback_seconds": view.playback_seconds,
            "completed_at": view.completed_at,
        }


@router.post("/generate-batch")
async def generate_views_batch(request: Request, requests: List[ViewGenerateRequest] = Body(...)):
    results = []
    for payload in requests:
        results.append(await generate_view(request, payload))
    return {"total_requests": len(results), "processed": len(results), "results": results}


@router.delete("/{view_id}")
async def delete_view(request: Request, view_id: int):
    async with request.app.state.session_factory() as session:
        view = await session.get(View, view_id)
        if view is None:
            raise HTTPException(status_code=404, detail="Job not found")
        await session.delete(view)
        await session.commit()
    return {"message": f"Job {view_id} deleted"}


@router.get("/stats")
async def get_view_stats(request: Request):
    async with request.app.state.session_factory() as session:
        total = await session.scalar(select(func.count(View.id))) or 0
        verified = await session.scalar(select(func.count(View.id)).where(View.status == "playback_verified")) or 0
        users = await session.scalar(select(func.count(func.distinct(View.user_id)))) or 0
        platform_rows = await session.execute(select(View.device_type).where(View.device_type.is_not(None)).distinct())
        platforms = [row[0] for row in platform_rows]
    return ViewStatsResponse(
        total_views=total,
        unique_users=users,
        platforms=platforms,
        success_rate=round((verified / total) * 100, 2) if total else 0.0,
    )
