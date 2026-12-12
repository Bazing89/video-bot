"""Route search-only requests and extraction requests to web backends."""
from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any, Protocol

from .web_service import ExtractionResult, WebService


class SearchBackend(Protocol):
    name: str
    supports_extraction: bool

    async def search(self, query: str, **kwargs: Any) -> Any: ...
    async def extract(self, url: str, **kwargs: Any) -> Any: ...


@dataclass(slots=True)
class DuckDuckGoBackend:
    """Search-only default; it intentionally cannot extract page content."""

    name: str = "duckduckgo"
    supports_extraction: bool = False

    async def search(self, query: str, **kwargs: Any) -> Any:
        # Kept injectable so deployments can provide their existing DDG client.
        client = kwargs.get("client")
        if client is None:
            raise RuntimeError("DuckDuckGo client is not configured")
        result = client(query)
        return result

    async def extract(self, url: str, **kwargs: Any) -> Any:
        raise RuntimeError("DuckDuckGo backend is search-only; extraction requires Firecrawl or Tavily")


@dataclass(slots=True)
class APIExtractionBackend:
    """Thin adapter for Firecrawl/Tavily-compatible async callables."""

    name: str
    extractor: Any
    searcher: Any | None = None
    supports_extraction: bool = True

    async def search(self, query: str, **kwargs: Any) -> Any:
        if self.searcher is None:
            raise RuntimeError(f"{self.name} search is not configured")
        value = self.searcher(query, **kwargs)
        if hasattr(value, "__await__"):
            return await value
        return value

    async def extract(self, url: str, **kwargs: Any) -> Any:
        value = self.extractor(url, **kwargs)
        if hasattr(value, "__await__"):
            return await value
        return value


class SearchBackendRouter:
    """Select DuckDuckGo for search and Firecrawl/Tavily for extraction."""

    def __init__(self, backends: dict[str, SearchBackend] | None = None, *, preferred: str | None = None) -> None:
        self.backends = backends or {"duckduckgo": DuckDuckGoBackend()}
        self.preferred = preferred or os.getenv("WEB_EXTRACTION_BACKEND", "firecrawl").lower()

    @property
    def current_backend(self) -> str:
        return "duckduckgo"

    def backend_for(self, *, extraction_needed: bool) -> SearchBackend:
        if not extraction_needed:
            return self.backends["duckduckgo"]
        for name in (self.preferred, "firecrawl", "tavily"):
            backend = self.backends.get(name)
            if backend is not None and backend.supports_extraction:
                return backend
        raise RuntimeError("No extraction backend configured; add Firecrawl or Tavily")

    async def run(self, query_or_url: str, *, extraction_needed: bool = False, **kwargs: Any) -> Any:
        backend = self.backend_for(extraction_needed=extraction_needed)
        if extraction_needed:
            return await backend.extract(query_or_url, **kwargs)
        return await backend.search(query_or_url, **kwargs)


class WebOrchestrator:
    """Glue ADB-aware Playwright extraction to backend selection."""

    def __init__(self, web_service: WebService, router: SearchBackendRouter | None = None) -> None:
        self.web_service = web_service
        self.router = router or SearchBackendRouter()

    async def search(self, query: str, **kwargs: Any) -> Any:
        return await self.router.run(query, extraction_needed=False, **kwargs)

    async def extract(self, url: str) -> ExtractionResult | Any:
        # Local Playwright is preferred when the adapter supports the URL. The
        # configured Firecrawl/Tavily backend remains the fallback for blocked
        # sites or unsupported domains.
        if self.web_service.can_visit_url(url):
            try:
                return await self.web_service.extract(url)
            except Exception:
                pass
        return await self.router.run(url, extraction_needed=True)

    @property
    def backend_status(self) -> str:
        return f"search=duckduckgo; extraction={self.router.preferred} (on demand)"


__all__ = [
    "APIExtractionBackend", "DuckDuckGoBackend", "SearchBackendRouter", "WebOrchestrator",
]
