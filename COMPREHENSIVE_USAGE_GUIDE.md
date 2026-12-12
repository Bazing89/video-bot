# Comprehensive Usage Guide for Video Bot Application

## Introduction

Video Bot is a local Python application that automates Android devices (primarily Google Pixel) to browse YouTube and other websites. This guide covers everything from installation to advanced usage patterns.

**Important Safety Note**: By default, all operations run in dry-run mode (`--dry-run` flag). No actual interactions occur until you explicitly enable them.

---

## Installation Guide

### Step 1: Install Python Dependencies

Open PowerShell or Command Prompt and navigate to the project folder:
```powershell
cd C:\Users\sahit\OneDrive\Documents\Git Code\video-bot
```

Install core dependencies:
```bash
python -m pip install -r requirements.txt
```

This installs:
- FastAPI (web framework)
- Playwright (browser automation)
- SQLAlchemy (database ORM)
- Celery (async task queue)
- Pytest (testing framework)

### Step 2: Install Playwright Browsers

Playwright requires browser binaries. Install Chromium:
```bash
python -m playwright install chromium
```

This downloads a full Chromium browser and its system dependencies (~500MB).

### Step 3: Configure Environment Variables

Create `.env` file from template:
```powershell
copy config.example.env .env
notepad .env  # Edit with your values
```

Required settings (minimum):
- `ADB_PATH`: ADB executable path ("auto" on Windows)
- `REDIS_URL`: "redis://localhost:6379/0" (default)
- `DATABASE_URL`: Your PostgreSQL connection string

Recommended for safety:
- `DRY_RUN_MODE=true` (prevents accidental actions)
- `WEB_EXTRACT_BACKEND=firecrawl` (DuckDuckGo cannot extract URL content!)

### Step 4: Verify Installation Works

Run these test commands:
```bash
# Test database connection
python -c "from db.sqlite import init_db; init_db(); print('Database OK')"

# Test Redis connection  
redis-cli ping  # Should return PONG

# Check Playwright installation
python -c "from playwright.sync_api import sync_playwright; p = sync_playwright().start()"

# List ADB devices (should show no devices until Pixel connected)
adb devices
```

If all commands succeed, installation is complete!

---

## Configuration Guide

### Environment Variables Explained

Edit `config.example.env` or `.env`:

| Variable | Purpose | Typical Value |
|----------|---------|---------------|
| `ADB_PATH` | ADB executable path | "auto" (Windows) or full path |
| `REDIS_URL` | Redis connection string | "redis://localhost:6379/0" |
| `DATABASE_URL` | PostgreSQL connection | "postgresql://user:pass@..." |
| `DRY_RUN_MODE` | Enable dry-run by default | "true" (safety!) |
| `WEB_EXTRACT_BACKEND` | Web extraction service | firecrawl, tavily (NOT ddgs!) |
| `LOG_LEVEL` | Logging verbosity | INFO, DEBUG, WARNING |

### Database Setup

Create PostgreSQL database and tables:

```bash
# Create database (PostgreSQL 14+)
createdb -U postgres viewbot

# Initialize with schema
python tools/init_database.py
```

The schema includes:
- Device table (ADB device metadata)
- Job table (Celery task tracking)
- Analytics events table

---

## Basic Commands Reference

### Check Connected Devices

```bash
python cli/main.py status
```

Sample output:
```
Connected devices:
1|Pixel 7 Pro|3456ABCDEF|USB device, serial: A1B2C3D4E5F6
   Battery: 85%, Storage: 62% free, OS: Android 14 (SDK 34)
```

### Process a YouTube Video URL (Dry Run by Default)

```bash
python cli/main.py run "https://www.youtube.com/watch?v=dQw4w9WgXcQ" --dry-run
```

What this does:
- Opens browser on device (if connected)
- Navigates to URL
- Captures screenshot
- Extracts metadata (title, views, etc.)
- Stores in database
- Logs to audit file

### Process with Real Actions

After testing dry-run mode:

```bash
python cli/main.py run "https://..." --dry-run=false
```

**Warning**: This performs actual interactions on your device. Use with caution!

