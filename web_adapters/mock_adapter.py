"""Deterministic adapter placeholder for unit and integration tests."""
from __future__ import annotations

from typing import Any

from .base import SiteAdapter


class MockAdapter(SiteAdapter):
    """A permissive adapter for exercising page-context wiring without a site."""

    def __init__(self, page: Any, *, blocks: list[str] | None = None) -> None:
        super().__init__(page)
        self._blocks = list(blocks or [])

    def detect_blocks(self) -> list[str]:
        return list(self._blocks)

    def can_interact_safely(self) -> bool:
        return not self._blocks
