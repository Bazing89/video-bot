"""Safe website adapter primitives for read-only browser workflows."""
from .base import SiteAdapter, SiteBlockedError
from .base_adapter import AdapterRegistry
from .block_detection import BlockDetector, BlockReason, BlockDetected
from .mock_adapter import MockAdapter
from .web_service import WebService
from .youtube import YouTubeAdapter

# PageSiteAdapter is the abstract Playwright-page contract. Keep the registry
# adapter available under its historical import for URL resolution callers.
__all__ = [
    "AdapterRegistry", "SiteAdapter", "SiteBlockedError", "BlockDetector",
    "BlockReason", "BlockDetected", "MockAdapter", "YouTubeAdapter", "WebService",
]

