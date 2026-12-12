"""Application configuration loaded from environment variables."""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
from typing import Mapping


class ConfigError(ValueError):
    """Raised when an environment variable has an invalid value."""


def _text(env: Mapping[str, str], name: str, default: str) -> str:
    value = env.get(name, default).strip()
    if not value:
        raise ConfigError(f"{name} must not be empty")
    return value


def _bool(env: Mapping[str, str], name: str, default: bool) -> bool:
    raw = env.get(name, str(default)).strip().lower()
    if raw in {"1", "true", "yes", "on"}:
        return True
    if raw in {"0", "false", "no", "off"}:
        return False
    raise ConfigError(f"{name} must be a boolean (true/false)")


def _int(env: Mapping[str, str], name: str, default: int, *, minimum: int | None = None) -> int:
    raw = env.get(name, str(default)).strip()
    try:
        value = int(raw)
    except ValueError as exc:
        raise ConfigError(f"{name} must be an integer") from exc
    if minimum is not None and value < minimum:
        raise ConfigError(f"{name} must be >= {minimum}")
    return value


@dataclass(frozen=True, slots=True)
class AppConfig:
    """Validated settings used by the CLI and local database layer."""

    db_path: Path
    db_dialect: str = "sqlite"
    dry_run: bool = True
    api_host: str = "127.0.0.1"
    api_port: int = 8000
    log_level: str = "INFO"


def load_config(env: Mapping[str, str] | None = None) -> AppConfig:
    """Load and validate configuration from *env* or ``os.environ``.

    ``DB_PATH`` is intentionally local-file based for Phase 1.  A non-SQLite
    dialect is rejected rather than silently using the wrong database.
    """
    values = os.environ if env is None else env
    dialect = _text(values, "DB_DIALECT", "sqlite").lower()
    if dialect != "sqlite":
        raise ConfigError("DB_DIALECT must be 'sqlite' in Phase 1")
    db_path = Path(_text(values, "DB_PATH", "data/video_bot.db")).expanduser()
    return AppConfig(
        db_path=db_path,
        db_dialect=dialect,
        dry_run=_bool(values, "DRY_RUN", True),
        api_host=_text(values, "API_HOST", "127.0.0.1"),
        api_port=_int(values, "API_PORT", 8000, minimum=1),
        log_level=_text(values, "LOG_LEVEL", "INFO").upper(),
    )


Settings = AppConfig
get_config = load_config

__all__ = ["AppConfig", "ConfigError", "Settings", "get_config", "load_config"]
