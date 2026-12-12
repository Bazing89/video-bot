"""Adapter detection and normalized URL parsing."""
from dataclasses import dataclass
from urllib.parse import parse_qs, urlparse


@dataclass(frozen=True)
class SiteAdapter:
    name: str
    hosts: tuple[str, ...]

    def matches(self, url: str) -> bool:
        host = (urlparse(url).hostname or "").lower().removeprefix("www.")
        return host in self.hosts or any(host.endswith("." + item) for item in self.hosts)

    def parse_video_id(self, url: str) -> str | None:
        parsed = urlparse(url)
        if self.name == "youtube":
            if parsed.path == "/watch":
                return parse_qs(parsed.query).get("v", [None])[0]
            if parsed.path.startswith("/shorts/"):
                return parsed.path.split("/", 2)[2].split("/", 1)[0]
        if self.name == "vimeo":
            return parsed.path.strip("/").split("/")[0] or None
        return None


class AdapterRegistry:
    def __init__(self, adapters: tuple[SiteAdapter, ...] | None = None):
        self.adapters = adapters or (
            SiteAdapter("youtube", ("youtube.com", "youtu.be")),
            SiteAdapter("vimeo", ("vimeo.com",)),
        )

    def detect(self, url: str) -> SiteAdapter | None:
        return next((adapter for adapter in self.adapters if adapter.matches(url)), None)

    def resolve(self, url: str) -> dict:
        adapter = self.detect(url)
        if adapter is None:
            raise ValueError(f"unsupported site: {url}")
        return {"site": adapter.name, "video_id": adapter.parse_video_id(url), "url": url}
