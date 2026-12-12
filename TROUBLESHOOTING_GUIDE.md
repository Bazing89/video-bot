# Troubleshooting Guide

Common error messages and their solutions for Video Bot on Windows with Android devices.

## Quick Index

| Error Message | Section |
|---------------|---------|
| "no devices found" | [ADB Device Not Detected](#adb-device-not-detected) |
| "Permission denied" | [Permission Denied Errors](#permission-denied-errors) |
| "playwright chromium not found" | [Playwright Browser Missing](#playwright-browser-missing) |
| "Redis connection failed" | [Redis Connection Issues](#redis-connection-issues) |
| "database connection error" | [Database Connection Errors](#database-connection-errors) |
| "timeout waiting for response" | [Timeout and Rate Limit Errors](#timeout-and-rate-limit-errors) |

## ADB Device Not Detected

### Problem
```
adb devices
List of devices attached (empty output - no devices)
```

### Causes & Solutions

**Cable Issue**
- Use only the original USB cable or a known good data-capable cable
- Many charging-only cables work for power but not ADB communication
- Test with different cable if device not detected

**ADB Server Needs Restart**
```bash
adb kill-server
adb start-server
adb devices -l  # Re-list to check if device appears
```

**Device Not in Developer Mode**
1. Settings → About phone
2. Tap "Build number" 7 times
3. Confirm "You are now a developer!" message
4. Enable USB debugging in Developer options

**USB Debugging Disabled on Device**
- After enabling, you must reconnect device to trigger ADB prompt
- On Pixel: Pull up notification shade → "Allow USB debugging?" → Tap OK

**Wrong Android SDK Path**
```bash
# Windows - verify ADB is in PATH
where adb  # Should return C:\android-sdk\platform-tools\adb.exe

# Add to PATH if needed
setx PATH "%PATH%;C:\android-sdk\platform-tools"
```

**Wireless Debugging Timeout**
```bash
# Device not appearing with wireless connection
adb connect 192.168.1.X:5555  # Replace with device IP

# Or enable pairing on device first
# Settings → Developer options → Wireless debugging → Enable
# Select device from pairing prompt
```

## Permission Denied Errors

### Problem
```
Permission denied: cannot execute /path/to/ui_automation.py
Permission denied while running ADB shell command
```

### Solutions

**Run PowerShell as Administrator (for some commands)**
```powershell
Start-Process powershell -Verb RunAs
```

**Grant Execution Policy for Script Files**
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Command "python script.py"
```

## Playwright Browser Missing

### Problem
```
playwright: chromium executable does not exist at specified path
Browser launch failed with code 1
```

### Solution

```bash
# Install Playwright browser binaries
python -m playwright install chromium

# On Windows, this downloads Chromium and system dependencies
# May take several minutes depending on internet speed

# Verify installation
python -c "from playwright.sync_api import sync_playwright; p = sync_playwright().start()"
```

## Redis Connection Issues

### Problem
```
redis.exceptions.ConnectionError: Error connecting to Redis
Connection refused (port 6379)
Redis connection timed out after 30s
```

### Solutions

**Check Redis is Running**
```powershell
# Windows WSL or native Redis server
redis-cli ping  # Should return PONG
netstat -an | findstr :6379  # Confirm port listening
```

**Start Redis Service (if installed locally)**
```powershell
redis-server --daemonize yes
```

**Update REDIS_URL in .env**
```bash
# Wrong: redis://nonexistent-host:6379/0
# Right: redis://localhost:6379/0
echo "REDIS_URL=redis://localhost:6379/0" >> .env
```

## Database Connection Errors

### Problem
```
psycopg2.OperationalError: could not translate host name "localhost"
sqlalchemy.exc.OperationalError: (psycopg2.OperationalError) connection refused
```

### Solutions

**PostgreSQL Not Running**
```powershell
# Windows - check if PostgreSQL service is running
Get-Service -Name postgresql*  # List PostgreSQL services
Start-Service postgresql-x64-14  # Replace with your version
```

**Update DATABASE_URL in .env**
```bash
# Format: postgresql://user:password@host:port/database_name
echo "DATABASE_URL=postgresql://username:password@localhost:5432/viewbot" >> .env
```

**Create Database If Missing**
```sql
-- Connect to PostgreSQL
psql -U postgres -d postgres

-- Create database if doesn't exist
CREATE DATABASE viewbot;

-- Exit and restart app
\q
```

## Timeout and Rate Limit Errors

### Problem
```
TimeoutError: operation timed out after 30s
Rate limit exceeded: too many requests
429 Too Many Requests from IP address X.X.X.X
```

### Solutions

**Increase Individual Operation Timeout**
```bash
echo "ADB_TIMEOUT_SECONDS=60" >> .env  # Default is 30s
```

**Add Retry Delays**
```python
import time

# Before retrying failed request
time.sleep(2 ** attempt)  # Exponential backoff: 1, 2, 4, 8... seconds
```

**Enable Dry Run Mode for Debugging**
```bash
DRY_RUN_MODE=true
python cli/main.py run <URL> --dry-run
```

## Memory/Resource Issues

### Problem
```
MemoryError: Unable to allocate temporary buffer
System out of memory - terminate process
Segmentation fault (core dumped)
```

### Solutions

**Reduce Screenshot Quality**
```bash
SCREENSHOT_QUALITY=60  # Lower = smaller files, more memory efficient
```

**Restart Processes Freeing Memory**
```powershell
# Kill stuck browser processes
taskkill /F /IM chrome.exe
taskkill /F /IM msedge.exe

# Or use: taskkill /F /PID <process_id>
```

**Increase Virtual Memory on Windows**
1. Open System Properties → Advanced → Performance Settings → Advanced
2. Virtual memory → Change → Set custom size (pagefile.sys)
3. Restart computer

## Network Connectivity Issues

### Problem
```
Network is unreachable or Connection timed out
Cannot resolve host: api.example.com
SSL certificate verification failed
```

### Solutions

**Proxy Configuration (if needed)**
```bash
export HTTPS_PROXY="http://proxy-server:port"
export HTTP_PROXY="http://proxy-server:port"
python cli/main.py run <URL>
```

**Clear DNS Cache**
```powershell
ipconfig /flushdns
```

## Log File Analysis

Structured logs are written to JSONL files for debugging.

### View Recent Logs
```bash
tail -50 /path/to/logs.jsonl
```

### Search for Errors in Logs
```bash
grep -i "error\|exception" /path/to/logs.jsonl | tail -100
```

### Common Log Patterns and Meanings

```jsonl
{"level": "INFO", "component": "adb_manager", "message": "Connected to device"}
{"level": "DEBUG", "component": "ui_automation", "message": "Screenshot captured"}
{"level": "WARNING", "component": "block_detection", "message": "CAPTCHA detected - stopping"}
{"level": "ERROR", "component": "web_adapters", "message": "YouTube page not found (404)"}
```

## Emergency Procedures

### Graceful Shutdown All Operations
```bash
python cli/main.py stop
```

### Reset Everything (Nuclear Option)
```bash
# Stop all jobs
python cli.main.py stop --force

# Clear Redis queue (development only!)
redis-cli FLUSHALL  # DANGER: Deletes all data!

# Restart ADB server
adb kill-server && adb start-server

# Restart database (if PostgreSQL service)
Get-Service postgresql* | ForEach-Object { Restart-Service $_.Name }
```

## Getting More Help

### Check Project Issues on GitHub
Visit repository's Issues tab for known problems and their fixes:
https://github.com/Bazing89/video-bot/issues

### Review Error Logs in Order
1. `devices/` folder - ADB operation logs
2. Root folder - Main application logs
3. Database logs - PostgreSQL slow query logs (if configured)

### Contact Support With This Info
When reporting issues, include:
- Error message verbatim (including stack traces if any)
- Version of Python and operating system
- Current branch: `git log --oneline -1`
- Output of `adb devices -l`
- Relevant configuration from `.env` file

---

**Pro Tip**: Always run with `--dry-run` flag first to catch errors without side effects!
