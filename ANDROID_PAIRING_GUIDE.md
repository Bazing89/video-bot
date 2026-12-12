# Android Device Pairing Guide

Complete instructions for connecting Google Pixel devices to the Video Bot application using ADB.

## Prerequisites

Before you begin, ensure you have:

- Windows computer with Python 3.11+ installed
- Android USB debugging enabled on your Pixel device
- Chrome/Edge driver installed (comes with Playwright)
- At least 2GB RAM available for ADB processes

## Part 1: Enable Developer Options on Pixel

### Step 1.1: Access Settings
1. On your Google Pixel, open **Settings** app
2. Go to **About phone** section
3. Find **Build number** entry
4. Tap "Build number" 7 times quickly
5. Enter Google account PIN/pattern when prompted
6. You should see message: "You are now a developer!"

### Step 1.2: Enable USB Debugging
1. Navigate back to **Settings** → **System** → **Developer options**
2. Find **USB debugging** toggle
3. Turn it ON (confirm if prompted)
4. Note the checkbox below "USB debugging" - leave checked

## Part 2: Pair Pixel via USB Cable

### Step 2.1: Install ADB on Windows
```powershell
# Option A: Use Android SDK Platform Tools (recommended)
# Download from: https://developer.android.com/studio/releases/platform-tools
# Extract to: C:\android-sdk\platform-tools

# Option B: Add ADB to PATH manually
$env:Path += ";C:\android-sdk\platform-tools"
```

### Step 2.2: Connect Device via USB
1. Use the USB cable that came with your Pixel (or a good quality cable)
2. Connect Pixel to Windows computer
3. On Pixel, a popup appears: "Allow USB debugging?"
4. Tap **OK** or **Allow from this computer** (check USB debugging exceptions list)

### Step 2.3: Verify Connection
```powershell
cd C:\Users\sahit\OneDrive\Documents\Git Code\video-bot
.\venv\Scripts\python.exe cli/main.py status
```

Expected output:
```
Connected devices:
1|Pixel 7 Pro|3456ABCDEF|USB device, serial: A1B2C3D4E5F6
   Battery: 85%, Storage: 62% free, OS: Android 14 (SDK 34)
```

If you see "no devices," check the troubleshooting section below.

## Part 3: Wireless Debugging Setup (Optional)

Wireless debugging allows ADB commands over Wi-Fi without cable connection.

### Step 3.1: Enable Wireless Debugging
1. On Pixel, go to **Settings** → **System** → **Developer options**
2. Scroll down to find **Wireless debugging**
3. Tap and select **Enable wireless debugging**
4. Confirm the dialog

### Step 3.2: Connect Device Wirelessly
1. Ensure Pixel and computer are on same Wi-Fi network
2. On Pixel, tap "Select device to pair" in wireless debugging menu
3. Enter the displayed IP address (e.g., `192.168.1.45:5555`) from your Windows terminal
4. Accept the pairing prompt on Pixel

### Step 3.3: Test Wireless Connection
```powershell
adb connect 192.168.1.45:5555
adb devices  # Should show device as connected
```

**Note:** Wireless debugging has higher latency than USB. Use USB for critical operations, wireless for quick checks.

## Part 4: Granting Accessibility Permissions

The Video Bot needs accessibility permissions to automate UI actions on Android.

### Step 4.1: Enable Accessibility Services
1. On Pixel, go to **Settings** → **Apps** → **See all apps**
2. Find and tap **Video Bot** app (or select from recent apps)
3. Tap **Accessibility service**
4. Toggle **Use accessibility service** ON
5. Select **Video Bot ADB Automation** from the dropdown
6. Enable both **Use it by default** and **Allow while device is locked**

### Step 4.2: Verify Permission Granted
```powershell
adb shell settings get secure accessible_by_uid video_bot_app_uid
```

## Part 5: Disconnecting Safely

### Important: Do Not Just Unplug the Cable!

Improper disconnection can cause ADB session corruption or leave devices in an unstable state.

### Proper Disconnection Procedure

**Method 1: Using Video Bot CLI (Recommended)**
```powershell
python cli/main.py stop    # Gracefully stops all running jobs
python cli/main.py disconnect --serial=A1B2C3D4E5F6
```

**Method 2: Manual ADB Disconnect**
```powershell
adb kill-server
adb start-server
# Reconnect as needed
```

