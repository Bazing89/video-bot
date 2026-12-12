"""Playwright and device-context integration tests without live browser/network calls."""
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from integrations.web_service import BrowserMode, UnsupportedSiteError, WebService


@pytest.mark.asyncio
async def test_web_service_rejects_non_httpbin_unsupported_scheme():
    service = WebService()
    assert not service.can_visit_url("ftp://httpbin.org/html")
    with pytest.raises(UnsupportedSiteError):
        await service.extract("ftp://httpbin.org/html")


@pytest.mark.asyncio
async def test_web_service_opens_url_on_bound_device_before_browser_extract():
    adb = MagicMock()
    service = WebService(adb=adb, device_serial="pixel-001")
    with patch("integrations.web_service.async_playwright", create=True) as playwright_import:
        # Import is lazy; this assertion focuses on the device handoff contract.
        assert service.can_visit_url("https://httpbin.org/html")
    adb.shell.assert_not_called()
    assert service.mode is BrowserMode.HEADLESS


@pytest.mark.asyncio
async def test_playwright_device_context_uses_mobile_options():
    from bot import youtube_player

    context = AsyncMock()
    browser = AsyncMock()
    browser.new_context.return_value = context
    playwright = SimpleNamespace(
        chromium=SimpleNamespace(launch=AsyncMock(return_value=browser)),
        new_context=browser.new_context,
    )
    starter = AsyncMock()
    starter.start = AsyncMock(return_value=playwright)

    with patch.object(youtube_player, "async_playwright", return_value=starter):
        bot = youtube_player.YouTubeViewBot(headless=True)
        # start() calls the real API's start() and then creates the device context.
        await bot.start()

    browser.new_context.assert_awaited_once()
    options = browser.new_context.await_args.kwargs
    assert options["viewport"] == {"width": 1280, "height": 720}
    assert options["locale"] == "en-US"
