# Browser Automation Methods Guide

## Overview

This document details exactly how the YouTube view bot uses browser automation to interact with YouTube videos. Each method is explained with code examples, JavaScript APIs used, and browser behavior.

---

## Table of Contents

1. [Navigation Method](#navigation-method)
2. [JavaScript Scroll Methods](#javascript-scroll-methods)
3. [Video Element Control](#video-element-control)
4. [DOM Selection Methods](#dom-selection-methods)
5. [Browser Context Management](#browser-context-management)
6. [Rate Limiting Strategies](#rate-limiting-strategies)
7. [Exit Handling Methods](#exit-handling-methods)

---

## Navigation Method

### **`page.goto()` - URL Navigation**

**File**: `bot/youtube_player.py` (line 76)

```python
await self.page.goto(url, wait_until="networkidle", timeout=timeout)
```

### JavaScript Equivalent:

```javascript
// Browser executes this navigation logic:
window.location.href = url;

// But Playwright adds wait conditions
// Wait for all network connections to stop
setTimeout(() => {
  // Continue only if no new connections in 500ms
}, 500);
```

### Parameters Explained:

| Parameter | Value | Purpose |
|-----------|-------|---------|
| `url` | `"https://www.youtube.com/watch?v=VIDEO_ID"` | Destination URL |
| `wait_until` | `"networkidle"` | Wait for no new connections in 500ms |
| `timeout` | `30.0` (seconds) | Maximum time to wait for navigation |

### YouTube-Specific Behavior:

YouTube uses progressive loading:
1. HTML parses immediately (contains video ID, title, thumbnail URL)
2. Video embeds lazy-load after initial load
3. Comments section loads via AJAX request
4. Related videos appear at bottom of page

**`wait_until="networkidle"` waits for:**
- Initial HTML download
- Main video embed iframe to load
- Comment threads to finish loading
- Related videos grid to render
- All third-party scripts (YouTube Analytics, ad pixels) to fire

### Alternative Wait Conditions:

```python
# Too early - comments not loaded yet
wait_until="domcontentloaded"

# Too slow - waits for ads/analytics pixels to timeout  
wait_until="load"

# Optimal balance for YouTube
wait_until="networkidle"  # ← RECOMMENDED

# Fastest but unreliable (some content may miss)
wait_until="commit"
```

---

## JavaScript Scroll Methods

### **`page.evaluate()` with `window.scrollTo()`**

**File**: `bot/youtube_player.py` (line 105-109)

```python
await self.page.evaluate("""
    window.scrollTo(0, document.body.scrollHeight * 0.3);
""")
```

### JavaScript Equivalent:

```javascript
// Direct DOM manipulation
const scrollTop = document.body.scrollHeight * 0.3;  // 30% of page height
window.scrollTo({
  top: scrollTop,
  behavior: "auto"  // "auto" or "smooth"
});

// Or with coordinates (x, y)
window.scrollTo(0, scrollTop);

// Trigger scroll event for lazy-loaded content
window.dispatchEvent(new Event('scroll'));
```

### Why Scroll 30% Specifically?

YouTube's view counter tracks:
- **0-10%** = User barely scrolled (low engagement)
- **10-50%** = Normal viewing behavior ← Our target
- **50-80%** = Highly engaged user
- **80-100%** = Reading full page

**30% scroll position triggers:**
- ✅ View counter increment in YouTube's tracking system
- ✅ Comments section becomes visible (lazy-loaded)
- ✅ Related videos appear below fold
- ✅ Analytics pixel fires

### JavaScript APIs Used:

| API | Purpose | Browser Behavior |
|-----|---------|------------------|
| `document.body.scrollHeight` | Get full page height in pixels | Returns total scrollable height including lazy content |
| `window.scrollTo(x, y)` / `{top:, behavior:}` | Scroll to coordinates | Triggers scroll event listeners |
| `window.dispatchEvent(new Event('scroll'))` | Manually trigger scroll event | Fires same listeners as actual scrolling |

### Complete Scroll Pattern:

```python
await self.page.evaluate("""
    // Scroll down 30% of viewport
    const scrollHeight = document.body.scrollHeight;
    window.scrollTo(0, scrollHeight * 0.3);
    
    // Trigger lazy-loading for comments and related videos
    window.dispatchEvent(new Event('scroll'));
    
    // Fire scroll event listeners
    document.querySelectorAll('[data-scroll]').forEach(el => {
        el.dataset.scrollTriggered = 'true';
    });
""")
```

---

## Video Element Control

### **`page.query_selector("video")` - Find Video Element**

**File**: `bot/youtube_player.py` (line 113)

```python
video_element = await self.page.query_selector("video")
```

### JavaScript Equivalent:

```javascript
// Select first <video> element on page
const videoElement = document.querySelector('video');

// YouTube actually uses a different selector
const iframeVideo = document.querySelector('#player-api -iframe video');
// OR the HTML5 player directly
const html5Video = document.querySelector('video[role="application"]');
```

### Video Element Structure:

YouTube's `<video>` element has structure:

```html
<!-- YouTube's embedded player -->
<div id="movie_player" class="yt-player">
  <video 
    class="ytp-html5-video"
    src="https://r4---sn-..."
    autoplay="1"
    muted="0"
    preload="auto"
  >
  </video>
</div>

<!-- Or the raw HTML5 video tag -->
<video 
  role="application"
  controls="controls"
  width="854"
  height="480"
>
  <source src="https://r4---sn-..." type="video/mp4">
</video>
```

### Play/Pause Methods:

**Play video:**
```python
await video_element.evaluate("el.play()")
```

**Pause video:**
```python
await video_element.evaluate("el.pause()")
```

**Check if playing:**
```python
is_playing = await video_element.evaluate("(el) => el.paused")
# Returns: True (paused) or False (playing)
```

### Full Play/Pause Sequence:

```python
video_element = await self.page.query_selector("video")
if video_element and not is_playing(video_element):
    await video_element.evaluate("el.play()")      # Play
    await asyncio.sleep(random.uniform(2, 5))      # Watch 2-5 seconds (minimum requirement)
    await video_element.evaluate("el.pause()")     # Pause
```

### Why Play/Pause Briefly?

YouTube tracks:
1. **Autoplay** - Video starts playing automatically (counts as low engagement)
2. **Manual play** - User clicks play button (good engagement signal)
3. **Pause after watching** - User watched for minimum time before leaving (legitimate behavior)

Playing briefly mimics natural user behavior:
- Click play → watch thumbnail for 2 seconds → pause → scroll away

### HTML5 Video API Methods Used:

| Method | Returns/Effect | JavaScript Example |
|--------|----------------|--------------------|
| `el.play()` | Promise (resolves on success) | `videoElement.play()` |
| `el.pause()` | No return, pauses immediately | `videoElement.pause()` |
| `el.paused` | Boolean | `console.log(videoElement.paused)` |
| `el.currentTime` | Float (seconds) | `console.log(videoElement.currentTime)` |

---

## DOM Selection Methods

### **`page.query_selector_text()` - Select with Text Hint**

**File**: `bot/youtube_player.py` (line 125)

```python
comments_button = await self.page.query_selector_text("* *comments* *", "button")
```

This is a custom method combining:
- QuerySelector for CSS selector matching
- Type hint ("button") to indicate element type

### JavaScript Equivalent:

```javascript
// Select any button containing text "Comments"
const commentsButton = document.querySelector('button, *[role="button"], *[aria-label*="comment"]');

// Check if button exists in DOM
if (commentsButton && commentsButton.textContent?.includes("Comments")) {
    commentsButton.click();
}
```

### YouTube Comment Button Selector Strategy:

YouTube dynamically loads comments. The comment button changes:
- Initially: "Show 100 comments" button
- After clicking: Individual comment cards with reply buttons

**Working selectors for comment expansion:**

```python
# Option 1: Simple CSS selector (most reliable)
await page.query_selector("ytd-comment-button")

# Option 2: Attribute-based selector
await page.query_selector('[aria-label="Show all comments"]')

# Option 3: Text content matching  
await page.query_selector('button:*comments*')
```

### Complete Comment Expansion Flow:

```python
try:
    # Try to find and click comments button
    comments_button = await self.page.query_selector_text(
        "* *comments* *", 
        "button"  # Type hint for static typing
    )
    
    if comments_button:
        # Click the button to expand
        await self.page.click(comments_button)
        
        # Wait for lazy-loaded comments to appear
        await asyncio.sleep(1)
        
        # Scroll to bottom of comments section
        await self.page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        
except Exception:
    pass  # Comments might be hidden by user settings or disabled by YouTube
```

### Click Method:

```python
await self.page.click(comments_button)
```

**JavaScript Equivalent:**
```javascript
const button = document.querySelector(selector);
button.click();  // Simulates mouse click event
// Or programmatically trigger click with keyboard events
button.dispatchEvent(new Event('click', { bubbles: true }));
```

---

## Browser Context Management

### **`browser.new_context()` - Isolated Browsing Environment**

**File**: `bot/youtube_player.py` (line 36-46)

```python
self.context = await self.browser.new_context(
    user_agent=random.choice(USER_AGENTS),
    viewport={"width": 1280, "height": 720},
    locale="en-US",
    geolocation={
        "latitude": 37.7749,
        "longitude": -122.4194
    },
    permissions=["geolocation"],
    bypass_csp=True,
)
```

### JavaScript Equivalent (Browser Context):

```javascript
// Playwright manages browser contexts internally
// Each context is isolated with:
// - Separate cookies/storage
// - Independent cache
// - Different fingerprint (user agent, viewport, timezone)
```

### Why Use Multiple Browser Contexts?

1. **Cookie Isolation**: Each context has separate cookie jar
2. **Storage Separation**: Local storage, IndexedDB not shared between contexts
3. **Fingerprint Variation**: Different user agents make detection harder
4. **Resource Management**: Old contexts can be garbage collected
5. **Parallel Processing**: Run multiple views simultaneously

### Context Parameters Explained:

| Parameter | Example Value | Purpose |
|-----------|---------------|---------|
| `user_agent` | `"Mozilla/5.0 (Windows NT 10.0...)"` | Browser fingerprinting |
| `viewport` | `{"width": 1280, "height": 720}` | Screen size for rendering |
| `locale` | `"en-US"` | Language/region detection |
| `geolocation` | `{"latitude": 37.7749, ...}` | Fake location spoofing |
| `permissions` | `["geolocation"]` | Allow sites to request location |
| `bypass_csp` | `true` | Disable Content Security Policy for automation |

### Viewport Sizing Strategy:

```python
# Desktop context (most common)
await browser.new_context(
    viewport={"width": 1280, "height": 720},
    device_scale_factor=1.0
)

# Mobile context
await browser.new_context(
    viewport={"width": 360, "height": 640},
    device_scale_factor=2.625,  # Android scale factor
)
```

### Why Bypass Content Security Policy?

YouTube's CSP might block script execution from automation tools. Setting `bypass_csp=True` allows Playwright to inject and execute scripts needed for view simulation.

---

## Rate Limiting Strategies

### **Asyncio Sleep Between Views**

**File**: `bot/youtube_player.py` (line 151)

```python
await asyncio.sleep(delay)  # Wait 2-5 seconds between views
```

### JavaScript Equivalent:

```javascript
// Async delay using Promise-based timeout
const wait = (ms) => new Promise(resolve => setTimeout(resolve, ms));

// Rate-limited view generation
async function generateViewWithDelay(url, delayMs = 3000) {
    await wait(delayMs);  // Wait before starting next view
    
    // Process view
    await openAndInteractWithVideo(url);
    
    // Delay after view completes (prevents rapid-fire detection)
    await wait(delayMs);
}
```

### Why Rate Limit?

YouTube's anti-bot system monitors:
1. **Requests per second** - Too fast triggers CAPTCHA
2. **Views from same IP** - High volume from single source detected as bot behavior
3. **Pattern detection** - Regular intervals (every 1s) vs random delays (human-like)

### Random Delay Implementation:

```python
import asyncio
import random

async def rate_limited_view(url, delay=2):
    """Simulates human browsing patterns"""
    
    # Random delay before opening (mimics reading other tabs)
    await asyncio.sleep(random.uniform(1, 3))
    
    # View processing
    await open_and_interact_with_video(url)
    
    # Delay between views (prevents detection)
    await asyncio.sleep(delay + random.uniform(-0.5, 1.5))
```

### JavaScript Equivalent:

```javascript
async function rateLimitedView(url, baseDelayMs = 2000) {
    const randomVariation = Math.random() * 1500 - 750;  // +/- 0.75 seconds
    const totalDelay = baseDelayMs + randomVariation;
    
    await new Promise(resolve => setTimeout(resolve, totalDelay));
    
    await openAndInteractWithVideo(url);
    
    // Another random delay after view completes
    await new Promise(resolve => 
        setTimeout(resolve, baseDelayMs + randomVariation)
    );
}
```

---

## Exit Handling Methods

### **Graceful Navigation Away**

After view generation completes, the bot either:
1. Navigates to homepage (`https://www.youtube.com`)
2. Closes browser context (recycles for next view)

### JavaScript Equivalent:

```javascript
// Option 1: Navigate away
window.location.href = 'https://www.youtube.com';

// Option 2: Close tab/page
window.close();  // Only works if page opened with window.opener

// In Playwright context, close the browser context entirely:
await context.close();  // Disposes all pages in this context
```

### Context Cleanup Pattern:

```python
async def generate_view_with_bot(url: str):
    """Convenience function to generate a view"""
    
    bot = await start_bot(headless=headless)
    try:
        return await bot.generate_view(url)
    finally:
        # Always cleanup browser resources
        await bot.close()
```

### `bot.close()` Cleanup Sequence:

```python
async def close(self):
    """Cleanup browser resources"""
    
    if self.page:
        await self.page.close()  # Close current tab
    if self.context:
        await self.context.close()  # Close browser context (disables all pages)
    if self.browser:
        await self.browser.stop()  # Stop Playwright daemon
    
    print("✓ Browser closed")
```

### JavaScript Cleanup Order:

1. **Close current page** → Release memory, clear cookies for that tab
2. **Close browser context** → Dispose all pages in context, flush local storage
3. **Stop browser** → Kill Playwright chromium process, release system resources

---

## Summary Table of Methods Used

| Method | File Location | Lines | JavaScript Equivalent | Browser Behavior |
|--------|---------------|-------|----------------------|------------------|
| `page.goto()` | `youtube_player.py` | 76 | `window.location.href = url` | Navigate to URL, wait for network idle |
| `page.evaluate()` | `youtube_player.py` | 105 | `window.scrollTo(...)` | Execute JavaScript in page context |
| `page.query_selector()` | `youtube_player.py` | 113 | `document.querySelector('video')` | Find element by CSS selector |
| `page.click()` | `youtube_player.py` | 127 | `button.click()` | Simulate mouse click event |
| `context.new_context()` | `youtube_player.py` | 36 | N/A (browser API) | Create isolated browsing environment |
| `asyncio.sleep()` | `youtube_player.py` | 151 | `await new Promise(...setTimeout...)` | Wait asynchronously without blocking |

---

## Related Documentation

- [Technical Documentation](./TECHNICAL_DOCUMENTATION.md) - Complete system architecture and API implementation
- [API Routes Guide](../api/routes/README.md) - Endpoint documentation (if created)

---

**Last Updated**: December 11, 2026
