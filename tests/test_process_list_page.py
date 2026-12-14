"""Tests for process-list waits that do not rely on network-idle events."""

from unittest.mock import AsyncMock, MagicMock

import pytest

from pages.process_list_page import ProcessListPage


@pytest.mark.asyncio
async def test_process_navigation_waits_for_ui_not_page_load_state(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    page = MagicMock()
    page.wait_for_load_state = AsyncMock()
    page.wait_for_url = AsyncMock()
    locator = MagicMock()
    locator.click = AsyncMock()
    locator.fill = AsyncMock()
    locator.press = AsyncMock()
    locator.filter.return_value = locator
    locator.first = locator
    page.locator.return_value = locator
    page.get_by_text.return_value = MagicMock()

    checks = MagicMock()
    checks.to_be_visible = AsyncMock()
    monkeypatch.setattr("pages.process_list_page.expect", lambda item: checks)

    await ProcessListPage(page, timeout_ms=1000).verify_process_listed("test-process")

    page.wait_for_load_state.assert_not_awaited()
    page.wait_for_url.assert_awaited_once_with(
        "**/Process/View/**/Dashboard", timeout=1000
    )
    assert locator.click.await_count == 2
    locator.fill.assert_awaited_once_with("test-process")
    locator.press.assert_awaited_once_with("Enter")
