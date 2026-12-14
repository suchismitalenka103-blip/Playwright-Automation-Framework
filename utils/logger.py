"""Shared logger access and operation-level outcome logging."""

import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncIterator

from playwright.async_api import Error, Page

from utils.screenshot import capture_failure


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)


@asynccontextmanager
async def log_operation(
    logger: logging.Logger, name: str, page: Page | None = None
) -> AsyncIterator[None]:
    try:
        yield
    except Exception as operation_error:
        if page is None:
            logger.exception("%s : Fail", name)
        else:
            try:
                screenshot = await capture_failure(
                    page, name, Path(__file__).resolve().parents[1] / "screenshots"
                )
            except (Error, OSError) as screenshot_error:
                logger.error(
                    "%s : Fail (screenshot capture failed: %s)",
                    name,
                    screenshot_error,
                )
                logger.error(
                    "%s : Fail",
                    name,
                    exc_info=(
                        type(operation_error),
                        operation_error,
                        operation_error.__traceback__,
                    ),
                )
            else:
                logger.error(
                    "%s : Fail with screenshot %s",
                    name,
                    screenshot.name,
                    exc_info=(
                        type(operation_error),
                        operation_error,
                        operation_error.__traceback__,
                    ),
                )
        raise
    else:
        logger.info("%s : Success", name)
