from types import SimpleNamespace

import pytest

from config.settings import Credentials, Settings


def test_missing_settings_are_reported(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("config.settings.importlib.import_module", lambda _: SimpleNamespace())
    for name in (
        "ATOMOS_URL",
        "ATOMOS_ROOT_USER",
        "ATOMOS_ROOT_PASSWORD",
        "ATOMOS_ADMIN_USER",
        "ATOMOS_ADMIN_PASSWORD",
    ):
        monkeypatch.delenv(name, raising=False)

    with pytest.raises(ValueError, match="ATOMOS_URL"):
        Settings.from_environment()


def test_credentials_do_not_show_password_in_repr() -> None:
    assert "secret-value" not in repr(Credentials("user", "secret-value"))


def test_slow_application_default_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    local = SimpleNamespace(
        ATOMOS_URL="https://example.test",
        ATOMOS_ROOT_USER="root",
        ATOMOS_ROOT_PASSWORD="root-secret",
        ATOMOS_ADMIN_USER="admin",
        ATOMOS_ADMIN_PASSWORD="admin-secret",
    )
    monkeypatch.setattr("config.settings.importlib.import_module", lambda _: local)
    for name in vars(local):
        monkeypatch.delenv(name, raising=False)

    assert Settings.from_environment().timeout_ms == 120_000


def test_local_settings_and_environment_override(monkeypatch: pytest.MonkeyPatch) -> None:
    local = SimpleNamespace(
        ATOMOS_URL="https://example.test/atomos/",
        ATOMOS_ROOT_USER="root",
        ATOMOS_ROOT_PASSWORD="root-secret",
        ATOMOS_ADMIN_USER="admin",
        ATOMOS_ADMIN_PASSWORD="admin-secret",
        ATOMOS_HEADLESS="true",
        ATOMOS_TIMEOUT_MS="12345",
    )
    monkeypatch.setattr("config.settings.importlib.import_module", lambda _: local)
    for name in vars(local):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("ATOMOS_ROOT_USER", "override")

    settings = Settings.from_environment()

    assert settings.base_url == "https://example.test/atomos"
    assert settings.root.username == "override"
    assert settings.root.password == "root-secret"
    assert settings.admin.username == "admin"
    assert settings.admin.password == "admin-secret"
    assert settings.headless
    assert settings.timeout_ms == 12345


def test_invalid_timeout_is_reported(monkeypatch: pytest.MonkeyPatch) -> None:
    local = SimpleNamespace(
        ATOMOS_URL="https://example.test",
        ATOMOS_ROOT_USER="root",
        ATOMOS_ROOT_PASSWORD="root-secret",
        ATOMOS_ADMIN_USER="admin",
        ATOMOS_ADMIN_PASSWORD="admin-secret",
    )
    monkeypatch.setattr("config.settings.importlib.import_module", lambda _: local)
    monkeypatch.setenv("ATOMOS_TIMEOUT_MS", "0")

    with pytest.raises(ValueError, match="ATOMOS_TIMEOUT_MS"):
        Settings.from_environment()