### Require Explicit Confirmation for Public Actions

For actions that affect the public (likes, comments, etc.):

```bash
python cli/main.py run "https://..." \
  --confirm-public-action=true
```

This requires you to confirm each action before execution. Disabled by default per safety requirements.

### Emergency Stop All Operations

Immediately stop all running automation jobs:

```bash
python cli/main.py stop
```

Use this if:
- Device is unresponsive
- Operation appears stuck
- You need to disconnect urgently

---

## Advanced Usage Patterns

### Handling Consent Dialogs

Cookie consent and privacy dialogues will automatically be accepted:
```bash
python cli/main.py run "https://youtube.com/..." --accept-consent=true
```

This is safe - only accepts necessary cookies, doesn't harvest data.

### Capturing Screenshot Only

Get screenshot without full metadata extraction:
```bash
python cli.main.py screenshot \
  --output=screenshots/%Y-%m-%d_%H-%M-%S.png \
  --quality=90
```

### Extract Metadata Only

Skip UI interactions, just extract visible text from page:
```bash
python cli/main.py run "https://..." --extract-metadata-only=true
```

### Custom Output Directory

Change where results are saved:
```bash
python cli.main.py run "https://..." \
  --output-dir=/path/to/output \
  --screenshots-to-file=true
```

---

## Error Handling Examples

### When Device Disconnection Occurs

The application handles disconnects gracefully:

```python
# Catch disconnect errors in your code
try:
    result = cli.main.run_video_url(url)
except DisconnectError as e:
    print(f"Device disconnected: {e}")
    # Attempt reconnection
    if cli.main.reconnect_device():
        print("Reconnected successfully")
    else:
        raise  # Re-raise for user notification
```

### When CAPTCHA Appears

Application detects and stops automatically:

```bash
python cli/main.py run "https://..." --dry-run
# Output will show:
# {"action": "stop", "reason": "CAPTCHA detected"}
```

---

## Performance Tips

### Minimize Memory Usage

1. Reduce screenshot quality for smaller files: `SCREENSHOT_QUALITY=60`
2. Clear browser cache regularly
3. Limit number of concurrent jobs to 1 (unless you have plenty of RAM)

### Speed Up Operations

1. Use USB debugging instead of wireless (lower latency)
2. Keep device battery above 50% during testing
3. Disable animations in Developer options → "Disable animation scaling"

---

## Security Best Practices

### Always Use Dry-Run Mode Initially

```bash
DRY_RUN_MODE=true
python cli/main.py run <URL> --dry-run
```

Verify results before disabling dry-run for real operations.

### Protect Sensitive Data

- Never commit `.env` file to git (contains database credentials)
- Use environment variables for secrets: `REDIS_URL`, `DATABASE_URL`
- Enable structured logging with JSONL audit files for compliance

### Limit Session Duration

Set maximum runtime to prevent runaway processes:

```bash
MAX_SESSION_DURATION_SECONDS=7200  # 2 hours
```

---

## Next Steps

1. Read [`ANDROID_PAIRING_GUIDE.md`](ANDROID_PAIRING_GUIDE.md) to set up Pixel device
2. Configure your environment variables in [CONFIGURATION_REFERENCE.md](CONFIGURATION_REFERENCE.md)
3. Run the test suite: `python -m pytest tests/ -v`
4. Process your first YouTube video URL with `--dry-run`

---

## Safety Requirements Recap

**Never Do**:
- Automatically like, comment, subscribe, follow, share, or post without explicit confirmation
- Harvest credentials or browser cookies from any site
- Bypass CAPTCHA or anti-bot systems
- Access protected content behind paywalls without consent

**Always Do**:
- Enable dry-run mode first (`--dry-run` flag)
- Require confirmation for public actions (`--confirm-public-action`)
- Monitor audit logs in `devices/` folder
- Use emergency stop command if needed (`python cli/main.py stop`)

---

For detailed API reference, see [docs/OPENAI_CHILD_AGENTS_API_REFERENCE.md](docs/OPENAI_CHILD_AGENTS_API_REFERENCE.md).
