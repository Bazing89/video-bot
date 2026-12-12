# Web Adapters Guide

## Purpose

Phase 2 introduces a small adapter boundary between orchestration and site-specific browser behavior. An adapter owns URL recognition, page navigation, observable page state, and safe stop conditions. The scheduler and device layers must not contain selectors or site-specific assumptions.

The adapter is a **verification and navigation component**, not a mechanism for manufacturing engagement or bypassing a platform's controls. Use it only for authorized, policy-compliant automation and publicly available data.

## Layering

```
Job / scheduler
      |
      v
WebAdapterRegistry  --->  SiteAdapter (YouTubeAdapter, ...)
      |
      +--> PlaywrightSession (browser or Android Chrome CDP)
      +--> BlockDetector
      +--> DeviceContext / ADB
```

- `WebAdapterRegistry` selects an adapter from a URL.
- A site adapter performs only site-specific work.
- `PlaywrightSession` hides whether the page is desktop Chromium or Android Chrome connected over CDP.
- `BlockDetector` converts observable page signals into a typed result.
- A device context owns ADB lifecycle and must remain the single owner of native-device actions.

## Interface contract

The repository now contains concrete safety primitives under `web_adapters/`: `base.py` defines the page-bound `SiteAdapter`, `block_detection.py` defines `BlockDetector`, and `youtube.py` defines the read-only `YouTubeAdapter`. `integrations/web_service.py` owns Playwright lifecycle and ADB URL launching. The following protocol is the higher-level Phase 2 contract for orchestration; keep methods asynchronous so an adapter can run against local Playwright or a remote Android browser.

```python
from dataclasses import dataclass, field
from typing import Any, Protocol

@dataclass(frozen=True)
class PageObservation:
    url: str
    title: str = ""
    visible_text: str = ""
    selectors: frozenset[str] = frozenset()
    metadata: dict[str, Any] = field(default_factory=dict)

@dataclass(frozen=True)
class AdapterResult:
    status: str                 # completed, blocked, unsupported, failed, stopped
    site: str
    url: str
    reason: str | None = None
    data: dict[str, Any] = field(default_factory=dict)

class WebAdapter(Protocol):
    site_name: str

    def supports(self, url: str) -> bool: ...
    async def open(self, url: str) -> AdapterResult: ...
    async def observe(self) -> PageObservation: ...
    async def stop(self, reason: str) -> AdapterResult: ...
```

### Required behavior

1. `supports()` is deterministic and side-effect free. It validates the hostname and URL shape; it does not navigate.
2. `open()` navigates once, waits only for the adapter's documented readiness signal, then observes the page.
3. `observe()` returns evidence, not a guessed success value. Missing evidence is represented as `None` or an explicit status.
4. `stop()` is idempotent and closes the page/session without retrying a blocked action.
5. Exceptions are converted to `failed` results at the adapter boundary and include a non-sensitive reason.
6. Credentials, cookies, authorization headers, and page contents must not be written to logs.

## Registry example

```python
class WebAdapterRegistry:
    def __init__(self, adapters: list[WebAdapter]):
        self._adapters = adapters

    def for_url(self, url: str) -> WebAdapter | None:
        return next((a for a in self._adapters if a.supports(url)), None)

registry = WebAdapterRegistry([YouTubeAdapter(session)])
adapter = registry.for_url(target_url)
if adapter is None:
    return AdapterResult("unsupported", "unknown", target_url, "no_adapter")
result = await adapter.open(target_url)
```

## YouTube adapter example

YouTube is the first supported site. A YouTube adapter should recognize `youtube.com` and `youtu.be` links, extract a video ID for diagnostics, and expose page readiness/error state. Public metadata should be collected through the official YouTube Data API where possible; browser automation is not a replacement for that API.

```python
from urllib.parse import urlparse

class YouTubeAdapter:
    site_name = "youtube"

    def __init__(self, session, detector):
        self.session = session
        self.detector = detector
        self.page = None

    def supports(self, url: str) -> bool:
        host = (urlparse(url).hostname or "").lower().removeprefix("www.")
        return host in {"youtube.com", "m.youtube.com", "youtu.be"}

    async def open(self, url: str) -> AdapterResult:
        self.page = await self.session.new_page()
        await self.page.goto(url, wait_until="domcontentloaded")
        observation = await self.observe()
        decision = self.detector.evaluate(observation)
        if decision.should_stop:
            return await self.stop(decision.reason)
        return AdapterResult("completed", self.site_name, url, data={"title": observation.title})

    async def observe(self) -> PageObservation:
        return PageObservation(
            url=self.page.url,
            title=await self.page.title(),
            visible_text=(await self.page.locator("body").inner_text())[:4000],
        )

    async def stop(self, reason: str) -> AdapterResult:
        if self.page:
            await self.page.close()
            self.page = None
        return AdapterResult("stopped", self.site_name, "", reason)
```

The example deliberately stops at observation. Do not add code that attempts to defeat CAPTCHA, consent enforcement, rate limits, or other access controls.

## Testing adapters

- Unit-test `supports()` with canonical, mobile, shortened, malformed, and unrelated URLs.
- Mock the session and assert that blocked observations call `stop()` exactly once.
- Test selector changes with recorded, sanitized observations rather than live high-volume traffic.
- Include an unsupported-site test proving the registry does not fall back to a generic scraper.
- Run the existing suite with `pytest tests/` from the repository root.

## Adding an adapter

1. Add a module under `bot/adapters/` (or the Phase 2 package chosen by the implementation).
2. Implement the protocol and a focused detector profile.
3. Register it explicitly; do not use wildcard hostname matching.
4. Add unit tests and a row to `SITE_SUPPORT_MATRIX.md`.
5. Document data collected, required permissions, known stop conditions, and safe cleanup.
