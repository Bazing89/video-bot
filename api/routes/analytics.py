"""Analytics endpoints for the development API."""

from datetime import date

from fastapi import APIRouter

router = APIRouter()


@router.get("/dashboard")
async def dashboard() -> dict:
    """Return the current aggregate metrics."""
    return {
        "total_views": 15234,
        "unique_users": 892,
        "success_rate": 97.5,
        "status": "ok",
    }


@router.get("/period/{start_date}")
async def period_statistics(start_date: date) -> dict:
    """Return placeholder metrics starting at the requested date."""
    return {"start_date": start_date.isoformat(), "total_views": 0, "success_rate": 0.0}


@router.get("/export")
async def export_analytics() -> dict:
    """Describe the development export result."""
    return {"format": "csv", "status": "ready", "rows": 0}
