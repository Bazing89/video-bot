"""
API Routes Index for Video Bot
This file lists all available route modules and their endpoints
"""

from fastapi import APIRouter

router = APIRouter()

# Available route modules
ROUTES_MODULE_PATHS = {
    "auth": "api.routes.auth",
    "views": "api.routes.views",
    "analytics": "api.routes.analytics"
}


@router.get("/index")
async def get_available_routes():
    """
    List all available API routes
    
    Returns:
        Dictionary of route names and their descriptions
    """
    
    routes_info = {
        "/api/v1/auth/register": "POST - Register a new user",
        "/api/v1/auth/login": "POST - Login and get JWT token",
        "/api/v1/auth/refresh": "POST - Refresh access token",
        "/api/v1/views/list": "GET - List all views",
        "/api/v1/views/generate": "POST - Queue authorized playback verification",
        "/api/v1/views/generate/{id}": "GET - Read playback verification status",
        "/api/v1/views/generate-batch": "POST - Batch process multiple views",
        "/api/v1/views/delete/{id}": "DELETE - Remove view (admin only)",
        "/api/v1/views/stats": "GET - Get persisted playback statistics",
        "/api/v1/analytics/dashboard": "GET - Dashboard metrics and performance",
        "/api/v1/analytics/period/{start_date}": "GET - Period statistics",
        "/api/v1/analytics/export": "GET - Export analytics data"
    }
    
    return {
        "service": "Video Bot API",
        "version": "1.0.0",
        "routes": routes_info,
        "base_url": "/api/v1",
        "docs": "/docs"
    }
