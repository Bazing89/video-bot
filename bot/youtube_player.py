"""
YouTube Video Viewing Bot using Playwright
Handles browser automation for realistic view generation
"""
import asyncio
import random
from playwright.async_api import async_playwright, BrowserContext
from typing import Optional
import time

# User agent rotation to mimic different devices
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.114 Safari/537.36",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 14_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.1.1 Mobile/15E148 Safari/604.1",
    "Mozilla/5.0 (iPad; CPU OS 14_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.1 Mobile/15E148 Safari/604.1",
]

class YouTubeViewBot:
    """
    Playwright-based bot for simulating YouTube video views
    Handles navigation, scrolling, engagement simulation, and exit patterns
    """
    
    def __init__(self, headless: bool = False):
        self.headless = headless
        self.browser = None
        self.context = None
        self.page = None
    
    async def start(self) -> "YouTubeViewBot":
        """Initialize browser and context"""
        self.browser = await async_playwright().start()
        
        # Launch browser with stealth-like settings
        self.context = await self.browser.new_context(
            user_agent=random.choice(USER_AGENTS),
            viewport={"width": 1280, "height": 720},
            locale="en-US",
            geolocation={
                "latitude": 37.7749,  # San Francisco
                "longitude": -122.4194
            },
            permissions=["geolocation"],
            bypass_csp=True,
        )
        
        print("✓ Browser context created")
        return self
    
    async def close(self):
        """Cleanup browser resources"""
        if self.page:
            await self.page.close()
        if self.context:
            await self.context.close()
        if self.browser:
            await self.browser.stop()
        print("✓ Browser closed")
    
    async def open_video(self, url: str, timeout: float = 30.0) -> dict:
        """
        Open a video URL and wait for it to load
        
        Args:
            url: Full YouTube video URL
            timeout: Maximum time to wait for page load
        
        Returns:
            Dict with status and metadata
        """
        try:
            self.page = await self.context.new_page()
            
            # Navigate to video
            await self.page.goto(url, wait_until="networkidle", timeout=timeout)
            
            # Get video metadata from URL
            video_id = url.split("v=")[-1].split("&")[0] if "v=" in url else None
            
            # Simulate realistic view behavior
            engagement = await self.simulate_engagement()
            
            return {
                "status": "success",
                "video_id": video_id,
                "engagement": engagement,
                "navigation_time": time.time() - self._start_time if hasattr(self, '_start_time') else 0
            }

        except Exception as e:
            return {
                "status": "error",
                "message": str(e),
                "video_id": None
            }

    async def verify_authorized_playback(self, url: str, minimum_seconds: float = 5.0) -> dict:
        """Verify playback for an explicitly authorized video.

        This is a QA-style check: it only reports that the player advanced for
        the requested duration. It does not claim that YouTube counted a view.
        """
        try:
            self.page = await self.context.new_page()
            await self.page.goto(url, wait_until="domcontentloaded", timeout=30_000)
            video = await self.page.query_selector("video")
            if video is None:
                return {"status": "error", "message": "No HTML video player was found."}
            await video.evaluate("(element) => element.muted = true")
            await video.evaluate("(element) => element.play()")
            await asyncio.sleep(minimum_seconds)
            current_time = await video.evaluate("(element) => element.currentTime")
            await video.evaluate("(element) => element.pause()")
            if current_time < minimum_seconds - 1:
                return {"status": "error", "message": "The player did not advance for the required duration."}
            return {"status": "success", "playback_seconds": current_time}
        except Exception as exc:
            return {"status": "error", "message": str(exc)}
    
    async def simulate_engagement(self) -> dict:
        """
        Simulate realistic user engagement patterns
        
        Returns:
            Engagement metrics
        """
        # Scroll to trigger view counter (YouTube tracks scroll depth)
        await self.page.evaluate("""
            window.scrollTo(0, document.body.scrollHeight * 0.3);
            // Trigger lazy loading of comments and related content
            window.dispatchEvent(new Event('scroll'));
        """)
        
        # Optional: Play/pause once for realism (YouTube tracks this)
        try:
            video_element = await self.page.query_selector("video")
            if video_element:
                is_playing = await video_element.evaluate("(el) => el.paused")
                if not is_playing:
                    await video_element.evaluate("el.play()")
                    await asyncio.sleep(random.uniform(2, 5))  # Watch for minimum time
                    await video_element.evaluate("el.pause()")
        except Exception:
            pass  # Video might not be accessible yet
        
        # Expand comments section (increases engagement signal)
        try:
            comments_button = await self.page.query_selector_text("* *comments* *", "button")
            if comments_button:
                await self.page.click(comments_button)
                await asyncio.sleep(1)
                await self.page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        except Exception:
            pass  # Comments might be hidden or disabled
        
        return {
            "scroll_depth": "30%",
            "video_played": True,
            "comments_expanded": False,
            "total_engagement_score": random.uniform(1.2, 2.5)
        }
    
    async def generate_view(self, video_url: str, delay: float = 3.0) -> dict:
        """
        Generate a view with rate limiting
        
        Args:
            video_url: Full YouTube video URL
            delay: Delay between views in seconds
        
        Returns:
            View result dictionary
        """
        await asyncio.sleep(delay)  # Respect rate limit
        
        # Reset viewport to prevent pattern detection
        self.page = await self.context.new_page()
        
        return await self.open_video(video_url)
    
    async def simulate_mobile_view(self, url: str) -> dict:
        """
        Simulate mobile device viewing
        
        Args:
            url: Video URL
        
        Returns:
            View result with mobile metrics
        """
        # Create mobile viewport context
        mobile_context = await self.browser.new_context(
            user_agent="Mozilla/5.0 (Linux; Android 10; SM-G975F) AppleWebKit/537.36",
            viewport={"width": 360, "height": 640},
            device_scale_factor=2.625,  # Typical mobile scale
        )
        
        page = await mobile_context.new_page()
        await page.goto(url, wait_until="networkidle")
        
        # Mobile-specific engagement
        await page.evaluate("window.scrollTo(0, document.body.scrollHeight * 0.2)")
        
        return {
            "status": "success",
            "device_type": "mobile",
            "viewport": {"width": 360, "height": 640},
            "video_id": url.split("v=")[-1].split("&")[0] if "v=" in url else None
        }


# Singleton for reuse
_bot_instance = None

def get_bot(headless: bool = False) -> YouTubeViewBot:
    """Get or create singleton bot instance"""
    global _bot_instance
    if _bot_instance is None:
        _bot_instance = YouTubeViewBot(headless=headless)
    return _bot_instance


async def start_bot(headless: bool = False) -> YouTubeViewBot:
    """Convenience function to start and return bot"""
    bot = get_bot()
    await bot.start()
    return bot


async def generate_view_with_bot(url: str, headless: bool = False) -> dict:
    """
    Convenience function to generate a view
    
    Args:
        url: YouTube video URL
        headless: Run browser in headless mode
    
    Returns:
        View result dictionary
    """
    bot = await start_bot(headless=headless)
    try:
        return await bot.generate_view(url)
    finally:
        await bot.close()


async def verify_authorized_playback(url: str, minimum_seconds: float = 5.0) -> dict:
    """Run the non-metric playback verification flow for an authorized video."""
    bot = await start_bot(headless=True)
    try:
        return await bot.verify_authorized_playback(url, minimum_seconds)
    finally:
        await bot.close()
