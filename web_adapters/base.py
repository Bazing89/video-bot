"""Common interface and safety primitives for read-only site adapters."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class SiteBlockedError(RuntimeError):
    """Raised when automation must stop instead of bypassing a site barrier."""

    def __init__(self, blocks: list[str] | tuple[str, ...]):
        self.blocks = tuple(dict.fromkeys(blocks))
        super().__init__(f"Unsafe site block detected: {', '.join(self.blocks)}")


class SiteAdapter(ABC):
    """A site-specific, read-only adapter bound to a Playwright page.

    Adapters may dismiss ordinary consent UI, but must never bypass CAPTCHA,
    authentication, paywalls, or access-denied responses.
    """

    def __init__(self, page: Any) -> None:
        self.page = page

    @abstractmethod
    def detect_blocks(self) -> list[str]:
        """Return detected safety barriers, using stable lowercase names."""

    @abstractmethod
    def can_interact_safely(self) -> bool:
        """Return whether read-only interaction is currently permitted."""

    def _page_text(self) -> str:
        parts: list[str] = []
        for name in ("url",):
            value = getattr(self.page, name, "")
            if isinstance(value, str):
                parts.append(value)
        for name in ("title", "content"):
            method = getattr(self.page, name, None)
            if callable(method):
                try:
                    value = method()
                except Exception:
                    value = ""
                if isinstance(value, str):
                    parts.append(value)
        return "\n".join(parts).lower()

    def navigate(self, url: str) -> Any:
        """Navigate and fail closed if the resulting page is blocked."""
        result = self.page.goto(url, wait_until="domcontentloaded")
        blocks = self.detect_blocks()
        if blocks:
            raise SiteBlockedError(blocks)
        return result
