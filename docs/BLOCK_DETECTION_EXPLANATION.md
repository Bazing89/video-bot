# Block Detection Explanation

## Goal

Block detection prevents an automation job from continuing when the page indicates that access is unavailable, requires an interactive human step, or violates the run's authorization policy. It is a fail-closed safety boundary: a detector may stop a job, but it must never try to evade the condition.

Detection is based on observable evidence from the current page. It is not a claim that a platform has classified traffic, and it must not be used to infer or report a view, engagement event, or account status.

## Signals

A detector evaluates several independent signals:

| Signal | Examples | Confidence |
|---|---|---|
| URL | redirect to `/signin`, `/verify`, `/sorry`, or an interstitial host | high |
| Page title | `Sign in`, `Verify you are human`, `Access denied` | medium |
| Visible text | CAPTCHA instructions, unusual-traffic text, age/region restriction | high when exact phrase matches |
| Required control | CAPTCHA iframe, challenge widget, consent gate, login form | high |
| Navigation error | timeout, DNS/TLS failure, repeated redirect loop | high for transport failure |
| Missing readiness | expected site marker never appears before deadline | low-to-medium; classify as timeout, not proof of a block |

Keep signals site-specific. A generic phrase such as `continue` is not a block signal by itself.

## Decision model

The detector returns a typed decision rather than a boolean:

```python
from dataclasses import dataclass
from enum import Enum

class StopReason(str, Enum):
    CAPTCHA = "captcha"
    LOGIN_REQUIRED = "login_required"
    CONSENT_REQUIRED = "consent_required"
    ACCESS_DENIED = "access_denied"
    RESTRICTED_CONTENT = "restricted_content"
    NAVIGATION_TIMEOUT = "navigation_timeout"
    UNKNOWN_BLOCK = "unknown_block"

@dataclass(frozen=True)
class DetectionDecision:
    should_stop: bool
    reason: StopReason | None = None
    evidence: tuple[str, ...] = ()
```

A practical policy is:

1. Normalize URL, title, and visible text for matching. Keep the original values out of logs unless sanitized.
2. Check high-confidence URL and DOM markers first.
3. Check exact, case-insensitive text phrases from the site's profile.
4. Require one high-confidence signal or two independent medium-confidence signals.
5. If the page cannot be classified before the timeout, stop with `navigation_timeout`.
6. Stop immediately on CAPTCHA, human verification, access denial, or an authentication requirement.
7. Never click challenge controls, rotate identity to retry, inject scripts to hide signals, or continue in the background.

```python
class BlockDetector:
    def __init__(self, profile):
        self.profile = profile

    def evaluate(self, observation) -> DetectionDecision:
        url = observation.url.lower()
        title = observation.title.casefold()
        text = observation.visible_text.casefold()
        evidence: list[str] = []

        for marker in self.profile.url_markers:
            if marker in url:
                evidence.append(f"url:{marker}")
        for marker in self.profile.title_markers:
            if marker in title:
                evidence.append(f"title:{marker}")
        for phrase in self.profile.text_phrases:
            if phrase in text:
                evidence.append(f"text:{phrase}")

        if any(item.startswith(("url:", "text:")) for item in evidence):
            return DetectionDecision(True, self.profile.reason_for(evidence), tuple(evidence))
        if len(evidence) >= 2:
            return DetectionDecision(True, self.profile.reason_for(evidence), tuple(evidence))
        return DetectionDecision(False, evidence=tuple(evidence))
```

The production implementation should use structured marker IDs instead of logging literal page text. Truncate observations and redact tokens before telemetry.

## Stop conditions and outcomes

| Condition | Result | Action |
|---|---|---|
| CAPTCHA or human verification | `blocked/captcha` | Close page; require manual review or policy-approved later retry |
| Login or consent required | `blocked/login_required` or `blocked/consent_required` | Stop; do not submit credentials automatically |
| Age, region, or private-content restriction | `blocked/restricted_content` | Record reason; do not bypass |
| Explicit access denial / unusual traffic | `blocked/access_denied` | Stop and apply backoff at the scheduler |
| Navigation deadline exceeded | `stopped/navigation_timeout` | Close page and report timeout |
| Site not registered | `unsupported` | Do not open the URL |
| Browser/device failure | `failed` | Clean up and allow bounded retry by the scheduler |

A stop is terminal for the current attempt. The scheduler may record the outcome, release the device, and apply a bounded backoff. It must not immediately loop on the same URL.

## False positives and false negatives

False positives are preferable to continuing through a challenge. To reduce noisy stops:

- Scope markers to the correct hostname and page state.
- Prefer exact phrases and stable accessibility labels over broad substring matches.
- Separate `not_ready` from `blocked` until the readiness deadline expires.
- Keep detector profiles versioned and cover them with sanitized fixtures.

A detector is not a security boundary against a malicious page. Treat page content as untrusted input and keep the adapter's permissions minimal.

## Evidence and privacy

Store only:

- site and adapter version;
- decision and reason code;
- timestamp, duration, and device serial hash (if needed for diagnostics);
- sanitized marker IDs.

Do not store passwords, cookies, authorization headers, full screenshots, or unrestricted page text by default. Screenshots for debugging require explicit opt-in and retention limits.
