"""Small Playwright service boundary with device-context support."""
from typing import Any
import logging

from .block_detection import BlockDetector


logger = logging.getLogger(__name__)


class WebService:
    def __init__(self, playwright: Any, *, block_detector: BlockDetector | None = None):
        self.playwright = playwright
        self.block_detector = block_detector or BlockDetector()
        self.browser = None
        self.context = None

    async def start(self, *, device: dict[str, Any] | None = None):
        self.browser = await self.playwright.chromium.launch(headless=True)
        options = dict(device or {})
        self.context = await self.browser.new_context(**options)
        return self

    async def fetch(self, url: str) -> dict:
        page = await self.context.new_page()
        response = await page.goto(url, wait_until="domcontentloaded")
        status = response.status if response else 200
        body = await page.text_content("body") or ""
        title = await page.title()
        inspection = self.block_detector.inspect(status_code=status, url=page.url, title=title, body=body)
        if inspection:
            logger.warning("navigation stopped: reason=%s recommended_action=%s", inspection.reason.value, inspection.recommended_action)
            await self.stop()
            return {
                "status": "blocked",
                "reason": inspection.reason.value,
                "message": inspection.message,
                "recommended_action": inspection.recommended_action,
                "emergency_stop": True,
            }
        return {"status": "ok", "url": page.url, "title": title}

    async def stop(self):
        if self.context:
            await self.context.close()
        if self.browser:
            await self.browser.close()
        self.context = None
        self.browser = None
