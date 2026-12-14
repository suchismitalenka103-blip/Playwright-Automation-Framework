"""Verify failure screenshot names and collision handling."""

import re
from pathlib import Path
from unittest.mock import AsyncMock

import pytest

from utils.screenshot import capture_failure


@pytest.mark.asyncio
async def test_async_tests_receive_logger_named_screenshot_marker(
    request: pytest.FixtureRequest,
) -> None:
    marker = request.node.get_closest_marker("screenshot_name")
    assert marker is not None
    expected_logger = getattr(
        getattr(request.module, "logger", None),
        "name",
        request.module.__name__,
    )
    assert marker.args == (f"{expected_logger}.{request.node.name}",)


@pytest.mark.asyncio
async def test_failure_screenshot_uses_name_and_timestamp(tmp_path: Path) -> None:
    page = AsyncMock()
    path = await capture_failure(page, "Root user login", tmp_path)

    assert re.fullmatch(r"Root_user_login_\d{4}_\d{2}_\d{2}_\d{2}_\d{2}_\d{2}\.png", path.name)
    page.screenshot.assert_awaited_once_with(path=str(path), full_page=True)


@pytest.mark.asyncio
async def test_screenshots_do_not_overwrite_existing_files(tmp_path: Path) -> None:
    page = AsyncMock()
    first = await capture_failure(page, "Root user login", tmp_path)
    second = await capture_failure(page, "Root user login", tmp_path)

    assert first != second
    assert first.exists() and second.exists()
