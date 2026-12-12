"""YouTube read-only navigation adapter."""
from __future__ import annotations

import re
from typing import Any

from .base import SiteAdapter, SiteBlockedError

_VIDEO_RE = re.compile(r"(?:youtube\.com/watch\?(?:[^#\s]*&)?v=|youtu\.be/)[\w-]{6,}", re.I)


class YouTubeAdapter(SiteAdapter):
    """Detect public YouTube video pages and fail closed on access barriers."""

    CONSENT_SELECTORS = (
        "button:has-text('Accept all')",
        "button:has-text('I agree')",
        "button:has-text('Reject all')",
        "ytd-consent-bump-v2-lightbox button",
    )

    def is_video_page(self) -> bool:
        return bool(_VIDEO_RE.search(str(getattr(self.page, "url", ""))))

    def detect_blocks(self) -> list[str]:
        text = self._page_text()
        blocks: list[str] = []
        # Keep these patterns narrow enough that a normal public video page
        # containing a generic "Sign in" link is not treated as blocked.
        captcha = (
            "captcha", "i'm not a robot", "im not a robot",
            "confirm you're not a bot", "confirm you are not a bot",
        )
        login = (
            "sign in to confirm", "sign in to verify", "log in to continue",
            "login required", "authentication required", "age verification",
        )
        paywall = ("paywall", "subscribe to continue", "subscription required")
        forbidden = ("403 forbidden", "http 403", "access denied", "forbidden")
        if any(item in text for item in captcha):
            blocks.append("captcha")
        if any(item in text for item in login):
            blocks.append("login")
        if any(item in text for item in paywall):
            blocks.append("paywall")
        if any(item in text for item in forbidden) or "/sorry/" in text:
            blocks.append("403")
        return blocks

    def can_interact_safely(self) -> bool:
        return self.is_video_page() and not self.detect_blocks()

    def dismiss_consent_dialog(self) -> bool:
        """Dismiss a visible consent dialog; never dismiss a safety block."""
        if self.detect_blocks():
            return False
        for selector in self.CONSENT_SELECTORS:
            try:
                locator = self.page.locator(selector)
                if locator.count() and locator.first().is_visible():
                    locator.first().click()
                    return True
            except Exception:
                continue
        return False

    def navigate_to_video(self, url: str) -> Any:
        # Inspect the current page first so an already-blocked page stops even
        # when a test or browser wrapper does not expose navigation methods.
        blocks = self.detect_blocks()
        if blocks:
            raise SiteBlockedError(blocks)
        self.page.goto(url, wait_until="domcontentloaded")
        self.dismiss_consent_dialog()
        blocks = self.detect_blocks()
        if blocks:
            raise SiteBlockedError(blocks)
        if not self.is_video_page():
            raise SiteBlockedError(["not_video_page"])
        return self.page
