"""Adapter detection tests with mock responses shaped like httpbin pages."""
import httpx
import pytest

from web_adapters.base import SiteBlockedError
from web_adapters.youtube import YouTubeAdapter

HTTPBIN = "https://httpbin.org"


class FakePage:
    def __init__(self, url: str, body: str = ""):
        self.url = url
        self.body = body

    def content(self):
        return self.body

    def title(self):
        return "httpbin response"

    def goto(self, url, wait_until=None):
        return None


def test_youtube_adapter_detects_supported_video_response():
    adapter = YouTubeAdapter(FakePage("https://www.youtube.com/watch?v=abc123", "public video"))
    assert adapter.is_video_page()
    assert adapter.detect_blocks() == []
    assert adapter.can_interact_safely()


def test_youtube_adapter_rejects_unsupported_url_shape():
    adapter = YouTubeAdapter(FakePage("https://www.youtube.com/channel/abc123"))
    assert not adapter.is_video_page()
    assert not adapter.can_interact_safely()


def test_mocked_httpbin_block_response_is_detected_and_stops():
    response = httpx.Response(
        403,
        request=httpx.Request("GET", f"{HTTPBIN}/status/403"),
        text="403 Forbidden: CAPTCHA required",
    )
    page = FakePage("https://www.youtube.com/watch?v=abc123", response.text)
    adapter = YouTubeAdapter(page)
    assert "captcha" in adapter.detect_blocks()
    with pytest.raises(SiteBlockedError):
        adapter.navigate_to_video(page.url)
