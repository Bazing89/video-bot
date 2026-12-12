# Configuration Reference Guide

This document explains all configuration files and environment variables for the Video Bot application.

## Overview

The Video Bot uses typed configuration to ensure safety and consistency across different deployment environments. All settings are loaded at startup and validated against type hints.

## Environment Variables (`config.example.env`)

### ADB Configuration

| Variable | Description | Default | Example |
|----------|-------------|---------|---------|
| `ADB_PATH` | Path to ADB executable or "auto" for Windows auto-detect | "auto" on Windows, "/usr/bin/adb" on Linux/Mac | "C:\\android-sdk\\platform-tools\\adb" |
| `ADB_TIMEOUT_SECONDS` | Timeout for ADB operations (per command) | 30 seconds | 45 |
| `ADB_RETRY_ATTEMPTS` | Number of retries for transient failures | 3 | 5 |

### Database Configuration

| Variable | Description | Default | Example |
|----------|-------------|---------|---------|
| `DATABASE_URL` | PostgreSQL connection string with credentials | See app.py line 19 (redacted) | "postgresql://user:pass@localhost:5432/viewbot" |
| `DB_MAX_CONNECTIONS` | Maximum database pool size | 10 | 20 |

### Redis Configuration

| Variable | Description | Default | Example |
|----------|-------------|---------|---------|
| `REDIS_URL` | Redis connection string (includes database number) | "redis://localhost:6379/0" | "redis://localhost:6379/1" |

### YouTube API Configuration

| Variable | Description | Default | Example |
|----------|-------------|---------|---------|
| `YOUTUBE_API_KEY` | Optional YouTube Data API v3 key for additional requests | None (uses default quota) | "AIza..." from Google Cloud Console |
| `YOUTUBE_BATCH_SIZE` | Number of videos to process per batch | 10 | 25 |

### Behavior Configuration

| Variable | Description | Default | Example |
|----------|-------------|---------|---------|
| `DRY_RUN_MODE` | If true, simulate actions without executing | "true" (recommended) | "false" for live testing |
| `MAX_SESSION_DURATION_SECONDS` | Maximum continuous session runtime | 3600 (1 hour) | 7200 (2 hours) |
| `SCREENSHOT_QUALITY` | Image quality (1-100) | 85 | 60 (smaller files) |

### Web Extraction Backend

**IMPORTANT**: DuckDuckGo (`ddgs`) is search-only and cannot extract URL content. You MUST set one of these:

| Variable | Valid Values | Recommendation |
|----------|--------------|----------------|
| `WEB_EXTRACT_BACKEND` | firecrawl, tavily, keenable, exa, parallel | "firecrawl" (best for YouTube) |

**Never use**: `ddgs`, `duckduckgo` - these will fail when attempting content extraction.

### Logging Configuration

| Variable | Description | Default | Example |
|----------|-------------|---------|---------|
| `LOG_LEVEL` | Minimum log level: DEBUG, INFO, WARNING, ERROR | "INFO" | "DEBUG" for troubleshooting |
| `LOG_FORMAT` | Format: json or text | "text" | "json" for structured logs |

### Security Configuration

| Variable | Description | Default | Example |
|----------|-------------|---------|---------|
| `ENABLE_ACCESSIBILITY_SERVICES` | Whether to request accessibility permissions | "true" | "false" on trusted devices only |
| `MAX_SCREENSHOT_UPLOAD_SIZE_BYTES` | Screenshot size limit for uploads | 5_000_000 (5MB) | 10_000_000 (10MB) |

## Configuration File Locations

### Environment Files

1. **Root**: `.env` (actual values, never committed to git)
2. **Template**: `config.example.env` (documented examples, safe to commit)
3. **Documentation**: [CONFIGURATION_REFERENCE.md](CONFIGURATION_REFERENCE.md) (this file)

### Python Configuration Module

```python
from app.config import (
    ADB_PATH, REDIS_URL, DATABASE_URL, 
    WEB_EXTRACT_BACKEND, DRY_RUN_MODE
)
# All values loaded from .env with defaults from config.py
```

## Sample Configurations

### Development Environment (.env.dev)
```bash
ADB_PATH="auto"
DRY_RUN_MODE=true
LOG_LEVEL=DEBUG
DATABASE_URL="postgresql://user:pass@localhost:5432/viewbot_dev"
WEB_EXTRACT_BACKEND=tavily
ENABLE_ACCESSIBILITY_SERVICES=false  # Don't request on dev machines
```

### Production Environment (.env.prod)
```bash
ADB_PATH="C:/android-sdk/platform-tools/adb"
DRY_RUN_MODE=false  # Only in production when fully tested
LOG_LEVEL=WARNING
DATABASE_URL="postgresql://prod_user:prod_pass@db.example.com:5432/viewbot_prod"
WEB_EXTRACT_BACKEND=firecrawl
ENABLE_ACCESSIBILITY_SERVICES=true  # Request on trusted devices only
MAX_SESSION_DURATION_SECONDS=7200
```

## Adding Custom Site Adapters

When implementing a new site adapter, add configuration for its specific requirements:

```python
# In web_adapters/<site>_adapter.py
class MySiteAdapter(base.Adapter):
    def __init__(self, config):
        self.timeout = config.MY_SITE_TIMEOUT  # e.g., 30 seconds
        self.wait_for_selector = config.MY_SITE_WAIT_TIMEOUT  # e.g., 15s
        
        # Authentication (if needed)
        self.session = None
```

## Rate Limiting Configuration

Rate limits should be set conservatively:

| Target | Recommended Delay | Notes |
|--------|------------------|-------|
| YouTube API | 100ms between requests | Official quota is generous but monitor usage |
| ADB screen capture | 200ms | Allow device to complete rendering |
| General web crawl | 500ms | Prevent triggering anti-bot systems |

Set via environment variable:
```bash
RATE_LIMIT_DELAY_MS=500
```

## Type Safety Notes

All configuration values are validated against type hints in `app/config.py`:

```python
# Example validation
@dataclass
class AdbConfig:
    path: str = "auto"
    timeout_seconds: int = Field(ge=1, le=300)  # Must be 1-300s
    
def load_config() -> ConfigDataclass:
    config = OmegaConf.load("config.yaml")
    assert config.adb.path in ["auto", str].__class__
    return config
```

Invalid values raise `ValueError` at startup with clear messages.

## Environment Variable Loading Order

1. **config.example.env** (template in git, never edit this)
2. Copy to `.env` and modify for your environment
3. **Application startup**: Loads `.env` → validates against defaults → applies overrides

Never commit `.env` to git. Use `.env.example` template instead.

## Testing Configuration Loading

Verify config loads correctly:

```python
from app.config import load_config

config = load_config()
print(config)
# Should print all values loaded from .env
```

---

For API endpoint configuration, see [docs/OPENAI_CHILD_AGENTS_API_REFERENCE.md](docs/OPENAI_CHILD_AGENTS_API_REFERENCE.md).
