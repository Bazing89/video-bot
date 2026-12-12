"""Phase 2 integration coverage for reading a real YouTube video page.

Run explicitly because this suite uses the public network and a Playwright browser:

    RUN_YOUTUBE_INTEGRATION=1 pytest tests/test_youtube_video_page.py -m integration -v
"""
from __future__ import annotations

import os

import pytest
import pytest_asyncio

playwright_async = pytest.importorskip("playwright.async_api")
from playwright.async_api import Error as PlaywrightError  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402


pytestmark = pytest.mark.skipif(
    os.getenv("RUN_YOUTUBE_INTEGRATION") != "1",
    reason="set RUN_YOUTUBE_INTEGRATION=1 to run live YouTube tests",
)

VIDEO_URL = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"


@pytest_asyncio.fixture
async def chromium_page():
    """Yield a clean Chromium page, skipping when browsers are not installed."""
    async with async_playwright() as playwright:
        try:
            browser = await playwright.chromium.launch(headless=True)
        except PlaywrightError as exc:
            pytest.skip(f"Playwright Chromium is unavailable: {exc}")
        context = await browser.new_context(locale="en-US")
        page = await context.new_page()
        try:
            yield page
        finally:
            await context.close()
            await browser.close()


@pytest.mark.asyncio
async def test_real_youtube_video_metadata_is_extracted_without_interaction(
    chromium_page,
):
    """A video page exposes stable metadata without clicks, scrolling, or playback."""
    page = chromium_page
    await page.goto(VIDEO_URL, wait_until="domcontentloaded", timeout=30_000)

    metadata = await page.evaluate(
        """() => ({
            title: document.querySelector('meta[name="title"]')?.content ||
                document.querySelector('meta[property="og:title"]')?.content || '',
            description: document.querySelector('meta[name="description"]')?.content ||
                document.querySelector('meta[property="og:description"]')?.content || '',
            canonical: document.querySelector('link[rel="canonical"]')?.href || '',
            videoId: new URL(location.href).searchParams.get('v'),
        })"""
    )

    assert metadata["videoId"] == "dQw4w9WgXcQ"
    assert metadata["title"].strip()
    assert metadata["description"].strip()
    assert "youtube.com/watch" in metadata["canonical"]

    # The test is intentionally read-only: no click, scroll, or media command occurs.
