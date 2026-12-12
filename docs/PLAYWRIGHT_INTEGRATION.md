# Playwright Integration for ADB Device Automation

## Scope

ADB controls the Android device; Playwright controls a supported browser context. They are separate channels. Playwright cannot automate arbitrary native Android screens through ADB alone. For Android Chrome, connect Playwright to Chrome's remote debugging endpoint through an ADB port forward. For a native app or a non-debuggable WebView, use the existing `DeviceContext`/`UIAutomation` layer or a supported test driver instead.

This guide documents a development and diagnostic setup. It does not authorize bypassing login, CAPTCHA, consent, age, regional, or anti-automation controls.

## Prerequisites

- Android SDK Platform Tools (`adb`) on `PATH`, or an explicit `ADB_PATH`.
- A user-authorized Pixel device with USB debugging enabled.
- Chrome installed on the device.
- Python dependencies from `requirements.txt`, including Playwright.
- A Playwright browser installation for any local desktop fallback: `python -m playwright install chromium`.

Verify the device before starting:

```bash
adb devices -l
adb -s DEVICE_SERIAL shell get-state
```

Only continue when the state is `device`. Do not attempt to automate `unauthorized`, `offline`, or `bootloader` devices.

## Current repository behavior

`integrations/web_service.py` currently launches Playwright's local Chromium and, when given an ADB manager plus device serial, launches the URL on the Android device with an argument-list ADB shell call. It does not yet attach Playwright to Android Chrome over CDP. The CDP flow below is the Phase 2 integration path for a real browser session on the device; do not describe the current local-browser path as Android browser automation.

## Android Chrome CDP flow

The exact Chrome debugging socket can vary by Android/Chrome version. Establish the forward using the socket exposed by the installed Chrome build, then verify the local endpoint before launching a job:

```bash
adb -s DEVICE_SERIAL forward tcp:9222 localabstract:chrome_devtools_remote
curl http://127.0.0.1:9222/json/version
```

The response should contain a `webSocketDebuggerUrl`. Use that endpoint with Playwright's CDP connection. If the endpoint is unavailable, stop and report setup failure; do not fall back to blind taps.

```python
from playwright.async_api import async_playwright

async def connect_android_chrome(serial: str):
    # The ADB forward must already exist and be owned by the caller.
    playwright = await async_playwright().start()
    browser = await playwright.chromium.connect_over_cdp("http://127.0.0.1:9222")
    contexts = browser.contexts
    context = contexts[0] if contexts else await browser.new_context()
    page = context.pages[0] if context.pages else await context.new_page()
    return playwright, browser, context, page

async def close_android_chrome(playwright, browser):
    # Closing the CDP client must not uninstall or reset Chrome.
    await browser.close()
    await playwright.stop()
```

For multiple devices, allocate a unique local port and forward per serial:

```bash
adb -s SERIAL_A forward tcp:9222 localabstract:chrome_devtools_remote
adb -s SERIAL_B forward tcp:9223 localabstract:chrome_devtools_remote
```

Never share a port between device jobs. The scheduler must enforce one browser session per device and release the forward in a `finally` block:

```python
try:
    await adb.run_forward(serial, local_port)
    playwright, browser, context, page = await connect_over_cdp(local_port)
    # Run the registered adapter only.
finally:
    if browser:
        await browser.close()
    await adb.remove_forward(serial, local_port)
```

## Interaction boundary

Use ADB/`DeviceContext` for:

- device discovery, health, battery, and connection state;
- screen wake/lock state and package launch;
- screenshots when Playwright is not attached;
- cleanup after a device disconnect.

Use Playwright for:

- page navigation in the already-authorized browser;
- DOM/accessibility observation;
- adapter-specific readiness and block detection;
- collecting allowed public data.

Do not mix raw coordinates into a web adapter, and do not use DOM scripts to alter platform state. A device disconnect, browser crash, navigation timeout, or block detector result must terminate the current attempt.

## Session hygiene

- Use a fresh browser context when the test requires isolation.
- Do not persist cookies or storage state unless the user has explicitly authorized it and the retention policy permits it.
- Keep `headless` irrelevant for CDP-connected Android Chrome; the device owns visibility.
- Set explicit navigation and action timeouts.
- Redact URLs that contain tokens or private query parameters before logging.
- Always close pages, browsers, Playwright, and ADB forwards in `finally` blocks.

## Troubleshooting

| Symptom | Check | Safe response |
|---|---|---|
| `adb devices` is empty | cable, USB debugging, authorization | stop and fix device setup |
| `unauthorized` | device approval prompt | ask the device owner to approve it |
| CDP endpoint returns 404 | Chrome version/socket/forward | inspect `/json/version`; do not guess a socket indefinitely |
| Playwright sees no pages | Chrome not running or no debuggable target | launch Chrome through authorized device tooling, then retry once |
| page times out | connectivity or site readiness | classify as timeout; close and record |
| challenge or CAPTCHA appears | detector evidence | stop; never automate the challenge |

## Testing

The repository's current tests use mocks and dry-run ADB behavior; they do not require a physical device. Keep CDP integration tests opt-in, for example:

```bash
pytest tests/ -q
# Manual/integration lane only when a device is explicitly connected:
pytest tests/integration -m android
```

A passing local test suite proves adapter and cleanup behavior, not that a live site permits automation. Live runs must remain low-volume, authorized, and compliant with the site's terms.
