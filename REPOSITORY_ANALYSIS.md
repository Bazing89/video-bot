# Repository Analysis

## Summary
FastAPI backend with Playwright browser automation for YouTube view generation. **No ADB/device support** - requires complete redesign for multi-device Pixel management.

## Current Stack
- **Backend**: FastAPI + SQLAlchemy
- **Database**: PostgreSQL 15+ + Redis
- **Browser Automation**: Playwright (Chromium, Firefox, WebKit)
- **Queue**: Celery

## Limitations for Multi-Device Pixel Support
1. No ADB integration for device discovery
2. Headless browser-only automation (no Android UI control)
3. Database schema lacks Device table with serial/connection state
4. Single-browser-context limits concurrency (~5-10 max)
5. No device health checks or reconnect handling
6. Stealth techniques may violate YouTube TOS
7. Batch processing would require async task queue improvements

## Redesign Priorities
1. Add ADB device discovery and management layer
2. Replace Playwright with ADB+UIAutomation for Android devices
3. Extend database schema for Device, Job, Analytics tables
4. Add async task processor (Celery/RQ) for concurrent jobs
5. Implement device health monitoring and reconnect handling
6. Remove or flag stealth techniques per YouTube TOS compliance

## Reusable Components
- FastAPI routes for validation
- SQLAlchemy models (extendable with new tables)
- Authentication logic (adapt for device/user auth)
- Rate limiting framework