### Reconnecting After Disconnection
```powershell
.\venv\Scripts\python.exe cli/main.py status
# Device should reconnect automatically or use:
.\venv\Scripts\python.exe cli/main.py connect --serial=A1B2C3D4E5F6
```

## Part 6: Troubleshooting Common Issues

### Issue: "device not listed" when connecting via USB
**Possible causes:**
- USB cable doesn't support data transfer (charging only)
- Wrong USB mode selected on Pixel
- ADB server needs restart

**Solutions:**
```powershell
# Try different cable if available
adb kill-server && adb start-server  # Restart ADB server
adb devices -l  # Show device details
```

### Issue: "Permission denied" during automation
**Cause:** Accessibility services not enabled or disabled temporarily

**Solution:** Re-enable in Settings → Apps → Video Bot → Accessibility service

### Issue: Device disconnects randomly
**Possible causes:**
- USB cable quality issue
- Windows power management turning off USB ports
- Battery running low on device

**Solutions:**
```powershell
# Disable USB selective suspend in Windows Power Options
# Use higher-quality data-capable USB cable
# Keep device battery above 20% during testing
```

### Issue: "USB debugging not allowed" error on connect
**Solution:** 
1. Unplug USB cable
2. On Pixel: Settings → About phone → tap Build number once (refreshes ADB state)
3. Reconnect cable
4. Accept prompt again

## Part 7: Security Considerations

### What USB Debugging Allows
- Reading installed apps and their data
- Accessing device storage
- Running shell commands with root-like privileges
- Intercepting network traffic over the connection

### Best Practices
1. Only trust computers you control when USB debugging is enabled
2. Disable USB debugging when not actively testing (Settings → Developer options)
3. Use strong lock screen PIN/pattern on Pixel device
4. Keep Android OS updated for security patches
5. Review app permissions regularly in Settings → Apps

### Revoke Accessibility Permissions When Done
1. Go to Settings → Apps → Video Bot
2. Tap **Accessibility service**
3. Disable the toggle
4. Clear app data if needed (Settings → Apps → Video Bot → Storage)

## Part 8: Testing Your Setup

Run these verification commands to confirm everything is working:

```powershell
# 1. Check ADB can see device
adb devices -l

# 2. Take a screenshot on device
adb shell screencap -p /sdcard/screen.png
adb pull /sdcard/screen%

# 3. List installed apps
adb shell pm list packages | findstr com.google

# 4. Check Android version and battery
adb shell dumpsys battery

# 5. Run a simple touch test (tap screen center)
python cli/main.py run "https://www.example.com" --dry-run
```

## Quick Reference Commands

```powershell
# List all connected devices
python cli/main.py status

# Connect specific device by serial
python cli.main.py connect --serial=YOUR_SERIAL_HERE

# Disconnect device  
python cli/main.py disconnect --serial=YOUR_SERIAL_HERE

# Emergency stop all operations
python cli/main.py stop

# Run a test command (dry-run by default)
python cli/main.py run "https://www.youtube.com/watch?v=dQw4w9WgXcQ" --dry-run
```

## Appendix: Recommended Pixel Models for Testing

All recent Pixel models support ADB automation:

| Model | Android Version | Developer Mode | Notes |
|-------|-----------------|----------------|-------|
| Pixel 7 Pro | 14 (upgradable) | ✓ Built-in | Excellent, recommended |
| Pixel 7 | 14 (upgradable) | ✓ Built-in | Good value |
| Pixel 6/6 Pro | 13 → 14 | ✓ Built-in | Still supported |
| Pixel 5 | 12 → 13 | ✓ Built-in | Older but works |
| Pixel Fold | 14 | ✓ Built-in | Largest screen option |

**Note:** Developer mode cannot be enabled on non-Pixel devices from manufacturer settings (requires ADB root access).

## Getting Help

If you encounter issues:

1. Check the [Troubleshooting Guide](TROUBLESHOOTING_GUIDE.md) first
2. Review logs in `devices/` folder for error messages
3. Test with simple commands before complex operations
4. Consult [COMPREHENSIVE_USAGE_GUIDE.md](docs/COMPREHENSIVE_USAGE_GUIDE.md) for more examples

---

**Next Step**: After pairing, read [`CONFIGURATION_REFERENCE.md`](CONFIGURATION_REFERENCE.md) to set up environment variables and start testing YouTube video extraction!
