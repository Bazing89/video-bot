"""
API Routes Index for Video Bot
This file lists all available route modules and their endpoints
"""

# Available route modules (to be imported in app.py)
ROUTES_MODULE_PATHS = {
    "auth": "api.routes.auth",
    "views": "api.routes.views",
    "analytics": "api.routes.analytics"  # To be created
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
        "/api/v1/views/generate": "POST - Generate new view request",
        "/api/v1/views/generate-batch": "POST - Batch process multiple views",
        "/api/v1/views/delete/{id}": "DELETE - Remove view (admin only)",
        "/api/v1/views/stats": "GET - Get aggregated view statistics",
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
