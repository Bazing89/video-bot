# Video Bot Application Architecture Summary

## High-Level Overview

The Video Bot is a local Python application that automates Android devices (primarily Google Pixel) to browse and interact with web content, particularly YouTube video pages. It operates entirely on your local machine unless configured for cloud deployment.

### System Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                    VIDEO BOT APPLICATION                      │
├─────────────────────────────────────────────────────────────┤
│  CLI Layer (cli/main.py)                                      │
│    ├─ status: list connected devices                          │
│    ├─ run: process URL with optional flags                     │
│    ├─ stop/pause/resume: job control                           │
│    └─ --dry-run, --confirm-public-action: safety flags         │
├─────────────────────────────────────────────────────────────┤
│  ADB Device Management (devices/adb_manager.py)               │
│    ├─ discover_devices(): enumerate USB/wireless devices       │
│    ├─ connect(): establish ADB session                         │
│    ├─ disconnect(): gracefully close connection                 │
│    └─ health_check(): battery, storage, network status         │
├─────────────────────────────────────────────────────────────┤
│  UI Automation (devices/ui_automation.py)                     │
│    ├─ screenshot(): capture device screen                      │
│    ├─ tap/scroll(text): interact with UI                       │
│    ├─ enter_text(): input into text fields                      │
│    ├─ navigate_back(): handle navigation                        │
│    └─ detect_app_foreground(): identify active app              │
├─────────────────────────────────────────────────────────────┤
│  Web Adapters (web_adapters/)                                  │
│    ├─ base_adapter.py: abstract interface                      │
│    ├─ youtube_adapter.py: YouTube page handling                │
│    ├─ block_detection.py: CAPTCHA/login/paywall detection      │
│    └─ web_service.py: Playwright browser automation             │
├─────────────────────────────────────────────────────────────┤
│  Orchestrator (integrations/orchestrator.py)                  │
│    ├─ routes between adapters                                  │
│    ├─ handles error recovery                                    │
│    └─ manages session state                                     │
├─────────────────────────────────────────────────────────────┤
│  Database Layer (models/database_models_extended.py)          │
│    ├─ Device: ADB device metadata                              │
│    ├─ Job: task queue for Celery                               │
│    └─ Analytics: event logging                                 │
├─────────────────────────────────────────────────────────────┤
│  Data Layer                                                  │
│    ├─ SQLite/PostgreSQL: persistent storage                     │
│    ├─ Redis (localhost): Celery message queue                  │
│    └─ JSONL: audit logs for safety compliance                  │
├─────────────────────────────────────────────────────────────┤
│  Local Processing Only (unless configured otherwise)           │
└─────────────────────────────────────────────────────────────┘
```

## Component Responsibilities

### CLI Entry Point (`cli/main.py`)
- **Purpose**: User interface for running automation jobs
- **Input**: URLs, command-line flags, configuration
- **Output**: Processing results, screenshots, extracted data
- **Key Flags**:
  - `--dry-run`: Preview actions without execution (default)
  - `--confirm-public-action`: Require explicit confirmation before likes/comments
  - Timeout and retry handling

### Device Management Layer (`devices/adb_manager.py`)
- **Purpose**: Abstract ADB protocol details from rest of application
- **Key Functions**:
  - Discovery: `adb devices -l` to list connected phones
  - Connection: Establishes persistent ADB session
  - Health Monitoring: Battery level, storage space, network connectivity
  - Disconnect/Reconnect: Graceful handling with 3s USB renegotiation wait

### UI Automation (`devices/ui_automation.py`)
- **Purpose**: Execute touch interactions on Android UI
- **Implements**:
  - Screenshot capture and compression
  - Tap coordinates from accessibility tree
  - Swipe gestures for scrolling
  - Text input into editable fields
  - Back navigation detection

### Web Adapters (`web_adapters/`)
- **Purpose**: Site-specific handling with block detection
- **Base Interface**: Common methods for all adapters
- **YouTube Adapter**: Handles video metadata, consent dialogs
- **Block Detection**: Identifies CAPTCHA, login prompts, paywalls, 403 errors

### Orchestrator (`integrations/orchestrator.py`)
- **Purpose**: Glue code between device and web layer
- **Handles**:
  - Routing between adapters
  - Error recovery from blocked pages
  - Session state management across operations

## Data Flow

```
1. User launches: python cli/main.py run <URL> [flags]
   ↓
