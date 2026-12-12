"""Detect barriers and return a human-review action; never bypass them."""
from dataclasses import dataclass
from enum import Enum
import logging


class BlockReason(str, Enum):
    CAPTCHA = "captcha"
    LOGIN = "login"
    PAYWALL = "paywall"
    CONSENT = "consent"
    ACCESS_DENIED = "access_denied"
    FORBIDDEN = "access_denied"
    ROBOT_BLOCKER = "robot_blocker"


_ACTIONS = {
    BlockReason.CAPTCHA: "Ask a human to complete verification, then retry navigation.",
    BlockReason.LOGIN: "Sign in manually, then retry navigation.",
    BlockReason.PAYWALL: "Ask a human to verify authorized access, then retry navigation.",
    BlockReason.CONSENT: "Review and accept the consent dialog manually, then retry navigation.",
    BlockReason.ACCESS_DENIED: "Ask a human to verify access or provide an authorized session.",
    BlockReason.ROBOT_BLOCKER: "Ask a human to verify the request or provide an authorized session.",
}


@dataclass(frozen=True)
class BlockDetected(RuntimeError):
    reason: BlockReason
    message: str
    recommended_action: str = ""

    def __str__(self) -> str:
        return self.message

    @property
    def error_response(self) -> dict[str, str]:
        return {
            "error": "navigation_blocked",
            "reason": self.reason.value,
            "message": self.message,
            "recommended_action": self.recommended_action,
        }


class BlockDetector:
    _signals = {
        BlockReason.CAPTCHA: ("captcha", "recaptcha", "hcaptcha", "verify you are human", "robot check"),
        BlockReason.LOGIN: ("sign in", "log in", "login", "create an account"),
        BlockReason.PAYWALL: ("paywall", "subscribe to continue", "subscription required", "members only"),
    }

    def inspect(self, *, status_code: int = 200, html: str = "", url: str = "", title: str = "", body: str = "") -> BlockDetected | None:
        haystack = f"{url} {title} {body} {html}".lower()
        if status_code == 401:
            reason = BlockReason.LOGIN
        elif status_code == 403:
            reason = BlockReason.ACCESS_DENIED
        elif status_code == 429:
            reason = BlockReason.ROBOT_BLOCKER
        elif 'role="dialog"' in haystack and any(x in haystack for x in ("consent", "cookie", "terms of service")):
            reason = BlockReason.CONSENT
        elif any(x in haystack for x in ("403 forbidden", "http 403", "access denied", "robot check", "cloudflare")):
            reason = BlockReason.ACCESS_DENIED
        else:
            reason = next((r for r, signals in self._signals.items() if any(s in haystack for s in signals)), None)
        if reason is None:
            return None
        return BlockDetected(reason, f"blocked by {reason.value}; emergency stop required", _ACTIONS[reason])

    def detect(self, *, status_code: int = 200, url: str = "", title: str = "", body: str = "", html: str = "") -> BlockReason | None:
        result = self.inspect(status_code=status_code, url=url, title=title, body=body, html=html)
        return result.reason if result else None

    def ensure_allowed(self, **response) -> None:
        result = self.inspect(**response)
        if result:
            logging.getLogger(__name__).warning("%s; %s", result, result.recommended_action)
            raise result
