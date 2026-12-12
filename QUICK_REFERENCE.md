# Quick Reference Guide

One-line commands and snippets for everyday use of Video Bot.

## Common Tasks

### Check Connected Devices
```bash
python cli/main.py status
```

Output example:
```
Connected devices:
1|Pixel 7 Pro|3456ABCDEF|USB device, serial: A1B2C3D4E5F6
   Battery: 85%, Storage: 62% free, OS: Android 14 (SDK 34)
```

### Process a YouTube Video URL (Safe Preview)
```bash
python cli/main.py run "https://www.youtube.com/watch?v=VIDEO_ID" --dry-run
```

### Process with Real Actions (After Testing Dry-Run)
```bash
python cli.main.py run "https://..." --dry-run=false
```

### Require Explicit Confirmation for Public Actions
```bash
python cli/main.py run "https://..." --confirm-public-action=true
```

### Emergency Stop All Running Jobs
```bash
python cli/main.py stop
```

### Pause a Running Job (if supported)
```bash
python cli.main.py pause --job-id=YOUR_JOB_ID
```

### Resume a Paused Job
```bash
python cli.main.py resume --job-id=YOUR_JOB_ID
```

## Testing Your Setup

### Verify ADB Connection Works
```bash
adb devices -l
```

Expected output:
```
List of devices attached
A1B2C3D4E5F6    device   product:lynx, model:Pixel 7 Pro, device:lynx
```

### Test Screenshot Capture
```bash
adb shell screencap -p /sdcard/test.png
adb pull /sdcard/test% %temp%
```

### List Installed Apps on Device
```bash
adb shell pm list packages | grep com.google
```

### Check Battery and Storage Status
```bash
adb shell dumpsys battery
adb shell dmverity-status  # For storage verification
```

## Configuration One-Liners

### Show Current Environment Variables
```bash
python -c "from app.config import *; print(f'DRY_RUN={DRY_RUN_MODE}')"
```

### Check Web Extraction Backend
```bash
python -c "from app.config import WEB_EXTRACT_BACKEND; print(f'Backend: {WEB_EXTRACT_BACKEND}')"
```

### Test Database Connection
```bash
python -c "import sys; sys.path.insert(0, '.'); from db.sqlite import init_db; init_db(); print('Database OK')"
```

## Metadata Extraction Examples

### Extract Video Title Only
```bash
python cli/main.py run "https://www.youtube.com/watch?v=VIDEO_ID" \
  --extract-field=title-only \
  --dry-run
```

### Extract Full Metadata
```bash
python cli.main.py run "https://..." --extract-field=all-fields
# Returns: title, description, views, likes, duration, thumbnail_url
```

## Screenshot Capture Examples

### Capture Current Screen
```bash
adb shell screencap -p /sdcard/capture.png
adb pull /sdcard/capture.png %temp%/screenshot_$(date +%s).png
```

### Set Screenshot Quality (1-100)
```bash
export SCREENSHOT_QUALITY=85  # Balance between size and quality
```

## Device Management Commands

### Connect Specific Serial
```bash
python cli.main.py connect --serial=A1B2C3D4E5F6
```

### Disconnect Device
```bash
python cli/main.py disconnect --serial=A1B2C3D4E5F6
```

### Reconnect After Disconnection
```bash
adb kill-server && adb start-server  # Full reset if needed
adb devices -l  # Check reconnected
```

## Error Recovery Commands

### Kill Stuck Process
```bash
python cli/main.py stop --force
```

### Clear Redis Queue (if jobs stuck)
```bash
redis-cli flushdb  # Only in development!
# Or use: python tools/clear_queue.py
```

### Reset ADB Server
```bash
adb kill-server && adb start-server
```

## Debug Mode Commands

### Enable Debug Logging Temporarily
```bash
LOG_LEVEL=DEBUG python cli/main.py run "https://..." --dry-run
```

### View Structured Logs to File
```bash
python cli.main.py run "https://..." \
  --log-file=/tmp/video-bot-logs.jsonl \
  --log-format=json
```

## Rate Limiting Examples

### Set Conservative Rate Limits
```bash
RATE_LIMIT_DELAY_MS=500
DRY_RUN_MODE=true
```

### View Rate Limit Status
```bash
# Requires running app: from integrations.rate_limiter import status
print(rate_limiter.status())  # Shows remaining quotas
```

## Quick Troubleshooting

### Device Not Detected by ADB
```bash
adb kill-server && adb start-server
adb devices -l
```

### Check USB Mode on Pixel
1. Settings → About phone → tap Build number
2. Go back to Developer options
3. Ensure "USB debugging" is ON
4. Try different USB cable (must support data transfer)

### Playwright Browser Not Found
```bash
python -m playwright install chromium
```

## Testing Complete System

Run all components verification:

```bash
# 1. Check Python and dependencies
python --version
pip list | grep -E "playwright|fastapi|celery"

# 2. Install Playwright browsers
python -m playwright install chromium

# 3. Verify Redis connection
redis-cli ping  # Should return PONG

# 4. Test database connection
python -c "import sys; sys.path.insert(0, '.'); from db.sqlite import init_db; init_db(); print('Database connected')"

# 5. Check ADB devices
adb devices -l

# 6. Run test suite
python -m pytest tests/ -v --tb=short
```

## Common Pitfalls to Avoid

❌ **Never** run without `--dry-run` initially  
✅ Always: `python cli/main.py run <URL> --dry-run`

❌ **Never** forget to enable USB debugging on Pixel  
✅ Check: Settings → Developer options → USB debugging = ON

❌ **Never** use DuckDuckGo as web extraction backend  
✅ Set: WEB_EXTRACT_BACKEND=firecrawl or tavily

❌ **Never** disable accessibility services after automation  
✅ Re-enable if operations fail unexpectedly

## Environment Variables Quick Set

```bash
# Set in current session
export DRY_RUN_MODE=true
export LOG_LEVEL=INFO
export REDIS_URL="redis://localhost:6379/0"

# Persist for all future sessions
echo "DRY_RUN_MODE=true" >> ~/.env  # Then source or restart app
```

---

For detailed explanations, see [CONFIGURATION_REFERENCE.md](CONFIGURATION_REFERENCE.md).
