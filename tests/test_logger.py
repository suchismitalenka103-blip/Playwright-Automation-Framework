"""Checks for operation-level logging."""

import logging
from pathlib import Path
from unittest.mock import AsyncMock, Mock

import pytest
from playwright.async_api import Page

import utils.logger as logger_module
from utils.logger import get_logger, log_operation


@pytest.mark.asyncio
async def test_operation_logs_success() -> None:
    logger = Mock(spec=logging.Logger)
    async with log_operation(logger, "Example"):
        pass

    logger.info.assert_called_once_with("%s : Success", "Example")
    logger.exception.assert_not_called()


@pytest.mark.asyncio
async def test_operation_logs_failure_and_reraises() -> None:
    logger = Mock(spec=logging.Logger)
    with pytest.raises(ValueError, match="failure"):
        async with log_operation(logger, "Example"):
            raise ValueError("failure")

    logger.exception.assert_called_once_with("%s : Fail", "Example")
    logger.info.assert_not_called()


@pytest.mark.asyncio
async def test_page_operation_failure_logs_timestamped_screenshot(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    logger = Mock(spec=logging.Logger)
    page = Mock(spec=Page)
    screenshot = Path(
        "Call_dispositions_configured_and_verified_2026_12_11_11_17_41.png"
    )
    capture = AsyncMock(return_value=screenshot)
    monkeypatch.setattr(logger_module, "capture_failure", capture)

    with pytest.raises(ValueError, match="failure"):
        async with log_operation(
            logger, "Call dispositions configured and verified", page
        ):
            raise ValueError("failure")

    capture.assert_awaited_once()
    assert logger.error.call_args.args == (
        "%s : Fail with screenshot %s",
        "Call dispositions configured and verified",
        screenshot.name,
    )


def test_get_logger_uses_requested_name() -> None:
    assert get_logger("pages.example").name == "pages.example"
