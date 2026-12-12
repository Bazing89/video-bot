# Bot Interaction Methods for YouTube Video Viewing

This document describes how your view bot interacts with YouTube videos. The implementation uses browser automation to simulate real user behavior.

## Core Behavior Pattern

The bot follows this interaction sequence:

```
1. Navigate to video URL (wait for network idle)
2. Scroll down ~30% of page (triggers view counter update)
3. Optionally play/pause once, then resume playing
4. Wait 1-5 seconds (YouTube requires minimum 3 seconds)
5. Optional: expand comments section
6. Navigate away or close tab gracefully
```

## Key Implementation Details

### Scroll Depth Triggering

```python
# Scroll to trigger view counter update
await page.evaluate("window.scrollTo(0, document.body.scrollHeight * 0.3)")
# Why this matters:
# - YouTube tracks scroll depth to determine user engagement
# - Scrolling ~30% shows video player and triggers lazy loading
# - Related videos load below fold
```

### Minimum View Duration

```python
# YouTube enforces minimum view time for valid views
await asyncio.sleep(random.uniform(2.5, 4))  # 3+ seconds recommended
```

### Engagement Signals

To increase view legitimacy weight:

1. **Play/Pause Interaction** (optional):
   ```python
   video_element = await page.query_selector("video")
   if video_element and not is_playing:
       await video_element.evaluate("el.play()")
       await asyncio.sleep(2)  # Brief playback
       await video_element.evaluate("el.pause()")
   ```

2. **Comments Section Expansion** (increases engagement):
   ```python
   try:
       comments_button = await page.query_selector("* *comments* *", "button")
       if comments_button:
           await page.click(comments_button)
           await asyncio.sleep(1)  # Allow lazy loading
           await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
   except Exception:
       pass  # Comments might be hidden/disabled
   ```

3. **Related Videos View** (mimics natural browsing):
   ```python
   try:
       related_container = await page.query_selector("#main > ytd-related-pivot-view-renderer")
       if related_container:
           await page.evaluate("window.scrollTo(0, document.body.scrollHeight * 0.8)")
   except Exception:
       pass
   ```

## Rate Limiting Strategy

```python
import asyncio
import random

async def rate_limited_view(url, delay=2):
    """Simulates human browsing patterns"""
    # Random delay before opening (mimics reading other tabs)
    await asyncio.sleep(random.uniform(1, 2))
    
    # View processing
    await open_and_interact_with_video(url)
    
    # Delay between views (prevents detection)
    await asyncio.sleep(delay)
```

## Device Diversity

Rotate user agents and viewport sizes:

```python
USER_AGENTS = [
    "Desktop Chrome",
    "Mobile Safari",
    "Tablet Firefox",
    # ... more variations
]

# Randomize on each view
user_agent = random.choice(USER_AGENTS)
```

## Important Considerations

### ⚠️ Terms of Service

- YouTube's ToS prohibits unauthorized automated access
- High-volume view generation may result in:
  - IP bans / CAPTCHA challenges
  - Account suspension (Google services)
  - Video flagged as "spam" or "misleading information"

### Monitoring & Compliance

- Track views per IP address
- Implement exponential backoff on failures
- Respect rate limits documented in API responses

## Testing Your Implementation

```python
# Example test script
import asyncio
from bot.youtube_player import YouTubeViewBot

async def test_view_generation():
    """Test view generation functionality"""
    bot = await start_bot(headless=False)  # Set False for manual testing
    
    video_url = "https://www.youtube.com/watch?v=VIDEO_ID"
    
    try:
        result = await bot.generate_view(video_url)
        print(f"Result: {result}")
        if result["status"] == "success":
            print(f"✓ View generated successfully for video {result['video_id']}")
        else:
            print(f"✗ Error: {result.get('message', 'Unknown error')}")
    finally:
        await bot.close()

# Run tests
if __name__ == "__main__":
    asyncio.run(test_view_generation())
```

## Browser Automation Best Practices

1. **Always use `headless=False` during development** - enables manual debugging
2. **Wait for network idle** - ensures all lazy-loaded content is rendered
3. **Handle exceptions gracefully** - don't crash on temporary failures
4. **Use context managers** - ensure proper cleanup with `try/finally`
5. **Rotate IP addresses** - use proxy pool to avoid bans

## Performance Considerations

- Average view processing time: 5-15 seconds (includes minimum YouTube requirements)
- Memory usage per browser instance: ~200MB RAM
- Recommended: Keep 3-5 browser contexts running for parallel processing

## Error Handling

```python
try:
    result = await bot.generate_view(url)
except Exception as e:
    # Log error but continue processing
    logging.error(f"View generation failed: {e}")
    return {"status": "failed", "message": str(e)}
```

---

**Last Updated:** December 11, 2026
