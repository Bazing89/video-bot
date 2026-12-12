# Site Support Matrix

## Status definitions

- **Supported**: an explicit adapter exists, URL recognition and stop conditions are tested, and the site is approved for the documented use case.
- **Planned**: the site is a candidate, but no production adapter is registered.
- **Unsupported**: the application intentionally refuses the site or the requested workflow.
- **Conditional**: only a narrow, documented public-data workflow is allowed; authentication, challenges, and restricted content remain unsupported.

Support means navigation and observation only. It does not mean that engagement, view attribution, ranking, or other platform outcomes are guaranteed.

## Matrix

| Site / hostnames | Phase 2 status | Allowed scope | Explicitly not supported | Stop conditions |
|---|---|---|---|---|
| YouTube: `youtube.com`, `m.youtube.com`, `youtu.be` | Implemented, conditional | Read-only video-page recognition, consent-dialog handling, public-page observation; prefer YouTube Data API v3 for metadata | CAPTCHA or human verification, login automation, account actions, private/age/region-restricted content, engagement/view manipulation | sign-in, consent required, age/region restriction, CAPTCHA, paywall, unusual traffic/access denial, timeout |
| Other video sites | Unsupported | None until an explicit adapter and review are added | Generic scraping or wildcard fallback | any unregistered host is rejected before navigation |
| Social networks | Unsupported | None | login/session replay, posting, reactions, follows, messaging | authentication/challenge/consent pages |
| Arbitrary websites | Unsupported | None | generic crawler fallback | no registered adapter |

The repository currently contains YouTube-oriented browser code and ADB infrastructure, but this matrix is the source of truth for Phase 2 adapter registration. A row marked conditional must not be described as fully supported in API responses or release notes.

## YouTube first-adapter contract

The YouTube adapter should:

1. Validate the hostname before opening a page.
2. Accept canonical watch URLs and shortened `youtu.be` URLs only when a valid 11-character video ID can be extracted.
3. Report `unsupported` for channels, search pages, playlists, live dashboards, and malformed URLs unless a separate adapter profile is approved.
4. Observe title, URL, and allowed public page state without storing unrestricted page text.
5. Prefer the official YouTube Data API v3 for title, description, thumbnail, and statistics.
6. Stop on sign-in, consent, CAPTCHA, unusual-traffic, access-denied, age, region, or private-content signals.
7. Never submit credentials, solve challenges, rotate identity to evade a block, or claim a successful view from a page load.

Example classification:

```python
from urllib.parse import urlparse

SUPPORTED_HOSTS = {"youtube.com", "m.youtube.com", "youtu.be"}

def is_youtube_url(url: str) -> bool:
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower().removeprefix("www.")
    return parsed.scheme in {"http", "https"} and host in SUPPORTED_HOSTS
```

## Adding a site

Before changing a row from Planned/Unsupported to Supported:

- define exact hostnames and URL forms;
- identify the public, authorized data scope;
- define readiness markers and block/stop markers;
- add sanitized fixture tests for redirects, challenges, consent, and malformed URLs;
- document credentials and storage requirements, if any;
- confirm the site's terms and applicable law permit the intended automation;
- add an explicit registry entry and release-note change.

No adapter may use a generic fallback to "try anyway." Unsupported sites must fail before navigation.

## Reporting

Return one of the documented statuses (`supported`, `conditional`, `unsupported`, `blocked`, `failed`, or `stopped`) with a reason code. Do not report a site as supported merely because Playwright can load it in a browser.