2. CLI validates flags (--dry-run, --confirm-public-action)
   ↓
3. Orchestrator selects appropriate web adapter (youtube.py for YouTube)
   ↓
4. Playwright opens browser on device (web_service.py)
   ↓
5. Web adapter detects if page is blocked (login/CAPTCHA/paywall)
   ↓
6. If accessible: extractor pulls metadata (title, description, etc.)
   ↓
7. Results stored in SQLite/PostgreSQL and JSONL audit log
   ↓
8. Screenshots captured to specified output directory
```

## Extension Points for Custom Adapters

To add support for a new website:

1. Create `web_adapters/my_site_adapter.py` inheriting from `base.Adapter`
2. Implement required methods:
   - `detect_blocks()`: Check for CAPTCHA, login, paywall
   - `can_visit_url(url)`: Validate URL structure
   - `extract_metadata(page)`: Pull relevant data fields
   - `summarize_content(page)`: Faithful summarization (Phase 3)
3. Register adapter in orchestrator's router mapping

Example stub:
```python
class MySiteAdapter(base.Adapter):
    def detect_blocks(self):
        if "captcha" in page.text_lower:
            return BlockType.CAPTCHA
    
    def extract_metadata(self):
        title = self.find_element(".article-title")
        return {"title": title.text, "url": self.url}
```

## Security Architecture

### Safety Requirements (Always Enforced)
- **No automatic engagement**: Never auto-like/comment/subscribe/follow/share/post
- **Explicit confirmation required** for public actions (`--confirm-public-action`)
- **Emergency stop command** available (`cli/main.py stop`)
- **Timeout limits** on all operations (30s default per operation)
- **Rate limiting** to respect API and anti-bot systems

### What Is NOT Collected
- Browser cookies from external sites
- User credentials (passwords, session tokens)
- Financial data or payment information
- Personal identifiers without explicit consent

### Audit Logging
All actions logged to JSONL files for accountability:
```jsonl
{"timestamp": "2024-12-12T15:35:00Z", "action": "screenshot", "device": "Pixel 7", "serial": "A1B2"}
{"timestamp": "2024-12-12T15:36:00Z", "action": "tap", "target": ".video-title", "result": "success"}
```

## Deployment Considerations

### Local Development (Recommended)
```bash
# Install dependencies
pip install -r requirements.txt
python -m playwright install chromium

# Run CLI
python cli/main.py run <url>
```

### Rate Limits
- YouTube API: 10,000 units/day (official quota)
- ADB operations: Respect Android's touch event rate limits
- Web crawls: Implement delays between requests to avoid triggering blocks

### Resource Usage
- Minimum RAM: 2GB for browser + device emulation
- Storage: Depends on screenshot retention policy
- Network: Prefer Wi-Fi for large data transfers

## Safety & Compliance Notes

### Never Do
- Circumvent CAPTCHA or bot detection systems
- Harvest credentials from any site
- Bypass paywalls without user consent
- Violate terms of service of target websites
- Scrape content beyond what's displayed in UI

### Always Do
- Enable dry-run mode before automation (`--dry-run` flag)
- Review audit logs after every session
- Respect rate limits and request throttling
- Stop immediately when CAPTCHA appears
- Confirm actions requiring user interaction

---

This architecture summary document complements the detailed API reference in [docs/OPENAI_CHILD_AGENTS_API_REFERENCE.md](docs/OPENAI_CHILD_AGENTS_API_REFERENCE.md) and implementation guides.
