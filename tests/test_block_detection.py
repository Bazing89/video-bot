"""CAPTCHA, login, paywall, and emergency-stop detection tests."""
import httpx
import pytest

from web_adapters.block_detection import BlockDetected, BlockDetector, BlockReason


HTTPBIN = "https://httpbin.org"


def response(path: str, *, status: int = 200, body: str = "") -> httpx.Response:
    return httpx.Response(status, request=httpx.Request("GET", HTTPBIN + path), text=body)


@pytest.mark.parametrize(
    ("path", "body", "expected"),
    [
        ("/html", "<title>Verify you are human</title><div class='recaptcha'></div>", BlockReason.CAPTCHA),
        ("/html", "Please sign in to continue", BlockReason.LOGIN),
        ("/html", "Subscribe to continue reading", BlockReason.PAYWALL),
    ],
)
def test_detects_block_page_types(path, body, expected):
    item = response(path, body=body)
    assert BlockDetector().detect(status_code=item.status_code, url=str(item.url), body=item.text) == expected


def test_httpbin_unauthorized_response_is_login_block():
    item = response("/status/401", status=401)
    assert BlockDetector().detect(status_code=item.status_code, url=str(item.url)) == BlockReason.LOGIN


def test_block_detection_raises_stop_signal():
    with pytest.raises(BlockDetected) as error:
        BlockDetector().ensure_allowed(status_code=403, url=f"{HTTPBIN}/status/403")
    assert error.value.reason is BlockReason.ACCESS_DENIED
    assert "emergency stop" in str(error.value)


def test_normal_httpbin_response_is_allowed():
    assert BlockDetector().detect(status_code=200, url=f"{HTTPBIN}/get", body="ordinary content") is None
