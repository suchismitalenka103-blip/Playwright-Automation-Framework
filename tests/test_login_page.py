"""Verify login page interactions without a live Atomos session."""

from unittest.mock import AsyncMock, MagicMock, call

import pytest

from config.settings import Credentials
from locators import login_locators
from pages.login_page import LoginPage


@pytest.mark.asyncio
async def test_open_waits_for_full_page_load_before_waiting_for_login_form(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    page = MagicMock()
    page.goto = AsyncMock()
    login_page = LoginPage(page)
    login_page.wait_for_element = AsyncMock()
    monkeypatch.setattr("pages.login_page.logger", MagicMock())

    await login_page.open("https://example.test/atomos")

    page.goto.assert_awaited_once_with(
        "https://example.test/atomos/login", wait_until="load"
    )
    login_page.wait_for_element.assert_awaited_once_with(
        page.locator.return_value
    )


@pytest.mark.asyncio
async def test_login_waits_for_and_fills_login_fields(monkeypatch: pytest.MonkeyPatch) -> None:
    page = MagicMock()
    login_id = MagicMock()
    password = MagicMock()
    login_button = MagicMock()
    login_id.fill = AsyncMock()
    password.fill = AsyncMock()
    login_button.click = AsyncMock()
    page.locator.side_effect = {
        login_locators.LOGIN_ID: login_id,
        login_locators.PASSWORD: password,
    }.get
    page.get_by_role.return_value = login_button
    assertions = {}

    def fake_expect(locator):
        if locator not in assertions:
            check = MagicMock()
            check.to_be_visible = AsyncMock()
            check.to_be_enabled = AsyncMock()
            assertions[locator] = check
        return assertions[locator]

    monkeypatch.setattr("pages.login_page.expect", fake_expect)
    monkeypatch.setattr("pages.login_page.logger", MagicMock())
    await LoginPage(page).login(Credentials("user", "password"))

    page.locator.assert_has_calls(
        [call(login_locators.LOGIN_ID), call(login_locators.PASSWORD)]
    )
    login_id.fill.assert_awaited_once_with("user")
    password.fill.assert_awaited_once_with("password")
    login_button.click.assert_awaited_once()
    for locator in (login_id, password, login_button):
        assertions[locator].to_be_visible.assert_awaited_once_with(timeout=30000)
        assertions[locator].to_be_enabled.assert_awaited_once_with(timeout=30000)
