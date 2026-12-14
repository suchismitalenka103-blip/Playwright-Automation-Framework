"""Runtime settings from environment variables and local test data."""

import importlib
import os
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Credentials:
    username: str
    password: str = field(repr=False)


@dataclass(frozen=True)
class Settings:
    base_url: str
    root: Credentials
    admin: Credentials
    headless: bool = False
    timeout_ms: int = 120_000

    @classmethod
    def from_environment(cls) -> "Settings":
        try:
            local_data = importlib.import_module("config.test_data")
        except ModuleNotFoundError as exc:
            if exc.name != "config.test_data":
                raise
            local_data = None

        def value(name: str, default: str = "") -> str:
            if name in os.environ:
                return os.environ[name]
            return getattr(local_data, name, default)

        required = (
            "ATOMOS_URL",
            "ATOMOS_ROOT_USER",
            "ATOMOS_ROOT_PASSWORD",
            "ATOMOS_ADMIN_USER",
            "ATOMOS_ADMIN_PASSWORD",
        )
        missing = [name for name in required if not value(name)]
        if missing:
            raise ValueError(
                "Missing required settings in environment or config/test_data.py: "
                + ", ".join(missing)
            )

        headless_value = value("ATOMOS_HEADLESS", "false").lower()
        if headless_value not in {"true", "false"}:
            raise ValueError("ATOMOS_HEADLESS must be 'true' or 'false'")

        timeout_value = value("ATOMOS_TIMEOUT_MS", "120000")
        try:
            timeout_ms = int(timeout_value)
        except ValueError as exc:
            raise ValueError("ATOMOS_TIMEOUT_MS must be a positive integer") from exc
        if timeout_ms <= 0:
            raise ValueError("ATOMOS_TIMEOUT_MS must be a positive integer")

        return cls(
            base_url=value("ATOMOS_URL").rstrip("/"),
            root=Credentials(
                value("ATOMOS_ROOT_USER"), value("ATOMOS_ROOT_PASSWORD")
            ),
            admin=Credentials(
                value("ATOMOS_ADMIN_USER"), value("ATOMOS_ADMIN_PASSWORD")
            ),
            headless=headless_value == "true",
            timeout_ms=timeout_ms,
        )
