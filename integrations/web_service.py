"""Playwright-backed web service with adapter and ADB integration.

Adapters are deliberately small: they decide whether a URL is supported and
how page metadata/content should be interpreted. The service owns browser
lifecycle and translates common block/unsupported failures into stable errors.
"""
from __future__ import annotations

import inspect
import re
from dataclasses import dataclass
from enum import Enum
from typing import Any, Protocol
from urllib.parse import urlparse


class WebServiceError(RuntimeError):
    """Base error for web extraction failures."""


class BlockedSiteError(WebServiceError):
    """The site refused automation or presented a bot/challenge page."""


class UnsupportedSiteError(WebServiceError):
    """No adapter can handle the requested URL."""


class BrowserMode(str, Enum):
    HEADLESS = "headless"
    VISIBLE = "visible"


@dataclass(frozen=True, slots=True)
class ExtractionResult:
    url: str
    title: str
    metadata: dict[str, Any]
    content: str
    summary: str


class WebAdapter(Protocol):
    def can_visit_url(self, url: str) -> bool: ...
    def extract_metadata(self, page: Any) -> dict[str, Any]: ...
    def summarize_content(self, content: str) -> str: ...


class GenericWebAdapter:
    """Safe default adapter for ordinary HTTP(S) pages."""

    def can_visit_url(self, url: str) -> bool:
        parsed = urlparse(url)
        return parsed.scheme in {"http", "https"} and bool(parsed.netloc)

    def extract_metadata(self, page: Any) -> dict[str, Any]:
        return {
            "title": getattr(page, "title", ""),
            "url": getattr(page, "url", ""),
        }

    def summarize_content(self, content: str) -> str:
        # Keep this deterministic and dependency-free; callers can replace it
        # with an LLM-backed adapter without changing WebService.
        words = re.findall(r"\S+", content)
        return " ".join(words[:80]) + (" …" if len(words) > 80 else "")


class WebService:
    """Run Playwright extraction, optionally opening the URL through ADB.

    ``playwright`` is imported lazily so ADB-only deployments and unit tests do
    not need browser binaries installed just to import the package.
    """

    def __init__(
        self,
        adapter: WebAdapter | None = None,
        *,
        mode: BrowserMode | str = BrowserMode.HEADLESS,
        adb: Any | None = None,
        device_serial: str | None = None,
        timeout_ms: int = 30_000,
    ) -> None:
        self.adapter = adapter or GenericWebAdapter()
        self.mode = BrowserMode(mode)
        self.adb = adb
        self.device_serial = device_serial
        self.timeout_ms = timeout_ms

    def can_visit_url(self, url: str) -> bool:
        return bool(self.adapter.can_visit_url(url))

    async def extract_metadata(self, page: Any) -> dict[str, Any]:
        value = self.adapter.extract_metadata(page)
        return await value if inspect.isawaitable(value) else value

    async def summarize_content(self, content: str) -> str:
        value = self.adapter.summarize_content(content)
        return await value if inspect.isawaitable(value) else value

    async def extract(self, url: str) -> ExtractionResult:
        if not self.can_visit_url(url):
            raise UnsupportedSiteError(f"No adapter supports URL: {url}")
        if self.adb is not None and self.device_serial:
            # This keeps the device controller in the loop for visible/mobile
            # flows without constructing shell strings or bypassing ADBManager.
            try:
                self.adb.shell(self.device_serial, "am", "start", "-a", "android.intent.action.VIEW", "-d", url)
            except Exception as exc:  # device launch is best effort
                raise WebServiceError(f"Unable to open URL on device: {exc}") from exc

        try:
            from playwright.async_api import async_playwright
        except ImportError as exc:
            raise WebServiceError("Playwright is required for web extraction") from exc

        try:
            async with async_playwright() as playwright:
                browser = await playwright.chromium.launch(headless=self.mode is BrowserMode.HEADLESS)
                try:
                    page = await browser.new_page()
                    await page.goto(url, wait_until="domcontentloaded", timeout=self.timeout_ms)
                    title = await page.title()
                    content = await page.locator("body").inner_text(timeout=self.timeout_ms)
                    if self._looks_blocked(title, content):
                        raise BlockedSiteError(f"Site blocked automated access: {url}")
                    metadata = await self.extract_metadata(page)
                    summary = await self.summarize_content(content)
                    return ExtractionResult(url, title, metadata, content, summary)
                finally:
                    await browser.close()
        except BlockedSiteError:
            raise
        except Exception as exc:
            if self._looks_blocked(str(exc), ""):
                raise BlockedSiteError(f"Site blocked automated access: {url}") from exc
            raise WebServiceError(f"Extraction failed for {url}: {exc}") from exc

    @staticmethod
    def _looks_blocked(title: str, content: str) -> bool:
        text = f"{title} {content}".lower()
        markers = ("captcha", "verify you are human", "access denied", "robot check", "cloudflare")
        return any(marker in text for marker in markers)


__all__ = [
    "BlockedSiteError", "BrowserMode", "ExtractionResult", "GenericWebAdapter",
    "UnsupportedSiteError", "WebService", "WebServiceError",
]
